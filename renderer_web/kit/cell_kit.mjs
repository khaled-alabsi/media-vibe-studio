// A prison cell in morning light (`cell_wall`, `cell_quote`, `cell_farewell`, `cell_night`): painted plaster over a green foot, a steel bunk, a door of bars,
// somebody's picture taped to the wall, and words and counted days scratched beside it. The camera goes from the face to the wall, and out through the door
// until the cells above and beside it are seen. All places are in metres from the middle of the cell's floor at its back wall; y goes up.
import * as THREE from "three";
import {RoundedBoxGeometry} from "three/addons/geometries/RoundedBoxGeometry.js";
import {mergeVertices} from "three/addons/utils/BufferGeometryUtils.js";
import {layDays, layWords, scratch} from "./cell_scratches.mjs";
import {clamp, ease, lightRoom, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, share, toTexture} from "./daylight_room.mjs";

export {clamp, ease, mix, share};
const CELL = {wide: 2.3, high: 2.75, deep: 2.6, wall: 0.24}, GREEN = 1.12, DOOR = {wide: 1.02, gap: 0.128}, BUNK = {y: 0.46, wide: 1.95, deep: 0.76};
const DETAIL = {main: 1000, far: 330};                                        // pixels of a wall's picture for one metre
const ANGLE = 34, SHUTTER_SECONDS = 1 / 50, SKY_POWER = 1.12;
// where the camera stands and looks: at the wall, outside in front of the tiers, back in the open door, at the bunk, and at what lies on its blanket
const VIEW_DICT = {
  wall: {from: [0.1, 1.5, 3.45], to: [0, 1.4, 0]},
  tiers: {from: [0, 1.62, 18.2], to: [0, 1.5, 0]},
  door: {from: [0, 1.5, 6.9], to: [0, 1.36, 0]},
  bunk: {from: [0.62, 1.72, 3.5], to: [0, 0.98, 0.1]},
  blanket: {from: [0.42, 1.78, 2.35], to: [0.07, 0.68, 0.38]},
};
const SUN_DICT = {
  wall: {place: [2.6, 3.4, 4.6], target: [0.42, 1.0, 0], power: 270, angle: 0.17},
  door: {place: [-3.4, 4.2, 9], target: [0, 0.95, 0.6], power: 420, angle: 0.3},
  bunk: {place: [2.2, 3.4, 4.4], target: [0.05, 1.02, 0], power: 300, angle: 0.17},
};
const TIER_SUN = {place: [-7, 9, 19], target: [0, 1.4, 0], power: 1500, angle: 0.42};
export const WORD_ROOM = 0.88;                                               // the width of the wall a line of words may take, inside the band a phone leaves

const loadTexture = async (name, isColour, repeat) => {
  const texture = await new THREE.TextureLoader().loadAsync(`../../assets/cell/${name}.jpg`);
  Object.assign(texture, {wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 8, colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace});
  texture.repeat.set(...repeat);

  return texture;
};

function addMesh(parent, geometry, material, [x, y, z], turn = [0, 0, 0]) {
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.set(x, y, z);
  mesh.rotation.set(...turn);
  Object.assign(mesh, {castShadow: true, receiveShadow: true});
  parent.add(mesh);

  return mesh;
}
const addBox = (parent, material, size, at, turn) => addMesh(parent, new THREE.BoxGeometry(...size), material, at, turn);

function addRod(parent, material, from, to, radius) {
  const a = new THREE.Vector3(...from), b = new THREE.Vector3(...to), mesh = addMesh(parent, new THREE.CylinderGeometry(radius, radius, a.distanceTo(b), 12), material, [0, 0, 0]);
  mesh.position.copy(a).add(b).multiplyScalar(0.5);
  mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
}

// A thing of cloth: a box with round edges whose faces are uneven, as something somebody sleeps on is.
function addCloth(parent, material, [wide, high, deep], at, {turn = [0, 0, 0], swell = 0.012, round = 0.4, seed = 1} = {}) {
  const loose = new RoundedBoxGeometry(wide, high, deep, 14, Math.min(wide, high, deep) * round);
  loose.deleteAttribute("normal");
  const geometry = mergeVertices(loose, 1e-5), place = geometry.attributes.position;                  // points that belong together, so the folds are lit softly
  for (let k = 0; k < place.count; k += 1) {
    const x = place.getX(k), y = place.getY(k), z = place.getZ(k);
    place.setY(k, y + swell * (Math.sin(9 * x + seed) * Math.sin(11 * z + 2 * seed) + 0.6 * Math.sin(23 * x + 5 * z + seed)) * (y > 0 ? 1 : 0.2));
    place.setZ(k, z + 0.5 * swell * Math.sin(14 * x + 3 * seed));
  }
  geometry.computeVertexNormals();

  return addMesh(parent, geometry, material, at, turn);
}

// The back wall: cream paint over green, worn and chipped where the two meet, darker in its corners.
function paintWall({plaster, seed, detail}) {
  const wide = Math.round(CELL.wide * detail), high = Math.round(CELL.high * detail), wall = makeCanvas(wide, high), pen = wall.getContext("2d"), edge = high - GREEN * detail, unit = detail / 1100;
  pen.fillStyle = "#f3ead6";
  pen.fillRect(0, 0, wide, high);
  pen.fillStyle = "#adc4ae";
  pen.beginPath();
  pen.moveTo(0, high);
  for (let x = 0; x <= wide; x += 12 * unit) {
    pen.lineTo(x, edge + 5 * unit * (noise(x * 0.37 + seed) - 0.5));
  }
  pen.lineTo(wide, high);
  pen.fill();
  Object.assign(pen, {globalCompositeOperation: "multiply", globalAlpha: 0.66, filter: "grayscale(1) brightness(2.35) contrast(1.1)"});
  pen.save();
  pen.scale(seed % 2 ? 1 : -1, 1);                                                                   // no two neighbours show the same stains
  pen.drawImage(plaster, seed % 2 ? 0 : -wide, 0, wide, high);
  pen.restore();
  Object.assign(pen, {globalAlpha: 1, filter: "none"});
  const shade = (gradient, from, to) => {
    gradient.addColorStop(0, from);
    gradient.addColorStop(1, to);
    pen.fillStyle = gradient;
    pen.fillRect(0, 0, wide, high);
  };
  const dark = "#a99f90", clear = "#ffffff";
  shade(pen.createLinearGradient(0, 0, 0.34 * detail, 0), dark, clear);
  shade(pen.createLinearGradient(wide, 0, wide - 0.34 * detail, 0), dark, clear);
  shade(pen.createLinearGradient(0, 0, 0, 0.5 * detail), dark, clear);
  shade(pen.createLinearGradient(0, high - 0.25 * detail, 0, high - (BUNK.y + 0.2) * detail), "#8d8579", clear);
  pen.globalCompositeOperation = "source-over";
  for (let k = 0; k < 46; k += 1) {                                                                 // chips in the paint
    const x = noise(k * 2.3 + seed) * wide, y = k < 26 ? edge + (noise(k * 5.1 + seed) - 0.35) * 260 * unit : noise(k * 7.7 + seed) * high, size = (5 + 24 * noise(k * 3.3 + seed) ** 3) * unit;
    pen.fillStyle = "rgba(168,157,140,0.8)";
    pen.beginPath();
    for (let turn = 0; turn < 9; turn += 1) {
      const angle = turn / 9 * Math.PI * 2, far = size * mix(0.5, 1.2, noise(k * 11 + turn));
      pen.lineTo(x + far * Math.cos(angle) * 1.3, y + far * Math.sin(angle));
    }
    pen.fill();
  }

  return wall;
}

// A photo print with its white edge, held by four pieces of tape; {x, y} is its middle. Gives back where its faces stand on the wall.
async function tapePrint(parent, {src, faceList = [], x, y, wide, tall, turn = 0, faceAt = 0.44, leastPixels = 0.45}, detail) {
  const image = await loadImage(src), pixels = Math.round(wide * detail * 1.7), print = makeCanvas(pixels, Math.round(pixels * tall / wide)), pen = print.getContext("2d"), rim = Math.round(pixels * 0.04);
  pen.fillStyle = "#f6f1e6";
  pen.fillRect(0, 0, print.width, print.height);
  const room = {width: print.width - 2 * rim, height: print.height - 2 * rim}, cut = placePhoto({image, faceList, src}, room, {leastPixels, place: "on the wall", faceAt});
  pen.filter = "grayscale(1) sepia(0.14) contrast(1.05)";
  pen.imageSmoothingQuality = "high";
  pen.drawImage(image, ...cut, rim, rim, room.width, room.height);
  const group = new THREE.Group(), geometry = new THREE.PlaneGeometry(wide, tall, 24, 32), place = geometry.attributes.position;
  for (let k = 0; k < place.count; k += 1) {                                                         // it has hung for a while: its sides stand off the wall
    const u = place.getX(k) / wide * 2, v = place.getY(k) / tall * 2;
    place.setZ(k, 0.008 + 0.016 * (1 - v * v) * u * u + 0.004 * Math.sin(2.4 * v + 1));
  }
  geometry.computeVertexNormals();
  const under = makeCanvas(128, 160), underPen = under.getContext("2d");                              // the soft dark right under it
  Object.assign(underPen, {filter: "blur(7px)", fillStyle: "rgba(40,32,22,0.62)"});
  underPen.fillRect(16, 18, 98, 128);
  const soft = new THREE.Mesh(new THREE.PlaneGeometry(wide * 1.26, tall * 1.22), new THREE.MeshBasicMaterial({map: toTexture(under, true), transparent: true, depthWrite: false}));
  soft.position.set(-0.008, -0.014, 0.003);
  group.add(soft);
  addMesh(group, geometry, new THREE.MeshStandardMaterial({map: toTexture(print, true), roughness: 0.5, envMapIntensity: 0.75, side: THREE.DoubleSide}), [0, 0, 0]);
  const tape = new THREE.MeshStandardMaterial({color: "#ddc88f", transparent: true, opacity: 0.74, roughness: 0.3, side: THREE.DoubleSide});
  [[-1, 1], [1, 1], [-1, -1], [1, -1]].forEach(([sx, sy], k) => addMesh(group, new THREE.PlaneGeometry(0.105 + 0.02 * noise(k + x), 0.032), tape, [sx * wide * 0.495, sy * tall * 0.495, 0.02], [0, 0, -sx * sy * Math.PI / 4 + 0.3 * (noise(k * 3 + x) - 0.5)]));
  group.position.set(x, y, 0);
  group.rotation.z = turn;
  parent.add(group);
  const toWall = (px, py) => [x - wide / 2 + (rim + (px - cut[0]) * room.width / cut[2]) / print.width * wide, y + tall / 2 - (rim + (py - cut[1]) * room.height / cut[3]) / print.height * tall];

  return faceList.map((face) => {
    const [left, top] = toWall(face.x * image.naturalWidth, face.y * image.naturalHeight), [right, bottom] = toWall((face.x + face.w) * image.naturalWidth, (face.y + face.h) * image.naturalHeight);

    return {left, right, top, bottom};
  });
}

// What a man keeps: which of these things stand in a cell depends on its number.
function addThings(cell, materials, seed) {
  const {tin, paper, dark, wool} = materials, mug = (x, y, z) => {
    addMesh(cell, new THREE.CylinderGeometry(0.043, 0.038, 0.09, 20), tin, [x, y + 0.045, z]);
    addMesh(cell, new THREE.TorusGeometry(0.026, 0.006, 8, 16), tin, [x + 0.055, y + 0.048, z]);
  };
  addBox(cell, dark, [0.52, 0.022, 0.17], [-0.84, 1.62, 0.09]);                                       // a shelf
  if (seed % 3 !== 1) {
    mug(-0.72, 1.632, 0.09);
  }
  [0.034, 0.026, 0.04].slice(0, 1 + seed % 3).forEach((thick, k, list) => addBox(cell, [wool, paper, tin][(k + seed) % 3], [0.13, thick, 0.19], [-0.95, 1.632 + list.slice(0, k).reduce((sum, one) => sum + one, 0) + thick / 2, 0.09], [0, 0.22 * (noise(seed + k) - 0.5), 0]));
  if (seed % 2) {                                                                                     // a towel over the chain's side
    const towel = new THREE.PlaneGeometry(0.3, 0.62, 16, 10), place = towel.attributes.position;
    for (let k = 0; k < place.count; k += 1) {
      place.setZ(k, 0.022 * Math.sin(place.getX(k) * 34 + seed) * (0.6 - place.getY(k)));
    }
    towel.computeVertexNormals();
    addMesh(cell, towel, materials.cloth, [0.93, 1.42, 0.05]);
  }
  [-0.13, 0.02].forEach((x, k) => {                                                                   // shoes under the bunk
    addMesh(cell, new RoundedBoxGeometry(0.1, 0.08, 0.28, 4, 0.035), dark, [0.55 + x, 0.04, 0.92 + 0.03 * k], [0, 0.12 * (k - 0.5), 0]);
    addMesh(cell, new RoundedBoxGeometry(0.09, 0.13, 0.12, 4, 0.03), dark, [0.55 + x, 0.09, 0.84 + 0.03 * k], [0, 0.12 * (k - 0.5), 0]);
  });
}

// The door of bars and what stands beside it. Gives back the part that slides.
function addFront(cell, steel) {
  const front = CELL.deep, half = DOOR.wide / 2, side = CELL.wide / 2 - half, door = new THREE.Group();
  [-1, 1].forEach((one) => {
    for (let x = half + 0.07; x < CELL.wide / 2; x += DOOR.gap) {
      addRod(cell, steel, [one * x, 0, front], [one * x, CELL.high, front], 0.013);
    }
    [0.08, 0.95, 1.85, CELL.high - 0.08].forEach((y) => addBox(cell, steel, [side, 0.05, 0.022], [one * (half + side / 2), y, front]));
    addBox(cell, steel, [0.06, CELL.high, 0.06], [one * (half + 0.01), CELL.high / 2, front]);          // the door's posts
  });
  addBox(cell, steel, [CELL.wide, 0.1, 0.05], [0, CELL.high - 0.05, front + 0.06]);                    // the rail it hangs on
  for (let k = 0; k <= 8; k += 1) {
    addRod(door, steel, [-half + k * DOOR.wide / 8, 0.03, 0], [-half + k * DOOR.wide / 8, CELL.high - 0.1, 0], 0.013);
  }
  [0.06, 0.95, 1.85, CELL.high - 0.14].forEach((y) => addBox(door, steel, [DOOR.wide, 0.05, 0.022], [0, y, 0]));
  addBox(door, steel, [0.13, 0.2, 0.05], [-half + 0.1, 1.08, 0]);                                      // the lock
  door.position.z = front + 0.065;
  cell.add(door);

  return door;
}

// The barred window's light, as it lies on the wall.
function paintBarredLight() {
  const canvas = makeCanvas(512, 512), pen = canvas.getContext("2d");
  pen.fillStyle = "#4d4f58";
  pen.fillRect(0, 0, 512, 512);
  pen.filter = "blur(5px)";
  pen.fillStyle = "#fff6e4";
  pen.fillRect(110, 80, 292, 350);
  pen.fillStyle = "#5a5a60";
  [166, 225, 284, 343].forEach((x) => pen.fillRect(x - 8, 70, 16, 370));
  pen.fillRect(100, 246, 312, 14);

  return toTexture(canvas, true);
}

// Where the pills lie: each at least `least` from every other, so none stands inside its neighbour.
export function layPills(count, least = 0.062) {
  const placeList = [];
  for (let k = 0; placeList.length < count && k < 4000; k += 1) {
    const x = 0.27 * noise(k * 1.7 + 0.3), z = 0.3 * (noise(k * 2.9 + 7.1) - 0.5);
    if (placeList.every((one) => Math.hypot(one.x - x, one.z - z) >= least)) {
      placeList.push({x, z, turn: noise(k * 3.3) * Math.PI});
    }
  }

  return placeList;
}

// A glass of pills lying on the blanket, and the ones that rolled out of it.
function addPills(cell) {
  const group = new THREE.Group(), glass = new THREE.MeshPhysicalMaterial({color: "#b0601a", roughness: 0.1, transparent: true, opacity: 0.7, clearcoat: 1, side: THREE.DoubleSide});
  addMesh(group, new THREE.CylinderGeometry(0.047, 0.047, 0.15, 36, 1, true), glass, [-0.13, 0.047, 0], [0, 0.25, Math.PI / 2]);
  addMesh(group, new THREE.CircleGeometry(0.047, 36), glass, [-0.203, 0.047, 0.018], [0, Math.PI / 2 + 0.25, 0]);
  addMesh(group, new THREE.CylinderGeometry(0.05, 0.05, 0.03, 36), new THREE.MeshStandardMaterial({color: "#efece4", roughness: 0.5}), [-0.12, 0.016, 0.15]);
  const halfList = ["#c9402f", "#f1ead9"].map((color) => new THREE.MeshStandardMaterial({color, roughness: 0.28}));
  layPills(11).forEach(({x, z, turn}) => {
    const pill = new THREE.Group();
    halfList.forEach((material, end) => addMesh(pill, new THREE.CapsuleGeometry(0.0125, 0.017, 6, 14), material, [(end - 0.5) * 0.019, 0, 0], [0, 0, Math.PI / 2]).scale.setScalar(end ? 1 : 0.94));
    pill.position.set(x, 0.012, z);
    pill.rotation.y = turn;
    group.add(pill);
  });
  group.position.set(0.02, BUNK.y + 0.152, 0.44);
  group.scale.setScalar(1.25);
  cell.add(group);

  return group;
}

// Builds the cell and gives {draw(time, findState), findBox(box), boxDict, listFaceBoxes}.
//   photo {src, faceList, y, wide, tall} or null; lineList [{id, text, y, high}] with `y` the foot of the letters; dayList [{id, count, x, y, high, perRow}];
//   tiers: null, or the photos [{src, faceList}] of the other cells; far: the view the camera goes to ("tiers", "door", "blanket" or null); `home` its middle view;
//   isEmpty: the bunk is stripped; hasPills.
// `findState(moment)` gives {near, away, door, drift, shown: {id: 0..1}, pills, light, sky, sunMove}: near 1 is close on the face, away 1 is the far view, door 1
// is open, light 1 is the full sun, sky 1 is the light of the day with no sun in it, and sunMove is how far the sun's patch has moved.
export async function openCell({canvas, width, height, isQuick, photo = null, lineList = [], dayList = [], tiers = null, far = null, home = "wall", isEmpty = false, hasPills = false}) {
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(ANGLE, width / height, 0.05, 70);
  const {sun, moveSun} = await lightRoom(scene, renderer, SUN_DICT[far === "door" ? "door" : home]);
  if (far !== "door") {
    sun.map = paintBarredLight();
  }
  scene.environmentRotation.set(0, 0, 0);
  Object.assign(sun.shadow.camera, {near: 0.5, far: 40});
  const wideSun = new THREE.SpotLight("#fff3e2", 0, 0, TIER_SUN.angle, 0.5, 2);
  wideSun.position.set(...TIER_SUN.place);
  wideSun.target.position.set(...TIER_SUN.target);
  wideSun.shadow.mapSize.set(2048, 2048);
  Object.assign(wideSun.shadow.camera, {near: 4, far: 50});
  Object.assign(wideSun.shadow, {bias: -0.0004, normalBias: 0.01, radius: 2});
  scene.add(wideSun, wideSun.target);

  // 1. What the cells are made of.
  const [plaster, bumps, linen, linenBumps] = await Promise.all([loadImage("../../assets/cell/wall-colour.jpg"), loadTexture("wall-bumps", false, [1, 1]), loadTexture("linen-colour", true, [2.5, 1.5]), loadTexture("linen-bumps", false, [2.5, 1.5])]);
  const steel = new THREE.MeshStandardMaterial({color: "#87908a", roughness: 0.5, metalness: 0.5}), side = new THREE.MeshStandardMaterial({color: "#dfd6c1", roughness: 0.92}), floor = new THREE.MeshStandardMaterial({color: "#a39d92", roughness: 0.8});
  const weave = (color) => new THREE.MeshStandardMaterial({map: linen, normalMap: linenBumps, normalScale: new THREE.Vector2(1.3, 1.3), color, roughness: 1});
  const materials = {cloth: weave("#fffaf0"), wool: weave("#8293ab"), tin: new THREE.MeshStandardMaterial({color: "#b9c0c0", roughness: 0.38, metalness: 0.75}),
                     paper: new THREE.MeshStandardMaterial({color: "#c9a26a", roughness: 0.9}), dark: new THREE.MeshStandardMaterial({color: "#4a4038", roughness: 0.65})};
  const wallOf = (seed, detail) => new THREE.MeshStandardMaterial({map: toTexture(paintWall({plaster, seed, detail}), true), normalMap: bumps, normalScale: new THREE.Vector2(0.75, 0.75), roughness: 0.88});

  function buildCell({at, wall, seed, bare}) {
    const cell = new THREE.Group(), {wide, high, deep} = CELL;
    cell.position.set(...at);
    scene.add(cell);
    const back = new THREE.Mesh(new THREE.PlaneGeometry(wide, high), wall);
    back.position.set(0, high / 2, 0);
    back.receiveShadow = true;
    cell.add(back);
    [-1, 1].forEach((one) => addBox(cell, side, [CELL.wall, high + 2 * CELL.wall, deep], [one * (wide + CELL.wall) / 2, high / 2, deep / 2]));
    addBox(cell, side, [wide, CELL.wall, deep], [0, high + CELL.wall / 2, deep / 2]);
    addBox(cell, floor, [wide, CELL.wall, deep], [0, -CELL.wall / 2, deep / 2]);
    addBox(cell, steel, [BUNK.wide, 0.05, BUNK.deep], [0, BUNK.y, 0.4]);
    [-0.93, 0.93].forEach((x) => addRod(cell, steel, [x, BUNK.y, 0.75], [x, BUNK.y + 0.72, 0.01], 0.008));
    if (bare) {
      for (let k = 0; k < 12; k += 1) {                                                               // the bunk's own steel straps
        addBox(cell, steel, [0.05, 0.012, BUNK.deep - 0.04], [-0.9 + k * 0.163, BUNK.y + 0.034, 0.4]);
      }
    } else {
      addCloth(cell, materials.cloth, [1.9, 0.12, 0.72], [0, BUNK.y + 0.085, 0.4], {seed, swell: 0.006});
      addCloth(cell, materials.cloth, [0.46, 0.13, 0.5], [-0.67, BUNK.y + 0.2, 0.36], {seed, swell: 0.016, round: 0.49, turn: [0.12, 0.08 * (noise(seed) - 0.5), 0.04]});
      if (seed % 4 === 2) {
        addCloth(cell, materials.wool, [1.2, 0.06, 0.74], [0.3, BUNK.y + 0.165, 0.41], {seed, swell: 0.028});
      } else {
        [0, 1, 2].forEach((k) => addCloth(cell, materials.wool, [0.44, 0.045, 0.52], [0.66 + 0.012 * (noise(k + seed) - 0.5), BUNK.y + 0.168 + 0.04 * k, 0.39], {seed: seed + k, swell: 0.005, round: 0.48}));
      }
      addThings(cell, materials, seed);
    }

    return cell;
  }

  // 2. The cell the video looks into, with what is scratched into its wall on a sheet of its own.
  const main = buildCell({at: [0, 0, 0], wall: wallOf(1, DETAIL.main), seed: 1, bare: isEmpty}), toPixel = (x, y) => [(x + CELL.wide / 2) * DETAIL.main, (CELL.high - y) * DETAIL.main];
  const faceList = photo ? await tapePrint(main, {x: 0, turn: -0.014, ...photo}, DETAIL.main) : [], pillGroup = hasPills ? addPills(main) : null;
  const door = far && far !== "blanket" ? addFront(main, steel) : null;
  const wordList = lineList.map((one) => {
    const [middle, foot] = toPixel(0, one.y);

    return {...one, ...layWords({text: one.text, middle, y: foot, high: one.high * DETAIL.main, room: (one.room ?? WORD_ROOM) * DETAIL.main})};
  });
  const markList = [...wordList.map(({id, strokeList, high}) => ({id, strokeList, thick: Math.max(6, high * 0.1)})),
                    ...dayList.map(({id, count, x, y, high, perRow}) => { const [left, top] = toPixel(x, y); return {id, thick: 5, strokeList: layDays({count, x: left, y: top, high: high * DETAIL.main, perRow})}; })];
  const sheet = makeCanvas(CELL.wide * DETAIL.main, CELL.high * DETAIL.main), sheetPen = sheet.getContext("2d"), sheetTexture = toTexture(sheet, true);
  const marks = new THREE.Mesh(new THREE.PlaneGeometry(CELL.wide, CELL.high), new THREE.MeshStandardMaterial({map: sheetTexture, transparent: true, roughness: 0.95, depthWrite: false}));
  marks.position.set(0, CELL.high / 2, 0.002);
  marks.receiveShadow = true;
  main.add(marks);
  let paintedAs = "";
  function paintMarks(shown) {
    const state = JSON.stringify(markList.map(({id}) => shown[id] ?? 0));
    if (state === paintedAs) {
      return;
    }
    paintedAs = state;
    sheetPen.clearRect(0, 0, sheet.width, sheet.height);
    markList.forEach(({id, strokeList, thick}) => scratch({pen: sheetPen, strokeList, part: shown[id] ?? 0, thick}));
    sheetTexture.needsUpdate = true;
  }

  // 3. The other cells, each with its own days and, as long as there are photos, a picture of the same person.
  if (tiers) {
    const wallList = [2, 3, 4].map((seed) => wallOf(seed, DETAIL.far)), placeList = [];
    for (const row of [0, 1, -1, 2, -2]) {
      for (const column of [-1, 1, 0]) {
        if (row || column) {
          placeList.push([column, row]);
        }
      }
    }
    await Promise.all(placeList.map(async ([column, row], k) => {
      const cell = buildCell({at: [column * (CELL.wide + CELL.wall), row * (CELL.high + CELL.wall), 0], wall: wallList[k % 3], seed: k + 2, bare: false});
      addFront(cell, steel);
      if (tiers[k]) {
        await tapePrint(cell, {...tiers[k], x: 0.12 * (noise(k * 3.1) - 0.5), y: 1.74 + 0.1 * (noise(k * 5.3) - 0.5), wide: 0.66, tall: 0.84, turn: 0.1 * (noise(k * 2.2) - 0.5), leastPixels: 0.3}, DETAIL.far);
      }
      const days = makeCanvas(420, 200), count = 12 + Math.round(70 * noise(k * 7.1));
      scratch({pen: days.getContext("2d"), thick: 4, strokeList: layDays({count, x: 20, y: 14, high: 42, perRow: 7})});
      const mark = new THREE.Mesh(new THREE.PlaneGeometry(0.94, 0.45), new THREE.MeshStandardMaterial({map: toTexture(days, true), transparent: true, depthWrite: false}));
      mark.position.set(0.1 * (noise(k) - 0.5), 0.97, 0.003);
      cell.add(mark);
    }));
  }

  // 4. The camera's way: close on the print, the wall, and far outside.
  const highAt = (away) => 2 * Math.tan(ANGLE / 2 * Math.PI / 180) * away, view = VIEW_DICT[home], farView = far ? VIEW_DICT[far] : view, face = faceList[0];
  const viewAway = new THREE.Vector3(...view.from).distanceTo(new THREE.Vector3(...view.to));
  let near = null;
  if (photo) {
    const innerWide = photo.wide * 0.92, innerTall = photo.tall * 0.92, wideOf = width / height;
    const cover = Math.min(innerWide / (highAt(1) * wideOf), innerTall / highAt(1)), faceRoom = face ? Math.max((face.right - face.left) * 1.4 / (highAt(1) * wideOf), (face.top - face.bottom) * 1.4 / highAt(1)) : 0;
    const away = Math.min(viewAway, Math.max(cover, faceRoom)), halfHigh = highAt(away) / 2, halfWide = halfHigh * wideOf;
    const holdIn = (at, middle, size, half) => (size > 2 * half ? clamp(at, middle - size / 2 + half, middle + size / 2 - half) : middle);
    near = {away, x: holdIn(face ? (face.left + face.right) / 2 : 0, 0, innerWide, halfWide), y: holdIn(face ? (face.top + face.bottom) / 2 - 0.1 * halfHigh : photo.y, photo.y, innerTall, halfHigh)};
  }
  const place = new THREE.Vector3(), aim = new THREE.Vector3();
  function placeCamera({near: close = 0, away = 0, drift = 0}) {
    const back = new THREE.Vector3(...view.from).sub(new THREE.Vector3(...view.to)).normalize();
    aim.set(...view.to);
    let distance = viewAway * (1 - 0.03 * drift);
    if (near && close > 0) {                                                                        // the face goes in a straight line through the frame, so the way never cuts it off
      const shrink = (near.away / viewAway) ** close, middle = new THREE.Vector3(face ? (face.left + face.right) / 2 : 0, face ? (face.top + face.bottom) / 2 : photo.y, 0);
      const nearAim = new THREE.Vector3(near.x, near.y, 0).sub(middle).multiplyScalar(viewAway / near.away);
      aim.sub(middle).lerp(nearAim, close).multiplyScalar(shrink).add(middle);
      distance *= shrink;
    }
    if (away > 0) {                                                                                    // straight back through the middle of the open door
      const farFrom = new THREE.Vector3(...farView.from), farTo = new THREE.Vector3(...farView.to), farAway = farFrom.distanceTo(farTo);
      back.lerp(farFrom.clone().sub(farTo).normalize(), away).normalize();
      aim.lerp(farTo, away);
      distance *= (farAway * (1 - 0.02 * drift) / distance) ** away;
    }
    place.copy(aim).addScaledVector(back, distance);
    camera.position.copy(place);
    camera.lookAt(aim);
    camera.updateMatrixWorld();
  }
  const project = (x, y) => {
    const at = new THREE.Vector3(x, y, 0.012).project(camera);

    return [(at.x + 1) / 2 * width, (1 - at.y) / 2 * height];
  };

  // 5. One frame: the mean of several pictures, so shadows, edges and the camera's way are soft.
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? 4 : 14, sunPower = sun.intensity, sunAt = sun.target.position.x;
  function draw(time, findState) {
    const now = findState(time);
    paintMarks(now.shown ?? {});
    if (door) {
      door.position.x = DOOR.wide * 0.98 * (now.door ?? 1);
    }
    if (pillGroup) {
      pillGroup.visible = (now.pills ?? 0) > 0;
      pillGroup.position.y = BUNK.y + 0.152 + 0.35 * (1 - (now.pills ?? 0)) ** 2;
    }
    const outside = far === "tiers" ? ease(share(now.away ?? 0, 0.25, 0.85)) : 0;
    sun.intensity = sunPower * (1 - outside) * (now.light ?? 1);
    scene.environmentIntensity = SKY_POWER * (now.sky ?? 1);
    sun.target.position.x = sunAt + (now.sunMove ?? 0);
    sun.castShadow = sun.intensity > 0.01;
    wideSun.intensity = TIER_SUN.power * outside;
    wideSun.castShadow = outside > 0.01;
    gatherer.start();
    for (let k = 0; k < count; k += 1) {
      placeCamera(findState(time + ((k + 0.5) / count - 0.5) * SHUTTER_SECONDS));
      moveSun(k, count);
      camera.setViewOffset(width, height, noise(k) - 0.5, noise(k + 0.5) - 0.5, width, height);
      gatherer.add(scene, camera, 1 / count);
    }
    gatherer.show(time);
    camera.clearViewOffset();
    placeCamera(now);
  }
  // Where a box of the wall stands in the frame at the last drawn moment.
  const findBox = ({left, right, top, bottom}) => {
    const cornerList = [project(left, top), project(right, top), project(left, bottom), project(right, bottom)], xList = cornerList.map(([x]) => x), yList = cornerList.map(([, y]) => y);

    return {left: Math.min(...xList), right: Math.max(...xList), top: Math.min(...yList), bottom: Math.max(...yList)};
  };
  const boxDict = Object.fromEntries(wordList.map(({id, left, right, high, y}) => [id, {left: left / DETAIL.main - CELL.wide / 2, right: right / DETAIL.main - CELL.wide / 2, bottom: y - 0.004, top: y + high / DETAIL.main + 0.004}]));

  return {draw, findBox, boxDict, listFaceBoxes: () => faceList.map(findBox)};
}

// The words on the wall once more, unseen, at the same place: the page's checks read them, and a click in the studio finds its line.
export function addWallTexts({kit, parent, cell, textList}) {
  const lineList = textList.map(({id, text, field}) => {
    const line = Object.assign(document.createElement("div"), {className: "wall-words", textContent: text});
    Object.assign(line.style, {position: "absolute", whiteSpace: "pre", color: "transparent", lineHeight: "1", visibility: "hidden", fontFamily: "sans-serif", transformOrigin: "0 0"});
    parent.appendChild(line);
    kit.registerText(id, line);

    return {id, line, field};
  });

  return (isShown) => lineList.forEach(({id, line, field}) => {
    const box = cell.findBox(cell.boxDict[id]), isUp = isShown(id);
    Object.assign(line.style, {fontSize: `${box.bottom - box.top}px`, transform: "none", left: `${box.left}px`, top: `${box.top}px`, visibility: isUp ? "visible" : "hidden"});
    line.style.transform = `scaleX(${(box.right - box.left) / Math.max(1, line.offsetWidth)})`;
    kit.markField(line, isUp ? field : null, field);
  });
}

// How long the camera takes to the wall and out to the far view, and a hand for one line of words.
export const OPEN_SECONDS = 2.2;
export const LEAVE_SECONDS = 3.2;
export const findScratchSeconds = (text) => clamp(0.055 * text.length + 0.35, 0.7, 1.5);
// The height at which every one of these lines fits the wall, so that lines under each other have letters of one size.
export const fitHigh = (textList, high, room = WORD_ROOM) => Math.min(...textList.map((text) => layWords({text, middle: 0, y: 0, high, room}).high));
// A long title goes on two lines, cut where they come out most alike.
export function splitTitle(text, most = 13) {
  const wordList = text.split(" ");
  if (text.length <= most || wordList.length < 2) {
    return [text];
  }
  const cutList = wordList.slice(1).map((_, k) => [wordList.slice(0, k + 1).join(" "), wordList.slice(k + 1).join(" ")]);

  return cutList.sort((a, b) => Math.max(...a.map((one) => one.length)) - Math.max(...b.map((one) => one.length)))[0];
}
