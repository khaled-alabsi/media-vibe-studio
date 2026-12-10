// A thing a tool's page drew and marked with the path of its item in the scene's data ("nodes.2", "centre.children.1"):
// read its words, write them, or remove the item, each giving new data and leaving the old as it was.

// Give me the parts of a dotted path, list places as numbers: "nodes.2.label" is ["nodes", 2, "label"].
import {followPlaces} from "./schema_rules.js";

function splitPath(path) {
  return String(path).split(".").filter((part) => part !== "").map((part) => (/^\d+$/.test(part) ? Number(part) : part));
}

// Give me the value the data holds at the path, or undefined when it holds none there.
export function readFieldValue(data, path) {
  let value = data;
  for (const part of splitPath(path)) {
    if (value === null || typeof value !== "object") {
      return undefined;
    }
    value = value[part];
  }
  return value;
}

// Give me a copy of `node` with `change` applied to what it holds at the parts; the parts it does not reach stay the same objects.
function changeAt(node, partList, change) {
  if (partList.length === 0) {
    return change(node);
  }
  const [part, ...restList] = partList;
  const holder = Array.isArray(node) ? [...node] : {...(node || {})};
  holder[part] = changeAt(holder[part], restList, change);
  return holder;
}

// Give me the data with the value at the path set to `value`.
export function writeFieldValue(data, path, value) {
  return changeAt(data, splitPath(path), () => value);
}

// A path that starts with "animations." ("animations.1.events.0.at_x", a point a step of the animations names) is a place in
// the scene's animation steps; any other path is a place in the scene's data. No tool's data holds a field of that name.
const ANIMATION_PATH = /^animations\./;

// Give me the place of the animation a path names ("animations.2.events.0" is 2), or -1 for a path into the data.
export function readAnimationPlace(path) {
  const found = /^animations\.(\d+)(\.|$)/.exec(String(path));
  return found ? Number(found[1]) : -1;
}

// Give me the value the scene holds at the path: in its animation steps or in its data.
export function readScenePath(scene, path) {
  return ANIMATION_PATH.test(path) ? readFieldValue({animations: scene.animations}, path) : readFieldValue(scene.data, path);
}

// Give me the scene with each value of `valueByPath` ({path: value}) written at its path; the data or the steps no path
// names stay the same objects.
export function writeScenePaths(scene, valueByPath) {
  return Object.entries(valueByPath).reduce((changed, [path, value]) => (ANIMATION_PATH.test(path)
    ? {...changed, animations: writeFieldValue({animations: changed.animations}, path, value).animations}
    : {...changed, data: writeFieldValue(changed.data, path, value)}), scene);
}

// Give me the data without the list item at the path ("centre.children.0"), or null when the path names no item of a list.
// `schema` is the tool's content schema, which says what follows the removed item.
export function removeFieldItem(data, path, schema) {
  const partList = splitPath(path);
  const place = partList[partList.length - 1];
  const list = readFieldValue(data, partList.slice(0, -1).join("."));
  if (typeof place !== "number" || !Array.isArray(list) || place >= list.length) {
    return null;
  }
  const without = changeAt(data, partList.slice(0, -1), (held) => held.filter((_, at) => at !== place));
  // only a list of the content itself is followed by place
  return partList.length === 2 ? followPlaces(schema, without, partList[0], {kind: "remove", index: place}) : without;
}
