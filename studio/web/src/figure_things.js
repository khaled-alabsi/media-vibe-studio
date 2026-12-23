// The things of a figure on a plane: a new point has the next free capital letter and a place no other point holds (`on_plane: "point"` on their list), and
// a point is joined to the others from its bar (`joins`: a line to B, a circle through B, a triangle with B and C).
import {collectIdFields, makeFreeId, sayKindName} from "./project_model.js";

const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
const LONE_SPAN = 4;              // how large a figure of one point counts, in the plane's own units
const REACH_SHARES = [0.4, 0.55, 0.3, 0.8];      // how far from the picked point a new one is tried, as shares of the figure
const CLEAR_SHARE = 0.22;         // the least distance to every other point, as a share of the figure
const TURNS = 16;
const CIRCLE_STEP = 45;           // degrees from the picked point on a circle to the next place tried
const CLEAR_DEGREES = 20;
const MOST_PAIR_POINTS = 4;       // with more points a menu of every pair is too long to read

const isPlace = (value) => Array.isArray(value) && value.length === 2 && value.every((number) => typeof number === "number");

// Give me a free place on the plane near the picked point, inside the figure when there is one, on round numbers.
function findPlaneSpot(beside, itemList) {
  const placeList = itemList.map((item) => item?.at).filter(isPlace);
  const [low, high] = [Math.min, Math.max].map((pick) => [0, 1].map((axis) => pick(...placeList.map((place) => place[axis]))));
  const span = placeList.length > 1 ? Math.max(high[0] - low[0], high[1] - low[1]) || LONE_SPAN : LONE_SPAN;
  const start = isPlace(beside?.at) ? beside.at : placeList.length > 0 ? [0, 1].map((axis) => (low[axis] + high[axis]) / 2) : [0, 0];
  const step = 10 ** Math.floor(Math.log10(span / 2)) / 2;
  const spotList = REACH_SHARES.flatMap((share) => Array.from({length: TURNS}, (_, turn) => {
    const angle = (2 * Math.PI * turn) / TURNS;
    return [start[0] + Math.cos(angle) * share * span, start[1] + Math.sin(angle) * share * span].map((value) => Number((Math.round(value / step) * step).toFixed(6)));
  }));
  const isClear = (spot) => placeList.every((place) => Math.hypot(place[0] - spot[0], place[1] - spot[1]) >= CLEAR_SHARE * span);
  const isInside = (spot) => spot.every((value, axis) => value >= low[axis] && value <= high[axis]);
  const clearList = spotList.filter(isClear);
  return clearList.find(isInside) ?? clearList[0] ?? [start[0] + span, start[1]];
}

// Give me the new point beside the picked one: on the same circle when that stands on one, else at a place of its own.
export function placeOnPlane(made, beside, itemList, data) {
  const takenSet = new Set();
  collectIdFields(data, takenSet);
  const id = [...LETTERS].find((letter) => !takenSet.has(letter)) ?? makeFreeId([...takenSet], "P");
  if (!Array.isArray(beside?.polar)) {
    return {id, at: findPlaneSpot(beside, itemList)};
  }
  const [centre, radius, degrees] = beside.polar;
  const heldList = itemList.filter((item) => item?.polar?.[0] === centre && item.polar[1] === radius).map((item) => item.polar[2]);
  const isFree = (angle) => heldList.every((held) => Math.abs(((angle - held + 540) % 360) - 180) >= CLEAR_DEGREES);
  const free = Array.from({length: 360 / CLEAR_DEGREES}, (_, at) => (degrees + CIRCLE_STEP + at * CLEAR_DEGREES) % 360).find(isFree);
  return {id, polar: [centre, radius, free ?? (degrees + CIRCLE_STEP) % 360]};
}

// Give me the rules by which the thing at the path is joined to others of its list, with that list and the thing; null for one that joins nothing.
function findJoinRules(schema, data, path) {
  const [, listKey, place] = /^(\w+)\.(\d+)$/.exec(path) || [];
  const ruleList = schema?.properties?.[listKey]?.joins;
  const own = data?.[listKey]?.[Number(place)];
  return Array.isArray(ruleList) && own?.id !== undefined ? {ruleList, own, otherList: data[listKey].filter((item) => item !== own && item?.id !== undefined)} : null;
}

// What a joined thing joins, the same for a line and the line back.
function describeJoined(part) {
  const {id, text, style, ...rest} = part;
  const ends = [rest.from, rest.to].map(String).sort();
  return JSON.stringify({kind: rest.kind, ends: rest.from === undefined ? [] : ends, points: rest.points === undefined ? [] : [...rest.points].sort(), centre: rest.centre, through: rest.through, at: rest.at});
}

const countPlaces = (words) => new Set(words.match(/\{\d\}/g)).size;

// Give me every way to join the thing at the path to one other or two, as {value, label, part, listKey}, without those that are there already.
export function listJoins(schema, data, path) {
  const found = findJoinRules(schema, data, path);
  if (!found) {
    return [];
  }
  const {ruleList, own, otherList} = found;
  const oneList = otherList.map((other) => [other]);
  const pairList = otherList.length < MOST_PAIR_POINTS ? otherList.flatMap((first, at) => otherList.slice(at + 1).map((second) => [first, second])) : [];
  return ruleList.flatMap((rule, ruleAt) => (countPlaces(rule.words) > 1 ? pairList : oneList).map((joinedList) => {
    const fill = (value) => (Array.isArray(value) ? value.map(fill) : typeof value === "string" ? value.replace("{own}", own.id).replace(/\{(\d)\}/g, (_, at) => joinedList[Number(at)].id) : value);
    const part = Object.fromEntries(Object.entries(rule.make).map(([key, value]) => [key, fill(value)]));
    return {value: `${ruleAt}:${joinedList.map(({id}) => id).join(",")}`, part, listKey: rule.list, idWord: rule.id,
            label: rule.words.replace(/\{(\d)\}/g, (_, at) => joinedList[Number(at)].label || joinedList[Number(at)].id)};
  })).filter(({part, listKey}) => {
    const heldList = data[listKey] || [];
    const most = schema.properties[listKey].maxItems ?? Infinity;
    return heldList.length < most && !heldList.some((held) => describeJoined(held) === describeJoined(part));
  });
}

// Give me the data with the chosen way of `listJoins` drawn, as {data, field, name}: the new thing's place and what it is called.
export function drawJoin(schema, data, path, value) {
  const chosen = listJoins(schema, data, path).find((join) => join.value === value);
  if (!chosen) {
    return null;
  }
  const takenSet = new Set();
  collectIdFields(data, takenSet);
  const heldList = data[chosen.listKey] || [];
  const part = {id: makeFreeId([...takenSet], chosen.idWord), ...chosen.part};
  return {data: {...data, [chosen.listKey]: [...heldList, part]}, field: `${chosen.listKey}.${heldList.length}`, name: sayKindName(schema.properties[chosen.listKey].kind_names, part)};
}

// Are the things of this list made by joining the things of another one? A copy of one would lie on it, so the bar offers no Add for them.
export function isMadeByJoining(schema, listKey) {
  return Object.values(schema?.properties || {}).some((field) => Array.isArray(field?.joins) && field.joins.some((rule) => rule.list === listKey));
}
