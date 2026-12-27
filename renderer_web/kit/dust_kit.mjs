// A theatre stage in daylight, its dark boards under white dust (`dust_quote`, `dust_steps`): dancing steps and written words press into the dust and show the
// wood, and they vanish as the dust settles again. All places are in metres: the boards lie at y 0, x to the right, z comes to the viewer.
import * as THREE from "three";
import {HDRLoader} from "three/addons/loaders/HDRLoader.js";
import {clamp, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, toTexture} from "./daylight_room.mjs";
import {weave} from "./wardrobe_pieces.mjs";

const FULL_SAMPLES = 16, QUICK_SAMPLES = 6, DETAIL = 420;
export const FLOOR = {left: -2.5, right: 2.5, back: -2.3, front: 4.7}, CLOTH = {wide: 4.9, tall: 4.6};
const WIDE = (FLOOR.right - FLOOR.left) * DETAIL, TALL = (FLOOR.front - FLOOR.back) * DETAIL;
export const VIEW_DICT = {
  quote: {angle: 44, from: [0, 2.6, 6.4], to: [0, 0.76, 0]},
  floor: {angle: 40, from: [0, 4.3, 7.2], to: [0, 0.35, 0.5]},
  light: {angle: 34, from: [0, 3.5, 6.1], to: [0, 0.45, 0.6]},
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
  pen.fillStyle = "#8f8672";                                                                        // old boards of a stage: brown, not red
  pen.fillRect(0, 0, WIDE, TALL);
  pen.globalCompositeOperation = "saturation";
  pen.fillStyle = "rgba(120,108,92,0.55)";
  pen.fillRect(0, 0, WIDE, TALL);

  return canvas;
}

// The dust as it lies before anybody steps on it: thick, with soft drifts, thinner along the gaps of the boards.
function paintDust() {
  const canvas = makeCanvas(WIDE, TALL), pen = canvas.getContext("2d"), small = makeCanvas(12, 22), dots = small.getContext("2d"), board = 0.19 * DETAIL;
  pen.fillStyle = "rgba(236,231,221,0.78)";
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

// What a dancer's shoe wipes out of the dust, drawn once for each of a few steps, since no two are alike: the slim sole ("flat"), or the tip of a shoe that
// stands on its toes and slides off ("toe"). The foot presses harder at its ball than at its arch, grains stay under it, and it drags a little dust along.
const PRINT_SIZE = 0.46, PRINT_DETAIL = 2 * DETAIL, PRINT_KINDS = 7;
function drawPrint(kind, seed) {
  const size = Math.round(PRINT_SIZE * PRINT_DETAIL), canvas = makeCanvas(size, size), pen = canvas.getContext("2d"), any = (k) => noise(seed * 37.7 + k), half = PRINT_SIZE / 2;
  pen.translate(size / 2, size / 2);
  pen.scale(PRINT_DETAIL, PRINT_DETAIL);
  pen.filter = "blur(1.6px)";
  const drag = pen.createLinearGradient(0, 0, 0, half);
  drag.addColorStop(0, "rgba(0,0,0,0.5)");
  drag.addColorStop(1, "rgba(0,0,0,0)");
  for (let k = 0; k < 9; k += 1) {                                                                  // thin wiped lines behind the foot
    const at = (any(k) - 0.5) * (kind === "toe" ? 0.045 : 0.07), from = kind === "toe" ? 0 : 0.1;
    pen.fillStyle = drag;
    pen.fillRect(at, from, 0.002 + 0.005 * any(k + 20), (kind === "toe" ? 0.17 : 0.11) * (0.4 + 0.6 * any(k + 40)));
  }
  pen.beginPath();
  if (kind === "toe") {
    const wide = 0.024 + 0.008 * any(1);
    pen.moveTo(-wide, 0);
    pen.bezierCurveTo(-wide, -0.05, wide * 0.8, -0.052, wide, -0.006);
    pen.bezierCurveTo(wide * 1.1, 0.03, wide * 0.2, 0.05 + 0.02 * any(2), -wide * 0.4, 0.034);
    pen.closePath();
  } else {                                                                                          // the sole of a slim shoe
    pen.moveTo(-0.006, -0.17);
    pen.bezierCurveTo(0.03, -0.168, 0.052, -0.12, 0.048, -0.065);
    pen.bezierCurveTo(0.045, -0.02, 0.03, 0.01, 0.027, 0.045);                                        // a narrow bridge joins the ball of the foot to its heel
    pen.bezierCurveTo(0.026, 0.07, 0.036, 0.09, 0.034, 0.115);
    pen.bezierCurveTo(0.032, 0.155, -0.022, 0.158, -0.026, 0.115);
    pen.bezierCurveTo(-0.027, 0.08, -0.008, 0.06, -0.008, 0.035);
    pen.bezierCurveTo(-0.008, 0.0, -0.036, -0.03, -0.042, -0.075);
    pen.bezierCurveTo(-0.048, -0.13, -0.036, -0.17, -0.006, -0.17);
    pen.closePath();
  }
  const weight = pen.createLinearGradient(0, -0.17, 0, 0.15), arch = 0.35 + 0.3 * any(3);
  [[0, 0.7], [0.18, 1], [0.42, 0.95], [0.6, arch], [0.72, arch], [0.86, 0.9], [1, 0.75]].forEach(([at, share]) => weight.addColorStop(at, `rgba(0,0,0,${kind === "toe" ? 0.95 : share})`));
  pen.fillStyle = weight;
  pen.fill();
  pen.globalCompositeOperation = "destination-out";                                                 // grains and small flakes of dust that stayed
  for (let k = 0; k < 420; k += 1) {
    const big = any(k + 900) > 0.93;
    pen.fillStyle = `rgba(0,0,0,${0.25 + 0.65 * any(k + 300)})`;
    pen.beginPath();
    pen.ellipse((any(k + 100) - 0.5) * 0.13, (any(k + 500) - 0.5) * 0.36, (big ? 0.007 : 0.0024) * (0.5 + any(k + 700)), (big ? 0.012 : 0.003) * (0.5 + any(k + 800)), any(k + 60) * 3, 0, Math.PI * 2);
    pen.fill();
  }

  return canvas;
}
const printDict = {};
const findPrint = (kind, number) => printDict[`${kind}${number}`] ??= drawPrint(kind, number + (kind === "toe" ? 50 : 1));

function pressStep(pen, {x, z, angle = 0, side = 1, size = 1, kind = "flat", seen = 1}) {
  if (seen <= 0) { return; }
  const wide = PRINT_SIZE * size * DETAIL, number = Math.floor(noise(x * 13.1 + z * 7.7) * PRINT_KINDS);
  pen.save();
  pen.translate(...spotOf(x, z));
  pen.rotate(angle + 0.24 * (noise(x * 5.3 + z * 3.1) - 0.5));
  pen.scale(side, 1);
  pen.globalAlpha = seen;
  pen.drawImage(findPrint(kind, number), -wide / 2, -wide / 2, wide, wide);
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
async function hangCurtain(scene, {z = FLOOR.back + 0.32, colour = "#c43a26"} = {}) {
  const shape = new THREE.PlaneGeometry(9, 6, 1400, 40), place = shape.getAttribute("position"), thread = shape.getAttribute("uv"), shadeList = [];
  for (let k = 0; k < place.count; k += 1) {                                                        // folds of many widths, which drift and open a little on their way down
    const x = place.getX(k), low = 0.5 - place.getY(k) / 6, sway = 0.5 * Math.sin(low * 2.6 + x * 1.7) + 0.22 * Math.sin(low * 7 + x * 4);
    const fold = Math.sin(x * 12.5 + 1.9 * Math.sin(x * 1.9 + 0.6) + sway), crease = Math.sin(x * 29 + 2.4 * Math.sin(x * 2.7) + 1.6 * sway) * (0.4 + 0.6 * noise(Math.floor(x * 2) + 7));
    const wave = fold + 0.3 * crease;
    place.setZ(k, mix(0.08, 0.15, low) * wave + 0.05 * Math.sin(x * 3.3 + low));
    thread.setXY(k, x * 1.7, low * 6);                                                              // its weave in metres
    const depth = clamp((wave + 1.15) / 2.3), light = (0.1 + 0.9 * depth ** 1.5) * mix(0.42, 1, low ** 0.8);                                       // little light reaches the bottom of a fold, and the top hangs in the dark
    shadeList.push(light, light * (0.72 + 0.28 * depth), light * (0.6 + 0.4 * depth));
  }
  shape.setAttribute("color", new THREE.Float32BufferAttribute(shadeList, 3));
  shape.computeVertexNormals();
  const cloth = new THREE.Mesh(shape, Object.assign(await weave("velvet", colour), {vertexColors: true, envMapIntensity: 0, sheen: 0.35, sheenColor: new THREE.Color(colour), roughness: 0.85}));
  cloth.material.emissive = new THREE.Color(colour);                                                // the light that comes back from the cloth itself: warm, never the blue of a window
  cloth.material.emissiveIntensity = 0.07;
  cloth.material.emissiveMap = cloth.material.map;
  cloth.position.set(0, 2.94, z);                                                                   // its hem rests on the boards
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

// The dancer on film: a clip of her alone before plain black. The black turns see-through, so she dances on the boards herself. `tall` is how tall the clip's whole
// picture is on the stage. `track` says where her standing foot is in the picture (shares of it) at each second of the clip: the stage keeps that foot on the boards.
const FILM_WIDE = 1080, FILM_MIDDLE = 0.55;
export function findFoot(track, second) {
  const next = track.findIndex((one) => one.second >= second);
  if (next <= 0) { return track[next === 0 ? 0 : track.length - 1]; }
  const a = track[next - 1], b = track[next], part = (second - a.second) / (b.second - a.second);

  return {second, x: mix(a.x, b.x, part), y: mix(a.y, b.y, part)};
}
export const placeFoot = (foot, {wide}) => ({x: (foot.x - FILM_MIDDLE) * wide, z: 0.3 + 3.5 * (foot.y - 0.82)});
function standFilm(scene, {video, tall = 2.75, track}) {
  const share = video.videoHeight / video.videoWidth, wide = tall / share, high = Math.round(FILM_WIDE * share), print = makeCanvas(FILM_WIDE, high), soft = makeCanvas(FILM_WIDE, high);
  const pen = print.getContext("2d", {willReadFrequently: true}), softPen = soft.getContext("2d", {willReadFrequently: true});
  const edged = makeCanvas(FILM_WIDE, high), edgedPen = edged.getContext("2d"), map = toTexture(edged, true), figure = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), new THREE.MeshStandardMaterial({
    map, emissiveMap: map, color: "#6e6a64", emissive: "#fff4e4", emissiveIntensity: 1.05, transparent: true, alphaTest: 0.02, roughness: 1, envMapIntensity: 0.3, side: THREE.DoubleSide}));
  figure.customDepthMaterial = new THREE.MeshDepthMaterial({depthPacking: THREE.RGBADepthPacking, map, alphaTest: 0.5});
  const stand = new THREE.Group();                                                                  // turns at the foot, so she leans to the viewer above and keeps her length
  stand.add(figure);
  scene.add(stand);

  function cutOut(footAt) {
    pen.globalCompositeOperation = "copy";
    pen.drawImage(video, 0, 0, FILM_WIDE, high);
    softPen.filter = "blur(7px)";
    softPen.drawImage(print, 0, 0);
    const picture = pen.getImageData(0, 0, FILM_WIDE, high), dots = picture.data, wideDots = softPen.getImageData(0, 0, FILM_WIDE, high).data, countList = new Uint32Array(256);
    let all = 0;
    for (let k = 1; k < dots.length; k += 36) { if (dots[k] > 40) { countList[dots[k]] += 1; all += 1; } }
    let bright = 255;                                                                               // an old film flickers: each picture is brought to the same light
    for (let left = all * 0.1; bright > 60 && left > 0; bright -= 1) { left -= countList[bright]; }
    const gain = 214 / bright;
    for (let k = 0; k < dots.length; k += 4) {
      const lifted = dots[k + 1] * gain, round = wideDots[k + 1] * gain, light = 224 * (lifted / 214) ** 2;   // the clip comes with its dark parts lifted: here they go back
      const isNear = Math.abs((k / 4 % FILM_WIDE) / FILM_WIDE - footAt) < 0.28;                        // the film's own haze farther off is not her
      dots[k + 3] = isNear ? 255 * Math.max(clamp((lifted - 86) / 38), clamp((round - 104) / 34)) : 0;   // her dark hair and eyes stay, where light parts of her lie round them
      const shade = Math.max(light, 150 * (round / 214) ** 2);                                       // no dark line round her where the film fades into its black
      dots[k] = Math.min(255, shade * 1.02);
      dots[k + 1] = Math.min(255, shade * 0.96);
      dots[k + 2] = Math.min(255, shade * 0.87);
    }
    pen.putImageData(picture, 0, 0);
    edgedPen.globalCompositeOperation = "copy";                                                     // soft edges, as light has them
    edgedPen.filter = "blur(1.5px)";
    edgedPen.drawImage(print, 0, 0);
    map.needsUpdate = true;
  }

  return ({seen = 0, second = 0}) => {
    stand.visible = seen > 0.01;
    if (!stand.visible) { return; }
    const foot = findFoot(track, second), place = placeFoot(foot, {wide});
    cutOut(foot.x);
    figure.castShadow = seen > 0.6;
    figure.material.opacity = seen;
    figure.position.set(-place.x, (foot.y - 0.5) * tall, 0);
    stand.position.set(place.x, 0, place.z);
    stand.rotation.x = -0.22;
  };
}

// The lamp's beam, which the dust in the air shows: a cone from the lamp to its pool, faint, softest at its sides and gone before it meets the boards.
const LAMP = {aside: 0.9, high: 7.5, before: 1.3, angle: 0.15};
function makeBeam() {
  const long = Math.hypot(LAMP.aside, LAMP.high, LAMP.before), shape = new THREE.CylinderGeometry(0.12, Math.tan(LAMP.angle) * long * 0.92, long, 96, 1, true);
  shape.translate(0, long / 2, 0);

  return new THREE.Mesh(shape, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.FrontSide, uniforms: {seen: {value: 0}},
    vertexShader: "varying vec3 facing; varying vec3 away; varying float up; void main() { vec4 at = modelViewMatrix * vec4(position, 1.0); facing = normalize(normalMatrix * normal); away = normalize(-at.xyz); up = uv.y; gl_Position = projectionMatrix * at; }",
    fragmentShader: "uniform float seen; varying vec3 facing; varying vec3 away; varying float up; void main() { float middle = pow(clamp(dot(normalize(facing), normalize(away)), 0.0, 1.0), 2.4); gl_FragColor = vec4(vec3(1.0, 0.86, 0.64) * middle * seen * 0.075 * smoothstep(0.0, 0.45, up) * mix(0.35, 1.0, up), 1.0); }",
  }));
}

export async function openStage({canvas, width, height, isQuick = false, cloth = null, dancer = null, film = null, hasFrontCurtain = false, font = "serif"}) {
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

  if (hasFrontCurtain) { scene.background = new THREE.Color("#0b0908"); }                          // behind a curtain that rises the stage goes back into the dark
  else if (!cloth) { await hangCurtain(scene); }
  const front = hasFrontCurtain ? await hangCurtain(scene, {z: 2.7}) : null, frontAt = front?.position.y;
  if (front) { front.castShadow = false; }                                                         // the lamp hangs behind it
  const placeDancer = film ? standFilm(scene, film) : dancer ? await standFigure(scene, dancer) : () => {};

  const sun = new THREE.DirectionalLight("#fff0d8", 2.6), aim = new THREE.Vector3(0, 0, 0.8);        // a low light from the side, so each edge in the dust has its shade
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {left: -5, right: 5, top: 6, bottom: -5, near: 1, far: 30});
  Object.assign(sun.shadow, {bias: -0.0004, normalBias: 0.02, radius: 3});
  sun.target.position.copy(aim);
  scene.add(sun, sun.target);
  const lamp = new THREE.SpotLight("#fff0d4", 0, 0, 0.15, 0.75, 0), glow = new THREE.PointLight("#ffdcae", 0, 7, 1.6);   // the light on the dancer, and what the lit boards throw back at the curtain
  lamp.castShadow = true;
  lamp.shadow.mapSize.set(1024, 1024);
  Object.assign(lamp.shadow, {bias: -0.0004, normalBias: 0.02, radius: 5});
  const beam = makeBeam();
  scene.add(lamp, lamp.target, glow, beam);
  const lampAt = new THREE.Vector3();
  function lightPool(pool) {                                                                        // with the lamp on, the stage round it is as dim as in a theatre
    const {x = 0, z = 0, seen = 0} = pool ?? {};
    lamp.intensity = 6 * seen;
    lampAt.set(x - LAMP.aside, LAMP.high, z + LAMP.before);                                         // nearly over her, so her shadow stays small and at her feet
    lamp.target.position.set(x, 0, z);
    beam.visible = seen > 0.01;
    beam.material.uniforms.seen.value = seen * (hasFrontCurtain ? 1 : 0.3);                             // before the red curtain it shows less than before the dark
    beam.position.set(x, 0, z);
    beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), new THREE.Vector3(-LAMP.aside, LAMP.high, LAMP.before).normalize());
    glow.intensity = 1.5 * seen;
    glow.position.set(x, 0.7, z - 0.4);
    sun.intensity = mix(2.6, 0.5, seen);
    scene.environmentIntensity = mix(0.6, 0.2, seen);
  }

  const corner = colourPen.createLinearGradient(0, 0, 0, 1.5 * DETAIL);
  [[0, "#1c1814"], [0.3, "#3a332b"], [0.5, "#a79f94"], [1, "#ffffff"]].forEach(([at, shade]) => corner.addColorStop(at, shade));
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
    ringList.forEach((one) => pressRing(layerPen, one));
    stepList.forEach((one) => pressStep(layerPen, one));
    wordList.forEach((one) => pressWord(layerPen, {font, ...one}));
    colourPen.globalCompositeOperation = "source-over";
    colourPen.drawImage(boards, 0, 0);
    colourPen.drawImage(layer, 0, 0);
    colourPen.globalCompositeOperation = "multiply";                                               // it is dark where the curtain meets the boards
    colourPen.fillStyle = corner;
    colourPen.fillRect(0, 0, WIDE, TALL);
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
        lamp.position.set(lampAt.x + 0.7 * ring * Math.cos(turn), lampAt.y, lampAt.z + 0.7 * ring * Math.sin(turn));   // a lamp is as wide as a plate: soft shadows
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
export function planDance(end = {x: 0.6, z: 0.3}) {
  const stepList = [], ringList = [], trail = (part) => ({x: end.x * part - 0.95 * Math.sin(part * 6.6) * (1 - 0.35 * part), z: mix(3.3, end.z, part)}), count = 24;
  for (let k = 0; k < count; k += 1) {
    const part = k / (count - 1), here = trail(part), next = trail(part + 0.01), angle = Math.atan2(next.x - here.x, -(next.z - here.z)), side = k % 2 ? 1 : -1;
    stepList.push({x: here.x + 0.09 * side * Math.cos(angle), z: here.z + 0.09 * side * Math.sin(angle), angle, side, kind: "flat", size: 0.82});
  }
  [7, 16].forEach((after) => ringList.push({x: stepList[after].x, z: stepList[after].z, after, from: after}));

  return {stepList, ringList};
}
export const clampShare = clamp;
