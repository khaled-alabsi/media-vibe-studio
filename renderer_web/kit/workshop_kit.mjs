// A bright workshop by day: a brick wall, a worn concrete floor and a motorcycle of our own that stands whole, falls into its parts, and is built anew round
// its engine. A large print of a person with their words can hang on the wall. x from the wall to the viewer, y up, z to the left.
import * as THREE from "three";
import {RoomEnvironment} from "three/addons/environments/RoomEnvironment.js";

import {FONT, layWords} from "./boardgame_pieces.mjs";
import {clamp, ease, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, share, smoothNoise, toTexture} from "./daylight_room.mjs";
import {buildHelmet, buildMotorcycle, LOOK_DICT} from "./workshop_motorcycle.mjs";
import {CRUSH_SECONDS} from "./workshop_plan.mjs";

const FONT_FILE = "../../assets/downloaded/fonts/PlayfairDisplay-Variable.ttf", SURFACE_FOLDER = "../../assets/downloaded/highway/surfaces";
const FULL_SAMPLES = 20, QUICK_SAMPLES = 3, SHUTTER = 1 / 60, WALL_X = -1.15;
const PRINT = {wide: 2.36, high: 2.95, y: 2.95, pixels: 1200, edge: 40, words: 0.35, least: 0.5, inkSeconds: 0.35};         // `words`: the part of the height under the photo
const SUN = {place: [6.4, 6.2, 5.2], target: [0.6, 0.6, 0], power: 620, angle: 0.44, spread: 0.45}, DOME = {power: 1.35, far: 8, target: [0.9, 0.4, 0]};
// How each part lies after the fall, as things lie that nobody laid down: x and z of its middle and the turns, in degrees, that lay it there.
const LYING = {
  engine: {x: 0.35, z: -0.12, turn: [8, 24, 76]}, frame: {x: 1.12, z: 0.12, turn: [0, -14, 87]}, tank: {x: 1.98, z: 0.62, turn: [24, -52, 38]}, seat: {x: 1.86, z: -0.62, turn: [4, 71, 164]},
  front: {x: 0.2, z: 0.84, turn: [0, 20, 88]}, rear: {x: 0.52, z: -0.8, turn: [0, -14, 91]}, fork: {x: 2.86, z: 0.36, turn: [84, 38, 0]}, bars: {x: 3.3, z: -0.22, turn: [92, 34, 0]}, lamp: {x: 2.5, z: 0.0, turn: [-28, 118, 0]},
  tail: {x: -0.62, z: 0.5, turn: [0, 62, 80]}, guard: {x: 1.3, z: -0.82, turn: [0, 48, 82]}, pipes: {x: -0.62, z: -0.42, turn: [0, 9, 80]}, arm: {x: 2.72, z: -0.6, turn: [0, 32, 84]},
};
const HELMET = {home: [0, 0.95, -0.4], fallen: {x: 1.72, z: 0.04, turn: [0, 60, 0]}, crushed: {x: 1.72, z: 0.04, turn: [0, 128, 84]}};
const FALL = {tiltSeconds: 0.42, tilt: 0.55, release: 0.3, seconds: 0.72, hop: 0.34, bounce: 0.33, high: 0.07}, SIDE = {far: 3.4, up: 0.9};
const TRUCK = {far: 6, long: 3.4};

const toRadians = (list) => list.map((degrees) => degrees * Math.PI / 180);
const place = new THREE.Vector3(), turned = new THREE.Quaternion(), UP = new THREE.Vector3(0, 0, 1);

async function loadSurface(name, repeat, extra) {
  const load = async (kind, isColour) => {
    const map = Object.assign(await new THREE.TextureLoader().loadAsync(`${SURFACE_FOLDER}/${name}_${kind}.jpg`),
      {wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 16, colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace});
    map.repeat.set(...repeat);
    return map;
  };

  return new THREE.MeshStandardMaterial({map: await load("Diffuse", true), normalMap: await load("nor_gl", false), roughnessMap: await load("Rough", false), ...extra});
}

async function buildRoom(scene) {
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(22, 9), await loadSurface("whitewashed_brick", [8.2, 3.35], {color: new THREE.Color(1.02, 1.05, 1.1), normalScale: new THREE.Vector2(1.3, 1.3), envMapIntensity: 0.8}));
  wall.rotation.y = Math.PI / 2;
  wall.position.set(WALL_X, 4.5, 0);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(16, 22), await loadSurface("concrete_floor_worn_001", [5, 6.9], {color: new THREE.Color(2.7, 2.62, 2.5), roughness: 0.85, envMapIntensity: 0.7}));
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(5.8, 0, 0);
  const skirting = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.16, 22), new THREE.MeshStandardMaterial({color: "#8d9698", roughness: 0.6}));
  skirting.position.set(WALL_X + 0.02, 0.08, 0);
  [wall, floor, skirting].forEach((one) => { one.receiveShadow = true; });
  scene.add(wall, floor, skirting);
}

// The daylight: a sun through a high window, and the light of the whole room, which comes from another side in each of a frame's pictures, so it is dark
// right under every part. Gives setLight(k, count).
function lightWorkshop(scene) {
  const sun = new THREE.SpotLight("#fff1dc", SUN.power, 0, SUN.angle, 0.7, 2), dome = new THREE.DirectionalLight("#eef3fa", DOME.power);
  [sun, dome].forEach((light) => { light.castShadow = true; });
  sun.shadow.mapSize.set(4096, 4096);
  dome.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {near: 3, far: 18});
  Object.assign(dome.shadow.camera, {left: -4.5, right: 4.5, top: 4.5, bottom: -4.5, near: 0.5, far: 16});
  Object.assign(sun.shadow, {bias: -0.0003, normalBias: 0.006, radius: 3});
  Object.assign(dome.shadow, {bias: -0.0004, normalBias: 0.012});
  sun.target.position.set(...SUN.target);
  dome.target.position.set(...DOME.target);
  scene.add(sun, sun.target, dome, dome.target);

  return (k, count) => {
    const turn = k * 2.4, ring = SUN.spread * Math.sqrt((k + 0.5) / count), high = Math.acos(Math.sqrt(1 - (k + 0.5) / count * 0.93)), round = k * 2.39996;      // even over the half sphere, weighted to the top
    sun.position.set(SUN.place[0] + ring * Math.cos(turn), SUN.place[1] + ring * Math.sin(turn), SUN.place[2] + 0.9 * ring * Math.sin(turn * 1.7));
    dome.position.set(DOME.target[0] + DOME.far * Math.abs(Math.sin(high) * Math.cos(round)), DOME.target[1] + DOME.far * Math.cos(high), DOME.far * Math.sin(high) * Math.sin(round));
  };
}

// ---------- the print on the wall ----------
// words: {textList, momentList}. Gives {sheet, part, wordList, write(second)}; `part` is what is seen of the photo, as shares of it.
async function hangPrint(scene, {src, faceList, words, tool}) {
  const canvas = makeCanvas(PRINT.pixels, Math.round(PRINT.pixels * PRINT.high / PRINT.wide)), pen = canvas.getContext("2d"), image = await loadImage(src), {edge} = PRINT;
  const box = {left: edge, top: edge, width: canvas.width - 2 * edge, height: canvas.height * (1 - PRINT.words) - edge}, cut = placePhoto({image, faceList, src}, box, {leastPixels: PRINT.least, place: "on the print"}), below = box.top + box.height;
  const wordList = layWords(pen, words.textList, {left: edge * 1.4, top: below + edge * 0.6, width: canvas.width - edge * 2.8, height: canvas.height - below - edge * 1.6}, tool);
  const map = toTexture(canvas, true), sheet = new THREE.Mesh(new THREE.PlaneGeometry(PRINT.wide, PRINT.high), new THREE.MeshStandardMaterial({map, roughness: 0.72, envMapIntensity: 0.9}));
  const board = new THREE.Mesh(new THREE.BoxGeometry(0.03, PRINT.high + 0.012, PRINT.wide + 0.012), new THREE.MeshStandardMaterial({color: "#e9e4d8", roughness: 0.8}));
  let shown = "";
  const write = (second) => {
    const partList = wordList.map((_, k) => share(second, words.momentList[k].from, words.momentList[k].from + PRINT.inkSeconds)), now = `written ${partList.map((part) => part.toFixed(2)).join()}`;
    if (now === shown) {
      return;
    }
    shown = now;
    Object.assign(pen, {globalAlpha: 1, fillStyle: "#fbf8f0", imageSmoothingQuality: "high"});
    pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.drawImage(image, ...cut, box.left, box.top, box.width, box.height);
    wordList.forEach(({text, x, y, size}, k) => {
      Object.assign(pen, {globalAlpha: partList[k], fillStyle: "#1d2a30", font: `600 ${size}px "${FONT}"`});
      pen.fillText(text, x, y);
    });
    map.needsUpdate = true;
  };
  write(-1);
  sheet.rotation.y = Math.PI / 2;
  sheet.position.set(WALL_X + 0.035, PRINT.y, 0);
  board.position.set(WALL_X + 0.018, PRINT.y, 0);
  [sheet, board].forEach((one) => { one.castShadow = one.receiveShadow = true; });
  scene.add(sheet, board);

  return {
    sheet,
    write,
    part: {top: cut[1] / image.naturalHeight, bottom: (cut[1] + cut[3]) / image.naturalHeight, left: cut[0] / image.naturalWidth, right: (cut[0] + cut[2]) / image.naturalWidth},
    wordList: wordList.map((word) => ({...word, left: (word.x / canvas.width - 0.5) * PRINT.wide, base: (0.5 - word.y / canvas.height) * PRINT.high, roomWidth: word.width / canvas.width * PRINT.wide})),
  };
}

// ---------- the motorcycle and the helmet ----------
// Where a thing lies: its middle over the floor so that its lowest point touches it, and its turn.
function layDown(one, {x, z, turn}) {
  one.rotation.set(...toRadians(turn));
  one.position.set(0, 0, 0);
  one.updateMatrixWorld(true);
  const low = new THREE.Box3().setFromObject(one, true).min.y;

  return {spot: new THREE.Vector3(x, 0.002 - low, z), turn: one.quaternion.clone()};
}

// A part in the fall: it tips over with the whole motorcycle, comes loose, hits the floor, bounces twice and rocks until it lies.
function setFalling(one, home, lying, k, second) {
  const tilt = FALL.tilt * ease(share(second, 0, FALL.tiltSeconds)), loose = FALL.release + 0.12 * noise(k + 3), seconds = FALL.seconds + 0.3 * noise(k + 11), part = share(second, loose, loose + seconds), after = Math.max(0, second - loose - seconds);
  turned.setFromAxisAngle(UP, -tilt);
  place.copy(home).applyQuaternion(turned);
  const across = 1 - (1 - part) ** 1.7, y = mix(place.y, lying.spot.y, part * part) + FALL.hop * noise(k + 23) * 4 * part * (1 - part), hit = after / FALL.bounce;
  const bounce = hit < 1 ? FALL.high * Math.sin(Math.PI * hit) : hit < 2 ? 0.25 * FALL.high * Math.sin(Math.PI * (hit - 1)) : 0;
  one.position.set(mix(place.x, lying.spot.x, across), y + bounce * (0.4 + noise(k + 31)), mix(place.z, lying.spot.z, across));
  one.quaternion.copy(turned).slerp(lying.turn, ease(part));
  if (after > 0) {
    turned.setFromAxisAngle(UP, 0.05 * Math.exp(-3.2 * after) * Math.sin(13 * after));
    one.quaternion.premultiply(turned);
  }
}

// A part that is taken away (`part` 0 to 1) or brought (1 to 0): lifted off its place, then away to the side.
function setAside(one, home, part, k) {
  const side = home.z >= 0 ? 1 : -1, lift = ease(share(part, 0, 0.35)), away = share(part, 0.2, 1) ** 1.8;
  one.position.set(home.x + 0.35 * lift, home.y + 0.22 * lift + SIDE.up * away * (0.4 + noise(k + 5)), home.z + side * SIDE.far * away);
  one.quaternion.setFromAxisAngle(UP, 0.25 * away * (noise(k + 9) - 0.5) * 2);
  one.visible = part < 1;
}

// The floor where a truck's tyre went: dark tread marks, seen as far as the truck has come.
function buildTrack() {
  const canvas = makeCanvas(256, 2048), pen = canvas.getContext("2d");
  for (let k = 0; k < 64; k += 1) {
    [[20, 1], [84, -1], [140, 1], [200, -1]].forEach(([x, lean]) => {
      pen.fillStyle = `rgba(28,28,30,${0.16 + 0.2 * noise(k * 4 + x)})`;
      pen.beginPath();
      pen.moveTo(x, k * 32 + 10 * lean);
      pen.lineTo(x + 40, k * 32 - 10 * lean);
      pen.lineTo(x + 40, k * 32 + 12 - 10 * lean);
      pen.lineTo(x, k * 32 + 12 + 10 * lean);
      pen.fill();
    });
  }
  const map = toTexture(canvas, true), track = new THREE.Mesh(new THREE.PlaneGeometry(0.3, 9), new THREE.MeshStandardMaterial({map, transparent: true, roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -2}));
  track.rotation.x = -Math.PI / 2;
  track.receiveShadow = true;

  return track;
}

// print: {src, faceList, words} or null; plan: what `workshop_plan.mjs` gives, or {viewList} alone for a motorcycle that only stands there; look: how it is
// painted at the start; tool: the name a refusal says.
export async function openWorkshop({canvas, width, height, tool, print = null, plan, look = "ridden", isQuick = false}) {
  document.fonts.add(await new FontFace(FONT, `url(${FONT_FILE})`, {weight: "400 900"}).load());
  const {crashAt = Infinity, crushAt = Infinity, stripDict = {}, buildDict = {}, isBare = false, viewList} = plan;
  const renderer = openRenderer(canvas, width, height), gatherer = makeGatherer(renderer, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(26, width / height, 0.1, 60);
  let seed = 1;
  const random = () => noise(seed += 1.37);
  scene.background = new THREE.Color("#d9d6ce");
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.03).texture;
  scene.environmentIntensity = 0.3;
  await buildRoom(scene);
  const setLight = lightWorkshop(scene), sheet = print ? await hangPrint(scene, {...print, tool}) : null;

  // 1. the motorcycle as it stands at the start, the new parts when they come, and the helmet in its two shapes
  const first = buildMotorcycle(random, LOOK_DICT[look]), firstList = Object.entries(first.partDict), newList = Object.keys(buildDict).length ? Object.entries(buildMotorcycle(random, LOOK_DICT.anew).partDict).filter(([name]) => name !== "engine") : [];
  const helmet = buildHelmet(first.material, false), flat = buildHelmet(first.material, true), hasHelmet = !Object.keys(stripDict).length && !isBare;
  scene.add(...firstList.map(([, one]) => one), ...newList.map(([, one]) => one), helmet, flat);
  const lyingDict = crashAt < Infinity ? Object.fromEntries(firstList.map(([name, one]) => [name, layDown(one, LYING[name])])) : {}, fallen = layDown(helmet, HELMET.fallen), crushed = layDown(flat, HELMET.crushed), helmetHome = new THREE.Vector3(...HELMET.home);

  // 2. the block the engine stands on while the rest is off it, and the truck, of which only the shadow and the tyre's track are seen
  const block = new THREE.Mesh(new THREE.BoxGeometry(0.17, 0.243, 0.46), await loadSurface("weathered_brown_planks", [0.5, 0.5], {roughness: 0.8}));
  block.position.set(0, 0.1215, -0.03);
  block.visible = Object.keys(stripDict).length > 0 || isBare;
  const truck = new THREE.Mesh(new THREE.BoxGeometry(2.4, 1.7, TRUCK.long), new THREE.MeshBasicMaterial({colorWrite: false, depthWrite: false})), track = buildTrack(), trackMap = track.material.map;
  [block, truck].forEach((one) => { one.castShadow = true; });
  track.position.set(HELMET.crushed.x, 0.003, 0);
  trackMap.wrapT = THREE.RepeatWrapping;
  scene.add(block, truck, track);

  const setThings = (second) => {
    firstList.forEach(([name, one], k) => {
      const {home} = one.userData, off = stripDict[name];
      one.position.copy(home);
      one.quaternion.identity();
      one.visible = name === "engine" || !isBare;
      if (second > crashAt) {
        setFalling(one, home, lyingDict[name], k, second - crashAt);
      } else if (off && second > off.from) {
        setAside(one, home, share(second, off.from, off.from + off.seconds), k);
      }
    });
    newList.forEach(([name, one], k) => {
      const {from, seconds} = buildDict[name];
      setAside(one, one.userData.home, 1 - share(second, from, from + seconds), k);
    });
    const isCrushed = second >= crushAt + CRUSH_SECONDS / 2, pass = share(second, crushAt, crushAt + CRUSH_SECONDS);
    helmet.visible = hasHelmet && !isCrushed;
    flat.visible = hasHelmet && isCrushed;
    helmet.position.copy(helmetHome);
    helmet.quaternion.identity();
    if (second > crashAt) {
      setFalling(helmet, helmetHome, fallen, 40, second - crashAt);
    }
    flat.position.copy(crushed.spot);
    flat.quaternion.copy(crushed.turn);
    truck.visible = pass > 0 && pass < 1;
    truck.position.set(HELMET.crushed.x + 0.2, 1.75, mix(TRUCK.far, -TRUCK.far, pass));
    track.visible = pass > 0;
    track.scale.y = Math.max(0.001, pass);
    track.position.z = 4.5 * (1 - pass);
    trackMap.repeat.y = Math.max(0.001, pass);
  };

  const findView = (second) => viewList.slice(1).reduce((now, view) => {
    const part = ease(share(second, view.from, view.from + view.seconds));
    return {eye: now.eye.map((value, k) => mix(value, view.eye[k], part)), look: now.look.map((value, k) => mix(value, view.look[k], part))};
  }, viewList[0]);
  const setCamera = (second) => {
    const {eye, look: middle} = findView(second), since = Math.min(...[crashAt + FALL.release + FALL.seconds, crushAt + CRUSH_SECONDS / 2].map((at) => (second >= at ? second - at : Infinity)));
    const shake = since < 1 ? 0.03 * Math.exp(-6 * since) * Math.sin(since * 60) : 0;       // the floor trembles as something heavy hits it
    camera.position.set(eye[0], eye[1] + shake, eye[2] + 0.06 * (smoothNoise(second * 0.25) - 0.5));
    camera.lookAt(...middle);
    camera.updateMatrixWorld();
  };
  const toScreen = (spot) => {
    spot.project(camera);
    return {x: (spot.x + 1) / 2 * width, y: (1 - spot.y) / 2 * height};
  };
  const setStill = (second) => {
    camera.clearViewOffset();
    setThings(second);
    setCamera(second);
  };
  // The box of these things in the picture: {left, right, top, bottom}.
  const findBox = (list) => {
    const cornerList = list.flatMap((one) => {
      const {min, max} = new THREE.Box3().setFromObject(one, true);
      return [min.x, max.x].flatMap((x) => [min.y, max.y].flatMap((y) => [min.z, max.z].map((z) => toScreen(new THREE.Vector3(x, y, z)))));
    });
    return {left: Math.min(...cornerList.map(({x}) => x)), right: Math.max(...cornerList.map(({x}) => x)), top: Math.min(...cornerList.map(({y}) => y)), bottom: Math.max(...cornerList.map(({y}) => y))};
  };

  return {
    // The written lines on the print where they stand, and the part of the photo on it: {rowList: [{text, x, y, width, size}], photo}.
    placePage(_, second = 0) {
      setStill(second);
      sheet.sheet.updateWorldMatrix(true, false);
      const find = (x, y) => toScreen(sheet.sheet.localToWorld(new THREE.Vector3(x, y, 0))), rowList = [];
      for (let row = 0; sheet.wordList.some((word) => word.row === row); row += 1) {
        const rowWords = sheet.wordList.filter((word) => word.row === row), last = rowWords.at(-1), from = find(rowWords[0].left, rowWords[0].base), to = find(last.left + last.roomWidth, last.base);
        rowList.push({text: rowWords.map((word) => word.text).join(" "), x: from.x, y: from.y, width: to.x - from.x, size: last.size * (to.x - from.x) / (last.x + last.width - rowWords[0].x)});
      }

      return {rowList, photo: sheet.part};
    },
    // What a viewer sees at a second: {standing: parts in their place, lying: parts on the floor, isNew, helmet: "seat", "floor", "crushed" or "none", box}.
    readWorkshop(second) {
      setStill(second);
      const isHome = ([, one]) => one.visible && one.position.distanceTo(one.userData.home) < 0.001, isDown = second > crashAt + 2;
      const shownList = [...firstList, ...newList].filter(([, one]) => one.visible).map(([, one]) => one);
      return {
        standing: [...firstList, ...newList].filter(isHome).map(([name]) => name),
        lying: isDown ? firstList.filter(([name, one]) => one.position.distanceTo(lyingDict[name].spot) < 0.03).map(([name]) => name) : [],
        isNew: newList.some(isHome) || look === "anew",
        helmet: flat.visible ? "crushed" : helmet.visible ? (isDown ? "floor" : "seat") : "none",
        box: findBox(shownList),
        helmetBox: hasHelmet ? findBox([flat.visible ? flat : helmet]) : null,
      };
    },
    draw(second) {
      const count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;
      sheet?.write(second);
      gatherer.start();
      for (let k = 0; k < count; k += 1) {
        const at = second + (k / count - 0.5) * SHUTTER;
        setThings(at);
        setCamera(at);
        setLight(k, count);
        camera.setViewOffset(width, height, noise(k * 3.1) - 0.5, noise(k * 5.7) - 0.5, width, height);      // edges as soft as a film's
        gatherer.add(scene, camera, 1 / count);
      }
      gatherer.show(clamp(second, 0, 1e6));
    },
  };
}
