// What is painted on the papers of the letters look (`letter_kit.mjs`): old paper, a stamp with its postmark, a photo print with its white rim, a
// portrait on the head of a letter, and words that come up on a sheet one by one.
import {clamp, ease, inPrint, loadImage, makeCanvas, noise, placePhoto, share, toTexture} from "./daylight_room.mjs";

export const PIXELS = 900, FONT = "Libre Caslon Text", TYPE = "Courier New";         // a paper's pixels for one of the desk; the letters of a letter and of a telegram
export const PRINT = {wide: 1.18, high: 1.56, rim: 0.05}, LETTER = {wide: 1.42, high: 2.0}, WIRE = {wide: 1.56, high: 1.12};
const INK = "#2c2520", LEAST_PHOTO_PIXELS = 0.35, PORTRAIT = {wide: 0.74, top: 0.045, shape: 1}, SIDE_SHARE = 0.1, COME_UP_SECONDS = 0.4;
// Where words stand on a sheet, as shares of its height, and in which letters: from the largest that fit down to the least.
export const LETTER_WORDS = {top: 0.3, bottom: 0.9, most: 104, least: 66, gap: 1.42, font: `"${FONT}"`, weight: "normal"};
export const HEADED_WORDS = {top: 0.645, bottom: 0.945, most: 88, least: 62, gap: 1.34, font: `"${FONT}"`, weight: "normal"};
export const WIRE_WORDS = {top: 0.36, bottom: 0.92, most: 74, least: 56, gap: 1.42, font: `"${TYPE}", monospace`, weight: "bold"};

// Old paper: its tone, faint fibres, a darker rim and a few spots.
export function paintPaper({wide, high}, tone, seed) {
  const canvas = makeCanvas(Math.round(wide * PIXELS), Math.round(high * PIXELS)), pen = canvas.getContext("2d");
  pen.fillStyle = tone;
  pen.fillRect(0, 0, canvas.width, canvas.height);
  for (let k = 0; k < 9000; k += 1) {
    const light = noise(k * 3.3);
    pen.fillStyle = light > 0.5 ? "rgba(255,252,240,0.07)" : "rgba(92,66,34,0.06)";
    pen.fillRect(noise(seed + k) * canvas.width, noise(seed + k * 1.7) * canvas.height, 2 + 9 * light, 1.4);
  }
  pen.save();
  pen.filter = "blur(26px)";
  pen.strokeStyle = "rgba(120,86,44,0.42)";
  pen.lineWidth = 34;
  pen.strokeRect(0, 0, canvas.width, canvas.height);
  pen.fillStyle = "rgba(140,100,52,0.12)";
  for (let k = 0; k < 7; k += 1) {
    pen.beginPath();
    pen.ellipse(noise(seed * 3 + k) * canvas.width, noise(seed * 5 + k) * canvas.height, 40 + 130 * noise(seed + k * 9), 30 + 60 * noise(k), k, 0, 7);
    pen.fill();
  }
  pen.restore();

  return {canvas, pen};
}

// A stamp of one penny in the corner of an envelope, and the postmark half over it.
export function paintStamp({canvas, pen}, tone) {
  const x = canvas.width - 130, y = 140, paper = "#f3ead6";
  pen.save();
  pen.translate(x, y);
  pen.rotate(0.03);
  pen.fillStyle = paper;
  pen.fillRect(-72, -88, 144, 176);
  pen.fillStyle = tone;
  pen.fillRect(-60, -76, 120, 152);
  pen.strokeStyle = paper;
  pen.lineWidth = 4;
  pen.beginPath();
  pen.ellipse(0, -8, 40, 50, 0, 0, 7);
  pen.stroke();
  Object.assign(pen, {fillStyle: paper, font: `30px "${FONT}"`, textAlign: "center"});
  pen.fillText("1d", 0, 66);
  pen.restore();
  pen.save();
  pen.translate(x - 104, y + 34);
  pen.rotate(-0.2);
  pen.strokeStyle = "rgba(36,32,34,0.62)";
  pen.lineWidth = 5;
  [66, 46].forEach((round) => { pen.beginPath(); pen.arc(0, 0, round, 0, 7); pen.stroke(); });
  for (let k = 0; k < 4; k += 1) {
    pen.beginPath();
    pen.moveTo(66, -30 + k * 20);
    pen.bezierCurveTo(100, -44 + k * 20, 130, -16 + k * 20, 210, -30 + k * 20);
    pen.stroke();
  }
  pen.restore();
}

// The head of a telegram form.
export function paintWireHead({canvas, pen}) {
  pen.save();
  Object.assign(pen, {fillStyle: "rgba(60,44,28,0.85)", strokeStyle: "rgba(60,44,28,0.6)", lineWidth: 3, font: `64px "${FONT}"`, textAlign: "center"});
  pen.fillText("TELEGRAM", canvas.width / 2, 130);
  [168, 180].forEach((down) => { pen.beginPath(); pen.moveTo(90, down); pen.lineTo(canvas.width - 90, down); pen.stroke(); });
  pen.restore();
}

// A photo as a paper print with a white rim, the first face whole.
export async function paintPrint({src, faceList}) {
  const canvas = makeCanvas(Math.round(PRINT.wide * PIXELS), Math.round(PRINT.high * PIXELS)), pen = canvas.getContext("2d"), rim = PRINT.rim * PIXELS;
  const box = {width: canvas.width - 2 * rim, height: canvas.height - 2 * rim}, image = await loadImage(src);
  pen.fillStyle = "#f3ecdc";
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.imageSmoothingQuality = "high";
  pen.drawImage(image, ...placePhoto({image, faceList, src}, box, {leastPixels: LEAST_PHOTO_PIXELS, place: "as a print on the desk"}), rim, rim, box.width, box.height);

  return canvas;
}

// The writer's portrait on the head of the letter: the ink lies on the paper and fades out at its sides, as on old letter paper.
export async function paintPortrait({canvas, pen}, {src, faceList}) {
  const wide = Math.round(canvas.width * PORTRAIT.wide), high = Math.round(wide * PORTRAIT.shape), print = makeCanvas(wide, high), ink = print.getContext("2d"), image = await loadImage(src);
  ink.imageSmoothingQuality = "high";
  ink.drawImage(image, ...placePhoto({image, faceList, src}, {width: wide, height: high}, {leastPixels: LEAST_PHOTO_PIXELS, place: "on the letter"}), 0, 0, wide, high);
  ink.globalCompositeOperation = "destination-in";
  ink.filter = "blur(26px)";
  ink.fillRect(52, 40, wide - 104, high - 92);
  pen.save();
  pen.filter = "grayscale(1)";
  pen.globalCompositeOperation = "multiply";
  pen.drawImage(print, Math.round((canvas.width - wide) / 2), Math.round(canvas.height * PORTRAIT.top));
  pen.restore();
}

// The words in centred lines, in the largest letters that fit: [{text, row, x, y, width, size}] in the sheet's pixels.
function layWords({canvas, pen}, textList, {top, bottom, most, least, gap, font, weight}, tool) {
  const room = canvas.width * (1 - 2 * SIDE_SHARE);
  for (let size = most; size >= least; size -= 2) {
    pen.font = `${weight} ${size}px ${font}`;
    const space = pen.measureText(" ").width, rowList = [{list: [], width: 0}];
    textList.map(inPrint).forEach((text) => {
      const width = pen.measureText(text).width;
      if (rowList.at(-1).list.length && rowList.at(-1).width + space + width > room) {
        rowList.push({list: [], width: 0});
      }
      const row = rowList.at(-1), x = row.list.length ? row.width + space : 0;
      row.list.push({text, x, width});
      row.width = x + width;
    });
    const isInside = rowList.every((row) => row.width <= room);
    if (isInside && canvas.height * top + (rowList.length - 1) * size * gap <= canvas.height * bottom) {
      return rowList.flatMap((row, k) => row.list.map((word) => ({...word, row: k, size, x: (canvas.width - row.width) / 2 + word.x, y: canvas.height * top + k * size * gap})));
    }
  }
  throw new Error(`${tool}: the words are too long for the paper they stand on: cut them to the strongest sentence`);
}

// Words on a sheet, each at its moment ([{from}] of each word): {texture, wordList, write(second)}.
export function makeWriting(paper, textList, momentList, look, tool) {
  const {canvas, pen} = paper, wordList = layWords(paper, textList, look, tool), still = makeCanvas(canvas.width, canvas.height), texture = toTexture(canvas, true);
  still.getContext("2d").drawImage(canvas, 0, 0);
  let key = "";

  return {texture, wordList, write(second) {
    const partList = wordList.map((_, k) => share(second, momentList[k].from, momentList[k].from + COME_UP_SECONDS)), now = partList.map((one) => one.toFixed(2)).join();
    if (now === key) {
      return;
    }
    key = now;
    pen.drawImage(still, 0, 0);
    wordList.forEach(({text, x, y, size}, k) => {
      if (partList[k] <= 0) {
        return;
      }
      pen.save();
      Object.assign(pen, {font: `${look.weight} ${size}px ${look.font}`, fillStyle: INK, globalAlpha: ease(clamp(partList[k])), filter: `blur(${(8 * (1 - partList[k]) + 0.4).toFixed(1)}px)`});
      pen.fillText(text, x, y);
      pen.restore();
    });
    texture.needsUpdate = true;
  }};
}
