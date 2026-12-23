// A thing on the picture that an action of an animation brought in (a key put into a hash table, an arrow moved to another object) is picked by
// the action's own path ("animations.0.events.1"). An action whose contract says what such a thing is called (`picked_as: "Arrow from {0} to {1}"`,
// the numbers are its targets) gets a bin in the bar, which takes the action away.
import {readFieldValue, readScenePath, sayItemName} from "./field_pick.js";
import {followStepChange} from "./played_list.js";
import {removeAnimation} from "./project_model.js";

const STEP_PATH = /^animations\.(\d+)\.events\.(\d+)$/;

function readStep(scene, field, actionDict = {}) {
  const found = STEP_PATH.exec(field || "");
  const event = found ? readScenePath(scene, field) : undefined;
  const words = event && actionDict[event.action]?.picked_as;
  return typeof words === "string" ? {at: Number(found[1]), place: Number(found[2]), event, words} : null;
}

// Give me the path of the thing with this id in the content, or "".
function findIdPath(value, id, path = "") {
  if (value === null || typeof value !== "object") {
    return "";
  }
  if (value.id === id && path !== "") {
    return path;
  }
  return Object.entries(value).reduce((found, [key, child]) => found || findIdPath(child, id, path === "" ? key : `${path}.${key}`), "");
}

const sayTarget = (schema, data, target) => sayItemName(schema, data, findIdPath(data, target)) || String(target ?? "nothing");

// Give me what the thing at the path is called in the bar and in a note, or "" for any other path.
export function sayStep(schema, scene, field, actionDict) {
  const step = readStep(scene, field, actionDict);
  return step === null ? "" : step.words.replace(/\{(\d+)\}/g, (_, number) => sayTarget(schema, scene.data, step.event.targets?.[Number(number)]));
}

// Give me the scene without the action that brought the thing in, or null for any other path. An animation left with no action and no words goes too.
export function removeStep(scene, field, actionDict) {
  const step = readStep(scene, field, actionDict);
  if (step === null) {
    return null;
  }
  const animations = scene.animations.map((animation, at) => (at === step.at ? {...animation, events: animation.events.filter((_, place) => place !== step.place)} : animation));
  const left = followStepChange({actions: actionDict}, scene, {...scene, animations});
  const isEmptied = animations[step.at].events.length === 0 && String(animations[step.at].words ?? "").trim() === "";
  return isEmptied ? removeAnimation(left, step.at) : left;
}

// Give me what the arrow of a thing that points to another one is called ("Arrow from user to Ana"): its box holds the other one's id and is
// left empty when that one goes (`held_by`). "" for any other box.
export function sayPointer(schema, data, field, textField, boxSchema) {
  const target = readFieldValue(data, textField);
  return boxSchema?.held_by !== undefined && boxSchema.choose_from !== undefined && target !== undefined
    ? `Arrow from ${sayItemName(schema, data, field)} to ${sayTarget(schema, data, target)}` : "";
}
