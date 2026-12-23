// What a tool's data schema says about which fields its content needs, for the content form: a schema may hold
// `allOf` pairs of `if {properties: {kind: {const: "quote"}}}` and `then {required: ["text", "author"]}`, one for each
// value of one field. The form reads them, so no table of the tools' kinds is written in the page.

// Give me {key, requiredByValue} for a schema whose `allOf` holds such pairs for one field: the field's name and, for
// each value, the fields that value requires; null when the schema holds none.
export function readRequiredByValue(schema) {
  const requiredByValue = {};
  let key = null;
  for (const rule of schema.allOf || []) {
    const conditionList = Object.entries((rule.if || {}).properties || {});
    const requiredList = (rule.then || {}).required;
    if (conditionList.length !== 1 || !Array.isArray(requiredList)) {
      continue;
    }
    const [conditionKey, condition] = conditionList[0];
    if (!("const" in condition) || (key !== null && key !== conditionKey)) {
      continue;
    }
    key = conditionKey;
    requiredByValue[condition.const] = requiredList;
  }
  return key === null ? null : {key, requiredByValue};
}

// Give me, for a record of the content, the keys the chosen value requires (`requiredKeySet`) and the keys only other
// values require (`hiddenKeySet`). A field no pair names stays shown, so does every field when the record's value is
// one no pair names. A record with no value yet takes the field's first choice, as the form's choice box shows it.
export function pickFieldsForValue(schema, record) {
  const rules = readRequiredByValue(schema);
  const empty = {requiredKeySet: new Set(), hiddenKeySet: new Set()};
  if (!rules) {
    return empty;
  }
  const firstChoice = (((schema.properties || {})[rules.key] || {}).enum || [])[0];
  const chosen = String((record || {})[rules.key] ?? firstChoice);
  if (!Object.hasOwn(rules.requiredByValue, chosen)) {
    return empty;
  }
  const requiredKeySet = new Set(rules.requiredByValue[chosen]);
  const hiddenKeySet = new Set(Object.values(rules.requiredByValue).flat().filter((key) => !requiredKeySet.has(key)));
  return {requiredKeySet, hiddenKeySet};
}

// Is a box shown for this record? A field's `shown_for` (`{"kind": ["input"]}`: only while the record's `kind` is an input,
// `{"donut": [true]}`: only while the box "donut" is ticked) names a field beside it and the choices that show the box; a field with
// none is always shown. A record with no value yet takes the field's first choice, as the form's choice box shows it, and a ticked box
// its `default` (unticked without one), as its checkbox shows it. `parentSchema` is the schema that holds the field.
export function isShownForRecord(fieldSchema, parentSchema, record) {
  for (const [key, choiceList] of Object.entries((fieldSchema || {}).shown_for || {})) {
    const siblingSchema = (parentSchema.properties || {})[key] || {};
    const firstChoice = siblingSchema.type === "boolean" ? (siblingSchema.default ?? false) : (siblingSchema.enum || [])[0];
    const chosen = String((record || {})[key] ?? firstChoice);
    if (!choiceList.map(String).includes(chosen)) {
      return false;
    }
  }
  return true;
}

// Give me the boxes of a record that exist only while they are shown (`only_while_shown` beside a `shown_for`: a move's place, which only a walk, a run
// or a drive has) after the box `changedKey` changed: a box that is now shown and has no value starts as an empty value of its schema (`buildEmpty`), a
// box that is now hidden loses its value. A box with no such key, a box whose `shown_for` does not name `changedKey` and a record with none are as they were.
// `buildEmpty(child, record)` gets the record too, so a start can depend on the record's other boxes (a place a step from the person).
// `only_while_shown: "optional"` is for a box that may be left out: it goes when it is hidden, and nothing is written for it when it is shown.
export function followShownBoxes(schema, record, changedKey, buildEmpty) {
  let followed = record;
  for (const [key, child] of Object.entries(schema.properties || {})) {
    if (!child.only_while_shown ||!isRecord(child.shown_for) || !Object.hasOwn(child.shown_for, changedKey)) {
      continue;
    }
    const isShown = isShownForRecord(child, schema, record);
    if (isShown && record[key] === undefined && child.only_while_shown === true) {
      followed = {...followed, [key]: buildEmpty(child, record)};
    } else if (!isShown && record[key] !== undefined) {
      followed = Object.fromEntries(Object.entries(followed).filter(([name]) => name !== key));
    }
  }
  return followed;
}

// Give me the part of a description a person can read, or undefined: it is written for the model that fills the box, so from the first code word on
// ("`resource:<file>`", "leave it out unless the lesson needs it: `corners`") it says nothing to a person.
function sayPlainDescription(description) {
  if (typeof description !== "string" || !description.includes("`")) {
    return description;
  }
  const plain = description.slice(0, description.indexOf("`"));
  const lastBreak = Math.max(...[".", ";", ":", ","].map((sign) => plain.lastIndexOf(sign)));
  const words = plain.slice(0, Math.max(0, lastBreak)).replace(/[;,:]?\s*leave it out unless the lesson needs it.*$/, "").trim();
  return words === "" ? undefined : words;
}

const NEEDED_TEXT = "Needed: the picture has an empty place until something is written here";      // under a needed text box that was emptied

// Give me the help a box shows under it: the sentence of the chosen option when the box has one for each option (`enum_hints`: {"park": "Grass with trees
// behind"}), else its own `hint`, else what its `description` says in plain words. A choice that may be left empty and is empty has no option chosen: it shows its own help.
export function readHintOf(schema, value, isRequired) {
  if (isRecord(schema.enum_hints) && Array.isArray(schema.enum)) {
    const hasStart = typeof schema.default === "string" && schema.enum.map(String).includes(schema.default);
    const shown = value ?? (hasStart ? schema.default : isRequired ? schema.enum[0] : undefined);     // the box shows the first option when it must hold one
    if (shown !== undefined && typeof schema.enum_hints[String(shown)] === "string") {
      return schema.enum_hints[String(shown)];
    }
  }
  const isPlainText = schema.type === "string" && !schema.enum && !schema.pattern && !schema.prefix_choices && !schema.value_prefix;
  if (isPlainText && isRequired && value === "") {
    return NEEDED_TEXT;
  }
  return schema.hint ?? sayPlainDescription(schema.description);
}

// Give me the id paths a box chooses from (`choose_from`: one path, or a list of paths for a box that names a person or a thing).
export function readChoicePaths(schema) {
  return [(schema || {}).choose_from].flat().filter((path) => typeof path === "string" && path !== "");
}

// Give me a number box's range in words: "1 to 36", "2 or more", "up to 50", "more than 0"; empty for a box with no limit.
export function describeNumberRange(schema) {
  const {minimum, maximum, exclusiveMinimum} = schema;
  if (exclusiveMinimum !== undefined) {
    return maximum !== undefined ? `more than ${exclusiveMinimum}, up to ${maximum}` : `more than ${exclusiveMinimum}`;
  }
  if (minimum !== undefined && maximum !== undefined) {
    return `${minimum} to ${maximum}`;
  }
  if (minimum !== undefined) {
    return `${minimum} or more`;
  }
  return maximum !== undefined ? `up to ${maximum}` : "";
}

// Give me the number the content holds at a path of keys ("buckets", "resize.buckets"); nothing when a part of the path is missing or
// the value is no number.
export function readDataNumber(data, path) {
  let found = data;
  for (const key of String(path).split(".")) {
    if (!isRecord(found)) {
      return undefined;
    }
    found = found[key];
  }
  return typeof found === "number" && !Number.isNaN(found) ? found : undefined;
}

export const WIDE_FRAME = [1920, 1080];     // the frame the contracts' examples and their numbers are written for

// Give me the least and the greatest a place's number may be inside the project's frame (`frame` is [width, height]): the field's
// `frame_range` ({axis: "x", margin: 40, half_of: "width"}) keeps the number `margin` pixels from the frame's edge on its axis, and half of
// the size the record beside it holds under `half_of` further in (an object's middle keeps its whole picture inside). Nothing for a
// field with no such key or a project with no frame.
export function readFrameRange(schema, frame, record) {
  const range = (schema || {}).frame_range;
  if (!isRecord(range) || !Array.isArray(frame)) {
    return undefined;
  }
  const margin = typeof range.margin === "number" ? range.margin : 0;
  const size = typeof range.half_of === "string" ? (record || {})[range.half_of] : undefined;
  const half = typeof size === "number" ? size / 2 : 0;
  const frameSize = frame[range.axis === "y" ? 1 : 0];
  return {minimum: margin + half, maximum: frameSize - margin - half};
}

// Give me the greatest a size may be in the project's frame (`frame` is [width, height]): a size whose `tall_frame_maximum` is {axis: "x"} (or "y")
// may be as wide (or high) as the frame itself in a tall frame, and keeps its `maximum`, or the frame's size when that is smaller, in any other.
// Nothing for a field with no such key or a project with no frame.
export function readFrameMaximum(schema, frame) {
  const limit = (schema || {}).tall_frame_maximum;
  if (!isRecord(limit) || !Array.isArray(frame)) {
    return undefined;
  }
  const frameSize = frame[limit.axis === "y" ? 1 : 0];
  return frame[0] < frame[1] ? frameSize : Math.min(schema.maximum, frameSize);
}

// Give me the data's numbers that a `frame_range` keeps inside the frame, written for the wide frame, scaled to the project's frame
// (an x by the frames' widths, a y by their heights), so a new scene made from a tool's example stands inside a tall frame too. A part
// of another kind, and every number with no such key (a size), is as it was. A wide frame gives the data as it is.
export function scaleToFrame(schema, value, frame) {
  if (!Array.isArray(frame) || (frame[0] === WIDE_FRAME[0] && frame[1] === WIDE_FRAME[1]) || !isRecord(schema)) {
    return value;
  }
  if (typeof value === "number" && isRecord(schema.frame_range)) {
    const axis = schema.frame_range.axis === "y" ? 1 : 0;
    return Math.round(value * frame[axis] / WIDE_FRAME[axis]);
  }
  if (Array.isArray(value)) {
    return value.map((item, place) => scaleToFrame(Array.isArray(schema.prefixItems) && schema.prefixItems[place] ? schema.prefixItems[place] : schema.items, item, frame));
  }
  if (isRecord(value) && isRecord(schema.properties)) {
    return Object.fromEntries(Object.entries(value).map(([key, part]) => [key, scaleToFrame(schema.properties[key], part, frame)]));
  }
  return value;
}

// Give me every animation number the data holds in a field the schema marks `animation_number` (a move's animation, a scenery's), at any depth.
export function collectAnimationNumbers(schema, value) {
  if (!isRecord(schema)) {
    return [];
  }
  if (schema.animation_number === true) {
    return Number.isInteger(value) ? [value] : [];
  }
  if (Array.isArray(value)) {
    return value.flatMap((item) => collectAnimationNumbers(schema.items, item));
  }
  if (isRecord(value) && isRecord(schema.properties)) {
    return Object.entries(schema.properties).flatMap(([key, child]) => collectAnimationNumbers(child, value[key]));
  }
  return [];
}

// Give me the most a number may be where it must fit a total (`fits_in`): the total itself, or what the same number of the list's other items
// leaves of it, never less than the box's least number; nothing for a box with no such total. `record` is the item the box belongs to.
function findRoomLeft(schema, data, record) {
  const fit = schema.fits_in;
  const total = fit && fit.with === undefined ? readDataNumber(data, fit.inside) : undefined;
  if (total === undefined || fit.sum_of === undefined) {
    return total;
  }
  const [, listKey, key] = /^(\w+)\[\]\.(\w+)$/.exec(fit.sum_of) ?? [];
  const numberOf = (item) => (isRecord(item) && typeof item[key] === "number" ? item[key] : 0);
  const taken = (Array.isArray(data[listKey]) ? data[listKey] : []).reduce((sum, item) => sum + numberOf(item), 0) - numberOf(record);
  return Math.max(schema.minimum ?? 0, total - taken);
}

// Give me the number box's schema with its greatest number filled in from the content: a whole number whose `less_than` ("buckets")
// names a number of the content stays below it, and a number whose `animation_number` is true names an animation of the scene (1 to its last
// animation, `animationCount`). A limit the content or the scene does not give is left out; a `maximum` the schema has stays when it is smaller.
// A place's number with a `frame_range` stays inside the project's `frame` (readFrameRange, with `record`, the object it is a part of).
export function resolveNumberLimits(schema, data, animationCount, frame, record) {
  const frameRange = readFrameRange(schema, frame, record);
  if (frameRange !== undefined) {
    return {...schema, ...frameRange};
  }
  const frameMaximum = readFrameMaximum(schema, frame);
  if (frameMaximum !== undefined) {
    return {...schema, maximum: frameMaximum};
  }
  const limitList = [];
  const left = findRoomLeft(schema, data, record);
  if (left !== undefined) {
    limitList.push(left);
  }
  if (typeof schema.less_than === "string" && schema.type === "integer") {
    const limit = readDataNumber(data, schema.less_than);
    if (limit !== undefined) {
      limitList.push(limit - 1);
    }
  }
  if (schema.animation_number === true && Number.isInteger(animationCount) && animationCount > 0) {
    limitList.push(animationCount);
  }
  if (limitList.length === 0) {
    return schema;
  }
  return {...schema, maximum: Math.min(...limitList, ...(schema.maximum === undefined ? [] : [schema.maximum]))};
}

// Is a typed number outside the box's range? An empty box is not.
export function isNumberOutside(schema, number) {
  if (typeof number !== "number" || Number.isNaN(number)) {
    return false;
  }
  return (schema.minimum !== undefined && number < schema.minimum) || (schema.maximum !== undefined && number > schema.maximum)
    || (schema.exclusiveMinimum !== undefined && number <= schema.exclusiveMinimum);
}

// Is what is typed only the start of a decimal ("0", "0.", "0.0") that the box's least number refuses now but a longer number
// would pass ("0.6" in a box whose least is 0.05)? Such a text is not committed at once, or the picture dims at the first "0".
export function isTypedDecimalStart(text, schema) {
  if (!/^0*\.?0*$/.test(text) || text === "") {
    return false;
  }
  return isNumberOutside(schema, Number(text)) && (schema.minimum > 0 || schema.exclusiveMinimum >= 0);
}

// Is a typed number too long for the place it stands in? A box's `fits_in` says its number must stay inside the content's number
// `inside` (the content's `total`): `{with: "start", inside: "span"}` adds the box `start` beside it, `{sum_of: "groups[].count", inside:
// "total"}` adds the same number of every item of a list (so every box of the list is red while the list runs past the total), and
// `{inside: "total"}` takes the number alone. A part that is missing or is no number is no reason to be red.
export function isOverFit(schema, number, record, data) {
  const fit = (schema || {}).fits_in;
  if (!fit || typeof number !== "number" || Number.isNaN(number)) {
    return false;
  }
  const limit = (data || {})[fit.inside];
  if (typeof limit !== "number") {
    return false;
  }
  if (typeof fit.sum_of === "string") {
    const found = /^(\w+)\[\]\.(\w+)$/.exec(fit.sum_of);
    const list = found ? (data || {})[found[1]] : undefined;
    if (!Array.isArray(list)) {
      return false;
    }
    return list.reduce((sum, item) => sum + (isRecord(item) && typeof item[found[2]] === "number" ? item[found[2]] : 0), 0) > limit;
  }
  if (fit.with === undefined) {
    return number > limit;
  }
  const beside = (record || {})[fit.with];
  return typeof beside === "number" && number + beside > limit;
}

// Give me the choices a list that may not repeat (`uniqueItems`) still offers: the choices of its items (`enum` words, or the ids of another
// list in `choiceIdList` when the items name them with `choose_from`) that the list does not hold yet. undefined for a list that may repeat or
// whose items are not a choice (objects, pairs, free texts), which has no choices to leave out.
export function listFreeChoices(listSchema, heldList, choiceIdList) {
  const items = (listSchema || {}).items;
  if ((listSchema || {}).uniqueItems !== true || !isRecord(items) || !["string", "number", "integer", undefined].includes(items.type)) {
    return undefined;
  }
  let choiceList;
  if (Array.isArray(items.enum)) {
    choiceList = items.enum;
  } else if (items.choose_from !== undefined) {
    choiceList = choiceIdList;
  } else {
    return undefined;
  }
  const held = new Set((heldList || []).map(String));
  return choiceList.filter((choice) => !held.has(String(choice)));
}

const REF_LEVEL_LIMIT = 6;      // a tree is drawn about 5 levels below its top, so a node that holds nodes gets boxes for 6 levels

// Give me `schema` with every `$ref` ("#/$defs/node") replaced by the definition it names, so every part of the form reads a node's own
// properties where the node stands: the title and the other words written beside a `$ref` stay, a `$ref` to a definition the schema lacks keeps
// only what stands beside it, and a definition that holds itself (a node whose children are nodes) is followed for `REF_LEVEL_LIMIT` levels, the
// level after that being an object with no properties (a box of JSON). A schema with no `$defs` is returned as it is, and the result holds no `$defs`.
export function expandSchemaRefs(schema) {
  if (!isRecord(schema) || !isRecord(schema.$defs)) {
    return schema;
  }
  const definitionMap = schema.$defs;
  const expand = (part, level) => {
    if (Array.isArray(part)) {
      return part.map((item) => expand(item, level));
    }
    if (!isRecord(part)) {
      return part;
    }
    if (typeof part.$ref === "string") {
      const {$ref: reference, ...beside} = part;
      const definition = definitionMap[reference.replace(/^#\/\$defs\//, "")];
      const alongside = expand(beside, level);
      if (definition === undefined) {
        return alongside;
      }
      if (level >= REF_LEVEL_LIMIT) {
        return {...alongside, type: "object"};
      }
      return {...expand(definition, level + 1), ...alongside};
    }
    return Object.fromEntries(Object.entries(part).map(([key, child]) => [key, expand(child, level)]));
  };
  const {$defs: ignored, ...rest} = schema;
  return expand(rest, 0);
}

// Is the list at the path a copy of another one (`copies_into`: the keys of a table after it grew)? It gains and loses its items with that one alone.
export function isCopiedList(schema, listPath) {
  return Object.values(schema?.properties || {}).some((field) => field.copies_into === listPath);
}

// Does a list beside the box stand in its place (`takes_over: ["src"]`: several photos in place of the one)? The box is not offered then.
export function isTakenOver(parentSchema, key, record) {
  return Object.entries(parentSchema?.properties || {}).some(([listKey, field]) => (
    Array.isArray(field.takes_over) && field.takes_over.includes(key) && Array.isArray(record?.[listKey]) && record[listKey].length > 0));
}

// Does a typed text break the schema's least length or its pattern? An optional box left empty does not.
export function isTextOutsideSchema(schema, text, isRequired) {
  const typed = text ?? "";
  if (typed === "" && !isRequired) {
    return false;
  }
  if (schema.minLength !== undefined && typed.length < schema.minLength) {
    return true;
  }
  if (schema.pattern === undefined) {
    return false;
  }
  try {
    return !new RegExp(schema.pattern).test(typed);
  } catch (error) {
    if (!(error instanceof SyntaxError)) {
      throw error;
    }
    return false;                       // a pattern JavaScript cannot read is no reason to turn the box red
  }
}

// Is the value a record with named parts (what a list of objects holds), not a text, a number, a list or nothing?
export function isRecord(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

// Give me the names a record holds that its schema does not have any more (a tool lost a field between versions, and the
// content kept it): only for an object that allows no others, since a map or a free object holds names the schema never lists.
export function findStrayKeys(schema, record) {
  if (!isRecord(schema) || schema.additionalProperties !== false || !isRecord(schema.properties) || !isRecord(record)) {
    return [];
  }
  return Object.keys(record).filter((key) => !Object.hasOwn(schema.properties, key));
}

// Give me what a typed JSON box holds: `{value}` for a text that is JSON, `{isLeftOut: true}` for an empty text in a box that may be left out
// (an optional "Data sent with it"), and `{problem}` for an empty text in a required box ("needs a value") or a text that is no JSON yet.
export function readJsonBoxText(text, isRequired) {
  if (text.trim() === "") {
    return isRequired ? {problem: "needs a value"} : {isLeftOut: true};
  }
  try {
    return {value: JSON.parse(text)};
  } catch (error) {
    if (!(error instanceof SyntaxError)) {
      throw error;
    }
    return {problem: "not valid JSON yet"};     // a text halfway typed is no reason to change the value
  }
}

// Does a JSON box's text say something other than `value`, the part it shows (it was changed elsewhere)? A text that is no JSON yet
// is half typed and never outdated; an empty text is the same as a part left out.
export function isJsonTextOutdated(text, value) {
  if (text.trim() === "") {
    return value !== undefined;
  }
  try {
    return JSON.stringify(JSON.parse(text)) !== JSON.stringify(value ?? null);
  } catch (error) {
    if (!(error instanceof SyntaxError)) {
      throw error;
    }
    return false;
  }
}

// Give me the start a box's contract names (`default`) as the text its box shows empty (a number box's "8"); empty for a box with none, and for a
// tick box, whose start is its tick.
export function readDefaultOf(schema) {
  return schema.default !== undefined && schema.type !== "boolean" ? String(schema.default) : "";
}

// Give me the boxes a flow starts and ends at as the ids two of its parts hold, or nothing when a part holds no text or number: a flow with a
// box not chosen yet is no flow to follow.
function readFlowEnds(item, rule) {
  const isEnd = (value) => typeof value === "string" || typeof value === "number";
  return isRecord(item) && isEnd(item[rule.from]) && isEnd(item[rule.to]) ? {from: String(item[rule.from]), to: String(item[rule.to])} : undefined;
}

// Can one walk from the box `start` to the box `goal` along the flows (a box is at its own place with no flow)?
function canWalkBetween(flowList, start, goal) {
  const seen = new Set([start]);
  const queue = [start];
  while (queue.length > 0) {
    const box = queue.shift();
    if (box === goal) {
      return true;
    }
    for (const flow of flowList.filter((other) => other.from === box && !seen.has(other.to))) {
      seen.add(flow.to);
      queue.push(flow.to);
    }
  }
  return false;
}

// Give me the flows of a list that close a loop, as [{index, fromId, toId}]: a flow whose end can walk back to its start along the list's flows (a
// flow into its own box too). `rule` is the list's `no_loops` ({from: "from", to: "to"}, the two boxes of a flow); with none, no flow closes one.
export function findLoopFlows(itemList, rule) {
  if (!isRecord(rule) || !Array.isArray(itemList)) {
    return [];
  }
  const flowList = itemList.map((item, index) => ({index, ...readFlowEnds(item, rule)})).filter((flow) => flow.from !== undefined);
  return flowList.filter((flow) => canWalkBetween(flowList, flow.to, flow.from)).map((flow) => ({index: flow.index, fromId: flow.from, toId: flow.to}));
}

// Does `candidate` (a flow that is not in `itemList` yet) close a loop with the flows of the list?
export function isLoopWith(itemList, candidate, rule) {
  const ends = isRecord(rule) ? readFlowEnds(candidate, rule) : undefined;
  if (ends === undefined) {
    return false;
  }
  const flowList = (itemList || []).map((item) => readFlowEnds(item, rule)).filter((flow) => flow !== undefined);
  return canWalkBetween(flowList, ends.to, ends.from);
}

// Give me a new list item with each required text the schema wants non-empty (`minLength` 1 or more) and each required
// number filled from the example's item, so the picture never goes empty from an item with no text or a time of 0; a number
// the item lacks that every item of `siblingList` holds is filled from the example too (a funnel's levels all carry a number,
// so a new level does); every other part is as it was. A required part that is itself a record (a request's method and path) is
// filled the same way from the example's part, at any depth. An item that is not a record (a plain text or number, a pair of numbers)
// is given back as it is.
export function fillRequiredText(item, itemSchema, exampleItem, siblingList = []) {
  if (!isRecord(item)) {
    return item;
  }
  const filled = {...item};
  for (const key of itemSchema.required || []) {
    const field = (itemSchema.properties || {})[key] || {};
    const exampleValue = (exampleItem || {})[key];
    const isEmptyText = field.type === "string" && field.minLength >= 1 && filled[key] === "" && typeof exampleValue === "string";
    const isStartNumber = (field.type === "number" || field.type === "integer") && typeof filled[key] === "number" && typeof exampleValue === "number";
    if (isEmptyText || isStartNumber) {
      filled[key] = exampleValue;
    } else if (field.type === "object" && isRecord(field.properties) && isRecord(filled[key]) && isRecord(exampleValue)) {
      filled[key] = fillRequiredText(filled[key], field, exampleValue);
    }
  }
  for (const [key, field] of Object.entries(itemSchema.properties || {})) {
    const exampleValue = (exampleItem || {})[key];
    const isNumberField = field.type === "number" || field.type === "integer";
    const isHeldByAll = siblingList.length > 0 && siblingList.every((sibling) => isRecord(sibling) && typeof sibling[key] === "number");
    if (isNumberField && filled[key] === undefined && isHeldByAll && typeof exampleValue === "number") {
      filled[key] = exampleValue;
    }
  }
  return filled;
}

const TRAILING_WHOLE_NUMBER = /^(.*?)(\d+)$/;

// Give me the value that comes after the values a list's items hold now, as the field's `series: "next"` goes on: after numbers, the last
// one plus the step between the last two (2000, 2020 go on to 2040; one number goes on by 1); after a text that ends in a whole number,
// the text with that number one higher, zeros kept ("2024" goes on to "2025", "Q2" to "Q3", "Week 9" to "Week 10", "07" to "08"); after
// any other text, the text and a 2. Nothing for a list with no value yet.
function findNextInSeries(heldList) {
  const last = heldList[heldList.length - 1];
  if (typeof last === "number") {
    const before = heldList[heldList.length - 2];
    const step = typeof before === "number" && before !== last ? last - before : 1;
    return roundPlaceNumber(last + step);
  }
  const text = String(last);
  const parts = TRAILING_WHOLE_NUMBER.exec(text);
  if (parts === null) {
    return `${text} 2`;
  }
  const next = String(Number(parts[2]) + 1).padStart(parts[2].length, "0");
  return `${parts[1]}${next}`;
}

// Give me the number a funnel's next level holds: the narrowing goes on as it did between the last two levels (1000, 300, 90 go on to
// 27, each level the same share of the one before), or half of the only level there is. Nothing when a level holds no number.
function findNextNarrowing(heldList) {
  if (!heldList.every((value) => typeof value === "number")) {
    return undefined;
  }
  const last = heldList[heldList.length - 1];
  const before = heldList[heldList.length - 2];
  return Math.round(typeof before === "number" && before > 0 ? (last * last) / before : last / 2);
}

// Give me the new item of a list with the boxes that go on from the items before them filled in: a box whose schema says `series: "next"`
// (a period's name) takes the value after the last item's (findNextInSeries), one that says `series: "narrowing"` (a funnel level's
// number) the number that keeps the narrowing (findNextNarrowing). A value another item already holds is skipped (the next one after
// it is taken). A box no item holds a value of yet, and an item that is not a record, stay as they are.
export function continueSeries(item, itemSchema, siblingList) {
  if (!isRecord(item)) {
    return item;
  }
  const continued = {...item};
  for (const [key, field] of Object.entries(itemSchema.properties || {})) {
    // a value for each of another list's items (a period's value per racer) starts as the last item's, never all 0
    const lastHeld = siblingList.length > 0 && isRecord(siblingList[siblingList.length - 1]) ? siblingList[siblingList.length - 1][key] : undefined;
    if (field.keys_from !== undefined && isRecord(lastHeld) && (!isRecord(continued[key]) || Object.keys(continued[key]).length === 0)) {
      continued[key] = {...lastHeld};
      continue;
    }
    if (typeof field.series !== "string") {
      continue;
    }
    const heldList = siblingList.filter(isRecord).map((sibling) => sibling[key]).filter((value) => value !== undefined && value !== "");
    if (heldList.length === 0) {
      continue;
    }
    if (field.series === "narrowing") {
      const narrowed = heldList.length === siblingList.length ? findNextNarrowing(heldList) : undefined;
      if (narrowed !== undefined) {
        continued[key] = narrowed;
      }
      continue;
    }
    const grown = [...heldList];
    let next = findNextInSeries(grown);
    for (let tries = 0; tries < heldList.length && heldList.some((held) => String(held) === String(next)); tries += 1) {
      grown.push(next);
      next = findNextInSeries(grown);
    }
    continued[key] = next;
  }
  return continued;
}

// Give me the new item of a list whose items show a text (`shown_text`) that must not be empty, with that text made from the item's kind
// in words and a number: "Bar 1", then "Bar 2" (the first number no other item's text holds), cut to the text's longest length. A text the
// item already holds, a text the item may leave out, and an item that is not a record stay as they are.
export function fillNewShownName(item, listSchema, itemSchema, idWord, siblingList) {
  const textKey = listSchema.shown_text;
  const field = typeof textKey === "string" ? (itemSchema.properties || {})[textKey] || {} : {};
  if (!isRecord(item) || field.type !== "string" || field.minLength < 1 || !(itemSchema.required || []).includes(textKey) || item[textKey] !== "") {
    return item;
  }
  const base = idWord.charAt(0).toUpperCase() + idWord.slice(1);
  const longest = field.maxLength ?? Infinity;
  const heldSet = new Set(siblingList.filter(isRecord).map((sibling) => sibling[textKey]));
  for (let number = 1; ; number += 1) {
    const suffix = ` ${number}`;
    const text = `${base.slice(0, Math.max(1, longest - suffix.length))}${suffix}`;
    if (!heldSet.has(text) || number > siblingList.length + 1) {
      return {...item, [textKey]: text};
    }
  }
}

// Give me the place (counted from 0) of an item of a list after the list changed, where `edit` is {kind: "remove", index} or {kind: "move",
// index, direction} and `itemCount` the list's length after the change: a place of an item behind a removed one goes one down, one on the
// removed item is no place any more (undefined), and a place of one of two items that swapped follows its item.
// A place after an item added stays.
export function followItemPlace(place, edit, itemCount) {
  if (edit.kind === "remove") {
    // the item the number pointed at is gone: the number goes too, so no other item takes its meaning unasked
    return place === edit.index ? undefined : Math.max(0, Math.min(place > edit.index ? place - 1 : place, itemCount - 1));
  }
  if (edit.kind === "move") {
    return place === edit.index ? place + edit.direction : place === edit.index + edit.direction ? edit.index : place;
  }
  if (edit.kind === "add") {      // a new item takes its place, and the item that stood there moves on by one
    return place >= edit.index ? place + 1 : place;
  }
  return place;
}

// The first number in the words: "7 of 14" holds 7, "6,5 s" 6.5, "1,200 km" 1200; undefined where there is none.
function readFirstNumber(words) {
  const found = /\d{1,3}(?:,\d{3})+(?!\d)(?:\.\d+)?|\d+(?:[.,]\d+)?/.exec(words || "")?.[0];
  if (found === undefined) {
    return undefined;
  }
  return Number(/,\d{3}(?!\d)/.test(found) ? found.replaceAll(",", "") : found.replace(",", "."));
}

// A words box with "sets_number" (a duel side's "12 of 14") sets the number it names, so the bar follows what is typed.
// Give me the record `after` with that number set when its box `key` changed. A number the words never showed ("1h 20m"
// beside 80 minutes) stays, as does the number while the words hold none. `schema` is the record's own.
export function followTypedNumbers(schema, before, after, key) {
  const numberKey = schema?.properties?.[key]?.sets_number;
  const typed = numberKey && readFirstNumber(after[key]);
  if (typed === undefined) {
    return after;
  }
  const shown = readFirstNumber(before[key]);
  if (shown !== undefined && before[numberKey] !== undefined && shown !== before[numberKey]) {
    return after;
  }
  return {...after, [numberKey]: typed};
}

// Give me the words of a list's items as a box that chooses one of them by its place shows them, as [{value, label}]: an item's own words, an
// empty one "(empty answer 2)" by its number, and the same words as an item before them with their number after ("Paris (2)").
export function listItemChoices(itemList, itemWord) {
  const seen = new Map();
  return itemList.map((item, place) => {
    const text = String(item ?? "").trim();
    const count = (seen.get(text) ?? 0) + 1;
    seen.set(text, count);
    const label = text === "" ? `(empty ${itemWord} ${place + 1})` : count > 1 ? `${text} (${count})` : text;
    return {value: String(place), label};
  });
}

// Give me the schema with the `then.properties` of every `allOf` pair the record matches laid over its properties (the `else.properties`
// of one it does not match): a pair `if kind is "stack" then values may hold 10 items` makes the list of cells of a stack at most 10,
// and a pair for each kind of clock gives its start the kind of value that kind takes. A record with no value yet takes the field's
// first choice, as the form's choice box shows it; a schema none of whose pairs lay anything over, and none of whose boxes have words for the
// record's kind (`words_for`), is given back as it is.
export function applyMatchingRules(schema, record) {
  const merged = {...(schema.properties || {})};
  let isChanged = false;
  for (const rule of schema.allOf || []) {
    const conditionList = Object.entries((rule.if || {}).properties || {});
    if (conditionList.length !== 1 || !("const" in conditionList[0][1])) {
      continue;
    }
    const [key, condition] = conditionList[0];
    const firstChoice = (((schema.properties || {})[key] || {}).enum || [])[0];
    const isMatch = String((record || {})[key] ?? firstChoice) === String(condition.const);
    const overlayDict = isMatch ? (rule.then || {}).properties : (rule.else || {}).properties;     // a pair that does not match lays its `else` over instead
    if (!isRecord(overlayDict)) {
      continue;
    }
    for (const [name, overlay] of Object.entries(overlayDict)) {
      merged[name] = {...merged[name], ...overlay};
    }
    isChanged = true;
  }
  // a box may have words of its own for each kind (`words_for: {"effect": {"countdown": [title, hint]}}`: a countdown's number is where it starts, a coin's how many)
  for (const [name, {words_for: wordsFor}] of Object.entries(merged).filter(([, field]) => isRecord(field?.words_for))) {
    const words = Object.entries(wordsFor).map(([key, wordsDict]) => wordsDict[record?.[key] ?? schema.properties[key]?.enum?.[0]]).find(Boolean);
    if (words) {
      merged[name] = {...merged[name], title: words[0], hint: words[1], ...words[2]};      // and the limits the kind keeps ({"maximum": 3})
      isChanged = true;
    }
  }
  return isChanged ? {...schema, properties: merged} : schema;
}

// Give me the names a box's `names_from` ({list: "countries", is_checked: true, unknown: "Not a country the map knows"}) takes, as {names,
// hasName}: the names the server gives for the list (`knownNames`: {countries: {names, isCaseSensitive}}) and whether a typed text is one
// of them (by case only where the list says it ignores case). Nothing for a box with no such key or a list the server did not give (the
// files it reads were not fetched).
export function readKnownNames(knownNames, rule) {
  const found = isRecord(rule) && isRecord(knownNames) ? knownNames[rule.list] : undefined;
  if (!isRecord(found) || !Array.isArray(found.names) || found.names.length === 0) {
    return undefined;
  }
  const nameSet = new Set(found.isCaseSensitive === false ? found.names.map((name) => name.toLowerCase()) : found.names);
  return {names: found.names, hasName: (text) => nameSet.has(found.isCaseSensitive === false ? String(text).toLowerCase() : String(text))};
}

// Give me the record after the box `changedKey` changed, with each list that a rule of the schema reads that box for brought inside
// the least and the greatest count the rule now gives it: a list with too few items gets new ones (`buildEmpty` makes one of the
// list's items' schema), one with too many loses the last ones. `{record, hasCut}` tells whether items were cut. A record whose
// change no rule reads, a list the record lacks and a count the list already keeps are left as they are.
export function fitListsToRules(schema, record, changedKey, buildEmpty) {
  const readList = (schema.allOf || []).filter((rule) => Object.hasOwn((rule.if || {}).properties || {}, changedKey));
  if (readList.length === 0) {
    return {record, hasCut: false};
  }
  const sizedKeySet = new Set(readList.flatMap((rule) => [...Object.keys((rule.then || {}).properties || {}), ...Object.keys((rule.else || {}).properties || {})]));
  const ruled = applyMatchingRules(schema, record);
  const fitted = {...record};
  let hasCut = false;
  for (const [key, field] of Object.entries(ruled.properties || {})) {
    if (key === changedKey || !sizedKeySet.has(key) || field.type !== "array" || !Array.isArray(fitted[key])) {
      continue;
    }
    let list = fitted[key];
    if (field.maxItems !== undefined && list.length > field.maxItems) {
      list = list.slice(0, field.maxItems);
      hasCut = true;
    }
    while (field.minItems !== undefined && list.length < field.minItems) {
      list = [...list, buildEmpty(field.items)];
    }
    fitted[key] = list;
  }
  return {record: fitted, hasCut};
}

// Is the schema a short list whose places each have their own kind (`prefixItems`: a key, then the bucket it is in), with no more
// and no fewer items than places? Such a list is a pair, shown as one row of boxes, each built from its own place.
export function isPairSchema(schema) {
  const placeList = schema.prefixItems;
  return Array.isArray(placeList) && placeList.length > 1 && placeList.every(isRecord)
    && schema.minItems === placeList.length && schema.maxItems === placeList.length;
}

// Give me a pair after the box at `index` changed to `next` (nothing when it was emptied), as {value, emptiedList}. `held` is the pair
// before, `emptiedList` the places whose boxes the person emptied, `emptyValueList` what each place holds while its box is empty. The value
// is nothing once every box is empty, so the pair is left out; a zero that was typed is no emptied box.
export function changePairPlace({held, emptiedList, index, next, emptyValueList}) {
  const before = Array.isArray(held) ? held : [];
  const isEmptied = (place) => (place === index ? next === undefined
    : before[place] === undefined || (emptiedList.includes(place) && before[place] === emptyValueList[place]));      // an undo filled the box again
  const placeList = emptyValueList.map((_, place) => place);
  const nowEmptied = placeList.filter(isEmptied);
  const value = placeList.map((place) => (nowEmptied.includes(place) ? emptyValueList[place] : place === index ? next : before[place]));
  return {value: nowEmptied.length === placeList.length ? undefined : value, emptiedList: nowEmptied};
}

// Give me the place of a list's item as the list's `distinct` key reads it (`{keys: ["column", "row"], unset: ["index", 0]}`): the
// value of each key, or the value an unset key stands for ("index": the item's own place in the list). Nothing for an item that holds
// none of the keys (a tile that stands on the line): it has no place of its own to share.
function readPlaceOf(item, index, distinct) {
  const unsetList = distinct.unset || [];
  const hasOwnPlace = Array.isArray(distinct.step) && unsetList.length > 0;      // a thing with no numbers stands somewhere all the same (an effect in the middle)
  if (!isRecord(item) || (!hasOwnPlace && !distinct.keys.some((key) => item[key] !== undefined))) {
    return undefined;
  }
  const isNumberList = (value) => typeof value === "number" || (Array.isArray(value) && value.length > 0 && value.every((part) => typeof part === "number"));
  if (unsetList.length === 0 && distinct.keys.some((key) => !isNumberList(item[key]))) {
    return undefined;                // numbers with decimals and no value for an empty one (a matrix's x and y): a part missing is no place yet
  }
  const valueList = distinct.keys.map((key, place) => item[key] ?? (unsetList[place] === "index" ? index : unsetList[place]));
  return valueList.flatMap((value) => (Array.isArray(value) ? value : [value]));      // a key that holds a pair of numbers (a pendulum's pivot) is two places
}

// Give me the places a `distinct` list's keys hold, as [{key, at, from, to}] with one entry for each number: a key that is a number is one
// place, a key that is a pair of numbers (`prefixItems`) is two, `at` the place's number within its pair (-1 for a plain number), `from` and
// `to` its range from the schema's `minimum` and `maximum`.
function readPlaceRanges(itemSchema, distinct) {
  return distinct.keys.flatMap((key) => {
    const field = (itemSchema.properties || {})[key] || {};
    if (Array.isArray(field.prefixItems)) {
      return field.prefixItems.map((part, at) => ({key, at, from: part.minimum ?? 0, to: part.maximum ?? part.minimum ?? 0}));
    }
    return [{key, at: -1, from: field.minimum ?? 0, to: field.maximum ?? field.minimum ?? 0}];
  });
}

// Give me the record parts a free place stands for, one key to each: `{x: 3, z: 1}`, or `{pivot: [1220, 140]}` for a pair's two numbers.
function writePlaceRanges(rangeList, place) {
  const written = {};
  rangeList.forEach((range, number) => {
    if (range.at < 0) {
      written[range.key] = place[number];
    } else {
      written[range.key] = [...(written[range.key] || []), place[number]];
    }
  });
  return written;
}

const APART_SHARE = 0.7;       // of a step: two large things nearer than this cover each other
const PLACE_DECIMALS = 4;     // a place's number is kept to this many decimals, so 0.2 + 0.15 is 0.35 and not 0.35000000000000003

function roundPlaceNumber(number) {
  return Number(number.toFixed(PLACE_DECIMALS));
}

// Give me the place a new item takes in a list whose `distinct` has a `step` (a number for each key: 0.15 on a matrix's x, 10 degrees on
// a map's longitude): the free place nearest to the last item's place, the near ones first (a step up, down, left or right of it, then
// the corners, then two steps away), inside each key's range. Nothing when no place is free in range.
// `within` ([from, to], as shares): large things keep off the frame's edges, and a place is taken as soon as another stands within APART_SHARE of a step of it.
function findFreeStepPlace(takenList, givenRangeList, stepList, within) {
  const rangeList = within === undefined ? givenRangeList : givenRangeList.map((range) => ({...range, from: within[0], to: within[1]}));
  const anchor = takenList[takenList.length - 1];
  const reachList = rangeList.map((range, place) => Math.ceil((range.to - range.from) / stepList[place]));
  const offsetList = [[]];
  rangeList.forEach((_, place) => {
    const next = [];
    for (const offset of offsetList) {
      for (let move = -reachList[place]; move <= reachList[place]; move += 1) {
        next.push([...offset, move]);
      }
    }
    offsetList.splice(0, offsetList.length, ...next);
  });
  const distanceOf = (offset) => [Math.max(...offset.map(Math.abs)), offset.reduce((sum, move) => sum + Math.abs(move), 0)];
  const order = (offset) => offset.map((move) => (move > 0 ? 0 : move < 0 ? 1 : 2)).join("");      // a step right (or up) before one left (or down)
  const sorted = offsetList.filter((offset) => offset.some((move) => move !== 0)).sort((left, right) => {
    const [leftFar, leftSum] = distanceOf(left);
    const [rightFar, rightSum] = distanceOf(right);
    return leftFar - rightFar || leftSum - rightSum || order(left).localeCompare(order(right));
  });
  const takenSet = new Set(takenList.map((place) => place.map(roundPlaceNumber).join()));
  const placeList = sorted.map((offset) => offset.map((move, at) => roundPlaceNumber(anchor[at] + move * stepList[at])))
    .filter((place) => place.every((value, at) => value >= rangeList[at].from && value <= rangeList[at].to) && !takenSet.has(place.join()));
  const isApart = (place) => takenList.every((taken) => place.some((value, at) => Math.abs(value - taken[at]) >= APART_SHARE * stepList[at]));
  return (within === undefined ? undefined : placeList.find(isApart)) ?? placeList[0] ?? null;
}

// Give me the items of a list that stand where an earlier item stands, as [{index, otherIndex}]: the items of a list whose `distinct` keys
// are the place no two items may share (a tile's column and row).
export function findSharedPlaces(itemList, distinct) {
  if (distinct.within !== undefined) {      // things that come and go (effects) may stand on one place, each in its own animation
    return [];
  }
  const placeList = itemList.map((item, index) => readPlaceOf(item, index, distinct));
  const sharedList = [];
  placeList.forEach((place, index) => {
    const otherIndex = place === undefined ? -1 : placeList.findIndex((other, before) => before < index && other !== undefined && other.join() === place.join());
    if (otherIndex >= 0) {
      sharedList.push({index, otherIndex});
    }
  });
  return sharedList;
}

// Give me the place a new item of such a list takes: each key's value of the first place no item holds, trying the first key's
// values first (column 0, 1, 2 ... in row 0, then row 1); nothing (an empty record) when no item holds a place yet (the tiles stand on
// a line, so a new one does too) or when every place is taken. A key's values run from its `minimum` (0) to its `maximum`. A `distinct`
// with a `step` takes the free place nearest to the last item instead (findFreeStepPlace).
export function findFreePlace(itemList, itemSchema, distinct) {
  const takenList = itemList.map((item, index) => readPlaceOf(item, index, distinct)).filter((place) => place !== undefined);
  if (takenList.length === 0) {
    return {};
  }
  const rangeList = readPlaceRanges(itemSchema, distinct);
  if (Array.isArray(distinct.step)) {      // numbers with decimals (a matrix's x and y, a map's longitude and latitude): a step from the last item
    const stepPlace = findFreeStepPlace(takenList, rangeList, distinct.step, distinct.within);
    return stepPlace ? writePlaceRanges(rangeList, stepPlace) : {};
  }
  const tryFrom = (place, chosen) => {
    if (place < 0) {
      return takenList.some((taken) => taken.join() === chosen.join()) ? null : chosen;
    }
    for (let value = rangeList[place].from; value <= rangeList[place].to; value += 1) {
      const found = tryFrom(place - 1, [value, ...chosen]);
      if (found) {
        return found;
      }
    }
    return null;
  };
  const free = tryFrom(rangeList.length - 1, []);
  return free ? writePlaceRanges(rangeList, free) : {};
}

// Give me a matrix of `size` rows and columns with the numbers held, the places it lacks as the unmoved matrix has them: 1 on the diagonal, else 0.
export function fillMatrix(matrix, size) {
  return Array.from({length: size}, (_, row) => Array.from({length: size}, (__, column) => matrix?.[row]?.[column] ?? (row === column ? 1 : 0)));
}

// Give me the grid of numbers (a list of rows, each a list of numbers) after one change of its rows' or its columns' list: `axis` is
// "row" or "column", `edit` is {kind: "add"} (a new last one, its numbers zeros), {kind: "remove", index} or {kind: "move", index,
// direction} (the one at `index` swapped with its neighbour). `columnCount` is the number of columns the grid has after the change.
// A part that is no list is left as it is.
// `fill` is what a new place holds (0 for a grid of numbers, "" for cells of words).
export function followGridEdit(grid, axis, edit, columnCount, fill = 0) {
  const rowList = Array.isArray(grid) ? grid : [];
  const changeList = (list) => {
    if (edit.kind === "add") {
      return [...list, structuredClone(fill)];
    }
    if (edit.kind === "remove") {
      return list.filter((_, place) => place !== edit.index);
    }
    const moved = [...list];
    if (edit.index + edit.direction >= 0 && edit.index + edit.direction < moved.length) {
      [moved[edit.index], moved[edit.index + edit.direction]] = [moved[edit.index + edit.direction], moved[edit.index]];
    }
    return moved;
  };
  if (axis === "column") {
    return rowList.map((row) => (Array.isArray(row) ? changeList(row) : row));
  }
  if (edit.kind === "add") {
    return [...rowList, Array.from({length: columnCount}, () => structuredClone(fill))];
  }
  return changeList(rowList);
}

// Give me the grids of numbers whose rows or columns are the names of the list `key`, as [grid's key, "row" or "column"] each.
function listGridAxes(schema, key) {
  return Object.entries(schema?.properties || {}).filter(([, field]) => isRecord(field.grid_of))
    .flatMap(([gridKey, field]) => (field.grid_of.rows === key ? [[gridKey, "row"]] : field.grid_of.columns === key ? [[gridKey, "column"]] : []));
}

// Give me the content after the list `key` changed by `edit` (as in `followGridEdit`), with every list that follows its places changed
// the same way: a list in each item of another list named `follows_places: <key>` (a bar chart's numbers of a case, one per measure),
// and a grid of numbers whose rows or columns it names (`grid_of`: a heat map's).
export function followPlaces(schema, data, key, edit) {
  let followed = data;
  for (const [gridKey, axis] of listGridAxes(schema, key)) {
    const columnList = followed[schema.properties[gridKey].grid_of.columns];
    followed = {...followed, [gridKey]: followGridEdit(followed[gridKey], axis, edit, Array.isArray(columnList) ? columnList.length : 0, findGridFill(schema.properties[gridKey]))};
  }
  for (const [listKey, field] of Object.entries(schema?.properties || {})) {
    const childList = Object.entries(field.items?.properties || {}).filter(([, child]) => child.follows_places === key);
    if (childList.length === 0 || !Array.isArray(followed[listKey])) {
      continue;
    }
    const fillOf = fillForPlace;
    followed = {...followed, [listKey]: followed[listKey].map((item) => childList.reduce(
      (changed, [childKey, child]) => (Array.isArray(changed[childKey])
        ? {...changed, [childKey]: followGridEdit([changed[childKey]], "column", edit, 0, fillOf(child))[0]} : changed), item))};
  }
  return fitNewItemPlaces(schema, followed, key, edit);
}

// What a new cell of a grid of numbers holds: nothing where the grid may have empty cells (a heat map's), else 0.
export function findGridFill(gridSchema) {
  return [gridSchema?.items?.items?.type].flat().includes("null") ? null : 0;
}

// What a new place of a list that follows another list's places holds: "" for words, {text: "-"} for a value with a text (a score
// screen's value of a player), else 0.
function fillForPlace(child) {
  if (child.items?.type === "string") {
    return "";
  }
  if (child.items?.type === "object") {
    return child.items.properties?.text ? {text: "-"} : {};
  }
  return 0;
}

// Give me the content after a new item was put at `index` of the list `key` (the picture's Add beside the picked one): every list
// that follows the places of `key` gets a new place at `index`, and the new item, when it has such lists itself, gets one place
// for each item of the list its places follow.
export function followAddedPlace(schema, data, key, index) {
  let followed = data;
  for (const [placeKey, field] of Object.entries(schema?.properties || {})) {      // a quiz's right answer stays the right one
    if (field.index_of === key && typeof followed[placeKey] === "number") {
      followed = {...followed, [placeKey]: followItemPlace(followed[placeKey], {kind: "add", index}, followed[key].length)};
    }
  }
  for (const [gridKey, axis] of listGridAxes(schema, key)) {      // a new row of empty cells, or one in every row, where the new name stands
    const fill = findGridFill(schema.properties[gridKey]);
    const columnCount = followed[schema.properties[gridKey].grid_of.columns]?.length ?? 0;
    const insertAt = (list, value) => [...list.slice(0, index), value, ...list.slice(index)];
    const rowList = Array.isArray(followed[gridKey]) ? followed[gridKey] : [];
    followed = {...followed, [gridKey]: axis === "row" ? insertAt(rowList, Array.from({length: columnCount}, () => fill))
      : rowList.map((row) => (Array.isArray(row) ? insertAt(row, fill) : row))};
  }
  for (const [listKey, field] of Object.entries(schema?.properties || {})) {
    const childList = Object.entries(field.items?.properties || {}).filter(([, child]) => child.follows_places === key);
    if (childList.length === 0 || !Array.isArray(followed[listKey]) || listKey === key) {
      continue;
    }
    followed = {...followed, [listKey]: followed[listKey].map((item) => childList.reduce(
      (changed, [childKey, child]) => (Array.isArray(changed[childKey])
        ? {...changed, [childKey]: [...changed[childKey].slice(0, index), fillForPlace(child), ...changed[childKey].slice(index)]} : changed), item))};
  }
  // the new item's own lists of places: one fresh place for each item of the list followed, not a copy of the picked item's
  const own = schema?.properties?.[key]?.items?.properties || {};
  if (Array.isArray(followed[key]) && isRecord(followed[key][index])) {
    let item = followed[key][index];
    for (const [childKey, child] of Object.entries(own)) {
      const count = child.follows_places && Array.isArray(followed[child.follows_places]) ? followed[child.follows_places].length : undefined;
      if (count !== undefined && Array.isArray(item[childKey])) {
        item = {...item, [childKey]: Array.from({length: count}, () => fillForPlace(child))};
      }
    }
    followed = {...followed, [key]: followed[key].map((each, place) => (place === index ? item : each))};
  }
  return followed;
}

// Give me the content with the new last item of the list `key` holding one place for each item of the list its places follow
// (a new table row has one empty cell for each column title), when `edit` added that item.
function fitNewItemPlaces(schema, data, key, edit, at = undefined) {
  const field = schema?.properties?.[key];
  if (edit.kind !== "add" || !Array.isArray(data[key]) || data[key].length === 0) {
    return data;
  }
  const last = at ?? data[key].length - 1;
  let item = data[key][last];
  for (const [childKey, child] of Object.entries(field.items?.properties || {})) {
    const placeCount = Array.isArray(data[child.follows_places]) ? data[child.follows_places].length : undefined;
    if (placeCount === undefined || !isRecord(item) || !Array.isArray(item[childKey]) || item[childKey].length >= placeCount) {
      continue;
    }
    item = {...item, [childKey]: [...item[childKey], ...Array.from({length: placeCount - item[childKey].length}, () => fillForPlace(child))]};
  }
  return {...data, [key]: data[key].map((each, place) => (place === last ? item : each))};
}

// Give me the names that head the items of a list following another list's places (`follows_places`): the other list's
// shown texts, undefined for an item of it with none yet. undefined when the list follows no list the content holds.
export function findPlaceNames(listSchema, schema, data) {
  const key = listSchema.follows_places;
  const followed = key ? (data || {})[key] : undefined;
  const shownKey = key ? schema?.properties?.[key]?.shown_text : undefined;
  if (Array.isArray(followed) && !shownKey && followed.every((item) => typeof item === "string")) {
    return followed.map((item) => item || undefined);      // a list of words (a table's column titles) names its places itself
  }
  if (!Array.isArray(followed) || !shownKey) {
    return undefined;
  }
  return followed.map((item) => (item && item[shownKey] ? String(item[shownKey]) : undefined));
}

const WHOLE_NUMBER_TEXT = /^-?\d+$/;
const DECIMAL_NUMBER_TEXT = /^-?\d+(\.\d+)?$/;

// Does a field take a number or a word in one box (a cell holds 2 or "x", a time holds 30 or "09:00")?
export function isNumberOrTextSchema(schema) {
  const typeList = Array.isArray(schema.type) ? schema.type : [];
  return typeList.length === 2 && typeList.includes("string") && (typeList.includes("number") || typeList.includes("integer"));
}

// Give me what a typed text means in a box that takes a number or a word: a number when the text is one (a decimal only
// where the field takes numbers, not only whole ones), else the text as it was typed.
export function readNumberOrText(text, isDecimalAllowed) {
  const isNumber = (isDecimalAllowed ? DECIMAL_NUMBER_TEXT : WHOLE_NUMBER_TEXT).test(text.trim());
  return isNumber ? Number(text) : text;
}
