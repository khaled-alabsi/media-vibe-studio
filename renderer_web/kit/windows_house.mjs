// The brick house of the lit windows look at dusk: photographed brick and stone, sash windows with cloth blinds lit from behind, the door with
// its hall, the stoop with its railing, the cornice, the dark neighbours, the street lamp and the wet pavement. Measures in `windows_plan.mjs`.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { makeCanvas, toTexture } from "./poker_cards.mjs";
import { LETTERS } from "./windows_blinds.mjs";
import { DOOR, SPOTS, WINDOW } from "./windows_plan.mjs";

export const FILES = new URL("../../assets/downloaded/windows/", import.meta.url).href;     // the photographed surfaces, the sky and the things (`fetch-assets`)
const LINEN = new URL("../../assets/downloaded/poker/surfaces/", import.meta.url).href;     // the blinds' cloth is the poker table look's linen
const REVEAL = 3;                                                                           // how deep the wall is at a window
const UNLIT_CLOTH = "#3f3a33";                                                              // dark, so the street lamp never washes out what a lit blind shows
const GLOW = { cloth: 1.3, lamp: 34 };                                                      // a lit window: the cloth's own light, and what falls on the stone

const textureLoader = new THREE.TextureLoader();
const lay = (one) => { one.traverse((part) => { if (part.isMesh) part.castShadow = part.receiveShadow = true; }); return one; };
const at = (one, x, y, z) => { one.position.set(x, y, z); return one; };

async function loadSurface(name, size, { folder = `${FILES}surfaces/`, ...rest } = {}) {     // `size`: how many units one picture of the surface covers
  const [map, normalMap, roughnessMap] = await Promise.all(["Diffuse", "nor_gl", "Rough"].map((kind) => textureLoader.loadAsync(`${folder}${name}_${kind}.jpg`)));
  map.colorSpace = THREE.SRGBColorSpace;
  for (const one of [map, normalMap, roughnessMap]) { one.wrapS = one.wrapT = THREE.RepeatWrapping; one.anisotropy = 16; one.repeat.set(1 / size, 1 / size); }
  return new THREE.MeshPhysicalMaterial({ map, normalMap, roughnessMap, ...rest });
}
async function loadModel(name) {     // it stands on y = 0, its middle at x = z = 0
  const { scene } = await new GLTFLoader().loadAsync(`${FILES}models/${name}/${name}.gltf`), holder = new THREE.Group();
  scene.scale.setScalar(10); scene.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(scene), middle = box.getCenter(new THREE.Vector3());
  scene.position.set(-middle.x, -box.min.y, -middle.z);
  return holder.add(lay(scene));
}

// A block whose surface is measured in the world's units, so brick and grain have one size everywhere.
function makeBlock(wide, high, deep, material, round = 0.08) {
  const geometry = new RoundedBoxGeometry(wide, high, deep, 3, Math.min(round, wide / 3, high / 3, deep / 3)), { position: place, normal, uv } = geometry.attributes;
  for (let n = 0; n < place.count; n += 1) {
    const [x, y, z] = [place.getX(n), place.getY(n), place.getZ(n)];
    if (Math.abs(normal.getY(n)) > 0.6) uv.setXY(n, x, z); else if (Math.abs(normal.getX(n)) > 0.6) uv.setXY(n, z, y); else uv.setXY(n, x, y);
  }
  return lay(new THREE.Mesh(geometry, material));
}
function makeWall(left, right, high, openings, brick) {
  const point = ([x, y]) => new THREE.Vector2(x, y), shape = new THREE.Shape([[left, 0], [right, 0], [right, high], [left, high]].map(point));
  for (const { x, y, wide, tall } of openings) shape.holes.push(new THREE.Path([[x - wide / 2, y], [x - wide / 2, y + tall], [x + wide / 2, y + tall], [x + wide / 2, y]].map(point)));
  return at(lay(new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: REVEAL, bevelEnabled: false }), brick)), 0, 0, -REVEAL);
}

// One sash window. `light(share)` turns its lamp, `show(canvas)` hangs another picture on its blind; `blind` is the cloth, for the words' places.
function makeWindow({ stone, paint, glass, linen }, picture) {
  const { wide, high } = WINDOW, group = new THREE.Group(), bar = (w, h, x, y, z, deep = 0.7) => group.add(at(makeBlock(w, h, deep, paint, 0.1), x, y, z));
  group.add(at(makeBlock(wide + 2.6, 1.3, 2.6, stone, 0.12), 0, -0.65, 0.3), at(makeBlock(wide + 2.6, 3.4, 1.1, stone, 0.14), 0, high + 1.7, 0.1));
  for (const side of [-1, 1]) { bar(0.7, high, side * (wide / 2 - 0.35), high / 2, -1.7, 1.5); bar(0.55, high / 2, side * (wide / 2 - 0.95), high / 4, -1.75); bar(0.55, high / 2, side * (wide / 2 - 0.95), high * 0.75, -2.3); }
  bar(wide, 0.7, 0, high - 0.35, -1.7, 1.5); bar(wide, 0.6, 0, 0.3, -1.6, 1.5); bar(wide - 1.4, 0.75, 0, 1.0, -1.75); bar(wide - 1.4, 0.55, 0, high - 0.95, -2.3); bar(wide - 1.4, 0.6, 0, high / 2, -1.8); bar(wide - 1.4, 0.5, 0, high / 2 + 0.15, -2.3);
  for (const [y, z] of [[high / 4 + 0.3, -1.8], [high * 0.75 - 0.2, -2.35]]) group.add(at(new THREE.Mesh(new THREE.PlaneGeometry(wide - 1.8, high / 2 - 1), glass), 0, y, z));
  const map = toTexture(picture), cloth = new THREE.PlaneGeometry(wide, high, 60, 60), place = cloth.attributes.position;
  for (let n = 0; n < place.count; n += 1) place.setZ(n, 0.05 * Math.sin(place.getX(n) * 1.1 + 0.4 * Math.sin(place.getY(n) * 0.35)));     // it hangs, never flat
  cloth.computeVertexNormals();
  const { map: weave, normalMap, roughnessMap } = linen, clothSurface = new THREE.MeshPhysicalMaterial({ map: weave, normalMap, roughnessMap, color: UNLIT_CLOTH, emissive: "#ffffff", emissiveMap: map, emissiveIntensity: 0 });
  const blind = at(new THREE.Mesh(cloth, clothSurface), 0, high / 2, -3.1), glow = at(new THREE.PointLight("#ffb469", 0, 34, 1.8), 0, high * 0.45, 1.6);
  blind.receiveShadow = true; group.add(blind, glow);
  const light = (share) => { clothSurface.emissiveIntensity = GLOW.cloth * share; glow.intensity = GLOW.lamp * share; };
  const show = (canvas) => { if (map.image === canvas && !canvas.isChanged) return; map.image = canvas; canvas.isChanged = false; map.needsUpdate = true; };
  return Object.assign(group, { light, show, blind });
}

// The door in its frame, the hall behind it, and the words in gold leaf on the glass above. `set({open, hall, gold})`, each a share.
function makeDoor({ paint, glass, stone }, wood, goldText) {
  const group = new THREE.Group(), { wide, low, high } = DOOR, leafWide = 9.4, leafHigh = 19, green = wood.clone();
  green.color.setRGB(0.16, 0.3, 0.22); green.clearcoat = 0.5; green.clearcoatRoughness = 0.35;
  group.add(at(makeBlock(wide + 4, 3.6, 1.6, stone, 0.14), 0, high - low + 1.8, 0.2), at(makeBlock(wide + 5.4, 0.9, 3, stone, 0.14), 0, high - low + 4, 0.7));
  const bar = (w, h, x, y) => group.add(at(makeBlock(w, h, 2, paint, 0.12), x, y, -1.6));
  for (const side of [-1, 1]) { bar(1.7, high - low, side * (wide / 2 - 0.85), (high - low) / 2); group.add(at(makeBlock(1.1, high - low, 0.9, paint, 0.2), side * (wide / 2 - 0.85), (high - low) / 2, -0.4)); }
  bar(wide, 0.9, 0, leafHigh + 0.45); bar(wide, 0.9, 0, high - low - 0.45);
  const leaf = new THREE.Group(), brass = new THREE.MeshPhysicalMaterial({ color: "#c89a45", metalness: 1, roughness: 0.28 });
  leaf.add(at(makeBlock(leafWide, leafHigh, 0.5, green, 0.08), leafWide / 2, leafHigh / 2, 0));
  for (const [y, tall] of [[3.4, 4.6], [9.2, 5.2], [15.4, 5]]) for (const x of [0.28, 0.72]) for (const face of [-1, 1]) leaf.add(at(makeBlock(3.2, tall, 0.35, green, 0.16), leafWide * x, y, 0.2 * face), at(makeBlock(2.3, tall - 0.9, 0.35, green, 0.16), leafWide * x, y, 0.34 * face));
  for (const face of [-1, 1]) leaf.add(at(lay(new THREE.Mesh(new THREE.SphereGeometry(0.38, 32, 24), brass)), leafWide - 0.75, 9, 0.62 * face));
  group.add(at(leaf, -leafWide / 2, 0, -2.2));
  // the hall: plaster walls, a floor, the stairs that go up, a lamp that hangs inside
  const plaster = new THREE.MeshPhysicalMaterial({ color: "#d8b98c", roughness: 0.9 });
  for (const [w, h, d, x, y, z] of [[0.4, 26, 34, -6.6, 12, -20], [0.4, 26, 34, 6.6, 12, -20], [14, 26, 0.4, 0, 12, -37], [14, 0.4, 34, 0, 25, -20]]) group.add(at(makeBlock(w, h, d, plaster), x, y, z));
  group.add(at(makeBlock(14, 0.4, 34, wood), 0, -0.2, -20));
  for (let n = 0; n < 7; n += 1) group.add(at(makeBlock(6.4, 1.8, 3, wood), 2.9, 0.9 + n * 1.8, -20 - n * 2.6));
  const lamp = at(new THREE.PointLight("#ffbf78", 0, 0, 1.6), -1.5, 17, -13);
  lamp.castShadow = true; lamp.shadow.mapSize.set(1024, 1024); lamp.shadow.bias = -0.003; lamp.shadow.radius = 5; group.add(lamp);
  const over = { wide: wide - 3.6, tall: high - low - leafHigh - 1.8 }, y = leafHigh + 0.9 + over.tall / 2, pane = new THREE.MeshBasicMaterial({ color: "#000" }), sheet = new THREE.PlaneGeometry(over.wide, over.tall);
  group.add(at(new THREE.Mesh(sheet, pane), 0, y, -2.3), at(new THREE.Mesh(sheet, glass), 0, y, -2.1));
  const [gold, g] = makeCanvas(1200, 520);
  g.font = `800 440px "${LETTERS}"`; g.textAlign = "center"; g.textBaseline = "middle"; g.lineWidth = 12; g.strokeStyle = "#3a2408"; g.strokeText(goldText, 600, 282, 1150); g.fillStyle = "#f2c869"; g.fillText(goldText, 600, 282, 1150);
  const goldMap = toTexture(gold), words = at(new THREE.Mesh(new THREE.PlaneGeometry(over.tall * 1200 / 520, over.tall), new THREE.MeshStandardMaterial({ map: goldMap, emissive: "#ffffff", emissiveMap: goldMap, transparent: true, roughness: 0.3, metalness: 0.3 })), 0, y, -2.0);
  group.add(words);
  const set = ({ open, hall, gold: share }) => { leaf.rotation.y = 1.35 * open; lamp.intensity = 210 * hall; pane.color.setRGB(0.2 * hall, 0.1 * hall, 0.035 * hall); words.material.emissiveIntensity = 0.75 * share; words.material.opacity = share; words.visible = share > 0; };
  const unit = over.tall / 520;
  return Object.assign(at(group, DOOR.x, DOOR.low, 0), { set, words, wordsBox: { x: 0, y: (260 - 282) * unit, width: Math.min(1150, g.measureText(goldText).width) * unit, height: 330 * unit } });
}

function makeStoop({ stone }) {
  const group = new THREE.Group(), iron = new THREE.MeshPhysicalMaterial({ color: "#15161a", metalness: 0.75, roughness: 0.42, clearcoat: 0.4 }), steps = 7, rise = DOOR.low / steps, run = 2.9, landing = 9, wide = 15;
  group.add(at(makeBlock(wide, DOOR.low, landing, stone, 0.14), 0, DOOR.low / 2, landing / 2));
  for (let n = 1; n < steps; n += 1) group.add(at(makeBlock(wide, DOOR.low - n * rise, run, stone, 0.14), 0, (DOOR.low - n * rise) / 2, landing + (n - 0.5) * run));
  const rod = (from, to, thick) => { const a = new THREE.Vector3(...from), b = new THREE.Vector3(...to), one = lay(new THREE.Mesh(new THREE.CylinderGeometry(thick, thick, a.distanceTo(b), 14), iron)); one.position.copy(a).add(b).multiplyScalar(0.5); one.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.sub(a).normalize()); group.add(one); };
  const end = landing + (steps - 1) * run, height = 9, foot = (z) => (z <= landing ? DOOR.low : DOOR.low - Math.min(steps - 1, Math.ceil((z - landing) / run)) * rise), rail = (z) => (z <= landing ? DOOR.low : DOOR.low - (z - landing) / run * rise) + height;
  for (const side of [-1, 1]) {
    const x = side * (wide / 2 - 0.6);
    for (const [down, thick] of [[0, 0.26], [7.6, 0.14]]) { rod([x, rail(0.3) - down, 0.3], [x, rail(landing) - down, landing], thick); rod([x, rail(landing) - down, landing], [x, rail(end) - down, end], thick); }
    for (let z = 0.9; z < end - 0.4; z += 1.25) rod([x, foot(z), z], [x, rail(z), z], 0.11);
    for (const z of [landing, end - 0.2]) { rod([x, foot(z), z], [x, rail(z) + 1.2, z], 0.36); group.add(at(lay(new THREE.Mesh(new THREE.SphereGeometry(0.62, 28, 20), iron)), x, rail(z) + 1.6, z)); }
  }
  return at(group, DOOR.x, 0, 0);
}

function makeCornice(left, right, y, paint) {
  const group = new THREE.Group(), wide = right - left, middle = (left + right) / 2;
  group.add(at(makeBlock(wide, 1.2, 1.6, paint), middle, y, 0.5), at(makeBlock(wide, 3.6, 1.0, paint), middle, y + 2.4, 0.3), at(makeBlock(wide + 0.6, 1.3, 4.6, paint, 0.2), middle, y + 5.4, 1.9), at(makeBlock(wide + 1.2, 0.9, 5.6, paint, 0.2), middle, y + 6.5, 2.4));
  for (let x = left + 1.6; x < right - 1; x += (wide - 3.2) / 10) group.add(at(makeBlock(1.1, 3.8, 3.2, paint, 0.3), x, y + 2.8, 1.5));
  return group;
}
function makeNeighbour(side, { stone, paint }, brick, cornicePaint) {
  const group = new THREE.Group(), other = brick.clone(), dark = new THREE.MeshPhysicalMaterial({ color: "#07090c", roughness: 0.12 }), [left, right] = side < 0 ? [-72, -22] : [22, 72];
  other.color.setRGB(...(side < 0 ? [0.72, 0.66, 0.64] : [0.95, 0.8, 0.66]));
  const spots = [32, 52].flatMap((x) => [14, 44, 74, 104].map((y) => ({ x: side * x, y, wide: 12, tall: 19 }))), wall = makeWall(left, right, 138, spots, other);
  wall.position.z -= 1.2; const top = makeCornice(left, right, 128, cornicePaint); top.position.z = -1.2; group.add(wall, top);
  for (const { x, y, wide, tall } of spots) {
    group.add(at(makeBlock(wide + 2.4, 1.2, 2.2, stone, 0.1), x, y - 0.6, -1), at(makeBlock(wide + 2.4, 3, 0.9, stone, 0.1), x, y + tall + 1.5, -1.1), at(makeBlock(wide, 0.6, 0.6, paint), x, y + tall / 2, -3), at(new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), dark), x, y + tall / 2, -3.4));
    for (const edge of [-1, 1]) group.add(at(makeBlock(0.7, tall, 0.8, paint), x + edge * (wide / 2 - 0.35), y + tall / 2, -3));
  }
  return group;
}

// A brass plate with engraved words, screwed on the stone over a window; `lineList` holds each line's box from the plate's middle.
const PLATE_PX = 1400;
export function makePlate(textList, width = 11.6) {
  const one = textList.length === 1, height = one ? 2.5 : 3.5, [canvas, c] = makeCanvas(PLATE_PX, Math.round(PLATE_PX * height / width)), tall = canvas.height, unit = width / PLATE_PX;
  const metal = c.createLinearGradient(0, 0, PLATE_PX, tall); metal.addColorStop(0, "#c79a4c"); metal.addColorStop(0.45, "#e9c67c"); metal.addColorStop(1, "#a97c34"); c.fillStyle = metal; c.fillRect(0, 0, PLATE_PX, tall);
  c.strokeStyle = "#4a3110"; c.lineWidth = 6; c.strokeRect(22, 22, PLATE_PX - 44, tall - 44); c.textAlign = "center"; c.textBaseline = "middle"; c.letterSpacing = "6px";
  const room = PLATE_PX - 130, lineList = textList.map((text, n) => {
    const size = tall * (one ? 0.56 : n ? 0.33 : 0.38), row = tall * (one ? 0.53 : 0.32 + n * 0.38);
    c.font = `800 ${size}px "${LETTERS}"`; const wide = Math.min(room, c.measureText(text).width);
    c.fillStyle = "rgba(255, 238, 190, .7)"; c.fillText(text, PLATE_PX / 2 + 3, row + 3, room); c.fillStyle = "#24160a"; c.fillText(text, PLATE_PX / 2 + 3, row, room);
    return { text, y: (tall / 2 - row) * unit, width: wide * unit, height: 0.76 * size * unit };     // capitals and figures fill three quarters of a letter's size
  });
  const map = toTexture(canvas), side = new THREE.MeshPhysicalMaterial({ color: "#a97c34", metalness: 1, roughness: 0.35 }), front = new THREE.MeshPhysicalMaterial({ map, emissiveMap: map, emissive: "#ffffff", emissiveIntensity: 0.34, metalness: 0.45, roughness: 0.36 });
  return Object.assign(lay(new THREE.Mesh(new THREE.BoxGeometry(width, height, 0.25), [side, side, side, side, front, side])), { lineList, tall: height });
}
export const placePlate = (plate, spot, share) => { const [x, y] = SPOTS[spot]; plate.visible = share > 0; plate.position.set(x, y + WINDOW.high + 0.5 + plate.tall / 2, 0.9); plate.scale.setScalar(0.6 + 0.4 * share); };

// The street at dusk with the whole house: {group, windows: {spot: window}, door}. `pictures` holds each window's first blind.
export async function makeStreet({ pictures, goldText = "" }) {
  const [brick, stone, pavement, linen, wood, suitcase, lamp] = await Promise.all([loadSurface("red_brick", 16), loadSurface("concrete_wall_006", 22), loadSurface("concrete_pavement", 26, { clearcoat: 0.9, clearcoatRoughness: 0.16 }),
    loadSurface("rough_linen", 7, { folder: LINEN }), loadSurface("wood_table_worn", 9), loadModel("vintage_suitcase"), loadModel("street_lamp_01")]);
  stone.color.setRGB(1.25, 1.1, 0.92); pavement.color.setRGB(0.5, 0.52, 0.56);
  const paint = new THREE.MeshPhysicalMaterial({ color: "#cfc5b0", roughness: 0.5, clearcoat: 0.25 }), cornicePaint = new THREE.MeshPhysicalMaterial({ color: "#4b3a30", roughness: 0.55 });
  const glass = new THREE.MeshPhysicalMaterial({ color: "#05070a", transparent: true, opacity: 0.1, roughness: 0.22, envMapIntensity: 1.1, depthWrite: false }), kit = { stone, paint, glass, linen }, group = new THREE.Group();
  const holes = [...Object.values(SPOTS).map(([x, y]) => ({ x, y, wide: WINDOW.wide, tall: WINDOW.high })), { x: DOOR.x, y: DOOR.low, wide: DOOR.wide, tall: DOOR.high - DOOR.low }];
  const roof = at(makeBlock(44, 1, 40, cornicePaint), 0, 141, -22); roof.castShadow = false;
  group.add(makeWall(-22, 22, 142, holes, brick), makeCornice(-22, 22, 132, cornicePaint), at(makeBlock(44, 11, 0.7, stone, 0.1), 0, 5.5, 0.2), at(makeBlock(44, 1.4, 1.2, stone, 0.2), 0, 11.4, 0.3), roof,
            at(makeBlock(44, 142, 1, new THREE.MeshBasicMaterial({ color: "#030303" })), 0, 71, -42), makeNeighbour(-1, kit, brick, cornicePaint), makeNeighbour(1, kit, brick, cornicePaint));     // the black wall: nothing shines through the house
  const ground = at(new THREE.Mesh(new THREE.PlaneGeometry(260, 200), pavement), 0, 0, 98), { uv } = ground.geometry.attributes;
  for (let n = 0; n < uv.count; n += 1) uv.setXY(n, uv.getX(n) * 260, uv.getY(n) * 200);
  ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true;
  const windows = Object.fromEntries(Object.entries(SPOTS).map(([spot, [x, y]]) => [spot, at(makeWindow(kit, pictures[spot]), x, y, 0)])), door = makeDoor(kit, wood, goldText);
  suitcase.rotation.y = 0.35;
  group.add(ground, ...Object.values(windows), door, makeStoop(kit), at(suitcase, -14.4, DOOR.low, 4.6), at(lamp, 27, 0, 24));
  // the street lamp, warm from the right, and the last cool light of the sky from the left
  const bulb = at(new THREE.SpotLight("#ffbe7a", 15000, 0, 1.25, 0.7, 1.9), 27, 50, 24), dusk = at(new THREE.DirectionalLight("#8fa9e6", 0.85), -70, 150, 90);
  bulb.target.position.set(-6, 14, 0); dusk.target.position.set(0, 60, 0);
  for (const [light, bias, normalBias, radius, frame] of [[bulb, -0.0006, 0.05, 4, { near: 4, far: 160 }], [dusk, -0.0005, 0.08, 5, { left: -90, right: 90, top: 95, bottom: -95, near: 10, far: 320 }]]) { light.castShadow = true; light.shadow.mapSize.set(4096, 4096); Object.assign(light.shadow, { bias, normalBias, radius }); Object.assign(light.shadow.camera, frame); group.add(light, light.target); }
  return { group, windows, door };
}
