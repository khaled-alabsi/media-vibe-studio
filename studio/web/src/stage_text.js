// What a person points at on the stage becomes a box of the details panel: the texts under a click in the tool's page, and the box of the
// form that holds one of them (or that has a given name), so the cursor can be put there.

const MAX_TEXT_CHARS = 200;                 // a longer text is a whole block of the page, not one thing a person points at
const BOX_SELECTOR = "input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=button]):not([type=file]), textarea";

// Give me the text with its white space made single spaces, and small letters: the way a box's value and a drawn text are compared.
export function normaliseText(text) {
  return String(text ?? "").replace(/\s+/g, " ").trim().toLowerCase();
}

// The words an element writes itself, without its parts' (a title's own words, apart from the line under it), or "".
export function readOwnText(element) {
  const nodeList = [...(element.childNodes || [])];
  if (!nodeList.some((node) => node.nodeType === 1)) {
    return "";
  }
  return nodeList.filter((node) => node.nodeType === 3).map((node) => node.textContent).join(" ").replace(/\s+/g, " ").trim();
}

// The words of an element and of its parts, without those of a part that is hidden at this moment (a badge that comes later).
function readShownText(element) {
  const partList = [...(element.childNodes || [])];
  if (!partList.some((node) => node.nodeType === 1)) {
    return element.textContent || "";
  }
  return partList.map((node) => (node.nodeType !== 1 ? node.textContent || "" : isShown(node) ? readShownText(node) : "")).join("");
}

// Give me the texts of what lies under the point (`x`, `y`) of a tool's page, in the page's own pixels, from the innermost thing to the
// page's body: each thing's whole text, once. A thing that is hidden at this moment gives none. `pageDocument` is the document of the page's frame.
export function listTextsAt(pageDocument, x, y) {
  const textList = [];
  for (const element of pageDocument.elementsFromPoint(x, y)) {
    if (["HTML", "BODY"].includes(element.tagName) || !isShown(element)) {
      continue;
    }
    for (const text of [readShownText(element).replace(/\s+/g, " ").trim(), readOwnText(element)]) {
      if (text !== "" && text.length <= MAX_TEXT_CHARS && !textList.includes(text)) {
        textList.push(text);
      }
    }
  }
  return textList;
}

// Give me the item of the tool's data a tap at (x, y) of its page lands on, as the page marked it ({field: "nodes.2", textField:
// "nodes.2.label"}), or null when the page marked nothing in reach. The topmost marked thing under the tap wins; with none under
// it, the marked line or thing nearest the tap within a finger's reach (a curve is a few pixels wide), measured in screen pixels
// at `scale` screen pixels per page pixel.
// A thing the page has not shown yet, or hid again, answers no tap: the person cannot see it, so the tap meant something else.
// A ground the page marked as one (a corner things stand on) is the answer only with no thing in reach, and says so (`isGround`).
export function findFieldAt(pageDocument, x, y, scale = 1) {
  const fieldOf = (marked) => ({field: marked.getAttribute("data-field"), textField: marked.getAttribute("data-field-text") || ""});
  const isGround = (marked) => marked.getAttribute("data-field-ground") === "yes";
  let ground = null;
  for (const element of pageDocument.elementsFromPoint(x, y)) {
    const marked = element.closest("[data-field]");
    if (marked && isShown(marked) && isShown(element)) {      // an unseen part of a thing (a light not lit yet) lies over what the person sees
      if (!isGround(marked)) {
        return fieldOf(marked);
      }
      ground = marked;
      break;
    }
  }
  const studioWindow = typeof window === "undefined" ? null : window;
  const isTouch = Boolean(studioWindow && studioWindow.matchMedia("(pointer: coarse)").matches);
  const reach = (isTouch ? LINE_TOUCH_REACH_SCREEN_PX : REACH_SCREEN_PX) / scale;
  let nearest = null;
  for (const marked of pageDocument.querySelectorAll("[data-field]")) {
    const box = marked.getBoundingClientRect();
    if (isGround(marked) || (box.width === 0 && box.height === 0) || measureBoxDistance(box, x, y) > reach || !isShown(marked)) {
      continue;
    }
    const pathList = marked.tagName.toLowerCase() === "path" ? [marked] : [...marked.querySelectorAll("path, line, polyline")];
    const distance = pathList.length > 0 ? measureChalkDistance(pathList, x, y) : measureBoxDistance(box, x, y);
    if (distance <= reach && (!nearest || distance < nearest.distance)) {
      nearest = {marked, distance};
    }
  }
  return nearest ? fieldOf(nearest.marked) : ground ? {...fieldOf(ground), isGround: true} : null;
}

// Give me the boxes under `root` a person can type in whose value is the longest of the drawn texts that any box holds (a letter of
// an animated word is a text too, and a whole word says more): {text, boxList}, the list empty when no box holds one.
export function listBoxesOfText(root, textList) {
  const boxList = [...root.querySelectorAll(BOX_SELECTOR)].filter((box) => !box.readOnly && !box.disabled);
  for (const text of [...textList].sort((first, second) => second.length - first.length)) {
    const foundList = boxList.filter((box) => normaliseText(box.value) === normaliseText(text));
    if (foundList.length > 0) {
      return {text, boxList: foundList};
    }
  }
  return {text: "", boxList: []};
}

// Is the text a bare number ("4", "+5", "35%")? On a page that marks its things, a number with no mark (an axis' tick) belongs to no box.
export function isNumberText(text) {
  return /^[+-]?[\d.,\s]*\d[\d.,\s]*%?$/.test(String(text).trim());
}

const SHOWN_OPACITY = 0.05;                 // a thing faded below this, with its parents' fading counted, is not seen

// Can the person see the element now: no hidden or undisplayed parent, and its own and its parents' opacity, multiplied,
// above SHOWN_OPACITY?
export function isShown(element) {
  const view = element.ownerDocument && element.ownerDocument.defaultView;
  if (!view) {
    return true;
  }
  let opacity = 1;
  for (let node = element; node && node.nodeType === 1; node = node.parentElement) {
    const style = view.getComputedStyle(node);
    if (style.display === "none" || (node === element && style.visibility === "hidden")) {
      return false;
    }
    opacity *= Number.parseFloat(style.opacity || "1");
  }
  return opacity > SHOWN_OPACITY;
}

// Give me the topmost element under the point that the person can see: a phrase that has left, or one still to come, may lie over it unseen.
export function findShownElementAt(pageDocument, x, y) {
  return pageDocument.elementsFromPoint(x, y).find((element) => isShown(element)) ?? null;
}

const REACH_SCREEN_PX = 22;               // a tap this many screen pixels from a piece's chalk still picks it: a finger is about 40 px wide
const LINE_TOUCH_REACH_SCREEN_PX = 40;      // on a touch screen a line (an arrow, a drawing) is picked from a finger's width away
export const INSIDE_SCREEN_PX = 6;          // a tap inside a word's or a diagram's box counts as this many screen pixels from its chalk
const SAMPLE_STEP_PX = 8;                   // a line's chalk is measured at a point every this many page pixels along it
const LINE_PIECE_PATTERN = /^(arrow:|line:|mark:|drawing:|title-line$|heading-line:)/;   // pieces that are only a line, with nothing inside their box

// Is the piece a word, a diagram, a sentence or a heading, whose whole box counts as a hit, rather than a line, whose box is mostly empty?
export function isAreaPiece(pieceId) {
  return !LINE_PIECE_PATTERN.test(pieceId);
}

// Give me the piece a tap picks among the pieces measured near it, or null: each candidate is {piece, distance in page pixels, area,
// isArea, isDrawn}. A drawn piece in reach wins over one not drawn yet; then the nearest; at the same distance the smaller, so a word wins
// over its frame. The reach is in screen pixels, so it is the same for a finger on a phone and a mouse on a desktop; on a touch
// screen (`isTouch`) a line's reach is a finger's width.
export function pickNearestPiece(candidateList, scale, isTouch = false) {
  // a thing not drawn yet shows no chalk where it stands, so only a tap on its own box picks it
  const reachOf = (candidate) => (!candidate.isDrawn ? INSIDE_SCREEN_PX
    : isTouch && !candidate.isArea ? LINE_TOUCH_REACH_SCREEN_PX : REACH_SCREEN_PX) / scale;
  const inReachList = candidateList.filter((candidate) => candidate.distance <= reachOf(candidate));
  const drawnList = inReachList.filter((candidate) => candidate.isDrawn);
  const pool = drawnList.length > 0 ? drawnList : inReachList;
  const best = [...pool].sort((first, second) => first.distance - second.distance || first.area - second.area)[0];
  return best ? {piece: best.piece, isDrawn: best.isDrawn} : null;
}

// Give me how far the point (`x`, `y`) lies from the box, 0 inside it.
function measureBoxDistance(box, x, y) {
  const across = Math.max(box.left - x, 0, x - box.right);
  const down = Math.max(box.top - y, 0, y - box.bottom);
  return Math.hypot(across, down);
}

// Give me how far the point lies from the nearest point of the paths' chalk, in the page's pixels; Infinity with no path to measure.
function measureChalkDistance(pathList, x, y) {
  let nearest = Infinity;
  for (const path of pathList) {
    const toPage = path.getScreenCTM && path.getScreenCTM();
    const length = typeof path.getTotalLength === "function" ? path.getTotalLength() : 0;
    if (!toPage || !(length > 0)) {
      continue;
    }
    for (let along = 0; along <= length; along += SAMPLE_STEP_PX) {
      const point = path.getPointAtLength(along).matrixTransform(toPage);
      nearest = Math.min(nearest, Math.hypot(point.x - x, point.y - y));
    }
  }
  return nearest;
}

// Give me the piece a tap at (`x`, `y`) of a tool's page picks, in the page's own pixels, shown at `scale` screen pixels per page pixel:
// {piece, isDrawn}, or null when no piece the page names is in reach. Each piece is measured by its chalk; a tap inside a word's or a
// diagram's box counts as INSIDE_SCREEN_PX from it, so a tap right on an arrow's line over a diagram still picks the arrow.
export function findPieceAt(pageDocument, x, y, scale) {
  const view = pageDocument.defaultView;
  const candidateList = [];
  for (const element of pageDocument.querySelectorAll("[data-piece]")) {
    const box = element.getBoundingClientRect();
    if (box.width === 0 && box.height === 0) {
      continue;
    }
    const piece = element.getAttribute("data-piece");
    const pathList = [...element.querySelectorAll("path")];
    const drawnPathList = pathList.filter((path) => Number(view.getComputedStyle(path).opacity) > 0);   // drawn at this moment of the timeline
    const isDrawn = view.getComputedStyle(element).visibility !== "hidden" && drawnPathList.length > 0;
    const isArea = isAreaPiece(piece);
    const boxDistance = measureBoxDistance(box, x, y);
    let distance = isDrawn && !isArea ? measureChalkDistance(drawnPathList, x, y) : boxDistance;
    if (isArea && boxDistance === 0) {
      distance = Math.min(isDrawn ? measureChalkDistance(drawnPathList, x, y) : Infinity, INSIDE_SCREEN_PX / scale);
    }
    candidateList.push({piece, distance, area: box.width * box.height, isArea, isDrawn});
  }
  const studioWindow = typeof window === "undefined" ? null : window;   // the studio's own window says whether a finger taps, not the board's page
  return pickNearestPiece(candidateList, scale, Boolean(studioWindow && studioWindow.matchMedia("(pointer: coarse)").matches));
}

// Give me the numbers a point `x`, `y` (frame pixels) stands at inside a drawn diagram's axes area `box` (frame pixels),
// whose left and right edges are `axes.x` and whose bottom and top edges are `axes.y`; null when it is outside the area.
export function readAxesNumbers(box, axes, x, y) {
  if (box.width <= 0 || box.height <= 0 || x < box.left || x > box.left + box.width || y < box.top || y > box.top + box.height) {
    return null;
  }
  return {x: axes.x[0] + (x - box.left) / box.width * (axes.x[1] - axes.x[0]),
          y: axes.y[1] - (y - box.top) / box.height * (axes.y[1] - axes.y[0])};
}

// Give me the point a tap at `x`, `y` (frame pixels) makes on the drawn diagram the page drew as the piece `piece`
// ("cell:<id>"): {x, y, axes} in the diagram's own numbers, or null when the page marked no axes area for it (a 3D
// diagram, a diagram with no axes) or the tap is outside that area.
export function findAxesPointAt(pageDocument, piece, x, y) {
  const group = [...pageDocument.querySelectorAll("[data-piece]")].find((element) => element.getAttribute("data-piece") === piece);
  const area = group && group.querySelector("[data-axes]");
  if (!area) {
    return null;
  }
  const bounds = area.getBoundingClientRect();
  const axes = JSON.parse(area.getAttribute("data-axes"));
  const numbers = readAxesNumbers({left: bounds.left, top: bounds.top, width: bounds.width, height: bounds.height}, axes, x, y);
  return numbers && {...numbers, axes};
}

// Give me the row of a matrix a point `x`, `y` lands in, as an arrow's end names it after the cell's id ("row 2", or
// "matrix 2 row 1" when the formula holds more than one matrix); `anchorList` holds each entry's {matrix, row, column, box}.
// A point between two rows counts for the nearer one; a point beside a matrix's numbers (on its bracket) gives "".
export function findMatrixRowAt(anchorList, x, y) {
  const matrixList = [...new Set(anchorList.map((anchor) => anchor.matrix))];
  for (const matrix of matrixList) {
    const entries = anchorList.filter((anchor) => anchor.matrix === matrix);
    const left = Math.min(...entries.map((anchor) => anchor.box.left)), right = Math.max(...entries.map((anchor) => anchor.box.right));
    const top = Math.min(...entries.map((anchor) => anchor.box.top)), bottom = Math.max(...entries.map((anchor) => anchor.box.bottom));
    if (x < left || x > right || y < top || y > bottom) {
      continue;
    }
    const middleOf = (anchor) => (anchor.box.top + anchor.box.bottom) / 2;
    const nearest = entries.reduce((best, anchor) => (Math.abs(middleOf(anchor) - y) < Math.abs(middleOf(best) - y) ? anchor : best));
    return matrixList.length > 1 ? `matrix ${matrix} row ${nearest.row}` : `row ${nearest.row}`;
  }
  return "";
}

// Give me the row of a matrix of the board's piece `piece` under the point `x`, `y` (the frame's pixels), as findMatrixRowAt
// names it; "" when the piece holds no matrix or the point is not on its numbers. The board page lays an empty box with
// `data-anchor` over each matrix entry.
export function findMatrixRowOfPiece(pageDocument, piece, x, y) {
  const group = [...pageDocument.querySelectorAll("[data-piece]")].find((element) => element.getAttribute("data-piece") === piece);
  const anchorList = group ? [...group.querySelectorAll("[data-anchor]")].map((element) => {
    const bounds = element.getBoundingClientRect();
    return {...JSON.parse(element.getAttribute("data-anchor")), box: {left: bounds.left, top: bounds.top, right: bounds.right, bottom: bounds.bottom}};
  }) : [];
  return findMatrixRowAt(anchorList, x, y);
}

// Give me the box of the form under `root` that a request names: `request.label` is a box's name ("What the voice says in animation 2"); `request.textList`
// are texts drawn on the stage, and the box is the one that holds the longest of them. Give null when no box fits, and when several hold
// that text: the first of them would be a guess.
export function findFormBox(root, request) {
  if (request.label) {
    return root.querySelector(`[aria-label="${CSS.escape(request.label)}"]`);
  }
  if (request.field) {                      // an item of a tool's data a tap picked ("nodes.2"): the box of its text, else its first box
    const textSlot = request.textField ? root.querySelector(`[data-field-path="${CSS.escape(request.textField)}"]`) : null;
    const itemSlot = root.querySelector(`[data-field-path="${CSS.escape(request.field)}"]`);
    const slot = textSlot || itemSlot;
    return slot ? slot.querySelector(BOX_SELECTOR) || slot.querySelector("select, button") : null;
  }
  if (request.item) {                       // the card of a thing of the scene ("cell:hallo"): the part it marks for the cursor, else its first box
    const card = root.querySelector(`[data-board-item="${CSS.escape(request.item)}"]`);
    return card ? card.querySelector("[data-pick-focus]") || card.querySelector(BOX_SELECTOR) || card.querySelector("select, button") : null;
  }
  const {boxList} = listBoxesOfText(root, request.textList || []);
  return boxList.length === 1 ? boxList[0] : null;
}

// Tint the item of the form a tap on the live view picked ("nodes.2"), and only that one; an empty field tints none.
export function markPickedItem(root, field) {
  for (const item of root.querySelectorAll(".list-item.is-picked-item")) {
    item.classList.remove("is-picked-item");
  }
  const picked = field ? root.querySelector(`.list-item[data-field-path="${CSS.escape(field)}"]`) : null;
  if (picked) {
    picked.classList.add("is-picked-item");
  }
}

// Is the box drawn on the screen, with a height, rather than inside a folded part?
export function isBoxShown(box) {
  return box.getClientRects().length > 0 && box.offsetHeight > 0;
}

// Open every folded part of the panel the box stands in (the panel's folding groups and a card's "More"), so it can be shown.
// Give true when one was opened: the box then has its height only once the part has unfolded.
export function openFoldsAround(box) {
  let isOpened = false;
  for (let item = box.closest(".mantine-Accordion-item"); item; item = item.parentElement && item.parentElement.closest(".mantine-Accordion-item")) {
    const control = item.querySelector(":scope > * > .mantine-Accordion-control, :scope > .mantine-Accordion-control");
    if (control && control.getAttribute("aria-expanded") === "false") {
      control.click();
      isOpened = true;
    }
  }
  for (let part = box.closest("details"); part; part = part.parentElement && part.parentElement.closest("details")) {
    isOpened = isOpened || !part.open;
    part.open = true;
  }
  return isOpened;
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
