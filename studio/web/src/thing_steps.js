// What a person of the content does while an animation is spoken, for the bar over the picture: whether they say its line (`are_speakers` on the
// list of people: the hosts' cast), and the boxes of their step in it (`steps_of: {list: "cast", by: "who", at: "animation", boxes: ["feeling", "move"]}`).
import {readFieldSchema, readFieldValue} from "./field_pick.js";
import {sayChoice} from "./menu_words.js";

const isAtStart = (step) => !step.start;                          // a step further into the animation is another moment of it

// Give me the people of the content who can say an animation, as {value, label}; none for a tool whose people do not speak.
export function listSpeakers(entry, data) {
  return Object.entries(entry?.dataSchema?.properties || {}).filter(([, field]) => field.are_speakers === true)
    .flatMap(([listKey, field]) => (Array.isArray(data?.[listKey]) ? data[listKey] : []).map((name) => ({value: name, label: sayChoice(field.items, name)})));
}

// Give me the name by which the picked thing at `field` ("cast.0") speaks, or "" for a thing that does not.
export function findSpeakerOfThing(entry, data, field) {
  const found = /^(\w+)\.\d+$/.exec(field);
  return found && entry.dataSchema.properties?.[found[1]]?.are_speakers === true ? String(readFieldValue(data, field) ?? "") : "";
}

// Give me the list of steps that say what the items of the picked thing's list do, as {listKey, rule}; null when there is none.
function findStepList(entry, field) {
  const thingList = /^(\w+)\.\d+$/.exec(field)?.[1];
  const found = Object.entries(entry.dataSchema?.properties || {}).find(([, each]) => thingList !== undefined && each.steps_of?.list === thingList);
  return found ? {listKey: found[0], rule: found[1].steps_of} : null;
}

// Give me the boxes of the step the thing at `field` takes at the start of the animation at `place`, as {key, title, value, optionList}; `value` is ""
// where it goes on as before.
export function listThingSteps(entry, scene, place, field) {
  const steps = findStepList(entry, field);
  if (!steps) {
    return [];
  }
  const {listKey, rule} = steps;
  const name = readFieldValue(scene.data, field);
  const step = (scene.data[listKey] || []).find((each) => each[rule.by] === name && each[rule.at] === place + 1 && isAtStart(each));
  return rule.boxes.map((key) => {
    const box = readFieldSchema(entry.dataSchema, `${listKey}.0.${key}`);
    return {key, title: box.title, value: step?.[key] ?? "", optionList: box.enum.map((choice) => ({value: choice, label: sayChoice(box, choice)}))};
  });
}

// Give me the scene with one box of that step written, or emptied (""); a step left with nothing to do goes.
export function writeThingStep(entry, scene, place, field, key, value) {
  const steps = findStepList(entry, field);
  if (!steps) {
    return scene;
  }
  const {listKey, rule} = steps;
  const name = readFieldValue(scene.data, field);
  const stepList = scene.data[listKey] || [];
  const at = stepList.findIndex((each) => each[rule.by] === name && each[rule.at] === place + 1 && isAtStart(each));
  const {[key]: _, ...others} = at < 0 ? {[rule.at]: place + 1, [rule.by]: name} : stepList[at];
  const written = value === "" ? others : {...others, [key]: value};
  const isIdle = Object.keys(written).every((each) => [rule.at, rule.by, "start"].includes(each));
  const next = at < 0 ? [...stepList, ...(isIdle ? [] : [written])] : stepList.flatMap((each, index) => (index !== at ? [each] : isIdle ? [] : [written]));
  return {...scene, data: {...scene.data, [listKey]: next}};
}
