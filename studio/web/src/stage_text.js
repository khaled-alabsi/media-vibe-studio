// What a person points at on the stage becomes a box of the details panel: the texts under a click in the tool's page, and the box of the
// form that holds one of them (or that has a given name), so the cursor can be put there.

const MAX_TEXT_CHARS = 200;                 // a longer text is a whole block of the page, not one thing a person points at
const BOX_SELECTOR = "input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=button]), textarea";

// Give me the text with its white space made single spaces, and small letters: the way a box's value and a drawn text are compared.
export function normaliseText(text) {
  return String(text ?? "").replace(/\s+/g, " ").trim().toLowerCase();
}

// Give me the texts of what lies under the point (`x`, `y`) of a tool's page, in the page's own pixels, from the innermost thing to the
// page's body: each thing's whole text, once. `pageDocument` is the document of the page's frame.
export function listTextsAt(pageDocument, x, y) {
  const textList = [];
  for (const element of pageDocument.elementsFromPoint(x, y)) {
    if (["HTML", "BODY"].includes(element.tagName)) {
      continue;
    }
    const text = (element.textContent || "").replace(/\s+/g, " ").trim();
    if (text !== "" && text.length <= MAX_TEXT_CHARS && !textList.includes(text)) {
      textList.push(text);
    }
  }
  return textList;
}

// A tap this close to a drawn piece picks it: chalk lines are thin, and a finger is not.
const PIECE_REACH_PX = 24;

// Give me the name of the drawn piece a tap at (`x`, `y`) of a tool's page picks, in the page's own pixels: of the pieces whose box (grown by
// PIECE_REACH_PX) holds the point, the smallest one, so a word inside its frame wins over the frame. Null when the page names no piece there.
export function findPieceAt(pageDocument, x, y) {
  let best = null;
  for (const element of pageDocument.querySelectorAll("[data-piece]")) {
    const box = element.getBoundingClientRect();
    const view = pageDocument.defaultView;
    const isVisible = box.width > 0 && box.height > 0 && view.getComputedStyle(element).visibility !== "hidden"
                      && [...element.querySelectorAll("path")].some((path) => Number(view.getComputedStyle(path).opacity) > 0);   // drawn at this moment
    const isNear = x >= box.left - PIECE_REACH_PX && x <= box.right + PIECE_REACH_PX && y >= box.top - PIECE_REACH_PX && y <= box.bottom + PIECE_REACH_PX;
    const area = box.width * box.height;
    if (isVisible && isNear && (best === null || area < best.area)) {
      best = {piece: element.getAttribute("data-piece"), area};
    }
  }
  return best && best.piece;
}

// Give me the box of the form under `root` that a request names: `request.label` is a box's name ("Words of animation 2"); `request.textList`
// are texts drawn on the stage, and the box is the one whose value is the longest of them (a letter of an animated word is a text too,
// and a whole word says more). Give null when no box fits.
export function findFormBox(root, request) {
  if (request.label) {
    return root.querySelector(`[aria-label="${CSS.escape(request.label)}"]`);
  }
  if (request.item) {                       // the card of a thing of the scene ("cell:hallo"): its first box
    const card = root.querySelector(`[data-board-item="${CSS.escape(request.item)}"]`);
    return card ? card.querySelector(BOX_SELECTOR) || card.querySelector("select, button") : null;
  }
  const boxList = [...root.querySelectorAll(BOX_SELECTOR)];
  const wantedList = [...(request.textList || [])].sort((first, second) => second.length - first.length);
  for (const wanted of wantedList) {
    const box = boxList.find((candidate) => normaliseText(candidate.value) === normaliseText(wanted));
    if (box) {
      return box;
    }
  }
  return null;
}

// Put the cursor in the box: the folded parts it stands in are opened, the cursor goes to the end of a text, and the box
// is scrolled to the middle of its panel, clear of a notice at the panel's foot.
export function focusBox(box) {
  for (let part = box.closest("details"); part; part = part.parentElement && part.parentElement.closest("details")) {
    part.open = true;
  }
  box.focus({preventScroll: true});
  box.scrollIntoView({block: "center"});
  if (typeof box.setSelectionRange === "function" && ["text", "search", "url", "tel", "textarea", ""].includes(box.type || "")) {
    box.setSelectionRange(box.value.length, box.value.length);
  }
}
