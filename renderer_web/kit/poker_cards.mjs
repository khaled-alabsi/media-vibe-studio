// The poker table's cards: paper with a linen grain and worn corners, printed with an engraving, a car seen from above, a real photo or words.
import * as THREE from "three";
import { CARD, clamp, makeRandom, smooth } from "./poker_plan.mjs";

export const PRINT = { width: 1100, height: Math.round(1100 * CARD.height / CARD.width), rim: 34 };     // a printed card in pixels; the rim is the paper round a photo
export const INK = "#1d1a1c", RED = "#8e1f1b", PAPER = "#efe6d2";
export const LETTERS = "Playfair Display";
const COURT = { left: 168, top: 96 };                                                                   // where a court card's double frame begins
const HALF = { width: PRINT.width - 2 * COURT.left, height: Math.round(PRINT.height / 2 - COURT.top) };  // one of its two pictures

export function makeCanvas(width, height) {
  const canvas = Object.assign(document.createElement("canvas"), { width, height });
  return [canvas, canvas.getContext("2d", { willReadFrequently: true })];
}
export function toTexture(canvas) {
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 16; map.generateMipmaps = true; map.minFilter = THREE.LinearMipmapLinearFilter;
  return map;
}

// A picture becomes a copperplate engraving: lines that swell with the shade, bent by the form, crossed by a second and a third set in the dark.
function engrave(source, { ink, step = 6.4, bend = 9, contrast = 1.25 }) {
  const { width, height } = source, read = source.getContext("2d").getImageData(0, 0, width, height).data;
  const shade = new Float32Array(width * height), row = new Float32Array(width * height), calm = new Float32Array(width * height);
  for (let n = 0; n < shade.length; n += 1) shade[n] = (read[n * 4] * 0.3 + read[n * 4 + 1] * 0.59 + read[n * 4 + 2] * 0.11) / 255;
  // the darkest and the lightest parts of any picture come to the same black and white
  const sorted = Float32Array.from(shade).sort(), low = sorted[Math.floor(sorted.length * 0.03)], high = Math.max(low + 0.2, sorted[Math.floor(sorted.length * 0.97)]);
  for (let n = 0; n < shade.length; n += 1) shade[n] = clamp((shade[n] - low) / (high - low), 0, 1);
  // the calm form without its small detail: the mean of the pixels round each one, first along the rows, then down the columns
  const reach = 5;
  for (let y = 0; y < height; y += 1) for (let x = 0; x < width; x += 1) {
    let sum = 0, count = 0;
    for (let k = Math.max(0, x - reach); k <= Math.min(width - 1, x + reach); k += 2) { sum += shade[y * width + k]; count += 1; }
    row[y * width + x] = sum / count;
  }
  for (let y = 0; y < height; y += 1) for (let x = 0; x < width; x += 1) {
    let sum = 0, count = 0;
    for (let k = Math.max(0, y - reach); k <= Math.min(height - 1, y + reach); k += 2) { sum += row[k * width + x]; count += 1; }
    calm[y * width + x] = sum / count;
  }
  const [canvas, c] = makeCanvas(width, height), out = c.createImageData(width, height);
  const line = (place, dark) => { const away = Math.abs(place - Math.floor(place) - 0.5) * 2; return smooth((dark - away) / (2 / step) + 0.5); };     // 1 is ink
  for (let y = 0; y < height; y += 1) for (let x = 0; x < width; x += 1) {
    const n = y * width + x, sharp = clamp(shade[n] + (shade[n] - calm[n]) * 1.1, 0, 1), dark = clamp((0.5 - sharp) * contrast + 0.5, 0, 1), form = calm[n] * bend;
    const first = line((x * 0.34 + y * 0.94 + form * 1.6) / step, dark * 1.12 - 0.06);
    const second = dark > 0.42 ? line((x * 0.94 - y * 0.34 + form) / step, (dark - 0.42) * 1.35) : 0;
    const third = dark > 0.7 ? line((x * 0.71 + y * 0.71) / step, (dark - 0.7) * 2.2) : 0;
    out.data.set([...ink, 255 * Math.max(first, second, third)], n * 4);
  }
  c.putImageData(out, 0, 0);
  return canvas;
}

function layPaper(c, width, height, seed) {
  c.fillStyle = PAPER; c.fillRect(0, 0, width, height);
  const random = makeRandom(seed);
  for (let n = 0; n < 420; n += 1) {     // years of hands: brown at the edges, faint stains
    const edge = random() < 0.75, side = random() < 0.5;
    const x = edge && side ? (random() < 0.5 ? 0 : width) + (random() - 0.5) * 70 : random() * width;
    const y = edge && !side ? (random() < 0.5 ? 0 : height) + (random() - 0.5) * 70 : random() * height;
    const size = 12 + 70 * random(), spot = c.createRadialGradient(x, y, 0, x, y, size);
    spot.addColorStop(0, `rgba(122, 84, 40, ${edge ? 0.09 : 0.025})`); spot.addColorStop(1, "rgba(122, 84, 40, 0)");
    c.fillStyle = spot; c.fillRect(x - size, y - size, size * 2, size * 2);
  }
}
function drawPip(c, kind, x, y, size, colour) {
  c.save(); c.translate(x, y); c.scale(size / 100, size / 100); c.fillStyle = colour; c.beginPath();
  if (kind === "diamond") { c.moveTo(0, -56); c.quadraticCurveTo(18, -22, 42, 0); c.quadraticCurveTo(18, 22, 0, 56); c.quadraticCurveTo(-18, 22, -42, 0); c.quadraticCurveTo(-18, -22, 0, -56); }
  if (kind === "heart") { c.moveTo(0, 52); c.bezierCurveTo(-16, 22, -50, 4, -50, -22); c.bezierCurveTo(-50, -54, -10, -58, 0, -28); c.bezierCurveTo(10, -58, 50, -54, 50, -22); c.bezierCurveTo(50, 4, 16, 22, 0, 52); }
  if (kind === "spade") { c.moveTo(0, -56); c.bezierCurveTo(14, -26, 50, -8, 50, 18); c.bezierCurveTo(50, 44, 16, 46, 5, 24); c.quadraticCurveTo(7, 46, 22, 56); c.lineTo(-22, 56); c.quadraticCurveTo(-7, 46, -5, 24); c.bezierCurveTo(-16, 46, -50, 44, -50, 18); c.bezierCurveTo(-50, -8, -14, -26, 0, -56); }
  if (kind === "club") { for (const [px, py] of [[0, -28], [-26, 8], [26, 8]]) { c.moveTo(px + 25, py); c.arc(px, py, 25, 0, 7); } c.moveTo(-5, 0); c.quadraticCurveTo(-4, 44, -20, 56); c.lineTo(20, 56); c.quadraticCurveTo(4, 44, 5, 0); }
  c.fill(); c.restore();
}
const isRed = (suit) => suit === "heart" || suit === "diamond";
function drawCorners(c, { sign, suit }) {
  const colour = isRed(suit) ? RED : INK;
  for (const turned of [false, true]) {
    c.save();
    if (turned) { c.translate(PRINT.width, PRINT.height); c.rotate(Math.PI); }
    c.fillStyle = colour; c.textAlign = "center"; c.textBaseline = "alphabetic"; c.font = `700 ${sign.length > 1 ? 96 : 118}px "${LETTERS}"`;
    c.fillText(sign, 92, 142); drawPip(c, suit, 92, 208, 78, colour);
    c.restore();
  }
}

// A court card: one engraving of the picture's middle, seen from both ends.
export function printCourt(picture, { sign, suit, seed }) {
  const [canvas, c] = makeCanvas(PRINT.width, PRINT.height), colour = isRed(suit) ? RED : INK, { width } = HALF, height = HALF.height * 2;
  layPaper(c, PRINT.width, PRINT.height, seed);
  const [plate, p] = makeCanvas(width, HALF.height), scale = Math.max(width / picture.naturalWidth, HALF.height / picture.naturalHeight);
  p.fillStyle = "#fff"; p.fillRect(0, 0, width, HALF.height);
  p.drawImage(picture, (width - picture.naturalWidth * scale) / 2, (HALF.height - picture.naturalHeight * scale) / 2, picture.naturalWidth * scale, picture.naturalHeight * scale);
  const print = engrave(plate, { ink: isRed(suit) ? [128, 28, 24] : [29, 26, 28] });
  c.drawImage(print, COURT.left, COURT.top);
  c.save(); c.translate(PRINT.width, PRINT.height); c.rotate(Math.PI); c.drawImage(print, COURT.left, COURT.top); c.restore();
  c.fillStyle = PAPER; c.fillRect(COURT.left, PRINT.height / 2 - 9, width, 18);
  c.fillStyle = colour; for (const y of [-9, 6]) c.fillRect(COURT.left, PRINT.height / 2 + y, width, 3);
  c.strokeStyle = colour; c.lineWidth = 5; c.strokeRect(COURT.left - 8, COURT.top - 8, width + 16, height + 16);
  c.lineWidth = 2; c.strokeRect(COURT.left - 18, COURT.top - 18, width + 36, height + 36);
  drawCorners(c, { sign, suit });
  return canvas;
}

// A number card: its pips in the places every pack has them.
const PIP_ROWS = { 2: [[0, 0], [0, 1]], 3: [[0, 0], [0, 0.5], [0, 1]], 4: [[-1, 0], [1, 0], [-1, 1], [1, 1]], 5: [[-1, 0], [1, 0], [0, 0.5], [-1, 1], [1, 1]], 6: [[-1, 0], [1, 0], [-1, 0.5], [1, 0.5], [-1, 1], [1, 1]],
  7: [[-1, 0], [1, 0], [0, 0.25], [-1, 0.5], [1, 0.5], [-1, 1], [1, 1]], 8: [[-1, 0], [1, 0], [0, 0.25], [-1, 0.5], [1, 0.5], [0, 0.75], [-1, 1], [1, 1]], 9: [[-1, 0], [1, 0], [-1, 0.33], [1, 0.33], [0, 0.5], [-1, 0.67], [1, 0.67], [-1, 1], [1, 1]] };
export function printNumber({ sign, suit, seed }) {
  const [canvas, c] = makeCanvas(PRINT.width, PRINT.height), colour = isRed(suit) ? RED : INK;
  layPaper(c, PRINT.width, PRINT.height, seed);
  if (sign === "A") drawPip(c, suit, PRINT.width / 2, PRINT.height / 2, 520, colour);
  for (const [side, down] of PIP_ROWS[sign] ?? []) {
    c.save(); c.translate(PRINT.width / 2 + side * 210, 300 + down * (PRINT.height - 600)); if (down > 0.5) c.rotate(Math.PI);
    drawPip(c, suit, 0, 0, 200, colour); c.restore();
  }
  drawCorners(c, { sign, suit });
  return canvas;
}

// A car of the 1950s from above, shaded like a photo, then engraved. Every third one is open.
function drawCar(seed) {
  const [canvas, c] = makeCanvas(700, 1300), light = 0.55 + 0.4 * makeRandom(seed)(), isOpen = seed % 3 === 0;
  c.fillStyle = "#fff"; c.fillRect(0, 0, 700, 1300);
  const tone = (value) => { const grey = Math.round(clamp(value, 0, 1) * 255); return `rgb(${grey},${grey},${grey})`; };
  const across = (left, right, base, high = 0.35) => {
    const g = c.createLinearGradient(left, 0, right, 0);
    for (const [at, value] of [[0, base * 0.25], [0.12, base * 0.8], [0.34, base + high], [0.62, base], [0.9, base * 0.55], [1, base * 0.15]]) g.addColorStop(at, tone(value));
    return g;
  };
  const shape = (list, fill) => {
    c.beginPath(); c.moveTo(...list[0]);
    for (const one of list.slice(1)) { if (one.length === 2) c.lineTo(...one); else c.bezierCurveTo(...one); }
    c.closePath(); c.fillStyle = fill; c.fill();
  };
  c.filter = "blur(16px)"; shape([[150, 100], [610, 100], [630, 1230], [150, 1230]], tone(0.55)); c.filter = "none";
  for (const [x, y] of [[112, 270], [548, 270], [112, 930], [548, 930]]) { c.fillStyle = tone(0.08); c.beginPath(); c.roundRect(x, y, 42, 150, 16); c.fill(); }
  // the body with its round front wings and its tail fins, the bonnet with its ridge, the windscreen
  shape([[170, 90], [230, 52, 470, 52, 530, 90], [574, 120, 580, 260, 572, 420], [566, 620, 566, 760, 574, 900], [584, 1050, 588, 1160, 566, 1250], [540, 1262], [520, 1225, 180, 1225, 160, 1262], [134, 1250], [112, 1160, 116, 1050, 126, 900], [134, 760, 134, 620, 128, 420], [120, 260, 126, 120, 170, 90]], across(120, 580, light));
  shape([[225, 100], [290, 76, 410, 76, 475, 100], [492, 240, 492, 340, 480, 440], [420, 408, 280, 408, 220, 440], [208, 340, 208, 240, 225, 100]], across(215, 485, light * 1.05, 0.5));
  shape([[340, 90], [360, 90], [356, 400], [344, 400]], tone(1));
  shape([[196, 470], [280, 420, 420, 420, 504, 470], [476, 560], [420, 532, 280, 532, 224, 560]], across(200, 500, 0.22, 0.6));
  if (isOpen) {     // the seats and the wheel
    shape([[212, 570], [488, 570], [492, 850], [208, 850]], tone(0.16));
    for (const y of [630, 745]) for (const x of [236, 362]) { c.fillStyle = across(x, x + 104, 0.6, 0.4); c.beginPath(); c.roundRect(x, y, 104, 84, 22); c.fill(); }
    c.strokeStyle = tone(0.9); c.lineWidth = 7; c.beginPath(); c.arc(288, 604, 30, 0, 7); c.stroke();
  } else {          // the roof and the rear window
    shape([[222, 566], [290, 542, 410, 542, 478, 566], [492, 650, 492, 760, 480, 846], [410, 872, 290, 872, 220, 846], [208, 760, 208, 650, 222, 566]], across(210, 490, light * 0.95, 0.55));
    shape([[218, 862], [290, 888, 410, 888, 482, 862], [504, 930], [420, 962, 280, 962, 196, 930]], across(200, 500, 0.2, 0.55));
  }
  shape([[206, 975], [290, 998, 410, 998, 494, 975], [500, 1200], [410, 1216, 290, 1216, 200, 1200]], across(205, 495, light, 0.45));
  for (const x of [140, 552]) shape([[x, 960], [x + 12, 960], [x + 14, 1250], [x - 4, 1250]], tone(1));
  c.fillStyle = across(130, 570, 0.75, 0.25); c.beginPath(); c.roundRect(150, 40, 400, 30, 14); c.fill(); c.beginPath(); c.roundRect(140, 1246, 420, 28, 13); c.fill();
  for (const x of [182, 518]) { c.fillStyle = tone(1); c.beginPath(); c.arc(x, 104, 26, 0, 7); c.fill(); c.strokeStyle = tone(0.1); c.lineWidth = 5; c.stroke(); }
  return canvas;
}
export function printCar({ sign, suit, seed }) {
  const [canvas, c] = makeCanvas(PRINT.width, PRINT.height), [plate, p] = makeCanvas(760, 1412);
  layPaper(c, PRINT.width, PRINT.height, seed + 20);
  p.fillStyle = "#fff"; p.fillRect(0, 0, 760, 1412); p.drawImage(drawCar(seed), 0, 0, 760, 1412);
  c.drawImage(engrave(plate, { ink: isRed(suit) ? [140, 26, 22] : [29, 26, 28], step: 7.4, contrast: 1.35 }), 170, 64);
  drawCorners(c, { sign, suit });
  return canvas;
}

// A real photo, whole and clean, in a thin rim of paper; `place` is the whole photo's box over the print inside the rim, in the card's pixels.
export function printPhoto(image, place) {
  const [canvas, c] = makeCanvas(PRINT.width, PRINT.height), { rim, width, height } = PRINT;
  layPaper(c, width, height, 77);
  c.save(); c.beginPath(); c.rect(rim, rim, width - 2 * rim, height - 2 * rim); c.clip();
  c.imageSmoothingQuality = "high"; c.drawImage(image, rim + place.left, rim + place.top, place.width, place.height);
  c.restore();
  c.strokeStyle = "rgba(60, 40, 20, .55)"; c.lineWidth = 2; c.strokeRect(rim, rim, width - 2 * rim, height - 2 * rim);
  return canvas;
}

// The pack's own back: woven rosettes as on a banknote.
export function printBack(colour) {
  const [canvas, c] = makeCanvas(PRINT.width, PRINT.height), { width, height } = PRINT;
  layPaper(c, width, height, 5);
  c.save(); c.beginPath(); c.roundRect(62, 62, width - 124, height - 124, 34); c.clip();
  c.fillStyle = colour; c.fillRect(0, 0, width, height); c.strokeStyle = PAPER; c.lineWidth = 2.6;
  for (const [x, y, size, leaf] of [[550, height / 2, 400, 16], [550, 210, 210, 10], [550, height - 210, 210, 10], [120, 420, 190, 8], [980, 420, 190, 8], [120, height - 420, 190, 8], [980, height - 420, 190, 8]])
    for (let ring = 0; ring < 13; ring += 1) {
      c.globalAlpha = 0.5 + 0.35 * (ring % 2); c.beginPath();
      for (let n = 0; n <= 420; n += 1) { const a = n / 420 * Math.PI * 2, r = size * (0.16 + ring * 0.064 + 0.07 * Math.sin(a * leaf + ring * 0.55)); c.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r); }
      c.stroke();
    }
  c.restore(); c.strokeStyle = colour; c.lineWidth = 5; c.beginPath(); c.roundRect(46, 46, width - 92, height - 92, 40); c.stroke();
  return canvas;
}

// linen: fine crossing threads pressed into the varnish
let linenMap = null;
function weaveLinen() {
  const [canvas, c] = makeCanvas(64, 64), data = c.createImageData(64, 64);
  for (let y = 0; y < 64; y += 1) for (let x = 0; x < 64; x += 1) data.data.set([128 + 30 * Math.cos(x / 64 * Math.PI * 16), 128 + 30 * Math.cos(y / 64 * Math.PI * 16), 245, 255], (y * 64 + x) * 4);
  c.putImageData(data, 0, 0);
  const map = new THREE.CanvasTexture(canvas);
  map.wrapS = map.wrapT = THREE.RepeatWrapping; map.repeat.set(17, 24); map.anisotropy = 16;
  return map;
}
const cornerMaps = new Map();
function cutCorners(width, height) {     // round corners, a little worn
  const key = `${width}:${height}`;
  if (!cornerMaps.has(key)) {
    const [canvas, c] = makeCanvas(512, Math.round(512 * height / width));
    c.fillStyle = "#000"; c.fillRect(0, 0, 512, canvas.height); c.fillStyle = "#fff"; c.beginPath(); c.roundRect(1, 1, 510, canvas.height - 2, 26 * CARD.width / width); c.fill();
    cornerMaps.set(key, Object.assign(new THREE.CanvasTexture(canvas), { anisotropy: 16 }));
  }
  return cornerMaps.get(key);
}
// A bent card with a front and a back. It stands upright at the group's middle, its front towards +z.
export function makeCard(front, back, { width = CARD.width, height = CARD.height, curl = 0.012 } = {}) {
  const card = new THREE.Group();
  linenMap ??= weaveLinen();
  for (const side of [1, -1]) {
    const geometry = new THREE.PlaneGeometry(width, height, 24, 32), place = geometry.attributes.position;
    for (let n = 0; n < place.count; n += 1) {
      const x = place.getX(n) / width * 2, y = place.getY(n) / height * 2;
      place.setZ(n, side * curl * (x * x * 0.8 + y * y * 0.6 + 0.4 * side * x * y) + 0.0016);
    }
    geometry.computeVertexNormals();
    const mesh = new THREE.Mesh(geometry, new THREE.MeshPhysicalMaterial({ map: side > 0 ? front : back, alphaMap: cutCorners(width, height), alphaTest: 0.5, normalMap: linenMap, normalScale: new THREE.Vector2(0.16, 0.16), roughness: 0.52, clearcoat: 0.25, clearcoatRoughness: 0.42, envMapIntensity: 0.55 }));
    if (side < 0) mesh.rotation.y = Math.PI;
    mesh.castShadow = mesh.receiveShadow = true;
    card.add(mesh);
  }
  card.userData = { width, height };
  return card;
}
