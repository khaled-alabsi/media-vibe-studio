// The pieces of the schoolroom in which written words rise into the air once they are spoken (`verse_kit.mjs`): a wooden school desk, a sheet of lined
// paper with pencil writing, a pencil, a grapefruit, an open book of poems, and the words themselves. All places are in metres, y goes up.
import * as THREE from "three";
import {RoundedBoxGeometry} from "three/addons/geometries/RoundedBoxGeometry.js";
import {box, loadSurface} from "./hall_pieces.mjs";
import {makeCanvas, mix, noise, toTexture} from "./daylight_room.mjs";

export const HAND = "Verse Hand", PRINT = "Verse Print", DESK = {wide: 0.92, deep: 0.62, high: 0.76, slope: 0.16};
const DETAIL = 5200, SHEET = {wide: 0.3, tall: 0.4}, PAGE = {wide: 0.21, tall: 0.3}, PENCIL_GREY = "#55565c", PRINT_BLACK = "#2a2521";
export const SPOKEN = new THREE.Color("#d8391f");                                                  // the red of the grapefruit's flesh: a word that is said
const paint = (color, roughness = 0.75, more = {}) => new THREE.MeshStandardMaterial({color, roughness, ...more});
const cast = (mesh) => Object.assign(mesh, {castShadow: true, receiveShadow: true});

export async function loadHands() {
  const list = [[HAND, "../../assets/fonts/LaBelleAurore.ttf"], [PRINT, "../../assets/fonts/LibreCaslonText.ttf"]];
  (await Promise.all(list.map(([name, file]) => new FontFace(name, `url(${file})`).load()))).forEach((font) => document.fonts.add(font));
}

// ---------- the desk ----------
// An old school desk with a sloping lid, a groove for the pencil and an inkwell. The one who sits at it looks along -z. Gives the lid as a group, on which
// x goes to the right, y away from the sitter and z up off the wood.
export async function buildDesk(scene, {at: [x, z], turn = 0}) {
  const desk = new THREE.Group(), wood = await loadSurface("oak", 0.9, {filter: "saturate(1.45) hue-rotate(-9deg) brightness(0.66) contrast(1.2)", roughness: 0.5, envMapIntensity: 0.8}), iron = paint("#2c2b2b", 0.45, {metalness: 0.7});
  desk.position.set(x, 0, z);
  desk.rotation.y = turn;
  scene.add(desk);
  const lid = new THREE.Group(), {wide, deep, high, slope} = DESK;
  lid.position.set(0, high, 0);
  lid.rotation.x = -Math.PI / 2 + slope;
  desk.add(lid);
  box(lid, wood, [wide, deep, 0.024], [0, 0, -0.012]);
  box(lid, wood, [wide, 0.012, 0.012], [0, -deep / 2 + 0.006, 0.004]);
  const shelf = box(desk, wood, [wide + 0.02, 0.03, 0.12], [0, high + Math.sin(slope) * deep / 2 - 0.008, -deep / 2 - 0.045]);
  box(desk, wood, [wide - 0.05, 0.13, 0.02], [0, high - 0.12, deep / 2 - 0.05]);
  [-1, 1].forEach((side) => {
    box(desk, wood, [0.022, 0.15, deep - 0.05], [side * (wide / 2 - 0.03), high - 0.1, -0.01]);
    [-0.22, 0.2].forEach((dz) => box(desk, iron, [0.035, high - 0.16, 0.035], [side * (wide / 2 - 0.05), (high - 0.16) / 2, dz]));
    box(desk, iron, [0.035, 0.03, deep - 0.06], [side * (wide / 2 - 0.05), 0.02, 0]);
  });
  const well = cast(new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.021, 0.03, 32), paint("#e9e4d8", 0.3))), ink = new THREE.Mesh(new THREE.CircleGeometry(0.017, 28), paint("#11131c", 0.15));
  well.position.set(wide / 2 - 0.09, shelf.position.y + 0.02, shelf.position.z);
  ink.position.set(well.position.x, well.position.y + 0.0155, well.position.z);
  ink.rotation.x = -Math.PI / 2;
  desk.add(well, ink);

  return lid;
}

export function layPencil(lid, [x, y], turn) {
  const pencil = new THREE.Group(), add = (shape, colour, along, roughness) => { const part = cast(new THREE.Mesh(shape, paint(colour, roughness))); part.position.y = along; pencil.add(part); };
  add(new THREE.CylinderGeometry(0.0038, 0.0038, 0.14, 6), "#d99a2b", 0, 0.35);
  add(new THREE.CylinderGeometry(0.0038, 0.0011, 0.016, 24), "#e2c08f", -0.078, 0.8);
  add(new THREE.CylinderGeometry(0.0011, 0.0002, 0.004, 12), "#2b2b2e", -0.088, 0.4);
  add(new THREE.CylinderGeometry(0.004, 0.004, 0.01, 24), "#b9b9b4", 0.075, 0.3);
  add(new THREE.CylinderGeometry(0.0036, 0.0036, 0.012, 24), "#c8746a", 0.086, 0.9);
  pencil.position.set(x, y, 0.004);
  pencil.rotation.z = turn;
  lid.add(pencil);
}

// ---------- the grapefruit ----------
// A whole one with its pores, and one half beside it that shows the red flesh.
export function layGrapefruit(lid, [x, y]) {
  const skin = makeCanvas(1024, 512), pen = skin.getContext("2d"), pores = makeCanvas(1024, 512), porePen = pores.getContext("2d");
  pen.fillStyle = "#f0a63c";
  pen.fillRect(0, 0, 1024, 512);
  pen.filter = "blur(38px)";
  for (let k = 0; k < 26; k += 1) {
    pen.fillStyle = noise(k) > 0.45 ? "rgba(236,112,62,0.5)" : "rgba(250,200,96,0.6)";
    pen.beginPath();
    pen.arc(1024 * noise(k + 0.3), 512 * noise(k + 0.6), 40 + 60 * noise(k + 0.9), 0, 7);
    pen.fill();
  }
  porePen.fillStyle = "#808080";
  porePen.fillRect(0, 0, 1024, 512);
  for (let k = 0; k < 5200; k += 1) {
    porePen.fillStyle = `rgba(20,20,20,${0.25 + 0.3 * noise(k + 0.2)})`;
    porePen.beginPath();
    porePen.arc(1024 * noise(k), 512 * noise(k + 0.41), 1 + 1.6 * noise(k + 0.8), 0, 7);
    porePen.fill();
  }
  const peel = new THREE.MeshPhysicalMaterial({map: toTexture(skin, true), bumpMap: toTexture(pores, false), bumpScale: 1.1, roughness: 0.42, clearcoat: 0.25, clearcoatRoughness: 0.45}), radius = 0.052;
  const whole = cast(new THREE.Mesh(new THREE.SphereGeometry(radius, 96, 64), peel));
  whole.scale.z = 0.93;
  whole.position.set(x, y, radius * 0.93);
  whole.rotation.set(0.5, 0.3, 0.4);
  lid.add(whole);

  // the half: ten or eleven wedges between their white skins, each with its fine cells
  const cut = makeCanvas(1024, 1024), cutPen = cut.getContext("2d"), wedges = 11;
  cutPen.translate(512, 512);
  [["#eda03a", 510], ["#f9e9cf", 488]].forEach(([colour, far]) => { cutPen.fillStyle = colour; cutPen.beginPath(); cutPen.arc(0, 0, far, 0, 7); cutPen.fill(); });
  for (let k = 0; k < wedges; k += 1) {
    const from = k / wedges * Math.PI * 2 + 0.035, to = (k + 1) / wedges * Math.PI * 2 - 0.035, middle = (from + to) / 2;
    cutPen.save();
    cutPen.beginPath();
    cutPen.moveTo(46 * Math.cos(middle), 46 * Math.sin(middle));
    cutPen.lineTo(440 * Math.cos(from), 440 * Math.sin(from));
    cutPen.arc(0, 0, 440, from, to);
    cutPen.closePath();
    cutPen.lineJoin = "round";
    const flesh = cutPen.createRadialGradient(0, 0, 40, 0, 0, 440);
    [[0, "#f28a6c"], [0.5, "#e5533a"], [1, "#d63a28"]].forEach(([part, colour]) => flesh.addColorStop(part, colour));
    cutPen.fillStyle = flesh;
    cutPen.fill();
    cutPen.clip();
    for (let cell = 0; cell < 90; cell += 1) {
      const turn = mix(from, to, noise(k * 97 + cell)), near = 70 + 340 * noise(k * 53 + cell + 0.5), long = 36 + 60 * noise(cell + k);
      cutPen.strokeStyle = noise(cell * 3 + k) > 0.5 ? "rgba(255,190,160,0.35)" : "rgba(170,25,18,0.28)";
      cutPen.lineWidth = 5 + 9 * noise(cell + 0.2);
      cutPen.lineCap = "round";
      cutPen.beginPath();
      cutPen.moveTo(near * Math.cos(turn), near * Math.sin(turn));
      cutPen.lineTo((near + long) * Math.cos(turn), (near + long) * Math.sin(turn));
      cutPen.stroke();
    }
    cutPen.restore();
  }
  const half = new THREE.Group(), bowl = cast(new THREE.Mesh(new THREE.SphereGeometry(radius, 80, 40, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2).rotateX(Math.PI / 2), peel));
  const face = new THREE.Mesh(new THREE.CircleGeometry(radius, 80), new THREE.MeshPhysicalMaterial({map: toTexture(cut, true), roughness: 0.22, clearcoat: 0.7, clearcoatRoughness: 0.2}));
  face.receiveShadow = true;
  half.add(bowl, face);
  half.position.set(x - 0.075, y - 0.075, radius * 0.86);
  half.rotation.set(0.62, 0.12, 0);
  lid.add(half);
}

// ---------- writing ----------
function measure(font, text) {
  measure.pen ??= makeCanvas(8, 8).getContext("2d");
  measure.pen.font = `100px "${font}"`;

  return measure.pen.measureText(text).width / 100;
}

// The words of some lines where they stand on a page `wide` metres wide: [{text, line, x, y, size, wide}], x the middle of the word and y its foot,
// both from the page's middle. `lineList` holds {text, size, y, left?}; a line with no `left` stands in the middle.
export function placeWords(font, lineList) {
  return lineList.flatMap(({text, size, y, left}, line) => {
    let x = left ?? -measure(font, text) * size / 2;
    return text.split(" ").map((word) => {
      const wide = measure(font, word) * size, placed = {text: word, line, x: x + wide / 2, y, size, wide};
      x += wide + measure(font, " ") * size;
      return placed;
    });
  });
}

// One word as a thing of its own: thin sheets one behind the other, so its letters have an edge and throw a shadow. The left end of its foot stands at the group's own place.
export function cutWord(font, {text, size, wide}) {
  const pad = 0.35 * size, box2 = {wide: wide + 2 * pad, tall: size * 1.9}, detail = Math.min(DETAIL, 1500 / box2.wide), canvas = makeCanvas(Math.ceil(box2.wide * detail), Math.ceil(box2.tall * detail)), pen = canvas.getContext("2d");
  Object.assign(pen, {font: `${size * detail}px "${font}"`, fillStyle: "#ffffff", strokeStyle: "#ffffff", lineWidth: size * detail * (font === HAND ? 0.035 : 0.012), lineJoin: "round"});
  pen.fillText(text, pad * detail, canvas.height * 0.66);
  pen.strokeText(text, pad * detail, canvas.height * 0.66);
  const map = toTexture(canvas, true), group = new THREE.Group(), shape = new THREE.PlaneGeometry(box2.wide, box2.tall).translate(wide / 2, box2.tall * 0.16, 0), layerList = [0, 1, 2, 3].map((k) => {
    const mesh = new THREE.Mesh(shape, new THREE.MeshBasicMaterial({map, transparent: true, alphaTest: 0.35, side: THREE.DoubleSide}));
    mesh.position.z = -k * 0.03 * size;
    mesh.castShadow = k === 0;
    group.add(mesh);
    return mesh;
  });

  // `spoken` 0 is pencil or print on the page, 1 a word in the air; `light` is the light that falls on it, `glow` how far it shines by itself.
  const quiet = new THREE.Color(font === HAND ? PENCIL_GREY : PRINT_BLACK), colour = new THREE.Color();
  return Object.assign(group, {setLook({spoken, light = 1, glow = 0, seen = 1}) {
    layerList.forEach((mesh, k) => {
      colour.copy(quiet).lerp(SPOKEN, spoken).multiplyScalar((k ? 0.55 : 1) * mix(light, 1.5, glow));
      mesh.material.color.copy(colour);
      mesh.material.opacity = seen;
      mesh.visible = seen > 0.01 && (k === 0 || spoken > 0.05);
    });
  }});
}

// A sheet of lined school paper on the desk's lid; its words are laid on it by the kit. `ruleList` holds the heights of its blue lines.
export function laySheet(lid, {at: [x, y], turn = 0, wide = SHEET.wide, tall = SHEET.tall, ruleList}) {
  const canvas = makeCanvas(Math.round(wide * 4000), Math.round(tall * 4000)), pen = canvas.getContext("2d"), group = new THREE.Group();
  pen.fillStyle = "#f8f2e2";
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.filter = "blur(30px)";
  for (let k = 0; k < 18; k += 1) {
    pen.fillStyle = `rgba(214,190,140,${0.05 + 0.09 * noise(k)})`;
    pen.fillRect(canvas.width * noise(k + 0.2) - 200, canvas.height * noise(k + 0.5) - 200, 500, 300);
  }
  pen.filter = "none";
  const rule = (colour, from, to) => { pen.strokeStyle = colour; pen.lineWidth = 3; pen.beginPath(); pen.moveTo(...from); pen.lineTo(...to); pen.stroke(); };
  ruleList.forEach((high) => rule("rgba(96,130,168,0.42)", [0, (tall / 2 - high) * 4000], [canvas.width, (tall / 2 - high) * 4000]));
  rule("rgba(196,72,62,0.5)", [0.085 * canvas.width, 0], [0.085 * canvas.width, canvas.height]);
  const shape = new THREE.PlaneGeometry(wide, tall, 24, 32), place = shape.attributes.position;
  for (let k = 0; k < place.count; k += 1) {                                                     // the corners of a used sheet stand up a little
    const across = place.getX(k) / wide * 2, up = place.getY(k) / tall * 2;
    place.setZ(k, 0.0012 + 0.012 * Math.max(0, across * up * 1.0 - 0.55) + 0.02 * Math.max(0, -across * up - 0.62));
  }
  shape.computeVertexNormals();
  group.add(cast(new THREE.Mesh(shape, paint("#ffffff", 0.92, {map: toTexture(canvas, true), side: THREE.DoubleSide}))));
  group.position.set(x, y, 0.001);
  group.rotation.z = turn;
  lid.add(group);

  return group;
}

// The widths of texts for letters one metre high, in the pencil's hand or in book type; the fonts are loaded first.
export const measureIn = (font) => (text) => measure(font, text);

// The right page of the book: the lines that stay in it.
function printPage(lineList) {
  const detail = 6000, canvas = makeCanvas(PAGE.wide * detail, PAGE.tall * detail), pen = canvas.getContext("2d"), size = Math.min(0.0125, 0.165 / Math.max(1, ...lineList.map((text) => measure(PRINT, text))));
  pen.fillStyle = "#f8f1df";
  pen.fillRect(0, 0, canvas.width, canvas.height);
  Object.assign(pen, {fillStyle: PRINT_BLACK, font: `${size * detail}px "${PRINT}"`});
  lineList.forEach((text, k) => pen.fillText(text, 0.022 * detail, (0.045 + k * 1.75 * size) * detail));

  return toTexture(canvas, true);
}

// An open book of poems: two blocks of pages and a cloth cover. `turnTo(part)` closes it, the right half over the left; `page` is the left half's page.
export function layBook(lid, {at: [x, y], turn = 0, restList = []}) {
  const book = new THREE.Group(), cover = paint("#7d2f2a", 0.85), paper = paint("#f6eeda", 0.9), edge = paint("#e4d8bd", 0.95), {wide, tall} = PAGE, thick = 0.016;
  const makeHalf = (side) => {
    const half = new THREE.Group(), pages = cast(new THREE.Mesh(new RoundedBoxGeometry(wide, tall, thick, 3, 0.003), [edge, edge, edge, edge, paper, paper])), board = cast(new THREE.Mesh(new RoundedBoxGeometry(wide + 0.008, tall + 0.014, 0.004, 3, 0.0015), cover));
    pages.position.set(side * wide / 2, 0, 0.004 + thick / 2);
    board.position.set(side * (wide + 0.008) / 2, 0, 0.002);
    half.add(pages, board);
    book.add(half);
    return half;
  };
  const left = makeHalf(-1), right = makeHalf(1), page = new THREE.Group();
  const print = new THREE.Mesh(new THREE.PlaneGeometry(wide - 0.006, tall - 0.006), paint("#ffffff", 0.9, {map: printPage(restList)}));
  print.position.set(wide / 2, 0, 0.004 + thick + 0.0004);
  print.receiveShadow = true;
  right.add(print);
  const title = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.0035, 0.0006), paint("#d8b65c", 0.35, {metalness: 0.8}));
  title.position.set((wide + 0.008) / 2, 0.075, -0.0004);
  right.add(title, title.clone().translateY(-0.012));
  page.position.set(-wide / 2, 0, 0.004 + thick + 0.0008);
  left.add(page);
  book.position.set(x, y, 0.001);
  book.rotation.z = turn;
  lid.add(book);

  return {page, group: book, turnTo(part) {
    right.rotation.y = -Math.PI * part;
    right.position.z = 2 * (0.004 + thick) * part;
  }};
}
