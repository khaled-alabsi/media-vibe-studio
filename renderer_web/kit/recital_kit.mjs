// A small-town recital room in the morning sun (`recital_opening`, `recital_seats`, `recital_quote`, `recital_farewell`): a printed programme with somebody's
// photo on an upright piano, rows of chairs with the guests' hats, bags and coats, and the two seats of one couple, marked by a brown hat and a red handbag.
// All places are in metres, as `recital_pieces.mjs` says.
import * as THREE from "three";
import {HDRLoader} from "three/addons/loaders/HDRLoader.js";
import {clamp, ease, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, share, toTexture} from "./daylight_room.mjs";
import {buildHandbag, buildHat, buildPiano, buildRoom, buildStool, layGuestThings, listRowPlaces, ROOM, SEAT_HIGH, setChairs} from "./recital_pieces.mjs";

export {clamp, ease, share};
const FONT = "Recital Print", FONT_FILE = "../../assets/fonts/LibreCaslonText.ttf", SHUTTER_SECONDS = 1 / 50;
const SHEET = {wide: 0.4, rim: 0.016, detail: 3400}, CAPITAL = 0.7;                                // pixels of the print for one metre; a capital is 0.7 of its size
const PAIR_FRONT = [1.44, 0.8], LAST_ROW = ROOM.back + ROOM.long - 0.75, STOOL = {sat: [0, 0.52], pushed: [-0.2, 1.12]};

// Where the camera can stand. "face" and "sheet" are worked out from the programme.
const VIEW_DICT = {
  piano: {angle: 52, from: [1.45, 2.45, 5.75], to: [0.72, 0.8, 1.6]},                               // over the couple's two chairs to the piano
  room: {angle: 48, from: [2.2, 2.5, 7.9], to: [0.3, 1.0, 1.2]},
  seen: {angle: 58, from: [0.1, 1.62, -0.72], to: [0.5, 0.72, 3.9]},                               // what the pianist sees: the piano's lid, the stool, the guests
  front: {angle: 50, from: [0.55, 1.5, 0.9], to: [1.0, 0.55, 3.5]},
  back: {angle: 42, from: [0.05, 1.5, 5.3], to: [0.03, 0.72, 8.7]},
};

// The camera's way through the views at one moment, from its steps [{view, start, seconds}] in time order; it stands at `first` before the first of them.
export function findWay(first, stepList, moment) {
  const reached = stepList.filter(({start}) => start <= moment), step = reached.at(-1);

  return step ? [reached.at(-2)?.view ?? first, step.view, ease(share(moment, step.start, step.start + step.seconds))] : [first, first, 0];
}

// ---------- the programme on the piano ----------
export const loadPrint = async () => document.fonts.add(await new FontFace(FONT, `url(${FONT_FILE})`, {weight: "400 700"}).load());
let measuringPen = null;
function measureLine(text) {
  measuringPen ??= makeCanvas(8, 8).getContext("2d");
  measuringPen.font = `700 100px "${FONT}"`;

  return measuringPen.measureText(text).width / (100 * CAPITAL);                                  // its width for capitals one metre high
}

// The sheet: the photo in black and white, and under it the lines [{id, text, high}], `high` the wished height of a capital in metres.
async function standProgramme(scene, {deskAt, lean}, {src, faceList = [], photoTall}, lineList) {
  const {wide, rim, detail} = SHEET, room = wide - 2 * rim, gap = 0.55, fitted = lineList.map((line) => ({...line, high: Math.min(line.high, 0.94 * room / measureLine(line.text))}));
  const wordsTall = fitted.reduce((sum, {high}) => sum + high * (1 + gap), 0) + (fitted.length ? 0.028 : 0.05), tall = photoTall + 2 * rim + wordsTall;
  const group = new THREE.Group(), paper = new THREE.MeshStandardMaterial({color: "#efe9da", roughness: 0.9});
  group.position.set(...deskAt);
  group.rotation.x = lean;
  scene.add(group);
  const card = new THREE.Mesh(new THREE.BoxGeometry(wide, tall, 0.005), paper);
  card.position.y = tall / 2;
  card.castShadow = true;
  group.add(card);

  // 1. The photo keeps its own tones: no light of the room falls on the print.
  const print = makeCanvas(Math.round(wide * detail), Math.round(tall * detail)), pen = print.getContext("2d"), image = await loadImage(src), box = {width: room * detail, height: photoTall * detail};
  pen.fillStyle = "#f7f3e8";
  pen.fillRect(0, 0, print.width, print.height);
  pen.filter = "grayscale(1) contrast(1.03)";
  pen.imageSmoothingQuality = "high";
  const cut = placePhoto({image, faceList, src}, box, {leastPixels: 0.4, place: "on the programme"}), [left, top, cutWide, cutHigh] = cut;
  pen.drawImage(image, ...cut, rim * detail, rim * detail, box.width, box.height);
  pen.filter = "none";
  const face = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), new THREE.MeshBasicMaterial({map: toTexture(print, true)}));
  face.position.set(0, tall / 2, 0.003);
  group.add(face);

  // 2. The words, on a sheet of their own, letter by letter.
  const words = makeCanvas(print.width, print.height), wordPen = words.getContext("2d"), ink = toTexture(words, true);
  const slip = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), new THREE.MeshBasicMaterial({map: ink, transparent: true, depthWrite: false}));
  slip.position.set(0, tall / 2, 0.0035);
  group.add(slip);
  let foot = tall - 2 * rim - photoTall - 0.012;
  const placedList = fitted.map((line) => {
    foot -= line.high * (1 + gap / 2);
    const half = line.high * measureLine(line.text) / 2, placed = {...line, foot, left: -half, right: half};
    foot -= line.high * gap / 2;

    return placed;
  });
  let paintedAs = null;
  function paintWords(shown) {
    const state = JSON.stringify(placedList.map(({id}) => shown[id] ?? 0));
    if (state === paintedAs) {
      return;
    }
    paintedAs = state;
    wordPen.clearRect(0, 0, words.width, words.height);
    placedList.forEach(({id, text, high, foot: base, left: start}) => {
      const size = high / CAPITAL * detail, count = (shown[id] ?? 0) * text.length;
      Object.assign(wordPen, {font: `700 ${size}px "${FONT}"`, fillStyle: "#1c1a18"});
      [...text].forEach((letter, k) => {
        wordPen.globalAlpha = clamp(count - k);
        wordPen.fillText(letter, (start + wide / 2) * detail + wordPen.measureText(text.slice(0, k)).width, (tall - base) * detail);
      });
    });
    wordPen.globalAlpha = 1;
    ink.needsUpdate = true;
  }
  group.updateMatrixWorld(true);

  // 3. Where things stand in the room.
  const toWorld = (x, y) => group.localToWorld(new THREE.Vector3(x, y, 0.0035)), toBox = (x0, y0, x1, y1) => [toWorld(x0, y0), toWorld(x1, y0), toWorld(x0, y1), toWorld(x1, y1)];
  const photoTop = tall - rim, onPrint = (u, v) => [(-0.5 + (u * image.naturalWidth - left) / cutWide) * room, photoTop - (v * image.naturalHeight - top) / cutHigh * photoTall];

  return {
    paintWords, toWorld, tall, normal: new THREE.Vector3(0, 0, 1).transformDirection(group.matrixWorld), photo: {wide: room, tall: photoTall, y: photoTop - photoTall / 2},
    boxDict: Object.fromEntries(placedList.map(({id, left: x0, right: x1, foot: y, high}) => [id, toBox(x0, y + high, x1, y)])),
    faceList: faceList.map(({x, y, w, h}) => { const [x0, y0] = onPrint(x, y), [x1, y1] = onPrint(x + w, y + h); return {cornerList: toBox(x0, y0, x1, y1), wide: x1 - x0, tall: y0 - y1, x: (x0 + x1) / 2, y: (y0 + y1) / 2}; }),
  };
}

// ---------- the room ----------
// Builds the room and gives {draw(time, findState), idList, findBox(id), listFaceBoxes}.
//   photo {src, faceList, photoTall}: the programme on the piano, or null for none; lineList: the words printed under the photo.
// `findState(moment)` gives {way: [view, view, 0..1], drift: 0..1, away: 0..1, stood: 0..1, shown: {id: 0..1}}: at `away` 1 the couple's hat and bag lie on
// two chairs at the back wall and other guests' coats on their front seats; at `stood` 1 the pianist's stool is pushed back.
export async function openRecital({canvas, width, height, isQuick, photo = null, lineList = []}) {
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(46, width / height, 0.05, 200);
  const sky = await new HDRLoader().setDataType(THREE.FloatType).loadAsync("../../assets/book/reading-room.hdr");
  sky.mapping = THREE.EquirectangularReflectionMapping;
  Object.assign(scene, {environment: new THREE.PMREMGenerator(renderer).fromEquirectangular(sky).texture, environmentIntensity: 0.62, background: new THREE.Color("#eef4fb")});
  const [, desk] = await Promise.all([buildRoom(scene), buildPiano(scene), loadPrint()]), stool = buildStool(scene, STOOL.sat);
  const programme = photo ? await standProgramme(scene, desk, photo, lineList) : null;

  // 1. The chairs. The couple's things and the coats that take their seats are two groups, of which one frame shows the first, the second, or both while
  //    one passes into the other.
  const rowList = listRowPlaces(), frontPair = PAIR_FRONT.map((x) => rowList.find((one) => one.row === 0 && Math.abs(one.x - x) < 0.1));
  const backPair = [{x: 0.36, z: LAST_ROW, turn: 0.06}, {x: -0.3, z: LAST_ROW + 0.03, turn: -0.05}];
  await setChairs(scene, [...rowList, ...backPair]);
  layGuestThings(scene, rowList.filter((one) => !frontPair.includes(one)));
  const layCouple = (parent, [hatSeat, bagSeat]) => {
    [[buildHat(), hatSeat, SEAT_HIGH + 0.004, 0.5], [buildHandbag(), bagSeat, SEAT_HIGH, -0.35]].forEach(([thing, {x, z}, y, turn]) => {
      thing.position.set(x, y, z);
      thing.rotation.y = turn;
      parent.add(thing);
    });
  };
  const inFront = new THREE.Group(), atTheBack = new THREE.Group();
  layCouple(inFront, frontPair);
  layCouple(atTheBack, backPair);
  layGuestThings(atTheBack, frontPair);
  scene.add(inFront, atTheBack);

  // 2. The light: the sun through the left windows, and what the pale walls throw back.
  const sun = new THREE.DirectionalLight("#fff0d6", 8.5), glow = new THREE.DirectionalLight("#fff6e8", 1.5);
  Object.assign(sun.shadow.camera, {left: -8, right: 8, top: 8, bottom: -8, near: 1, far: 40});
  sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow, {bias: -0.0003, normalBias: 0.01});
  sun.castShadow = true;
  sun.target.position.set(0, 0, 4);
  glow.position.set(-3, 4, -6);
  glow.target.position.set(0, 1, 8);
  scene.add(sun, sun.target, glow, glow.target, new THREE.HemisphereLight("#fdf8ee", "#d9c3a0", 0.75));

  // 3. The views. "face" is close on the face and keeps it whole, "sheet" shows the whole programme.
  const wideOf = width / height, highAt = (angle, away) => 2 * Math.tan(angle / 2 * Math.PI / 180) * away;
  const viewDict = Object.fromEntries(Object.entries(VIEW_DICT).map(([name, {angle, from, to}]) => {
    const aim = new THREE.Vector3(...to), back = new THREE.Vector3(...from).sub(aim), away = back.length();
    return [name, {angle, aim, back: back.normalize(), away}];
  }));
  if (programme) {
    const angle = 34, unit = highAt(angle, 1), {photo: print, faceList: [face], normal: back} = programme;
    const cover = Math.min(print.wide / (unit * wideOf), print.tall / unit), faceRoom = face ? Math.max(face.wide * 1.45 / (unit * wideOf), face.tall * 1.75 / unit) : 0;
    const away = faceRoom > 1.12 * cover ? Math.min(faceRoom, 1.35 * cover) : 0.99 * cover, halfHigh = unit * away / 2, halfWide = halfHigh * wideOf;
    const holdIn = (at, middle, size, half) => (size > 2 * half ? clamp(at, middle - size / 2 + half, middle + size / 2 - half) : middle);
    viewDict.face = {angle, back, away, aim: programme.toWorld(holdIn(face ? face.x : 0, 0, print.wide, halfWide), holdIn(face ? face.y - 0.06 * halfHigh : print.y, print.y, print.tall, halfHigh))};
    const sheetAway = SHEET.wide / 0.82 / (unit * wideOf);
    viewDict.sheet = {angle, back, away: sheetAway, aim: programme.toWorld(0, programme.tall - 0.44 * unit * sheetAway)};              // the sheet's top edge stands a little under the frame's
  }
  function placeCamera({way: [first, second, part], drift = 0}) {
    const a = viewDict[first], b = viewDict[second], away = a.away * (b.away / a.away) ** part, along = Math.abs(b.away - a.away) > 0.01 ? (away - a.away) / (b.away - a.away) : part;
    const aim = a.aim.clone().lerp(b.aim, along), back = a.back.clone().lerp(b.back, part).normalize();
    camera.fov = mix(a.angle, b.angle, part);
    camera.position.copy(aim).addScaledVector(back, away * (1 - 0.03 * drift));
    camera.lookAt(aim);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
  }
  const findCorners = (cornerList) => {
    const placeList = cornerList.map((corner) => corner.clone().project(camera)), xList = placeList.map(({x}) => (x + 1) / 2 * width), yList = placeList.map(({y}) => (1 - y) / 2 * height);
    return {left: Math.min(...xList), right: Math.max(...xList), top: Math.min(...yList), bottom: Math.max(...yList)};
  };

  // 4. One frame: the mean of several pictures, so shadows, edges and the camera's way are soft.
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? 4 : 12;
  function draw(time, findState) {
    const now = findState(time), {away = 0, stood = 0} = now;
    programme?.paintWords(now.shown ?? {});
    stool.position.set(mix(STOOL.sat[0], STOOL.pushed[0], stood), 0, mix(STOOL.sat[1], STOOL.pushed[1], stood));
    stool.rotation.y = 0.7 * stood;
    gatherer.start();
    for (let k = 0; k < count; k += 1) {
      placeCamera(findState(time + ((k + 0.5) / count - 0.5) * SHUTTER_SECONDS));
      sun.position.set(-11 + 0.35 * (noise(k) - 0.5), 9.2, 7.5 + 0.35 * (noise(k + 9) - 0.5));
      camera.setViewOffset(width, height, noise(k) - 0.5, noise(k + 0.5) - 0.5, width, height);
      [[1 - away, false], [away, true]].filter(([part]) => part > 0).forEach(([part, isAway]) => {
        inFront.visible = !isAway;
        atTheBack.visible = isAway;
        gatherer.add(scene, camera, part / count);
      });
    }
    gatherer.show(time);
    camera.clearViewOffset();
    placeCamera(now);
  }

  return {draw, idList: Object.keys(programme?.boxDict ?? {}), findBox: (id) => findCorners(programme.boxDict[id]), listFaceBoxes: () => (programme?.faceList ?? []).map(({cornerList}) => findCorners(cornerList)),
          findCouple: () => { const [hatSeat, bagSeat] = atTheBack.visible ? backPair : frontPair; return findCorners([hatSeat, bagSeat].map(({x, z}) => new THREE.Vector3(x, 0.5, z))); }};
}
