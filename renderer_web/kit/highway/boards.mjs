// The billboards of the ride: timber, lamps, printed paper that is rolled on, metal letters, route shields and the drive-in screen.
import * as THREE from "three";
import { TTFLoader } from "three/addons/loaders/TTFLoader.js";
import { Font } from "three/addons/loaders/FontLoader.js";
import { TextGeometry } from "three/addons/geometries/TextGeometry.js";
import { loadSurface } from "./world.mjs";
import { BOARD, BOARDS, clamp, findBoardSpot, isEvening, mix, smooth } from "./ride.mjs";

export const PAPER = { width: 1540, height: 1880 };     // pixels of a board's print
export const SCREEN_PHOTO = 0.5;                        // the share of the drive-in's screen its photo keeps once the words stand under it
// where the parts before and over a board stand, in metres from its middle and from the ground (`ride.mjs`, `findFramePlace`)
export const LETTERS = { width: 6.1, height: 0.8, gap: 0.34 };
export const PLATE = { width: 3.5, height: 0.875, right: 1.2, up: 2.75, before: 0.16 };
export const SHIELD = { reach: 0.98, right: 1.68, up: 3.35, top: 11.5, before: 1.15 };
const RYE_FILE = new URL("../../../assets/downloaded/fonts/Rye-Regular.ttf", import.meta.url).href;
const steel = new THREE.MeshStandardMaterial({ color: "#6f6a66", metalness: 0.85, roughness: 0.45 });
const enamel = new THREE.MeshPhysicalMaterial({ color: "#f4ead2", roughness: 0.3, clearcoat: 0.8, clearcoatRoughness: 0.15, emissive: "#ffc98a", emissiveIntensity: 0 });
const redSide = new THREE.MeshPhysicalMaterial({ color: "#a3210f", roughness: 0.35, clearcoat: 0.7, emissive: "#7a1a08", emissiveIntensity: 0 });

const makeCanvas = (width, height) => { const canvas = document.createElement("canvas"); canvas.width = width; canvas.height = height; return canvas; };
function makeTexture(canvas) { const map = new THREE.CanvasTexture(canvas); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 16; return map; }
// the photo over the paper's whole width and `height` of it from the top; `findPlace` keeps its faces whole
function drawPhoto(context, { image, findPlace }, height) {
  const place = findPlace(height);
  context.save(); context.beginPath(); context.rect(0, 0, PAPER.width, height); context.clip();
  context.imageSmoothingQuality = "high";
  context.drawImage(image, place.left, place.top, place.width, place.height);
  context.restore();
}
// the relief of pasted paper: the edges of its strips and small creases
function makePaperRelief(strips) {
  const canvas = makeCanvas(770, 940), c = canvas.getContext("2d");
  c.fillStyle = "#808080"; c.fillRect(0, 0, 770, 940);
  for (let n = 1; n < strips; n += 1) { const x = 770 * n / strips, edge = c.createLinearGradient(x - 5, 0, x + 5, 0); edge.addColorStop(0, "rgba(255,255,255,.55)"); edge.addColorStop(0.5, "rgba(255,255,255,.55)"); edge.addColorStop(0.55, "rgba(40,40,40,.5)"); edge.addColorStop(1, "rgba(128,128,128,0)"); c.fillStyle = edge; c.fillRect(x - 5, 0, 10, 940); }
  for (let n = 0; n < 70; n += 1) { const v = (k) => { const s = Math.sin((n + k) * 77.7) * 9999; return s - Math.floor(s); }; c.strokeStyle = v(1) > 0.5 ? "rgba(255,255,255,.12)" : "rgba(0,0,0,.12)"; c.lineWidth = 1 + 3 * v(2); c.beginPath(); c.moveTo(770 * v(3), 940 * v(4)); c.lineTo(770 * v(3) + 60 * (v(5) - 0.5), 940 * v(4) + 160 * v(6)); c.stroke(); }
  return new THREE.CanvasTexture(canvas);
}
// a run of rust below a bolt or a staple: thin, darkest at its head, wandering a little
function drawRustRun(c, x, y, long, wide, strength, random) {
  for (let k = 0, at = x; k < long; k += 3) {
    at += (random(x + y + k) - 0.5) * 1.1;
    c.fillStyle = `rgba(126,62,24,${strength * (1 - k / long) ** 1.4})`;
    c.fillRect(at - wide * (1 - 0.6 * k / long) / 2, y + k, wide * (1 - 0.6 * k / long), 3);
  }
}
// an empty board before its print goes up: the photographed planks of its frame, bleached grey by the sun, with their nails
function makeBareBoard(wood) {
  const wide = 1540, tall = 1880, plank = 104, canvas = makeCanvas(wide, tall), c = canvas.getContext("2d");
  const random = (n) => { const s = Math.sin(n * 57.31) * 43758.5453; return s - Math.floor(s); };
  const rows = wood.height / 16;     // the photo holds sixteen planks
  for (let n = 0; n * plank < tall; n += 1) {
    const y = n * plank, row = Math.floor(random(n + 1) * 16), from = random(n + 2) * wood.width * 0.25;
    c.filter = `saturate(${0.12 + 0.2 * random(n + 3)}) brightness(${1.25 + 0.55 * random(n + 4)}) contrast(1.12)`;
    c.drawImage(wood, from, row * rows + 3, wood.width * 0.75, rows - 6, 0, y, wide, plank);
    c.filter = "none";
    c.fillStyle = "rgba(20,14,10,.9)"; c.fillRect(0, y, wide, 3 + 3 * random(n + 5));
    c.fillStyle = "rgba(240,232,215,.25)"; c.fillRect(0, y + 7, wide, 2);
    const joint = 200 + random(n + 6) * 1100;     // where two boards meet end to end
    c.fillStyle = "rgba(20,14,10,.75)"; c.fillRect(joint, y, 3, plank);
    for (const post of [28, joint - 20, joint + 22, 520, 1020, wide - 28]) {
      const x = post + 14 * (random(n * 7 + post) - 0.5), nail = y + 22 + 30 * random(n + x), second = nail + 30 + 16 * random(x);
      for (const at of random(n * 5 + post) > 0.4 ? [nail, second] : [nail + 16]) {
        if (random(x + n * 3 + at) > 0.55) drawRustRun(c, x, at, 30 + 90 * random(at), 7, 0.55, random);
        c.fillStyle = "#2b1a10"; c.beginPath(); c.arc(x, at, 5.5, 0, 7); c.fill();
        c.fillStyle = "rgba(205,190,165,.6)"; c.beginPath(); c.arc(x - 1.5, at - 1.5, 2, 0, 7); c.fill();
      }
    }
  }
  // small scraps of paper left at the staples
  for (let n = 0; n < 26; n += 1) {
    const x = 40 + random(n + 70) * (wide - 80), y = 40 + random(n + 71) * (tall - 80), size = 9 + 30 * random(n + 72) ** 2;
    c.fillStyle = `rgba(${222 - 30 * random(n + 73)},${212 - 30 * random(n + 73)},${188 - 30 * random(n + 73)},.92)`; c.beginPath();
    for (let k = 0; k < 9; k += 1) { const a = k / 9 * 6.283, r = size * (0.35 + 0.9 * random(n * 11 + k)); c.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.7); }
    c.fill();
    c.fillStyle = "#5b4638"; c.fillRect(x - 7, y - size * 0.25, 14, 3);
  }
  // the sun has bleached the upper part most, and blown dust lies along the foot
  const sun = c.createLinearGradient(0, 0, 0, tall); sun.addColorStop(0, "rgba(206,198,184,.2)"); sun.addColorStop(0.75, "rgba(206,198,184,.04)"); sun.addColorStop(1, "rgba(168,112,74,.45)");
  c.fillStyle = sun; c.fillRect(0, 0, wide, tall);
  return makeTexture(canvas);
}
// the drive-in's white steel wall after years in the desert: painted sheets, chalky, rust under the bolts, dust at the foot.
// Its narrow rim round the picture is what shows, so the sheets' joints and bolts lie there.
function makeWeathered() {
  const canvas = makeCanvas(1024, 1200), c = canvas.getContext("2d");
  const random = (n) => { const s = Math.sin(n * 91.37) * 43758.5453; return s - Math.floor(s); };
  c.fillStyle = "#d9d6cc"; c.fillRect(0, 0, 1024, 1200);
  for (let n = 0; n < 26000; n += 1) { c.fillStyle = random(n) > 0.5 ? "rgba(255,255,252,.16)" : "rgba(122,112,98,.09)"; c.fillRect(random(n + 1) * 1024, random(n + 2) * 1200, 1 + 2 * random(n + 3), 1 + 3 * random(n + 4)); }
  for (let n = 0; n < 220; n += 1) { c.fillStyle = `rgba(116,104,88,${0.015 + 0.03 * random(n + 5)})`; c.fillRect(random(n + 6) * 1024, random(n + 7) * 1200, 1 + 3 * random(n + 8), 60 + 320 * random(n + 9)); }
  for (const x of [8, 205, 410, 614, 819, 1016]) for (let y = 14; y < 1200; y += 148) {
    c.fillStyle = "rgba(92,84,74,.35)"; c.fillRect(x - 1, y - 14, 2, 148);
    if (random(x + y) > 0.25) drawRustRun(c, x, y + 4, 40 + 130 * random(x + y + 2), 8, 0.85, random);
    c.fillStyle = "#8d8376"; c.beginPath(); c.arc(x, y, 4.5, 0, 7); c.fill();
    c.fillStyle = "rgba(255,252,244,.7)"; c.beginPath(); c.arc(x - 1, y - 1.5, 2, 0, 7); c.fill();
  }
  for (let y = 162; y < 1200; y += 296) { c.fillStyle = "rgba(92,84,74,.4)"; c.fillRect(0, y, 1024, 2); }
  const dust = c.createLinearGradient(0, 1060, 0, 1200); dust.addColorStop(0, "rgba(164,108,70,0)"); dust.addColorStop(1, "rgba(164,108,70,.7)");
  c.fillStyle = dust; c.fillRect(0, 1060, 1024, 140);
  return makeTexture(canvas);
}
const box = (w, h, d, material, x, y, z) => { const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material); mesh.position.set(x, y, z); return mesh; };
// a beam whose wood runs along it
function beam(long, thick, deep, material, upright = false) {
  const geometry = new THREE.BoxGeometry(upright ? thick : long, upright ? long : thick, deep), { uv, position, normal } = geometry.attributes, shift = Math.abs(Math.sin(long * 91 + thick * 7 + deep));
  for (let n = 0; n < uv.count; n += 1) {
    const along = (upright ? position.getY(n) : position.getX(n)) / 2.4, across = ((upright ? position.getX(n) : position.getY(n)) + position.getZ(n) * (Math.abs(normal.getZ(n)) > 0.5 ? 0 : 1)) / 2.4;
    uv.setXY(n, along + shift, across + shift * 3);
  }
  const mesh = new THREE.Mesh(geometry, material);
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}
const place = (mesh, x, y, z) => { mesh.position.set(x, y, z); return mesh; };

function makeFrame(board, wood) {
  const { width, height, foot } = BOARD, group = new THREE.Group(), middle = foot + height / 2;
  if (board.kind === "screen") {
    const wall = new THREE.MeshStandardMaterial({ map: makeWeathered(), roughness: 0.85 });
    group.add(box(width + 0.7, height + 0.7, 0.35, wall, 0, middle, -0.24), box(width + 0.1, height + 0.1, 0.06, steel, 0, middle, -0.05));
    for (const x of [-3.6, -1.2, 1.2, 3.6]) { group.add(box(0.2, height + foot + 0.3, 0.2, steel, x, (height + foot) / 2, -0.75)); const brace = box(0.12, 9.6, 0.12, steel, x, 4.4, -2.4); brace.rotation.x = -0.36; group.add(brace); }
    for (let y = 0.8; y < 10; y += 2.2) group.add(box(7.4, 0.1, 0.1, steel, 0, y, -0.75));
  } else {
    for (const x of [-0.36, 0, 0.36]) group.add(place(beam(height + foot + 0.4, 0.3, 0.3, wood, true), x * width, (height + foot + 0.4) / 2 - 0.3, -0.42));
    for (let n = 0; n < 5; n += 1) group.add(place(beam(width + 0.2, 0.2, 0.12, wood), 0, foot + 0.6 + n * (height - 1.2) / 4, -0.2));
    const face = makeBareBoard(wood.map.image);
    group.add(box(width, height, 0.05, new THREE.MeshStandardMaterial({ map: face, bumpMap: face, bumpScale: 2, roughness: 0.92 }), 0, middle, -0.06));
    for (const y of [foot - 0.11, foot + height + 0.11]) group.add(place(beam(width + 0.44, 0.22, 0.2, wood), 0, y, 0));
    for (const x of [-width / 2 - 0.11, width / 2 + 0.11]) group.add(place(beam(height, 0.22, 0.2, wood, true), x, middle, 0));
    // the walkway under the print
    for (let n = 0; n < 3; n += 1) group.add(place(beam(width + 0.3, 0.05, 0.24, wood), 0, foot - 0.34, 0.24 + n * 0.27));
    for (const x of [-3, -1, 1, 3]) { const arm = box(0.07, 0.07, 1.1, steel, x, foot - 0.4, 0.35); group.add(arm); }
  }
  // lamps on bent arms over the upper edge
  const bulb = new THREE.MeshStandardMaterial({ color: "#fff3d6", emissive: "#ffc878", emissiveIntensity: 0 }), lampList = [];
  if (board.kind !== "screen") for (const x of board.caption || board.year?.isOnTop ? [-3.55, 3.55] : [-2.6, 0, 2.6]) {
    const arm = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([[0, -0.1, -0.1], [0, 0.55, 0.05], [0, 0.72, 0.55], [0, 0.52, 0.95]].map((one) => new THREE.Vector3(...one))), 24, 0.028, 10), steel);
    const shade = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.24, 0.24, 28, 1, true), new THREE.MeshPhysicalMaterial({ color: "#23483f", roughness: 0.35, clearcoat: 0.6, side: THREE.DoubleSide }));
    shade.position.set(0, 0.42, 1); shade.rotation.x = 0.5;
    const light = new THREE.Mesh(new THREE.SphereGeometry(0.08, 16, 12), bulb); light.position.set(0, 0.35, 0.97);
    const lamp = new THREE.Group(); lamp.add(arm, shade, light); for (const one of lamp.children) one.userData.lamp = true;lamp.position.set(x, foot + height + 0.2, 0); group.add(lamp);
    // the lamps light the timber and the ground; the print glows evenly by itself, so no lamp burns a patch into a face
    const glow = new THREE.SpotLight("#ffbf73", 0, 16, 1.1, 1, 1.5); glow.position.set(x, foot + height + 0.3, 1.5); glow.target.position.set(x, foot + height + 0.2, -0.2); group.add(glow, glow.target); lampList.push(glow);
  }
  // the lamps hang before the print: their shadows would lie on the photo as dark spots
  group.traverse((one) => { if (one.isMesh) { one.castShadow = !one.userData.lamp; one.receiveShadow = true; } });
  return { group, setLamps: (power) => { bulb.emissiveIntensity = 9 * power; for (const one of lampList) one.intensity = 9 * power; } };
}

function makePrint(board) {
  const canvas = makeCanvas(PAPER.width, PAPER.height), context = canvas.getContext("2d");
  drawPhoto(context, board, PAPER.height);
  const map = makeTexture(canvas);
  return new THREE.MeshStandardMaterial({ map, bumpMap: makePaperRelief(board.kind === "strips" ? 5 : 1), bumpScale: 1.2, roughness: 0.72, emissive: "#fffaf4", emissiveMap: map, emissiveIntensity: 0 });
}
// the back of a poster on its roll: off-white, creased, with the edges of its windings and marks of paste
function makeCreasedPaper() {
  const canvas = makeCanvas(512, 512), c = canvas.getContext("2d");
  const random = (n) => { const s = Math.sin(n * 33.77) * 43758.5453; return s - Math.floor(s); };
  c.fillStyle = "#e4dccb"; c.fillRect(0, 0, 512, 512);
  for (let n = 0; n < 170; n += 1) {     // creases, mostly along the roll's length (up the canvas)
    c.strokeStyle = random(n) > 0.5 ? "rgba(255,255,250,.55)" : "rgba(120,104,80,.3)"; c.lineWidth = 1 + 4 * random(n + 1) ** 3;
    const x = random(n + 2) * 512, y = random(n + 3) * 512;
    c.beginPath(); c.moveTo(x, y); c.lineTo(x + 26 * (random(n + 4) - 0.5), y + 40 + 120 * random(n + 5)); c.stroke();
  }
  for (let x = 20; x < 512; x += 64 + 20 * random(x)) { c.fillStyle = "rgba(96,80,58,.35)"; c.fillRect(x, 0, 2, 512); }
  for (let n = 0; n < 60; n += 1) { c.fillStyle = `rgba(150,120,72,${0.05 + 0.1 * random(n + 6)})`; c.beginPath(); c.ellipse(random(n + 7) * 512, random(n + 8) * 512, 4 + 30 * random(n + 9), 3 + 16 * random(n + 10), n, 0, 7); c.fill(); }
  return makeTexture(canvas);
}
// five strips, each unrolled downwards from a paper roll
function makeStrips(board) {
  const { width, height, foot } = BOARD, group = new THREE.Group(), print = makePrint(board), count = 5, stripList = [];
  const creased = makeCreasedPaper(), back = new THREE.MeshStandardMaterial({ map: creased, bumpMap: creased, bumpScale: 3, roughness: 0.85 });
  for (let n = 0; n < count; n += 1) {
    const wide = width / count, geometry = new THREE.PlaneGeometry(1, 1), uv = geometry.attributes.uv;
    const sheet = new THREE.Mesh(geometry, print), roll = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, wide * 0.995, 36), back);
    roll.rotation.z = Math.PI / 2;
    roll.castShadow = roll.receiveShadow = true;     // nothing throws a shadow onto the print
    group.add(sheet, roll);
    stripList.push((time) => {
      const share = smooth((time - board.at + 0.5 - n * 0.27) / 0.62), x = -width / 2 + (n + 0.5) * wide;
      sheet.visible = share > 0; roll.visible = share > 0 && share < 1;
      if (!share) return;
      sheet.scale.set(wide, height * share, 1); sheet.position.set(x, foot + height - height * share / 2, 0.012);
      for (let k = 0; k < 4; k += 1) uv.setXY(k, (n + (k % 2)) / count, k < 2 ? 1 : 1 - share);
      uv.needsUpdate = true;
      const radius = mix(0.26, 0.05, share); roll.scale.set(radius, 1, radius); roll.position.set(x, foot + height - height * share, 0.02 + radius);
    });
  }
  // once the paper is pasted the seams vanish
  return { group, print, move: (time) => { print.bumpScale = 1.2 * (1 - smooth((time - board.at - 1.4) / 0.8)); stripList.forEach((one) => one(time)); } };
}
function makeScreen(board) {
  const { width, height, foot } = BOARD, canvas = makeCanvas(PAPER.width, PAPER.height), context = canvas.getContext("2d"), map = makeTexture(canvas);
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, height), new THREE.MeshStandardMaterial({ color: "#000", emissive: "#fff", emissiveMap: map, emissiveIntensity: 1, roughness: 0.9 }));
  mesh.position.set(0, foot + height / 2, 0.02);
  const throwLight = new THREE.PointLight("#c9b8a8", 0, 40, 1.4); throwLight.position.set(0, 5, 4);
  const group = new THREE.Group(); group.add(mesh, throwLight);
  return { group, move: (time) => {
    const { rowList, size, at, seconds } = board.words, shown = smooth((time - at) / 0.7), photoHeight = PAPER.height * mix(1, SCREEN_PHOTO, shown);
    context.fillStyle = "#0d0a10"; context.fillRect(0, 0, PAPER.width, PAPER.height);
    drawPhoto(context, board, photoHeight);
    if (shown > 0) { const fade = context.createLinearGradient(0, photoHeight - 190, 0, photoHeight); fade.addColorStop(0, "rgba(13,10,16,0)"); fade.addColorStop(1, `rgba(13,10,16,${shown})`); context.fillStyle = fade; context.fillRect(0, photoHeight - 190, PAPER.width, 191); }
    rowList.forEach(({ text, y }, index) => {
      context.globalAlpha = smooth((time - at - 0.6 - index * seconds / rowList.length) / 0.4);
      context.fillStyle = "#ffe9b8"; context.shadowColor = "#ffb347"; context.shadowBlur = 26; context.font = `${size}px Rye`; context.textAlign = "center"; context.textBaseline = "middle";
      context.fillText(text, PAPER.width / 2, y);
      context.globalAlpha = 1; context.shadowBlur = 0;
    });
    map.needsUpdate = true;
    mesh.material.emissiveIntensity = 0.95; throwLight.intensity = 34;
  } };
}

function makeLetters(font, text) {     // as wide as the board allows, and never taller than a name's letters
  const geometry = new TextGeometry(text, { font, size: 1, depth: 0.16, curveSegments: 10, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.028, bevelSegments: 4 });
  geometry.computeBoundingBox();
  const { min, max } = geometry.boundingBox.clone(), scale = Math.min(LETTERS.width / (max.x - min.x), LETTERS.height / (max.y - min.y));     // scaling the letters changes their own box
  geometry.translate(-(min.x + max.x) / 2, -min.y, 0); geometry.scale(scale, scale, Math.max(1, scale));
  const mesh = new THREE.Mesh(geometry, [enamel, redSide]);
  mesh.castShadow = mesh.receiveShadow = true;
  mesh.userData = { tall: (max.y - min.y) * scale, wide: (max.x - min.x) * scale };
  return mesh;
}
function makeShield(text) {
  const shape = new THREE.Shape();
  shape.moveTo(-0.8, 0.86); shape.quadraticCurveTo(-0.4, 0.7, 0, 0.92); shape.quadraticCurveTo(0.4, 0.7, 0.8, 0.86); shape.bezierCurveTo(1.1, 0.3, 0.98, -0.42, 0, -0.98); shape.bezierCurveTo(-0.98, -0.42, -1.1, 0.3, -0.8, 0.86);
  const canvas = makeCanvas(1024, 1024), c = canvas.getContext("2d"), px = (v) => 512 + v * 480;
  c.fillStyle = "#17181a"; c.fillRect(0, 0, 1024, 1024);
  c.save(); c.translate(512, 512); c.scale(480 * 0.93, 480 * 0.93); c.beginPath(); c.moveTo(-0.8, -0.86); c.quadraticCurveTo(-0.4, -0.7, 0, -0.92); c.quadraticCurveTo(0.4, -0.7, 0.8, -0.86); c.bezierCurveTo(1.1, -0.3, 0.98, 0.42, 0, 0.98); c.bezierCurveTo(-0.98, 0.42, -1.1, -0.3, -0.8, -0.86); c.fillStyle = "#f4efe2"; c.fill(); c.clip(); c.fillStyle = "#17181a"; c.fillRect(-1, -0.56, 2, 0.045); c.restore();
  c.fillStyle = "#17181a"; c.font = "400px Bebas"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(text, 512, px(0.08));
  for (let n = 0; n < 240; n += 1) { const v = (k) => { const s = Math.sin((n + k) * 53.3) * 9999; return s - Math.floor(s); }; c.globalAlpha = 0.05; c.fillStyle = "#6b3b1c"; c.beginPath(); c.ellipse(1024 * v(1), 1024 * v(2), 3 + 44 * v(3), 2 + 15 * v(4), v(5) * 3, 0, 7); c.fill(); }
  const map = makeTexture(canvas); map.repeat.set(480 / 1024, 480 / 1024); map.offset.set(0.5, 0.5);
  const face = new THREE.MeshPhysicalMaterial({ map, roughness: 0.35, clearcoat: 0.6, clearcoatRoughness: 0.2 });
  const plate = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: 0.035, bevelSize: 0.012, bevelThickness: 0.012, bevelSegments: 3, curveSegments: 40 }), [face, steel]);
  const group = new THREE.Group(); group.add(plate);
  for (const y of [0.5, -0.62]) { const bolt = new THREE.Mesh(new THREE.SphereGeometry(0.035, 16, 10), steel); bolt.position.set(0, y, 0.055); group.add(bolt); }
  group.traverse((one) => { one.castShadow = one.receiveShadow = true; });
  return group;
}
function makePlate(text) {
  const canvas = makeCanvas(1024, 256), c = canvas.getContext("2d");
  // polished brass under its own small light: a bright band across, brushed lines, the figures cut in and blacked
  const brass = c.createLinearGradient(0, 0, 1024, 256);
  for (const [at, colour] of [[0, "#c99a3c"], [0.32, "#f6d581"], [0.5, "#fff0b4"], [0.68, "#efc766"], [1, "#b98a30"]]) brass.addColorStop(at, colour);
  c.fillStyle = brass; c.fillRect(0, 0, 1024, 256);
  for (let n = 0; n < 700; n += 1) { const v = (k) => { const s = Math.sin((n + k) * 41.3) * 9999; return s - Math.floor(s); }; c.fillStyle = v(1) > 0.5 ? "rgba(255,248,215,.16)" : "rgba(110,72,20,.12)"; c.fillRect(1024 * v(2), 256 * v(3), 30 + 200 * v(4), 1); }
  c.strokeStyle = "#2a1c0a"; c.lineWidth = 10; c.strokeRect(20, 20, 984, 216);
  c.fillStyle = "#1c1206"; c.font = "150px Rye"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(text, 512, 136, 930);
  const map = makeTexture(canvas);
  const face = new THREE.MeshPhysicalMaterial({ map, metalness: 0.55, roughness: 0.24, clearcoat: 0.6, emissive: "#ffffff", emissiveMap: map, emissiveIntensity: 0.5 }), side = new THREE.MeshStandardMaterial({ color: "#c9993e", metalness: 0.9, roughness: 0.3 });
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(PLATE.width, PLATE.height, 0.07), [side, side, side, side, face, side]);
  mesh.castShadow = mesh.receiveShadow = true;
  return mesh;
}

export async function makeBoards() {
  const [wood, rye] = await Promise.all([loadSurface("weathered_brown_planks", { colour: "#b79a80" }), new TTFLoader().loadAsync(RYE_FILE)]);
  const font = new Font(rye), all = new THREE.Group(), moveList = [], glow = isEvening() ? 1 : 0;
  enamel.emissiveIntensity = redSide.emissiveIntensity = 0.55 * glow;
  for (const board of BOARDS) {
    const { group, setLamps } = makeFrame(board, wood), spot = findBoardSpot(board), { width, height, foot } = BOARD;
    group.position.set(spot.x, 0, spot.z); group.rotation.y = -spot.heading;
    let moveFace = () => {}, paper = null;
    if (board.kind === "strips") { const strips = makeStrips(board); group.add(strips.group); moveFace = strips.move; paper = strips.print; }
    else if (board.kind === "screen") { const screen = makeScreen(board); group.add(screen.group); moveFace = screen.move; }
    else { paper = makePrint(board); const print = new THREE.Mesh(new THREE.PlaneGeometry(width, height), paper); print.position.set(0, foot + height / 2, 0.012); group.add(print); }
    // metal letters rise behind the upper edge and drop into their rail
    if (board.caption) {
      const letters = makeLetters(font, board.caption.text), begin = board.caption.at, rail = box(letters.userData.wide + 0.4, 0.06, 0.06, steel, 0, 0, -0.06);
      board.caption.size = { ...letters.userData };
      letters.add(rail); group.add(letters);
      moveList.push((time) => { const share = smooth((time - begin) / 0.55), over = 1 + 0.07 * Math.sin(Math.PI * clamp((time - begin - 0.35) / 0.5, 0, 1)); letters.visible = share > 0; letters.position.set(0, foot + height + LETTERS.gap - (1 - share) * 1.3, -0.32 + 0.32 * share); letters.scale.y = over; });
    }
    if (board.plate) {
      const plate = makePlate(board.plate.text), begin = board.plate.at; group.add(plate);
      moveList.push((time) => { const share = smooth((time - begin) / 0.5); plate.visible = share > 0; plate.position.set(PLATE.right * board.plate.side, PLATE.up - (1 - share) * 1.4, PLATE.before); plate.rotation.x = (1 - share) * 1.2; });
    }
    // the year on a route shield, which turns to the rider: on its own post before the board, or on the upper edge when a face stands on both sides
    if (board.year) {
      const { text, at: begin, side, isOnTop } = board.year, shield = makeShield(text), post = box(0.09, 3.6, 0.07, steel, 0, 1.6, -0.05), holder = new THREE.Group();
      shield.scale.setScalar(1.02); shield.position.y = isOnTop ? SHIELD.top : SHIELD.up; holder.add(shield);
      if (!isOnTop) holder.add(post);
      holder.position.set(isOnTop ? 0 : SHIELD.right * side, 0, isOnTop ? 0.1 : SHIELD.before); group.add(holder);
      holder.traverse((one) => { one.castShadow = false; });     // its shadow would lie on the photo
      moveList.push((time) => { const share = clamp((time - begin) / 0.8, 0, 1), swing = Math.exp(-share * 5) * Math.cos(share * 11); shield.rotation.y = (share < 1 ? swing : 0) * Math.PI / 2; shield.visible = post.visible = time > begin - 3; });
    }
    setLamps(glow);
    if (paper) { paper.emissiveIntensity = 0.66 * glow; paper.color.setScalar(1 - 0.72 * glow); }     // at dusk the print is its own light, white, so the photo stays as clear as by day
    moveList.push((time) => { moveFace(time); group.visible = time > board.at - 7.5 && time < board.until + 1.6; });
    all.add(group);
  }
  return { boards: all, moveBoards: (time) => moveList.forEach((one) => one(time)) };
}
