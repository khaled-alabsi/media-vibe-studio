// The gramophone of the gramophone look and the room it stands in: a table in the sun before a plain wall, a box of wood, a record with its label,
// a brass horn, and the arm with the needle. x to the right, y away from the viewer, z up from the table.
import * as THREE from "three";
import {RoundedBoxGeometry} from "three/addons/geometries/RoundedBoxGeometry.js";

import {makeCanvas, noise, toTexture} from "./daylight_room.mjs";

export const FONT = "Playfair Display";
const WOOD_FOLDER = "../../assets/book/", RECORD_PIXELS = 2048, WALL_PIXELS = 1024;
const BOX = {wide: 1.62, high: 0.46, stepList: [[1.12, 0, 0.14], [1.05, 0.14, 0.03], [1, 0.17, 0.24], [1.05, 0.41, 0.05]]}, FOOT_HIGH = 0.085;   // each step: its part of the box's width, its height over the table, how thick; the lowest stands on feet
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

// A hundred years of use: fine scratches in every direction, short and long.
function scratch(pen, size, count, colour, widest) {
  pen.strokeStyle = colour;
  for (let k = 0; k < count; k += 1) {
    const x = noise(k * 13.1) * size, y = noise(k * 14.3) * size, long = 4 + size * 0.09 * noise(k * 15.7) ** 3, turn = noise(k * 16.9) * Math.PI;
    pen.lineWidth = 0.6 + widest * noise(k * 17.3) ** 4;
    pen.beginPath();
    pen.moveTo(x, y);
    pen.quadraticCurveTo(x + long * 0.5 * Math.cos(turn) + 2, y + long * 0.5 * Math.sin(turn) - 2, x + long * Math.cos(turn), y + long * Math.sin(turn));
    pen.stroke();
  }
}

// Specks of dust, most of them tiny, a few gathered fluffs and hairs.
function strew(pen, size, count, colour, grain = 1) {
  pen.fillStyle = pen.strokeStyle = colour;
  for (let k = 0; k < count; k += 1) {
    pen.beginPath();
    pen.arc(noise(k * 18.1) * size, noise(k * 19.7) * size, grain * (0.5 + 2.6 * noise(k * 20.3) ** 6), 0, Math.PI * 2);
    pen.fill();
  }
  pen.lineWidth = 0.9 * grain;
  for (let k = 0; k < count / 260; k += 1) {
    const x = noise(k * 21.1) * size, y = noise(k * 22.7) * size;
    pen.beginPath();
    pen.moveTo(x, y);
    pen.bezierCurveTo(x + 24 * noise(k * 23.3), y - 14, x + 8, y + 22 * noise(k * 24.1), x + 30 * noise(k * 25.7) - 6, y + 12);
    pen.stroke();
  }
}

// Draws a soft layer: the shapes go onto a sheet of their own, which is blurred once. A blur on every shape costs the graphics
// card so much that the browser can no longer capture the picture.
const layerBySize = new Map();                  // one sheet for each size, wiped and used again
function softened(pen, size, radius, draw) {
  if (!layerBySize.has(size)) {
    layerBySize.set(size, penOf(makeCanvas(size, size)));
  }
  const sheet = layerBySize.get(size);
  sheet.clearRect(0, 0, size, size);
  sheet.save();
  draw(sheet);
  sheet.restore();
  pen.save();
  pen.filter = `blur(${radius}px)`;
  pen.drawImage(sheet.canvas, 0, 0);
  pen.restore();
}

// A canvas painted in the computer's own memory. Painted on the graphics card, these large layers took so much of it that the
// browser lost its 3D picture in the middle of a video.
function penOf(canvas) {
  return canvas.getContext("2d", {willReadFrequently: true});
}

// Soft stains: where hands, damp and time have darkened a thing.
function blotch(pen, size, count, colour, largest) {
  softened(pen, size, Math.ceil(largest / 5), (sheet) => {
    sheet.fillStyle = colour;
    for (let k = 0; k < count; k += 1) {
      sheet.beginPath();
      sheet.ellipse(noise(k * 26.3) * size, noise(k * 27.9) * size, 3 + largest * noise(k * 28.1) ** 2, 2 + largest * 0.6 * noise(k * 29.3) ** 2, noise(k * 30.7) * 3, 0, Math.PI * 2);
      sheet.fill();
    }
  });
}

// A sheet of dust lying on a flat thing: a dull film gathered in patches, with fine grains and a few hairs in it. `pixels` is the
// sheet's side, large enough that a grain stays a grain on the screen.
function buildDust(wide, deep, count, z, pixels) {
  const canvas = makeCanvas(pixels, pixels), pen = penOf(canvas);
  blotch(pen, pixels, 90, "rgba(176,160,134,0.11)", pixels / 9);
  strew(pen, pixels, count, "rgba(196,180,150,0.42)");
  const dust = new THREE.Mesh(new THREE.PlaneGeometry(wide, deep), new THREE.MeshBasicMaterial({map: toTexture(canvas, true), transparent: true, depthWrite: false}));
  dust.position.z = z;

  return dust;
}

// Walnut with its figure: long streaks of darker and lighter wood, finer than the table's, so the box reads as another piece of wood.
function paintWalnut() {
  const canvas = makeCanvas(1024, 1024), pen = penOf(canvas);
  pen.fillStyle = "#6a3b1f";
  pen.fillRect(0, 0, 1024, 1024);
  pen.filter = "blur(18px)";                                                        // the clouds of the figure under the grain
  for (let k = 0; k < 130; k += 1) {
    pen.fillStyle = noise(k * 8.3) > 0.5 ? "rgba(35,14,4,0.34)" : "rgba(190,122,66,0.22)";
    pen.beginPath();
    pen.ellipse(noise(k * 9.1) * 1024, noise(k * 9.7) * 1024, 40 + 150 * noise(k * 10.3), 8 + 34 * noise(k * 11.9), 0.25 * (noise(k * 12.7) - 0.5), 0, Math.PI * 2);
    pen.fill();
  }
  pen.filter = "blur(1px)";
  for (let k = 0; k < 190; k += 1) {                                                // broken, wandering lines of grain
    const left = noise(k * 1.3) * 1100 - 250, high = noise(k * 1.7) * 1024, long = 140 + 620 * noise(k * 2.9), sway = 4 + 30 * noise(k * 2.3) ** 2;
    pen.strokeStyle = noise(k * 3.1) > 0.35 ? `rgba(28,10,2,${0.08 + 0.22 * noise(k * 4.3)})` : `rgba(222,158,96,${0.05 + 0.12 * noise(k * 5.9)})`;
    pen.lineWidth = 1 + 4 * noise(k * 6.7) ** 3;
    pen.beginPath();
    pen.moveTo(left, high);
    pen.bezierCurveTo(left + long * 0.3, high + sway, left + long * 0.66, high - sway, left + long, high + sway * (noise(k * 7.9) - 0.5));
    pen.stroke();
  }
  blotch(pen, 1024, 70, "rgba(18,8,2,0.4)", 70);                                    // darkened by hands
  softened(pen, 1024, 5, (sheet) => {                                               // the varnish is rubbed pale along every edge
    sheet.strokeStyle = "rgba(216,166,112,0.55)";
    for (let k = 0; k < 240; k += 1) {
      const at = noise(k * 31.3) * 1024, long = 10 + 90 * noise(k * 32.9), inset = 3 + 12 * noise(k * 33.1), edge = k % 4;
      sheet.lineWidth = 3 + 12 * noise(k * 34.7) ** 2;
      sheet.beginPath();
      sheet.moveTo(edge === 0 ? at : edge === 1 ? 1024 - inset : edge === 2 ? at : inset, edge === 0 ? inset : edge === 1 ? at : edge === 2 ? 1024 - inset : at);
      sheet.lineTo(edge % 2 === 0 ? at + long : (edge === 1 ? 1024 - inset : inset), edge % 2 === 0 ? (edge === 0 ? inset : 1024 - inset) : at + long);
      sheet.stroke();
    }
  });
  scratch(pen, 1024, 420, "rgba(236,200,150,0.5)", 1.8);
  scratch(pen, 1024, 160, "rgba(20,8,2,0.55)", 2);
  strew(pen, 1024, 700, "rgba(206,188,156,0.3)");

  return toTexture(canvas, true);
}

// The wooden box on its four turned feet: moulded steps, a raised panel in a gilt line on each side that is seen, brass corners, a plate,
// the speed knob and the brake on its lid, and the crank at its side.
function buildBox() {
  const box = new THREE.Group(), walnut = paintWalnut(), wood = new THREE.MeshPhysicalMaterial({map: walnut, roughness: 0.3, clearcoat: 0.9, clearcoatRoughness: 0.14, envMapIntensity: 1.25});
  const brass = standard({color: "#c59a52", ...wearBrass(), metalness: 1, roughness: 0.62, envMapIntensity: 1.7}), front = -BOX.wide / 2, side = BOX.wide / 2;
  const add = (mesh, x, y, z) => { mesh.position.set(x, y, z); box.add(cast(mesh)); return mesh; };
  const block = (wide, deep, high, round, material) => new THREE.Mesh(new RoundedBoxGeometry(wide, deep, high, 5, round), material);
  [-1, 1].forEach((across) => [-1, 1].forEach((deep) => {
    const foot = [[0, 0], [0.05, 0], [0.085, 0.022], [0.07, 0.05], [0.045, 0.06], [0.075, 0.078], [0.08, 0.095], [0, 0.095]].map(([wide, up]) => new THREE.Vector2(wide, up));
    const turned = add(new THREE.Mesh(new THREE.LatheGeometry(foot, 40), wood), across * (side - 0.03), deep * (side - 0.03), 0);
    turned.rotation.x = Math.PI / 2;
  }));
  BOX.stepList.forEach(([part, z, high], k) => {
    const lift = k === 0 ? FOOT_HIGH : 0;                                           // the lowest step stands on the feet
    add(block(BOX.wide * part, BOX.wide * part, high - lift, Math.min(0.03, (high - lift) * 0.45), wood), 0, 0, z + lift + (high - lift) / 2);
  });
  [0.175, 0.385].forEach((z) => add(block(BOX.wide * 1.02, BOX.wide * 1.02, 0.024, 0.011, wood), 0, 0, z));
  [0.197, 0.363].forEach((z) => add(block(BOX.wide * 1.004, BOX.wide * 1.004, 0.006, 0.0025, brass), 0, 0, z));     // the gilt lines
  add(block(1.2, 0.03, 0.13, 0.012, wood), 0, front - 0.006, 0.28);                 // the raised panel in front, and at the side
  add(block(0.03, 1.2, 0.13, 0.012, wood), side + 0.006, 0, 0.28);
  add(block(0.42, 0.012, 0.09, 0.005, brass), 0, front - 0.024, 0.28);
  [-1, 1].forEach((across) => {
    const plateScrew = add(new THREE.Mesh(new THREE.SphereGeometry(0.014, 20, 12), brass), across * 0.175, front - 0.03, 0.28);
    plateScrew.scale.y = 0.5;
    [0.15, 0.4].forEach((z) => [-1, 1].forEach((deep) => add(block(0.05, 0.05, 0.035, 0.008, brass), across * (side - 0.012), deep * (side - 0.012), z)));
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
  const dial = add(new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.07, 0.022, 40), brass), -0.62, -0.66, BOX.high + 0.012);
  const dialTop = add(new THREE.Mesh(new THREE.SphereGeometry(0.03, 24, 16), brass), -0.62, -0.66, BOX.high + 0.03);
  dial.rotation.x = Math.PI / 2;
  dialTop.scale.z = 0.6;
  box.add(buildPipe([[0.56, -0.66, BOX.high], [0.56, -0.66, BOX.high + 0.07], [0.66, -0.6, BOX.high + 0.085]], 0.012, brass));
  add(new THREE.Mesh(new THREE.SphereGeometry(0.026, 24, 16), brass), 0.66, -0.6, BOX.high + 0.085);

  return box;
}

// The record's face with its grooves (a second picture says how high they stand) and its label.
function paintRecord({singer, titleLines, year}) {
  const middle = RECORD_PIXELS / 2, face = makeCanvas(RECORD_PIXELS, RECORD_PIXELS), pen = penOf(face), bump = makeCanvas(RECORD_PIXELS, RECORD_PIXELS), relief = penOf(bump);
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

  // a record played for years: a browned label, scuffs across the grooves and dust in them
  pen.save();
  pen.beginPath();
  pen.arc(middle, middle, 312, 0, Math.PI * 2);
  pen.clip();
  blotch(pen, RECORD_PIXELS, 420, "rgba(190,150,90,0.3)", 46);
  blotch(pen, RECORD_PIXELS, 260, "rgba(40,16,8,0.4)", 22);
  scratch(pen, RECORD_PIXELS, 900, "rgba(240,220,180,0.4)", 2);
  pen.restore();
  scratch(pen, RECORD_PIXELS, 520, "rgba(200,192,180,0.32)", 3.4);
  strew(pen, RECORD_PIXELS, 1500, "rgba(164,152,132,0.34)", 1.6);                  // faint: bright specks read as stars on a still record
  pen.lineWidth = 2.6;                                                              // a few long scratches right across the grooves
  pen.strokeStyle = "rgba(214,208,196,0.4)";
  for (let k = 0; k < 7; k += 1) {
    const turn = noise(k * 41.3) * Math.PI * 2, reach = 420 + 420 * noise(k * 43.7), sweep = 0.35 + 0.5 * noise(k * 47.1);
    pen.beginPath();
    pen.moveTo(middle + reach * Math.cos(turn), middle + reach * Math.sin(turn));
    pen.quadraticCurveTo(middle + (reach - 130) * Math.cos(turn + sweep / 2), middle + (reach - 130) * Math.sin(turn + sweep / 2),
                         middle + (reach + 90) * Math.cos(turn + sweep), middle + (reach + 90) * Math.sin(turn + sweep));
    pen.stroke();
  }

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
  const nickel = standard({color: "#dcd8ce", metalness: 1, roughness: 0.18, envMapIntensity: 1.6});
  const rimRing = cast(new THREE.Mesh(new THREE.TorusGeometry(DISC.radius * 1.03, 0.012, 16, 160), nickel)), cap = cast(new THREE.Mesh(new THREE.SphereGeometry(0.026, 24, 16), nickel));
  rimRing.position.z = -0.034;
  cap.position.z = 0.06;
  record.add(disc, plate, pin, rimRing, cap);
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

// The two bright fans the window's light draws across a record's grooves. They stay where the light is while the record turns under them.
function buildSheen() {
  const canvas = makeCanvas(1024, 1024), pen = canvas.getContext("2d"), fans = pen.createConicGradient(-0.7, 512, 512);
  [[0, 0], [0.04, 0.05], [0.08, 0.13], [0.12, 0.05], [0.18, 0], [0.5, 0], [0.54, 0.04], [0.58, 0.1], [0.62, 0.04], [0.68, 0], [1, 0]].forEach(([at, strength]) => fans.addColorStop(at, `rgba(255,236,205,${strength})`));
  pen.fillStyle = fans;
  pen.beginPath();
  pen.arc(512, 512, 505, 0, Math.PI * 2);
  pen.arc(512, 512, 170, 0, Math.PI * 2, true);
  pen.fill();
  const sheen = new THREE.Mesh(new THREE.PlaneGeometry(DISC.radius * 2, DISC.radius * 2),
                               new THREE.MeshBasicMaterial({map: toTexture(canvas, true), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending}));
  sheen.position.z = DISC.z + 0.016;

  return sheen;
}

// Old brass has tarnished: brown and greenish clouds, dark spots and the scratches of every cleaning.
function paintTarnish() {
  const canvas = makeCanvas(1024, 1024), pen = penOf(canvas);
  pen.fillStyle = "#fff8ea";
  pen.fillRect(0, 0, 1024, 1024);
  blotch(pen, 1024, 260, "rgba(112,72,34,0.34)", 90);
  blotch(pen, 1024, 110, "rgba(70,86,56,0.3)", 40);
  blotch(pen, 1024, 900, "rgba(48,28,10,0.55)", 7);
  strew(pen, 1024, 2600, "rgba(50,32,12,0.6)");
  scratch(pen, 1024, 700, "rgba(255,255,255,0.7)", 1.4);
  scratch(pen, 1024, 420, "rgba(80,52,20,0.45)", 1.6);
  const texture = toTexture(canvas, true);
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;

  return texture;
}

// Old brass is polished unevenly: where the cloth went it is bright, elsewhere dull.
function paintPolish() {
  const canvas = makeCanvas(512, 512), pen = penOf(canvas);
  pen.fillStyle = "#b0b0b0";
  pen.fillRect(0, 0, 512, 512);
  pen.filter = "blur(10px)";
  for (let k = 0; k < 260; k += 1) {
    pen.fillStyle = noise(k * 1.9) > 0.5 ? "rgba(255,255,255,0.22)" : "rgba(40,40,40,0.2)";
    pen.beginPath();
    pen.ellipse(noise(k * 2.7) * 512, noise(k * 3.3) * 512, 8 + 40 * noise(k * 4.1), 4 + 14 * noise(k * 5.5), noise(k * 6.1) * 3, 0, Math.PI * 2);
    pen.fill();
  }

  return toTexture(canvas, false);
}

// The box and the horn wear the same brass, painted once.
let brassWear = null;
function wearBrass() {
  brassWear ??= {map: paintTarnish(), roughnessMap: paintPolish()};

  return brassWear;
}

// label: {singer, titleLines, year}. Gives the two parts that move: {record, arm}.
export function buildMachine(scene, label) {
  const brass = standard({color: "#c4924a", ...wearBrass(), metalness: 1, roughness: 0.68, envMapIntensity: 1.8}), inside = Object.assign(brass.clone(), {side: THREE.BackSide});
  const steel = standard({color: "#cfc9bd", metalness: 1, roughness: 0.28, envMapIntensity: 1.4}), record = buildRecord(label), horn = buildHorn(brass, inside), {x, y, z} = PIVOT;
  const underPlate = buildContactShadow(DISC.radius * 2, DISC.radius * 2, 0.55);
  underPlate.position.z = BOX.high + 0.004;
  scene.add(buildContactShadow(BOX.wide, BOX.wide, 0.85), underPlate, buildBox(), record, buildSheen(), buildDust(BOX.wide * 1.02, BOX.wide * 1.02, 3400, BOX.high + 0.006, 1024),
            buildDust(6, 6, 9000, 0.004, 2048));                                    // dust on the lid and on the table

  // 1. the holder behind the record carries the pipe up into the horn
  const holder = buildPipe([[x, y, BOX.high], [x, y, z - 0.12], [x, y, z + 0.02]], 0.06, brass);
  const neck = buildPipe([[x, y, z], [x + 0.02, y + 0.1, z + 0.16], [x - 0.02, y + 0.2, z + 0.42], [x - 0.12, y + 0.16, z + 0.66]], 0.056, brass);
  scene.add(holder, neck);
  [[holder, 0.12], [holder, 0.55], [neck, 0.92]].forEach(([pipe, part]) => {        // the joints: each ring sits round its pipe, square to it
    const line = pipe.geometry.parameters.path, joint = cast(new THREE.Mesh(new THREE.TorusGeometry(pipe.geometry.parameters.radius + 0.006, 0.012, 16, 48), steel));
    joint.position.copy(line.getPointAt(part));
    joint.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), line.getTangentAt(part));
    scene.add(joint);
  });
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
  const mica = standard({color: "#2a2620", roughness: 0.2, metalness: 0.4, envMapIntensity: 1.8});
  [-1, 1].forEach((face) => {                                                       // the sound box's two faces: a rim, the mica, its spokes and screw
    const at = (mesh, out) => { mesh.position.set(face * out, -ARM.long, -0.09); mesh.rotation.y = Math.PI / 2; arm.add(cast(mesh)); return mesh; };
    at(new THREE.Mesh(new THREE.TorusGeometry(0.1, 0.012, 16, 56), brass), 0.024);
    at(new THREE.Mesh(new THREE.CircleGeometry(0.082, 48), mica), face > 0 ? 0.0235 : 0.0235).rotation.y = face * Math.PI / 2;
    at(new THREE.Mesh(new THREE.TorusGeometry(0.045, 0.004, 10, 40), steel), 0.026);
    at(new THREE.Mesh(new THREE.SphereGeometry(0.014, 16, 12), brass), 0.03);
  });
  const thumbScrew = cast(new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.02, 20), brass));
  thumbScrew.position.set(0.02, -ARM.long - 0.02, -0.185);
  thumbScrew.rotation.z = Math.PI / 2;
  arm.add(thumbScrew);
  arm.position.copy(PIVOT);
  scene.add(arm);

  return {record, arm};
}
