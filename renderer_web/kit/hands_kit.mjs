// The wall of a home in the morning sun: a person's photos hang on it in wooden frames, the first of them with their words under it, and the shadows of
// hands speak under the photos. x to the right, y up, z from the wall to the viewer.
import * as THREE from "three";

import {FONT, layWords} from "./boardgame_pieces.mjs";
import {clamp, ease, lightRoom, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, share, smoothNoise, toTexture} from "./daylight_room.mjs";
import {letBreathe, mixPose, openHand, POSE_DICT} from "./hand_pieces.mjs";
import {HAND, PHOTO} from "./hands_plan.mjs";

const FONT_FILE = "../../assets/downloaded/fonts/PlayfairDisplay-Variable.ttf", WOOD_FILE = "../../assets/book/table-colour.jpg";
const FULL_SAMPLES = 16, QUICK_SAMPLES = 3, SHUTTER = 1 / 60, VIEW_SECONDS = 1.5, VIEW_FIELDS = ["x", "y", "far"], STEP_FIELDS = ["x", "y", "turn", "lean", "still"];
const WALL = {wide: 44, high: 22, middle: 7, tile: 1.1}, FRAME = {thick: 0.055, mat: 0.11}, PRINT = {pixels: 720, least: 0.5, words: 0.62, inkSeconds: 0.35};     // `words`: the photo's part of the height when words stand under it
const SUN = {place: [-2.7, 2.9, 5.9], target: [0, 0, 0], power: 235, angle: 0.44, soft: 0.55}, ROOM_LIGHT = {dark: 0.3, full: 0.44};
const NEAR = 0.24, HAND_SIZE = 6.2;                                                    // how far from the wall to the sun a hand stands, and how large it is made for its shadow

// ---------- the wallpaper ----------
function paintSprig(pen, x, y, size, ink) {
  pen.save();
  pen.translate(x, y);
  pen.scale(size, size);
  Object.assign(pen, {strokeStyle: ink, fillStyle: ink, lineWidth: 0.05});
  pen.beginPath();
  pen.moveTo(0, 1);
  pen.bezierCurveTo(0.15, 0.5, -0.15, 0.1, 0, -0.35);
  pen.stroke();
  [[0.62, 1], [0.62, -1], [0.22, 1], [0.22, -1]].forEach(([high, side]) => {
    pen.beginPath();
    pen.moveTo(0, high);
    pen.quadraticCurveTo(side * 0.12, high - 0.32, side * 0.5, high - 0.34);
    pen.quadraticCurveTo(side * 0.36, high + 0.02, 0, high);
    pen.fill();
  });
  for (let k = 0; k < 6; k += 1) {
    pen.save();
    pen.translate(0, -0.55);
    pen.rotate(k * Math.PI / 3);
    pen.beginPath();
    pen.ellipse(0, -0.2, 0.1, 0.18, 0, 0, Math.PI * 2);
    pen.fill();
    pen.restore();
  }
  pen.restore();
}

function buildWall(scene) {
  const canvas = makeCanvas(1024, 1024), pen = canvas.getContext("2d"), bump = makeCanvas(1024, 1024), relief = bump.getContext("2d");
  pen.fillStyle = "#e9dfc8";
  pen.fillRect(0, 0, 1024, 1024);
  relief.fillStyle = "#808080";
  relief.fillRect(0, 0, 1024, 1024);
  for (let k = 0; k < 4; k += 1) {
    pen.fillStyle = "rgba(150,170,140,0.17)";
    pen.fillRect(k * 256 + 96, 0, 64, 1024);
    pen.fillStyle = "rgba(120,140,110,0.32)";
    pen.fillRect(k * 256 + 90, 0, 3, 1024);
    pen.fillRect(k * 256 + 163, 0, 3, 1024);
  }
  for (let column = 0; column < 4; column += 1) {
    for (let row = -1; row < 5; row += 1) {
      const y = row * 256 + (column % 2) * 128 + 70;
      paintSprig(pen, column * 256 + 128, y, 52, "rgba(122,136,104,0.62)");
      paintSprig(relief, column * 256 + 128, y, 52, "#8c8c8c");
    }
  }
  for (let k = 0; k < 26000; k += 1) {                                                 // the grain of the paper
    relief.fillStyle = noise(k) > 0.5 ? "rgba(255,255,255,0.07)" : "rgba(0,0,0,0.07)";
    relief.fillRect(noise(k * 1.7) * 1024, noise(k * 2.9) * 1024, 1 + 5 * noise(k * 3.3), 1);
  }
  const map = toTexture(canvas, true), bumpMap = toTexture(bump, false);
  [map, bumpMap].forEach((one) => {
    one.wrapS = one.wrapT = THREE.RepeatWrapping;
    one.repeat.set(WALL.wide / WALL.tile, WALL.high / WALL.tile);
  });
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(WALL.wide, WALL.high), new THREE.MeshStandardMaterial({map, bumpMap, bumpScale: 0.9, roughness: 0.93}));
  wall.position.x = WALL.middle;
  wall.receiveShadow = true;
  scene.add(wall);
}

// ---------- a photo in its frame ----------
// words: {textList, momentList} for the photo with the person's words under it. Gives {sheet, part, wordList, write(second)}: `part` is what is seen of the
// photo, as shares of it.
async function hangPhoto(scene, wood, {src, faceList, x, tilt, words = null, tool}) {
  const {wide, high, rim} = PHOTO, across = wide / 2, up = high / 2, outline = new THREE.Shape(), group = new THREE.Group();
  outline.moveTo(-across - rim, -up - rim);
  [[1, -1], [1, 1], [-1, 1]].forEach(([a, b]) => outline.lineTo(a * (across + rim), b * (up + rim)));
  outline.holes.push(new THREE.Path([[-1, -1], [-1, 1], [1, 1], [1, -1]].map(([a, b]) => new THREE.Vector2(a * across, b * up))));
  const border = new THREE.Mesh(new THREE.ExtrudeGeometry(outline, {depth: FRAME.thick, bevelThickness: 0.02, bevelSize: 0.022, bevelSegments: 5}), wood);
  border.castShadow = border.receiveShadow = true;

  const canvas = makeCanvas(Math.round(PRINT.pixels * wide), Math.round(PRINT.pixels * high)), pen = canvas.getContext("2d"), edge = FRAME.mat * PRINT.pixels, image = await loadImage(src);
  const box = {left: edge, top: edge, width: canvas.width - 2 * edge, height: (canvas.height - 2 * edge) * (words ? PRINT.words : 1)}, cut = placePhoto({image, faceList, src}, box, {leastPixels: PRINT.least, place: "in its frame"});
  const wordList = words ? layWords(pen, words.textList, {left: edge, top: box.top + box.height + edge * 0.4, width: box.width, height: canvas.height - box.top - box.height - edge * 1.2}, tool) : [];
  const map = toTexture(canvas, true), sheet = new THREE.Mesh(new THREE.PlaneGeometry(wide, high), new THREE.MeshStandardMaterial({map, roughness: 0.62, envMapIntensity: 0.95}));
  let shown = "";
  const write = (second) => {
    const partList = wordList.map((_, k) => share(second, words.momentList[k].from, words.momentList[k].from + PRINT.inkSeconds)), now = `written ${partList.map((part) => part.toFixed(2)).join()}`;
    if (now === shown) {
      return;
    }
    shown = now;
    Object.assign(pen, {globalAlpha: 1, fillStyle: "#f4eedf", strokeStyle: "rgba(90,70,45,0.55)", lineWidth: 3, imageSmoothingQuality: "high"});
    pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.drawImage(image, ...cut, box.left, box.top, box.width, box.height);
    pen.strokeRect(box.left - 7, box.top - 7, box.width + 14, box.height + 14);
    wordList.forEach(({text, x: wordX, y: wordY, size}, k) => {
      Object.assign(pen, {globalAlpha: partList[k], fillStyle: "#2b2019", font: `600 ${size}px "${FONT}"`});
      pen.fillText(text, wordX, wordY);
    });
    map.needsUpdate = true;
  };
  write(-1);
  sheet.position.z = 0.02;
  sheet.receiveShadow = true;
  group.add(border, sheet);
  group.position.set(x, PHOTO.y, 0.012);
  group.rotation.z = tilt;
  scene.add(group);

  return {
    sheet,
    write,
    part: {top: cut[1] / image.naturalHeight, bottom: (cut[1] + cut[3]) / image.naturalHeight, left: cut[0] / image.naturalWidth, right: (cut[0] + cut[2]) / image.naturalWidth},
    wordList: wordList.map((word) => ({...word, left: (word.x / canvas.width - 0.5) * wide, base: (0.5 - word.y / canvas.height) * high, roomWidth: word.width / canvas.width * wide})),
  };
}

// ---------- the hands ----------
// What a hand does at a second, from its steps: each one takes over from where the ones before it have brought the hand.
const findStep = (stepList, second) => stepList.slice(1).reduce((now, step) => {
  const part = ease(share(second, step.from, step.from + step.seconds));
  return part === 0 ? now : {pose: mixPose(now.pose, POSE_DICT[step.pose], part), sign: part > 0.6 ? step.pose : now.sign, ...Object.fromEntries(STEP_FIELDS.map((name) => [name, mix(now[name], step[name], part)]))};
}, {...stepList[0], pose: POSE_DICT[stepList[0].pose], sign: stepList[0].pose});

function setHand({group, setPose}, {size, stepList}, second, sunPlace) {
  const {pose, x, y, turn, lean, still} = findStep(stepList, second), alive = 1 - still, sway = (k, measure) => alive * measure * (smoothNoise(second * 0.9 + k * 17) - 0.5);
  setPose(letBreathe(pose, second, alive));
  group.visible = y > HAND.out + 0.01;
  group.position.set(mix(x + sway(1, 0.05), sunPlace[0], NEAR), mix(y + sway(2, 0.05), sunPlace[1], NEAR), mix(0, sunPlace[2], NEAR));
  group.scale.setScalar(HAND_SIZE * size * (1 - NEAR));
  group.rotation.set(-0.42 + sway(3, 0.08), -0.4 + lean + sway(4, 0.16), turn + sway(5, 0.07));
}

// photoList: [{id, src, faceList, x, words?}]. handList, viewList and sunList as `hands_plan.mjs` gives them. tool: the name a refusal says.
export async function openWall({canvas, width, height, photoList, handList = [], viewList, sunList, tool, isQuick = false}) {
  document.fonts.add(await new FontFace(FONT, `url(${FONT_FILE})`, {weight: "400 900"}).load());
  const renderer = openRenderer(canvas, width, height), gatherer = makeGatherer(renderer, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(26, width / height, 0.1, 60);
  const {sun, moveSun} = await lightRoom(scene, renderer, SUN), sunMiddle = new THREE.Vector3(...SUN.place);
  Object.assign(sun.shadow.camera, {near: 1, far: 14});
  sun.shadow.radius = 5;
  buildWall(scene);
  const grain = Object.assign(await new THREE.TextureLoader().loadAsync(WOOD_FILE), {colorSpace: THREE.SRGBColorSpace, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping});
  const wood = new THREE.MeshStandardMaterial({map: grain, color: "#c9a27c", roughness: 0.42, envMapIntensity: 1.1}), frameList = [], actorList = [];
  for (const [k, photo] of photoList.entries()) {
    frameList.push(await hangPhoto(scene, wood, {...photo, tilt: k ? 0.012 * (k % 2 ? 1 : -1) : 0, tool}));
  }
  for (const spec of handList) {
    const hand = await openHand(spec.side);
    scene.add(hand.group);
    actorList.push({hand, spec});
  }

  const findView = (second) => viewList.slice(1).reduce((now, view) => {
    const part = ease(share(second, view.from, view.from + (view.seconds || VIEW_SECONDS)));
    return Object.fromEntries(VIEW_FIELDS.map((name) => [name, mix(now[name], view[name], part)]));
  }, viewList[0]);
  const findSun = (second) => sunList.slice(1).reduce((now, one) => mix(now, one.lit, ease(share(second, one.from, one.from + one.seconds))), sunList[0].lit);
  const setCamera = (second) => {
    const {x, y, far} = findView(second);
    camera.position.set(x + 0.35 + 0.05 * (smoothNoise(second * 0.2) - 0.5), y - 0.12, far);
    camera.lookAt(x, y, 0);
    camera.updateMatrixWorld();

    return {x, y};
  };
  const toScreen = (place) => {
    place.project(camera);
    return {x: (place.x + 1) / 2 * width, y: (1 - place.y) / 2 * height};
  };
  const findOnSheet = ({sheet}, x, y) => {
    sheet.updateWorldMatrix(true, false);
    return toScreen(sheet.localToWorld(new THREE.Vector3(x, y, 0)));
  };
  const setStill = (second) => {
    camera.clearViewOffset();
    return setCamera(second);
  };

  return {
    // The written lines under the first photo where they stand, and the part of the photo in the frame: {rowList: [{text, x, y, width, size}], photo}.
    placePage(_, second = 0) {
      setStill(second);
      const [frame] = frameList, {wordList} = frame, rowList = [];
      for (let row = 0; wordList.some((word) => word.row === row); row += 1) {
        const rowWords = wordList.filter((word) => word.row === row), last = rowWords.at(-1), from = findOnSheet(frame, rowWords[0].left, rowWords[0].base), to = findOnSheet(frame, last.left + last.roomWidth, last.base);
        rowList.push({text: rowWords.map((word) => word.text).join(" "), x: from.x, y: from.y, width: to.x - from.x, size: last.size * (to.x - from.x) / (last.x + last.width - rowWords[0].x)});
      }

      return {rowList, photo: frame.part};
    },
    // What a viewer sees at a second: {photo: {id, left, right, top, bottom, part}, handList: [{name, sign, x, wrist, tip}], lit}. The photo is the one the
    // viewer stands at, its box and the hands' places are in the picture; only hands that are up are named.
    readWall(second) {
      const {x} = setStill(second), k = photoList.reduce((best, photo, number) => (Math.abs(photo.x - x) < Math.abs(photoList[best].x - x) ? number : best), 0), frame = frameList[k];
      const from = findOnSheet(frame, -PHOTO.wide / 2, PHOTO.high / 2), to = findOnSheet(frame, PHOTO.wide / 2, -PHOTO.high / 2);
      const seenList = actorList.map(({spec}) => ({name: spec.name, size: spec.size, ...findStep(spec.stepList, second)})).filter(({y}) => y > HAND.out + 1);

      return {
        photo: {id: photoList[k].id, left: from.x, right: to.x, top: from.y, bottom: to.y, part: frame.part},
        handList: seenList.map(({name, size, sign, x: across, y, turn}) => {
          const wrist = toScreen(new THREE.Vector3(across, y, 0)), tip = toScreen(new THREE.Vector3(across - size * HAND.reach * Math.sin(turn), y + size * HAND.reach * Math.cos(turn), 0));
          return {name, sign, x: wrist.x, wrist: wrist.y, tip: tip.y, tipX: tip.x};
        }),
        lit: findSun(second),
      };
    },
    draw(second) {
      const count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES, lit = findSun(second);
      frameList.forEach(({write}) => write(second));
      scene.environmentIntensity = mix(ROOM_LIGHT.dark, ROOM_LIGHT.full, clamp(lit));
      sun.intensity = SUN.power * lit;
      gatherer.start();
      for (let k = 0; k < count; k += 1) {
        const at = second + (k / count - 0.5) * SHUTTER, {x, y} = setCamera(at);
        sun.target.position.set(x, y, 0);                                              // the sun goes along with the viewer, as a window stands beside every part of the wall
        moveSun(k, count);
        sun.position.sub(sunMiddle).multiplyScalar(SUN.soft).add(sunMiddle).add(new THREE.Vector3(x, y, 0));
        actorList.forEach(({hand, spec}) => setHand(hand, spec, at, [SUN.place[0] + x, SUN.place[1] + y, SUN.place[2]]));
        camera.setViewOffset(width, height, noise(k * 3.1) - 0.5, noise(k * 5.7) - 0.5, width, height);      // edges as soft as a film's
        gatherer.add(scene, camera, 1 / count);
      }
      gatherer.show(second);
    },
  };
}
