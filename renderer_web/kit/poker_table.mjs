// The poker table's things: worn green felt, a padded leather rail on dark wood with brass nails, clay chips and brass plates.
import * as THREE from "three";
import { LETTERS, makeCanvas, toTexture } from "./poker_cards.mjs";
import { FELT, makeRandom, scatterChips, smooth, between, mix } from "./poker_plan.mjs";

export const FILES = new URL("../../assets/downloaded/poker/", import.meta.url).href;     // the photographed surfaces and the room (`fetch-assets`)
export const CHIP = { radius: 0.195, thick: 0.034 };
export const PLATE = { width: 0.62, low: 0.15, high: 0.22 };                              // a brass plate with one line, and with two
const TABLE = 7.2;                                                                        // the felt's radius
const CHIP_COLOURS = { red: "#7d1c17", black: "#1c1b1d", cream: "#d8c9a4", green: "#24523a" };
const INLAY = "#e9dfc6";

const textureLoader = new THREE.TextureLoader();
export async function loadSurface(name, { repeat = [1, 1], colour = "#ffffff", ...rest } = {}) {
  const [map, normalMap, roughnessMap] = await Promise.all(["Diffuse", "nor_gl", "Rough"].map((kind) => textureLoader.loadAsync(`${FILES}surfaces/${name}_${kind}.jpg`)));
  map.colorSpace = THREE.SRGBColorSpace;
  for (const one of [map, normalMap, roughnessMap]) { one.wrapS = one.wrapT = THREE.RepeatWrapping; one.anisotropy = 16; one.repeat.set(...repeat); }
  return new THREE.MeshPhysicalMaterial({ map, normalMap, roughnessMap, color: colour, ...rest });
}
const lay = (mesh) => { mesh.castShadow = mesh.receiveShadow = true; return mesh; };

async function makeFelt() {
  const felt = await loadSurface("caban", { repeat: [9, 9], roughness: 1, envMapIntensity: 0.35, sheen: 0.55, sheenRoughness: 0.6, sheenColor: new THREE.Color("#5f9a6c") });
  felt.normalScale.set(0.9, 0.9);
  felt.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", `#include <common>
      float hash2(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
      float soft(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash2(i), hash2(i+vec2(1.,0.)), f.x), mix(hash2(i+vec2(0.,1.)), hash2(i+vec2(1.,1.)), f.x), f.y); }
      float layers(vec2 p){ return .5*soft(p) + .25*soft(p*2.1+3.) + .125*soft(p*4.3+7.) + .125*soft(p*8.7+1.); }`)
      .replace("#include <map_fragment>", `
        float wool = dot(texture2D(map, vMapUv).rgb, vec3(.33)), wide = dot(texture2D(map, vMapUv * .37 + .2).rgb, vec3(.33));
        vec2 at = vMapUv * 1.6;
        vec3 cloth = mix(vec3(.012, .075, .036), vec3(.03, .15, .07), smoothstep(.25, .75, layers(at * .8)));
        cloth = mix(cloth, vec3(.085, .17, .085), smoothstep(.56, .78, layers(at * 1.9 + 7.)) * .55);                 // rubbed pale by sleeves
        cloth *= .45 + 1.5 * mix(wool, wide, .35);
        cloth *= 1. - .35 * smoothstep(.62, .7, layers(at * 3.1 + 21.));                                             // old spills
        cloth += smoothstep(.965, .99, soft(vMapUv * 260.)) * .05;                                                   // lint
        diffuseColor.rgb *= cloth;`);
  };
  const mesh = new THREE.Mesh(new THREE.CircleGeometry(TABLE, 128), felt);
  mesh.rotation.x = -Math.PI / 2; mesh.receiveShadow = true;
  return mesh;
}
async function makeRail() {
  const [leather, wood] = await Promise.all([
    loadSurface("brown_leather", { repeat: [52, 3], colour: "#a8694a", clearcoat: 0.25, clearcoatRoughness: 0.4 }),
    loadSurface("dark_wood", { repeat: [40, 2], colour: "#c79a72", clearcoat: 0.5, clearcoatRoughness: 0.25, side: THREE.DoubleSide })]);
  const pad = lay(new THREE.Mesh(new THREE.TorusGeometry(TABLE + 0.42, 0.46, 40, 260), leather));
  pad.rotation.x = -Math.PI / 2; pad.scale.z = 0.72; pad.position.y = 0.05;
  const profile = [[-0.02, -0.4], [-0.02, 0.05], [0.05, 0.09], [0.9, 0.02], [1.05, -0.1], [1, -0.5], [0.7, -0.7]].map(([out, y]) => new THREE.Vector2(TABLE + out, y));
  const nails = new THREE.InstancedMesh(new THREE.SphereGeometry(0.035, 14, 10), new THREE.MeshStandardMaterial({ color: "#c79a4a", metalness: 1, roughness: 0.28 }), 300), at = new THREE.Matrix4();
  for (let n = 0; n < 300; n += 1) { const a = n / 300 * Math.PI * 2; nails.setMatrixAt(n, at.makeTranslation(Math.cos(a) * (TABLE + 0.93), 0.04, Math.sin(a) * (TABLE + 0.93))); }
  nails.castShadow = true;
  const rail = new THREE.Group();
  return rail.add(pad, lay(new THREE.Mesh(new THREE.LatheGeometry(profile, 220), wood)), nails);
}
export async function makeTable() {
  const table = new THREE.Group();
  return table.add(...await Promise.all([makeFelt(), makeRail()]));
}

// Clay chips: a rim with inlaid blocks, a pressed ring, small scratches.
function printChip(colour, seed) {
  const [canvas, c] = makeCanvas(512, 512), random = makeRandom(seed);
  c.translate(256, 256); c.fillStyle = colour; c.fillRect(-256, -256, 512, 512);
  for (let n = 0; n < 8; n += 1) { c.save(); c.rotate(n / 8 * Math.PI * 2); c.fillStyle = INLAY; c.beginPath(); c.arc(0, 0, 256, -0.17, 0.17); c.arc(0, 0, 186, 0.17, -0.17, true); c.fill(); c.restore(); }
  for (const [stroke, wide, radius] of [["rgba(0,0,0,.4)", 7, 178], ["rgba(255,255,255,.28)", 4, 171]]) { c.strokeStyle = stroke; c.lineWidth = wide; c.beginPath(); c.arc(0, 0, radius, 0, 7); c.stroke(); }
  c.strokeStyle = "rgba(233, 223, 198, .8)"; c.lineWidth = 5;
  for (let n = 0; n < 12; n += 1) { c.save(); c.rotate(n / 12 * Math.PI * 2); c.beginPath(); c.ellipse(0, -74, 24, 62, 0, 0, 7); c.stroke(); c.restore(); }
  for (let n = 0; n < 220; n += 1) {
    const x = (random() - 0.5) * 500, y = (random() - 0.5) * 500;
    c.strokeStyle = random() < 0.6 ? "rgba(0,0,0,.13)" : "rgba(255,240,215,.16)"; c.lineWidth = 0.8 + 1.4 * random();
    c.beginPath(); c.moveTo(x, y); c.lineTo(x + (random() - 0.5) * 70, y + (random() - 0.5) * 70); c.stroke();
  }
  return toTexture(canvas);
}
function printEdge(colour) {
  const [canvas, c] = makeCanvas(1024, 32);
  c.fillStyle = colour; c.fillRect(0, 0, 1024, 32); c.fillStyle = INLAY;
  for (let n = 0; n < 8; n += 1) c.fillRect(n * 128 + 36, 0, 56, 32);
  return toTexture(canvas);
}
const chipKinds = {};
function makeChip(kind) {
  const half = CHIP.thick / 2, r = CHIP.radius, colour = CHIP_COLOURS[kind];
  chipKinds[kind] ??= {
    flat: new THREE.MeshPhysicalMaterial({ map: printChip(colour, colour.length + kind.length * 7), roughness: 0.62, clearcoat: 0.12, clearcoatRoughness: 0.5 }),
    edge: new THREE.MeshPhysicalMaterial({ map: printEdge(colour), roughness: 0.66 }),
    side: new THREE.LatheGeometry([[r - 0.008, -half], [r, -half + 0.007], [r, half - 0.007], [r - 0.008, half]].map(([x, y]) => new THREE.Vector2(x, y)), 64),
    face: new THREE.CircleGeometry(r - 0.007, 64),
  };
  const { flat, edge, side, face } = chipKinds[kind], chip = new THREE.Group(), top = lay(new THREE.Mesh(face, flat)), under = lay(new THREE.Mesh(face, flat));
  top.rotation.x = -Math.PI / 2; top.position.y = half; under.rotation.x = Math.PI / 2; under.position.y = -half;
  return chip.add(lay(new THREE.Mesh(side, edge)), top, under);
}
// A stack of chips, one kind after the other from below: [["black", 8], ["red", 2]]. `userData.fall(share, way)` lets it fall over.
export function makeStack(partList, seed) {
  const stack = new THREE.Group(), random = makeRandom(seed), kindList = partList.flatMap(([kind, count]) => Array(count).fill(kind)), standList = [];
  kindList.forEach((kind, n) => {
    const chip = makeChip(kind), stand = { x: (random() - 0.5) * 0.022, y: CHIP.thick * (n + 0.5) + 0.002, z: (random() - 0.5) * 0.022, turn: random() * 6.3 };
    chip.position.set(stand.x, stand.y, stand.z); chip.rotation.y = stand.turn;
    standList.push(stand); stack.add(chip);
  });
  let lying = null;
  const over = new THREE.Quaternion(), turned = new THREE.Quaternion(), axis = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  stack.userData.height = kindList.length * CHIP.thick;
  stack.userData.fall = (time, way) => {     // `time` in seconds since the push; the top goes first and farthest
    lying ??= scatterChips({ count: kindList.length, seed: seed + 5, radius: CHIP.radius, thick: CHIP.thick, way });
    stack.children.forEach((chip, n) => {
      const stand = standList[n], end = lying[n], high = n / Math.max(1, kindList.length - 1), start = 0.16 * (1 - high), long = 0.42 + 0.3 * high, share = between(time, start, start + long);
      const flat = mix(share, smooth(share), 0.4), fall = share * share, spin = Math.sin(Math.PI * share);
      chip.position.set(mix(stand.x, end.x, flat), mix(stand.y, end.y + CHIP.thick / 2, fall) + 0.05 * spin * high, mix(stand.z, end.z, flat));
      axis.set(way.z, 0, -way.x).normalize(); over.setFromAxisAngle(axis, 1.25 * spin * (0.3 + 0.7 * high));
      turned.setFromAxisAngle(up, mix(stand.turn, end.turn, flat));
      const lean = new THREE.Quaternion().setFromAxisAngle(axis.set(Math.sin(end.tiltTo), 0, -Math.cos(end.tiltTo)), end.tilt * fall);
      chip.quaternion.copy(over).multiply(lean).multiply(turned);
    });
  };
  return stack;
}

// A cast brass plate, its letters cut in and blackened. `userData.lineList` holds each line's box on the plate, from its middle, in the table's measure.
export function makePlate(lineList) {
  const height = lineList.length > 1 ? PLATE.high : PLATE.low, wide = 1400, tall = Math.round(wide * height / PLATE.width);
  const [canvas, c] = makeCanvas(wide, tall), [bump, b] = makeCanvas(wide, tall), random = makeRandom(4);
  const ground = c.createLinearGradient(0, 0, wide, tall);
  for (const [at, colour] of [[0, "#c9a252"], [0.5, "#dcb866"], [1, "#b78d3f"]]) ground.addColorStop(at, colour);
  c.fillStyle = ground; c.fillRect(0, 0, wide, tall); b.fillStyle = "#fff"; b.fillRect(0, 0, wide, tall);
  for (let n = 0; n < 1300; n += 1) { c.strokeStyle = random() < 0.5 ? "rgba(255, 236, 180, .10)" : "rgba(70, 40, 5, .10)"; const y = random() * tall; c.beginPath(); c.moveTo(random() * wide, y); c.lineTo(random() * wide, y + (random() - 0.5) * 5); c.stroke(); }
  const boxList = lineList.map((text, n) => {
    const row = tall * (lineList.length === 1 ? 0.53 : 0.33 + n * 0.37);
    let size = tall * 0.62 / lineList.length * (n ? 0.86 : 1);
    c.letterSpacing = "8px"; c.font = `700 ${size}px "${LETTERS}"`;
    size *= Math.min(1, 1240 / c.measureText(text).width); c.font = `700 ${size}px "${LETTERS}"`;     // a long name is written smaller, never squeezed
    return { text, row, size, long: c.measureText(text).width };
  });
  for (const [pen, colour] of [[c, "#1a1006"], [b, "#000"]]) {
    pen.strokeStyle = pen.fillStyle = colour; pen.lineWidth = 6; pen.strokeRect(24, 24, wide - 48, tall - 48);
    pen.textAlign = "center"; pen.textBaseline = "middle"; pen.letterSpacing = "8px";
    for (const { text, row, size } of boxList) { pen.font = `700 ${size}px "${LETTERS}"`; pen.fillText(text, wide / 2 + 4, row); }
    for (const x of [56, wide - 56]) for (const y of lineList.length === 1 ? [tall / 2] : [56, tall - 56]) { pen.beginPath(); pen.arc(x, y, 13, 0, 7); pen.fill(); }
  }
  const front = new THREE.MeshPhysicalMaterial({ map: toTexture(canvas), bumpMap: new THREE.CanvasTexture(bump), bumpScale: 0.5, metalness: 0.5, roughness: 0.42 });
  const brass = new THREE.MeshStandardMaterial({ color: "#b98f42", metalness: 1, roughness: 0.35 });
  const plate = lay(new THREE.Mesh(new THREE.BoxGeometry(PLATE.width, height, 0.016), [brass, brass, brass, brass, front, brass])), unit = PLATE.width / wide;
  plate.userData = { width: PLATE.width, height, lineList: boxList.map(({ text, row, size, long }) => ({ text, y: (tall / 2 - row) * unit, width: long * unit, height: size * unit })) };
  return plate;
}
export const standPlate = (plate, { x, z, rise }) => { plate.position.set(x, FELT + plate.userData.height / 2, z + 0.5 * (1 - rise)); plate.rotation.x = -0.22; };
