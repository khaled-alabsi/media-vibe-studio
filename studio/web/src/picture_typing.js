// Typing on the picture: which text box of the form holds the text under a double-click, where that text stands on the
// picture, and how a typed value is put into the box, so the form's own rules, limits and Undo work as when it is typed there.

import {findFieldAt, findFormBox, listTextsAt, normaliseText, readOwnText} from "./stage_text.js";

const TYPED_BOXES = "textarea, input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color])";
const LETTER_SHARE_OF_HEIGHT = 0.75;     // a line of text is this much letter, the rest the room above and below it
const LEAST_WIDTH_LETTERS = 8;           // a short word's box is still wide enough to type a longer one
const LEAST_SCREEN_LETTER_PX = 16;

// Give me what to type into at the point (`x`, `y`, in the page's own pixels): {box, rect, fontSize}, or null where the point
// names no text box of the form under `panel`.
export function findTypingTarget(panel, pageDocument, x, y, scale) {
  const textList = listTextsAt(pageDocument, x, y);
  const fieldPick = findFieldAt(pageDocument, x, y, scale);
  const box = (textList.length > 0 && findFormBox(panel, {textList})) || (fieldPick && fieldPick.textField && findFormBox(panel, fieldPick));
  if (!box || !box.matches(TYPED_BOXES)) {
    return null;
  }
  const wanted = normaliseText(box.value);
  let element = pageDocument.elementFromPoint(x, y);
  while (element && element !== pageDocument.body && normaliseText(element.textContent) !== wanted && normaliseText(readOwnText(element)) !== wanted) {
    element = element.parentElement;
  }
  let found = element && element !== pageDocument.body ? element.getBoundingClientRect() : null;
  if (found && normaliseText(element.textContent) !== wanted) {      // the element's own words, not the box round its parts
    const range = pageDocument.createRange();
    range.selectNodeContents([...element.childNodes].find((node) => node.nodeType === 3));
    found = range.getBoundingClientRect();
  }
  const fontSize = Math.max(found ? found.height * LETTER_SHARE_OF_HEIGHT : 0, LEAST_SCREEN_LETTER_PX / scale);   // readable on screen
  const width = Math.max(found ? found.width : 0, fontSize * LEAST_WIDTH_LETTERS);
  const middle = found ? {left: found.left + found.width / 2, top: found.top + found.height / 2} : {left: x, top: y};
  return {box, rect: {left: middle.left - width / 2, top: middle.top - fontSize, width, height: fontSize * 2}, fontSize};
}

// Put `value` into a box of the form as a person typing it would: the page hears an input event and saves it.
export function writeIntoBox(box, value) {
  Object.getOwnPropertyDescriptor(Object.getPrototypeOf(box), "value").set.call(box, value);
  box.dispatchEvent(new Event("input", {bubbles: true}));
}
