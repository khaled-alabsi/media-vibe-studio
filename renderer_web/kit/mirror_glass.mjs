// What stands in the glass of the dressing room mirror (`mirror_kit.mjs`): a photo or only the bright room, the years on the silver, and words
// that are written on the glass with a stick of red greasepaint.
import {loadImage, makeCanvas, noise, placePhoto, share, toTexture} from "./daylight_room.mjs";
import * as THREE from "three";

export const GLASS = {wide: 2.1, high: 2.95}, RED = "#8a0010", HAND = "Caveat Brush";
const PIXELS = 520, LEAST_PHOTO_PIXELS = 0.35;                                      // the glass's pixels for one of the room; photo pixels per pixel of the glass
const WORDS_PHOTO_PART = 0.6, LETTERS = {most: 122, least: 88, step: 6}, LINE_STEP = 0.98, SIDE = 95, WORDS_END = 90;   // the photo over the words; the words' place under it

// The silver of the glass where no photo stands: the bright room, far out of focus.
function paintSilver(pen, wide, high) {
  const across = pen.createLinearGradient(0, 0, wide, high);
  [[0, "#e9e6dc"], [0.35, "#d4d3cb"], [0.62, "#f1eee4"], [1, "#c9c8c0"]].forEach(([at, colour]) => across.addColorStop(at, colour));
  pen.fillStyle = across;
  pen.fillRect(0, 0, wide, high);
}

// What the years did to the glass: the silver is gone in dark specks along the rim, and the cut edge of the thick glass catches the light.
function wearGlass(pen, wide, high, seed) {
  const rim = 66;
  pen.save();
  pen.lineJoin = "round";
  [["rgba(255,255,255,0.16)", rim, rim / 2], ["rgba(255,255,255,0.75)", 3, rim], ["rgba(30,34,36,0.35)", 3, rim + 4]].forEach(([ink, thick, inset]) => {
    pen.strokeStyle = ink;
    pen.lineWidth = thick;
    pen.beginPath();
    pen.roundRect(inset, inset, wide - 2 * inset, high - 2 * inset, 84);
    pen.stroke();
  });
  for (let k = 0; k < 520; k += 1) {
    const side = Math.floor(noise(seed + k * 1.3) * 4), along = noise(seed + k * 2.7), near = noise(seed + k * 4.1) ** 3 * 150, size = 1 + 7 * noise(seed + k * 5.9) ** 4 * (1.3 - near / 150);
    const [x, y] = [[along * wide, near], [along * wide, high - near], [near, along * high], [wide - near, along * high]][side];
    pen.fillStyle = `rgba(38,30,22,${0.25 + 0.5 * noise(seed + k * 7.7)})`;
    pen.beginPath();
    pen.ellipse(x, y, size, size * (0.6 + 0.7 * noise(k)), k, 0, 7);
    pen.fill();
  }
  pen.restore();
}

// The bright streaks of the window in the glass: they wander as the mirror and the viewer move.
export function paintStreaks() {
  const canvas = makeCanvas(512, 1024), pen = canvas.getContext("2d");
  pen.fillStyle = "#000";
  pen.fillRect(0, 0, 512, 1024);
  pen.filter = "blur(14px)";
  [[260, 120, 0.5], [430, 36, 0.38], [700, 60, 0.3]].forEach(([at, thick, light]) => {
    pen.strokeStyle = `rgba(235,242,255,${light})`;
    pen.lineWidth = thick;
    pen.beginPath();
    pen.moveTo(-60, at + 260);
    pen.lineTo(572, at - 160);
    pen.stroke();
  });
  const texture = toTexture(canvas, true);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;

  return texture;
}

// The photo fills the glass, or its upper part and runs out into the silver over the words.
async function paintPhoto(pen, {src, faceList}, {wide, high, partHigh}) {
  const image = await loadImage(src), layer = makeCanvas(wide, high), layerPen = layer.getContext("2d");
  layerPen.imageSmoothingQuality = "high";
  layerPen.drawImage(image, ...placePhoto({image, faceList, src}, {width: wide, height: partHigh}, {leastPixels: LEAST_PHOTO_PIXELS, place: "in the mirror"}), 0, 0, wide, partHigh);
  if (partHigh < high) {
    const fade = layerPen.createLinearGradient(0, partHigh * 0.8, 0, partHigh);
    fade.addColorStop(0, "#000");
    fade.addColorStop(1, "rgba(0,0,0,0)");
    layerPen.globalCompositeOperation = "destination-in";
    layerPen.fillStyle = fade;
    layerPen.fillRect(0, 0, wide, high);
  }
  pen.drawImage(layer, 0, 0);
}

// The words in lines, in the largest letters that fit: [{text, row, x, y, width, size}] in the glass's pixels.
function layWords(pen, textList, {top, bottom, wide}) {
  for (let size = LETTERS.most; size >= LETTERS.least; size -= LETTERS.step) {
    pen.font = `${size}px "${HAND}"`;
    const rowList = [{list: [], width: 0}];
    textList.forEach((text) => {
      const width = pen.measureText(text).width, gap = size * 0.24;
      let row = rowList.at(-1);
      if (row.list.length && row.width + gap + width > wide - 2 * SIDE) {
        row = {list: [], width: 0};
        rowList.push(row);
      }
      const x = row.list.length ? row.width + gap : 0;
      row.list.push({text, width, x});
      row.width = x + width;
    });
    const last = top + size * (0.34 + LINE_STEP * (rowList.length - 1));
    if (last <= bottom) {
      return rowList.flatMap((row, k) => row.list.map((word) => ({...word, row: k, size, x: (wide - row.width) / 2 + word.x, y: top + size * (0.34 + LINE_STEP * k) + (noise(k + 3) - 0.5) * 8})));
    }
  }
  throw new Error("mirror_quote: the words are too long for the glass under the photo: cut the quotation to its strongest sentence");
}

// One side of the mirror. spec: {src?, faceList?, textList?, momentList?: [{from, to}] of each word}. Gives {texture, wordList, write(second)};
// `write` draws the words as far as they are written and gives the stick's tip on the glass ({x, y} in the room's measure), or null.
export async function makeSide({src, faceList = [], textList = [], momentList = []}, seed) {
  const wide = Math.round(GLASS.wide * PIXELS), high = Math.round(GLASS.high * PIXELS), still = makeCanvas(wide, high), pen = still.getContext("2d");
  const partHigh = Math.round(textList.length ? high * WORDS_PHOTO_PART : high);
  paintSilver(pen, wide, high);
  if (src) {
    await paintPhoto(pen, {src, faceList}, {wide, high, partHigh});
  }
  wearGlass(pen, wide, high, seed);
  const wordList = textList.length ? layWords(pen, textList, {top: partHigh, bottom: high - WORDS_END, wide}) : [];
  const live = wordList.length ? makeCanvas(wide, high) : still, livePen = live.getContext("2d"), texture = toTexture(live, true);         // only a side with words is drawn anew
  const partOf = (k, second) => share(second, momentList[k].from, Math.max(momentList[k].to, momentList[k].from + 0.05));
  let key = "";

  return {texture, wordList: wordList.map((word) => ({...word, left: (word.x / wide - 0.5) * GLASS.wide, base: (0.5 - word.y / high) * GLASS.high, roomWidth: word.width / wide * GLASS.wide})), write(second) {
    if (!wordList.length) {
      return null;
    }
    const partList = wordList.map((_, k) => partOf(k, second)), now = partList.map((one) => one.toFixed(3)).join();
    if (now !== key) {
      key = now;
      livePen.drawImage(still, 0, 0);
      wordList.forEach((word, k) => {
        if (partList[k] <= 0) {
          return;
        }
        livePen.save();
        livePen.font = `${word.size}px "${HAND}"`;
        livePen.beginPath();
        livePen.rect(word.x - 6, word.y - word.size, (word.width + 20) * partList[k], word.size * 1.5);
        livePen.clip();
        livePen.fillStyle = "rgba(90,20,24,0.20)";                                  // the writing's own reflection, behind the glass
        livePen.filter = "blur(2px)";
        livePen.fillText(word.text, word.x + 7, word.y + 8);
        livePen.filter = "none";
        livePen.fillStyle = RED;
        livePen.fillText(word.text, word.x, word.y);
        livePen.restore();
      });
      texture.needsUpdate = true;
    }
    const k = partList.findIndex((part) => part > 0 && part < 1);
    if (k < 0) {
      return null;
    }
    const {x, y, width, size} = wordList[k];

    return {x: ((x + width * partList[k]) / wide - 0.5) * GLASS.wide, y: (0.5 - (y - size * 0.28 + Math.sin(second * 21) * size * 0.2) / high) * GLASS.high};
  }};
}
