// The gramophone of the gramophone look and the room it stands in: a table in the sun before a plain wall, a box of wood, a record with its label,
// a brass horn, and the arm with the needle. x to the right, y away from the viewer, z up from the table.
import * as THREE from "three";
import {RoundedBoxGeometry} from "three/addons/geometries/RoundedBoxGeometry.js";

import {makeCanvas, noise, toTexture} from "./daylight_room.mjs";

export const FONT = "Playfair Display";
const WOOD_FOLDER = "../../assets/book/", RECORD_PIXELS = 2048, WALL_PIXELS = 1024;
const BOX = {wide: 1.62, high: 0.46, stepList: [[1.12, 0, 0.09], [1.05, 0.09, 0.05], [1, 0.14, 0.27], [1.05, 0.41, 0.05]]};   // each step: its part of the box's width, its height over the table, how thick
const HORN = {rows: 90, columns: 160, long: 1.62, petals: 8};
export const DISC = {radius: 0.7, z: 0.56}, PIVOT = new THREE.Vector3(0.62, 0.66, 0.78), ARM = {long: 0.86, start: 0.17, end: 0.31};   // the arm's turn at the record's rim and near its label

export const standard = (more) => new THREE.MeshStandardMaterial({roughness: 0.5, ...more});
export function cast(mesh) {
  mesh.castShadow = mesh.receiveShadow = true;

  return mesh;
}

// The table and the wall; gives the wood's picture, which the box is made of too.
export async function buildRoom(scene) {
  const loader = new THREE.TextureLoader();
  const [map, bumpMap, roughnessMap] = await Promise.all(["table-colour.jpg", "table-bumps.jpg", "table-shine.jpg"].map((name) => loader.loadAsync(WOOD_FOLDER + name)));
  [map, bumpMap, roughnessMap].forEach((one) => { one.wrapS = one.wrapT = THREE.RepeatWrapping; one.repeat.set(3, 2); one.anisotropy = 8; });
  map.colorSpace = THREE.SRGBColorSpace;
  const table = cast(new THREE.Mesh(new THREE.PlaneGeometry(16, 9), standard({map, bumpMap, roughnessMap, bumpScale: 1.2})));
  table.position.y = -1.6;
  scene.add(table);

  const canvas = makeCanvas(WALL_PIXELS, WALL_PIXELS), pen = canvas.getContext("2d");
  pen.fillStyle = "#dcd2bb";
  pen.fillRect(0, 0, WALL_PIXELS, WALL_PIXELS);
  for (let k = 0; k < 900; k += 1) {                                               // plaster is never one tone
    pen.fillStyle = noise(k) > 0.5 ? "rgba(255,250,235,0.05)" : "rgba(120,100,70,0.035)";
    pen.beginPath();
    pen.ellipse(noise(k * 1.3) * WALL_PIXELS, noise(k * 2.1) * WALL_PIXELS, 20 + 90 * noise(k * 3.7), 14 + 50 * noise(k * 4.9), noise(k * 5.3) * 3, 0, Math.PI * 2);
    pen.fill();
  }
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(18, 12), standard({map: toTexture(canvas, true), roughness: 0.95}));
  wall.rotation.x = Math.PI / 2;
  wall.position.set(0, 2.6, 5);
  wall.receiveShadow = true;
  scene.add(wall);

  return map;
}

// The soft dark where a thing rests on what is under it: light from the room does not get in there, which the sun's shadow alone does not show.
function buildContactShadow(wide, deep, strength) {
  const canvas = makeCanvas(512, 512), pen = canvas.getContext("2d");
  pen.shadowColor = `rgba(0,0,0,${strength})`;
  pen.shadowBlur = 56;
  pen.shadowOffsetX = 1024;                                                          // only the blurred shadow of the shape lands on the canvas
  pen.fillStyle = "#000000";
  pen.fillRect(96 - 1024, 96, 320, 320);
  const shade = new THREE.Mesh(new THREE.PlaneGeometry(wide * 1.6, deep * 1.6), new THREE.MeshBasicMaterial({map: toTexture(canvas, true), transparent: true, depthWrite: false}));
  shade.position.z = 0.003;

  return shade;
}

// The wooden box: rounded and moulded steps, a brass plate on the front, brass screws at the lid's corners and the crank at its side.
function buildBox(grain) {
  const box = new THREE.Group(), wood = new THREE.MeshPhysicalMaterial({map: grain, color: "#a8744a", roughness: 0.34, clearcoat: 0.6, clearcoatRoughness: 0.22, envMapIntensity: 1.1});
  const brass = standard({color: "#c8964a", metalness: 1, roughness: 0.3, envMapIntensity: 1.6}), front = -BOX.wide / 2, side = BOX.wide / 2;
  const add = (mesh, x, y, z) => { mesh.position.set(x, y, z); box.add(cast(mesh)); return mesh; };
  BOX.stepList.forEach(([part, z, high]) => {
    add(new THREE.Mesh(new RoundedBoxGeometry(BOX.wide * part, BOX.wide * part, high, 5, Math.min(0.03, high * 0.45)), wood), 0, 0, z + high / 2);
  });
  [0.175, 0.385].forEach((z) => {                                                    // a moulding all round the body
    add(new THREE.Mesh(new RoundedBoxGeometry(BOX.wide * 1.015, BOX.wide * 1.015, 0.022, 3, 0.01), wood), 0, 0, z);
  });
  add(new THREE.Mesh(new RoundedBoxGeometry(0.42, 0.014, 0.11, 3, 0.005), brass), 0, front - 0.004, 0.28);
  [-1, 1].forEach((across) => {
    const plateScrew = add(new THREE.Mesh(new THREE.SphereGeometry(0.014, 20, 12), brass), across * 0.175, front - 0.012, 0.28);
    plateScrew.scale.y = 0.5;
    [-1, 1].forEach((deep) => {
      const screw = add(new THREE.Mesh(new THREE.SphereGeometry(0.024, 24, 14), brass), across * (side - 0.07) * 1.02, deep * (side - 0.07) * 1.02, BOX.high + 0.002);
      screw.scale.z = 0.45;
    });
  });
  const escutcheon = add(new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.025, 40), brass), side + 0.008, -0.22, 0.27);
  escutcheon.rotation.z = Math.PI / 2;
  box.add(buildPipe([[side, -0.22, 0.27], [side + 0.16, -0.22, 0.27], [side + 0.19, -0.26, 0.24], [side + 0.19, -0.44, 0.16], [side + 0.23, -0.47, 0.15]], 0.022, brass));
  const knob = add(new THREE.Mesh(new THREE.CapsuleGeometry(0.04, 0.09, 8, 24), wood), side + 0.3, -0.47, 0.15);
  knob.rotation.z = Math.PI / 2;

  return box;
}

// The record's face with its grooves (a second picture says how high they stand) and its label.
function paintRecord({singer, titleLines, year}) {
  const middle = RECORD_PIXELS / 2, face = makeCanvas(RECORD_PIXELS, RECORD_PIXELS), pen = face.getContext("2d"), bump = makeCanvas(RECORD_PIXELS, RECORD_PIXELS), relief = bump.getContext("2d");
  pen.fillStyle = "#121110";
  pen.fillRect(0, 0, RECORD_PIXELS, RECORD_PIXELS);
  relief.fillStyle = "#808080";
  relief.fillRect(0, 0, RECORD_PIXELS, RECORD_PIXELS);
  for (let radius = 330; radius < 985; radius += 5) {                              // a little uneven, so the light plays on them as they turn
    relief.strokeStyle = noise(radius) > 0.5 ? "#a8a8a8" : "#565656";
    relief.lineWidth = 2;
    relief.beginPath();
    relief.arc(middle + 3 * noise(radius * 2), middle, radius, 0, Math.PI * 2);
    relief.stroke();
  }
  [520, 700, 860].forEach((radius) => { pen.strokeStyle = "rgba(255,255,255,0.05)"; pen.lineWidth = 16; pen.beginPath(); pen.arc(middle, middle, radius, 0.2, 4.4); pen.stroke(); });
  pen.fillStyle = "#7c1f1c";
  pen.beginPath();
  pen.arc(middle, middle, 312, 0, Math.PI * 2);
  pen.fill();
  pen.strokeStyle = pen.fillStyle = "#e3c37c";
  pen.lineWidth = 6;
  [296, 90].forEach((radius) => { pen.beginPath(); pen.arc(middle, middle, radius, 0, Math.PI * 2); pen.stroke(); });
  pen.textAlign = "center";
  pen.font = `700 58px "${FONT}"`;
  pen.fillText(singer.toUpperCase(), middle, 880, 480);
  pen.font = `600 34px "${FONT}"`;
  titleLines.forEach((line, k) => pen.fillText(line, middle, 1160 + k * 42, 440));
  pen.fillText(year, middle, 1160 + titleLines.length * 42 + 26);

  return {face, bump};
}

function buildRecord(label) {
  const record = new THREE.Group(), {face, bump} = paintRecord(label);
  const top = new THREE.MeshPhysicalMaterial({map: toTexture(face, true), bumpMap: toTexture(bump, false), bumpScale: 1.6, roughness: 0.34, clearcoat: 0.5, clearcoatRoughness: 0.25, envMapIntensity: 1.5});
  const rim = standard({color: "#0d0c0c", roughness: 0.4}), disc = cast(new THREE.Mesh(new THREE.CylinderGeometry(DISC.radius, DISC.radius, 0.018, 128), [rim, top, rim]));
  const plate = cast(new THREE.Mesh(new THREE.CylinderGeometry(DISC.radius * 1.03, DISC.radius * 1.03, 0.05, 96), standard({color: "#2f4a36", roughness: 0.95})));
  const pin = cast(new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.07, 20), standard({color: "#d9d4c8", metalness: 1, roughness: 0.25})));
  [disc, plate, pin].forEach((one) => { one.rotation.x = Math.PI / 2; });
  plate.position.z = -0.034;
  pin.position.z = 0.03;
  record.add(disc, plate, pin);
  record.position.z = DISC.z;

  return record;
}

// The horn as one sheet of brass: a pipe that opens slowly, then flares into its petals.
function buildHorn(brass, inside) {
  const {rows, columns, long, petals} = HORN, points = [], uvs = [], faces = [];
  for (let row = 0; row <= rows; row += 1) {
    const part = row / rows, wide = 0.055 + 0.16 * part + 0.62 * part ** 5.2, petal = 0.07 * part ** 7;
    for (let column = 0; column <= columns; column += 1) {
      const turn = column / columns * Math.PI * 2, fold = Math.abs(Math.cos(turn * petals / 2)), radius = wide * (1 + petal * 2.2 * (fold - 0.5)) - (fold < 0.12 ? 0.012 * part ** 3 : 0);
      points.push(radius * Math.cos(turn), radius * Math.sin(turn), part * long - petal * 1.4 * (1 - fold));
      uvs.push(column / columns, part);
    }
  }
  for (let row = 0; row < rows; row += 1) {
    for (let column = 0; column < columns; column += 1) {
      const a = row * (columns + 1) + column, b = a + columns + 1;
      faces.push(a, a + 1, b, b, a + 1, b + 1);
    }
  }
  const sheet = new THREE.BufferGeometry();
  sheet.setAttribute("position", new THREE.Float32BufferAttribute(points, 3));
  sheet.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  sheet.setIndex(faces);
  sheet.computeVertexNormals();
  const horn = new THREE.Group();
  horn.add(cast(new THREE.Mesh(sheet, brass)), cast(new THREE.Mesh(sheet, inside)));
  const at = (row, column) => new THREE.Vector3().fromArray(points, (row * (columns + 1) + column) * 3);
  const rim = new THREE.CatmullRomCurve3(Array.from({length: columns}, (_, column) => at(rows, column)), true);
  horn.add(cast(new THREE.Mesh(new THREE.TubeGeometry(rim, columns * 2, 0.014, 12, true), brass)));    // the rolled edge of the mouth
  for (let k = 0; k < petals; k += 1) {                                              // the seams where the petals are joined
    const column = Math.round((k + 0.5) * columns / petals) % columns, seam = new THREE.CatmullRomCurve3(Array.from({length: 16}, (_, step) => at(Math.round(step * rows / 15), column)));
    horn.add(cast(new THREE.Mesh(new THREE.TubeGeometry(seam, 60, 0.0055, 8), brass)));
  }

  return horn;
}

function buildPipe(pointList, wide, material) {
  const line = new THREE.CatmullRomCurve3(pointList.map((point) => new THREE.Vector3(...point)));

  return cast(new THREE.Mesh(new THREE.TubeGeometry(line, 60, wide, 24), material));
}

// label: {singer, titleLines, year}. Gives the two parts that move: {record, arm}.
export function buildMachine(scene, grain, label) {
  const brass = standard({color: "#d3a04c", metalness: 1, roughness: 0.27, envMapIntensity: 1.7}), inside = Object.assign(brass.clone(), {side: THREE.BackSide});
  const steel = standard({color: "#cfc9bd", metalness: 1, roughness: 0.28, envMapIntensity: 1.4}), record = buildRecord(label), horn = buildHorn(brass, inside), {x, y, z} = PIVOT;
  const underPlate = buildContactShadow(DISC.radius * 2, DISC.radius * 2, 0.55);
  underPlate.position.z = BOX.high + 0.004;
  scene.add(buildContactShadow(BOX.wide, BOX.wide, 0.85), underPlate, buildBox(grain), record);

  // 1. the holder behind the record carries the pipe up into the horn
  scene.add(buildPipe([[x, y, BOX.high], [x, y, z - 0.12], [x, y, z + 0.02]], 0.06, brass),
            buildPipe([[x, y, z], [x + 0.02, y + 0.1, z + 0.16], [x - 0.02, y + 0.2, z + 0.42], [x - 0.12, y + 0.16, z + 0.66]], 0.056, brass));
  horn.position.set(x - 0.12, y + 0.16, z + 0.66);
  horn.lookAt(x - 0.95, y - 1.05, z + 1.5);
  scene.add(horn);

  // 2. the arm, with the sound box and the needle at its end
  const arm = new THREE.Group(), collar = cast(new THREE.Mesh(new THREE.TorusGeometry(0.065, 0.014, 16, 40), steel)), soundBox = cast(new THREE.Mesh(new THREE.CylinderGeometry(0.105, 0.105, 0.045, 48), steel));
  const needle = cast(new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.007, 0.13, 10), steel));
  soundBox.rotation.z = Math.PI / 2;
  soundBox.position.set(0, -ARM.long, -0.09);
  needle.position.set(0, -ARM.long - 0.03, -0.19);
  needle.rotation.x = Math.PI / 2 + 0.5;
  arm.add(collar, buildPipe([[0, 0, 0.02], [0, -0.25, 0.05], [0, -0.62, 0.02], [0, -ARM.long + 0.03, -0.06]], 0.034, brass), soundBox, needle);
  arm.position.copy(PIVOT);
  scene.add(arm);

  return {record, arm};
}
