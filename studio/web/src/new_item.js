// What a new item of a list starts as, whoever adds it: the form's "+ Add" and the bar's "Add" over the picture.
import {
  chooseNewItemIdBase, chooseNewItemIds, chooseNewShownText, collectIdFields, fillNewPairText, fillNewPlainText, findStartBetween, listChoicesFrom, makeFreeId,
} from "./project_model.js";
import {placeOnPlot} from "./curve_things.js";
import {placeOnPlane} from "./figure_things.js";
import {placeOnLine} from "./line_things.js";
import {placeOnFreeFace} from "./photo_place.js";
import {WIDE_FRAME, continueSeries, fillMatrix, fillNewShownName, fillRequiredText, findFreePlace, isRecord, isShownForRecord, listFreeChoices, readFrameRange} from "./schema_rules.js";

// The key a schema's `anyOf` of `{required: [key]}` offers, one for each way to fill the object (a cell holds a word, a
// formula, a diagram: one of them); empty when the `anyOf` is something else.
export function findOneOfKeys(schema) {
  const alternativeList = schema.anyOf || [];
  const isKeyChoice = alternativeList.length > 1 && alternativeList.every((entry) => !entry.type && !entry.enum
    && Array.isArray(entry.required) && entry.required.length === 1);
  return isKeyChoice ? alternativeList.map((entry) => entry.required[0]) : [];
}

// Give me the empty value a schema asks for, to add a new item to a list.
export function buildEmptyValue(schema) {
  if (!schema) {
    return "";
  }
  if ("const" in schema) {
    return schema.const;
  }
  if (isRecord(schema.matrix_by)) {                  // a matrix that moves nothing yet
    return fillMatrix(undefined, Object.values(schema.matrix_by)[0]);
  }
  if (schema.default !== undefined && schema.type !== "boolean") {    // a start the contract gives a text, a number or a choice (a pendulum hangs from 960); a flag's default is how the page draws it
    return JSON.parse(JSON.stringify(schema.default));
  }
  if (schema.enum) {
    return schema.enum[0];
  }
  const alternativeList = schema.anyOf || schema.oneOf || [];
  if (alternativeList.length > 0 && alternativeList.every((entry) => entry.type || entry.enum)) {
    return buildEmptyValue(alternativeList[0]);
  }
  const type = Array.isArray(schema.type) ? schema.type[0] : schema.type;
  switch (type) {
    case "object": {
      const value = {};
      for (const key of schema.required || []) {
        value[key] = buildEmptyValue((schema.properties || {})[key]);
      }
      const oneOfKeyList = findOneOfKeys(schema);
      if (oneOfKeyList.length > 0) {                 // an object that holds one of several things starts with the first
        value[oneOfKeyList[0]] = buildEmptyValue(schema.properties[oneOfKeyList[0]]);
      }
      return value;
    }
    case "array": {
      if (Array.isArray(schema.prefixItems)) {         // a pair: each place starts as its own kind of value (a key, a bucket number)
        return schema.prefixItems.slice(0, schema.minItems ?? schema.prefixItems.length).map(buildEmptyValue);
      }
      const value = [];
      for (let index = 0; index < (schema.minItems || 0); index += 1) {
        value.push(buildEmptyValue(schema.items));
      }
      return value;
    }
    case "number":
    case "integer":
      return schema.minimum ?? (schema.exclusiveMinimum === undefined ? 0 : schema.exclusiveMinimum + 1);
    case "boolean":
      return false;
    default:
      return "";
  }
}

// Give me the words or the ids a list that may not repeat does not hold yet, or undefined for a list that may.
export function listFreeItemChoices(listSchema, itemList, dataSchema, data) {
  const path = (listSchema.items || {}).choose_from;
  return listFreeChoices(listSchema, itemList, path === undefined ? [] : listChoicesFrom(dataSchema, data, path).map((choice) => choice.id));
}

const NEW_WORD = "New";      // what a text a new thing needs says until the person types their own

// Is this text still the word a new thing started with ("New", "New 2"), to be typed over?
export function isNewWord(text) {
  return typeof text === "string" && new RegExp(`^${NEW_WORD}( \\d+)?$`, "i").test(text);
}

// Give me the value a text box of a new thing starts with when `value` is one it does not take: the first id of the list it chooses from, the
// first of its fixed words, "New" (in small letters where only those are taken), or what the thing beside it holds (a colour). A picture not
// chosen yet stays empty: the live view draws its place.
function fitText(value, field, key, besideValue, dataSchema, data) {
  if (field.choose_from !== undefined) {
    const idList = listChoicesFrom(dataSchema, data, field.choose_from).map((choice) => choice.id);
    return idList.includes(String(value)) ? value : idList[0] ?? value;
  }
  if (Array.isArray(field.enum)) {
    return field.enum.includes(value) ? value : field.enum[0];
  }
  if (field.names_from !== undefined && value === besideValue) {      // a name the tool knows (a country) is the person's to choose: the neighbour's would stand there twice
    return "";
  }
  const isTaken = (text) => typeof text === "string" && text.length >= (field.minLength ?? 0) && (field.pattern === undefined || new RegExp(field.pattern, "u").test(text));
  if (isTaken(value) || key === "src" || typeof value !== "string") {
    return value;
  }
  return [NEW_WORD, NEW_WORD.toLowerCase(), besideValue].find(isTaken) ?? value;
}

// Give me the part of a new thing with every value one its box takes, at any depth: a part sits in a memory block that exists, a number has
// words for its unit. A list of names that may not repeat holds only names that exist.
function fitPart(value, schema, key, besideValue, dataSchema, data) {
  if (!isRecord(schema)) {
    return value;
  }
  if (Array.isArray(value)) {
    const besideList = Array.isArray(besideValue) ? besideValue : [];
    if (Array.isArray(schema.items?.prefixItems)) {      // a group's dots: a group with none is not seen, so it starts with one in the middle of its neighbour's
      const isDotList = value.length === 0 && besideList.length > 0 && besideList.every((dot) => Array.isArray(dot) && dot.every((number) => typeof number === "number"));
      return isDotList ? [besideList[0].map((number, place) => (number + besideList[besideList.length - 1][place]) / 2)] : value;
    }
    return !isRecord(schema.items) ? value : value.map((each, place) => {
      const besideItem = besideList[Math.min(place, besideList.length - 1)];
      // a size the neighbour's part has (its gigabytes) is needed to draw this one too
      const sizeDict = isRecord(each) && isRecord(besideItem) ? Object.fromEntries(Object.entries(besideItem).filter(([, number]) => typeof number === "number")) : {};
      return fitPart(isRecord(each) ? {...sizeDict, ...each} : each, schema.items, key, besideItem, dataSchema, data);
    });
  }
  if (isRecord(value)) {
    const childDict = schema.properties || {};
    return Object.fromEntries(Object.entries(value).map(([name, child]) => (
      [name, name === "id" ? child : fitPart(child, childDict[name], name, isRecord(besideValue) ? besideValue[name] : undefined, dataSchema, data)])));
  }
  return [schema.type].flat().includes("string") || Array.isArray(schema.enum) ? fitText(value, schema, key, besideValue, dataSchema, data) : value;
}

// Give me the items of a list of links as a new one must not repeat them: a link with no direction (`has_no_direction`) is the same drawn back.
function listTakenLinks(listSchema, itemList) {
  return listSchema.has_no_direction === true ? itemList.flatMap((link) => [link, {...link, from: link?.to, to: link?.from}]) : itemList;
}

// Does a link with no direction join every two things already, so that a new one would only lie on another?
export function isEveryPairJoined(listSchema, itemList, dataSchema, data) {
  const idPath = listSchema.items?.properties?.from?.choose_from;
  if (listSchema.has_no_direction !== true || idPath === undefined) {
    return false;
  }
  const count = listChoicesFrom(dataSchema, data, idPath).length;
  const pairSet = new Set(itemList.filter((link) => link?.from !== link?.to).map((link) => [link?.from, link?.to].map(String).sort().join("\n")));
  return pairSet.size >= count * (count - 1) / 2;
}

// Give me why the list takes no more, in the words its Add shows, or "" while it does: the form and the bar over the picture both ask here.
export function sayWhyFull(listSchema, itemList, dataSchema, data) {
  if (isEveryPairJoined(listSchema, itemList, dataSchema, data)) {
    return "every two are joined";
  }
  if (listFreeItemChoices(listSchema, itemList, dataSchema, data)?.length === 0) {
    return "every choice is in";
  }
  return listSchema.maxItems !== undefined && itemList.length >= listSchema.maxItems ? "list full" : "";
}

const CROSSED_WITHIN = 0.5;      // a link that comes nearer than half a step to the middle of a place runs over the thing standing there

// Give me the places of a grid the links between its things run over, as items that hold them: a new thing there would stand on a link.
function listCrossedPlaces(listSchema, itemList, data) {
  const {keys, clear_of: linkKey} = listSchema.distinct;
  const linkList = Array.isArray(data?.[linkKey]) ? data[linkKey] : [];
  if (linkKey === undefined || !itemList.some((item) => item?.[keys[0]] !== undefined)) {
    return [];
  }
  const placeById = new Map(itemList.map((item, index) => [String(item?.id), [item?.[keys[0]] ?? index, item?.[keys[1]] ?? 0]]));
  return linkList.flatMap(({from, to}) => {
    const [start, end] = [placeById.get(String(from)), placeById.get(String(to))];
    if (!start || !end) {
      return [];
    }
    const [across, down] = [end[0] - start[0], end[1] - start[1]];
    const [columnList, rowList] = [0, 1].map((axis) => Array.from({length: Math.abs(end[axis] - start[axis]) + 1}, (_, step) => Math.min(start[axis], end[axis]) + step));
    return columnList.flatMap((column) => rowList.map((row) => [column, row]))
      .filter(([column, row]) => Math.abs(across * (row - start[1]) - down * (column - start[0])) / (Math.hypot(across, down) || 1) < CROSSED_WITHIN)
      .map((place) => ({[keys[0]]: place[0], [keys[1]]: place[1]}));
  });
}

// Give me the next ready thing of a list that holds some for the kind of the content (`starts_as`: a plane's square, its letter F, an arrow, each at a place
// of its own): one of a kind the list lacks first, else one whose place is free; undefined for any other list, or when all of them are there.
function takeReadyThing(listSchema, itemList, dataSchema, data) {
  const kindKey = dataSchema?.kind_field ?? "kind";
  const kind = data?.[kindKey] ?? dataSchema?.properties?.[kindKey]?.enum?.[0];
  const readyList = isRecord(listSchema.starts_as) ? listSchema.starts_as[kind] ?? [] : [];
  const isSame = (first, second, keyList) => keyList.every((key) => JSON.stringify(first?.[key]) === JSON.stringify(second?.[key]));
  const lookKeys = Object.keys(listSchema.items?.properties || {}).filter((key) => Array.isArray(listSchema.items.properties[key].enum));
  const placeKeys = Object.entries(listSchema.items?.properties || {}).filter(([, field]) => field.type === "array").map(([key]) => key);
  const ready = readyList.find((thing) => !itemList.some((item) => isSame(item, thing, lookKeys)))
    ?? readyList.find((thing) => !itemList.some((item) => isSame(item, thing, placeKeys)));
  return ready && structuredClone(ready);
}

const SPOT_STEP = 0.08;              // a new dot stands this share of an axis from the picked one, or a few such steps
const SPOT_ROOM = 0.05;              // and at least this share from every other
const SPOT_RINGS = 12;
const SPOT_TURNS = 12;

// Give me the free place for a new dot near the picked one, inside both axes (`free_in: {"ranges": ["x_range", "y_range"], "among": "groups[].points"}`:
// the boxes that hold the axes' from and to, and all the dots). `wanted` is the place it takes when that is free: half way to the next dot.
function findFreeSpot(rule, wanted, beside, data) {
  const [ownerKey, listKey] = rule.among.split("[].");
  const takenList = (data?.[ownerKey] || []).flatMap((owner) => owner?.[listKey] || []);
  const axisList = rule.ranges.map((key, axis) => {
    const held = takenList.map((spot) => spot[axis]);
    const [from, to] = data?.[key] ?? [Math.min(...held), Math.max(...held)];
    return to > from ? {from, to} : {from: from - 1, to: from + 1};      // one dot alone on axes that follow the dots
  });
  const roundOn = (value, {from, to}) => {
    const digits = Math.max(0, 2 - Math.floor(Math.log10(to - from)));
    return Number(value.toFixed(digits));
  };
  const share = (first, second) => Math.hypot(...axisList.map(({from, to}, axis) => (first[axis] - second[axis]) / (to - from)));
  const isFree = (spot) => spot.every((value, axis) => value >= axisList[axis].from && value <= axisList[axis].to)
    && takenList.every((taken) => share(taken, spot) >= SPOT_ROOM);
  const ringSpots = Array.from({length: SPOT_RINGS * SPOT_TURNS}, (_, count) => {
    const reach = SPOT_STEP * (1 + Math.floor(count / SPOT_TURNS));
    const angle = (2 * Math.PI * (count % SPOT_TURNS)) / SPOT_TURNS;
    return [Math.cos(angle), Math.sin(angle)].map((part, axis) => roundOn(beside[axis] + part * reach * (axisList[axis].to - axisList[axis].from), axisList[axis]));
  });
  return [wanted.map((value, axis) => roundOn(value, axisList[axis])), ...ringSpots].find(isFree) ?? wanted;
}

// Give me the new thing with a number that still fits beside the others' where they share one total (`fits_in: {sum_of: "groups[].count", inside:
// "total"}`): a group beside 6 of 10 dots gets 4 at most, and its least number when nothing is left.
function takeWhatIsLeft(made, itemSchema, itemList, data) {
  return Object.entries(itemSchema.properties || {}).reduce((fitted, [key, {fits_in: fit, minimum = 0}]) => {
    if (fit?.sum_of === undefined || typeof fitted[key] !== "number" || typeof data?.[fit.inside] !== "number") {
      return fitted;
    }
    const taken = itemList.reduce((sum, item) => sum + (typeof item?.[key] === "number" ? item[key] : 0), 0);
    return {...fitted, [key]: Math.max(minimum, Math.min(fitted[key], data[fit.inside] - taken))};
  }, made);
}

// Give me the new thing with the lists that follow its neighbour's (`like_beside: {"value": 0, "text": null}` on the list: a new block has the same units
// as the one beside it, each number 0 and no words of its own): what the neighbour measured is never copied as if it were measured again.
function followListsBeside(made, itemSchema, beside) {
  const ruledList = Object.entries(itemSchema.properties || {}).filter(([key, field]) => isRecord(field.like_beside) && Array.isArray(beside?.[key]));
  const blank = (part, rule) => Object.fromEntries(Object.entries({...structuredClone(part), ...rule}).filter(([, value]) => value !== null));
  return {...made, ...Object.fromEntries(ruledList.map(([key, field]) => [key, beside[key].map((part) => blank(part, field.like_beside))]))};
}

const FRAME_STEP_SHARE = 0.25;     // the places tried for a new picture lie this share of its size apart ...
const FRAME_REACH = 24;            // ... this many of them to each side of the picture beside it
const NAME_ROOM_SHARE = 0.25;      // the room under a picture for its name, as a share of its height

// Give me the place {x, y} of a new picture of a frame (`distinct: {"keys": ["x", "y"], "in_frame": true}`: its middle in pixels, beside a width and a
// height): the nearest one to the picture beside it where it stands whole in the frame and covers no other, else the one that covers the least.
function findRoomyPlace(made, beside, itemList, itemSchema, frame) {
  const [across, down] = ["x", "y"].map((key) => readFrameRange(itemSchema.properties[key], frame, made));
  const keepIn = (value, {minimum, maximum}) => (maximum < minimum ? (minimum + maximum) / 2 : Math.max(minimum, Math.min(maximum, value)));
  const measureCover = (spot) => itemList.reduce((sum, other) => {
    const wide = Math.min(spot.x + made.width / 2, other.x + other.width / 2) - Math.max(spot.x - made.width / 2, other.x - other.width / 2);
    const high = Math.min(spot.y + made.height * (0.5 + NAME_ROOM_SHARE), other.y + other.height * (0.5 + NAME_ROOM_SHARE)) - Math.max(spot.y - made.height / 2, other.y - other.height / 2);
    return sum + Math.max(0, wide) * Math.max(0, high);
  }, 0);
  const countList = Array.from({length: 2 * FRAME_REACH + 1}, (_, at) => at - FRAME_REACH);
  const spotList = countList.flatMap((column) => countList.map((row) => ({
    x: Math.round(keepIn(beside.x + column * FRAME_STEP_SHARE * made.width, across)), y: Math.round(keepIn(beside.y + row * FRAME_STEP_SHARE * made.height, down))})));
  const measured = spotList.map((spot) => ({spot, cover: measureCover(spot), away: Math.hypot(spot.x - beside.x, spot.y - beside.y)}));
  return measured.reduce((best, each) => (each.cover < best.cover || (each.cover === best.cover && each.away < best.away) ? each : best)).spot;
}

// Give me the new thing as the picture can draw it at once, whoever made it: with values its boxes take, at a free place, not joining two
// things that are joined already, and in a list that says so (`starts_like_last`: a figure's parts, whose needs depend on their kind) with the
// parts of the thing beside it, or with the boxes it names (`copies_beside`: a contender's score). `besideIndex` is the place of the thing it was added beside.
export function finishNewItem(options) {
  const placed = placeNewItem(options);
  const rule = options.listSchema.starts_with;      // boxes every new thing of the list starts with ({"held": true, "label": null}; null: left empty)
  return isRecord(rule) && isRecord(placed) ? Object.fromEntries(Object.entries({...placed, ...rule}).filter(([key, value]) => !(key in rule) || value !== null)) : placed;
}

function placeNewItem({made, listSchema, itemList, besideIndex, dataSchema, data, frame}) {
  const itemSchema = listSchema.items || {};
  const beside = itemList[besideIndex];
  const freeChoiceList = listFreeItemChoices(listSchema, itemList, dataSchema, data);
  if (freeChoiceList !== undefined) {
    return freeChoiceList.includes(made) ? made : freeChoiceList[0];
  }
  if (listSchema.counts) {      // a new shell holds an electron, or nothing of it but its ring would be seen
    return listSchema.counts.start;
  }
  if (!isRecord(made)) {
    const fitted = fitPart(made, itemSchema, "", beside, dataSchema, data);
    return isRecord(listSchema.free_in) && Array.isArray(beside) ? findFreeSpot(listSchema.free_in, fitted, beside, data) : fitted;
  }
  const ready = takeReadyThing(listSchema, itemList, dataSchema, data);
  if (ready) {
    const takenSet = new Set();
    collectIdFields(data, takenSet);
    return {...ready, id: makeFreeId([...takenSet], ready.id)};
  }
  const wordKeyList = ["id", "text", "label", listSchema.shown_text, ...Object.keys(listSchema.look_of_place || {})];      // the look its place gives is its own too
  const begun = listSchema.starts_like_last === true && isRecord(beside)
    ? {...structuredClone(Object.fromEntries(Object.entries(beside).filter(([key]) => !wordKeyList.includes(key)))),
       ...Object.fromEntries(Object.entries(made).filter(([key]) => wordKeyList.includes(key)))}
    : Array.isArray(listSchema.copies_beside) && isRecord(beside)
      ? {...made, ...Object.fromEntries(listSchema.copies_beside.filter((key) => beside[key] !== undefined).map((key) => [key, structuredClone(beside[key])]))} : made;
  const freeKey = listSchema.takes_free;                 // a kind nobody in the list has yet, so the new thing has a colour of its own; a memory no other share sits in
  const freeBox = itemSchema.properties?.[freeKey];
  const kindList = freeBox?.enum ?? (freeBox?.choose_from ? listChoicesFrom(dataSchema, data, freeBox.choose_from).map(({id}) => id) : []);
  const freeKind = kindList.find((kind) => itemList.every((item) => item?.[freeKey] !== kind));
  const copied = freeKind ? {...begun, [freeKey]: freeKind} : begun;
  const idPattern = itemSchema.properties?.id?.pattern;
  const isIdRefused = typeof copied.id === "string" && copied.id !== "" && idPattern !== undefined && !new RegExp(idPattern, "u").test(copied.id);
  const takenIdSet = new Set();
  collectIdFields(data, takenIdSet);
  const named = isIdRefused ? {...copied, id: makeFreeId([...takenIdSet], NEW_WORD.toLowerCase())} : copied;      // a photo known by its id alone: "new", as its box takes it
  const fitted = fitPart(named, itemSchema, "", beside, dataSchema, data);
  // the ends of a new line are chosen anew when another line has them; the ends a person sees free stay
  const endKeyList = Object.entries(itemSchema.properties || {}).filter(([key, field]) => field.choose_from !== undefined && fitted[key] !== undefined).map(([key]) => key);
  const isSameEnds = listSchema.starts_like_last !== true && endKeyList.length > 1 && listTakenLinks(listSchema, itemList).some((item) => isRecord(item) && endKeyList.every((key) => item[key] === fitted[key]));
  const joined = isSameEnds
    ? chooseNewItemIds({...fitted, ...Object.fromEntries(endKeyList.map((key) => [key, ""]))}, itemSchema, dataSchema, data, listTakenLinks(listSchema, itemList), listSchema.no_loops) : fitted;
  // the free place nearest to the thing beside it
  const nearList = isRecord(beside) ? [...itemList.filter((_, place) => place !== besideIndex), beside] : itemList;
  if (listSchema.on_line !== undefined && isRecord(beside)) {
    return placeOnLine(listSchema.on_line, joined, itemList, besideIndex, data);
  }
  if (listSchema.on_plane === "point") {
    return placeOnPlane(joined, beside, itemList, data);
  }
  if (listSchema.on_plot === "curve") {
    return placeOnPlot(joined, data);
  }
  if (!isRecord(listSchema.distinct)) {
    return followListsBeside(takeWhatIsLeft(joined, itemSchema, itemList, data), itemSchema, beside);
  }
  // a box on a photo (`sizes`: the keys of its width and height, as shares) stays inside the photo with its whole size
  const keyList = listSchema.distinct.keys;
  if (keyList.some((key) => itemSchema.properties?.[key] && !isShownForRecord(itemSchema.properties[key], itemSchema, joined))) {      // its kind has no place (a change of the whole screen)
    return joined;
  }
  const roomDict = Object.fromEntries((listSchema.distinct.sizes || []).filter((sizeKey) => typeof joined[sizeKey] === "number")
    .map((sizeKey) => keyList[listSchema.distinct.sizes.indexOf(sizeKey)])
    .map((key) => [key, {...itemSchema.properties[key], maximum: 1 - joined[listSchema.distinct.sizes[keyList.indexOf(key)]]}]));
  if (listSchema.distinct.in_frame === true && isRecord(beside)) {
    return {...joined, ...findRoomyPlace(joined, beside, itemList, itemSchema, frame ?? WIDE_FRAME)};
  }
  const roomySchema = {...itemSchema, properties: {...itemSchema.properties, ...roomDict}};
  // each item keeps its number here, since one with no place of its own stands at the place of its number
  const freePlace = findFreePlace([...nearList, ...listCrossedPlaces(listSchema, itemList, data)], roomySchema, listSchema.distinct);
  return {...joined, ...(Object.keys(freePlace).length > 0 ? freePlace : findFreePlace(nearList, roomySchema, listSchema.distinct))};
}

// Give me the new item of a list. An item with an id gets a free one, so the writer does not type it and two items never share one; the id
// starts from the item's kind when it has one ("button", "button2"), else from `idWord`. A text the schema needs non-empty starts as the
// example's text for that place, so the picture never goes empty from a new item; a list that shows its items by a text (`shown_text`) never
// gives two items one text; a list of plain values that may not repeat (`uniqueItems`) starts a new value with one it does not hold; a list
// whose items may not share a place (`distinct`) starts a new item in a free one; a box that names another part starts with one that exists.
// `record` is the part of the content that holds the list, `exampleList` the example's own list, `faceList` the faces found on the photo of a list of
// faces: a new card stands on the next one without a card, and is called "New", never by a name of the example's people.
export function buildListItem({faceList, ...options}) {
  const made = buildPlainItem(options);
  return faceList === undefined ? made : placeOnFreeFace(options.listSchema.items, {...made, name: "New"}, options.itemList, faceList);
}

// Give me the new item called "New", as the bar over the picture calls it, where its name would be the example's: "Add a cache" came back in a table the
// person had made their own. An item of a kind (a server) keeps its kind's word, and a name chosen from a list or of a set form stays.
function callItNew(item, listSchema, itemSchema) {
  const nameKey = listSchema.shown_text;
  const nameField = itemSchema.properties?.[nameKey];
  const hasKind = Object.entries(itemSchema.properties || {}).some(([key, field]) => Array.isArray(field.enum) && typeof item?.[key] === "string");
  const isFreeText = isRecord(item) && typeof item[nameKey] === "string" && item[nameKey] !== "" && nameField?.choose_from === undefined
    && nameField?.names_from === undefined && !Array.isArray(nameField?.enum) && nameField?.pattern === undefined;
  return isFreeText && !hasKind ? {...item, [nameKey]: NEW_WORD} : item;
}

function buildPlainItem({listSchema, itemList, exampleList, idWord, record, dataSchema, data, frame}) {
  const itemSchema = listSchema.items || {};
  const freeChoiceList = listFreeItemChoices(listSchema, itemList, dataSchema, data);
  if (freeChoiceList !== undefined) {
    return freeChoiceList[0];
  }
  if (isRecord(listSchema.start_between)) {                          // a bend of a route starts half way between the route's two places
    const middle = findStartBetween(listSchema.start_between, record, data);
    if (middle !== undefined) {
      return middle;
    }
  }
  const exampleItem = Array.isArray(exampleList) ? exampleList[Math.min(itemList.length, exampleList.length - 1)] : undefined;
  const filled = continueSeries(fillRequiredText(buildEmptyValue(itemSchema), itemSchema, exampleItem, itemList), itemSchema, itemList);
  // items shown by their picture's file have no words of their own: "Photo 1" would be read as a file
  const isShownByFile = Array.isArray(itemSchema.properties?.[listSchema.shown_text]?.prefix_choices);
  const named = isShownByFile ? filled
    : fillNewShownName(chooseNewShownText(callItNew(filled, listSchema, itemSchema), listSchema, itemSchema, exampleItem, itemList), listSchema, itemSchema, idWord, itemList);
  const joined = chooseNewItemIds(named, itemSchema, dataSchema, data, listTakenLinks(listSchema, itemList), listSchema.no_loops);
  const worded = fillNewPlainText(fillNewPairText(joined, itemSchema, itemList), itemSchema, itemList);
  const made = finishNewItem({made: worded, listSchema, itemList, besideIndex: itemList.length - 1, dataSchema, data, frame});
  if (!Array.isArray(itemSchema.required) || !itemSchema.required.includes("id")) {
    return made;
  }
  if (isRecord(listSchema.starts_as) || listSchema.on_plane !== undefined) {              // a ready thing has its own name already, and a point its letter
    return made;
  }
  const takenIdSet = new Set(itemList.map((item) => (item && item.id !== undefined ? String(item.id) : undefined)).filter((id) => id !== undefined));
  collectIdFields(data, takenIdSet);                 // an id is free in the whole content: two slots of two frames never share one
  return {...made, id: makeFreeId([...takenIdSet], chooseNewItemIdBase(made, idWord))};
}
