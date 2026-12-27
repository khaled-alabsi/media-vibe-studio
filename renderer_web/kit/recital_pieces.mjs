// The pieces of a small-town recital room (`recital_kit.mjs`): the room with its tall windows, the upright piano, the rows of wooden chairs, and what a
// couple left on its two chairs, a man's hat and a woman's handbag. All places are in metres: the piano's keys stand at z 0, the rows go away along z, y goes up.
import * as THREE from "three";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";
import {RoundedBoxGeometry} from "three/addons/geometries/RoundedBoxGeometry.js";
import {box, loadSurface} from "./hall_pieces.mjs";
import {loadImage, makeCanvas, noise, toTexture} from "./daylight_room.mjs";

const CHAIR_FILE = "../../assets/recital/painted_wooden_chair_02_1k.gltf", CHAIR_HIGH = 0.88;
export const SEAT_HIGH = 0.412;                                                                    // the top of the seat's board, read off the chair's own shape
export const ROOM = {wide: 7.4, back: -0.75, long: 10.2, high: 4.3};
export const ROWS = {count: 4, first: 3.5, step: 1.02, seatList: [-2.72, -2.08, -1.44, -0.8, 0.8, 1.44, 2.08, 2.72]};

const paint = (color, roughness = 0.75, more = {}) => new THREE.MeshStandardMaterial({color, roughness, ...more});

async function loadFloor() {
  const [colour, rough, relief] = await Promise.all(["colour", "rough", "bumps"].map((kind) => loadImage(`../../assets/recital/floor-${kind}.jpg`)));
  const pale = makeCanvas(colour.naturalWidth, colour.naturalHeight), pen = pale.getContext("2d");
  pen.filter = "saturate(0.72) brightness(1.12)";
  pen.drawImage(colour, 0, 0);
  const [map, roughnessMap, normalMap] = [toTexture(pale, true), toTexture(rough, false), toTexture(relief, false)];
  [map, roughnessMap, normalMap].forEach((texture) => {
    texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
    texture.rotation = Math.PI / 2;
    texture.repeat.set(ROOM.long / 2.3, ROOM.wide / 2.3);
  });

  return new THREE.MeshStandardMaterial({map, roughnessMap, normalMap, roughness: 0.85});
}

// The books of one shelf, each of its own height, thickness and faded cloth.
function listShelfBooks(x, y, from, to, seed) {
  const colourList = ["#7b4a3a", "#4c5b52", "#8a7a58", "#5a4a63", "#39506a", "#9a6b45", "#6d6a62", "#a33f36", "#c5b48d"], bookList = [];
  let z = from, k = seed;
  while (z < to - 0.05) {
    const thick = 0.022 + 0.03 * noise(k), high = 0.2 + 0.07 * noise(k + 0.3);
    if (noise(k + 0.7) > 0.06) {
      bookList.push({size: [0.16, high, thick * 0.94], at: [x, y + high / 2, z + thick / 2], colour: colourList[Math.floor(noise(k + 0.5) * colourList.length)]});
    }
    z += thick;
    k += 1;
  }

  return bookList;
}

function addBooks(scene, bookList) {
  const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), paint("#ffffff", 0.8), bookList.length), dummy = new THREE.Object3D();
  bookList.forEach(({size, at, colour}, k) => {
    dummy.position.set(...at);
    dummy.scale.set(...size);
    dummy.updateMatrix();
    mesh.setMatrixAt(k, dummy.matrix);
    mesh.setColorAt(k, new THREE.Color(colour));
  });
  Object.assign(mesh, {castShadow: true, receiveShadow: true, frustumCulled: false});
  scene.add(mesh);
}

// What one sees through the windows: trees in the morning sun, out of focus.
function paintGarden() {
  const canvas = makeCanvas(1024, 512), pen = canvas.getContext("2d"), sky = pen.createLinearGradient(0, 0, 0, 512);
  [[0, "#dcebf8"], [0.55, "#f4f8f6"], [0.8, "#cfe0b4"], [1, "#9fb97c"]].forEach(([at, colour]) => sky.addColorStop(at, colour));
  pen.fillStyle = sky;
  pen.fillRect(0, 0, 1024, 512);
  pen.filter = "blur(9px)";
  for (let k = 0; k < 420; k += 1) {
    const tree = Math.floor(noise(k + 0.2) * 9), x = 60 + tree * 118 + 105 * (noise(k) - 0.5), y = 235 + 60 * noise(tree + 0.5) + 150 * (noise(k + 0.4) - 0.5);
    pen.fillStyle = `hsla(${72 + 30 * noise(k + 0.6)},${20 + 14 * noise(k + 0.1)}%,${56 + 34 * noise(k + 0.8)}%,0.6)`;
    pen.beginPath();
    pen.arc(x, y, 6 + 13 * noise(k + 0.9), 0, Math.PI * 2);
    pen.fill();
  }

  return toTexture(canvas, true);
}

// A round school clock.
function addClock(scene, [x, y, z]) {
  const dial = makeCanvas(512, 512), pen = dial.getContext("2d");
  pen.fillStyle = "#f7f3e6";
  pen.fillRect(0, 0, 512, 512);
  Object.assign(pen, {fillStyle: "#231d18", strokeStyle: "#231d18", lineCap: "round"});
  for (let k = 0; k < 60; k += 1) {
    const turn = k / 60 * Math.PI * 2, long = k % 5 ? 10 : 30;
    pen.lineWidth = k % 5 ? 3 : 10;
    pen.beginPath();
    pen.moveTo(256 + 226 * Math.cos(turn), 256 + 226 * Math.sin(turn));
    pen.lineTo(256 + (226 - long) * Math.cos(turn), 256 + (226 - long) * Math.sin(turn));
    pen.stroke();
  }
  [[-0.98, 120, 15], [-1.57, 178, 9]].forEach(([turn, long, thick]) => {
    pen.lineWidth = thick;
    pen.beginPath();
    pen.moveTo(256, 256);
    pen.lineTo(256 + long * Math.cos(turn), 256 + long * Math.sin(turn));
    pen.stroke();
  });
  const face = new THREE.Mesh(new THREE.CircleGeometry(0.2, 64), new THREE.MeshStandardMaterial({map: toTexture(dial, true), roughness: 0.6}));
  const rim = new THREE.Mesh(new THREE.TorusGeometry(0.21, 0.026, 18, 72), paint("#5b371f", 0.45));
  [[face, 0.03], [rim, 0.02]].forEach(([mesh, off]) => {
    mesh.position.set(x, y, z + off);
    Object.assign(mesh, {castShadow: true, receiveShadow: true});
    scene.add(mesh);
  });
}

// The room: cream walls over a white panelling, three tall windows on the left that let the sun in, shelves of books on the right.
export async function buildRoom(scene) {
  const {wide, back, long, high} = ROOM, half = wide / 2, front = back + long, cream = paint("#efe6d2", 0.95), white = paint("#f6f2e8", 0.6), wood = paint("#8d6a48", 0.6);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(wide, long), await loadFloor());
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(0, 0, back + long / 2);
  floor.receiveShadow = true;
  scene.add(floor);
  const ceiling = new THREE.Mesh(new THREE.PlaneGeometry(wide, long), new THREE.MeshBasicMaterial({color: "#cfc8b8"}));
  ceiling.rotation.x = Math.PI / 2;
  ceiling.position.set(0, high, back + long / 2);
  scene.add(ceiling);

  // 1. The two end walls. The one behind the last row: panelling below, and a rail of coat hooks. A camera that stands behind it sees through it, since its
  //    plaster is one plane that shows its face to the room only. The one behind the piano: a tall window on each side of the piano, a clock, trees outside.
  const last = new THREE.Mesh(new THREE.PlaneGeometry(wide, high), cream);
  last.rotation.y = Math.PI;
  last.position.set(0, high / 2, front);
  last.receiveShadow = true;
  scene.add(last);
  const panel = new THREE.Mesh(new THREE.PlaneGeometry(wide, 1.02), white);
  panel.rotation.y = Math.PI;
  panel.position.set(0, 0.51, front - 0.01);
  panel.receiveShadow = true;
  scene.add(panel);
  [[1.04, 0.05, white], [0.08, 0.16, white], [1.72, 0.11, wood]].forEach(([y, tall, material]) => box(scene, material, [wide, tall, 0.03], [0, y, front - 0.025]));
  for (let x = -half + 0.3; x < half; x += 0.36) {
    box(scene, wood, [0.03, 0.03, 0.1], [x, 1.72, front - 0.08]);
  }
  const wall = back - 0.1, low = 1.18, lintel = 3.62;
  [[-half - 0.2, -2.75], [-1.45, 1.45], [2.75, half + 0.2]].forEach(([start, end]) => box(scene, cream, [end - start, high, 0.2], [(start + end) / 2, high / 2, wall]));
  [-2.1, 2.1].forEach((x) => {
    box(scene, cream, [1.3, low, 0.2], [x, low / 2, wall]);
    box(scene, cream, [1.3, high - lintel, 0.2], [x, (high + lintel) / 2, wall]);
    box(scene, white, [1.56, 0.05, 0.3], [x, low, wall + 0.09]);
    box(scene, white, [1.62, 0.17, 0.07], [x, lintel + 0.08, wall + 0.12]);
    [-0.72, 0.72].forEach((dx) => box(scene, white, [0.15, lintel - low, 0.05], [x + dx, (lintel + low) / 2, wall + 0.115]));
    [-0.62, 0, 0.62].forEach((dx) => box(scene, white, [0.05, lintel - low, 0.06], [x + dx, (lintel + low) / 2, wall]));
    [0.02, 0.62, 1.22, 1.82, 2.41].forEach((up) => box(scene, white, [1.3, up === 1.22 ? 0.075 : 0.035, 0.05], [x, low + up, wall]));
  });
  const garden = new THREE.Mesh(new THREE.PlaneGeometry(26, 13), new THREE.MeshBasicMaterial({map: paintGarden()}));
  garden.position.set(0, 3.2, back - 7);
  scene.add(garden);
  box(scene, white, [wide, 1.02, 0.03], [0, 0.51, wall + 0.115]);
  box(scene, white, [wide, 0.05, 0.07], [0, 1.04, wall + 0.13]);
  box(scene, white, [wide, 0.16, 0.05], [0, 0.08, wall + 0.14]);
  for (let x = -half + 0.12; x < half; x += 0.24) {
    box(scene, paint("#cdc6b6"), [0.012, 0.86, 0.008], [x, 0.58, wall + 0.13]);
  }
  addClock(scene, [0, 2.95, wall + 0.1]);

  // 2. The windows on the left: the wall between them, frames with glazing bars, a sill.
  const paneList = [[1.1, 2.5], [4.3, 5.7], [7.5, 8.9]], sill = 0.95, top = 3.55;
  let from = back;
  [...paneList, [front, front]].forEach(([start, end]) => {
    box(scene, cream, [0.24, high, start - from], [-half - 0.12, high / 2, (from + start) / 2]);
    if (end > start) {
      box(scene, cream, [0.24, sill, end - start], [-half - 0.12, sill / 2, (start + end) / 2]);
      box(scene, cream, [0.24, high - top, end - start], [-half - 0.12, (high + top) / 2, (start + end) / 2]);
      box(scene, white, [0.36, 0.05, end - start + 0.2], [-half - 0.02, sill, (start + end) / 2]);
      [start + 0.03, (start + end) / 2, end - 0.03].forEach((z) => box(scene, white, [0.07, top - sill, 0.06], [-half - 0.14, (sill + top) / 2, z]));
      [sill + 0.05, sill + 0.68, sill + 1.32, sill + 1.96, top - 0.03].forEach((y) => box(scene, white, [0.05, 0.045, end - start], [-half - 0.14, y, (start + end) / 2]));
      [[start - 0.09], [end + 0.09]].forEach(([z]) => box(scene, white, [0.05, top - sill + 0.2, 0.15], [-half + 0.02, (sill + top) / 2 + 0.05, z]));
      box(scene, white, [0.06, 0.17, end - start + 0.4], [-half + 0.02, top + 0.1, (start + end) / 2]);
    }
    from = end;
  });

  // 3. The shelves on the right.
  box(scene, cream, [0.2, high, long], [half + 0.1, high / 2, back + long / 2]);
  const bookList = [];
  for (let bay = 0; bay < 4; bay += 1) {
    const start = 0.9 + bay * 2.1, end = start + 1.9;
    [start, end].forEach((z) => box(scene, wood, [0.28, 2.6, 0.045], [half - 0.14, 1.3, z]));
    for (let shelf = 0; shelf < 8; shelf += 1) {
      box(scene, wood, [0.28, 0.03, end - start], [half - 0.14, 0.12 + shelf * 0.35, (start + end) / 2]);
      if (shelf < 7) {
        bookList.push(...listShelfBooks(half - 0.16, 0.135 + shelf * 0.35, start + 0.04, end - 0.03, bay * 700 + shelf * 91 + 3));
      }
    }
  }
  addBooks(scene, bookList);
}

const WALNUT = "saturate(1.25) hue-rotate(-14deg) brightness(0.42) contrast(1.35)";

// An upright piano of dark polished wood, its lid open: {deskAt} is where a programme stands, `lean` how far it leans back.
export async function buildPiano(scene) {
  const piano = new THREE.Group(), dark = await loadSurface("oak", 1.1, {filter: WALNUT, isWood: true, roughness: 0.55, envMapIntensity: 0.8});
  const ivory = paint("#f4eedd", 0.35), ebony = paint("#121110", 0.35), brass = paint("#c59a4d", 0.3, {metalness: 0.9}), felt = paint("#7a2323", 0.95), wide = 1.5;
  scene.add(piano);
  box(piano, dark, [wide, 1.2, 0.34], [0, 0.6, -0.48]);
  box(piano, dark, [wide + 0.06, 0.035, 0.36], [0, 1.22, -0.485]);
  box(piano, dark, [wide + 0.04, 0.09, 0.4], [0, 0.045, -0.46]);
  [-0.49, 0, 0.49].forEach((x) => {                                                               // each lower panel stands in a raised frame
    [[0, 0.2], [0, -0.2]].forEach(([dx, dy]) => box(piano, dark, [0.46, 0.03, 0.025], [x + dx, 0.36 + dy, -0.3]));
    [-0.215, 0.215].forEach((dx) => box(piano, dark, [0.03, 0.4, 0.025], [x + dx, 0.36, -0.3]));
  });
  [-1, 1].forEach((side) => {
    box(piano, dark, [0.3, 0.02, 0.018], [side * 0.58, 1.17, -0.302]);
    box(piano, dark, [0.3, 0.02, 0.018], [side * 0.58, 0.99, -0.302]);
  });
  box(piano, dark, [wide, 0.05, 0.4], [0, 0.655, -0.12]);
  [-1, 1].forEach((side) => {
    box(piano, dark, [0.1, 0.17, 0.4], [side * (wide / 2 - 0.05), 0.745, -0.12]);
    const leg = new THREE.Mesh(new THREE.LatheGeometry([[0.03, 0], [0.045, 0.03], [0.03, 0.08], [0.036, 0.2], [0.058, 0.36], [0.034, 0.5], [0.055, 0.56], [0.055, 0.63]].map(([r, y]) => new THREE.Vector2(r, y)), 28), dark);
    leg.position.set(side * (wide / 2 - 0.07), 0, 0.03);
    Object.assign(leg, {castShadow: true, receiveShadow: true});
    piano.add(leg);
    box(piano, dark, [0.1, 0.06, 0.4], [side * (wide / 2 - 0.05), 0.03, -0.15]);
  });
  box(piano, dark, [wide - 0.2, 0.03, 0.03], [0, 0.69, 0.065]);
  box(piano, felt, [wide - 0.2, 0.012, 0.012], [0, 0.735, -0.145]);

  // 1. The keys: 52 white ones, and the black ones in twos and threes.
  const keyWide = (wide - 0.2) / 52;
  for (let k = 0; k < 52; k += 1) {
    const x = -(wide - 0.2) / 2 + (k + 0.5) * keyWide, key = new THREE.Mesh(new RoundedBoxGeometry(keyWide * 0.94, 0.02, 0.15, 2, 0.002), ivory);
    key.position.set(x, 0.722, -0.02);
    Object.assign(key, {castShadow: true, receiveShadow: true});
    piano.add(key);
    if (k < 51 && ![1, 4].includes(k % 7)) {
      box(piano, ebony, [keyWide * 0.55, 0.014, 0.095], [x + keyWide / 2, 0.738, -0.048]);
    }
  }

  // 2. The open lid, the desk for the music, the pedals.
  box(piano, dark, [wide - 0.02, 0.2, 0.02], [0, 0.86, -0.29]).rotation.x = -0.12;
  box(piano, dark, [0.9, 0.025, 0.12], [0, 0.955, -0.24]);
  [-0.09, 0.09].forEach((x) => {
    const pedal = new THREE.Mesh(new RoundedBoxGeometry(0.045, 0.014, 0.13, 5, 0.007), brass);
    pedal.position.set(x, 0.07, -0.21);
    pedal.rotation.x = 0.12;
    Object.assign(pedal, {castShadow: true, receiveShadow: true});
    piano.add(pedal);
  });

  return {deskAt: [0, 0.968, -0.225], lean: -0.14};
}

export function buildStool(scene, [x, z]) {
  const dark = new THREE.MeshPhysicalMaterial({color: "#4a2814", roughness: 0.42, clearcoat: 0.4}), stool = new THREE.Group(), up = new THREE.Vector3(0, 1, 0);
  const outline = [[0, 0], [0.155, 0], [0.172, 0.012], [0.176, 0.026], [0.168, 0.04], [0.15, 0.046], [0, 0.04]].map(([r, y]) => new THREE.Vector2(r, y));
  const seat = new THREE.Mesh(new THREE.LatheGeometry(outline, 64), dark);
  seat.position.y = 0.48;
  stool.add(seat);
  const joinPoints = (from, to, thick, thin) => {                                                 // a round bar from one point to another
    const [start, end] = [new THREE.Vector3(...from), new THREE.Vector3(...to)], bar = new THREE.Mesh(new THREE.CylinderGeometry(thin, thick, start.distanceTo(end), 20), dark);
    bar.position.copy(start).lerp(end, 0.5);
    bar.quaternion.setFromUnitVectors(up, end.sub(start).normalize());
    stool.add(bar);
  };
  const cornerList = [0, 1, 2, 3].map((k) => [Math.cos(k * Math.PI / 2 + 0.6), Math.sin(k * Math.PI / 2 + 0.6)]);
  cornerList.forEach(([across, along], k) => {
    const [nextAcross, nextAlong] = cornerList[(k + 1) % 4], high = k % 2 ? 0.2 : 0.16;
    joinPoints([0.19 * across, 0, 0.19 * along], [0.115 * across, 0.485, 0.115 * along], 0.014, 0.019);
    joinPoints([0.164 * across, high, 0.164 * along], [0.164 * nextAcross, high, 0.164 * nextAlong], 0.009, 0.009);
  });
  stool.traverse((part) => { part.castShadow = part.receiveShadow = true; });
  stool.position.set(x, 0, z);
  scene.add(stool);

  return stool;
}

// The chairs: `placeList` holds {x, z, turn}. Each looks to the piano, as people who sit on it do.
export async function setChairs(scene, placeList) {
  const {scene: model} = await new GLTFLoader().loadAsync(CHAIR_FILE), size = new THREE.Box3().setFromObject(model), scale = CHAIR_HIGH / (size.max.y - size.min.y);
  model.updateMatrixWorld(true);
  const middle = size.getCenter(new THREE.Vector3()), dummy = new THREE.Object3D();
  model.traverse((part) => {
    if (!part.isMesh) {
      return;
    }
    const shape = part.geometry.clone().applyMatrix4(part.matrixWorld).translate(-middle.x, -size.min.y, -middle.z).scale(scale, scale, scale).rotateY(Math.PI);
    const mesh = new THREE.InstancedMesh(shape, part.material, placeList.length);
    placeList.forEach(({x, z, turn = 0}, k) => {
      dummy.position.set(x, 0, z);
      dummy.rotation.y = turn;
      dummy.updateMatrix();
      mesh.setMatrixAt(k, dummy.matrix);
      mesh.setColorAt(k, new THREE.Color().setHSL(0.09, 0.18, 0.86 + 0.1 * noise(k + 0.4)));
    });
    Object.assign(mesh, {castShadow: true, receiveShadow: true, frustumCulled: false});
    scene.add(mesh);
  });
}

// The rows, each chair a little off its place, as people leave them.
export const listRowPlaces = () => Array.from({length: ROWS.count}, (_, row) => ROWS.seatList.map((x, seat) => {
  const k = row * 17 + seat * 5 + 2;
  return {row, seat, x: x + 0.05 * (noise(k) - 0.5), z: ROWS.first + row * ROWS.step + 0.07 * (noise(k + 0.3) - 0.5), turn: 0.12 * (noise(k + 0.6) - 0.5)};
})).flat();

// A man's felt hat, its brim turned a little, a dent in its crown.
export function buildHat(colour = "#4a4038", bandColour = "#1f1a18") {
  const hat = new THREE.Group(), felt = paint(colour, 1, {side: THREE.DoubleSide}), band = paint(bandColour, 0.55);
  const outline = [[0.0, 0.098], [0.03, 0.1], [0.06, 0.108], [0.078, 0.104], [0.088, 0.085], [0.094, 0.05], [0.098, 0.012], [0.102, 0.002], [0.125, 0.0], [0.15, 0.004], [0.165, 0.012], [0.168, 0.016], [0.164, 0.014], [0.15, 0.007], [0.125, 0.003], [0.1, 0.004]];
  const crown = new THREE.LatheGeometry(outline.map(([r, y]) => new THREE.Vector2(r, y)), 72), place = crown.attributes.position;
  for (let k = 0; k < place.count; k += 1) {
    const x = place.getX(k), y = place.getY(k), z = place.getZ(k), far = Math.hypot(x, z);
    const dent = far < 0.09 && y > 0.05 ? 0.035 * Math.exp(-((x / 0.022) ** 2)) * (0.5 + z / 0.18) : 0, brim = far > 0.105 ? 0.22 * (far - 0.105) * ((x / far) ** 2 - 1.3 * (z > 0 ? (z / far) ** 2 : 0)) : 0;
    place.setXYZ(k, x * 0.93, y - dent + brim, z * 1.1);
  }
  crown.computeVertexNormals();
  const ribbon = new THREE.Mesh(new THREE.CylinderGeometry(0.0975, 0.1005, 0.026, 64, 1, true), band);
  ribbon.scale.set(0.93, 1, 1.1);
  ribbon.position.y = 0.022;
  hat.add(new THREE.Mesh(crown, felt), ribbon);
  hat.traverse((part) => { part.castShadow = part.receiveShadow = true; });

  return hat;
}

// The grain of leather: small dark creases between raised spots.
function drawLeather() {
  const canvas = makeCanvas(512, 512), pen = canvas.getContext("2d");
  pen.fillStyle = "#777";
  pen.fillRect(0, 0, 512, 512);
  for (let k = 0; k < 5200; k += 1) {
    pen.fillStyle = noise(k + 0.7) > 0.5 ? "rgba(255,255,255,0.22)" : "rgba(0,0,0,0.25)";
    pen.beginPath();
    pen.ellipse(512 * noise(k), 512 * noise(k + 0.37), 2 + 4 * noise(k + 0.2), 1.5 + 2 * noise(k + 0.5), Math.PI * noise(k + 0.9), 0, Math.PI * 2);
    pen.fill();
  }

  return toTexture(canvas, false);
}

// A coat folded once and laid down, soft at its edges.
function buildFoldedCoat(colour) {
  const coat = new THREE.Group(), cloth = paint(colour, 1);
  [[0.36, 0.05, 0.3, 0.025], [0.33, 0.045, 0.25, 0.068]].forEach(([wide, tall, deep, up], layer) => {
    const shape = new RoundedBoxGeometry(wide, tall, deep, 10, 0.022), place = shape.attributes.position;
    for (let k = 0; k < place.count; k += 1) {
      const x = place.getX(k), z = place.getZ(k);
      place.setY(k, place.getY(k) + 0.007 * Math.sin(x * 31 + layer * 2) * Math.cos(z * 23) - 0.09 * Math.max(0, Math.abs(x) - 0.13));
    }
    shape.computeVertexNormals();
    const mesh = new THREE.Mesh(shape, cloth);
    mesh.position.set(0.01 * layer, up, 0.015 * layer);
    mesh.rotation.y = 0.07 * layer;
    coat.add(mesh);
  });
  coat.traverse((part) => { part.castShadow = part.receiveShadow = true; });

  return coat;
}

// What the other guests left on their chairs: hats, bags and coats in quiet colours, so that the couple's red bag stands alone.
export function layGuestThings(scene, placeList) {
  const kindList = [() => buildHat("#c9bda0", "#4d5a68"), () => buildHandbag("#d8ccb2"), () => buildFoldedCoat("#5d6a78"), () => buildHat("#6f7378", "#2b2d31"), () => buildFoldedCoat("#a99a80"), () => buildHandbag("#39465a"), () => buildFoldedCoat("#6b6a5e")];
  placeList.forEach(({x, z, row, seat}) => {
    const thing = kindList[(row * 3 + seat * 2 + (seat > 3 ? 1 : 0)) % kindList.length]();
    thing.position.set(x, SEAT_HIGH, z);
    thing.rotation.y = 0.9 * (noise(row * 13 + seat) - 0.5);
    scene.add(thing);
  });
}

// A woman's leather handbag with a clasp and a round handle, standing on its foot.
export function buildHandbag(colour = "#a3241f") {
  const bag = new THREE.Group(), leather = new THREE.MeshPhysicalMaterial({color: colour, roughness: 0.5, clearcoat: 0.25, bumpMap: drawLeather(), bumpScale: 1.2}), brass = paint("#d0a550", 0.28, {metalness: 0.95});
  const body = new RoundedBoxGeometry(0.27, 0.18, 0.1, 8, 0.035), place = body.attributes.position;
  for (let k = 0; k < place.count; k += 1) {
    const up = place.getY(k) / 0.18 + 0.5;
    place.setXYZ(k, place.getX(k) * (1 - 0.2 * up), place.getY(k), place.getZ(k) * (1.12 - 0.62 * up));
  }
  body.computeVertexNormals();
  const add = (geometry, material, at) => { const mesh = new THREE.Mesh(geometry, material); mesh.position.set(...at); bag.add(mesh); return mesh; };
  add(body, leather, [0, 0.09, 0]);
  add(new THREE.CapsuleGeometry(0.007, 0.2, 6, 12).rotateZ(Math.PI / 2), brass, [0, 0.178, 0]);
  [-0.008, 0.008].forEach((x) => { add(new THREE.SphereGeometry(0.011, 18, 14), brass, [x, 0.192, 0]); });
  add(new THREE.TorusGeometry(0.075, 0.0075, 12, 40, Math.PI), leather, [0, 0.178, 0]).scale.set(1, 1.25, 1);
  [-0.075, 0.075].forEach((x) => { add(new THREE.TorusGeometry(0.011, 0.003, 8, 18), brass, [x, 0.176, 0]); });
  bag.traverse((part) => { part.castShadow = part.receiveShadow = true; });

  return bag;
}
