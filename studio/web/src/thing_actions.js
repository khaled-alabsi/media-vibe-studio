// What a thing picked on the picture does in one animation: the actions of the tool that can name it, each with whether it names it
// there, and the scene after one is switched on or off. The bar over the picture offers them; the form's buttons do the same.

import {readFieldValue} from "./field_pick.js";
import {sayActionOnOne} from "./menu_words.js";
import {buildNewAction, collectTargetChoices, completeEvent, describeTargetRule, findTargetNumberRule, listActionTargetIds, listFixedTargets,
        listOfferedActions, listTargetCells, listTargetSlots} from "./project_model.js";
import {findPlaceAtMoment, followStepChange, playList} from "./played_list.js";
import {followSaidWords, moveCompanions} from "./talk_rules.js";
import {dropStars} from "./word_sizes.js";

const MARK = "\u0001";                                            // stands round a word of the picked thing, so an id made from it is known again
const LIST_ITEM_PATH = /^(?!animations\.)(.+)\.(\d+)$/;            // an item of a list of the content, never a step of an animation

// Give me a copy of the content in which every word of the thing at `field` is replaced by its own mark, and the way back from a mark.
function markThing(data, field) {
  const marked = structuredClone(data);
  const partList = field.split(".");
  const key = partList.pop();
  const holder = readFieldValue(marked, partList.join("."));
  const thing = holder?.[key];
  if (typeof thing === "string") {
    holder[key] = `${MARK}${MARK}`;
    return {marked, unmark: (id) => id.replaceAll(`${MARK}${MARK}`, thing)};
  }
  const wordDict = {};
  for (const [name, value] of Object.entries(thing || {})) {
    if (typeof value === "string") {
      wordDict[name] = value;
      thing[name] = `${MARK}${name}${MARK}`;
    }
  }
  return {marked, unmark: (id) => Object.entries(wordDict).reduce((words, [name, value]) => words.replaceAll(`${MARK}${name}${MARK}`, value), id)};
}

// Give me the targets that name the thing at `field`, as {id, idKind}: the ids the content's id paths make of it ("cook", "start->check").
function listThingIds(entry, data, field) {
  // a part known by the name of its place ("quadrants{}" for "quadrants.top_left"): that name is its id, once it has words
  const [, holder, key] = /^(\w+)\.(\w+)$/.exec(field) || [];
  const namedKinds = Object.entries(entry.ids || {}).filter(([, idPath]) => idPath === `${holder}{}`).map(([idKind]) => idKind);
  if (namedKinds.length > 0) {
    return data[holder]?.[key] ? namedKinds.map((idKind) => ({id: key, idKind})) : [];
  }
  const {marked, unmark} = markThing(data, field);
  const ownList = collectTargetChoices(entry, marked).filter((choice) => choice.id.includes(MARK));
  // an arrow that starts at a picked box is a thing of its own: only an id made of the picked thing's words alone is its name
  return ownList.filter((choice) => isWholeName(entry, choice, field)).map((choice) => ({id: unmark(choice.id), idKind: choice.idKind}));
}

// Does the id path of this kind of id read the list the thing at `field` stands in? ("nodes[].id" for "nodes.2", "root..id" for "root.children.1")
function isWholeName(entry, choice, field) {
  const idPath = String(entry.ids?.[choice.idKind] || "").split(":")[0];
  const deepStart = idPath.includes("..") ? idPath.slice(0, idPath.indexOf("..")) : null;
  if (deepStart !== null) {
    return field === deepStart || field.startsWith(`${deepStart}.`);
  }
  if (!/\.\d+$/.test(field)) {                                       // a thing that stands alone ("model.id" for "model")
    return idPath.startsWith(`${field}.`);
  }
  const listPath = field.replace(/\.\d+$/, "").replace(/\.\d+\./g, "[].");
  return idPath === `${listPath}[]` || idPath.startsWith(`${listPath}[].`);
}

// Give me the targets by which the action can name the thing at `field`: its number in the list the action counts, its place's fixed name, or its ids.
function findThingTarget(entry, scene, actionName, field, thingIdList, priorEvents) {
  const {data} = scene;
  const offeredList = listActionTargetIds(entry, actionName, data, priorEvents);
  const numberRule = findTargetNumberRule(entry, actionName, data);
  const item = LIST_ITEM_PATH.exec(field);
  if (numberRule) {
    if (!item || numberRule.list !== item[1]) {
      return undefined;
    }
    const place = numberRule.changed_by === undefined ? Number(item[2]) : findPlaceAtMoment(data[item[1]].length, Number(item[2]), priorEvents);
    return place < 0 ? undefined : offeredList.find((id) => id === numberRule.from + place);
  }
  if (listFixedTargets(entry, actionName).includes(field)) {
    return offeredList.find((id) => id === field);
  }
  // an action with no `target_ids` says the kinds it takes in its words ("block ids or the model's id": never a part's)
  const {target_ids: kinds, targets: words} = entry.actions[actionName];
  const isSaid = (idKind) => Object.keys(entry.ids || {}).length === 1 || new RegExp(`\\b${idKind.replace(/_/g, " ")}`).test(String(words));
  const nameList = thingIdList.filter(({idKind}) => (kinds === undefined ? isSaid(idKind) : [kinds].flat().includes(idKind))).map(({id}) => id);
  return nameList.length === 1 ? offeredList.find((id) => String(id) === nameList[0]) : undefined;      // two names for one thing (a request and its answer): the form asks which
}

// Give me the target that names the cell of a grid at `field` ("values.1.2") for an action that may name one (`target_cells`): its row and its column joined
// ("South|Jul"); undefined for any other thing or action.
function findCellTarget(entry, data, actionName, field) {
  const [, gridKey, row, column] = /^(\w+)\.(\d+)\.(\d+)$/.exec(field) || [];
  const grid = entry.dataSchema?.properties?.[gridKey]?.grid_of;
  const cells = grid ? listTargetCells(entry, actionName, data) : null;
  const rule = entry.actions[actionName].target_cells;
  const isOfGrid = cells !== null && rule.rows === `${grid.rows}[]` && rule.columns === `${grid.columns}[]`;
  const [rowName, columnName] = isOfGrid ? [data[grid.rows][Number(row)], data[grid.columns][Number(column)]] : [];
  return rowName === undefined || columnName === undefined ? undefined : `${rowName}${cells.join}${columnName}`;
}

// Can one thing alone be the target of this action? Not of one that takes typed values, two different things ("a card, then a column"),
// at least two, or the steps of a way.
function takesOneThing(entry, actionName, data) {
  const action = entry.actions[actionName];
  const {need, isAnything} = describeTargetRule(entry, actionName, data);
  const isTyped = need === "values" && findTargetNumberRule(entry, actionName, data) === null;
  const isUnnamed = isAnything && listFixedTargets(entry, actionName).length === 0;      // "anything" with names of its own (a chapter's line) takes those
  return need !== "none" && !isTyped && !isUnnamed &&listTargetSlots(entry, actionName, data).length === 0
    && !/\bthen\b/.test(String(action.targets || "")) && !(action.min_targets > 1) && action.path_through === undefined;
}

// Give me the events played before the ones of the animation at `place`.
const listEarlierEvents = (scene, place) => scene.animations.slice(0, place).flatMap((animation) => animation.events || []);

// Does the event name the target? An action that may be left without one then means all of them.
function isNamed(entry, data, event, target) {
  const targetList = event.targets || [];
  return targetList.length === 0 ? describeTargetRule(entry, event.action, data).need === "optional" : targetList.some((id) => String(id) === String(target));
}

// ---- the steps on a thing known by its place in a list (`on_picked` of an action: {"list": "values", "words": "Swap it with {other}"}) ----

// Give me the places among an action's `target_slots` that count this list.
const listPlaceSlots = (slotList, listKey) => slotList.flatMap((slot, at) => (slot.positions?.list === listKey ? [at] : []));

// Give me the targets that make the step about the thing at `at`, or null when there is no other thing for its other place: that is the next one, or
// the one before the last. A named arrow is one not in the scene yet, else the one used last.
function buildStepTargets(scene, action, listKey, at, values) {
  const slotList = action.target_slots || [];
  const placeSlots = listPlaceSlots(slotList, listKey);
  const other = at + 1 < values.length ? at + 1 : at - 1;
  if (placeSlots.length > 1 && other < 0) {
    return null;
  }
  const usedList = scene.animations.flatMap((animation) => animation.events || []).filter((event) => event.action === action.name).map((event) => event.targets?.[0]);
  return slotList.map((slot, slotAt) => {
    if (placeSlots.includes(slotAt)) {
      return (slot.positions.from ?? 0) + (slotAt !== placeSlots[0] ? other : action.on_picked.is_after ? at + 1 : at);
    }
    return Array.isArray(slot.names) ? slot.names.find((name) => !usedList.includes(name)) ?? usedList.at(-1) : slot.text ? usedList.at(-1) ?? slot.default ?? "here" : slot.default ?? "new";
  });
}

// Give me the steps the picked thing of a list can take in the animation at `place`, as {action, label, isOn, eventPlace?, targets?}: `eventPlace` is the
// step that is there, `targets` those of the one to add. A step that brings a new thing in (`adds`) is never on: a second one adds another.
function listStepActions(entry, scene, place, field) {
  const [, listKey, index] = LIST_ITEM_PATH.exec(field) || [];
  const startList = scene.data[listKey];
  const events = scene.animations[place].events || [];
  const readMoment = (eventPlace) => {
    const played = [...listEarlierEvents(scene, place), ...events.slice(0, eventPlace)];
    return {at: findPlaceAtMoment(startList.length, Number(index), played), values: playList(startList, played)};
  };
  return listOfferedActions(entry, scene.data).flatMap((name) => {
    const action = {...entry.actions[name], name};
    const rule = action.on_picked;
    if (rule?.at_numbers) {      // a step at the place a dot holds itself, [across, up]: its first places are the dot's numbers
      const spot = String(listKey).replace(/\.\d+(?=\.)/g, "") === rule.list ? readFieldValue(scene.data, field) : undefined;
      const eventPlace = spot === undefined ? -1 : events.findIndex((event) => event.action === name && spot.every((value, at) => event.targets?.[at] === value));
      const targets = spot && (action.target_slots || []).map((slot, at) => spot[at] ?? slot.default ?? "New");
      return spot === undefined ? [] : [{action: name, label: rule.words, isOn: eventPlace >= 0, ...(eventPlace >= 0 ? {eventPlace} : {targets})}];
    }
    if (listKey === undefined || rule?.list !== listKey) {
      return [];
    }
    if (rule.at_shares) {        // a step that names the thing and places on an axis (a curve's tangent at x): the places start at shares of the axis
      const thing = startList[Number(index)];
      const [from, to] = thing.domain ?? scene.data[rule.range] ?? [0, 1];
      const eventPlace = events.findIndex((event) => event.action === name && event.targets?.[0] === thing.id);
      const targets = [thing.id, ...rule.at_shares.map((share) => Number((from + share * (to - from)).toPrecision(2)))];
      return [{action: name, label: rule.words, isOn: eventPlace >= 0, ...(eventPlace >= 0 ? {eventPlace} : {targets})}];
    }
    const placeSlots = listPlaceSlots(action.target_slots || [], listKey);
    const isAtEnd = ({at, values}) => rule.only === undefined || at === (rule.only === "last" ? values.length - 1 : 0);
    const say = (targets, {at, values}) => rule.words.replace("{other}", values[placeSlots.map((slotAt) => targets[slotAt]).find((target) => target !== at)] ?? "nothing")
      .replace(/\{(\d+)\}/g, (_, slotAt) => targets[Number(slotAt)]);
    const isAbout = (event, moment) => moment.at >= 0 && isAtEnd(moment) && (placeSlots.length === 0 || placeSlots.some((slotAt) => event.targets?.[slotAt] === moment.at));
    const eventPlace = rule.adds ? -1 : events.findIndex((event, eventAt) => event.action === name && isAbout(event, readMoment(eventAt)));
    if (eventPlace >= 0) {
      return [{action: name, label: say(events[eventPlace].targets || [], readMoment(eventPlace)), isOn: true, eventPlace}];
    }
    const moment = readMoment(events.length);
    const targets = moment.at >= 0 && isAtEnd(moment) ? buildStepTargets(scene, action, listKey, moment.at, moment.values) : null;
    return targets === null ? [] : [{action: name, label: say(targets, moment), isOn: false, targets}];
  });
}

// Give me what the thing at `field` can do in the animation at `place`, in the order of the tool's menu, as {action, label, target, isOn}; the steps on
// a thing known by its place come after them, as `listStepActions` gives them.
export function listThingActions(entry, scene, place, field) {
  const events = scene.animations[place]?.events;
  if (/^animations\./.test(field) || readFieldValue(scene.data, field) === undefined || scene.animations[place] === undefined) {
    return [];
  }
  const thingIdList = listThingIds(entry, scene.data, field);
  // a thing known by its place is named by the place it has when the action plays: at the last action of that name, else after all of them
  const readPrior = (action) => {
    const lastPlace = (events || []).findLastIndex((event) => event.action === action);
    return [...listEarlierEvents(scene, place), ...(events || []).slice(0, lastPlace < 0 ? undefined : lastPlace)];
  };
  // an action on something the thing may lack (`needs_box: "src"`: play a side's recording) is offered while the thing holds it
  const holdsNeededBox = (action) => entry.actions[action].needs_box === undefined || readFieldValue(scene.data, `${field}.${entry.actions[action].needs_box}`) !== undefined;
  const nameActions = listOfferedActions(entry, scene.data).filter((action) => takesOneThing(entry, action, scene.data) && holdsNeededBox(action)).flatMap((action) => {
    const target = findCellTarget(entry, scene.data, action, field) ?? findThingTarget(entry, scene, action, field, thingIdList, readPrior(action));
    const label = sayActionOnOne(entry.name, action, entry.actions[action]);
    return target === undefined ? [] : [{action, label, target,
                                         isOn: (events || []).some((event) => event.action === action && isNamed(entry, scene.data, event, target))}];
  });
  return [...nameActions, ...listStepActions(entry, scene, place, field)];
}

// Give me the choices the bar offers for what the thing does in the animation at `place`: the setting its action names (`picked_field: "motion"`: how a part
// moves), as `listPickedChoices` gives them, each with the path of the setting in the scene.
export function listActionChoices(entry, scene, place, field) {
  return listThingActions(entry, scene, place, field).flatMap(({action, target}) => {
    const key = entry.actions[action].picked_field;
    const at = key === undefined ? -1 : (scene.animations[place].events || []).findIndex((event) => event.action === action && (event.targets || []).includes(target));
    if (at < 0) {
      return [];
    }
    const box = entry.actions[action].event_fields[key];
    return [{path: `animations.${place}.events.${at}.${key}`, title: box.title, value: scene.animations[place].events[at][key] ?? box.default,
             optionList: box.enum.map((value) => ({value, label: box.enum_titles?.[value] ?? value}))}];
  });
}

// Does an action of the animation name the thing at `field` itself (one that stands for all things does not)?
const isNamedIn = (entry, scene, place, field, action) => {
  const target = listThingActions(entry, scene, place, field).find((each) => each.action === action)?.target;
  return target !== undefined && (scene.animations[place].events || []).some((event) => event.action === action && (event.targets || []).some((id) => String(id) === String(target)));
};

// Give me the other animations the picked thing can be moved to from the one at `place`, as {action, placeList}: the one action that names it there,
// and every animation where that action does not name it yet. null when none or several name it there, since then it is not clear what moves.
export function listOtherAnimations(entry, scene, place, field) {
  const onList = listThingActions(entry, scene, place, field).filter(({action, target}) => target !== undefined && isNamedIn(entry, scene, place, field, action));
  if (onList.length !== 1) {
    return null;
  }
  const [{action}] = onList;
  const isOffered = (at) => listThingActions(entry, scene, at, field).some((each) => each.action === action);      // a node taken out before has no place there
  const placeList = scene.animations.flatMap((_, at) => (at === place || isNamedIn(entry, scene, at, field, action) || !isOffered(at) ? [] : [at]));
  return placeList.length > 0 ? {action, placeList} : null;
}

// Give me where the thing at `field` comes in, as {action, place, placeList}: the first animation with an action that names it (or all things of its
// kind), and the animations it can be moved to from there. null for a thing no action names.
export function findComingIn(entry, scene, field) {
  for (const [place, animation] of scene.animations.entries()) {
    const found = (animation.events || []).length > 0
      && listThingActions(entry, scene, place, field).find((each) => each.isOn && !entry.actions[each.action].on_picked?.at_numbers && !entry.actions[each.action].on_picked?.at_shares);      // a dot is there before its note, a curve before its tangent
    if (found) {
      const other = listOtherAnimations(entry, scene, place, field);
      return {action: found.action, place, placeList: other?.action === found.action ? other.placeList : []};
    }
  }
  return null;
}

// Give me the animation in which a thing moved in its list from `field` to `newField` comes in now, or null when the move left its turn where it was.
export function findMovedTurn(entry, before, after, field, newField) {
  const place = findComingIn(entry, after, newField)?.place ?? null;
  return place === (findComingIn(entry, before, field)?.place ?? null) ? null : place;
}

// Give me the words of the bar's button for what a thing does: in the animation on the screen (`number`), or that it is there since an earlier one or
// comes in with a later one (`comesIn`, null when no action names it). A thing that stands on the picture from the start (`isThereFromStart`: a box on a
// shelf) comes in with no animation: it has its turn in one, or none yet.
export function sayMoment({number, comesIn, doesSomething, isThereFromStart}) {
  if (doesSomething) {
    return `In animation ${number}`;
  }
  if (isThereFromStart) {
    return comesIn ? `Its turn: animation ${comesIn}` : "No turn yet";
  }
  if (!comesIn || comesIn === number) {
    return `In animation ${number}`;
  }
  return comesIn < number ? `Here since animation ${comesIn}` : `Comes in animation ${comesIn}`;
}

// Give me the first line of the menu under that button: whose actions it offers and in which animation, which is the one on the screen and not always
// the one the button names.
export function sayMenuTitle(name, {number, comesIn, doesSomething, isThereFromStart}) {
  if (doesSomething || !comesIn || comesIn === number) {
    return `What “${name}” does in animation ${number}`;
  }
  const moment = isThereFromStart ? "has its turn in" : comesIn < number ? "is here since" : "comes in with";
  return `“${name}” ${moment} animation ${comesIn}. In animation ${number} it can:`;
}

// Do the things of the list the path belongs to stand on the picture without an action of their own: from the start (`there_from_start` on the
// list), or since the one `show` that brings everything in (a flow's boxes, the bars of a race)?
export function isThereFromStart(entry, field) {
  const listKey = LIST_ITEM_PATH.exec(field)?.[1];
  return entry.dataSchema?.properties?.[listKey]?.there_from_start === true || (listKey !== undefined && entry.actions?.show?.targets === "none");
}

// Give me the event of the animation at `to` whose one thing is given back in exchange when another is moved there; undefined when nothing is.
function findExchangedEvent(entry, scene, action, to) {
  const goal = (scene.animations[to].events || []).findLast((event) => event.action === action);
  return goal !== undefined && describeTargetRule(entry, action, scene.data).maxTargets === 1 ? goal : undefined;
}

// Give me the name of the thing that comes back from the animation at `to` when another is moved there by the action, "" when none does.
export function findExchangedName(entry, scene, action, to) {
  const id = findExchangedEvent(entry, scene, action, to)?.targets?.[0];
  const rule = findTargetNumberRule(entry, action, scene.data);
  const counted = id !== undefined && rule?.list ? scene.data[rule.list]?.[id - (rule.from ?? 0)] : undefined;      // a stop named by its number
  const countedName = typeof counted === "object" ? counted?.[entry.dataSchema.properties[rule.list].shown_text] : counted;
  const partTitle = entry.dataSchema?.properties?.[id]?.title;      // a part of the content named by its key ("photo") is said by its box
  return id === undefined ? "" : partTitle ? partTitle : countedName !== undefined ? dropStars(String(countedName)) : dropStars(collectTargetChoices(entry, scene.data).find((choice) => String(choice.id) === String(id))?.label ?? id);
}

// Give me the scene with the thing at `field` named by the action in the animation at `to` and no longer in the one at `from`. An action that holds
// one thing gives the one it holds there back in exchange; the voice's words go along with a bubble they read.
export function moveThingAction(entry, scene, field, action, from, to) {
  const target = listThingActions(entry, scene, from, field).find((each) => each.action === action)?.target;
  const isMoved = (event) => event.action === action && (event.targets || []).some((id) => String(id) === String(target));
  const source = (scene.animations[from]?.events || []).find(isMoved);
  if (target === undefined || !source || !scene.animations[to] || to === from) {
    return scene;
  }
  const goalList = scene.animations[to].events || [];
  const goalPlace = goalList.findLastIndex((event) => event.action === action);
  const goal = goalList[goalPlace];
  const {maxTargets} = describeTargetRule(entry, action, scene.data);
  const isExchange = findExchangedEvent(entry, scene, action, to) !== undefined;
  const keptTargets = isExchange ? goal.targets : source.targets.filter((id) => String(id) !== String(target));
  const newTarget = listThingActions(entry, scene, to, field).find((each) => each.action === action)?.target ?? target;      // its place there, when it is known by one
  const leftList = scene.animations[from].events.flatMap((event) => (event !== source ? [event] : keptTargets.length > 0 ? [{...event, targets: keptTargets}] : []));
  const isJoined = goal !== undefined && !isExchange && (maxTargets === undefined || goal.targets.length < maxTargets);
  const takenList = isExchange || isJoined
    ? goalList.map((event, at) => (at === goalPlace ? {...event, targets: isExchange ? [newTarget] : [...event.targets, newTarget]} : event)) : [...goalList, {...source, targets: [newTarget]}];
  const movedList = scene.animations.map((animation, at) => (at === from ? {...animation, events: leftList} : at === to ? {...animation, events: takenList} : animation));
  return followSaidWords(entry, scene, {...scene, animations: moveCompanions(entry, scene.animations, movedList)});
}

// Give me the note for `toggleThingAction`: the action came to the thing (`name`), left it, or went over to it from the one thing it held before.
export function sayToggled(entry, scene, place, field, action, name) {
  const {label, isOn} = listThingActions(entry, scene, place, field).find((each) => each.action === action);
  const heldName = isOn ? "" : findExchangedName(entry, scene, action, place);
  const where = isOn ? `taken out of animation ${place + 1}` : heldName ? `in animation ${place + 1}, in place of ${heldName}` : `added to animation ${place + 1}`;
  return `${name}: "${label}" ${where}`;
}

// Give me the scene with the action switched on for the thing at `field` in the animation at `place`, or off when it names it there. On: it
// joins the last action of that name, takes the place of the one thing an action holds, or gets an action of its own. Off: an action left
// with nothing goes, and one that stood for all keeps all the others.
export function toggleThingAction(entry, scene, place, field, action) {
  const found = listThingActions(entry, scene, place, field).find((each) => each.action === action);
  if (!found) {
    return scene;
  }
  const {data} = scene;
  const {target, isOn} = found;
  const events = scene.animations[place].events || [];
  const writeEvents = (next) => ({...scene, animations: scene.animations.map((animation, at) => (at === place ? {...animation, events: next} : animation))});
  if (entry.actions[action].on_picked) {      // a step on the thing's place: the later ones go on naming the same things
    return followStepChange(entry, scene, writeEvents(isOn ? events.filter((_, at) => at !== found.eventPlace) : [...events, {action, targets: found.targets}]));
  }
  if (isOn) {
    return writeEvents(events.flatMap((event) => {
      if (event.action !== action || !isNamed(entry, data, event, target)) {
        return [event];
      }
      const heldList = (event.targets || []).length > 0 ? event.targets : listActionTargetIds(entry, action, data, listEarlierEvents(scene, place));
      const keptList = heldList.filter((id) => String(id) !== String(target));
      return keptList.length > 0 ? [{...event, targets: keptList}] : [];
    }));
  }
  const {maxTargets} = describeTargetRule(entry, action, data);
  const lastPlace = events.findLastIndex((event) => event.action === action);
  const last = events[lastPlace];
  if (last && (maxTargets === undefined || last.targets.length < maxTargets || maxTargets === 1)) {
    const targets = maxTargets === 1 ? [target] : [...last.targets, target];
    return writeEvents(events.map((event, at) => (at === lastPlace ? {...event, targets} : event)));
  }
  const priorEvents = [...listEarlierEvents(scene, place), ...events];
  const made = {...buildNewAction(action, entry.actions[action].targets, [target], true), targets: [target]};
  return writeEvents([...events, completeEvent(entry, data, made, undefined, priorEvents)]);
}
