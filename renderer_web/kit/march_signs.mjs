// The two kinds of signs the march's templates carry: a photo printed on card, and words in block letters.
import {CARD_TONES, fitWords, printWords} from "./march_kit.mjs";

export const WALK_PX = 46;                     // how far the march goes past the wall in a second, in the frame's pixels
const BORDER = 30, WORD_ROOM = {side: 0.05, top: 0.12};

// The Studio and the layout checks open many moments of a scene and need no soft shadows: they get a quick picture.
export const isQuickView = (timeline) => timeline.isLiveView === true || timeline.layoutOnly === true;

// A photo with a white border; `footHeight` leaves white card under it for printed words. The photo's faces are kept whole.
export async function makePhotoSign({march, kit, data, src, aim, x, y, width, height, field, footHeight = 0, lathList}) {
  const inner = {width: width - 2 * BORDER, height: height - 2 * BORDER - footHeight};
  const picture = await PosterKit.makePhoto({kit, data, src, aim, ...inner, push: 0, printPhoto: () => {}});
  const drawPhoto = (pen, greyShare = 0) => {
    pen.save();
    pen.beginPath();
    pen.rect(BORDER, BORDER, inner.width, inner.height);
    pen.clip();
    pen.translate(BORDER, BORDER);
    pen.filter = greyShare > 0 ? `grayscale(${greyShare})` : "none";
    picture.draw(pen, 0);
    pen.restore();
  };
  const sign = march.addSign({widthPx: width, heightPx: height, lathList, paint: (pen) => drawPhoto(pen)});

  return {
    sign, pose: {x, y}, drawPhoto,
    mark: (one) => one.markField(document.getElementById("picture"), field || "src", field ? `${field}.src` : "src"),
    listFaceBoxes: (at = {x, y}) => picture.listFaceBoxes(0).map((box) => ({left: at.x - width / 2 + BORDER + box.left, right: at.x - width / 2 + BORDER + box.right,
                                                                            top: at.y - height / 2 + BORDER + box.top, bottom: at.y - height / 2 + BORDER + box.bottom})),
    // the foot of the card, in its own pixels
    foot: {left: BORDER, top: height - footHeight - BORDER + 12, width: width - 2 * BORDER, height: footHeight + BORDER - 24},
  };
}

// The unseen words over a sign, read by the page's checks: `box` in the frame's pixels.
export function addTexts({kit, id, text, field, box, mostRows, mostSize}) {
  const {size, rowList} = fitWords(text, {...box, mostRows, mostSize}), element = Object.assign(document.createElement("div"), {className: "march-words", textContent: rowList.join("\n")});
  const high = rowList.length * size * 1.02;
  document.getElementById("texts").append(element);
  Object.assign(element.style, {fontSize: `${size}px`});
  Object.assign(element.style, {left: `${box.left + (box.width - element.offsetWidth) / 2}px`, top: `${box.top + (box.height - high) / 2}px`});
  kit.registerText(id, element);
  kit.markField(element, field, field);

  return (isShown) => { element.style.visibility = isShown ? "visible" : "hidden"; };
}

// A sign further off (`z` below 0) keeps its place and size of the frame: it is made larger and moved out from the frame's middle.
export const setBack = ({march, x, y, z}) => { const size = 1 - z / march.far; return {size, x: 540 + (x - 540) * size, y: 960 + (y - 960) * size}; };
export function makeWordSign({march, kit, id, text, field, x, y, z = 0, turn = 0, width, height, tone = "white", mostRows = 1, lathList = [0]}) {
  const back = z < 0 ? setBack({march, x, y, z}) : {size: 1, x, y}, grow = (px) => Math.round(px * back.size);
  const room = {left: WORD_ROOM.side * width, top: WORD_ROOM.top * height, width: width * (1 - 2 * WORD_ROOM.side), height: height * (1 - 2 * WORD_ROOM.top)};
  const print = {left: room.left * back.size, top: room.top * back.size, width: room.width * back.size, height: room.height * back.size};
  const sign = march.addSign({widthPx: grow(width), heightPx: grow(height), tone, lathList: lathList.map(grow), bend: 0.018, paint: (pen) => printWords(pen, {text, box: print, ink: CARD_TONES[tone].ink, mostRows})});
  const setShown = addTexts({kit, id, text, field, mostRows, box: {left: x - width / 2 + room.left, top: y - height / 2 + room.top, width: room.width, height: room.height}});

  return {sign, pose: {x: back.x, y: back.y, z, turn}, setShown};
}
