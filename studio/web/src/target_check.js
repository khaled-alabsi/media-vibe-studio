// The actions of a scene's animations name targets (a cell, a slice, a sentence) by the ids the scene's content holds. When
// the content is replaced, an action can keep naming an id the content no longer has: d2v's checks then refuse the
// scene. This finds those ids, so the page can show them next to the action and list them as problems.
import {
  collectIdFields, collectSceneTargets, collectTargetChoices, findTargetNumberRule, isReadableIdPath, isSlotValueHeld, listFixedTargets,
  listSlotPositionLists, listTargetCells, listTargetNumbers, listTargetSlots, readCellTarget,
} from "./project_model.js";

// Give me the places of an action's `target_slots` that hold a value the content does not have, as [{id, slotTitle}]: `id` is the value
// ("" when the place is empty: a packet with no text), `slotTitle` the place's title ("Packet text"). A place of ids that may be left out
// (`optional`) and has no value is not missing; so is a `or_null` position that holds null.
function findMissingSlots(slotList, event, choiceList, positionLists) {
  const targetList = Array.isArray(event.targets) ? event.targets : [];
  const missingList = [];
  slotList.forEach((slot, place) => {
    const value = targetList[place];
    if (slot.optional !== undefined && (value === undefined || value === null)) {
      return;
    }
    const isEmpty = value === undefined || value === null || value === "";
    if (!(value === null && slot.or_null !== undefined) && !isSlotValueHeld(slot, value, choiceList, positionLists[place])) {
      missingList.push({id: isEmpty ? "" : String(value), slotTitle: slot.title});
    }
  });
  return missingList;
}

// Give me every target an action names that the content does not hold: [{animationIndex, eventIndex, action, id}], and for an action of
// places (`target_slots`) also {slotTitle} (the place's title: an empty place has the id ""). An action whose contract counts its
// numbers from the content (`target_numbers`: the stops, the shells, the bits) is checked against those numbers; the numbers of a list
// that the earlier actions change (the linked list's nodes) are counted at that moment. For the others, a tool that names no kind
// of id (its targets are typed), or one kind of id the data does not hold (a cell number, a bucket), has none to miss; so has an action
// whose targets the contract writes as a typed list in brackets, such as `[packet text, layer id]`, unless it gives each place its
// own kind (`target_slots`): then each place is checked by its kind. An action whose contract lists the only targets it takes
// (`fixed_targets`: the hosts' shows) is checked against that list, and one that may name a cell (`target_cells`: "South|Jul")
// takes a row, a column or a cell of a row and a column the content holds.
export function findMissingTargets(entry, scene) {
  const idPathList = Object.values(entry.ids || {});
  const hasReadableIds = idPathList.length > 0 && idPathList.every(isReadableIdPath);
  const knownIds = new Set(hasReadableIds ? collectSceneTargets(entry, scene.data).map((target) => target.id) : []);
  collectIdFields(scene.data, knownIds);                        // a slot or any other part with an `id` of its own
  const choiceList = collectTargetChoices(entry, scene.data);
  const missingList = [];
  const playedList = [];                                        // the events of the animations and actions before the one being checked
  scene.animations.forEach((animation, animationIndex) => {
    (animation.events || []).forEach((event, eventIndex) => {
      const slotList = listTargetSlots(entry, event.action, scene.data);
      if (slotList.length > 0) {
        const positionLists = listSlotPositionLists(entry, event.action, scene.data, playedList);
        findMissingSlots(slotList, event, choiceList, positionLists).forEach((missing) => missingList.push({animationIndex, eventIndex, action: event.action, ...missing}));
        playedList.push(event);
        return;
      }
      const numberSet = new Set(listTargetNumbers(entry, event.action, scene.data, playedList).map(String));
      const targetsText = String(((entry.actions || {})[event.action] || {}).targets || "");
      const isNumbered = findTargetNumberRule(entry, event.action, scene.data) !== null;
      const fixedSet = new Set(listFixedTargets(entry, event.action).map(String));
      const cells = listTargetCells(entry, event.action, scene.data);
      playedList.push(event);
      const kindList = [((entry.actions || {})[event.action] || {}).target_ids].flat().filter((kind) => typeof kind === "string");
      if (fixedSet.size > 0) {                                                                                        // fixed names beside ids of a kind (`show`: the parts and the shapes) take both
        choiceList.filter((choice) => kindList.includes(choice.idKind)).forEach((choice) => fixedSet.add(choice.id));
      }
      if (kindList.length > 0 && cells === null && !isNumbered && fixedSet.size === 0) {                              // an action that takes one kind of id (memory's `push`: a frame): an id of another kind is missing too
        const ofKindSet = new Set(choiceList.filter((choice) => kindList.includes(choice.idKind)).map((choice) => choice.id));
        for (const id of (event.targets || []).map(String)) {
          if (!ofKindSet.has(id)) {
            missingList.push({animationIndex, eventIndex, action: event.action, id, hasButtons: ofKindSet.size > 0});
          }
        }
        return;
      }
      if (!isNumbered && fixedSet.size === 0 && (!hasReadableIds || targetsText.includes("["))) {
        return;
      }
      for (const id of (event.targets || []).map(String)) {
        const isKnown = fixedSet.size > 0 ? fixedSet.has(id)
          : isNumbered ? numberSet.has(id) : knownIds.has(id.split(":")[0]) || knownIds.has(id) || (cells !== null && readCellTarget(cells, id) !== null);
        if (!isKnown) {
          missingList.push({animationIndex, eventIndex, action: event.action, id, hasButtons: knownIds.size > 0 || fixedSet.size > 0 || isNumbered});
        }
      }
    });
  });
  return missingList;
}

// Give me the sentence for one missing target in the words of the form's own boxes: {headline, fix}. A target an action names that the
// content does not hold: "Action 2 of animation 1 names sam, which the content no longer holds"; a place of an action's places that holds a
// value the content does not have: `Action 1 of animation 3: Stops at layer is "there", which the content does not hold`; an empty place:
// "Action 1 of animation 2 needs a value for Packet text".
export function sayMissingTarget(missing) {
  const where = `Action ${missing.eventIndex + 1} of animation ${missing.animationIndex + 1}`;
  if (missing.slotTitle === undefined) {
    const headline = `${where} names ${missing.id}, which the content no longer holds`;
    // an action with things to choose from shows the missing one as a button; one with none shows only its typed box
    return {headline, fix: missing.hasButtons === false ? `Remove it in the Tool part, under Actions on each animation: take ${missing.id} out of the box "Targets, typed".`
      : `Remove it in the Tool part, under Actions on each animation: tap ${missing.id} (missing).`};
  }
  const fix = "Change it in the Tool part, under Actions on each animation.";
  return missing.id === "" ? {headline: `${where} needs a value for ${missing.slotTitle}`, fix}
    : {headline: `${where}: ${missing.slotTitle} is "${missing.id}", which the content does not hold`, fix};
}
