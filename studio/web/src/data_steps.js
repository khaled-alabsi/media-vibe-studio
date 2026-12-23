// The steps a tool keeps in its content and not in its animations (a picture's hop, a person's walk): what the bar over the picture offers for the picked
// thing, and the scene after one is switched on or off. The list that holds them says how, by its `data_steps`:
//   {"thing": "who", "kind": "do", "kinds": {"people": ["walk", "wave"], "objects": ["drive"]},      the boxes that name the thing and what it does, and what the things of each list can do
//    "only_if": {"objects": {"model": ["car-taxi"]}},                                                 only things with one of these choices do any of it
//    "goes": {"kinds": ["walk", "drive"], "box": "to", "at": ["x", "z"], "step": [4, 2]},             the kinds that go to a place, its box, the thing's own place and how far one step goes
//    "words": {"kinds": ["say"], "box": "text"},                                                       the kinds that show words
//    "one_at_a_time": true}                                                                            a thing does one after the other, so a new step starts later in its animation

import {readFieldValue} from "./field_pick.js";
import {sayChoice} from "./menu_words.js";
import {resolveNumberLimits} from "./schema_rules.js";

const NEW_WORDS = "New";
const STEP_SHARES = [1, 0.6];            // a way that is not free is tried again with a shorter step
const DIRECTIONS = [[1, 0], [-1, 0], [0, 1], [0, -1]];
const TAG_ROOM_SHARE = 0.4;              // room under a thing for its name, as a share of its height
const POINT_ROOM = 1;                    // the room round a thing with no width and height of its own (a person, in metres)

// Is this the name of an action that is a step of the content ("moves:walk"), never one of an animation?
export const isDataStep = (action) => String(action).includes(":");

const listStepLists = (schema) => Object.entries(schema?.properties || {}).filter(([, field]) => field.data_steps !== undefined).map(([listKey, field]) => ({listKey, field, rule: field.data_steps}));

const readNames = (step, rule) => [step[rule.thing] ?? []].flat();
const readKind = (step, rule, itemSchema) => step[rule.kind] ?? itemSchema.properties[rule.kind].default;

// Give me the thing at `field` with the list it stands in, or null for one that takes no steps of this rule.
function findStepThing(rule, data, field) {
  const [, thingList] = /^(\w+)\.\d+$/.exec(field) || [];
  const thing = rule.kinds[thingList] && readFieldValue(data, field);
  const needed = Object.entries(rule.only_if?.[thingList] || {});
  return thing?.id !== undefined && needed.every(([key, valueList]) => valueList.includes(thing[key])) ? {thing, thingList} : null;
}

// Give me what the thing at `field` can do in the animation at `place`, as {action, label, isOn}, in the order the contract names it.
export function listDataSteps(entry, scene, place, field) {
  return listStepLists(entry.dataSchema).flatMap(({listKey, field: listSchema, rule}) => {
    const found = findStepThing(rule, scene.data, field);
    if (!found) {
      return [];
    }
    const stepList = scene.data[listKey] || [];
    const isFull = stepList.length >= (listSchema.maxItems ?? Infinity);
    const kindBox = listSchema.items.properties[rule.kind];
    return rule.kinds[found.thingList].map((kind) => ({
      action: `${listKey}:${kind}`, label: sayChoice(kindBox, kind),
      isOn: stepList.some((step) => step.animation === place + 1 && readKind(step, rule, listSchema.items) === kind && readNames(step, rule).includes(found.thing.id)),
    })).filter(({isOn}) => isOn || !isFull);
  });
}

// Give me the place a thing stands at once the animation at `place` is over: the end of its last way, else its own place.
function findStandingPlace(rule, stepList, thing, place) {
  const wayList = stepList.filter((step) => readNames(step, rule).includes(thing.id) && Array.isArray(step[rule.goes.box]) && step.animation <= place + 1)
    .sort((first, second) => first.animation - second.animation || (first.start ?? 0) - (second.start ?? 0));
  return wayList.at(-1)?.[rule.goes.box] ?? rule.goes.at.map((key) => thing[key]);
}

// Give me where one step takes the thing: to the side, else up or down, inside the frame or the place, and over no other thing where there is such a way.
function findStepEnd(entry, rule, data, stepList, {thing, thingList}, place, frame) {
  const {at: placeKeys, step} = rule.goes;
  const from = findStandingPlace(rule, stepList, thing, place);
  const boxes = entry.dataSchema.properties[thingList].items.properties;
  const limitList = placeKeys.map((key) => resolveNumberLimits(boxes[key], data, 0, frame, thing));
  const readRoom = (one) => [one.width ?? POINT_ROOM, one.height ?? POINT_ROOM].map((size) => size / 2);
  const room = readRoom(thing);
  const otherList = Object.keys(rule.kinds).flatMap((listKey) => data[listKey] || []).filter((other) => other.id !== thing.id)
    .map((other) => ({at: findStandingPlace(rule, stepList, other, place), room: readRoom(other), under: (other.label || other.name) && other.height ? other.height * TAG_ROOM_SHARE : 0}));
  const endList = STEP_SHARES.flatMap((share) => DIRECTIONS.map((direction) => from.map((value, axis) => Math.round((value + direction[axis] * step[axis] * share) * 10) / 10)));
  const isInside = (end) => end.every((value, axis) => value >= (limitList[axis].minimum ?? -Infinity) && value <= (limitList[axis].maximum ?? Infinity));
  const isWayFree = (end) => otherList.every((other) => [0, 1].some((axis) => {
    const [low, high] = [Math.min(from[axis], end[axis]) - room[axis], Math.max(from[axis], end[axis]) + room[axis]];
    return other.at[axis] - other.room[axis] >= high || other.at[axis] + other.room[axis] + (axis === 1 ? other.under : 0) <= low;
  }));
  const insideList = endList.filter(isInside);
  return insideList.find(isWayFree) ?? insideList[0] ?? from.map((value, axis) => Math.min(limitList[axis].maximum ?? value, Math.max(limitList[axis].minimum ?? value, value)));
}

// Give me the scene with the step switched on for the thing at `field` in the animation at `place`, or off when it does it there. A way takes the place of
// another way of that thing in the same animation and goes to the same place. `frame` ([width, height]) is the project's.
export function toggleDataStep(entry, scene, place, field, action, frame) {
  const [listKey, kind] = action.split(":");
  const listSchema = entry.dataSchema.properties[listKey];
  const rule = listSchema.data_steps;
  const {data} = scene;
  const stepList = data[listKey] || [];
  const found = findStepThing(rule, data, field);
  const {thing} = found;
  const isOwn = (step) => step.animation === place + 1 && readNames(step, rule).includes(thing.id);
  const isKind = (step, kindList) => kindList.includes(readKind(step, rule, listSchema.items));
  const write = (next) => ({...scene, data: {...data, [listKey]: next}});

  // 1. Off: the step goes, and one that several things take leaves only this one out.
  if (stepList.some((step) => isOwn(step) && isKind(step, [kind]))) {
    return write(stepList.flatMap((step) => {
      if (!isOwn(step) || !isKind(step, [kind])) {
        return [step];
      }
      const leftList = readNames(step, rule).filter((id) => id !== thing.id);
      return leftList.length === 0 ? [] : [{...step, [rule.thing]: leftList.length === 1 ? leftList[0] : leftList}];
    }));
  }

  // 2. Another way in the same animation: it goes to the same place in the other manner.
  const isWay = rule.goes?.kinds.includes(kind);
  const wayAt = isWay ? stepList.findIndex((step) => isOwn(step) && isKind(step, rule.goes.kinds) && readNames(step, rule).length === 1) : -1;
  if (wayAt >= 0) {
    return write(stepList.map((step, at) => (at === wayAt ? {...step, [rule.kind]: kind} : step)));
  }

  // 3. A new step, after the ones the thing takes in this animation where it takes one at a time.
  const lastStart = rule.one_at_a_time ? Math.max(...stepList.filter(isOwn).map((step) => step.start ?? 0)) : -Infinity;
  const made = {[rule.thing]: thing.id, animation: place + 1, ...(lastStart === -Infinity ? {} : {start: Math.round((lastStart + 1) * 50) / 100}), [rule.kind]: kind,
                ...(isWay ? {[rule.goes.box]: findStepEnd(entry, rule, data, stepList, found, place, frame)} : {}),
                ...(rule.words?.kinds.includes(kind) ? {[rule.words.box]: NEW_WORDS} : {})};
  return write([...stepList, made]);
}

// Give me the path of the box that holds the words of a step just switched on ("moves.3.text"), or "" for a step with none.
export function findDataStepWords(entry, scene, place, field, action) {
  const [listKey, kind] = action.split(":");
  const {data_steps: rule, items} = entry.dataSchema.properties[listKey];
  const thing = readFieldValue(scene.data, field);
  const stepAt = (scene.data[listKey] || []).findLastIndex((step) => step.animation === place + 1 && readKind(step, rule, items) === kind && readNames(step, rule).includes(thing?.id));
  return stepAt >= 0 && rule.words?.kinds.includes(kind) ? `${listKey}.${stepAt}.${rule.words.box}` : "";
}

// Give me the words for the note and for Undo: 'Cup: "Spin" added to animation 2'.
export function sayDataStep(entry, scene, place, field, action, name) {
  const {label, isOn} = listDataSteps(entry, scene, place, field).find((each) => each.action === action);
  return `${name}: "${label}" ${isOn ? "taken out of" : "added to"} animation ${place + 1}`;
}

// Give me the steps that went because the thing that took them went, as [{label, animation}]: a step taken out by itself is no loss to tell of.
export function listLostDataSteps(schema, before, data) {
  return listStepLists(schema).flatMap(({listKey, field, rule}) => {
    const readIds = (content) => new Set(Object.keys(rule.kinds).flatMap((key) => (content?.[key] || []).map((thing) => thing.id)));
    const [oldIds, ids] = [readIds(before), readIds(data)];
    const isGone = (step) => readNames(step, rule).length > 0 && readNames(step, rule).every((id) => oldIds.has(id) && !ids.has(id));
    return (before?.[listKey] || []).filter(isGone).map((step) => ({label: sayChoice(field.items.properties[rule.kind], readKind(step, rule, field.items)), animation: step.animation}));
  });
}

// Does something of the content itself happen in the animation with this number (a picture hops, a place fades in, the camera moves)?
export function hasDataStep(data, number) {
  return Object.values(data || {}).some((list) => Array.isArray(list) && list.some((item) => item?.animation === number));
}
