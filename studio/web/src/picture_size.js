// A picked picture made larger or smaller at the corner of its outline: its list says which boxes hold its size (`sized_by`: {"width": "width", "height":
// "height"}), and its place is its middle, which stays where it is.

import {readFieldSchema, readFieldValue} from "./field_pick.js";
import {resolveNumberLimits} from "./schema_rules.js";

const readRule = (schema, field) => (/^\w+\.\d+$/.test(field) ? readFieldSchema(schema, field.split(".")[0]).sized_by : undefined);

// Can the thing at `field` be made larger at its corner?
export function canResize(schema, data, field) {
  const rule = readRule(schema, field);
  const thing = rule && readFieldValue(data, field);
  return Boolean(thing) && [rule.width, rule.height].every((key) => typeof thing[key] === "number" && thing[key] > 0);
}

// Give me the new size of the thing at `field`, `factor` times as large, as {path: value}: it keeps its shape, no side leaves what its box takes, and it
// grows only as far as the frame ([width, height]) reaches round its middle.
export function resizePicture(schema, data, field, factor, frame) {
  const rule = readRule(schema, field);
  const thing = readFieldValue(data, field);
  const boxes = readFieldSchema(schema, field).properties;
  const sideList = [["x", rule.width, frame[0]], ["y", rule.height, frame[1]]].map(([axis, key, edge]) => {
    const {minimum = 1, maximum = Infinity} = resolveNumberLimits(boxes[key], data, 0, frame, thing);
    const reach = typeof thing[axis] === "number" ? 2 * Math.min(thing[axis], edge - thing[axis]) / thing[key] : Infinity;
    return {least: minimum / thing[key], most: Math.min(maximum / thing[key], Math.max(1, reach))};      // one that leaves the frame already may stay as it is
  });
  const kept = Math.min(...sideList.map(({most}) => most), Math.max(...sideList.map(({least}) => least), factor));
  return Object.fromEntries([rule.width, rule.height].map((key) => [`${field}.${key}`, Math.round(thing[key] * kept)]));
}
