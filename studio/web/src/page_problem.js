// What a tool's page said when it could not draw a scene ("the chin stands ...", "event names later, which ..."), said to the person who
// makes the scene: whole sentences that keep what to do, with the names the person gave in place of the ids, "the example picture" or "your
// picture" in place of a file's path, and one plain sentence for an error of the program itself. The page's own text stays under More.
import {sayItemName} from "./field_pick.js";
import {removeBackticks} from "./project_model.js";

const PROBLEM_START = "This scene cannot be drawn";
const TOOL_STOPPED = "Its tool stopped on something in the content. Undo the last change, or look at the box you changed last.";
const NAMES_NOTHING = "An action names nothing yet. Choose what it is about in the Tool part, under Actions on each animation.";
const PICTURE_NOT_READ = "A picture of it cannot be read. Choose the picture again, as a .jpg or .png file.";

const PICTURE_ERROR = /source image cannot be decoded|browser cannot read this picture/i;      // the browser's own words, or the pages'
const PROGRAM_ERROR = /^[\w.$]*(?:Error|Exception)\b|Cannot (?:read|set) propert|is not (?:a function|defined|iterable|an object)|\bundefined\b|\bNaN\b/;
const NOTHING_NAMED = /\bnames (?:undefined|null)\b/;
const FILE_PATH = /(?:[a-z]+:\/\/)?\/?(?:[\w.%~-]+\/)+([\w.%-]+\.(?:jpe?g|png|webp|mp4|webm|mov))/gi;   // a folder path or an address, with its file's name
// an id is swapped for its name only after a word that names a thing: an id such as "a" or "in" is a word of the sentence elsewhere
const WORD_BEFORE_ID = "names?|named|of|by|to|from|with|on|part|block|task|picture|photo|frame|item|layer|level|node|jump|point|clip|split|zoom|"
  + "interval|row|key|spill|screen|stamp|link|message|route|arc|line|shape|exchange|place|city|step|commit|stage|phrase|curve|slice|set|bar|card|and";

// Give me a map from each id of the content to the name the person knows its thing by, for the things whose name is another text.
function collectNames(schema, data) {
  const nameDict = new Map();
  const visit = (node, path) => {
    if (Array.isArray(node)) {
      node.forEach((item, place) => visit(item, `${path}.${place}`));
      return;
    }
    if (node === null || typeof node !== "object") {
      return;
    }
    const name = node.id === undefined ? "" : sayItemName(schema, data, path);
    if (name !== "" && name !== String(node.id) && !nameDict.has(String(node.id))) {
      nameDict.set(String(node.id), name);
    }
    Object.entries(node).forEach(([key, value]) => visit(value, path === "" ? key : `${path}.${key}`));
  };
  visit(data, "");
  return nameDict;
}

const escapePattern = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

// Give me the text with each id that follows a word naming a thing said as “its name”.
function sayNames(text, nameDict) {
  return [...nameDict].sort(([first], [second]) => second.length - first.length).reduce((said, [id, name]) => (
    said.replace(new RegExp(`(\\b(?:${WORD_BEFORE_ID})\\s)${escapePattern(id)}(?![\\w-]|\\.\\w)`, "g"), (_, before) => `${before}“${name}”`)), text);
}

// a sample's file is the example's own picture; any other one is a picture the person gave
function sayFile(_, fileName) {
  const kind = /\.(?:mp4|webm|mov)$/i.test(fileName) ? "recording" : "picture";
  return fileName.startsWith("example-") ? `the example ${kind}` : /^picture-[0-9a-f]+\./.test(fileName) ? `your ${kind}` : fileName;
}

// Give me {detail, raw} of a page's message: `detail` is what the person reads, `raw` the page's whole text without the backticks
// round code words. `entry` and `data` are the scene's tool and content, for the names; without them the ids stay.
export function sayPageProblem(message, entry = null, data = null) {
  const raw = removeBackticks(message ?? "").trim();
  if (raw === "") {
    return {detail: PROBLEM_START, raw};
  }
  if (PICTURE_ERROR.test(raw)) {
    return {detail: `${PROBLEM_START}. ${PICTURE_NOT_READ}`, raw};
  }
  if (NOTHING_NAMED.test(raw)) {
    return {detail: `${PROBLEM_START}. ${NAMES_NOTHING}`, raw};
  }
  if (PROGRAM_ERROR.test(raw)) {
    return {detail: `${PROBLEM_START}. ${TOOL_STOPPED}`, raw};
  }
  const toolPrefix = entry ? `${entry.name}: ` : "";
  const line = raw.split("\n")[0].trim();
  const own = toolPrefix !== "" && line.startsWith(toolPrefix) ? line.slice(toolPrefix.length) : line;
  const named = sayNames(own.replace(FILE_PATH, sayFile).replace(/^(?:an )?event (?=names\b)/i, "an action "), entry ? collectNames(entry.dataSchema, data) : new Map());
  const sentence = `${named.charAt(0).toUpperCase()}${named.slice(1)}${/[.!?]$/.test(named) ? "" : "."}`;
  return {detail: `${PROBLEM_START}: ${sentence}`, raw};
}
