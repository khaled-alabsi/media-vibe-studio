// A theatre stage in daylight, its dark boards under white dust (`dust_quote`, `dust_steps`): dancing steps and written words press into the dust and show the
// wood, and they vanish as the dust settles again. All places are in metres: the boards lie at y 0, x to the right, z comes to the viewer.
import * as THREE from "three";
import {HDRLoader} from "three/addons/loaders/HDRLoader.js";
import {clamp, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, toTexture} from "./daylight_room.mjs";

const FULL_SAMPLES = 16, QUICK_SAMPLES = 6, DETAIL = 420;
export const FLOOR = {left: -2.5, right: 2.5, back: -2.3, front: 4.7}, CLOTH = {wide: 4.9, tall: 4.6};
const WIDE = (FLOOR.right - FLOOR.left) * DETAIL, TALL = (FLOOR.front - FLOOR.back) * DETAIL;
export const VIEW_DICT = {
  quote: {angle: 44, from: [0, 2.6, 6.4], to: [0, 0.76, 0]},
  floor: {angle: 40, from: [0, 4.3, 7.2], to: [0, 0.35, 0.5]},
  close: {angle: 34, from: [0.4, 3.2, 4.4], to: [0.1, 0, 1.2]},
};
const spotOf = (x, z) => [(x - FLOOR.left) * DETAIL, (z - FLOOR.back) * DETAIL];

// ---------- what lies on the boards ----------
async function paintBoards() {
  const image = await loadImage("../../assets/recital/floor-colour.jpg"), canvas = makeCanvas(WIDE, TALL), pen = canvas.getContext("2d"), tile = 2.6 * DETAIL;
  pen.translate(WIDE / 2, 0);
  pen.rotate(Math.PI / 2);                                                                          // the boards run from the back of the stage to its front
  for (let x = 0; x < TALL; x += tile) { for (let y = -WIDE; y < WIDE; y += tile) { pen.drawImage(image, x, y, tile + 1, tile + 1); } }
  pen.setTransform(1, 0, 0, 1, 0, 0);
  pen.globalCompositeOperation = "multiply";
  pen.fillStyle = "#b09468";
  pen.fillRect(0, 0, WIDE, TALL);

  return canvas;
}

// The dust as it lies before anybody steps on it: thick, with soft drifts, thinner along the gaps of the boards.
function paintDust() {
  const canvas = makeCanvas(WIDE, TALL), pen = canvas.getContext("2d"), small = makeCanvas(12, 22), dots = small.getContext("2d"), board = 0.19 * DETAIL;
  pen.fillStyle = "rgba(240,236,228,0.9)";
  pen.fillRect(0, 0, WIDE, TALL);
  for (let k = 0; k < 12 * 22; k += 1) { dots.fillStyle = `rgba(0,0,0,${0.3 * noise(k + 0.4)})`; dots.fillRect(k % 12, Math.floor(k / 12), 1, 1); }
  pen.imageSmoothingQuality = "high";
  pen.globalCompositeOperation = "destination-out";                                                 // wide drifts: here and there the wood shows through
  pen.drawImage(small, 0, 0, WIDE, TALL);
  for (let k = 0, x = 0; x < WIDE; k += 1, x += board) {                                            // the gaps of the boards swallow the dust
    pen.fillStyle = "rgba(0,0,0,0.62)";
    pen.fillRect(x - 2.5, 0, 5, TALL);
    pen.fillStyle = `rgba(0,0,0,${0.09 * noise(k + 0.7)})`;
    pen.fillRect(x, 0, board, TALL);
    pen.fillStyle = "rgba(0,0,0,0.5)";
    pen.fillRect(x, (noise(k + 0.2) * 0.9 + 0.05) * TALL, board, 4);
  }
  pen.globalCompositeOperation = "source-atop";
  for (let k = 0; k < 26000; k += 1) {                                                              // its grain
    pen.fillStyle = `rgba(${noise(k + 0.1) > 0.45 ? "255,255,252" : "140,126,108"},${0.1 + 0.22 * noise(k + 0.8)})`;
    pen.fillRect(noise(k + 0.2) * WIDE, noise(k + 0.3) * TALL, 1 + 2 * noise(k + 0.5), 1 + 2 * noise(k + 0.6));
  }

  return canvas;
}

// One dancer's step: the slim sole of a soft shoe ("flat"), or the small round mark of a foot on its toes with the short drag that leaves it ("toe").
function pressStep(pen, {x, z, angle = 0, side = 1, size = 1, kind = "flat", seen = 1, soft = 1.6}) {
  if (seen <= 0) { return; }
  pen.save();
  pen.translate(...spotOf(x, z));
  pen.rotate(angle);
  pen.scale(size * DETAIL * side, size * DETAIL);
  pen.globalAlpha = seen;
  pen.filter = `blur(${soft}px)`;
  pen.beginPath();
  if (kind === "toe") {
    pen.ellipse(0, 0, 0.03, 0.036, 0, 0, Math.PI * 2);
  } else {                                                                                          // the ball of the foot with its toes, and the heel apart from it
    pen.moveTo(-0.012, -0.15);
    pen.bezierCurveTo(0.03, -0.155, 0.062, -0.105, 0.056, -0.055);
    pen.bezierCurveTo(0.05, -0.015, 0.034, 0.012, 0.016, 0.026);
    pen.bezierCurveTo(-0.004, 0.034, -0.022, 0.02, -0.034, -0.012);
    pen.bezierCurveTo(-0.052, -0.06, -0.05, -0.145, -0.012, -0.15);
    pen.closePath();
    pen.moveTo(0.034, 0.108);
    pen.ellipse(0.004, 0.108, 0.03, 0.04, 0, 0, Math.PI * 2);
  }
  pen.fill();
  pen.restore();
}

// A turn on one foot: the other foot's toe draws a ring round it.
function pressRing(pen, {x, z, wide = 0.42, from = 0, share = 1, seen = 1}) {
  if (seen <= 0 || share <= 0) { return; }
  const [left, top] = spotOf(x, z);
  pen.save();
  pen.globalAlpha = 0.85 * seen;
  pen.filter = "blur(2px)";
  pen.lineCap = "round";
  for (let k = 0; k < 60 * share; k += 1) {
    const a = from + k / 60 * Math.PI * 2;
    pen.globalAlpha = (0.25 + 0.5 * noise(Math.floor(k / 5) + 9)) * seen;
    pen.lineWidth = DETAIL * (0.012 + 0.016 * noise(k + 3));
    pen.beginPath();
    pen.arc(left, top, wide * DETAIL * (1 + 0.012 * noise(k)), a, a + Math.PI / 28);
    pen.stroke();
  }
  pen.restore();
}

// Words written into the dust with a finger. Each is drawn longer than it is wide, so it stands upright for the viewer: `long` is by how much.
function pressWord(pen, {text, x, z, size, long = 2.2, font, seen = 1}) {
  if (seen <= 0) { return; }
  pen.save();
  pen.translate(...spotOf(x, z));
  pen.scale(1, long);
  pen.font = `${size * DETAIL}px "${font}"`;
  pen.globalAlpha = 1;
  pen.filter = "blur(0.8px)";
  const wide = pen.measureText(text).width;
  pen.beginPath();
  pen.rect(-10, -size * DETAIL * 1.2, (wide + 20) * seen, size * DETAIL * 1.8);
  pen.clip();
  pen.lineWidth = size * DETAIL * 0.045;
  pen.lineJoin = "round";
  pen.strokeText(text, 0, 0);
  pen.fillText(text, 0, 0);
  pen.restore();
}

// ---------- the stage ----------
// A curtain in heavy folds down to the boards: at the back of the stage, or before it, where it can rise. Returns its cloth.
function hangCurtain(scene, {z = FLOOR.back + 0.32, colour = "#b8402f"} = {}) {
  const shape = new THREE.PlaneGeometry(9, 6, 900, 24), place = shape.getAttribute("position"), shadeList = [];
  for (let k = 0; k < place.count; k += 1) {
    const x = place.getX(k), low = 0.5 - place.getY(k) / 6, fold = Math.sin(x * 15 + 1.1 * Math.sin(x * 2.3) + 0.25 * Math.sin(low * 5 + x)), crease = 0.3 * Math.sin(x * 38 + 2 * Math.sin(x * 3.1));
    place.setZ(k, mix(0.07, 0.13, low) * (fold + 0.35 * crease) + 0.05 * Math.sin(x * 4.1));
    const depth = clamp((fold + 0.35 * crease + 1.1) / 2.2), light = 0.16 + 0.84 * depth ** 1.4;                                                // little light reaches the bottom of a fold
    shadeList.push(light, light * (0.82 + 0.18 * depth), light * (0.82 + 0.18 * depth));
  }
  shape.setAttribute("color", new THREE.Float32BufferAttribute(shadeList, 3));
  shape.computeVertexNormals();
  const cloth = new THREE.Mesh(shape, new THREE.MeshStandardMaterial({color: colour, vertexColors: true, roughness: 0.95, envMapIntensity: 0.3, side: THREE.DoubleSide}));
  cloth.position.set(0, 3.02, z);
  Object.assign(cloth, {castShadow: true, receiveShadow: true});
  scene.add(cloth);

  return cloth;
}

// The dancer: her photo, cut out, standing on the boards as tall as in life. `foot` says where in the cut-out her standing foot is (shares of the picture).
async function standFigure(scene, {src, tall = 1.75, foot = {x: 0.5, y: 0.985}}) {
  const image = await loadImage(src), print = makeCanvas(image.naturalWidth, image.naturalHeight), wide = tall * image.naturalWidth / image.naturalHeight;
  print.getContext("2d").drawImage(image, 0, 0);
  const map = toTexture(print, true), shape = new THREE.PlaneGeometry(wide, tall);
  shape.translate((0.5 - foot.x) * wide, (foot.y - 0.5) * tall, 0);
  const figure = new THREE.Mesh(shape, new THREE.MeshStandardMaterial({map, emissiveMap: map, emissive: "#ffffff", emissiveIntensity: 0.28, transparent: true, alphaTest: 0.02, roughness: 1, envMapIntensity: 0.7, side: THREE.DoubleSide}));
  figure.customDepthMaterial = new THREE.MeshDepthMaterial({depthPacking: THREE.RGBADepthPacking, map, alphaTest: 0.5});
  figure.castShadow = true;
  scene.add(figure);

  return ({x = 0, z = 0, seen = 0, isMirrored = false}, camera) => {
    figure.visible = seen > 0.01;
    figure.castShadow = seen > 0.6;
    figure.material.opacity = seen;
    figure.position.set(x, 0, z);
    figure.rotation.y = Math.atan2(camera.position.x - x, camera.position.z - z);
    figure.scale.x = isMirrored ? -1 : 1;
  };
}

export async function openStage({canvas, width, height, isQuick = false, cloth = null, dancer = null, hasFrontCurtain = false, font = "serif"}) {
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(44, width / height, 0.3, 60);
  const sky = await new HDRLoader().setDataType(THREE.FloatType).loadAsync("../../assets/book/reading-room.hdr");
  sky.mapping = THREE.EquirectangularReflectionMapping;
  Object.assign(scene, {environment: new THREE.PMREMGenerator(renderer).fromEquirectangular(sky).texture, environmentIntensity: 0.6, background: new THREE.Color("#d9d4ca")});

  const boards = await paintBoards(), dust = paintDust(), layer = makeCanvas(WIDE, TALL), colour = makeCanvas(WIDE, TALL), height2 = makeCanvas(WIDE / 2, TALL / 2);
  const layerPen = layer.getContext("2d"), colourPen = colour.getContext("2d"), heightPen = height2.getContext("2d"), map = toTexture(colour, true), bumps = toTexture(height2, false);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(FLOOR.right - FLOOR.left, FLOOR.front - FLOOR.back), new THREE.MeshStandardMaterial({map, bumpMap: bumps, bumpScale: 5, roughness: 0.92, envMapIntensity: 0.75}));
  floor.rotation.x = -Math.PI / 2;
  floor.position.set((FLOOR.left + FLOOR.right) / 2, 0, (FLOOR.back + FLOOR.front) / 2);
  floor.receiveShadow = true;
  scene.add(floor);

  let faceSpots = [];
  if (cloth) {                                                                                      // the back cloth of the stage: the person's photo, as wide as the stage
    const {src, faceList = []} = cloth, image = await loadImage(src), detail = 420, print = makeCanvas(CLOTH.wide * detail, CLOTH.tall * detail), pen = print.getContext("2d");
    const cut = placePhoto({image, faceList, src}, {width: print.width, height: print.height}, {leastPixels: 0.35, place: "on the back cloth", faceAt: 0.4}), [left, top, cutWide, cutHigh] = cut;
    pen.imageSmoothingQuality = "high";
    pen.drawImage(image, ...cut, 0, 0, print.width, print.height);
    const shape = new THREE.PlaneGeometry(CLOTH.wide, CLOTH.tall, 160, 2), place = shape.getAttribute("position");
    for (let k = 0; k < place.count; k += 1) { place.setZ(k, 0.018 * Math.sin(place.getX(k) * 5.1) * Math.sin(place.getX(k) * 1.3 + 1)); }
    shape.computeVertexNormals();
    const sheet = new THREE.Mesh(shape, new THREE.MeshStandardMaterial({map: toTexture(print, true), roughness: 0.9, envMapIntensity: 0.85}));
    sheet.position.set(0, CLOTH.tall / 2 + 0.03, FLOOR.back + 0.12);
    Object.assign(sheet, {castShadow: true, receiveShadow: true});
    scene.add(sheet);
    faceSpots = faceList.map(({x, y, w, h}) => [[x, y], [x + w, y], [x, y + h], [x + w, y + h]].map(([u, v]) =>
      new THREE.Vector3(-CLOTH.wide / 2 + (u * image.naturalWidth - left) / cutWide * CLOTH.wide, CLOTH.tall + 0.03 - (v * image.naturalHeight - top) / cutHigh * CLOTH.tall, FLOOR.back + 0.12)));
  }

  if (!cloth) { hangCurtain(scene, hasFrontCurtain ? {colour: "#8d8172"} : {}); }                  // behind a curtain that rises hangs a plain grey cloth
  const front = hasFrontCurtain ? hangCurtain(scene, {z: 2.7}) : null, frontAt = front?.position.y;
  const placeDancer = dancer ? await standFigure(scene, dancer) : () => {};

  const sun = new THREE.DirectionalLight("#fff0d8", 2.6), aim = new THREE.Vector3(0, 0, 0.8);        // a low light from the side, so each edge in the dust has its shade
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {left: -5, right: 5, top: 6, bottom: -5, near: 1, far: 30});
  Object.assign(sun.shadow, {bias: -0.0004, normalBias: 0.02, radius: 3});
  sun.target.position.copy(aim);
  scene.add(sun, sun.target);
  const lamp = new THREE.SpotLight("#fff6e4", 0, 0, 0.115, 0.22, 0);                                // the follow spot: it goes with the steps, and nobody stands in it
  scene.add(lamp, lamp.target);
  function lightPool(pool) {
    const {x = 0, z = 0, seen = 0} = pool ?? {};
    lamp.intensity = 4.6 * seen;
    lamp.position.set(x - 0.6, 7.5, z + 3.2);
    lamp.target.position.set(x, 0, z);
    sun.intensity = mix(2.6, 1.05, seen);
    scene.environmentIntensity = mix(0.6, 0.34, seen);
  }

  let shown = "";
  function press({stepList = [], ringList = [], wordList = []}) {
    const key = JSON.stringify([stepList, ringList, wordList]);
    if (key === shown) { return; }
    shown = key;
    layerPen.globalCompositeOperation = "copy";
    layerPen.drawImage(dust, 0, 0);
    layerPen.globalCompositeOperation = "destination-out";
    layerPen.fillStyle = "#000";
    layerPen.strokeStyle = "#000";
    layerPen.globalCompositeOperation = "source-over";                                             // the dust a foot pushes aside lies as a pale rim round its step
    layerPen.fillStyle = "#fffdf6";
    stepList.forEach((one) => pressStep(layerPen, {...one, size: (one.size ?? 1) * 1.22, soft: 7, seen: 0.8 * one.seen}));
    layerPen.globalCompositeOperation = "destination-out";
    layerPen.fillStyle = "#000";
    ringList.forEach((one) => pressRing(layerPen, one));
    stepList.forEach((one) => pressStep(layerPen, one));
    wordList.forEach((one) => pressWord(layerPen, {font, ...one}));
    colourPen.globalCompositeOperation = "source-over";
    colourPen.drawImage(boards, 0, 0);
    colourPen.drawImage(layer, 0, 0);
    heightPen.globalCompositeOperation = "source-over";
    heightPen.fillStyle = "#000";
    heightPen.fillRect(0, 0, height2.width, height2.height);
    heightPen.drawImage(layer, 0, 0, height2.width, height2.height);
    map.needsUpdate = true;
    bumps.needsUpdate = true;
  }
  function placeCamera({view = {from: "quote", to: "quote", part: 0}, drift = 0}) {
    const a = VIEW_DICT[view.from], b = VIEW_DICT[view.to], look = new THREE.Vector3(...a.to).lerp(new THREE.Vector3(...b.to), view.part);
    camera.fov = mix(a.angle, b.angle, view.part);
    camera.position.set(...a.from).lerp(new THREE.Vector3(...b.from), view.part).lerp(look, 0.03 * drift);
    camera.lookAt(look);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
  }
  const toScreen = (point) => { const spot = point.clone().project(camera); return {x: (spot.x + 1) / 2 * width, y: (1 - spot.y) / 2 * height}; };
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;

  return {
    draw(time, state) {
      press(state);
      lightPool(state.pool);
      placeCamera(state);
      placeDancer(state.dancer ?? {}, camera);
      if (front) { front.position.y = frontAt + 5 * (state.lifted ?? 0); }
      gatherer.start();
      for (let k = 0; k < count; k += 1) {
        const turn = k * 2.39996, ring = 0.6 * Math.sqrt((k + 0.5) / count);
        sun.position.set(-5.5 + ring * Math.cos(turn), 4.4 + ring * Math.sin(turn), 5.2 + ring * Math.sin(turn * 1.7));
        camera.setViewOffset(width, height, noise(k) - 0.5, noise(k + 0.5) - 0.5, width, height);
        gatherer.add(scene, camera, 1 / count);
      }
      gatherer.show(time);
      camera.clearViewOffset();
      camera.updateMatrixWorld();
    },
    placeOnFloor: (x, z) => toScreen(new THREE.Vector3(x, 0, z)),
    listFaceBoxes: () => faceSpots.map((list) => {
      const spotList = list.map(toScreen), xList = spotList.map(({x}) => x), yList = spotList.map(({y}) => y);
      return {left: Math.min(...xList), right: Math.max(...xList), top: Math.min(...yList), bottom: Math.max(...yList)};
    }),
  };
}

// ---------- a dance across the stage ----------
// The steps of one dance, in the order they are made: [{x, z, angle, side, kind}], and its turns: [{x, z, after}] (`after`: how many steps come before).
export function planDance() {
  const stepList = [], ringList = [], trail = (part) => ({x: mix(1.05, 0.6, part) * Math.sin(part * 6.4 + 0.5), z: mix(-1.5, 3, part)}), count = 24;
  for (let k = 0; k < count; k += 1) {
    const part = k / (count - 1), here = trail(part), next = trail(part + 0.01), angle = Math.atan2(next.x - here.x, -(next.z - here.z)), side = k % 2 ? 1 : -1;
    stepList.push({x: here.x + 0.09 * side * Math.cos(angle), z: here.z + 0.09 * side * Math.sin(angle), angle, side, kind: k % 6 === 4 || k % 6 === 5 ? "toe" : "flat"});
  }
  [7, 16].forEach((after) => ringList.push({x: stepList[after].x, z: stepList[after].z, after, from: after}));

  return {stepList, ringList};
}
export const clampShare = clamp;
