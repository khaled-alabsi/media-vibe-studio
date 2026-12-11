// The checker's sentence about a scene's content ("agenda: stops/3/label: '' should be non-empty") said in the words of the
// content form: the labels of its boxes, a list's items counted from 1. The live view shows these words; the checker's own
// sentence stays in the Scene part's Problems list.
import {applyMatchingRules, describeNumberRange, findPlaceNames, isNumberOutside,isPairSchema, isRecord, pickFieldsForValue} from "./schema_rules.js";
import {makeHintLine, removeBackticks} from "./project_model.js";
import {findMissingTargets, sayMissingTarget} from "./target_check.js";

const PATH_AFTER_TOOL = /^(the data|\w+(?:\/\w+)*): /;     // d2v's schema finding: "<tool>: <path or "the data">: <message>"
const NAMED_TARGET = /^(?:animation \d+: )?`[^`]+` names (.+)$/;   // d2v's finding about an action: "<tool>: `enter` names sam"

export const PAGE_PROBLEM_CHARS = 80;      // the first words of a page's own error that the live view shows; the whole text stays under More
const PAGE_PROBLEM_SENTENCE_CHARS = 160;   // the longest written sentence shown whole
const PAGE_PROBLEM_START = "This scene cannot be drawn";

// Give me a field's name when its contract has no title: the key with its underscores as spaces.
export function makeFieldLabel(key) {
  return String(key).replace(/_/g, " ");   // app.css writes its first letter as a capital on screen
}

// Give me the label a box of the form shows for a field of a schema.
function labelOf(key, fieldSchema) {
  return fieldSchema.title || makeFieldLabel(key);
}

// Does the value have one of the kinds the schema's `type` names? A whole number counts as a number here: a number that is
// not whole is told apart by its own fault.
function isOfSchemaType(value, typeList) {
  return typeList.some((type) => {
    if (type === "string" || type === "boolean") {
      return typeof value === type;
    }
    if (type === "number" || type === "integer") {
      return typeof value === "number";
    }
    if (type === "array") {
      return Array.isArray(value);
    }
    return type === "object" ? isRecord(value) : type === "null" && value === null;
  });
}

// Give me what is wrong with a value of another kind than the schema takes, when that kind is a text or a number: an object
// where a value stands is "not a value" (a new cell that was added as `{}`), a number where a time is wanted says what the
// box takes. Empty when the kind is right, or the schema takes neither a text nor a number.
function describeWrongKind(schema, value) {
  const typeList = [schema.type ?? []].flat();
  const isTextWanted = typeList.includes("string");
  const isNumberWanted = typeList.includes("number") || typeList.includes("integer");
  if (value === undefined || typeList.length === 0 || (!isTextWanted && !isNumberWanted) || isOfSchemaType(value, typeList)) {
    return "";                           // a part the data lacks is told by its parent as "is needed"
  }
  if (isRecord(value)) {
    return "is not a value";
  }
  const hint = makeHintLine(schema.hint);
  const wanted = isTextWanted && !isNumberWanted ? "a text" : isNumberWanted && !isTextWanted ? "a number" : "";
  return wanted === "" ? "" : `needs ${wanted}${hint ? `: ${hint}` : ""}`;
}

// Give me what is wrong with `value` against its schema, as the end of a sentence ("is empty"); empty when nothing the form
// knows is wrong. A required key the object lacks is told by the caller.
function describeFault(schema, value) {
  const wrongKind = describeWrongKind(schema, value);
  if (wrongKind !== "") {
    return wrongKind;
  }
  if (typeof value === "string") {
    if (schema.minLength !== undefined && value.length < schema.minLength) {
      return value === "" ? "is empty" : `needs at least ${schema.minLength} characters`;
    }
    if (schema.maxLength !== undefined && value.length > schema.maxLength) {
      return `is longer than ${schema.maxLength} characters`;
    }
    const hint = makeHintLine(schema.hint);
    return schema.pattern !== undefined ? (hint ? `is not allowed: ${hint}` : "has a value this box does not take") : "";
  }
  if (typeof value === "number") {
    if (schema.type === "integer" && !Number.isInteger(value)) {
      return `must be a whole number, not ${value}`;
    }
    return isNumberOutside(schema, value) ? `must be ${describeNumberRange(schema)}, not ${value}` : "";
  }
  if (Array.isArray(value)) {
    if (schema.minItems !== undefined && value.length < schema.minItems) {
      return value.length === 0 ? "is empty" : `needs at least ${schema.minItems} ${schema.minItems === 1 ? "item" : "items"}`;
    }
    if (schema.uniqueItems === true && new Set(value.map((item) => JSON.stringify(item))).size < value.length) {
      return "holds the same value twice";
    }
    return schema.maxItems !== undefined && value.length > schema.maxItems ? `holds at most ${schema.maxItems} items` : "";
  }
  return "";
}

// Give me the kind a value is, of a schema that takes one of several (`anyOf`, `oneOf`): the first whose type the value
// has. The schema itself when it takes one kind, or none of them fits.
function pickKind(schema, value) {
  const kindList = schema.anyOf || schema.oneOf || [];
  return kindList.find((kind) => kind.type !== undefined && isOfSchemaType(value, [kind.type].flat())) ?? schema;
}

// Give me "the field (the list item it is in)" for the labels of the path: the last label first, the ones it stands in after it.
function nameField(labelList) {
  const last = labelList[labelList.length - 1];
  const inside = labelList.slice(0, -1);
  return inside.length > 0 ? `${last} (${inside.join(", ")})` : last;
}

// Give me what the tool's page said when it could not draw a scene, as {detail, raw}: `detail` is a plain sentence with the
// page's first words ("This scene cannot be drawn: task build runs from 8 to 13, outside 0 to 10"), `raw` the page's whole text
// without the backticks round code words, kept to show under More.
export function sayPageProblem(message) {
  const raw = removeBackticks(message ?? "").trim();
  let first = raw.split("\n")[0].trim();
  // a written sentence ends with what to do about it, so it is kept whole while it is short enough to read
  const isSentence = first.endsWith(".") && first.length <= PAGE_PROBLEM_SENTENCE_CHARS;
  if (!isSentence && first.length > PAGE_PROBLEM_CHARS) {
    const lastSpace = first.lastIndexOf(" ", PAGE_PROBLEM_CHARS);
    first = `${first.slice(0, lastSpace > 0 ? lastSpace : PAGE_PROBLEM_CHARS).replace(/[\s,:]+$/, "")}…`;
  }
  return {detail: first === "" ? PAGE_PROBLEM_START : `${PAGE_PROBLEM_START}: ${first}`, raw};
}

// Give me "Action 2 of animation 1 names sam, which the content no longer holds" for the checker's "dialogue: `enter` names sam": the
// first action of the animations that names one of those ids the content does not hold, in the words of the form's own boxes; when none of
// the missing ones is named so (the checker says "names layer there" for the layer `there`), the first the form finds missing. Empty
// when the animations are not given or every id they name is held.
function sayMissingTargetOfFinding(entry, data, text, animationList) {
  const named = NAMED_TARGET.exec(text);
  if (!named) {
    return "";
  }
  const nameSet = new Set(named[1].replace(/^\[|\]$/g, "").split(",").map((name) => name.trim().replace(/^['"]|['"]$/g, "")));
  const missingList = findMissingTargets(entry, {data, animations: animationList});
  const missing = missingList.find((target) => nameSet.has(target.id)) ?? missingList[0];
  return missing ? sayMissingTarget(missing).headline : "";
}

// Give me the checker's sentence for the live view when the form has no words of its own for it: a picture that stands partly outside the frame
// ("motion: `backpack` starts at 1400,900, 260 by 260: part of its picture is outside the frame") without the tool's name and the backticks
// round code words; any other finding stays as the checker wrote it.
export function sayCheckerSentence(entry, finding) {
  const detail = String(finding.detail);
  const prefix = entry ? `${entry.name}: ` : "";
  return finding.code === "OBJECT_OUTSIDE_FRAME" ? removeBackticks(prefix !== "" && detail.startsWith(prefix) ? detail.slice(prefix.length) : detail) : detail;
}

const MOVE_FINDING = /^animation (\d+): `([^`]+)` of ([^:]+?)(?:: (no person or object has that id)| (has no `to`))$/;     // d2v's finding about a move of the 3D scene: "<tool>: animation 2: `walk` of lena has no `to`"

// Give me the checker's finding about a move of the 3D scene in the words of the form's boxes ("Who does it (What people do 2) names nobody the scene
// holds", "Place they go to (What people do 2) is needed"): the first move of the content that has the finding's animation, action and person. Empty when the
// text is no such finding or the content holds no such move.
function sayMoveFinding(entry, data, text) {
  const found = MOVE_FINDING.exec(text);
  const moveSchema = ((entry.dataSchema || {}).properties || {}).moves;
  if (!found || !isRecord(moveSchema) || !isRecord(moveSchema.items) || !Array.isArray((data || {}).moves)) {
    return "";
  }
  const [, animation, action, who, noPerson] = found;
  const index = data.moves.findIndex((move) => isRecord(move) && String(move.animation) === animation && move.do === action && String(move.who) === who);
  const fieldKey = noPerson === undefined ? "to" : "who";
  const fieldSchema = (moveSchema.items.properties || {})[fieldKey];
  if (index < 0 || !isRecord(fieldSchema)) {
    return "";
  }
  const name = nameField([`${labelOf("moves", moveSchema)} ${index + 1}`, labelOf(fieldKey, fieldSchema)]);
  return noPerson === undefined ? `${name} is needed` : `${name} names nobody the scene holds`;
}

// Give me the checker's finding about the scene's content in the form's words ("Name of the stop (Stops of the route 4)
// is empty"), or "" when the finding is not about the content's shape or names a place the form does not show. An action
// that names what the content no longer holds is said by the action and its animation, which `animationList` (the scene's animations) gives.
export function sayFormProblem(entry, data, finding, animationList = []) {
  const prefix = `${entry.name}: `;
  if (!String(finding.detail).startsWith(prefix)) {
    return "";
  }
  const moveSentence = sayMoveFinding(entry, data, String(finding.detail).slice(prefix.length));
  if (moveSentence !== "") {
    return moveSentence;
  }
  if (finding.code === "EVENT_TARGET_UNKNOWN") {
    return sayMissingTargetOfFinding(entry, data, String(finding.detail).slice(prefix.length), animationList);
  }
  if (finding.code !== "SPEC_SCHEMA") {
    return "";
  }
  const placed = PATH_AFTER_TOOL.exec(String(finding.detail).slice(prefix.length));
  if (!placed) {
    return "";
  }
  let schema = entry.dataSchema;
  let value = data;
  let labelList = [];
  for (const part of placed[1] === "the data" ? [] : placed[1].split("/")) {
    const ruled = schema.type === "array" ? schema : applyMatchingRules(schema, value);   // a stack's cells stop at 10, a clock's start takes its kind's value
    if (isPairSchema(schema) && /^\d+$/.test(part) && schema.prefixItems[Number(part)]) {    // a place of a pair (a key and its bucket) is named by its title
      schema = schema.prefixItems[Number(part)];
      labelList = [...labelList, schema.title || `place ${Number(part) + 1}`];
      value = (value || [])[Number(part)];
    } else if (schema.type === "array" && /^\d+$/.test(part)) {
      const own = (value || [])[Number(part)]?.[schema.shown_text];      // an item with words of its own is named by them, as its card is
      const placeName = findPlaceNames(schema, entry.dataSchema, data)?.[Number(part)];      // a case's number is named by its measure
      labelList = [...labelList.slice(0, -1), placeName ?? (typeof own === "string" && own.trim() !== ""
        ? `${labelList[labelList.length - 1]}: ${own}` : `${labelList[labelList.length - 1]} ${Number(part) + 1}`)];
      value = (value || [])[Number(part)];
      schema = pickKind(schema.items || {}, value);
    } else if ((ruled.properties || {})[part]) {
      schema = ruled.properties[part];
      labelList = [...labelList, labelOf(part, schema)];
      value = (value || {})[part];
    } else {
      return "";
    }
  }
  // a key the content's kind requires (a gauge of bars needs its bars) is as needed as one the schema always requires
  const missingKey = schema.type === "object" && value && typeof value === "object"
    ? [...(schema.required || []), ...pickFieldsForValue(schema, value).requiredKeySet].find((key) => value[key] === undefined) : undefined;
  if (missingKey !== undefined) {
    return `${nameField([...labelList, labelOf(missingKey, (schema.properties || {})[missingKey] || {})])} is needed`;
  }
  const fault = describeFault(schema, value);
  if (fault === "" && isPairSchema(schema) && Array.isArray(value)) {       // the checker names the pair: say its wrong place
    const place = schema.prefixItems.findIndex((placeSchema, index) => describeFault(placeSchema, value[index]) !== "");
    if (place >= 0) {
      const placeLabel = schema.prefixItems[place].title || `place ${place + 1}`;
      return `${nameField([...labelList, placeLabel])} ${describeFault(schema.prefixItems[place], value[place])}`;
    }
  }
  return labelList.length > 0 && fault ? `${nameField(labelList)} ${fault}` : "";
}
