// Typing on the picture: which text box of the form holds the text under a double-click, where that text stands on the
// picture, and how a typed value is put into the box, so the form's own rules, limits and Undo work as when it is typed there.

import {writeNumberAsDigits} from "./counted_things.js";
import {readTime, sayNotTime} from "./clock_times.js";
import {readDataBoxText} from "./field_pick.js";
import {findFieldAt,findFormBox, findShownElementAt, isNumberText, listBoxesOfText, listTextsAt, normaliseText, readOwnText} from "./stage_text.js";

const TYPED_BOXES = "textarea, input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color])";
const LETTER_SHARE_OF_HEIGHT = 0.75;     // a line of text is this much letter, the rest the room above and below it
const LEAST_WIDTH_LETTERS = 8;           // a short word's box is still wide enough to type a longer one
const LEAST_NUMBER_LETTERS = 2.6;        // a number's box takes four digits of about 0.6 of a letter's height each
const NUMBER_LINE_HEIGHTS = 1.4;         // the box of a number is one line high: the letters and the room round them
const SEVERAL_LINES_LETTERS = 2;         // a text higher than this many of its letters stands on several lines
const LEAST_SCREEN_LETTER_PX = 16;
const MOST_SCREEN_LETTER_PX = 24;        // words typed at a title's own size would show a few letters at a time
const MOST_SCREEN_NUMBER_PX = 64;        // a number is short: it is typed near the size it is drawn at
const ROUNDING_SLACK = 1e-9;             // what a computer's sums of decimals are off by
const NOTE_TEXT_CHARS = 40;             // so much of a drawn text the line under the picture repeats

// Does a drawn text write this value of a box: the number with its unit ("35%" for 35), or the words with more round them, or one
// line of them? A box with nothing in it yet takes any words: the tool drew its own there.
function isDrawnFrom(value, drawn) {
  const held = normaliseText(value);
  const seen = normaliseText(drawn).replace(/\s*(…|\.\.\.)$/, "");
  if (held === "") {
    return true;
  }
  if (readTypedNumber(held) !== null) {
    const number = readTypedNumber((/-?\d[\d.,]*/.exec(seen) || [""])[0].replace(/[.,]$/, ""));
    // the tool may draw fewer digits than the box holds: 35.4 as "35%"
    const roundedBy = number === null ? 0 : 0.5 * 10 ** -(number.split(".")[1] || "").length;
    return number !== null && Math.abs(Number(number) - Number(readTypedNumber(held))) <= roundedBy + ROUNDING_SLACK;
  }
  return !isNumberText(seen) && (held.includes(seen) || seen.includes(held));
}

// Which box is typed into, as {box, note}: `fieldBox` is the box of the marked item under the point, `matchList` the boxes that hold
// `matchText`, the text drawn there, `itemBoxList` all boxes of the marked item, `textList` the drawn texts, the innermost first,
// `markedText` the whole text of the marked element under the point; `isMadeFromField` when the page made that text from the box's words
// (a name's first letters).
// The mark decides. Without it, only a text that one single box holds is typed into; a bare number of a page that marks its things
// (`isMarkedPage`) is no box's number. With no box, `note` says why, so the person is never left with a guess in the wrong box.
// `isEmptyPart` when the marked part pressed writes nothing (an empty cell of a table): the words under the point are then those of a thing behind it.
// `isDataPart` when the page marked it as the names and values of its box (`data-typed-data`: what is sent with a request): that box alone is typed as JSON.
export function chooseTypingBox({fieldBox = null, matchText = "", matchList = [], itemBoxList = [], textList = [], markedText = "", isMarkedPage = false, isMadeFromField = false,
                                 isEmptyPart = false, isDataPart = false}) {
  if (isDataPart && fieldBox) {
    return {box: fieldBox, note: ""};
  }
  const isWritable = (box) => Boolean(box) && !box.classList?.contains("json-input");      // a part typed as JSON is no place for a word
  const ownBox = isWritable(fieldBox) ? fieldBox : null;
  const seen = textList[0] ?? "";
  if (ownBox && (seen === "" || (isEmptyPart && ownBox.value === "") || isMadeFromField || textList.some((text) => normaliseText(text) === normaliseText(ownBox.value)))) {
    return {box: ownBox, note: ""};
  }

  // 1. The boxes that hold the drawn text: the marked item's own first, else the only one of the form
  const usableList = matchList.filter(isWritable);
  const itemList = usableList.filter((box) => itemBoxList.includes(box));
  if (itemList.length === 1) {
    return {box: itemList[0], note: ""};
  }
  const isLooseNumber = isMarkedPage && isNumberText(matchText);
  if (usableList.length === 1 && !isLooseNumber) {
    return {box: usableList[0], note: ""};
  }

  // 2. No box holds the text as it is drawn: the marked one, when the text is drawn from its value
  // (a number drawn in parts, its sign apart from its digits, is read from the whole marked text)
  if (ownBox && (isDrawnFrom(ownBox.value, seen) || (ownBox.type === "number" && markedText !== "" && isDrawnFrom(ownBox.value, markedText)))) {
    return {box: ownBox, note: ""};
  }
  if (seen === "") {
    return {box: null, note: ""};
  }
  return {box: null, note: usableList.length > 1 && !isLooseNumber ? `${usableList.length} boxes of the form hold “${matchText}”. Type it in the one you mean.`
                                                                    : `“${seen.slice(0, NOTE_TEXT_CHARS)}” cannot be typed here. Change it in the form.`};
}

// Give me the words the tool draws in place of a box left empty ("hash(key)"), or "": `words` is the text of the part pressed, `isMarked` when that
// part is marked as this box's text, `isMade` when the page made it of other words.
export function findToolsOwnWords({box, words, isMarked, isMade}) {
  return box.type !== "number" && box.value === "" && isMarked && !isMade ? words : "";
}

// Are the drawn words those of the box? A page that draws each word apart has no room between them in its text, and one that quotes them adds the marks round them.
export function isSameDrawnText(drawn, written) {
  const squash = (text) => normaliseText(text ?? "").replace(/ /g, "").replace(/^["“„«]+|["“”»]+$/g, "");
  return squash(drawn) === squash(written);
}

// Do the drawn words write what the box holds? A number is told by its value ("1,286" for 1286, "−3" for -3), words by their letters.
export function isValueDrawn(drawn, held, isNumberBox) {
  const number = isNumberBox && held !== "" && /^[-+−]?[\d.,\s]+$/.test(String(drawn).trim()) ? readTypedNumber(String(drawn).replace("−", "-")) : null;
  return isSameDrawnText(drawn, held) || (number !== null && Number(number) === Number(held));
}

// Is the thing an arrow (a marked line that is not closed to a shape)? Give me {line, word}: its path and the element that writes its word, or null.
function findArrowOf(pageDocument, fieldPick, isOwnBox) {
  if (!isOwnBox || !fieldPick?.textField) {
    return null;
  }
  const markList = [...pageDocument.querySelectorAll(`[data-field-text="${CSS.escape(fieldPick.textField)}"]`)];
  const lineMark = markList.find((mark) => ["g", "path"].includes(mark.tagName.toLowerCase()) && mark.textContent.trim() === "");
  const line = lineMark && (lineMark.tagName.toLowerCase() === "path" ? lineMark : lineMark.querySelector("path"));
  if (!line || /z\s*$/i.test(line.getAttribute("d") ?? "")) {
    return null;
  }
  return {line, word: markList.find((mark) => mark !== lineMark && mark.textContent.trim() !== "") ?? null};
}

// Give me where an arrow's word stands, or will stand, as {left, top, width, height} in the page's own pixels: the middle of its line, a point.
export function findArrowWordPlace({line, word}) {
  if (word) {
    return word.getBoundingClientRect();
  }
  const middle = line.getPointAtLength(line.getTotalLength() / 2);
  const toPage = line.getScreenCTM();
  return {left: toPage.a * middle.x + toPage.c * middle.y + toPage.e, top: toPage.b * middle.x + toPage.d * middle.y + toPage.f, width: 0, height: 0};
}

// Give me what to type into where the page writes the number a row of digits makes ("= 45"; `data-number-of` names the digits' box, `data-number-base` how
// it is written): the box typed in starts with that number, and what is typed is written into `digits.box` as the digits it makes.
function findNumberTarget(panel, element, scale) {
  const digitBox = findFormBox(panel, {field: element.dataset.numberOf, textField: element.dataset.numberOf});
  if (!digitBox) {
    return null;
  }
  const [, number = ""] = /^=\s*(\S+)/.exec(element.textContent.trim()) ?? [];
  const range = element.ownerDocument.createRange();
  range.selectNodeContents(element);
  const drawn = range.getBoundingClientRect();
  const {fontSize, width, height} = findTypingSize({drawnWidth: drawn.width, drawnHeight: drawn.height, isNumber: true, scale});
  return {box: {type: "text", value: number}, wordsBox: null, clickedWord: number, ownWords: "", isNumberSetByWords: false,
          digits: {box: digitBox, held: digitBox.value, base: element.dataset.numberBase, most: Number(element.dataset.numberMost)},
          rect: {left: drawn.left + (drawn.width - width) / 2, top: drawn.top + (drawn.height - height) / 2, width, height}, fontSize};
}

// Give me what to type into at the point (`x`, `y`, in the page's own pixels): {box, wordsBox, rect, fontSize, clickedWord, ownWords}, `ownWords` as `findToolsOwnWords` gives them, `wordsBox` the box that
// takes words typed in place of a number (`words_into` of the number's box) or null, `clickedWord` the words of the very part pressed; {note} where a text stands that
// no box of the form under `panel` can be named for, saying so; or null where nothing is written.
export function findTypingTarget(panel, pageDocument, x, y, scale) {
  const textList = listTextsAt(pageDocument, x, y);
  const pressed = findShownElementAt(pageDocument, x, y);
  const numberElement = pressed?.closest("[data-number-of]") ?? null;
  if (numberElement) {
    return findNumberTarget(panel, numberElement, scale);
  }
  const fieldPick = findFieldAt(pageDocument, x, y, scale);
  const {text: matchText, boxList: matchList} = listBoxesOfText(panel, textList);
  const itemSlot = fieldPick ? panel.querySelector(`[data-field-path="${CSS.escape(fieldPick.field)}"]`) : null;
  const pressedMark = pressed?.closest("[data-field-text]") ?? null;
  const {box, note} = chooseTypingBox({
    isDataPart: pressedMark?.hasAttribute("data-typed-data") ?? false,
    isEmptyPart: pressedMark !== null && pressedMark.getAttribute("data-field-text") === fieldPick?.textField && pressedMark.textContent.trim() === "",
    fieldBox: fieldPick && fieldPick.textField ? findFormBox(panel, fieldPick) : null, matchText, matchList,
    itemBoxList: itemSlot ? [...itemSlot.querySelectorAll("input, textarea")] : [], textList,
    markedText: pressedMark?.textContent ?? "",
    isMarkedPage: pageDocument.querySelector("[data-field]") !== null,
    isMadeFromField: pressed?.closest("[data-field]")?.hasAttribute("data-field-made") ?? false,
  });
  if (!box) {      // where the thing under the point writes nothing itself (a coloured half), the words of its neighbours are not what was pressed
    if (!note || !pressed || pressed.textContent.trim() === "" || pressed.querySelectorAll("[data-field]").length > 1) {      // nor is the ground several things stand on
      return null;
    }
    return {note: pressed.closest("[data-typing-note]")?.getAttribute("data-typing-note") ?? note};      // the page knows why its text is no box's (a sum)
  }
  if (!box.matches(TYPED_BOXES)) {
    return null;
  }
  const wordsPath = box.type === "number" ? box.closest("[data-words-path]")?.getAttribute("data-words-path") : null;
  const wordsBox = wordsPath ? panel.querySelector(`[data-field-path="${CSS.escape(wordsPath)}"]`)?.querySelector(TYPED_BOXES) ?? null : null;
  let element = pressed;
  const clickedWord = readOwnText(element ?? {}) || element?.textContent?.trim() || "";
  const ownWords = findToolsOwnWords({box, words: clickedWord, isMarked: Boolean(pressed?.closest("[data-field-text]")), isMade: Boolean(pressed?.closest("[data-field-made]"))});
  const wanted = box.value || ownWords;
  const isNumberBox = box.type === "number";
  while (element && element !== pageDocument.body && !isValueDrawn(element.textContent, wanted, isNumberBox) && !isValueDrawn(readOwnText(element), wanted, isNumberBox)) {
    element = element.parentElement;
  }
  // the ground beside the words was pressed (a terminal's row): the box stands over the words, which the page marked with the same box
  const isFoundInPage = element && element !== pageDocument.body;
  const markedWords = isFoundInPage || !fieldPick?.textField ? undefined
    : [...pageDocument.querySelectorAll(`[data-field-text="${CSS.escape(fieldPick.textField)}"]`)].find((mark) => isValueDrawn(mark.textContent, wanted, isNumberBox));
  element = markedWords ?? (pressedMark?.hasAttribute("data-typed-data") ? pressedMark : element);
  // an arrow is a line with its word beside it: the box stands over that word, or at the line's middle when it has none yet
  const arrow = findArrowOf(pageDocument, fieldPick, box === (fieldPick?.textField ? findFormBox(panel, fieldPick) : null));
  let found = arrow ? findArrowWordPlace(arrow) : element && element !== pageDocument.body ? element.getBoundingClientRect() : null;
  const ownWordsNode = found && !arrow && !isValueDrawn(element.textContent, wanted, isNumberBox) ? [...element.childNodes].find((node) => node.nodeType === 3) : undefined;
  if (ownWordsNode) {      // the element's own words, not the box round its parts
    const range = pageDocument.createRange();
    range.selectNodeContents(ownWordsNode);
    found = range.getBoundingClientRect();
  }
  const {fontSize, width, height} = findTypingSize({drawnWidth: found?.width ?? 0, drawnHeight: found?.height ?? 0, drawnLetter: found && !arrow ? readDrawnLetter(element) : 0,
                                                       isNumber: box.type === "number", scale});
  const middle = found ? {left: found.left + found.width / 2, top: found.top + found.height / 2} : {left: x, top: y};
  return {box, wordsBox, clickedWord, ownWords, isNumberSetByWords: wordsBox !== null && box.closest("[data-words-path]").hasAttribute("data-words-set-it"), rect: {left: middle.left - width / 2, top: middle.top - height / 2, width, height}, fontSize};
}

// Give me the size of the box typed in over a drawn text, and of its letters, in the frame's own pixels ({fontSize, width, height}): readable
// on the screen, over the whole drawn text, and for words small enough that many letters are seen at once. `drawnLetter` is the size of the drawn
// letters: words on several lines are typed at it, since their height says nothing of it.
export function findTypingSize({drawnWidth, drawnHeight, drawnLetter = 0, isNumber, scale}) {
  const mostScreenPx = isNumber ? MOST_SCREEN_NUMBER_PX : MOST_SCREEN_LETTER_PX;
  const hasLines = !isNumber && drawnLetter > 0 && drawnHeight > SEVERAL_LINES_LETTERS * drawnLetter;
  const wanted = hasLines ? drawnLetter : drawnHeight * LETTER_SHARE_OF_HEIGHT;
  const fontSize = Math.min(Math.max(wanted, LEAST_SCREEN_LETTER_PX / scale), mostScreenPx / scale);
  return {fontSize, width: Math.max(drawnWidth, fontSize * (isNumber ? LEAST_NUMBER_LETTERS : LEAST_WIDTH_LETTERS)),
          height: Math.max(isNumber || hasLines ? drawnHeight : 0, fontSize * (isNumber ? NUMBER_LINE_HEIGHTS : 2))};
}

// Give me the size the element's letters are drawn at, in the page's own pixels, its enlargement on the page included.
function readDrawnLetter(element) {
  const fontSize = parseFloat(element.ownerDocument.defaultView.getComputedStyle(element).fontSize) || 0;
  const growth = typeof element.getScreenCTM === "function" ? element.getScreenCTM()?.d : element.offsetHeight > 0 ? element.getBoundingClientRect().height / element.offsetHeight : 1;
  return fontSize * (growth || 1);
}

// Give me the number a person's words say, as a number box takes it, or null when they are no number: "1,200" and "1 200"
// are 1200, "2,5" (a comma before one or two digits) is 2.5. A unit written round the number, as the picture shows it ("11.7 GB", "35%",
// "$40", "+5"), is dropped; words that hold a second number ("5 h 30 min") are no number.
export function readTypedNumber(text) {
  const withUnit = /^(?:\+|[$€£¥]\s?)?(-?[\d.,][\d.,\s]*?)\s*(?:[%°€£¥$]|[\s%°]+\D*|[^\d.,\s]\D*)?$/.exec(String(text).trim());
  const typed = withUnit ? withUnit[1] : String(text).trim();
  const plain = /^-?\d{1,3}([, ]\d{3})+(\.\d+)?$/.test(typed) ? typed.replace(/[, ]/g, "") : typed.replace(/^(-?\d+),(\d{1,2})$/, "$1.$2");
  return /^-?(\d+(\.\d+)?|\.\d+)$/.test(plain) ? plain : null;
}

// Does the text say more than a bare number: "4 pounds", "£3"?
export const holdsUnit = (text) => /[^-+\d.,\s]/.test(text);

// Put `value` into a box of the form as a person typing it would: the page hears an input event and saves it. A number box
// keeps its number while the words typed are none.
export function writeIntoBox(box, value) {
  const written = box.type === "number" ? readTypedNumber(value) : value;
  if (written === null) {
    return;
  }
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(box), "value").set.call(box, written);
  box.dispatchEvent(new Event("input", {bubbles: true}));
}

// Write what was typed on the picture into its box (`target` as findTypingTarget gives it). Words in a number's place go into the box the
// tool has for them; a number typed after them empties that box again. Give back why nothing was taken, or "".
// The second box is written `later`, once the form has drawn the first change: two changes at once would each start from the old content.
// Words that set the number themselves (`isNumberSetByWords`: "4 pounds" on a duel's bar) are kept whole.
export function writeTyped({box, wordsBox = null, isNumberSetByWords = false, digits = null}, typed, {write = writeIntoBox, later = (run) => setTimeout(run, 0)} = {}) {
  if (digits !== null) {      // the number a row of bits makes: the bits are written for it
    const made = writeNumberAsDigits(typed, digits.held, digits);
    if (made.digits !== undefined) {
      write(digits.box, made.digits);
    }
    return made.note ?? "";
  }
  if (box.dataset?.takesTime === "yes") {      // minutes and seconds: "5:" waits for the rest, "five" is said to be none
    if (readTime(typed) !== null) {
      write(box, typed);
    }
    return sayNotTime(typed, readTime(box.value));
  }
  if (box.type !== "number") {
    write(box, typed);
    return box.classList?.contains("json-input") ? readDataBoxText(typed).problem ?? "" : "";
  }
  const words = typed.trim();
  if (readTypedNumber(typed) !== null && !(wordsBox && isNumberSetByWords && holdsUnit(typed))) {
    write(box, typed);
    if (wordsBox && wordsBox.value !== "") {
      later(() => write(wordsBox, ""));
    }
    return "";
  }
  if (wordsBox && words !== "") {
    write(wordsBox, wordsBox.maxLength > 0 ? words.slice(0, wordsBox.maxLength) : words);
    return "";
  }
  if (words === "" && mayBeEmpty(box)) {
    return "";                               // a new number may still come: `emptyTyped` empties the box when the typing ends
  }
  return words === "" ? `A number is needed here. It stays ${box.value}.` : sayNotNumber(words, box.value) || `“${words}” is no number yet. It stays ${box.value}.`;
}

// Give me why the words typed for a number are not taken while the box keeps `held`; "" for a number, and for one on its way ("-", "5.").
export function sayNotNumber(words, held) {
  const isOnItsWay = /^-?\d*[.,]?$/.test(words.trim());
  return isOnItsWay || readTypedNumber(words) !== null ? "" : `“${words.trim().slice(0, NOTE_TEXT_CHARS)}” is no number. It stays ${held === null || held === "" ? "empty" : held}.`;
}

const mayBeEmpty = (box) => box.dataset?.mayBeEmpty === "yes";

// The typing on the picture has ended: a number that may be left out goes when nothing stands there.
export function emptyTyped({box}, typed, {write = writeIntoBox} = {}) {
  if (box.type === "number" && typed.trim() === "" && mayBeEmpty(box) && box.value !== "") {
    write(box, "");
  }
}
