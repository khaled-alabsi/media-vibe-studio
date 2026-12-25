// The solid things of the ride: the motorcycle we sit on, the one that rides away, the bus, the basketball and the steel road signs.
import * as THREE from "three";
import { findHeight, loadModel, loadSurface } from "./world.mjs";
import { SIGNS, clamp, findRide, findSpeed, findSpot, makeRandom, smooth } from "./ride.mjs";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const chrome = new THREE.MeshStandardMaterial({ color: "#d9d6d0", metalness: 1, roughness: 0.09 });
const steel = new THREE.MeshStandardMaterial({ color: "#8b8781", metalness: 0.9, roughness: 0.42 });
const iron = new THREE.MeshStandardMaterial({ color: "#2a2826", metalness: 0.7, roughness: 0.5 });
const rubber = new THREE.MeshStandardMaterial({ color: "#171514", roughness: 0.88 });
const leather = new THREE.MeshStandardMaterial({ color: "#241a15", roughness: 0.55 });
const lacquer = (colour) => new THREE.MeshPhysicalMaterial({ color: colour, metalness: 0.25, roughness: 0.32, clearcoat: 1, clearcoatRoughness: 0.05 });
const glass = new THREE.MeshPhysicalMaterial({ color: "#10161b", metalness: 0, roughness: 0.05, clearcoat: 1 });
const lamp = new THREE.MeshPhysicalMaterial({ color: "#f5efdf", metalness: 0.2, roughness: 0.12, clearcoat: 1 });

const withShadow = (group) => { group.traverse((one) => { one.castShadow = true; one.receiveShadow = true; }); return group; };
function tube(pointList, radius, material, { closed = false, smoothness = 60, tension = 0.35 } = {}) {
  return new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pointList, closed, "catmullrom", tension), smoothness, radius, 16, closed), material);
}
function put(mesh, x, y, z, turn = [0, 0, 0], scale = [1, 1, 1]) { mesh.position.set(x, y, z); mesh.rotation.set(...turn); mesh.scale.set(...scale); return mesh; }
const cylinder = (top, bottom, height, material, sides = 32) => new THREE.Mesh(new THREE.CylinderGeometry(top, bottom, height, sides), material);
const ball = (radius, material) => new THREE.Mesh(new THREE.SphereGeometry(radius, 40, 28), material);

export function makeWheel(radius, fat) {
  const wheel = new THREE.Group();
  wheel.add(new THREE.Mesh(new THREE.TorusGeometry(radius - fat, fat, 22, 72), rubber), new THREE.Mesh(new THREE.TorusGeometry(radius - fat * 1.95, fat * 0.24, 12, 72), chrome));
  wheel.add(put(cylinder(0.05, 0.05, 0.13, chrome), 0, 0, 0, [Math.PI / 2, 0, 0]));
  const spoke = new THREE.CylinderGeometry(0.0035, 0.0035, radius - fat * 2, 6);
  for (let n = 0; n < 36; n += 1) {
    const one = new THREE.Mesh(spoke, chrome), angle = n / 36 * Math.PI * 2, middle = (radius - fat * 2) / 2 + 0.02;
    one.position.set(Math.cos(angle) * middle, Math.sin(angle) * middle, n % 2 ? 0.02 : -0.02);
    one.rotation.set(0, 0, angle - Math.PI / 2 + (n % 4 < 2 ? 0.16 : -0.16));
    wheel.add(one);
  }
  return wheel;
}
// a long motorcycle, its front towards +X, in metres
export function makeMotorcycle(colour = "#b3301c") {
  const bike = new THREE.Group(), paint = lacquer(colour), cream = lacquer("#eadfc4");
  bike.add(put(makeWheel(0.33, 0.085), -0.72, 0.33, 0), put(makeWheel(0.35, 0.05), 1.18, 0.35, 0));
  for (const z of [-0.085, 0.085]) {
    bike.add(tube([V(1.18, 0.35, z), V(0.42, 1.12, z)], 0.021, chrome, { smoothness: 8 }));
    bike.add(tube([V(0.44, 1.1, z), V(0.32, 1.3, z * 2.2), V(0.18, 1.52, z * 4.4), V(-0.02, 1.5, z * 5)], 0.014, chrome));
    bike.add(put(cylinder(0.02, 0.02, 0.13, rubber), -0.08, 1.49, z * 5, [0, 0, Math.PI / 2 - 0.15]));
    bike.add(tube([V(-0.72, 0.33, z * 1.4), V(-0.3, 0.33, z * 1.6), V(0.02, 0.3, z * 1.3)], 0.018, chrome));
    bike.add(tube([V(-0.72, 0.33, z * 1.4), V(-0.5, 0.62, z * 1.2), V(-0.12, 0.72, z * 0.6), V(0.38, 1.02, 0)], 0.018, paint));
    bike.add(tube([V(-0.62, 0.62, z * 1.3), V(-0.8, 1.05, z * 1.3), V(-0.86, 1.36, z * 0.7), V(-0.87, 1.42, 0)], 0.012, chrome));
  }
  bike.add(put(cylinder(0.026, 0.026, 0.23, chrome), 0.44, 1.1, 0, [Math.PI / 2, 0, 0]), put(cylinder(0.026, 0.026, 0.23, chrome), 0.52, 1.02, 0, [Math.PI / 2, 0, 0]));     // the clamps that hold fork and bars together
  bike.add(tube([V(0.38, 1.02, 0), V(0.26, 0.6, 0), V(0.2, 0.26, 0), V(-0.1, 0.24, 0), V(-0.34, 0.34, 0)], 0.022, paint));
  // the tank: a drop with a cream side
  const tank = put(ball(1, paint), 0.12, 0.93, 0, [0, 0, 0.16], [0.33, 0.145, 0.135]);
  bike.add(tank, put(ball(1, cream), 0.13, 0.925, 0, [0, 0, 0.16], [0.24, 0.085, 0.1395]), put(cylinder(0.034, 0.034, 0.03, chrome), 0.14, 1.082, 0));
  // the seat, long and low, with its back
  bike.add(put(ball(1, leather), -0.3, 0.76, 0, [0, 0, -0.06], [0.3, 0.075, 0.13]), put(ball(1, leather), -0.62, 0.86, 0, [0, 0, 0.35], [0.17, 0.06, 0.1]), put(ball(1, leather), -0.835, 1.14, 0, [0, 0, 0.12], [0.035, 0.17, 0.08]));
  // the engine: two finned cylinders over a polished case
  bike.add(put(cylinder(0.15, 0.15, 0.16, steel, 40), 0.02, 0.42, 0, [Math.PI / 2, 0, 0]), put(cylinder(0.11, 0.11, 0.2, chrome, 40), 0.02, 0.42, 0, [Math.PI / 2, 0, 0]), put(cylinder(0.1, 0.1, 0.2, steel, 40), -0.24, 0.42, 0, [Math.PI / 2, 0, 0]));
  for (const lean of [-0.42, 0.42]) {
    const pot = new THREE.Group();
    for (let n = 0; n < 9; n += 1) pot.add(put(new THREE.Mesh(new THREE.CylinderGeometry(0.083, 0.083, 0.009, 28), steel), 0, 0.13 + n * 0.019, 0));
    pot.add(put(cylinder(0.062, 0.062, 0.32, iron), 0, 0.2, 0), put(cylinder(0.07, 0.085, 0.05, chrome), 0, 0.325, 0), put(cylinder(0.045, 0.045, 0.03, chrome), 0, 0.36, 0));
    bike.add(put(pot, 0.02, 0.44, 0, [0, 0, -lean]));
  }
  bike.add(put(cylinder(0.075, 0.075, 0.07, chrome), 0.04, 0.62, 0.13, [Math.PI / 2, 0, 0]));
  for (const [y, z] of [[0.3, 0.17], [0.38, 0.17]]) bike.add(tube([V(0.17, 0.7, 0.07), V(0.27, 0.62, 0.14), V(0.2, y, z), V(-0.2, y - 0.02, z), V(-1.05, y + 0.02, z)], 0.028, chrome, { tension: 0.5 }));
  bike.add(put(ball(1, chrome), 0.6, 1.02, 0, [0, 0, 0], [0.1, 0.085, 0.085]), put(cylinder(0.075, 0.075, 0.02, lamp), 0.68, 1.02, 0, [0, 0, Math.PI / 2]));
  const guard = new THREE.Mesh(new THREE.TorusGeometry(0.37, 0.075, 12, 40, 2.1), paint);
  bike.add(put(guard, -0.72, 0.33, 0, [0, 0, 1.05], [1, 1, 1.15]));
  const tail = new THREE.Mesh(new THREE.SphereGeometry(0.045, 20, 14), new THREE.MeshStandardMaterial({ color: "#5a0705", emissive: "#ff2010", emissiveIntensity: 0 }));
  bike.add(put(tail, -1.08, 0.62, 0));
  return withShadow(bike);
}

function makeBus() {
  const bus = new THREE.Group(), blue = lacquer("#2c7f95"), cream = lacquer("#efe4cb");
  const box = (long, tall, deep, round) => {
    const shape = new THREE.Shape(), x = long / 2 - round, y = tall / 2 - round;
    shape.absarc(x, y, round, 0, Math.PI / 2); shape.absarc(-x, y, round, Math.PI / 2, Math.PI); shape.absarc(-x, -y, round * 0.6, Math.PI, Math.PI * 1.5); shape.absarc(x, -y, round * 0.6, Math.PI * 1.5, Math.PI * 2);
    const geometry = new THREE.ExtrudeGeometry(shape, { depth: deep - 0.3, bevelSize: 0.15, bevelThickness: 0.15, bevelSegments: 6, curveSegments: 16 });
    return geometry.translate(0, 0, -(deep - 0.3) / 2);
  };
  bus.add(put(new THREE.Mesh(box(10.4, 2.3, 2.4, 0.55), blue), 0, 1.75, 0), put(new THREE.Mesh(box(10, 0.5, 2.2, 0.22), cream), 0, 3, 0));
  for (const z of [-1, 1]) {
    bus.add(put(new THREE.Mesh(new THREE.BoxGeometry(10.5, 0.3, 0.05), cream), 0, 1.42, z * 1.21), put(new THREE.Mesh(new THREE.BoxGeometry(10.5, 0.05, 0.07), chrome), 0, 1.6, z * 1.21), put(new THREE.Mesh(new THREE.BoxGeometry(10.5, 0.05, 0.07), chrome), 0, 1.24, z * 1.21));
    for (let n = 0; n < 7; n += 1) bus.add(put(new THREE.Mesh(new THREE.BoxGeometry(1.28, 0.92, 0.05), chrome), -4.35 + n * 1.4, 2.28, z * 1.2), put(new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.82, 0.07), glass), -4.35 + n * 1.4, 2.28, z * 1.205));
    for (const x of [-3.1, 3.2]) {
      const wheel = new THREE.Group();
      wheel.add(new THREE.Mesh(new THREE.TorusGeometry(0.38, 0.15, 18, 48), rubber), put(cylinder(0.3, 0.3, 0.12, steel), 0, 0, 0, [Math.PI / 2, 0, 0]), put(cylinder(0.14, 0.17, 0.2, chrome), 0, 0, z * 0.05, [Math.PI / 2, 0, 0]));
      bus.add(put(wheel, x, 0.52, z * 1.16), put(cylinder(0.66, 0.66, 0.05, iron, 48), x, 0.6, z * 1.19, [Math.PI / 2, 0, 0]));
    }
  }
  bus.add(put(new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.24, 2.4), chrome), 5.3, 0.78, 0), put(new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.24, 2.4), chrome), -5.3, 0.78, 0));
  return withShadow(bus);
}
async function makeBasketball() {
  const skin = await loadSurface("fabric_leather_01", { colour: "#d8672a" });
  for (const map of [skin.normalMap, skin.roughnessMap]) map.repeat.set(9, 5);
  skin.map = null;
  skin.normalScale.set(1.6, 1.6);
  const group = new THREE.Group(), line = new THREE.MeshStandardMaterial({ color: "#15110f", roughness: 0.8 });
  group.add(new THREE.Mesh(new THREE.SphereGeometry(1, 96, 64), skin));
  const onBall = (fn) => { const list = []; for (let n = 0; n < 90; n += 1) list.push(fn(n / 90 * Math.PI * 2).normalize().multiplyScalar(0.996)); return tube(list, 0.019, line, { closed: true, smoothness: 260, tension: 0.5 }); };
  group.add(onBall((a) => V(Math.cos(a), Math.sin(a), 0)), onBall((a) => V(0, Math.cos(a), Math.sin(a))), onBall((a) => V(Math.cos(a), 0, Math.sin(a))));
  for (const side of [-1, 1]) group.add(onBall((a) => V(side * (0.72 + 0.1 * Math.cos(2 * a)), 0.72 * Math.cos(a), 0.72 * Math.sin(a))));
  group.rotation.set(0.35, 0.55, 0.3);
  const holder = new THREE.Group();
  holder.add(group);
  return withShadow(holder);
}

function makeDiamond(size, round, deep, material) {
  const shape = new THREE.Shape(), h = size / 2 - round;
  shape.absarc(h, h, round, 0, Math.PI / 2); shape.absarc(-h, h, round, Math.PI / 2, Math.PI); shape.absarc(-h, -h, round, Math.PI, Math.PI * 1.5); shape.absarc(h, -h, round, Math.PI * 1.5, Math.PI * 2);
  const mesh = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: deep, bevelSize: 0.012, bevelThickness: 0.012, bevelSegments: 3, curveSegments: 12 }), material);
  mesh.rotation.z = Math.PI / 4;
  const holder = new THREE.Group();     // it stands on its corner, whatever the holder does
  holder.add(mesh);
  return holder;
}
// rust and dust on an enamelled sheet
function makeWornSheet(colour, seed) {
  const canvas = document.createElement("canvas"); canvas.width = canvas.height = 1024;
  const c = canvas.getContext("2d"); c.fillStyle = colour; c.fillRect(0, 0, 1024, 1024);
  const random = (n) => { const v = Math.sin((n + seed) * 91.7) * 43758.5; return v - Math.floor(v); };
  for (let n = 0; n < 900; n += 1) { c.globalAlpha = 0.03 + 0.05 * random(n); c.fillStyle = random(n + 0.3) > 0.5 ? "#6b3414" : "#fff2c4"; c.beginPath(); c.ellipse(random(n + 0.1) * 1024, random(n + 0.2) * 1024, 4 + 60 * random(n + 0.4), 3 + 22 * random(n + 0.5), random(n) * 3, 0, 7); c.fill(); }
  for (let n = 0; n < 150; n += 1) { const edge = random(n + 0.6) > 0.5, x = edge ? (random(n + 2) > 0.5 ? 1024 : 0) + (random(n + 3) - 0.5) * 90 : random(n + 4) * 1024, y = edge ? random(n + 5) * 1024 : (random(n + 6) > 0.5 ? 1024 : 0) + (random(n + 7) - 0.5) * 90; c.globalAlpha = 0.5; c.fillStyle = "#5a2a12"; c.beginPath(); c.ellipse(x, y, 3 + 14 * random(n + 8), 2 + 9 * random(n + 9), n, 0, 7); c.fill(); }
  const map = new THREE.CanvasTexture(canvas); map.colorSpace = THREE.SRGBColorSpace; map.wrapS = map.wrapT = THREE.RepeatWrapping; map.repeat.set(0.31, 0.31); map.offset.set(0.5, 0.5); map.anisotropy = 16;
  return new THREE.MeshPhysicalMaterial({ map, metalness: 0.15, roughness: 0.38, clearcoat: 0.5, clearcoatRoughness: 0.3 });
}
function fit(model, width, height) {
  model.updateMatrixWorld(true);
  const size = new THREE.Box3().setFromObject(model), span = size.getSize(V(0, 0, 0)), middle = size.getCenter(V(0, 0, 0)), scale = Math.min(width / span.x, height / span.y);
  const holder = new THREE.Group();
  model.position.sub(middle);
  holder.add(model);
  holder.scale.setScalar(scale);
  holder.userData.deep = span.z * scale;
  return holder;
}
const turned = (model, y, x = 0) => { const holder = new THREE.Group(); model.rotation.set(x, y, 0); holder.add(model); return withShadow(holder); };
async function makeCamera() {
  const camera = await loadModel("Camera_01");
  camera.getObjectByName("Camera_01_strap")?.removeFromParent();
  return fit(turned(camera, 0.35), 3.05, 2.6);
}
async function makeMask() {
  const mask = await loadModel("old_gas_mask");
  mask.traverse((one) => {     // the hose is a metre long: leave out what hangs below the mask
    if (!one.isMesh) return;
    const { position } = one.geometry.attributes, old = one.geometry.index.array, kept = [];
    for (let n = 0; n < old.length; n += 3) if (Math.min(position.getY(old[n]), position.getY(old[n + 1]), position.getY(old[n + 2])) > -0.16) kept.push(old[n], old[n + 1], old[n + 2]);
    one.geometry = one.geometry.clone().setIndex(kept).toNonIndexed();
  });
  return fit(turned(mask, 0.3), 2.7, 2.8);
}
// a drawing painted on the sheet, as on a real warning sign
const PAINTING_METRES = { clear: 2.75, full: 2.1 };     // a drawing with no clear ground is a square, which must lie inside the diamond
function makePainting({ image, isClear }) {
  const map = new THREE.Texture(image); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 16; map.needsUpdate = true;
  const scale = PAINTING_METRES[isClear ? "clear" : "full"] / Math.max(image.width, image.height), holder = new THREE.Group();
  const sheet = new THREE.Mesh(new THREE.PlaneGeometry(image.width * scale, image.height * scale), new THREE.MeshPhysicalMaterial({ map, transparent: true, roughness: 0.38, clearcoat: 0.5, clearcoatRoughness: 0.3 }));
  holder.add(sheet); holder.userData.deep = 0;
  return holder;
}
const THING_MAKERS = { camera: makeCamera, mask: makeMask, ball: async () => fit(await makeBasketball(), 2.85, 2.85), bus: async () => fit(turned(makeBus(), -0.42), 3.6, 3), motorcycle: async () => fit(turned(makeMotorcycle(), -0.3), 3.5, 3) };
export async function makeSigns() {
  const group = new THREE.Group();
  for (const [number, sign] of SIGNS.entries()) {
    const one = new THREE.Group(), thing = sign.image ? makePainting(sign) : await THING_MAKERS[sign.thing]();
    one.add(put(makeDiamond(3.3, 0.3, 0.03, iron), 0, 4.1, -0.05), put(makeDiamond(3.16, 0.24, 0.03, makeWornSheet("#e9a81f", number * 7)), 0, 4.1, 0));
    for (const y of [-1.75, 1.75]) one.add(put(ball(0.05, chrome), 0, 4.1 + y, 0.05, [0, 0, 0], [1, 1, 0.5]));
    for (const x of [-0.42, 0.42]) { const post = new THREE.Mesh(new THREE.BoxGeometry(0.11, 6, 0.08), steel); one.add(put(post, x, 2.6, -0.14)); }
    thing.position.set(0, 4.1, 0.06 + thing.userData.deep / 2);
    one.add(thing);
    const spot = findSpot(sign.z, sign.x);
    one.position.set(spot.x, findHeight(sign.x, sign.z), spot.z);
    one.rotation.y = -spot.heading - Math.sign(sign.x) * 0.16;
    one.rotation.z = (number % 2 ? 1 : -1) * 0.012;
    group.add(withShadow(one));
    // the sun comes from the right: a right-hand sign would throw its shadow as a flat dark band over the whole road
    if (sign.x > 0) one.traverse((part) => { if (part.isMesh && part.parent !== one) part.castShadow = false; });
  }
  return group;
}

// the wear of a machine that has crossed a desert: fine scratches, dust and water marks, and dead insects
function makeWear({ seed, scratches = 900, dust = 2600, insects = 0, base = 30, tone = "#e6e2da" }) {
  const random = makeRandom(seed), make = () => { const canvas = document.createElement("canvas"); canvas.width = canvas.height = 1024; return canvas; };
  const colour = make(), rough = make(), c = colour.getContext("2d"), r = rough.getContext("2d");
  c.fillStyle = tone; c.fillRect(0, 0, 1024, 1024); r.fillStyle = `rgb(${base},${base},${base})`; r.fillRect(0, 0, 1024, 1024);
  const blot = (context, x, y, wide, tall, style) => { context.fillStyle = style; context.beginPath(); context.ellipse(x, y, wide, tall, random() * 3, 0, 7); context.fill(); };
  for (let n = 0; n < 70; n += 1) { const x = random() * 1024, y = random() * 1024, wide = 20 + 110 * random(), tall = 10 + 60 * random(); blot(r, x, y, wide, tall, "rgba(130,130,130,.2)"); blot(c, x, y, wide, tall, "rgba(130,100,70,.1)"); }
  for (let n = 0; n < dust; n += 1) { const x = random() * 1024, y = random() * 1024, size = 0.5 + 2.4 * random() ** 3; blot(c, x, y, size, size, "rgba(120,85,55,.45)"); blot(r, x, y, size, size, "rgb(190,190,190)"); }
  for (let n = 0; n < scratches; n += 1) {
    const x = random() * 1024, y = random() * 1024, turn = random() * 6.28, long = 4 + 46 * random() ** 2;
    for (const [context, style] of [[r, `rgba(200,200,200,${0.15 + 0.4 * random()})`], [c, `rgba(${random() > 0.5 ? "255,255,255" : "60,50,40"},.14)`]]) { context.strokeStyle = style; context.lineWidth = 0.6 + random(); context.beginPath(); context.moveTo(x, y); context.lineTo(x + Math.cos(turn) * long, y + Math.sin(turn) * long); context.stroke(); }
  }
  for (let n = 0; n < insects; n += 1) {
    const x = random() * 1024, y = 40 + random() * 330, size = 1.5 + 4 * random() ** 2;
    blot(c, x, y, size * 0.6, size * 1.7, "rgba(35,28,14,.85)"); blot(c, x, y + size * 2.4, size * 0.35, size * 3, "rgba(95,85,30,.45)"); blot(r, x, y, size, size * 2.4, "rgb(150,150,150)");
    for (let k = 0; k < 4; k += 1) blot(c, x + (random() - 0.5) * size * 7, y + (random() - 0.5) * size * 7, 0.8, 0.8, "rgba(40,30,15,.8)");
  }
  const map = new THREE.CanvasTexture(colour); map.colorSpace = THREE.SRGBColorSpace;
  const roughnessMap = new THREE.CanvasTexture(rough);
  for (const one of [map, roughnessMap]) { one.wrapS = one.wrapT = THREE.RepeatWrapping; one.anisotropy = 16; }
  return { map, roughnessMap };
}
// an old leather grip wound in a flat strap: the winding's edges, its stitches and the places the hand has polished
function makeGripSkin() {
  const make = () => { const canvas = document.createElement("canvas"); canvas.width = canvas.height = 512; return canvas; };
  const colour = make(), bump = make(), c = colour.getContext("2d"), b = bump.getContext("2d"), random = makeRandom(5);
  c.fillStyle = "#261b14"; c.fillRect(0, 0, 512, 512); b.fillStyle = "#909090"; b.fillRect(0, 0, 512, 512);
  for (let n = 0; n < 5000; n += 1) { const x = random() * 512, y = random() * 512; c.fillStyle = random() > 0.5 ? "rgba(150,105,65,.22)" : "rgba(8,5,3,.3)"; c.beginPath(); c.arc(x, y, 0.6 + 2.6 * random() ** 2, 0, 7); c.fill(); b.fillStyle = random() > 0.5 ? "rgba(255,255,255,.18)" : "rgba(0,0,0,.18)"; b.fillRect(x, y, 2, 2); }
  for (let n = 0; n < 40; n += 1) { const x = random() * 512, y = random() * 512, glow = c.createRadialGradient(x, y, 0, x, y, 30 + 60 * random()); glow.addColorStop(0, "rgba(160,112,68,.3)"); glow.addColorStop(1, "rgba(160,112,68,0)"); c.fillStyle = glow; c.fillRect(0, 0, 512, 512); }
  // the grip's length runs down the canvas, its girth across
  for (let k = -4; k < 8; k += 1) {
    const y = k * 118 + 22 * (random() - 0.5);
    for (const [context, width, style, shift] of [[c, 5, "rgba(6,3,2,.6)", 0], [b, 9, "#404040", 0], [b, 4, "#b8b8b8", 9]]) { context.strokeStyle = style; context.lineWidth = width; context.beginPath(); context.moveTo(0, y + shift); context.lineTo(512, y + 236 + shift); context.stroke(); }
    c.strokeStyle = "rgba(150,116,80,.4)"; c.lineWidth = 2; c.setLineDash([6, 9]); c.beginPath(); c.moveTo(0, y + 13); c.lineTo(512, y + 249); c.stroke(); c.setLineDash([]);
  }
  const map = new THREE.CanvasTexture(colour); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 16;
  return new THREE.MeshStandardMaterial({ map, bumpMap: new THREE.CanvasTexture(bump), bumpScale: 3, roughness: 0.68 });
}

// the motorcycle the viewer sits on, in the eye's own space: x right, y up, -z ahead
export function makeHandlebar(rearViewList) {
  const bar = new THREE.Group(), paint = lacquer("#930b02");
  // deep red lacquer: the colour lies under a hard clear coat, so the sky stands in it as one sharp streak
  Object.assign(paint, makeWear({ seed: 3, tone: "#930b02", scratches: 350, base: 80 })); paint.color.set("#ffffff");
  Object.assign(paint, { metalness: 0.4, clearcoat: 0.6, clearcoatRoughness: 0.025, envMapIntensity: 0.5 });
  // cast metal of the clamps and boxes: dull dark grey with a few chips, no mirror
  const cast = new THREE.MeshStandardMaterial({ color: "#4c4b49", metalness: 0.35, roughness: 1, ...makeWear({ seed: 9, base: 165, scratches: 260, dust: 1800 }) });
  cast.envMapIntensity = 0.55;
  const chrome = new THREE.MeshStandardMaterial({ color: "#d4d0c8", metalness: 1, roughness: 1, ...makeWear({ seed: 1 }) });
  const steel = new THREE.MeshStandardMaterial({ color: "#8b8781", metalness: 0.9, roughness: 1, ...makeWear({ seed: 2, base: 118, scratches: 1500 }) });
  const shell = new THREE.MeshStandardMaterial({ color: "#d4d0c8", metalness: 1, roughness: 1, ...makeWear({ seed: 4, insects: 46, dust: 3600 }) });
  const braid = new THREE.MeshStandardMaterial({ color: "#77736d", metalness: 0.85, roughness: 0.38 });
  const skin = makeGripSkin();
  // a turned part lying from one point to another
  const rod = (from, to, radius, material, sides = 32, endRadius = radius) => {
    const mesh = cylinder(endRadius, radius, from.distanceTo(to), material, sides);
    mesh.position.lerpVectors(from, to, 0.5);
    mesh.quaternion.setFromUnitVectors(V(0, 1, 0), to.clone().sub(from).normalize());
    return mesh;
  };
  const screw = (x, y, z, radius = 0.0065) => put(cylinder(radius, radius * 1.15, 0.007, steel, 6), x, y, z);
  const block = (wide, tall, deep, round, material) => {
    const shape = new THREE.Shape(), x = wide / 2 - round, y = deep / 2 - round;
    shape.absarc(x, y, round, 0, Math.PI / 2); shape.absarc(-x, y, round, Math.PI / 2, Math.PI); shape.absarc(-x, -y, round, Math.PI, Math.PI * 1.5); shape.absarc(x, -y, round, Math.PI * 1.5, Math.PI * 2);
    const geometry = new THREE.ExtrudeGeometry(shape, { depth: tall, bevelSize: 0.0065, bevelThickness: 0.0065, bevelSegments: 5, curveSegments: 12 });
    return new THREE.Mesh(geometry.translate(0, 0, -tall / 2).rotateX(-Math.PI / 2), material);
  };
  // one bar from grip to grip, bent like a real one
  bar.add(tube([V(-0.29, -0.407, -0.824), V(-0.2, -0.405, -0.915), V(-0.158, -0.418, -0.955), V(-0.128, -0.466, -0.982), V(-0.085, -0.482, -0.988), V(0, -0.482, -0.988), V(0.085, -0.482, -0.988), V(0.128, -0.466, -0.982), V(0.158, -0.418, -0.955), V(0.2, -0.405, -0.915), V(0.29, -0.407, -0.824)], 0.0135, chrome, { smoothness: 220, tension: 0.4 }));
  for (const side of [-1, 1]) {
    const at = (x, y, z) => V(side * x, y, z), inner = at(0.203, -0.405, -0.912), outer = at(0.29, -0.407, -0.825), along = outer.clone().sub(inner).normalize();
    // the grip with its ribs, flange and pointed end
    bar.add(rod(inner, outer, 0.0212, skin, 48));
    for (const share of [0.04, 0.96]) { const ring = new THREE.Mesh(new THREE.TorusGeometry(0.0212, 0.0024, 10, 40), rubber); ring.position.lerpVectors(inner, outer, share); ring.quaternion.setFromUnitVectors(V(0, 0, 1), along); bar.add(ring); }
    bar.add(rod(inner.clone().addScaledVector(along, -0.006), inner.clone().addScaledVector(along, 0.004), 0.027, chrome));
    bar.add(rod(outer, outer.clone().addScaledVector(along, 0.012), 0.024, chrome), rod(outer.clone().addScaledVector(along, 0.012), outer.clone().addScaledVector(along, 0.034), 0.019, chrome, 32, 0.004));
    // the switch housing and its two buttons
    bar.add(rod(inner.clone().addScaledVector(along, -0.05), inner.clone().addScaledVector(along, -0.006), 0.025, chrome));
    for (const share of [-0.038, -0.018]) { const spot = inner.clone().addScaledVector(along, share); bar.add(put(block(0.012, 0.007, 0.012, 0.003, rubber), spot.x, spot.y + 0.027, spot.z, [0, -side * 0.8, 0])); }
    // the lever's perch with the fluid cup, its lid and screws
    const perch = inner.clone().addScaledVector(along, -0.075);
    bar.add(rod(perch.clone().addScaledVector(along, -0.014), perch.clone().addScaledVector(along, 0.018), 0.022, cast));
    bar.add(put(block(0.052, 0.03, 0.036, 0.012, cast), perch.x, perch.y + 0.03, perch.z - 0.004, [0, -side * 0.75, 0]), put(block(0.046, 0.006, 0.03, 0.01, cast),perch.x, perch.y + 0.052, perch.z - 0.004, [0, -side * 0.75, 0]));
    for (const x of [-0.014, 0.014]) bar.add(screw(perch.x + x * 0.73 * side, perch.y + 0.059, perch.z - 0.004 + x * 0.68, 0.0038));
    // the lever, curved in front of the grip, with a ball at its end
    bar.add(tube([at(0.162, -0.41, -0.962), at(0.19, -0.414, -0.966), at(0.232, -0.422, -0.938), at(0.292, -0.432, -0.872)], 0.0058, chrome, { smoothness: 40, tension: 0.5 }), put(ball(0.0092, chrome), side * 0.292, -0.432, -0.872));
    // the mirror on a tapering stem
    bar.add(tube([at(0.158, -0.375, -0.95), at(0.176, -0.34, -0.965), at(0.218, -0.315, -0.972), at(0.243, -0.285, -0.978)], 0.0058, chrome, { smoothness: 40, tension: 0.5 }), rod(at(0.158, -0.4, -0.95), at(0.163, -0.372, -0.952), 0.011, chrome, 6));
    const mirror = new THREE.Group();
    const mirrorGlass = new THREE.MeshBasicMaterial({ map: rearViewList[side < 0 ? 0 : 1], color: "#d8d4cc", fog: false });     // what lies behind, drawn new for every frame
    mirror.add(put(ball(1, chrome), 0, 0, -0.018, [0, 0, 0], [0.083, 0.055, 0.03]), put(new THREE.Mesh(new THREE.CircleGeometry(1, 64), mirrorGlass), 0, 0, 0.0162, [0, 0, 0], [0.075, 0.0485, 1]), put(new THREE.Mesh(new THREE.TorusGeometry(1, 0.052, 14, 72), chrome), 0, 0, 0.0162, [0, 0, 0], [0.076, 0.0495, 0.07]));
    bar.add(put(mirror, side * 0.247, -0.252, -0.975, [0.03, -side * 0.14, side * 0.06]));
    // brake line and throttle cables, in gentle loops to the fork
    bar.add(tube([at(perch.x * side + 0.004, perch.y + 0.025, perch.z - 0.022), at(0.175, -0.425, -1.03), at(0.135, -0.51, -1.07), at(0.11, -0.63, -1.07)], 0.0045, braid, { smoothness: 50, tension: 0.5 }));
    bar.add(tube([at(0.176, -0.428, -0.93), at(0.13, -0.5, -0.955), at(0.062, -0.525, -1.035), at(0.03, -0.66, -1.06)], 0.0042, rubber, { smoothness: 50, tension: 0.5 }));
    bar.add(tube([at(0.19, -0.428, -0.918), at(0.17, -0.51, -0.93), at(0.11, -0.565, -0.99), at(0.07, -0.68, -1.04)], 0.0042, rubber, { smoothness: 50, tension: 0.5 }));
    bar.add(rod(at(0.176, -0.428, -0.93), at(0.162, -0.446, -0.937), 0.0075, chrome, 12));
    // fork legs, their covers, and the risers with their bolted caps
    bar.add(rod(at(0.098, -0.52, -1.02), at(0.098, -1.3, -1.28), 0.027, chrome), rod(at(0.098, -0.64, -1.06), at(0.098, -0.82, -1.12), 0.037, chrome), put(ball(0.03, chrome), side * 0.098, -0.525, -1.02, [0, 0, 0], [1, 0.55, 1]));
    bar.add(rod(at(0.09, -0.565, -0.99), at(0.09, -0.497, -0.988), 0.019, chrome, 24, 0.016), put(block(0.032, 0.016, 0.042, 0.01, cast),side * 0.09, -0.49, -0.988));
    for (const z of [-0.012, 0.012]) bar.add(screw(side * 0.09, -0.477, -0.988 + z, 0.005));
  }
  // the fork's upper clamp
  bar.add(put(block(0.245, 0.028, 0.082, 0.036, cast), 0, -0.565, -1.005, [0.08, 0, 0]), put(block(0.215, 0.028, 0.07, 0.03, cast), 0, -0.69, -1.045));
  for (const x of [-0.098, -0.03, 0.03, 0.098]) bar.add(screw(x, -0.546, -0.99, 0.009));
  // the headlight's chrome shell ahead of the bars, with its seam
  bar.add(put(ball(1, shell), 0, -0.575, -1.17, [0.05, 0, 0], [0.105, 0.098, 0.135]), put(new THREE.Mesh(new THREE.TorusGeometry(1, 0.035, 10, 64), chrome), 0, -0.575, -1.21, [0.05, 0, 0], [0.104, 0.097, 0.1]));
  // the dial under its glass
  const canvas = document.createElement("canvas"); canvas.width = canvas.height = 512;
  const c = canvas.getContext("2d"); c.fillStyle = "#efe6d2"; c.fillRect(0, 0, 512, 512); c.translate(256, 256); c.textAlign = "center"; c.textBaseline = "middle";
  for (let n = 0; n <= 24; n += 1) { const a = Math.PI * (0.75 + n / 24 * 1.5), big = n % 4 === 0; c.strokeStyle = "#453a2f"; c.lineWidth = big ? 9 : 4; c.beginPath(); c.moveTo(Math.cos(a) * 222, Math.sin(a) * 222); c.lineTo(Math.cos(a) * (big ? 185 : 202), Math.sin(a) * (big ? 185 : 202)); c.stroke(); if (big) { c.fillStyle = "#453a2f";c.font = "bold 46px Bebas"; c.fillText(String(n * 5), Math.cos(a) * 148, Math.sin(a) * 148); } }
  c.font = "34px Bebas"; c.fillText("MPH", 0, 92);
  const age = c.createRadialGradient(0, 0, 90, 0, 0, 260); age.addColorStop(0, "rgba(120,85,40,0)"); age.addColorStop(1, "rgba(90,58,24,.6)"); c.fillStyle = age; c.fillRect(-256, -256, 512, 512);
  for (let n = 0; n < 260; n += 1) { const v = (k) => { const s = Math.sin((n + k) * 39.7) * 9999; return s - Math.floor(s); }; c.fillStyle = `rgba(70,45,20,${0.05 + 0.15 * v(1)})`; c.beginPath(); c.arc(v(2) * 512 - 256, v(3) * 512 - 256, 1 + 4 * v(4) * v(5), 0, 7); c.fill(); }
  const face = new THREE.CanvasTexture(canvas); face.colorSpace = THREE.SRGBColorSpace; face.anisotropy = 16;
  const dial = new THREE.Group();
  const plate = new THREE.Mesh(new THREE.CircleGeometry(0.066, 64), new THREE.MeshPhysicalMaterial({ map: face, roughness: 0.5, clearcoat: 1, clearcoatRoughness: 0.02, emissive: "#fff6e2", emissiveMap: face, emissiveIntensity: 0 }));
  const needle = new THREE.Mesh(new THREE.BoxGeometry(0.056, 0.0035, 0.002).translate(0.02, 0, 0), new THREE.MeshStandardMaterial({ color: "#c0261a", roughness: 0.4 }));
  needle.position.z = 0.005;
  // the domed glass adds only what it mirrors: a faint glint over the face
  const pane = new THREE.Mesh(new THREE.SphereGeometry(0.12, 64, 24, 0, Math.PI * 2, 0, Math.asin(0.065 / 0.12)).rotateX(Math.PI / 2).translate(0, 0, 0.009 - 0.12 * Math.cos(Math.asin(0.065 / 0.12))), new THREE.MeshStandardMaterial({ color: "#000000", roughness: 0.04, metalness: 0, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, envMapIntensity: 2.5 }));
  const hub = new THREE.MeshStandardMaterial({ color: "#161412", roughness: 0.35, metalness: 0.6 });
  dial.add(plate, needle, pane, put(cylinder(0.0055, 0.0065, 0.005, hub), 0, 0, 0.006, [Math.PI / 2, 0, 0]),new THREE.Mesh(new THREE.TorusGeometry(0.069, 0.0085, 20, 72), chrome), put(ball(1, chrome), 0, 0, -0.066, [0, 0, 0], [0.075, 0.075, 0.06]));
  dial.scale.setScalar(0.82);
  bar.add(put(dial, 0, -0.478, -0.955, [-0.55, 0, 0]));
  // the nose of the tank: deep lacquer, a chrome console with screws, the filler cap and two painted pinstripes on each side
  const tank = { y: -0.705, z: -0.7, wide: 0.172, tall: 0.155, long: 0.37 };
  bar.add(put(ball(1, paint), 0, tank.y, tank.z, [0, 0, 0], [tank.wide, tank.tall, tank.long]));
  const onTank = (angle, along, lift = 1.004) => { const round = Math.sqrt(1 - along * along) * lift; return V(Math.sin(angle) * tank.wide * round, tank.y + Math.cos(angle) * tank.tall * round, tank.z + along * tank.long * lift); };
  const gold = new THREE.MeshStandardMaterial({ color: "#e0b865", metalness: 0.8, roughness: 0.25 });
  for (const angle of [-0.62, -0.5, 0.5, 0.62]) bar.add(tube(Array.from({ length: 13 }, (_, n) => onTank(angle * (1 - 0.35 * Math.abs(n / 12 - 0.5)), -0.82 + n / 12 * 1.5)), Math.abs(angle) > 0.55 ? 0.0032 : 0.0014, gold, { smoothness: 80, tension: 0.5 }));
  bar.add(tube(Array.from({ length: 11 }, (_, n) => onTank(0, -0.86 + n / 10 * 1.1, 0.985)), 0.022, chrome, { smoothness: 70, tension: 0.5 }));
  for (const along of [-0.74, -0.2]) bar.add(screw(0, onTank(0, along, 0.985).y + 0.023, onTank(0, along).z, 0.0075));
  const cap = onTank(0, -0.48);
  bar.add(put(cylinder(0.043, 0.047, 0.016, chrome, 48), 0, cap.y + 0.02, cap.z), put(cylinder(0.031, 0.036, 0.014, steel, 48), 0, cap.y + 0.033, cap.z), put(ball(1, chrome), 0, cap.y + 0.038, cap.z, [0, 0, 0], [0.026, 0.009, 0.026]));
  withShadow(bar);
  pane.castShadow = false;
  bar.userData.move = (time) => {
    const speed = findSpeed(time), shake = Math.min(1, speed / 20) * 0.6 + 0.4;
    const miles = clamp(47 + speed * 0.22 + 2.2 * Math.sin(time * 1.3) + 0.7 * Math.sin(time * 4.7), 45, 60);     // a calm ride
    needle.rotation.z = -Math.PI * (0.75 + 1.5 * miles / 120);
    // once the sun is low the dial is lit from inside: paper white, not the pink of the sky it mirrors
    const lit = smooth((time - 22.6) / 2);
    plate.material.color.setScalar(1 - 0.75 * lit); plate.material.emissiveIntensity = 0.42 * lit; plate.material.clearcoat = 1 - 0.8 * lit;
    // as the eye lifts to a board the machine sinks out of the frame, so it never vanishes in sight
    const sunk = 0.26 * smooth((findRide(time).hor - 1040) / 370);
    bar.position.set(Math.sin(time * 61) * 0.0009 * shake, Math.sin(time * 47 + 1) * 0.0013 * shake - sunk, 0);
  };
  return bar;
}
export { smooth };
