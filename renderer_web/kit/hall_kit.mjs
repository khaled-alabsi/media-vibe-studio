// A concert hall of white marble in the sun (`hall_doors`, `hall_quote`, `hall_farewell`): its tall doors, chained shut or open, somebody's framed picture on a
// wooden stand, rows of chairs under the open sky, and words cut into the stone. All places are in metres from the middle of the doorway at the wall's face;
// y goes up, and z goes out of the hall towards the lawn.
import * as THREE from "three";
import {HDRLoader} from "three/addons/loaders/HDRLoader.js";
import {addChain, addColumn, box, buildInside, buildLawn, DOOR, hangDoor, loadSurface, STEP} from "./hall_pieces.mjs";
import {clamp, ease, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, share, toTexture} from "./daylight_room.mjs";

export {clamp, ease, mix, share};
const SKY = "../../assets/downloaded/highway/skies/kloofendal_48d_partly_cloudy_puresky.hdr", FONT = "Hall Capitals", FONT_FILE = "../../assets/fonts/Cinzel.ttf";
const SHUTTER_SECONDS = 1 / 50, CUT_DETAIL = 620;                              // pixels of the carved words' sheet for one metre
export const LETTER_SECONDS = 0.05;

// Where the picture stands, where the camera goes from the face, and where it goes after that. `print` is the width of the framed print.
const PLACE_DICT = {
  outside: {stand: {at: [-1.42, 0, 1.9], wide: 1.9, turn: 0.07}, angle: 34, first: {from: [1.5, 6.4, 31], to: [-0.5, 4.5, 2]}, second: {from: [-0.6, 1.9, 12], to: [-1.08, 1.9, 0]}},
  wall: {stand: {at: [-3.05, 0, 1.25], wide: 1.16, turn: 0.05}, angle: 32, first: {from: [-2.62, 2.2, 9.1], to: [-2.72, 2.12, 0]}, second: null},
  stage: {stand: {at: [0, 1.0, -17.2], wide: 3.0, turn: 0}, angle: 34, first: {from: [0, 2.3, 13.6], to: [0, 2.75, 0]}, second: null},
};
const SUN_DICT = {outside: {from: [-16, 34, 62], to: [0, 0, 20], half: 34, power: 3.3}, wall: {from: [-9, 11, 13], to: [-2, 1, 0], half: 9, power: 3.4}, stage: {from: [-6, 12, 15], to: [0, 1, 0], half: 11, power: 3.2}};

// The print in its oak frame on the stand, leaning back a little; under the photo its margin can hold printed words, as a concert poster does.
async function standPicture(scene, oak, {src, faceList = [], margin = null}, {at, wide, turn}) {
  const strip = margin ? 0.27 * wide : 0, tall = wide * 1.32 + strip, low = 0.62, lean = new THREE.Group(), stand = new THREE.Group(), rim = 0.045 * wide;
  stand.position.set(...at);
  stand.rotation.y = turn;
  scene.add(stand);
  lean.position.set(0, 0, 0.16);
  lean.rotation.x = -0.09;
  stand.add(lean);
  [-1, 1].forEach((side) => { box(lean, oak, [0.055, low + 0.4 * tall, 0.045], [side * wide * 0.36, (low + 0.4 * tall) / 2, -0.05]).rotation.z = side * 0.05; });
  const long = 0.8 * (low + tall), behind = 0.16 - 0.09 * long - 0.12;                                // the rear leg ends behind the picture, at any size
  box(stand, oak, [0.05, long, 0.045], [0, long / 2, behind - Math.sin(0.2) * long / 2]).rotation.x = 0.2;
  box(lean, oak, [wide + 0.2, 0.07, 0.13], [0, low - 0.09, 0.02]);

  // 1. The print: the photo in black and white on white paper.
  const image = await loadImage(src), detail = 1300 / wide, print = makeCanvas(1300, Math.round(tall * detail)), pen = print.getContext("2d");
  const room = {width: (wide - 2 * rim) * detail, height: (tall - 2 * rim - strip) * detail};
  pen.fillStyle = "#f8f5ee";
  pen.fillRect(0, 0, print.width, print.height);
  pen.filter = "grayscale(1) contrast(1.04)";
  pen.imageSmoothingQuality = "high";
  const cut = placePhoto({image, faceList, src}, room, {leastPixels: 0.45, place: "in the frame on the stand"}), [left, top, cutWide, cutHigh] = cut;
  pen.drawImage(image, ...cut, rim * detail, rim * detail, room.width, room.height);
  pen.filter = "none";
  // the photo keeps its own tones: no sun and no lamp may make somebody's skin lighter than the photographer did
  const sheet = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), new THREE.MeshBasicMaterial({map: toTexture(print, true)}));
  const middle = low + tall / 2;
  sheet.position.set(0, middle, 0.03);
  lean.add(sheet);
  [[0, tall / 2 + 0.03, wide + 0.12, 0.06], [0, -tall / 2 - 0.03, wide + 0.12, 0.06], [-wide / 2 - 0.03, 0, 0.06, tall], [wide / 2 + 0.03, 0, 0.06, tall]]
    .forEach(([dx, dy, w, h]) => box(lean, oak, [w, h, 0.09], [dx, middle + dy, 0.045]));

  // 2. The words on its margin, on a sheet of their own, so that they can come in at their word.
  let margins = null;
  if (margin) {
    const words = makeCanvas(1300, Math.round(strip * detail)), wordPen = words.getContext("2d"), high = 0.105 * wide * detail;
    wordPen.font = `700 ${high}px "${FONT}"`;
    const fitted = high * Math.min(1, 0.9 * words.width / wordPen.measureText(margin.toUpperCase()).width);
    Object.assign(wordPen, {font: `700 ${fitted}px "${FONT}"`, textAlign: "center", textBaseline: "alphabetic", fillStyle: "#1d1a17"});
    wordPen.fillText(margin.toUpperCase(), words.width / 2, words.height * 0.5 + 0.35 * fitted);
    const half = wordPen.measureText(margin.toUpperCase()).width / detail / 2, foot = low + rim + strip - (words.height * 0.5 + 0.35 * fitted) / detail;
    const slip = new THREE.Mesh(new THREE.PlaneGeometry(wide, strip), new THREE.MeshBasicMaterial({map: toTexture(words, true), transparent: true, depthWrite: false}));
    slip.position.set(0, low + rim + strip / 2, 0.032);
    lean.add(slip);
    margins = {slip, box: {left: -half, right: half, bottom: foot, top: foot + 0.72 * fitted / detail}};
  }
  stand.updateMatrixWorld(true);
  const toWorld = (x, y) => lean.localToWorld(new THREE.Vector3(x, y, 0.032)), photoMiddle = low + strip + rim + (tall - 2 * rim - strip) / 2;
  const onPrint = (u, v) => [(-0.5 + (u * image.naturalWidth - left) / cutWide) * (wide - 2 * rim), photoMiddle + (0.5 - (v * image.naturalHeight - top) / cutHigh) * (tall - 2 * rim - strip)];
  const toBox = (x0, y0, x1, y1) => [toWorld(x0, y0), toWorld(x1, y0), toWorld(x0, y1), toWorld(x1, y1)];

  return {
    margins: margins && {slip: margins.slip, cornerList: toBox(margins.box.left, margins.box.top, margins.box.right, margins.box.bottom)},
    faceList: faceList.map(({x, y, w, h}) => { const [x0, y0] = onPrint(x, y), [x1, y1] = onPrint(x + w, y + h); return {cornerList: toBox(x0, y0, x1, y1), wide: x1 - x0, tall: y0 - y1, x: (x0 + x1) / 2, y: (y0 + y1) / 2}; }),
    photo: {wide: wide - 2 * rim, tall: tall - 2 * rim - strip, y: photoMiddle}, toWorld, normal: new THREE.Vector3(0, 0, 1).transformDirection(lean.matrixWorld),
    frameBox: toBox(-wide / 2 - 0.06, low + tall + 0.06, wide / 2 + 0.06, low - 0.06),
  };
}

function buildFront(scene, marble, oak, brass, {open, hasPillars}) {
  const {wide, high} = DOOR, wall = 0.5;
  [-1, 1].forEach((side) => {
    box(scene, marble.wall, [9, 7.4, wall], [side * (wide + 0.28 + 4.5), 3.7, -wall / 2]);
    box(scene, marble.plain, [9, 0.4, wall + 0.12], [side * (wide + 0.28 + 4.5), 0.2, -wall / 2 + 0.06]);
    box(scene, marble.plain, [0.28, high + 0.3, wall + 0.22], [side * (wide + 0.14), (high + 0.3) / 2, -wall / 2 + 0.11]);
    if (hasPillars) {
      [3.3, 6.0, 8.7].forEach((x) => {
        addColumn(scene, marble.plain, side * x, 2.0, 7.4, 0.48);
        box(scene, marble.plain, [0.8, 7.4, 0.16], [side * x, 3.7, 0.06]);
      });
    }
  });
  box(scene, marble.plain, [19.6, 0.6, 3.1], [0, 7.7, 1.05]);
  box(scene, marble.wall, [19.4, 0.7, 3.0], [0, 8.35, 1.0]);
  for (let k = -14; k <= 14; k += 1) {
    [-0.1, 0, 0.1].forEach((dx) => box(scene, marble.plain, [0.07, 0.6, 0.06], [k * 0.675 + dx, 8.35, 2.53]));
  }
  [[20.2, 0.16, 3.6, 8.78, 1.1], [20.6, 0.16, 3.9, 8.94, 1.15]].forEach(([w, h, d, y, z]) => box(scene, marble.plain, [w, h, d], [0, y, z]));
  box(scene, marble.wall, [18.6, 1.5, 2.4], [0, 9.77, 0.7]);
  box(scene, marble.plain, [19.0, 0.18, 2.8], [0, 10.6, 0.75]);
  box(scene, marble.wall, [2 * wide + 0.56, 7.4 - high, wall], [0, high + (7.4 - high) / 2, -wall / 2]);
  box(scene, marble.plain, [2 * wide + 0.9, 0.34, wall + 0.34], [0, high + 0.17, -wall / 2 + 0.17]);
  box(scene, marble.plain, [2 * wide + 1.2, 0.12, wall + 0.6], [0, high + 0.4, -wall / 2 + 0.3]);
  [-1, 1].forEach((side) => hangDoor(scene, oak, brass, side, open));
  if (!open) {
    box(scene, new THREE.MeshStandardMaterial({color: "#1c1613", roughness: 1}), [2 * wide, high, 0.02], [0, high / 2, -0.12]);     // no sky through the gap between the leaves
  }
  box(scene, marble.plain, [22, 0.2, 3.6], [0, -0.1, 1.8]);
  for (let k = 0; k < STEP.count; k += 1) {
    box(scene, marble.plain, [22, STEP.high, STEP.deep + 0.02], [0, -STEP.high * (k + 0.5), 3.6 + STEP.deep * (k + 0.5)]);
  }
}

// How wide a line of carved capitals is, for letters one metre high, and the height at which every line fits `room` metres.
let measuringPen = null;
function measureLine(text) {
  measuringPen ??= makeCanvas(8, 8).getContext("2d");
  measuringPen.font = `600 100px "${FONT}"`;

  return measuringPen.measureText(text).width / 70;                                                  // a capital of this font is 0.7 of its size
}
export const loadCapitals = async () => document.fonts.add(await new FontFace(FONT, `url(${FONT_FILE})`, {weight: "400 900"}).load());
export const fitHigh = (textList, high, room) => Math.min(high, ...textList.map((text) => room / measureLine(text.toUpperCase())));
export const findCarveSeconds = (text) => clamp(LETTER_SECONDS * text.length + 0.3, 0.7, 1.6);

// Builds the hall and gives {draw(time, findState), boxDict, findBox(id), listFaceBoxes, frameTop}.
//   place: "outside" (the picture before the chained doors, chairs on the lawn), "wall" (the picture under the bare stone) or "stage" (the picture on the
//   stage inside, the doors open); photo {src, faceList, margin?}; lineList [{id, text, x, y, high}] cut into the wall, `y` the foot of the letters.
// `findState(moment)` gives {near, way, drift, shown: {id: 0..1}}: near 1 is close on the face, way 1 is the place's second view.
export async function openHall({canvas, width, height, isQuick, place, photo, lineList = []}) {
  const {stand, angle, first, second} = PLACE_DICT[place], sunPlan = SUN_DICT[place], isStage = place === "stage";
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(angle, width / height, 0.05, 600);
  const [sky, wallStone, plainStone, oak] = await Promise.all([
    new HDRLoader().setDataType(THREE.FloatType).loadAsync(SKY), loadSurface("marble", 3.4, {filter: "saturate(0.22) brightness(1.32) contrast(0.92)"}), loadSurface("marble", 4.6, {filter: "saturate(0.22) brightness(1.32) contrast(0.92)"}),
    loadSurface("oak", 1.7, {filter: "sepia(0.35) hue-rotate(-10deg) saturate(1.45) brightness(0.68) contrast(1.6)", isWood: true, envMapIntensity: 0.55, normalScale: new THREE.Vector2(1.8, 1.8)}), loadCapitals()]);
  sky.mapping = THREE.EquirectangularReflectionMapping;
  Object.assign(scene, {environment: new THREE.PMREMGenerator(renderer).fromEquirectangular(sky).texture, background: sky, environmentIntensity: 0.75, backgroundIntensity: 1.7});
  const brass = new THREE.MeshStandardMaterial({color: "#c9a45a", roughness: 0.32, metalness: 0.9}), iron = new THREE.MeshStandardMaterial({color: "#5a5e63", roughness: 0.45, metalness: 0.8});

  // 1. The hall and what stands before it or in it.
  buildFront(scene, {wall: wallStone, plain: plainStone}, oak, brass, {open: isStage ? 1 : 0, hasPillars: place !== "wall"});
  if (isStage) {
    buildInside(scene);
  } else {
    addChain(scene, iron, brass);
  }
  if (place === "outside") {
    buildLawn(scene, brass, iron);
  } else {
    box(scene, plainStone, [40, 0.1, 30], [0, -STEP.high * STEP.count - 0.05, 21]);
  }
  const picture = await standPicture(scene, oak, photo, stand);

  // 2. The words in the stone, cut letter by letter: the shaded side of the cut, and its lower edge in the sun.
  const lineDict = Object.fromEntries(lineList.map((one) => { const text = one.text.toUpperCase(), wide = one.high * measureLine(text); return [one.id, {...one, text, left: one.x - wide / 2, right: one.x + wide / 2}]; }));
  const sheetBox = lineList.length ? {left: Math.min(...Object.values(lineDict).map((one) => one.left)) - 0.1, right: Math.max(...Object.values(lineDict).map((one) => one.right)) + 0.1,
    bottom: Math.min(...lineList.map((one) => one.y)) - 0.12, top: Math.max(...lineList.map((one) => one.y + one.high)) + 0.12} : null;
  let paintWords = () => {};
  if (sheetBox) {
    const wide = sheetBox.right - sheetBox.left, tall = sheetBox.top - sheetBox.bottom, sheet = makeCanvas(Math.round(wide * CUT_DETAIL), Math.round(tall * CUT_DETAIL)), pen = sheet.getContext("2d"), texture = toTexture(sheet, true);
    const stone = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), new THREE.MeshStandardMaterial({map: texture, transparent: true, roughness: 0.95, depthWrite: false}));
    stone.position.set((sheetBox.left + sheetBox.right) / 2, (sheetBox.top + sheetBox.bottom) / 2, 0.004);
    stone.receiveShadow = true;
    scene.add(stone);
    let paintedAs = "";
    paintWords = (shown) => {
      const state = JSON.stringify(lineList.map(({id}) => shown[id] ?? 0));
      if (state === paintedAs) {
        return;
      }
      paintedAs = state;
      pen.clearRect(0, 0, sheet.width, sheet.height);
      Object.values(lineDict).forEach(({id, text, left, y, high}) => {
        const size = high / 0.7 * CUT_DETAIL, foot = (sheetBox.top - y) * CUT_DETAIL, depth = Math.max(1.5, 0.028 * size), count = (shown[id] ?? 0) * text.length;
        pen.font = `600 ${size}px "${FONT}"`;
        [...text].forEach((letter, k) => {
          const part = clamp(count - k), at = (left - sheetBox.left) * CUT_DETAIL + pen.measureText(text.slice(0, k)).width;
          if (part <= 0 || letter === " ") {
            return;
          }
          pen.globalAlpha = part;
          [[depth, depth, "#fffdf6"], [-0.35 * depth, -0.35 * depth, "#3b322b"], [0, 0, "#6d6157"]].forEach(([dx, dy, colour]) => {
            pen.fillStyle = colour;
            pen.fillText(letter, at + dx, foot + dy);
          });
          pen.globalAlpha = 1;
        });
      });
      texture.needsUpdate = true;
    };
  }

  // 3. The light: the sun outside, and a lamp on the picture in the hall.
  const sun = new THREE.DirectionalLight("#fff1da", sunPlan.power);
  Object.assign(sun.shadow.camera, {left: -sunPlan.half, right: sunPlan.half, top: sunPlan.half, bottom: -sunPlan.half, near: 1, far: 140});
  sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow, {bias: -0.0003, normalBias: 0.02});
  sun.castShadow = true;
  sun.target.position.set(...sunPlan.to);
  scene.add(sun, sun.target);

  // 4. The camera's way: close on the face, the first view, the second one. A place goes in a straight line through the frame, so no way cuts a face off.
  const highAt = (away) => 2 * Math.tan(angle / 2 * Math.PI / 180) * away, wideOf = width / height, face = picture.faceList[0], {photo: print} = picture;
  const cover = Math.min(print.wide / (highAt(1) * wideOf), print.tall / highAt(1)), faceRoom = face ? Math.max(face.wide * 1.45 / (highAt(1) * wideOf), face.tall * 1.75 / highAt(1)) : 0;
  const nearAway = faceRoom > 1.12 * cover ? Math.min(faceRoom, 1.35 * cover) : 0.99 * cover, halfHigh = highAt(nearAway) / 2, halfWide = halfHigh * wideOf;
  const holdIn = (at, middle, size, half) => (size > 2 * half ? clamp(at, middle - size / 2 + half, middle + size / 2 - half) : middle);
  const nearAim = picture.toWorld(holdIn(face ? face.x : 0, 0, print.wide, halfWide), holdIn(face ? face.y - 0.06 * halfHigh : print.y, print.y, print.tall, halfHigh));
  const toView = ({from, to}) => { const aim = new THREE.Vector3(...to), back = new THREE.Vector3(...from).sub(aim), away = back.length(); return {aim, back: back.normalize(), away}; };
  const nearView = {aim: nearAim, back: picture.normal, away: nearAway}, firstView = toView(first), secondView = second ? toView(second) : firstView;
  const between = (a, b, part) => {
    const away = a.away * (b.away / a.away) ** part, share01 = Math.abs(b.away - a.away) > 0.01 ? (away - a.away) / (b.away - a.away) : part;
    return {aim: a.aim.clone().lerp(b.aim, share01), back: a.back.clone().lerp(b.back, part).normalize(), away};
  };
  function placeCamera({near = 0, way = 0, drift = 0}) {
    const wide = way > 0 ? between(firstView, secondView, way) : firstView, {aim, back, away} = near > 0 ? between(wide, nearView, near) : wide;
    camera.position.copy(aim).addScaledVector(back, away * (1 - 0.03 * drift));
    camera.lookAt(aim);
    camera.updateMatrixWorld();
  }
  const findCorners = (cornerList) => {
    const placeList = cornerList.map((corner) => corner.clone().project(camera)), xList = placeList.map(({x}) => (x + 1) / 2 * width), yList = placeList.map(({y}) => (1 - y) / 2 * height);
    return {left: Math.min(...xList), right: Math.max(...xList), top: Math.min(...yList), bottom: Math.max(...yList)};
  };

  // 5. One frame: the mean of several pictures, so shadows, edges and the camera's way are soft.
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? 4 : 12;
  function draw(time, findState) {
    const now = findState(time);
    paintWords(now.shown ?? {});
    if (picture.margins) {
      picture.margins.slip.material.opacity = now.shown?.margin ?? 0;
    }
    gatherer.start();
    for (let k = 0; k < count; k += 1) {
      placeCamera(findState(time + ((k + 0.5) / count - 0.5) * SHUTTER_SECONDS));
      sun.position.set(...sunPlan.from.map((at, axis) => at + 0.5 * (noise(k + 9 * axis) - 0.5)));
      camera.setViewOffset(width, height, noise(k) - 0.5, noise(k + 0.5) - 0.5, width, height);
      gatherer.add(scene, camera, 1 / count);
    }
    gatherer.show(time);
    camera.clearViewOffset();
    placeCamera(now);
  }
  const boxDict = {...Object.fromEntries(Object.values(lineDict).map(({id, left, right, y, high}) => [id, [[left, y + high], [right, y + high], [left, y], [right, y]].map(([x, up]) => new THREE.Vector3(x, up, 0.004))])),
                   ...(picture.margins ? {margin: picture.margins.cornerList} : {})};

  return {draw, idList: Object.keys(boxDict), findBox: (id) => findCorners(boxDict[id]), listFaceBoxes: () => picture.faceList.map(({cornerList}) => findCorners(cornerList)), findFrame: () => findCorners(picture.frameBox)};
}

// The words once more, unseen, at the same place: the page's checks read them, and a click in the studio finds its line.
export function addHallTexts({kit, parent, hall, textList}) {
  const lineList = textList.map(({id, text, field}) => {
    const line = Object.assign(document.createElement("div"), {className: "hall-words", textContent: text});
    Object.assign(line.style, {position: "absolute", whiteSpace: "pre", color: "transparent", lineHeight: "1", visibility: "hidden", fontFamily: "sans-serif", transformOrigin: "0 0"});
    parent.appendChild(line);
    kit.registerText(id, line);

    return {id, line, field};
  });

  return (isShown) => lineList.forEach(({id, line, field}) => {
    const place = hall.findBox(id), isUp = isShown(id);
    Object.assign(line.style, {fontSize: `${place.bottom - place.top}px`, transform: "none", left: `${place.left}px`, top: `${place.top}px`, visibility: isUp ? "visible" : "hidden"});
    line.style.transform = `scaleX(${(place.right - place.left) / Math.max(1, line.offsetWidth)})`;
    kit.markField(line, isUp ? field : null, field);
  });
}
