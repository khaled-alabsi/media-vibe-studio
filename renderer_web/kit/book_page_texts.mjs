// The unseen words over a page of the book (`book_kit.mjs`): the same letters at the same place, so the page's checks read what a viewer reads and a
// click in the studio finds its line.
import {BOOK_FONTS} from "./book_kit.mjs";
import {isRightToLeft} from "./right_to_left.mjs";

const ASCENT_SHARE = 0.8;                                   // a capital's top, of the letters' size

// The Studio and the layout checks open many moments of a scene and need no soft shadows: they get a quick picture.
export const isQuickView = (timeline) => timeline.isLiveView === true || timeline.layoutOnly === true;

// Lays the lines of the page `pageId` over the picture; gives {place, setShown(isShown)}.
export function addPageTexts({kit, parent, book, pageId, field, textField}) {
  const place = book.placePage(pageId), block = document.createElement("div"), drawnWidthList = [];
  Object.assign(block.style, {position: "absolute", left: "0", top: "0", visibility: "hidden"});
  place.rowList.forEach(({text, x, y, width, size}) => {
    const line = Object.assign(document.createElement("div"), {textContent: text});
    Object.assign(line.style, {position: "absolute", whiteSpace: "pre", color: "transparent", font: `500 ${size}px ${BOOK_FONTS}`, lineHeight: "1", direction: isRightToLeft(text) ? "rtl" : "ltr", left: `${x}px`, top: `${y - size * ASCENT_SHARE}px`,
                               width: "max-content", transformOrigin: "0 0"});
    block.append(line, " ");                                // the space keeps two lines' words apart where the block is read as one text
    drawnWidthList.push(width);
  });
  // A design draws its words in its own typeface, whose letters are narrower or wider than the copy's: each line of the copy takes the drawn line's width,
  // measured whenever it is shown, since the copy's typeface may come after the page was built.
  const fitLines = () => [...block.children].forEach((line, k) => { line.style.transform = `scaleX(${drawnWidthList[k] / (line.offsetWidth || drawnWidthList[k])})`; });
  parent.appendChild(block);
  if (place.rowList.length) {
    kit.registerText(pageId, block);
  }

  // a page that is not on the screen is not found by a click either
  return {place, setShown(isShown) {
    block.style.visibility = isShown ? "visible" : "hidden";
    if (isShown) {
      fitLines();
    }
    [...block.children].forEach((line) => kit.markField(line, isShown ? field : null, textField));
  }};
}
