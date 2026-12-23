// A thing a tool's page drew and marked with the path of its item in the scene's data ("nodes.2", "centre.children.1"):
// read its words, write them, or remove the item, each giving new data and leaving the old as it was.

// Give me the parts of a dotted path, list places as numbers: "nodes.2.label" is ["nodes", 2, "label"].
import {splitLink} from "./joined_links.js";
import {placeOnFreeFace} from "./photo_place.js";
import {buildEmptyValue, finishNewItem, sayWhyFull} from "./new_item.js";
import {applyMatchingRules, continueSeries, followAddedPlace, followItemPlace, followPlaces, followShownBoxes, followTypedNumbers, isCopiedList, isNumberOrTextSchema, isRecord, isShownForRecord, pickFieldsForValue, readFrameRange, readJsonBoxText, readNumberOrText} from "./schema_rules.js";
import {sayChoice} from "./menu_words.js";
import {dropStars} from "./word_sizes.js";
import {collectIdFields, listChoicesFrom, makeFreeId, sayItemByChoices, sayKindName, sayNumberedItem} from "./project_model.js";
import {listWaitingIds} from "./schedule_follow.js";
import {isNamedLink, makeLink} from "./links.js";
import {followFileKind, sayBoxKind} from "./picture_choice.js";
import {sayCountedBox, sayCountedName} from "./counted_things.js";
import {isTimeBox, sayTime} from "./clock_times.js";
import {findOrderBreak, listFollowedIds} from "./followed_items.js";
import {carryKeyGroup} from "./kind_change.js";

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

// Give me the rules the tool's content schema holds for the field at the path ("choices.1"), following a "$ref" into the
// schema's "$defs" (a tree's nodes), or an empty object where it holds none.
export function readFieldSchema(schema, path) {
  const resolve = (node) => (node?.$ref ? schema.$defs?.[String(node.$ref).replace("#/$defs/", "")] : node);
  return splitPath(path).reduce((node, part) => resolve(typeof part === "number" ? node?.items : node?.properties?.[part]) || {},
                                schema || {});
}

// Give me the schema of the box at the path as the thing that holds it makes it: a coin's number is "How many coins" (`words_for`), a shell's
// "Electrons on shell 2" (`counts`).
export function readBoxSchema(schema, data, path) {
  const countedTitle = sayCountedBox(schema, path);
  if (countedTitle) {
    return {...readFieldSchema(schema, path), title: countedTitle};
  }
  const [, holder, key] = /^(.*)\.([^.]+)$/.exec(String(path)) ?? [];
  const held = holder === undefined ? undefined : readFieldValue(data, holder);
  return (isRecord(held) ? applyMatchingRules(readFieldSchema(schema, holder), held).properties?.[key] : undefined) ?? readFieldSchema(schema, path);
}

// Give me the place of the box that takes words typed where the number at the path stands (`words_into`: a stat's "Words instead of a
// number"), or "" when the tool has none.
export function findWordsPath(schema, path) {
  const key = readFieldSchema(schema, path).words_into;
  return typeof key === "string" ? `${String(path).slice(0, String(path).lastIndexOf(".") + 1)}${key}` : "";
}

// Give me the values to write when `words` are typed into the field at `path`: the words, and the number they set
// where the field has "sets_number" (a duel side's "12 of 14"), as the form's box does.
export function listTypedValues(schema, data, path, words) {
  const place = path.slice(0, path.lastIndexOf(".") + 1);
  const key = path.slice(place.length);
  const before = readFieldValue(data, place) || {};
  const after = followTypedNumbers(readFieldSchema(schema, place), before, {...before, [key]: words}, key);
  return Object.fromEntries(Object.keys(after).filter((name) => after[name] !== before[name]).map((name) => [place + name, after[name]]));
}

// Give me a copy of `node` with `change` applied to what it holds at the parts; the parts it does not reach stay the same objects.
function changeAt(node, partList, change) {
  if (partList.length === 0) {
    return change(node);
  }
  const [part, ...restList] = partList;
  const isNewList = (node === undefined || node === null) && typeof part === "number";      // the first item of a list the scene left out
  const holder = Array.isArray(node) || isNewList ? [...(node || [])] : {...(node || {})};
  holder[part] = changeAt(holder[part], restList, change);
  return holder;
}

// Give me the data with the value at the path set to `value`; undefined empties that box: its thing no longer holds it, and a list goes on without that item.
export function writeFieldValue(data, path, value) {
  if (value !== undefined) {
    return changeAt(data, splitPath(path), () => value);
  }
  const partList = splitPath(path);
  const key = partList.pop();
  if (typeof key === "number") {
    return changeAt(data, partList, (list) => list.filter((_, place) => place !== key));
  }
  return changeAt(data, partList, ({[key]: dropped, ...rest}) => rest);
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

// Is the number `key` of the item at `path` one step of a series the tool draws as one shape (a funnel's levels, `series`
// in the contract)? Its new item keeps the picked one's number, since a shape with a step missing is no picture.
function isSeriesKey(schema, path, key) {
  return Boolean(schema && readFieldSchema(schema, `${path}.${key}`)?.series);
}

// A new item like the one picked: a free id when it has one, "New" for its words (the first letter typed replaces it) and
// the numbers the tool needs of it (a slice's value), so the picture shows it at once and none of its words come from the
// tool's example. A number it may do without starts empty. `needed` is the item's required keys, all numbers kept without it.
// A list it needs (a block's numbers) starts with one entry like the picked one's first: its numbers kept, the words it needs "New".
function buildNeighbour(data, picked, textKey, needed, schema, path, neighbours = {}) {
  if (typeof picked === "string") {
    return "New";
  }
  if (typeof picked === "number") {      // a plain number in a list (an atom's electrons in a shell): the same number, which the person changes
    return picked;
  }
  if (Array.isArray(picked) && picked.every((value) => typeof value === "number")) {      // a dot [across, up]: where the line of dots goes on
    return picked.map((value, place) => (neighbours.next ? (value + neighbours.next[place]) / 2
      : neighbours.previous ? value + (value - neighbours.previous[place]) : value));
  }
  if (Array.isArray(picked)) {      // a pair of a word and a number (a hash table's entry): "New" and the picked one's number (its bucket)
    return picked.map((value) => (typeof value === "string" ? "New" : value));
  }
  const takenSet = new Set();
  collectIdFields(data, takenSet);
  const numberDict = Object.fromEntries(Object.entries(picked || {})
    .filter(([key, value]) => key !== "id" && typeof value === "number"
      && (!needed || needed.includes(key) || isSeriesKey(schema, path, key))));
  // a list of things of their own (a function's variables, each with an id) that may be empty starts empty
  const startsEmpty = (key) => {
    const field = schema ? readFieldSchema(schema, `${path}.${key}`) : {};
    return field.items?.properties?.id !== undefined && !(field.minItems > 0);
  };
  const listDict = Object.fromEntries((needed || []).filter((key) => Array.isArray(picked?.[key]) && isRecord(picked[key][0]) && !startsEmpty(key))
    .map((key) => {
      const first = picked[key][0];
      const nestedNeeded = (schema && readFieldSchema(schema, `${path}.${key}.0`).required) || [];
      const entry = Object.fromEntries(Object.entries(first).filter(([name, value]) => typeof value === "number"
        || (nestedNeeded.includes(name) && typeof value === "string")).map(([name, value]) => [name, typeof value === "string" ? "New" : value]));
      return [key, [entry]];
    }));
  // a list of names it needs (a Venn thing's circles) is a copy of the picked one's: a thing in no circle is no picture
  const copyDict = Object.fromEntries((needed || []).filter((key) => Array.isArray(picked?.[key]) && picked[key].length > 0
    && picked[key].every((value) => typeof value === "string")).map((key) => [key, [...picked[key]]]));
  // an item of a kind (a figure's polygon, angle or circle) needs the parts its kind needs, which only the page knows: a copy of the
  // picked one's, which the person changes, so the picture still draws
  const isKindOfThing = picked && typeof picked.kind === "string" && !(schema && Array.isArray(readFieldSchema(schema, `${path}.kind`).passes_on));      // a state's "kind" is a mark
  const kindCopy = isKindOfThing
    ? Object.fromEntries(Object.entries(picked).filter(([key]) => !["id", "text", "label", String(textKey)].includes(key)).map(([key, value]) => [key, structuredClone(value)]))
    : {};
  const id = picked && picked.id !== undefined ? {id: makeFreeId([...takenSet], "item")} : {};
  const [listKey, cellPlace] = String(textKey).split(".");
  if (cellPlace !== undefined && Array.isArray(picked?.[listKey])) {      // the words are one cell of a list of cells (a table row): one empty cell for each of the picked row's
    const cells = picked[listKey].map(() => "");
    cells[Number(cellPlace)] = "New";
    return {...id, [listKey]: cells, ...numberDict};
  }
  const made = {...kindCopy, ...id, ...(textKey === null ? {} : {[textKey]: "New"}), ...numberDict, ...listDict, ...copyDict};
  for (const key of needed || []) {      // a part the tool needs and the picked one has (a case's numbers): the same shape with every number 0
    if (made[key] === undefined && picked && picked[key] !== undefined) {
      const blank = blankLike(picked[key], schema && readFieldSchema(schema, `${path}.${key}`));
      if (blank !== undefined) {
        made[key] = blank;
      }
    }
    if (made[key] === undefined && picked && isRecord(picked[key])) {      // a part with parts of its own (a request's method and path): a copy the person changes
      made[key] = structuredClone(picked[key]);
    }
    if (made[key] === undefined && picked && schema && isPictureField(schema, `${path}.${key}`)) {      // its own photo is chosen next: never a second copy of its neighbour's
      made[key] = "";
    }
    if (made[key] === undefined && picked && ["string", "boolean"].includes(typeof picked[key])) {      // a kind, a file, a side the tool needs: the picked one's, which the person changes
      made[key] = picked[key];
    }
  }
  // an item that needs one of several parts (a jump's size or landing, an interval's end): the first the picked one has, copied
  const alternatives = schema ? readFieldSchema(schema, path).anyOf : undefined;
  if (Array.isArray(alternatives) && picked && !alternatives.some((each) => (each.required || []).every((key) => made[key] !== undefined))) {
    const found = alternatives.find((each) => (each.required || []).every((key) => picked[key] !== undefined));
    for (const key of found ? found.required : []) {
      made[key] = picked[key];
    }
  }
  return made;
}

// Give me a part shaped like `value` with every number 0: numbers of one list stay as many, a list of other things keeps one entry when the
// tool needs one, a record of numbers keeps its keys. Nothing for a text, which no neighbour can guess.
function blankLike(value, schema) {
  if (typeof value === "number") {
    return 0;
  }
  if (Array.isArray(value)) {
    if (value.every((each) => typeof each === "number")) {
      return value.map(() => 0);
    }
    const first = value.length > 0 ? blankLike(value[0], schema?.items) : undefined;
    return (schema?.minItems || 0) > 0 && first !== undefined ? [first] : [];
  }
  if (isRecord(value) && Object.values(value).every((each) => typeof each === "number")) {
    return Object.fromEntries(Object.keys(value).map((key) => [key, schema?.properties?.[key]?.default ?? 0]));      // a place starts where the tool puts it (the photo's middle)
  }
  return undefined;
}

// Give me the values a drag wrote ({path: number}) with each number held inside the `minimum` and `maximum` of its box in the schema,
// so a thing dragged past the grid's edge stays on the grid instead of breaking the picture. A value with no limits stays as it is.
// A box with a `frame_range` (a motion thing's middle) stays inside the project's `frame` with the picture beside it (`data`).
export function clampToLimits(schema, valueByPath, frame, data) {
  return Object.fromEntries(Object.entries(valueByPath).map(([path, value]) => {
    if (typeof value !== "number" || /^animations\./.test(path)) {
      return [path, value];
    }
    const box = schema ? readFieldSchema(schema, path) : undefined;
    const parentPath = path.includes(".") ? path.slice(0, path.lastIndexOf(".")) : "";
    const frameRange = box && data ? readFrameRange(box, frame, readFieldValue(data, parentPath)) : undefined;
    const limits = frameRange ?? box;
    const least = typeof limits?.minimum === "number" ? limits.minimum : -Infinity;
    const most = typeof limits?.maximum === "number" ? limits.maximum : Infinity;
    return [path, Math.min(most, Math.max(least, value))];
  }));
}

// Give me the new item with its "New" turned into "New 2", "New 3" ... when another item of the list already has that name, so each
// item can be told apart (a name typed on the picture lands on the item that was clicked, not on the first "New").
function makeNewNameUnique(item, key, list) {
  const unique = (name, others) => {
    let made = name;
    for (let number = 2; others.includes(made); number += 1) {
      made = `${name} ${number}`;
    }
    return made;
  };
  if (item === "New") {
    return unique("New", list);
  }
  if (Array.isArray(item) && item[0] === "New") {      // a pair known by its first word (a key and its bucket): a second "New" was not drawn
    return [unique("New", list.map((each) => each?.[0])), ...item.slice(1)];
  }
  if (isRecord(item) && typeof key === "string" && !key.includes(".") && item[key] === "New") {
    return {...item, [key]: unique("New", list.map((each) => (isRecord(each) ? each[key] : each)))};
  }
  return item;
}

// Give me the boxes of an item that go on from the items before them (`series: "next"`: the name of a period).
function listNextFields(itemSchema) {
  return Object.fromEntries(Object.entries(itemSchema.properties || {}).filter(([, field]) => field.series === "next"));
}

// Give me the data with a new item of the list `listKey` in the middle of the arrow at `place` of `linkKey`, as {data, field, textField: its words}.
function addBetween(data, linkKey, listKey, place, schema) {
  const listField = readFieldSchema(schema, listKey);
  const takenSet = new Set();
  collectIdFields(data, takenSet);
  const made = {...buildEmptyValue(listField.items), id: makeFreeId([...takenSet], "item"), [listField.shown_text]: "New"};
  const makeItem = (besideIndex) => makeNewNameUnique(finishNewItem({made, listSchema: listField, itemList: data[listKey], besideIndex, dataSchema: schema, data}), listField.shown_text, data[listKey]);
  const split = splitLink({data, linkKey, listKey, place, makeItem, linkSchema: readFieldSchema(schema, linkKey).items});
  return {data: split.data, field: `${listKey}.${split.place}`, textField: `${listKey}.${split.place}.${listField.shown_text}`};
}

// A mark only one thing of its list carries, and that belongs to the last one (`passes_on: ["end"]`: where a machine ends): the new thing takes it over
// from the one it was added after; any other choice of that box stays with its thing. Gives {item, beside}.
function passOnMarks(item, beside, itemProps) {
  const markList = Object.entries(itemProps || {}).filter(([, field]) => Array.isArray(field.passes_on));
  return markList.reduce((passed, [key, field]) => {
    const {[key]: dropped, ...bare} = passed.item;
    const {[key]: held, ...left} = passed.beside;
    return field.passes_on.includes(held) ? {item: {...bare, [key]: held}, beside: left} : {item: bare, beside: passed.beside};
  }, {item, beside});
}

// Give me the data with a new item after the list item at the path, as {data, field: the new item's path}, or null when the
// path names no item of a list. A box of a flowchart ("nodes" joined by "edges") is also joined to the picked box; added at an arrow, a box stands in it.
// `faceList` holds the faces found on the photo, for a list of faces: the new card stands on the next one without a card.
export function addBeside(data, path, textKey, schema, faceList = [], frame = undefined) {
  const partList = splitPath(path);
  const place = partList[partList.length - 1];
  const listPartList = partList.slice(0, -1);
  const list = readFieldValue(data, listPartList.join("."));
  if (typeof place !== "number" || !Array.isArray(list) || place >= list.length || isGridCell(schema, path) || isCopiedList(schema, listPartList.join("."))) {
    return null;
  }
  const {counts} = schema ? readFieldSchema(schema, listPartList.join(".")) : {};
  if (counts) {      // a counted thing is known by its place, so a new one comes after the last (a shell outside the others)
    return {data: changeAt(data, listPartList, (held) => [...held, counts.start]), field: [...listPartList, list.length].join("."), textKey: null, textField: [...listPartList, list.length].join(".")};
  }
  const between = schema && listPartList.length === 1 ? readFieldSchema(schema, listPartList[0]).adds_between : undefined;
  if (typeof between === "string") {      // an arrow: a new box stands in its middle, for no two boxes were chosen for another arrow
    return addBetween(data, listPartList[0], between, place, schema);
  }
  // the words typed next go where the list shows its items by (a Venn circle's "name") when the picked item has no box of the asked name
  const shownKey = schema ? readFieldSchema(schema, listPartList.join(".")).shown_text : undefined;
  const ownKey = String(textKey).split(".")[0];
  const itemProps = schema ? readFieldSchema(schema, path).properties : undefined;
  // or when the words picked last were another line of it (a record's year): the new thing gets a name first, as the picked one has
  const isOtherLine = isRecord(list[place]) && ["string", "number"].includes(typeof list[place][ownKey]) && ownKey === textKey;
  let key = isRecord(list[place]) && typeof shownKey === "string" && /^\w+$/.test(shownKey) && (!(ownKey in list[place]) || isOtherLine) && shownKey in list[place]
    ? shownKey : textKey;
  const wordField = isRecord(itemProps) ? itemProps[String(key).split(".")[0]] : undefined;
  const isWordless = wordField === undefined || Array.isArray(wordField.prefix_choices);      // a box that names a picture's file takes no words
  if (isRecord(itemProps) && isRecord(list[place]) && (isWordless || !isShownForRecord(wordField, {properties: itemProps}, list[place]))) {      // the item has no box for words (a map's route), or its kind shows none (a glitch wipe): the new one takes none
    key = null;
  }
  // the parts the item's schema needs, and those its kind's rule needs besides (a card of the x-ray needs its size in gb)
  const itemSchema = schema ? readFieldSchema(schema, path) : undefined;
  const ruledRequired = itemSchema && isRecord(list[place]) ? [...pickFieldsForValue(itemSchema, list[place]).requiredKeySet] : [];
  const needed = itemSchema ? [...new Set([...(itemSchema.required || []), ...ruledRequired])] : undefined;
  const built = buildNeighbour(data, list[place], key, needed, schema, path, {next: list[place + 1], previous: list[place - 1]});
  const continued = isRecord(built) && itemSchema ? continueSeries(built, {properties: listNextFields(itemSchema)}, list) : built;      // a period goes on from the ones before it
  const finished = schema ? finishNewItem({made: continued, listSchema: {...readFieldSchema(schema, listPartList.join(".")), items: itemSchema}, itemList: list, besideIndex: place,
                                           dataSchema: schema, data, frame}) : continued;
  const free = listPartList.at(-1) === "faces" && itemSchema ? placeOnFreeFace(itemSchema, finished, list, faceList) : finished;
  const named = makeNewNameUnique(free, key, list);
  const {item, beside} = isRecord(named) && isRecord(list[place]) ? passOnMarks(named, list[place], itemProps) : {item: named, beside: list[place]};
  let added = changeAt(data, listPartList, (held) => [...held.slice(0, place), beside, item, ...held.slice(place + 1)]);
  if (listPartList.join(".") === "nodes" && Array.isArray(data.edges) && list[place].id !== undefined && item.id !== undefined) {
    added = {...added, edges: [...data.edges, makeLink(data.edges, list[place], item.id)]};
  }
  if (schema && listPartList.length === 1) {      // lists that follow this list's places (a score screen's values of each player)
    added = followAddedPlace(schema, added, listPartList[0], place + 1);
  }
  const field = [...listPartList, place + 1].join(".");
  const {types_first: firstBox} = schema ? readFieldSchema(schema, listPartList.join(".")) : {};      // the box in a part of the thing that tells it from the others (a request's path)
  return {data: added, field, textKey: key, ...(firstBox ? {textField: `${field}.${firstBox}`} : {})};
}

// Give me the list a thing added inside the one at `path` goes to, as {words, listPath, by}, from the rule of its list or of itself
// (`adds_inside: {words: "Add a point", list: "points"}`): a list of the picked thing, or one of the content whose box `by` names the thing it
// belongs to (a circle's things). null for a thing that takes none. `turnsInto`: the boxes the content is filled in by first, when it is filled in another
// way (a client and its server become the first two of several parties).
function findInsideList(schema, path) {
  const isItem = /\.\d+$/.test(String(path));
  const rule = readFieldSchema(schema, isItem ? String(path).slice(0, String(path).lastIndexOf(".")) : path).adds_inside;
  if (!isRecord(rule)) {
    return null;
  }
  const isOwn = readFieldSchema(schema, path).properties?.[rule.list] !== undefined;
  return {words: rule.words, listPath: isOwn ? `${path}.${rule.list}` : rule.list, by: rule.by, turnsInto: rule.turns_into?.split(",")};
}

// The small line the thing at the path can have and does not yet, or null: the first missing one of its list's `adds_line` ({"words": "Add a note", "box":
// "note"}, or a list of them; `start`: what a box that takes no words, a year, starts with).
function findMissingLine(schema, data, path) {
  const listPath = String(path).slice(0, Math.max(0, String(path).lastIndexOf(".")));
  const ruleList = /\.\d+$/.test(path) ? [readFieldSchema(schema, listPath).adds_line ?? []].flat() : [];
  return ruleList.find((rule) => !readFieldValue(data, `${path}.${rule.box}`)) ?? null;
}

const isListFull = (listField, list) => listField.maxItems !== undefined && Array.isArray(list) && list.length >= listField.maxItems;

// Give me the bar's button that hangs a new thing under the one at `path` or puts one inside it, as {words, isFull}; null where nothing can (the
// smaller branches of a mind map are its last ones).
export function findUnderButton(schema, data, path) {
  const listField = readFieldSchema(schema, path).properties?.children;
  if (listField) {
    return {words: listField.add_title ?? "Add under", isFull: isListFull(listField, readFieldValue(data, `${path}.children`))};
  }
  const inside = findInsideList(schema, path);
  const line = inside ? null : findMissingLine(schema, data, path);
  if (line) {
    return {words: line.words, isFull: false};
  }
  return inside && {words: inside.words, isFull: isListFull(readFieldSchema(schema, inside.listPath), readFieldValue(data, inside.listPath))};
}

// Give me the data with a new thing inside the one at the path, at the end of the list it goes to (`findInsideList`), as {data, field, textField:
// the words to type over}.
function addInside(data, path, schema, {listPath, by}) {
  const listField = readFieldSchema(schema, listPath);
  const itemSchema = listField.items || {};
  const itemList = readFieldValue(data, listPath) ?? [];
  const isPlainText = itemSchema.type === "string";
  const takenSet = new Set();
  collectIdFields(data, takenSet);
  const made = isPlainText ? "New" : {...buildEmptyValue(itemSchema), ...(itemSchema.properties?.id ? {id: makeFreeId([...takenSet], "item")} : {}), [listField.shown_text]: "New"};
  const finished = finishNewItem({made, listSchema: listField, itemList, besideIndex: itemList.length - 1, dataSchema: schema, data});
  const named = makeNewNameUnique(finished, listField.shown_text, itemList);
  const ownerId = readFieldValue(data, path)?.id;
  const item = by === undefined ? named : {...named, [by]: itemSchema.properties[by].type === "array" ? [ownerId] : ownerId};
  const field = `${listPath}.${itemList.length}`;
  return {data: changeAt(data, splitPath(listPath), () => [...itemList, item]), field, textField: isPlainText ? field : `${field}.${listField.shown_text}`};
}

// Give me the data with a new child under the item at the path (a tree's or a mind map's box) or a new thing inside it, as {data, field, textField:
// its words, for a thing inside}, or null when the path holds no item.
export function addUnder(data, path, textKey, schema) {
  const partList = splitPath(path);
  const picked = readFieldValue(data, path);
  if (!picked || typeof picked !== "object") {
    return null;
  }
  const inside = schema && !readFieldSchema(schema, path).properties?.children ? findInsideList(schema, path) : null;
  if (inside) {
    const carried = inside.turnsInto && data[inside.listPath] === undefined ? carryKeyGroup(data, inside.turnsInto) : null;
    return addInside(carried ?? data, path, schema, inside);
  }
  const line = schema ? findMissingLine(schema, data, path) : null;
  if (line) {
    return {data: writeFieldValue(data, `${path}.${line.box}`, line.start ?? "New"), field: path, textField: `${path}.${line.box}`};
  }
  const childList = Array.isArray(picked.children) ? picked.children : [];
  const item = buildNeighbour(data, picked, textKey);
  return {data: changeAt(data, [...partList, "children"], () => [...childList, item]),
          field: [...partList, "children", childList.length].join(".")};
}

// May the text at the path be left out: words with a place of their own (a chapter's line under its title) that the content does not need?
function isOptionalText(data, partList, schema) {
  const [key] = partList;
  const field = schema?.properties?.[key];
  return partList.length === 1 && typeof data?.[key] === "string" && isRecord(field) && !Array.isArray(field.enum) && !Array.isArray(field.prefix_choices) && !field.pattern && !field.choose_from
    && !(schema.required || []).includes(key) && !pickFieldsForValue(schema, data).requiredKeySet.has(key);
}

// Give me the data without the list item at the path ("centre.children.0"), or without a text of its own place that may be left out; null when the
// path names neither. `schema` is the tool's content schema, which says what follows the removed item.
export function removeFieldItem(data, path, schema) {
  const partList = splitPath(path);
  if (isOptionalText(data, partList, schema)) {
    return Object.fromEntries(Object.entries(data).filter(([key]) => key !== partList[0]));
  }
  const place = partList[partList.length - 1];
  const list = readFieldValue(data, partList.slice(0, -1).join("."));
  if (typeof place !== "number" || !Array.isArray(list) || place >= list.length || isGridCell(schema, path)) {
    return null;
  }
  const without = changeAt(data, partList.slice(0, -1), (held) => held.filter((_, at) => at !== place));
  // only a list of the content itself is followed by place; what names the item by its id goes in `changeSceneContent`, as after a removal in the form
  if (partList.length !== 2) {
    return without;
  }
  return followIndexes(schema, followPlaces(schema, without, partList[0], {kind: "remove", index: place}), partList[0], place);
}

// Give me where the picked item at `path` stands in its list, for the bar's buttons: {isFirst, isLast, isFull, whyFull, fewest, isPair},
// `whyFull` why the list takes no more ("" while it does), `fewest` the number the list may not go under, `isPair` a list that always holds two (a duel's sides); an item of no list stands nowhere (all false, 0).
// `isAcross`: its items stand side by side, so they move left and right (`runs_across`); `isUpwards`: the first stands at the bottom; `isDownwards`: rows, the first at the top; `orderUnseen`: why a move would change nothing seen (`order_unseen`).
// `whyNotBack` and `whyNotOn`: why it may not change places with the one before or after it (a commit follows the other), "" where it may.
// `backPlace` and `onPlace`: the places it changes with; in a list where only the items with the same `order_among` box have an order that is seen (the
// arrows out of one box), those of such items. `frame` ([width, height]) is the project's: some lists stand side by side in a wide one only.
export function findListLimits(schema, data, path, frame) {
  const partList = splitPath(path);
  const place = partList.pop();
  const list = readFieldValue(data, partList.join("."));
  if (typeof place !== "number" || !Array.isArray(list)) {
    return {isFirst: false, isLast: false, isFull: false, whyFull: "", fewest: 0, isPair: false, isAcross: false, isUpwards: false, isDownwards: false, orderUnseen: "", whyNotBack: "", whyNotOn: ""};
  }
  const listSchema = readFieldSchema(schema, partList.join("."));
  const {maxItems, minItems = 0, runs_across: run, order_unseen: unseen = "", order_among: amongKey, adds_between: between} = listSchema;
  const across = isRecord(run) ? run[data[schema.kind_field ?? "kind"]] : run;      // each kind of the content runs its own way (an array across, a stack up)
  const isBetweenFull = typeof between === "string" && isListFull(readFieldSchema(schema, between), readFieldValue(data, between));      // a box put into an arrow needs room among the boxes too
  const isAcross = across === true || (across === "wide" && (frame === undefined || frame[0] > frame[1]));
  const placeList = list.map((_, at) => at).filter((at) => amongKey === undefined || list[at]?.[amongKey] === list[place]?.[amongKey]);
  const [backPlace, onPlace] = [placeList.filter((at) => at < place).pop(), placeList.find((at) => at > place)];
  const orderUnseen = amongKey !== undefined && placeList.length < 2 ? "It is the only one that starts there" : list.length < 2 ? "It is the only one" : unseen;
  const whyFull = isBetweenFull ? "list full" : sayWhyFull(listSchema, list, schema, data);
  const [whyNotBack, whyNotOn] = [backPlace, onPlace].map((goal) => (goal === undefined ? "" : sayWhyStuck(schema, data, path, [...partList, goal].join("."))));
  return {whyNotBack, whyNotOn, isAcross, isUpwards: across === "up", isDownwards: across === "down" || (across === "wide" && !isAcross), orderUnseen, backPlace, onPlace, isPair: minItems === 2 && maxItems === 2 && list.length === 2, isFirst: backPlace === undefined, isLast: onPlace === undefined,
          isFull: whyFull !== "", whyFull,
          fewest: list.length <= minItems ? minItems : 0};
}

// Give me the list with its item at `from` moved to the place `to`.
function moveInList(list, from, to) {
  const others = list.filter((_, at) => at !== from);
  return [...others.slice(0, to), list[from], ...others.slice(to)];
}

// Give me why the thing at the path may not take the place of the one at `targetPath`: one of the two, or one between them, follows the other
// ("“add search box” follows “first page”, so it stays after it"). "" where nothing keeps it.
export function sayWhyStuck(schema, data, path, targetPath) {
  const [listKey, from, ...inside] = splitPath(path);
  const to = splitPath(targetPath).at(-1);
  const list = data?.[listKey];
  const found = Array.isArray(list) && inside.length === 0 && typeof from === "number" && typeof to === "number" ? findOrderBreak(schema, listKey, list, moveInList(list, from, to)) : null;
  return found ? `“${sayItemName(schema, data, `${listKey}.${found.place}`)}” follows “${sayItemName(schema, data, `${listKey}.${found.followedPlace}`)}”, so it stays after it` : "";
}

// Is the box at the path one whose value is chosen from a list and never typed (a host of the cast)?
export function isChoiceField(schema, path) {
  const field = readFieldSchema(schema, path);
  return Array.isArray(field.enum) || isColourBox(field) || isPointerBox(field);
}

// Is this the schema of a box that points to another thing by its id and is emptied when that one goes (a variable's object)?
const isPointerBox = (field) => isRecord(field) && field.choose_from !== undefined && field.held_by !== undefined;

// Is this the schema of a box that holds a colour? A thing with a box named `colour` holds that one among its properties instead.
const isColourBox = (field) => isRecord(field.colour) && field.type === "string";

// Give me the lists the picked item at `path` is changed by, each as {path, title, value, optionList: [{value, label}]}: the item itself when it is one of
// fixed names (a host; a name another item holds is left out where no two may be the same), a colour with a place of its own (a half of the split
// title), or the boxes its list names (`picked_choice: "shape, style"`: a box's shape and its colour). [] for an item with no such box.
export function listPickedChoices(schema, data, path) {
  const offerColours = (colourPath, field) => {
    const value = readFieldValue(data, colourPath) ?? "";
    const isOwnColour = value !== "" && field.colour[value] === undefined;
    return {path: colourPath, title: field.title, value, isNamed: true, isColour: true,
            optionList: [{value: "", label: "As the tool draws it"}, ...Object.entries(field.colour).map(([name, label]) => ({value: name, label})),
                         ...(isOwnColour ? [{value, label: `My colour ${value}`}] : [])]};
  };
  const ownField = readFieldSchema(schema, path);
  if (isColourBox(ownField)) {
    return [offerColours(path, ownField)];
  }
  const partList = splitPath(path);
  const place = partList.pop();
  const listPath = partList.join(".");
  const itemList = readFieldValue(data, listPath);
  const offerBoxes = (thingSchema, thing, pickedChoice) => {
    const keyList = String(pickedChoice ?? "").split(",").map((key) => key.trim())
      .filter((key) => thingSchema.properties?.[key] && isShownForRecord(thingSchema.properties[key], thingSchema, thing));      // no colour for a heading, which has none
    return keyList.map((key) => {
      const box = thingSchema.properties[key];
      if (isColourBox(box)) {
        return offerColours(`${path}.${key}`, box);
      }
      if (box.type === "boolean") {      // a tick (a row's red mark): left out while it is off
        return {path: `${path}.${key}`, title: box.title, value: thing?.[key] === true ? true : "", optionList: ["", true].map((value) => ({value, label: box.enum_titles?.[value === true] ?? (value === true ? "Yes" : "No")}))};
      }
      const followRule = readFieldSchema(schema, listPath).follows;
      if (followRule?.box === key) {      // what a commit follows, the line drawn without a choice included: only those before it
        return {path: `${path}.${key}`, title: box.title, value: listFollowedIds(followRule, itemList).get(thing.id), isMany: true, keepsNone: true, most: box.maxItems,
                optionList: itemList.slice(0, place).map((item, at) => ({value: item.id, label: sayItemName(schema, data, `${listPath}.${at}`)}))};
      }
      if (box.type === "array" && box.items?.choose_from) {      // several of the other items (the tasks a task waits for), without those that hold this one already
        const holdingIds = listWaitingIds(Array.isArray(itemList) ? itemList : [], key, thing?.id);
        return {path: `${path}.${key}`, title: box.title, value: thing?.[key] ?? [], isMany: true,
                optionList: listChoicesFrom(schema, data, box.items.choose_from).filter(({id}) => id !== thing?.id && !holdingIds.has(id)).map(({id, label}) => ({value: id, label}))};
      }
      const optionList = Array.isArray(box.enum) ? box.enum.map((name) => ({value: name, label: sayChoice(box, name)}))
        : listChoicesFrom(schema, data, box.choose_from).map(({id, label}) => ({value: id, label}));
      return {path: `${path}.${key}`, title: box.title, value: thing?.[key] ?? box.default, optionList};
    });
  };
  if (typeof place !== "number" || !Array.isArray(itemList)) {      // a thing of no list: a choice that stands alone (the cabinet's colour), or one with boxes (its phone)
    return Array.isArray(ownField.enum)
      ? [{path, title: ownField.title, value: readFieldValue(data, path) ?? ownField.default, optionList: ownField.enum.map((name) => ({value: name, label: sayChoice(ownField, name)}))}]
      : offerBoxes(ownField, readFieldValue(data, path), ownField.picked_choice);
  }
  const listField = readFieldSchema(schema, listPath);
  const itemSchema = readFieldSchema(schema, path);
  if (Array.isArray(itemSchema.enum)) {
    const isTaken = (name) => listField.uniqueItems === true && itemList.some((other, at) => at !== place && other === name);
    return [{path, title: itemSchema.title || "Change to", value: itemList[place],
             optionList: itemSchema.enum.filter((name) => !isTaken(name)).map((name) => ({value: name, label: sayChoice(itemSchema, name)}))}];
  }
  // a value that is no record keeps its colour in a list beside its own (`colours_in: "cell_colours"`: a cell's)
  const besideList = listField.colours_in ? [offerColours(`${listField.colours_in}.${place}`, readFieldSchema(schema, `${listField.colours_in}.${place}`))] : [];
  return [...offerBoxes(itemSchema, itemList[place], listField.picked_choice), ...besideList];
}

// Give me the content with one choice of `listPickedChoices` changed to `value`, "" for none. A list of colours beside a list of values is filled up
// to the picked one, and goes when no colour is left in it.
// One of several (`isMany`) is put in, or taken out when it is there; with `most` of them in already it takes the last one's place. `keepsNone`: none at all
// is written as such, since a left out box means the one before.
export function writePickedChoice(data, choice, value) {
  if (choice.isMany) {
    const chosen = choice.value.includes(value) ? choice.value.filter((held) => held !== value) : [...choice.value.slice(0, (choice.most ?? Infinity) - 1), value];
    return writeFieldValue(data, choice.path, chosen.length === 0 && !choice.keepsNone ? undefined : chosen);
  }
  const found = /^(\w+)\.(\d+)$/.exec(choice.path);
  if (!choice.isColour || !found) {
    return writeFieldValue(data, choice.path, value === "" ? undefined : value);
  }
  const {[found[1]]: held = [], ...rest} = data;
  const colours = Array.from({length: Math.max(held.length, Number(found[2]) + 1)}, (_, at) => (at === Number(found[2]) ? value : held[at] ?? ""));
  const count = colours.findLastIndex((colour) => colour !== "") + 1;
  return count > 0 ? {...rest, [found[1]]: colours.slice(0, count)} : rest;
}

// The mark of the thing whose number is the largest of its list (`marks_most: {"key": "seconds", "words": "Mark as the slowest"}`): the picked one gets
// it by exchanging its number with the one that has it, so all numbers together stay as they were.
function markMost(data, listKey, place, {key, words}) {
  const itemList = data[listKey] || [];
  const largest = itemList.reduce((most, item, at) => ((item?.[key] ?? 0) > (itemList[most]?.[key] ?? 0) ? at : most), 0);
  const value = itemList.map((item, at) => (at === place ? {...item, [key]: itemList[largest][key]} : at === largest ? {...item, [key]: itemList[place][key]} : item));
  return {key: listKey, value, title: words, words, isMarked: largest === place};
}

// Is the text at `textField` a small line of the thing at `field` (a station's time, a stage's note): words it can do without, and that do not name it?
export function isSmallLine(schema, data, field, textField) {
  const key = String(textField ?? "").startsWith(`${field}.`) ? textField.slice(field.length + 1) : "";
  if (!/^\w+$/.test(key) || ANIMATION_PATH.test(field) || !/\.\d+$/.test(field)) {
    return false;
  }
  const itemSchema = readFieldSchema(schema, field);
  const box = itemSchema.properties?.[key];
  const value = readFieldValue(data, textField);
  const name = sayItemName(schema, data, field);
  const isPlainText = isRecord(box) && box.type === "string" && !Array.isArray(box.enum) && !box.pattern && box.choose_from === undefined && !Array.isArray(box.prefix_choices);
  // a thing called by what stands in its boxes (`item_name`: a mark by its hand-written word) is still there without those words
  const isCalledByBoxes = readFieldSchema(schema, field.slice(0, field.lastIndexOf("."))).item_name?.boxes?.includes(key) === true;
  return (isPlainText || isPointerBox(box)) && typeof value === "string" && value.trim() !== "" && name !== "" && (isCalledByBoxes || name !== dropStars(value.trim()))
    && !(itemSchema.required || []).includes(key) && !isPictureField(schema, textField);
}

// Give me the data without the small line at the path: its thing stays.
export function removeSmallLine(data, textField) {
  return writeFieldValue(data, textField, undefined);
}

// Give me the mark the picked item at `path` ("choices.1") can be given, where a number names one item of its list
// (`index_of`: a quiz's right answer) or where a box names one by its id (`marks_item: "Start the search here"`, the words of the bar's button), as
// {key, value: what the box then holds, title, words, isMarked}; or null where its list has none.
export function findItemMark(schema, data, path) {
  const [listKey, place, ...rest] = splitPath(path);
  const most = schema?.properties?.[listKey]?.marks_most;
  if (most && typeof place === "number" && rest.length === 0) {
    return markMost(data, listKey, place, most);
  }
  const found = Object.entries(schema?.properties || {})
    .find(([, field]) => field.index_of === listKey || (typeof field.marks_item === "string" && field.choose_from === `${listKey}[].id`));
  if (!found || typeof place !== "number" || rest.length > 0) {
    return null;
  }
  const [key, field] = found;
  const value = field.index_of === listKey ? place : data[listKey]?.[place]?.id;
  const isMarked = data[key] === value;
  const ownWords = `${isMarked ? "This is" : "Mark as"} the ${String(field.title).toLowerCase()}`;
  return {key, value, title: field.title, words: field.marks_item ?? ownWords, isMarked};
}

// A box dropped on a box of a list that links join ("joined_by": a flowchart's boxes) gets an arrow to it. Give me the
// data with that link, the data as it is when the link is there or no more fit, or null for a list nothing joins.
export function joinFieldItems(data, path, targetPath, schema) {
  const listPath = path.slice(0, path.lastIndexOf("."));
  const linkKey = schema?.properties?.[listPath]?.joined_by;
  const from = readFieldValue(data, path)?.id;
  const to = readFieldValue(data, targetPath)?.id;
  if (!linkKey || from === undefined || to === undefined || from === to) {
    return null;
  }
  const links = data[linkKey] || [];
  // a plain line between two devices ("has_no_direction") looks the same drawn back, so a second one would change nothing on the picture
  const {items: linkSchema, maxItems = Infinity, has_no_direction: hasNoDirection} = schema.properties[linkKey] || {};
  const isThere = !isNamedLink(linkSchema) && links.some((link) => (link.from === from && link.to === to)
    || (hasNoDirection && link.from === to && link.to === from));
  return isThere || links.length >= maxItems ? data : {...data, [linkKey]: [...links, makeLink(links, readFieldValue(data, path), to, linkSchema)]};
}

// Give me the link a drop made and the box of its words, as {field, textField}, where its list says which box is typed first (`types_first`: a message's
// words); null for a link that is drawn without words.
export function findJoinedWords(schema, path, joined) {
  const linkKey = schema?.properties?.[path.slice(0, path.lastIndexOf("."))]?.joined_by;
  const firstBox = schema?.properties?.[linkKey]?.types_first;
  const field = `${linkKey}.${(joined?.[linkKey]?.length ?? 0) - 1}`;
  return firstBox ? {field, textField: `${field}.${firstBox}`} : null;
}

// Is the path one number of a grid (a heat map's cell, "values.1.2")? It stands under its row's and its column's name, so it is typed,
// never added, moved or taken out alone: the numbers after it would stand under the wrong names. The same holds for a value that stands under
// the name of another list's item (`follows_places`: a player's value in a row of a score screen).
function isGridCell(schema, path) {
  const partList = splitPath(path);
  const isUnderAnother = typeof partList[partList.length - 1] === "number" && typeof readFieldSchema(schema, partList.slice(0, -1).join(".")).follows_places === "string";
  const isOfMatrix = isRecord(schema?.properties?.[partList[0]]?.matrix_by) && partList.length > 1;      // a matrix keeps the rows its kind has
  return isUnderAnother || isOfMatrix || (partList.length === 3 && isRecord(schema?.properties?.[partList[0]]?.grid_of));
}

// Give me the name of a number of a matrix as the form writes it ("Row 1, column 2" for "start_matrix.0.1"), or undefined for any other box.
export function sayMatrixPlace(schema, path) {
  const [key, row, column] = splitPath(path);
  return typeof column === "number" && isRecord(schema?.properties?.[key]?.matrix_by) ? `Row ${row + 1}, column ${column + 1}` : undefined;
}

// Does the thing at the path stand alone: a number of a grid, or a value an action sets (a gauge's reading)? The bar over the picture
// offers it no place to move to and no neighbour.
export function isLoneItem(schema, path) {
  return isGridCell(schema, path) || ANIMATION_PATH.test(path);
}

// Give me why pulling the item at the path onto another of its list would change nothing on the picture ("order_unseen" of the
// list: a room's things come in the order of the actions), or "" for a list whose order the picture shows.
export function sayOrderUnseen(schema, path) {
  if (isGridCell(schema, path)) {
    return "A number stays under its row and its column. Double-click it to type another";
  }
  const field = readFieldSchema(schema, String(path).slice(0, String(path).lastIndexOf(".")));
  return typeof field.order_unseen === "string" ? field.order_unseen : "";
}

// Give me what a library picture shows, from the words that name it ("photo:barista" is "barista"), or "" for a file of the person's own.
function sayPictureName(source) {
  const found = /^(?:object|photo|make):(.+)$/.exec(String(source ?? ""));
  return found ? found[1] : "";
}

// Is the value a place on two axes, [across, up]?
export const isNumberPair = (value) => Array.isArray(value) && value.length === 2 && value.every((part) => typeof part === "number");

// Give me the two numbers typed as "50, 60" (a comma, a semicolon or a space between them), or null while they are no two numbers.
export function readNumberPair(text) {
  const partList = String(text).trim().split(/\s*[,;]\s*|\s+/);
  return partList.length === 2 && partList.every((part) => /^-?(\d+(\.\d*)?|\.\d+)$/.test(part)) ? partList.map(Number) : null;
}

// Give me what the box of a picked dot shows, as {title, value, problem}: `held` are its two numbers, `typed` what the person typed last, which stays
// while it says the same pair ("50.0, 60") or is no pair yet ("50,"); `problem` says so once it is more than a pair on its way.
export function showTypedPair(schema, path, held, typed) {
  const title = (readFieldSchema(schema, path).prefixItems || []).map((part) => part.title).join(", ") || undefined;
  const pair = typed === undefined ? held : readNumberPair(typed);
  const isOnItsWay = /^\s*-?[\d.]*\s*[,;]?\s*-?[\d.]*\s*$/.test(typed ?? "");
  return {title, value: pair === null || (typed !== undefined && pair.join() === held.join()) ? typed : held.join(", "),
          problem: pair === null && !isOnItsWay ? `Two numbers are needed here, such as ${held.join(", ")}` : ""};
}

// Give me the words a person knows the item at the path by: the text its list shows for it, or its own text, or its picture's name, or "".
export function sayItemName(schema, data, path) {
  const item = readFieldValue(data, path);
  const listSchema = readFieldSchema(schema, String(path).slice(0, String(path).lastIndexOf(".")));
  const kindName = isRecord(item) ? sayKindName(listSchema.kind_names, item) : sayCountedName(schema, data, path);
  if (kindName) {
    return kindName;
  }
  if (listSchema.item_name && isRecord(item)) {
    return sayNumberedItem(listSchema.item_name, item, Number(String(path).split(".").pop()), readFieldValue(data, String(path).slice(0, String(path).lastIndexOf("."))));
  }
  if (typeof item === "string" && isPictureField(schema, path)) {      // a picture that is the thing itself: "t-rex", never its code
    return sayPictureName(item);
  }
  if (isNumberPair(item)) {                          // a dot is known by where it stands
    return item.join(", ");
  }
  const shownText = listSchema.shown_text;
  const shown = isRecord(item) && shownText ? readFieldValue(item, String(shownText).replace(/\[(\d+)\]/g, ".$1")) : undefined;
  const words = isRecord(item) ? shown ?? item.label ?? item.name ?? item.text ?? sayPictureName(item.src) : Array.isArray(item) ? item.find((part) => typeof part === "string") : item;      // a pair by its word (a key and its bucket)
  return typeof words === "string" && words.trim() !== "" ? dropStars(words.trim()) : sayOwnNumber(schema, item, path) || sayShareName(schema, data, path);
}

const NO_NUMBER_YET = "No number yet";      // the name of an empty cell of a grid

// Give me the number that is the thing itself ("12", a node's value), or "" for any other: it stands in a list whose things may be words too. A number in
// a list of numbers alone is a count or a place (the electrons of a ring).
function sayOwnNumber(schema, value, path) {
  return typeof value === "number" && /^\w+\.\d+$/.test(path) && [readFieldSchema(schema, path).type].flat().includes("string") ? String(value) : "";
}

// Give me the name of a share of a thing, by the thing and the place it sits in ("Model in Graphics card"): its list says which box holds the
// place (`named_in: "block"`). "" for any other item.
function sayShareName(schema, data, path) {
  const found = /^(.+)\.\w+\.\d+$/.exec(String(path));
  const placeKey = found && readFieldSchema(schema, String(path).slice(0, String(path).lastIndexOf("."))).named_in;
  if (!placeKey) {
    return "";
  }
  const placeId = readFieldValue(data, `${path}.${placeKey}`);
  const place = listChoicesFrom(schema, data, readFieldSchema(schema, `${path}.${placeKey}`).choose_from).find(({id}) => id === placeId);
  const owner = sayItemName(schema, data, found[1]);
  return owner && place ? `${owner} in ${place.label}` : "";
}

// Has the thing at the path words of its own that name it everywhere (the text its list, or a single thing's own schema, shows it by)? The form then
// asks for no other name of it. A thing drawn by its name itself (a point "A") keeps the box of that name.
export function isNamedByItsWords(schema, data, path) {
  const listPath = splitPath(path).slice(0, -1).join(".");
  const isOfList = Array.isArray(readFieldValue(data, listPath));
  const {shown_text: shownText, item_name: itemName} = readFieldSchema(schema, isOfList ? listPath : path);
  return (isOfList && itemName !== undefined) || typeof shownText === "string" && shownText !== "id"
    && String(readFieldValue(readFieldValue(data, path), shownText.replace(/\[(\d+)\]/g, ".$1")) ?? "").trim() !== "";
}

// Give me what a pull of the thing at the path does, for the line under the picture, or "" for one that cannot be pulled. `isMovable`: the page
// moves this thing itself; the list's `pull_hint` says what that means.
export function sayPullHint(schema, data, path, isMovable) {
  const listPath = String(path).slice(0, Math.max(0, String(path).lastIndexOf(".")));
  const list = readFieldSchema(schema, listPath);
  if (isMovable) {
    return readFieldSchema(schema, path).pull_hint ?? list.pull_hint ?? "Pull it to move it.";
  }
  const itemList = /\.\d+$/.test(path) && !ANIMATION_PATH.test(path) ? readFieldValue(data, listPath) : undefined;
  const isLinkList = Object.values(schema?.properties || {}).some((field) => field.joined_by === listPath);      // an arrow stands where its two ends are
  if (!Array.isArray(itemList) || itemList.length < 2 || isLinkList) {
    return "";
  }
  if (typeof list.joined_by === "string") {
    return "Pull it onto another one to draw an arrow there.";
  }
  // things that fill the picture one after another are never seen side by side: their list's `pull_hint` is empty
  return list.pull_hint === "" || sayOrderUnseen(schema, path) !== "" ? "" : "Pull it onto another one to take its place.";
}

// Give me the names and values the box at the path holds, as they are typed in one line ("{"item":"mug"}": the data sent with a request; "" while there is
// none), or undefined for a box of any other kind.
export function sayDataBox(schema, data, path) {
  const box = readFieldSchema(schema, path);
  const isDataBox = box.type === "object" && box.properties === undefined && box.additionalProperties === undefined && /\.\w+$/.test(String(path));
  const held = isDataBox ? readFieldValue(data, path) : undefined;
  return !isDataBox ? undefined : held === undefined ? "" : JSON.stringify(held);
}

// Give me what is typed for such a box: `{value}`, `{isLeftOut: true}` for nothing, or `{problem}` while it is no names and values yet.
export function readDataBoxText(text) {
  const read = readJsonBoxText(text, false);
  return read.isLeftOut || isRecord(read.value) ? read : {problem: "Write names with their values, such as {\"item\": \"mug\"}"};
}

// Give me the path of the number a phone offers beside the picked item's words (`typed_beside: "value"` on its list: a slice's size beside its
// name), or "" where the list names none or the number itself was tapped.
export function findNumberBeside(schema, data, field, textField) {
  const key = /\.\d+$/.test(field) ? readFieldSchema(schema, field.slice(0, field.lastIndexOf("."))).typed_beside : undefined;
  const path = `${field}.${key}`;
  return key !== undefined && path !== textField && typeof readFieldValue(data, path) === "number" ? path : "";
}

// Give me the path of the words that name the list item at the path ("marks.2.label"), or "" when its list has no such box.
export function findNamePath(schema, path) {
  const shownText = /\.\d+$/.test(path) ? readFieldSchema(schema, path.slice(0, path.lastIndexOf("."))).shown_text : undefined;
  return shownText ? `${path}.${shownText}` : "";
}

// Give me why a pull of the thing at the path changed nothing. `isMovable`: the page moves this thing, but not to where it was let go. `canType`: the
// thing shows words or a number, which a double-click types.
export function sayNothingMoved(schema, data, path, isMovable, canType = true) {
  const unseen = sayOrderUnseen(schema, path);
  if (unseen) {
    return `Nothing moved. ${unseen}`;
  }
  const isAnimation = ANIMATION_PATH.test(path);
  const name = isAnimation ? "" : sayItemName(schema, data, path);
  if (isMovable) {
    const hint = /\.\d+$/.test(path) && !isAnimation ? readFieldSchema(schema, path.slice(0, path.lastIndexOf("."))).pull_hint : "";
    return hint ? `Nothing changed. ${hint}` : `${name || "It"} stays where it was: it cannot stand there`;
  }
  const found = /^(.+)\.\d+$/.exec(path);
  const list = found && !isAnimation ? readFieldValue(data, found[1]) : undefined;
  if (list?.length === 1 && isRecord(list[0]) && readFieldSchema(schema, found[1]).shown_text === "id") {      // a thing drawn without words of its own (a fan of arrows)
    return `${name} stays where it is`;
  }
  return Array.isArray(list) && list.length > 1 ? `${name || "It"} stays where it was: let it go on another one to take its place`
    : `${name || "This"} does not move${canType ? ": double-click it to type another" : ""}`;
}

// Is the box at the path one that takes a picture or a recording? Its value names a file, which no person types or reads.
export function isPictureField(schema, path) {
  return Array.isArray(readFieldSchema(schema, path).prefix_choices);
}

// Does the content's chosen kind show the box the path starts at? A card that was a quiz and is a quote now keeps its answers, which nothing draws.
export function isShownByKind(schema, data, path) {
  const field = schema?.properties?.[splitPath(path)[0]];
  return !isRecord(field) || !isRecord(data) || (isShownForRecord(field, schema, data) && !pickFieldsForValue(schema, data).hiddenKeySet.has(splitPath(path)[0]));
}

// Give me the picture or recording box of the picked thing, {path, value, schema, words: "Change picture"}: the photo itself when it was pressed, else
// the one its item holds; null for a thing without one.
export function findPictureBox(schema, data, field, textField) {
  const itemSchema = ANIMATION_PATH.test(field) ? {} : readFieldSchema(schema, field);
  const item = readFieldValue(data, field);
  const ownKey = Object.entries(itemSchema.properties || {}).find(([, box]) => Array.isArray(box.prefix_choices) && !box.kept_for_old && isShownForRecord(box, itemSchema, item))?.[0];
  const path = textField && isPictureField(schema, textField) ? textField : Array.isArray(itemSchema.prefix_choices) ? field : ownKey && `${field}.${ownKey}`;
  if (!path) {
    return null;
  }
  const boxSchema = readFieldSchema(schema, path);
  const value = readFieldValue(data, path) ?? "";
  return {path, value, schema: boxSchema, words: `${value === "" ? "Add" : "Change"} ${sayBoxKind(boxSchema)}`};
}

// Give me the data with another picture in the box at the path; a photo in a clip's place makes the thing a photo (`sets_kind`), without a clip's boxes.
export function writePicture(schema, data, path, value) {
  const written = writeFieldValue(data, path, value);
  const partList = splitPath(path);
  const key = partList.pop();
  const itemSchema = readFieldSchema(schema, partList.join("."));
  const kindKey = itemSchema.properties?.[key]?.sets_kind?.field;
  return changeAt(written, partList, (record) => {
    const withKind = followFileKind(itemSchema, record, key);
    return kindKey ? followShownBoxes(itemSchema, withKind, kindKey, buildEmptyValue) : withKind;
  });
}

// Give me the name of a box of an action ("animations.1.events.0.targets.0"), in the action's own words: "Needle value in animation 2"; else "".
export function sayActionNumber(scene, textField, actionDict = {}) {
  const slot = findActionBox(scene, textField, actionDict);
  return slot ? `${slot.title} in animation ${Number(textField.split(".")[1]) + 1}` : "";
}

// Give me the contract's place (`target_slots`) of a box of an action, undefined for any other box.
function findActionBox(scene, textField, actionDict) {
  const found = /^(animations\.\d+\.events\.\d+)\.targets\.(\d+)$/.exec(textField || "");
  const isOffered = (slot) => Object.entries(slot.shown_for || {}).every(([key, kindList]) => kindList.includes(scene.data?.[key]));
  return found ? (actionDict[readScenePath(scene, found[1])?.action]?.target_slots || []).filter(isOffered)[Number(found[2])] : undefined;
}

// Does the box at the path, of the content or of an action, take minutes and seconds? What it takes may follow the content's kind (a countdown's start).
export function isTimeAt(schema, scene, path, actionDict = {}) {
  const slot = findActionBox(scene, path, actionDict);
  return isTimeBox(slot) || (!slot && !ANIMATION_PATH.test(path || "") && isTimeBox(readFieldSchema(applyMatchingRules(schema || {}, scene.data), path || "")));
}

// Give me what a text typed into the box at the path means where the box takes a number or a word (a cell, the value an action brings in): 12 or
// "Frankfurt"; undefined for a box that does not take both.
export function readNumberOrWord(schema, scene, textField, actionDict, text) {
  if (isTimeAt(schema, scene, textField, actionDict)) {      // a countdown's start takes a time only, whatever another kind of clock takes
    return undefined;
  }
  const boxSchema = findActionBox(scene, textField, actionDict)?.value === true ? {type: ["string", "number"]} : readFieldSchema(schema, textField);
  return isNumberOrTextSchema(boxSchema) ? readNumberOrText(text, boxSchema.type.includes("number")) : undefined;
}

// Give me whose number the box at the path holds, or "" for any other box: "Reading, 3 pages" for a number that stands under the name of another
// list's item (`follows_places`: a case's number of each measure), "Bananas in 2020" for one kept under that item's id (`keys_from`: a year's values).
function sayNumberOwner(schema, data, path) {
  const placed = /^(\w+\.\d+)\.(\w+)\.(\d+)(\.\d+)?$/.exec(path || "");
  const followed = placed && readFieldSchema(schema, `${placed[1]}.${placed[2]}`).follows_places;
  if (typeof followed === "string") {
    return [sayItemName(schema, data, `${followed}.${placed[3]}`), sayItemName(schema, data, placed[1])].filter(Boolean).join(", ");
  }
  const keyed = /^((\w+)\.\d+)\.(\w+)\.([^.]+)$/.exec(path || "");
  const listKey = keyed && /^(\w+)\[\]\.id$/.exec(readFieldSchema(schema, `${keyed[1]}.${keyed[3]}`).keys_from ?? "")?.[1];
  const place = listKey ? (data?.[listKey] || []).findIndex((item) => String(item?.id) === keyed[4]) : -1;
  if (place < 0) {
    return "";
  }
  const time = readFieldValue(data, `${keyed[1]}.label`);
  return `${sayItemName(schema, data, `${listKey}.${place}`)}${time === undefined || time === "" ? "" : ` in ${time}`}`;
}

// Give me the name of the picked thing for the bar over the picture: the words clicked on, else what its list calls the item, else the
// name of its box ("The photo", "Born 1931"), or "This item" where nothing names it.
// `actionDict` holds the tool's actions, whose own words name a number an action sets ("Needle value in animation 2: 92").
export function sayPickedName(schema, scene, field, textField, actionDict = {}) {
  const value = textField ? readScenePath(scene, textField) : undefined;
  const numberTitle = sayActionNumber(scene, textField, actionDict);
  const shownNumber = typeof value === "number" && isTimeAt(schema, scene, textField, actionDict) ? sayTime(value) : value;
  if (numberTitle && typeof value === "number") {
    return `${numberTitle}: ${shownNumber}`;
  }
  const countedName = sayCountedName(schema, scene.data, field);
  if (countedName) {
    return countedName;
  }
  // a word in a part of a thing that is named by its boxes (the status number of a request's answer) stands for that thing
  const isInPart = /^\w+\.\d+$/.test(field) && String(textField ?? "").startsWith(`${field}.`) && textField.slice(field.length + 1).includes(".");
  if (isInPart && readFieldSchema(schema, field.slice(0, field.lastIndexOf("."))).item_name !== undefined) {
    return sayItemName(schema, scene.data, field);
  }
  const isPicture = Boolean(textField) && isPictureField(schema, textField);
  const boxSchema = textField ? readFieldSchema(schema, textField) : {};
  if (typeof boxSchema.picked_name === "string") {      // the thing whose number the box holds: "The globe", never "Starting longitude 10"
    return boxSchema.picked_name;
  }
  if (Array.isArray(boxSchema.enum) && value !== undefined) {
    return sayChoice(boxSchema, value);
  }
  const twoEnds = typeof value === "number" ? sayTwoEnds(schema, scene.data, field) : "";      // a flow is known by its ends, not by its size
  const numberOwner = typeof value === "number" ? sayNumberOwner(schema, scene.data, textField) : "";
  if (twoEnds || numberOwner) {
    return twoEnds || numberOwner;
  }
  if (typeof value === "string" && value.trim() !== "" && !isPicture && !boxSchema.pattern) {      // a text held to a pattern ("00101101") is no words
    const words = sayPictureName(value) || dropStars(value);
    const lineOf = isSmallLine(schema, scene.data, field, textField) ? sayItemName(schema, scene.data, field) : words;
    return lineOf === words ? words : `${words} (${lineOf})`;
  }
  const isOwnBox = field === textField;
  const item = readScenePath(scene, field);
  const ownWords = [item?.title, item?.text].find((words) => typeof words === "string" && words.trim() !== "");
  const isNumbered = /\.\d+$/.test(field) && readFieldSchema(schema, field.slice(0, field.lastIndexOf("."))).item_name !== undefined;      // "Mark 2", also picked by its ring
  const itemName = isOwnBox && !isNumbered && !isNumberPair(item) ? "" :sayItemName(schema, scene.data, field) || (ownWords ?? "").trim();
  const isInOneThing = isPicture && !isOwnBox && isRecord(item) && !/\.\d+$/.test(field) && !ANIMATION_PATH.test(field);      // the phone's recording, beside the cabinet's
  const boxTitle = (isInOneThing && readFieldSchema(schema, field).title) || boxSchema.title;
  const boxName = boxTitle && typeof value === "number" ? `${boxTitle} ${shownNumber}` : isPicture || boxSchema.pattern ? boxTitle : "";
  const writtenBy = ANIMATION_PATH.test(field) && item?.action ? actionDict[item.action]?.event_fields?.[String(textField).split(".").pop()]?.title : "";      // words the tool writes while their box is empty
  return itemName || boxName || writtenBy || sayTwoEnds(schema, scene.data, field) || sayOwnNumber(schema, value, field) || sayPlaceName(schema, field) || (typeof value === "number" ? `Number ${value}` : value === null ? NO_NUMBER_YET : "This item");
}

// Give me the name of an arrow or a line by the two things it joins ("Order → Pay"), or "" for a thing that joins none.
function sayTwoEnds(schema, data, field) {
  const item = ANIMATION_PATH.test(field) ? undefined : readFieldValue(data, field);
  return isRecord(item) && item.from !== undefined && item.to !== undefined ? sayItemByChoices(item, readFieldSchema(schema, field), schema, data) ?? "" : "";
}

// Give me the name of a thing that has no words of its own, from the form: "Ramps, number 1" for an item of a list, the title of a box
// alone, or "" for a step of an animation.
function sayPlaceName(schema, field) {
  const found = /^(.+)\.(\d+)$/.exec(field);
  const {title} = ANIMATION_PATH.test(field) ? {} : readFieldSchema(schema, found ? found[1] : field);
  return title ? `${title}${found ? `, number ${Number(found[2]) + 1}` : ""}` : "";
}

// Give me what typing under a phone's picture changed, for the note and for Undo: a box that stands alone by its own title ("The person's words changed"),
// a thing of a list by its name ("Words of Clay changed").
export function sayTyped(schema, {field, textField}, thingName, isNumber) {
  const {title} = field === textField && !ANIMATION_PATH.test(field) ? readBoxSchema(schema, undefined, field) : {};
  const isOwnNumber = isNumber && /^(Number )?-?\d+(\.\d+)?$/.test(thingName);      // a cell called by its number
  return `${title || (isOwnNumber ? thingName : thingName === NO_NUMBER_YET ? "Number" :`${isNumber ? "Number" : "Words"} of ${thingName}`)} changed`;
}

// Give me what a drop on the picture did, for the note and for Undo: "Arrow from Toilet to Kitchen added" when a list of links
// grew by one, else "Moved Clay".
export function sayDrop(schema, oldData, newData, path) {
  for (const [key, list] of Object.entries(newData || {})) {
    const link = Array.isArray(list) && list.length === (oldData?.[key]?.length ?? 0) + 1 ? list[list.length - 1] : null;
    if (!link || link.from === undefined || link.to === undefined) {
      continue;
    }
    const nameOf = (id) => {
      const found = Object.entries(newData).flatMap(([listKey, items]) => (Array.isArray(items) ? items.map((item, place) => [item, `${listKey}.${place}`]) : []))
        .find(([item]) => item?.id === id);
      return (found && sayItemName(schema, newData, found[1])) || String(id);
    };
    return `${schema?.properties?.[key]?.has_no_direction ? "Link" : "Arrow"} from ${nameOf(link.from)} to ${nameOf(link.to)} added`;
  }
  const boxName = sayPlaceName(schema, path).replace(/^The /, "the ");
  return `Moved ${(isPictureField(schema, path) ? "" : sayItemName(schema, oldData, path)) || boxName || "it"}`;      // a picture's own value is a file's name
}

// The boxes of a number a pull sets (a needle's reading, a slice's share, a bar's length, where a zone ends, a clock's time), not those of a place.
const PULLED_NUMBER = /^(start|animations\.\d+\.events\.\d+\.targets\.\d+|.+\.((?:\w+_)?value|(?:\w+_)?gb|to|values\.\d+(\.\d+)?))$/;

// Give me what a pull on the picture did, for the note and for Undo: "Set to 62", "Search set to 60, Social set to 13", else as `sayDrop`.
// `scene` and `actionDict` tell which numbers are times ("Set to 03:05").
export function sayPull(schema, oldData, newData, path, values, actionDict = {}, scene = {data: oldData}) {
  const sayValue = (box, value) => (typeof value === "number" && isTimeAt(schema, scene, box, actionDict) ? sayTime(value) : value);
  const valueList = Object.entries(values).filter(([box]) => !(box.endsWith("_text") && box.replace(/_text$/, "_value") in values));     // words that follow their number
  const isNumber = (value) => typeof value === "number" || /^\d{1,2}:\d{2}$/.test(value);
  if (!valueList.every(([box, value]) => (PULLED_NUMBER.test(box) || sayNumberOwner(schema, oldData, box) !== "") && isNumber(value))) {
    const animationSet = new Set(valueList.map(([box]) => /^animations\.(\d+)\./.exec(box)?.[1]));      // a walk belongs to one animation: the note says which
    const [place] = animationSet;
    return `${sayDrop(schema, oldData, newData, path)}${animationSet.size === 1 && place !== undefined ? ` in animation ${Number(place) + 1}` : ""}`;
  }
  const setList = valueList.map(([box, number]) => {
    const value = sayValue(box, number);
    const sharePath = /^(.+\.\d+)\.gb$/.exec(box)?.[1];
    const itemPath = sharePath ?? /^[^.]+\.\d+/.exec(box)?.[0] ?? "";
    const boxTitle = /_gb$/.test(box) ? readFieldSchema(schema, box).title : undefined;      // one of several sizes of a thing: the note says which
    if (boxTitle) {
      return {name: `${sayItemName(schema, oldData, itemPath)}: “${boxTitle}”`, value};
    }
    return {name: sayNumberOwner(schema, oldData, box) || (itemPath && !box.startsWith("animations.") ? sayItemName(schema, oldData, itemPath) : ""), value};
  });
  return setList.every(({name}) => name === "") ? `Set to ${setList.map(({value}) => value).join(" and ")}`
    : setList.map(({name, value}) => `${name || "It"} set to ${value}`).join(", ");
}

// Give me the data with the list item at the path ("choices.1") moved to the place of the one at `targetPath`, as it is
// after as many Move earlier or later as lie between them, or null when the two are no two items of one list.
export function moveFieldItem(data, path, targetPath, schema) {
  const partList = splitPath(path);
  const targetList = splitPath(targetPath);
  const from = partList.pop();
  const to = targetList.pop();
  const listPath = partList.join(".");
  if (typeof from !== "number" || typeof to !== "number" || from === to || listPath !== targetList.join(".")
      || !Array.isArray(readFieldValue(data, listPath)) || sayWhyStuck(schema, data, path, targetPath) !== "") {
    return null;
  }
  const direction = Math.sign(to - from);
  let moved = data;
  for (let place = from; place !== to; place += direction) {
    moved = changeAt(moved, partList, (held) => {
      const next = [...held];
      [next[place], next[place + direction]] = [next[place + direction], next[place]];
      return next;
    });
    if (partList.length === 1) {      // only a list of the content itself is followed by place
      const edit = {kind: "move", index: place, direction};
      moved = followPlaces(schema, moved, partList[0], edit);
      for (const [key, field] of Object.entries(schema?.properties || {})) {
        if (field.index_of === partList[0] && typeof moved[key] === "number") {
          moved = {...moved, [key]: followItemPlace(moved[key], edit, readFieldValue(moved, listPath).length)};
        }
      }
    }
  }
  return moved;
}

// Does `value` hold everything `known` holds? A tool's page fills in defaults, so it may hold more.
function holdsAll(value, known) {
  if (known === null || typeof known !== "object") {
    return value === known;
  }
  return value !== null && typeof value === "object" && Object.keys(known).every((key) => holdsAll(value[key], known[key]));
}

// Give me the path under `path` in `node` of the item with this id, or "" when there is none.
function findIdPath(node, id, path) {
  if (node === null || typeof node !== "object") {
    return "";
  }
  if (node.id === id) {
    return path;
  }
  for (const [key, child] of Object.entries(node)) {
    const found = findIdPath(child, id, `${path}.${key}`);
    if (found) {
      return found;
    }
  }
  return "";
}

// Give me the path of the words of a picked thing after it moved from `field` to `newField`: they go with it when they are its own (one of its
// boxes, or the thing itself in a list of plain words); a text of another part of the content (a racer's value in a period) keeps its place.
export function followTextField(textField, field, newField) {
  const isOwn = textField === field || String(textField ?? "").startsWith(`${field}.`);
  return isOwn ? newField + textField.slice(field.length) : textField ?? "";
}

// A thing was pulled on the picture and its page gave new data. Give me the path the thing at `path` has there: its new
// place in its list or under another item, or the same path when it only changed its own values.
export function findMovedField(oldData, newData, path) {
  const thing = readFieldValue(oldData, path);
  const partList = splitPath(path);
  const from = partList.pop();
  if (thing === undefined || typeof from !== "number") {
    return path;
  }
  if (thing?.id !== undefined) {
    const listName = String(partList[0]);
    return findIdPath(newData[listName], thing.id, listName) || path;
  }
  const listPath = partList.join(".");
  const oldList = readFieldValue(oldData, listPath);
  const newList = readFieldValue(newData, listPath);
  if (!Array.isArray(newList) || newList.length !== oldList.length || holdsAll(newList, oldList)) {
    return path;
  }
  const others = oldList.filter((_, place) => place !== from);
  const to = newList.findIndex((_, place) => holdsAll(newList, [...others.slice(0, place), thing, ...others.slice(place)]));
  return to < 0 ? path : `${listPath}.${to}`;
}

// Give me the data with every number that is the place of one of this list's items (`index_of`: a quiz's right answer)
// following its item; the number of the removed item goes with it, so no other item takes its meaning unasked.
function followIndexes(schema, data, listKey, removedPlace) {
  let followed = data;
  for (const [key, field] of Object.entries(schema?.properties || {})) {
    if (field.index_of !== listKey || typeof followed[key] !== "number") {
      continue;
    }
    const place = followItemPlace(followed[key], {kind: "remove", index: removedPlace}, followed[listKey].length);
    const {[key]: old, ...rest} = followed;
    followed = place === undefined ? rest : {...followed, [key]: place};
  }
  return followed;
}
