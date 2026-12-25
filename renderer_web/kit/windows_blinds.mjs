// What the viewer sees on the blinds of the lit windows look: the lamp's light behind the cloth, a photo printed on it, a thing's shadow, words.
// Everything is painted in the blind's points (`BLIND`).
import { makeCanvas } from "./poker_cards.mjs";
import { makeRandom } from "./poker_plan.mjs";
import { BLIND } from "./windows_plan.mjs";

export const LETTERS = "Playfair Display";
export const SASH = { left: 90, right: 950, top: 70, bottom: 765 };     // the upper pane: a face in it is crossed by no wood
const LEDGE = 1500;                                                    // the window's inner ledge, on which the things stand
const FADE = 46;                                                       // the soft edge of a printed photo
const SHADE = "#160a04", INK = "#2a1508";
const { wide, high } = BLIND;

// The light of a lamp behind the cloth, brightest a little above the middle, with the weave's threads; `draw` paints on the cloth first.
export function paintBlind(draw) {
  const [canvas, c] = makeCanvas(wide, high), random = makeRandom(5);
  const lamp = c.createRadialGradient(wide / 2, high * 0.42, 40, wide / 2, high * 0.46, high * 0.72);
  lamp.addColorStop(0, "#ffdd9c"); lamp.addColorStop(0.45, "#f5ad5a"); lamp.addColorStop(1, "#8a4a1c");
  c.fillStyle = lamp; c.fillRect(0, 0, wide, high);
  draw?.(c);
  c.globalCompositeOperation = "multiply"; c.lineWidth = 1.6;
  for (let x = 0; x < wide; x += 5) { c.strokeStyle = `rgba(110, 70, 34, ${0.06 + 0.12 * random()})`; c.beginPath(); c.moveTo(x, 0); c.lineTo(x + 3 * random(), high); c.stroke(); }
  for (let y = 0; y < high; y += 5) { c.strokeStyle = `rgba(110, 70, 34, ${0.05 + 0.12 * random()})`; c.beginPath(); c.moveTo(0, y); c.lineTo(wide, y + 3 * random()); c.stroke(); }
  c.globalCompositeOperation = "source-over";
  return canvas;
}

// Where a photo lies on the blind: as wide as `room`, moved up only as far as its faces need to stand in the upper pane. Gives its box and the
// faces' boxes in the blind's points; a photo whose face cannot stand there whole is refused.
export function placeOnBlind({ toolName, photoName, width, height, faceList, room = { left: 0, top: 0, width: wide } }) {
  const scale = room.width / width, tall = height * scale;
  const boxes = (top) => faceList.map((face) => ({ left: room.left + face.x * room.width, top: top + face.y * tall, right: room.left + (face.x + face.w) * room.width, bottom: top + (face.y + face.h) * tall }));
  const lowest = Math.max(0, ...boxes(room.top).map((face) => face.bottom)), top = room.top - Math.max(0, lowest - SASH.bottom), placed = boxes(top);
  if (top + tall < SASH.bottom + 100) throw new Error(`${toolName}: ${photoName} is ${width} x ${height}, too wide for a window's blind: cut it taller than wide, about 2 to 3`);
  const cut = placed.find((face) => face.left < SASH.left || face.right > SASH.right || face.top < Math.min(SASH.top, room.top + 50));
  if (cut) throw new Error(`${toolName}: a face on ${photoName} does not stand whole in the window's upper pane, so its wood would cross the face: cut the photo wider round the head, with the face in its upper half`);
  return { left: room.left, top, width: room.width, height: tall, faceList: placed };
}

// A photo printed on the cloth in grey, lit from behind; its edges fade out, and below the row `until` nothing of it is left.
export function printPhoto(image, place, { until = Infinity, lift = 1.5 } = {}) {
  return (c) => {
    const [layer, l] = makeCanvas(wide, high), [mask, m] = makeCanvas(wide, high), [white, w] = makeCanvas(wide, high), isAtTop = place.top < 10;
    const from = isAtTop ? -100 : place.top + FADE + 14, bottom = Math.min(place.top + place.height, until) - FADE;
    l.filter = `grayscale(1) brightness(${lift}) contrast(1.06)`; l.drawImage(image, place.left, place.top, place.width, place.height); l.filter = "none";
    m.filter = `blur(${FADE}px)`; m.fillStyle = "#fff"; m.fillRect(place.left + 34, from, place.width - 68, (bottom >= high - FADE ? high + 100 : bottom) - from);
    l.globalCompositeOperation = "destination-in"; l.drawImage(mask, 0, 0);
    w.fillStyle = "#fff"; w.fillRect(0, 0, wide, high); w.drawImage(layer, 0, 0);
    c.globalCompositeOperation = "multiply"; c.drawImage(white, 0, 0); c.globalCompositeOperation = "source-over";
  };
}

// The shadow a thing throws on the cloth: the picture's dark parts, standing on the ledge.
export function throwShadow(image) {
  const scale = Math.min(820 / image.naturalWidth, 900 / image.naturalHeight), width = Math.round(image.naturalWidth * scale), height = Math.round(image.naturalHeight * scale);
  const [shape, s] = makeCanvas(width, height);
  s.fillStyle = "#fff"; s.fillRect(0, 0, width, height); s.drawImage(image, 0, 0, width, height);
  const points = s.getImageData(0, 0, width, height), { data } = points;
  for (let n = 0; n < data.length; n += 4) {
    const light = (data[n] * 0.3 + data[n + 1] * 0.59 + data[n + 2] * 0.11) / 255;
    data[n] = 22; data[n + 1] = 10; data[n + 2] = 4; data[n + 3] = 255 * Math.min(1, Math.max(0, (0.68 - light) / 0.36));
  }
  s.putImageData(points, 0, 0);
  return (c) => {
    const [layer, l] = makeCanvas(wide, high);
    l.drawImage(shape, (wide - width) / 2, LEDGE - height); l.fillStyle = SHADE; l.fillRect(0, LEDGE, wide, high - LEDGE);
    c.globalAlpha = 0.35; c.filter = "blur(20px)"; c.drawImage(layer, 0, -8); c.globalAlpha = 0.9; c.filter = "blur(5px)"; c.drawImage(layer, 0, 0); c.globalAlpha = 1; c.filter = "none";
  };
}

const WORDS = { largest: 92, smallest: 58, room: 850, from: 925, until: 1485, line: 1.36 };     // the lower pane, off its wood
// The largest letters with which the words stand on the lower pane, and their lines: {size, lineList: [{text, width, row}]}, the row of each line's middle.
export function breakIntoLines(toolName, text) {
  const [, pen] = makeCanvas(8, 8), wordList = `“${text.trim()}”`.split(/\s+/);
  for (let size = WORDS.largest; size >= WORDS.smallest; size -= 2) {
    pen.font = `800 ${size}px "${LETTERS}"`;
    const lineList = [];
    for (const word of wordList) { const longer = lineList.length ? `${lineList.at(-1)} ${word}` : word; if (lineList.length && pen.measureText(longer).width <= WORDS.room) lineList[lineList.length - 1] = longer; else lineList.push(word); }
    const tall = lineList.length * size * WORDS.line, middle = (WORDS.from + WORDS.until) / 2;
    if (tall <= WORDS.until - WORDS.from && lineList.every((line) => pen.measureText(line).width <= WORDS.room)) {
      return { size, lineList: lineList.map((line, n) => ({ text: line, width: pen.measureText(line).width, row: middle + (n - (lineList.length - 1) / 2) * size * WORDS.line })) };
    }
  }
  throw new Error(`${toolName}: the ${wordList.length} words do not fit on the window's lower pane in letters a phone can show: shorten the quote`);
}
export function writeLine(c, { text, row }, size, ink) {
  c.globalAlpha = ink; c.fillStyle = INK; c.font = `800 ${size}px "${LETTERS}"`; c.textAlign = "center"; c.textBaseline = "middle";
  c.fillText(text, wide / 2, row); c.globalAlpha = 1;
}
