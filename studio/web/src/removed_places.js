// The actions that name the things of a list by their number (the stops of an agenda, the cells of an array) after things of that list were
// taken away: an action of a thing that went goes with it, and every other number still names the thing it named before.

// Give me where `oldList` lost items in one run, as {start, count}, or null when it did not only lose them.
function findLostRun(oldList, newList) {
  const [oldText, newText] = [oldList, newList].map((list) => list.map((item) => JSON.stringify(item)));
  const count = oldText.length - newText.length;
  if (count <= 0) {
    return null;
  }
  const firstChanged = newText.findIndex((text, place) => text !== oldText[place]);
  const start = firstChanged < 0 ? newText.length : firstChanged;
  return newText.slice(start).every((text, place) => text === oldText[start + count + place]) ? {start, count} : null;
}

// Give me the contract's rule by which the target at `place` of this action counts the things of the list, or null: its `target_numbers` hold for
// every target, its `target_slots` each for one. A list that grows while the scene plays (`changed_by`) is followed by its tool's own rule (tool_rules.js).
function findCountRule(action, listKey, place) {
  const rule = action?.target_slots ? action.target_slots[place]?.positions : action?.target_numbers;
  return rule?.list === listKey && rule.changed_by === undefined ? rule : null;
}

// Give me the event with each number that counts `listKey` followed, or null when it goes. An action whose places each mean something else
// needs all of them; one that lights several things keeps the others.
function followEvent(action, event, listKey, {start, count}) {
  const targets = (event.targets || []).map((target, place) => {
    const rule = findCountRule(action, listKey, place);
    if (rule === null || typeof target !== "number") {
      return target;
    }
    const oldPlace = target - (rule.from ?? 0);
    return oldPlace < start ? target : oldPlace < start + count ? undefined : target - count;
  });
  const keptTargets = targets.filter((target) => target !== undefined);
  if (keptTargets.length === targets.length) {
    return {...event, ...(event.targets ? {targets} : {})};
  }
  return action.target_slots || keptTargets.length === 0 ? null : {...event, targets: keptTargets};
}

// Give me the scene whose actions follow the things that `data` no longer holds, for every list an action counts by number.
export function followRemovedPlaces(entry, scene, data) {
  const animations = Object.keys(entry.dataSchema?.properties || {}).reduce((held, listKey) => {
    const [oldList, newList] = [scene.data?.[listKey], data?.[listKey]];
    const lostRun = Array.isArray(oldList) && Array.isArray(newList) ? findLostRun(oldList, newList) : null;
    return lostRun === null ? held : held.map((animation) => ({...animation, events: (animation.events || [])
      .map((event) => followEvent(entry.actions?.[event.action], event, listKey, lostRun)).filter((event) => event !== null)}));
  }, scene.animations);
  return animations === scene.animations ? scene : {...scene, animations};
}
