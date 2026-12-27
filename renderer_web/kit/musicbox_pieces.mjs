// The pieces of the music box design (`musicbox_kit.mjs`): a polished wooden box, its brass works, and the frame of a paper roll. All sizes are in
// decimetres: x to the right, y up, z to the viewer. The box's own place is the middle of its floor.
import * as THREE from "three";
import {makeCanvas, noise, toTexture} from "./daylight_room.mjs";

export const BOX = {wide: 3.4, deep: 3.0, high: 1.08, thick: 0.12, lid: 0.16};
export const paint = (color, roughness = 0.6, extra = {}) => new THREE.MeshStandardMaterial({color, roughness, ...extra});
export const cast = (mesh) => Object.assign(mesh, {castShadow: true, receiveShadow: true});
export const METAL = {brass: () => paint("#d3a74c", 0.27, {metalness: 0.95}), steel: () => paint("#c4c8cc", 0.25, {metalness: 0.95}), dark: () => paint("#6b6f74", 0.35, {metalness: 0.9})};

const loader = new THREE.TextureLoader();
export async function loadSurface(folder, {colour = "#ffffff", repeat = [1, 1], turn = 0, roughness = 0.4, bumps = 0.6, extra = {}} = {}) {
  const load = async (name, isColour) => {
    const map = Object.assign(await loader.loadAsync(`../../assets/${folder}-${name}.jpg`), {wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 16, colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace});
    map.repeat.set(...repeat);
    map.rotation = turn;
    return map;
  };
  return new THREE.MeshPhysicalMaterial({map: await load("colour", true), normalMap: await load("bumps", false), normalScale: new THREE.Vector2(bumps, bumps), color: colour, roughness, ...extra});
}

export const addBox = (parent, material, size, at) => { const one = cast(new THREE.Mesh(new THREE.BoxGeometry(...size), material)); one.position.set(...at); parent.add(one); return one; };
export const addRound = (parent, material, [radius, long], at, {axis = "y", round = 40, end = radius} = {}) => {
  const one = cast(new THREE.Mesh(new THREE.CylinderGeometry(radius, end, long, round), material));
  if (axis === "x") { one.rotation.z = Math.PI / 2; }
  if (axis === "z") { one.rotation.x = Math.PI / 2; }
  one.position.set(...at);
  parent.add(one);
  return one;
};

// A toothed wheel that stands across the x axis.
export function buildGear(radius, thick, teeth, material) {
  const outline = new THREE.Shape(), step = Math.PI * 2 / teeth, deep = Math.min(0.06, radius * 0.16);
  for (let k = 0; k < teeth; k += 1) {
    [[0, -1], [0.3, 0], [0.55, 0], [0.8, -1]].forEach(([at, high], corner) => {
      const angle = (k + at) * step, far = radius + deep * high, spot = [far * Math.cos(angle), far * Math.sin(angle)];
      if (k + corner === 0) { outline.moveTo(...spot); } else { outline.lineTo(...spot); }
    });
  }
  outline.closePath();
  if (radius > 0.22) {
    for (let k = 0; k < 5; k += 1) {                                                               // the wheel is cut out between its spokes
      const from = k * Math.PI * 2 / 5 + 0.16, to = (k + 1) * Math.PI * 2 / 5 - 0.16, hole = new THREE.Path();
      hole.absarc(0, 0, radius * 0.7, from, to, false);
      hole.absarc(0, 0, radius * 0.32, to - 0.1, from + 0.1, true);
      hole.closePath();
      outline.holes.push(hole);
    }
  }
  const shape = new THREE.ExtrudeGeometry(outline, {depth: thick, bevelEnabled: true, bevelSize: 0.006, bevelThickness: 0.006, bevelSegments: 2, curveSegments: 20}), wheel = new THREE.Group(), disc = cast(new THREE.Mesh(shape, material));
  disc.rotation.y = Math.PI / 2;
  disc.position.x = -thick / 2;
  wheel.add(disc);
  addRound(wheel, METAL.steel(), [0.045, thick + 0.16], [0, 0, 0], {axis: "x", round: 20});

  return wheel;
}

// The parts of the works, each with its place in the box and its place on the table once the box is taken apart: {id, group, home, table, tilt, spin}. The
// plate they stand on stays in the box.
export function buildWorks() {
  const axis = 0.47;                                                                                // how high over the box's floor the cylinder turns; every part ends under the shut lid
  const brass = METAL.brass(), steel = METAL.steel(), dark = METAL.dark(), floor = BOX.thick, partList = [];
  const add = (id, home, table, more = {}) => { const group = new THREE.Group(); partList.push({id, group, home, table, tilt: [0, 0, 0], spin: 0, ...more}); return group; };

  const plate = add("plate", [0, floor + 0.05, 0], [0, floor + 0.15, 0]);
  addBox(plate, paint("#b98d3e", 0.42, {metalness: 0.85}), [2.9, 0.08, 1.9], [0, 0, 0]);
  [[-1.3, -0.8], [1.3, -0.8], [-1.3, 0.8], [1.3, 0.8]].forEach(([x, z]) => addRound(plate, steel, [0.07, 0.06], [x, 0.06, z], {round: 24}));

  const cylinder = add("cylinder", [0.02, floor + axis, -0.3], [0, 0.4, 2.75], {spin: 0.55});
  addRound(cylinder, brass, [0.34, 1.75], [0, 0, 0], {axis: "x", round: 96});
  [-0.9, 0.9].forEach((x) => addRound(cylinder, METAL.brass(), [0.37, 0.05], [x, 0, 0], {axis: "x", round: 64}));
  addRound(cylinder, steel, [0.05, 2.1], [0, 0, 0], {axis: "x", round: 20});
  const pinCount = 420, pins = cast(new THREE.InstancedMesh(new THREE.ConeGeometry(0.012, 0.075, 8), steel, pinCount)), place = new THREE.Object3D();
  for (let k = 0; k < pinCount; k += 1) {
    const x = -0.82 + Math.floor(noise(k) * 42) * 0.04, angle = Math.floor(noise(k + 900) * 60) / 60 * Math.PI * 2;
    place.position.set(x, 0.365 * Math.cos(angle), 0.365 * Math.sin(angle));
    place.rotation.set(angle, 0, 0);
    place.updateMatrix();
    pins.setMatrixAt(k, place.matrix);
  }
  cylinder.add(pins);

  const comb = add("comb", [0.02, floor + axis, 0.42], [0.55, 0.14, 4.0]);
  addBox(comb, steel, [1.75, 0.07, 0.3], [0, 0, 0.12]);
  addBox(comb, paint("#a57f35", 0.4, {metalness: 0.9}), [1.75, 0.1, 0.24], [0, -0.09, 0.15]);
  for (let k = 0; k < 42; k += 1) { addBox(comb, steel, [0.027, 0.03, 0.36], [-0.82 + 0.04 * k, 0.015, -0.17]); }
  [-0.6, 0, 0.6].forEach((x) => addRound(comb, dark, [0.055, 0.05], [x, 0.055, 0.16], {round: 24}));

  const barrel = add("barrel", [-1.2, floor + axis, -0.3], [-1.1, 0.45, 4.15], {tilt: [0, 0.5, 0], spin: 0.09});
  addRound(barrel, METAL.brass(), [0.39, 0.42], [0, 0, 0], {axis: "x", round: 72});
  for (let k = 0; k < 9; k += 1) { addRound(barrel, k % 2 ? steel : dark, [0.345 - 0.033 * k, 0.012], [-0.216 - 0.002 * k, 0, 0], {axis: "x", round: 60}); }   // the wound spring, seen from its open side
  barrel.add(buildGear(0.44, 0.05, 54, METAL.brass()).translateX(0.2));

  const wheel = add("wheel", [1.12, floor + axis, -0.3], [1.0, 0.12, 5.25], {tilt: [0, 0, Math.PI / 2], spin: 0.55});
  wheel.add(buildGear(0.46, 0.05, 48, METAL.brass()));
  const small = add("small", [1.3, floor + axis, 0.42], [-0.05, 0.12, 5.3], {tilt: [0, 0, Math.PI / 2], spin: -1.4});
  small.add(buildGear(0.29, 0.05, 30, METAL.brass()));

  const fan = add("fan", [1.22, floor + 0.33, 0.95], [-1.05, 0.13, 5.35], {tilt: [Math.PI / 2, 0.6, 0], spin: 9});
  addRound(fan, steel, [0.022, 0.42], [0, 0, 0], {axis: "x", round: 16});
  [-1, 1].forEach((side) => addBox(fan, METAL.brass(), [0.24, 0.2, 0.014], [0.02, 0.12 * side, 0]));

  return partList;
}

// What makes the closed box a thing one looks at: a border and a star of pale wood let into its lid.
function paintInlay(wide, deep) {
  const size = 420, canvas = makeCanvas(wide * size, deep * size), pen = canvas.getContext("2d"), pale = "#f0dcae", red = "#9c3d2b";
  const line = (gap, thick, colour) => { pen.strokeStyle = colour; pen.lineWidth = thick; pen.strokeRect(gap, gap, canvas.width - 2 * gap, canvas.height - 2 * gap); };
  line(70, 14, pale);
  line(98, 5, pale);
  for (let at = 130; at < canvas.width - 120; at += 44) {
    [138, canvas.height - 138].forEach((y) => { pen.fillStyle = Math.round(at / 44) % 2 ? pale : red; pen.beginPath(); pen.moveTo(at, y); pen.lineTo(at + 18, y - 16); pen.lineTo(at + 36, y); pen.lineTo(at + 18, y + 16); pen.fill(); });
  }
  pen.translate(canvas.width / 2, canvas.height / 2);
  for (let ring = 0; ring < 2; ring += 1) {
    for (let k = 0; k < 16; k += 1) {
      const far = ring ? 210 : (k % 2 ? 300 : 420), wide2 = ring ? 26 : 40;
      pen.save();
      pen.rotate(k * Math.PI / 8 + ring * Math.PI / 16);
      [[-1, ring ? red : pale], [1, ring ? "#c98a4a" : "#d8b06a"]].forEach(([side, colour]) => { pen.fillStyle = colour; pen.beginPath(); pen.moveTo(0, 40); pen.quadraticCurveTo(side * wide2 * 1.6, far * 0.5, 0, far); pen.fill(); });
      pen.restore();
    }
  }
  pen.fillStyle = pale;
  pen.beginPath();
  pen.arc(0, 0, 44, 0, Math.PI * 2);
  pen.fill();
  pen.lineWidth = 8;
  pen.strokeStyle = pale;
  [460, 480].forEach((radius) => { pen.beginPath(); pen.arc(0, 0, radius, 0, Math.PI * 2); pen.stroke(); });

  return toTexture(canvas, true);
}

// The box with its lid on a hinge at the back: turn(0) is shut, turn(1) stands open. The lid's inside takes a print (`lidInside`, facing the viewer when open).
export async function buildBox({openAngle = 1.74} = {}) {
  const {wide, deep, high, thick, lid} = BOX, box = new THREE.Group(), polish = {clearcoat: 0.85, clearcoatRoughness: 0.12, envMapIntensity: 0.9};
  const wood = await loadSurface("book/table", {colour: "#ffc79a", repeat: [0.8, 0.8], roughness: 0.36, bumps: 0.3, extra: polish}), inside = paint("#7d2f3c", 0.95);
  addBox(box, wood, [wide, thick, deep], [0, thick / 2, 0]);
  addBox(box, inside, [wide - 2 * thick, 0.01, deep - 2 * thick], [0, thick + 0.005, 0]);
  [-1, 1].forEach((side) => {
    addBox(box, wood, [thick, high, deep], [side * (wide - thick) / 2, high / 2, 0]);
    addBox(box, wood, [wide, high, thick], [0, high / 2, side * (deep - thick) / 2]);
    [-1, 1].forEach((end) => addRound(box, METAL.brass(), [0.1, 0.1], [side * (wide / 2 - 0.2), -0.05, end * (deep / 2 - 0.2)], {round: 28}));
  });
  const cover = new THREE.Group(), hinge = [0, high, -deep / 2];
  cover.position.set(...hinge);
  addBox(cover, wood, [wide, lid, deep], [0, lid / 2, deep / 2]);
  const inlay = new THREE.Mesh(new THREE.PlaneGeometry(wide, deep), new THREE.MeshPhysicalMaterial({map: paintInlay(wide, deep), transparent: true, roughness: 0.4, ...polish}));
  inlay.receiveShadow = true;
  inlay.rotation.x = -Math.PI / 2;
  inlay.position.set(0, lid + 0.002, deep / 2);
  const lidInside = new THREE.Group();                                                              // its own x is right and its y up, once the lid stands open
  lidInside.rotation.x = Math.PI / 2;
  lidInside.position.set(0, -0.004, deep / 2);
  cover.add(inlay, lidInside);
  box.add(cover);

  return {box, lidInside, turn: (part) => { cover.rotation.x = -openAngle * part; }};
}
