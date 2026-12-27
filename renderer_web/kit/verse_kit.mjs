// A schoolroom in the morning sun (`verse_quote`, `verse_desk`, `verse_book`): what is only written lies grey on paper, and what is said aloud, or known by
// heart, rises from it as red words and stays in the air. All places are in metres, as `recital_pieces.mjs` and `verse_pieces.mjs` say.
import * as THREE from "three";
import {HDRLoader} from "three/addons/loaders/HDRLoader.js";
import {clamp, ease, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, toTexture} from "./daylight_room.mjs";
import {buildRoom, listRowPlaces, setChairs} from "./recital_pieces.mjs";
import {buildDesk, cutWord, HAND, layBook, layGrapefruit, layPencil, laySheet, loadHands, placeWords, PRINT} from "./verse_pieces.mjs";

const SHUTTER_SECONDS = 1 / 50, FULL_SAMPLES = 12, QUICK_SAMPLES = 4, NIGHT = 0.1;
// Where the desk stands: at the tall window, its sitter looking out; or before the class, turned to the chairs.
const PLACE_DICT = {window: {at: [-2.1, 0.85], turn: 0}, class: {at: [-1.2, 1.0], turn: Math.PI}};
// Where the camera can stand, seen from the desk: x to the sitter's right, y up from the floor, z towards the sitter.
export const VIEW_DICT = {
  quote: {angle: 35, from: [0, 1.95, 1.66], to: [0, 1.0, 0.0]},
  sheet: {angle: 36, from: [0.02, 1.62, 0.86], to: [0.0, 0.82, 0.05]},
  desk: {angle: 52, from: [0.05, 1.5, 1.3], to: [0.0, 1.05, -0.3]},
  air: {angle: 50, from: [0.0, 1.42, 1.42], to: [0.0, 1.27, -0.4]},
  room: {angle: 54, from: [-0.1, 1.72, 1.35], to: [0.0, 1.22, -1.4]},
};

// photo: {src, faceList, wide, tall} stands behind the lid, or null. sheet: {at, turn, wide, tall, ruleList, lineList} or book: {at, turn, lineList, restList} holds
// the written lines as `placeWords` reads them; `restList` is print that never leaves the book. airLineList: the same lines as they hang once they are said, and
// `airAt` the middle of the lowest one, seen from the desk; without them a said word only lifts off its page. props: {pencil: [x, y, turn], grapefruit: [x, y]}.
export async function openVerseRoom({canvas, width, height, isQuick = false, place, photo = null, sheet = null, book = null, props = {}, airLineList = null, airAt = [0, 1.4, 0]}) {
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(46, width / height, 0.05, 200), {at: deskAt, turn: deskTurn} = PLACE_DICT[place];
  const sky = await new HDRLoader().setDataType(THREE.FloatType).loadAsync("../../assets/book/reading-room.hdr"), dayLight = 0.62;
  sky.mapping = THREE.EquirectangularReflectionMapping;
  Object.assign(scene, {environment: new THREE.PMREMGenerator(renderer).fromEquirectangular(sky).texture, background: new THREE.Color("#eef4fb")});
  const [, lid] = await Promise.all([buildRoom(scene), buildDesk(scene, {at: deskAt, turn: deskTurn}), loadHands()]);
  await setChairs(scene, listRowPlaces());
  const selfLitList = [];
  scene.traverse(({material}) => { if (material?.isMeshBasicMaterial) { selfLitList.push({material, colour: material.color.clone()}); } });
  const fromDesk = ([x, y, z]) => new THREE.Vector3(x, y, z).applyAxisAngle(new THREE.Vector3(0, 1, 0), deskTurn).add(new THREE.Vector3(deskAt[0], 0, deskAt[1]));

  // 1. What lies on the desk.
  if (props.pencil) {
    layPencil(lid, props.pencil.slice(0, 2), props.pencil[2]);
  }
  if (props.grapefruit) {
    layGrapefruit(lid, props.grapefruit);
  }
  const print = photo && await standPhoto(lid, photo), paper = sheet && laySheet(lid, sheet), poems = book && layBook(lid, book);

  // 2. The words: each lies on its page, and has a place in the air.
  const written = [[sheet, paper, HAND], [book, poems?.page, PRINT]].find(([spec]) => spec?.lineList), wordList = [];
  if (written) {
    const [spec, page, font] = written, hangingList = airLineList && placeWords(font, airLineList), turnToView = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), deskTurn);
    scene.updateMatrixWorld(true);
    placeWords(font, spec.lineList).forEach((word, k) => {
      const group = cutWord(font, word), hanging = hangingList?.[k];
      const start = page.localToWorld(new THREE.Vector3(word.x - word.wide / 2, word.y, 0.0018)), lying = page.getWorldQuaternion(new THREE.Quaternion());
      const end = hanging && fromDesk([airAt[0] + hanging.x - hanging.wide / 2, airAt[1] + hanging.y, airAt[2] - 0.05 * hanging.line]);
      scene.add(group);
      wordList.push({...word, group, start, lying, end, upright: turnToView, grows: hanging ? hanging.size / word.size : 1, hanging});
    });
  }

  // 3. The light: the sun through the left windows, and what the pale walls throw back.
  const sun = new THREE.DirectionalLight("#fff0d6", 8.5), glow = new THREE.DirectionalLight("#fff6e8", 1.5), dome = new THREE.HemisphereLight("#fdf8ee", "#d9c3a0", 0.75);
  Object.assign(sun.shadow.camera, {left: -6, right: 6, top: 6, bottom: -6, near: 1, far: 40});
  sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow, {bias: -0.0002, normalBias: 0.004});
  sun.castShadow = true;
  sun.target.position.set(-0.6, 0, 2.6);
  glow.position.set(-3, 4, -6);
  glow.target.position.set(0, 1, 8);
  scene.add(sun, sun.target, glow, glow.target, dome);
  function setLight(night) {
    const day = mix(1, NIGHT, night);
    sun.intensity = 8.5 * mix(1, 0, night);
    glow.intensity = 1.5 * day;
    dome.intensity = 0.75 * day;
    scene.environmentIntensity = dayLight * day;
    selfLitList.forEach(({material, colour}) => material.color.copy(colour).multiplyScalar(mix(1, 0.02, night)));
    scene.background.set("#eef4fb").multiplyScalar(day);
  }

  // 4. One moment. `written` is the share of the lines a pencil has written, or `appear(k)` how far the k-th word is; `lift(k)` is how far that word has risen,
  //    `hover` how far a said word stands off its page.
  function setTo(time, {written: writtenShare = 1, appear = (k) => clamp(writtenShare * wordList.length - k), lift = () => 0, hover = 0, night = 0, closed = 0}) {
    setLight(night);
    poems?.turnTo(ease(closed));
    wordList.forEach(({group, start, lying, end, upright, grows, hanging}, k) => {
      const part = clamp(lift(k)), eased = ease(part);
      group.position.copy(start);
      group.quaternion.copy(lying);
      group.scale.setScalar(1);
      if (end) {
        group.position.lerp(end, eased);
        group.position.y += 0.09 * Math.sin(Math.PI * eased) + 0.006 * eased * Math.sin(time * 1.1 + k * 1.7);
        group.quaternion.slerp(upright, eased);
        group.scale.setScalar(mix(1, grows, eased));
      } else if (hover) {
        group.translateZ(hover * eased);
      }
      group.setLook({spoken: end ? ease(clamp(part * 4)) : eased, light: mix(1, 0.09, night), glow: eased * night * (hanging ? 1 : 0), seen: appear(k)});
    });
  }

  // 5. The views.
  const viewDict = Object.fromEntries(Object.entries(VIEW_DICT).map(([name, {angle, from, to}]) => {
    const aim = fromDesk(to), back = fromDesk(from).sub(aim), away = back.length();
    return [name, {angle, aim, back: back.normalize(), away}];
  }));
  function placeCamera({way: [first, second, part], drift = 0}) {
    const a = viewDict[first], b = viewDict[second];
    const aim = a.aim.clone().lerp(b.aim, part), back = a.back.clone().lerp(b.back, part).normalize();
    camera.fov = mix(a.angle, b.angle, part);
    camera.position.copy(aim).addScaledVector(back, a.away * (b.away / a.away) ** part * (1 - 0.05 * drift));
    camera.lookAt(aim);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
  }
  const toScreen = (point) => { const seen = point.clone().project(camera); return {x: (seen.x + 1) / 2 * width, y: (1 - seen.y) / 2 * height}; };
  const boundList = (pointList) => {
    const placeList = pointList.map(toScreen), xList = placeList.map(({x}) => x), yList = placeList.map(({y}) => y);
    return {left: Math.min(...xList), right: Math.max(...xList), top: Math.min(...yList), bottom: Math.max(...yList)};
  };

  // 6. One frame: the mean of several pictures, so shadows, edges and the camera's way are soft.
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;
  function draw(time, findState) {
    gatherer.start();
    for (let k = 0; k < count; k += 1) {
      const moment = time + ((k + 0.5) / count - 0.5) * SHUTTER_SECONDS, now = findState(moment);
      setTo(moment, now);
      placeCamera(now);
      sun.position.set(-11 + 0.3 * (noise(k) - 0.5), 9.2, 7.5 + 0.3 * (noise(k + 9) - 0.5));
      camera.setViewOffset(width, height, noise(k) - 0.5, noise(k + 0.5) - 0.5, width, height);
      gatherer.add(scene, camera, 1 / count);
    }
    gatherer.show(time);
    camera.clearViewOffset();
    const now = findState(time);
    setTo(time, now);
    placeCamera(now);
    scene.updateMatrixWorld(true);
  }

  return {
    draw,
    wordCount: wordList.length,
    // Each written line where it stands in the picture now: [{text, x, y, width, size}], x its left end and y its foot.
    listRows() {
      const rowList = [];
      wordList.forEach(({text, line, wide, size, group}) => {
        const foot = toScreen(group.localToWorld(new THREE.Vector3(0, 0, 0))), end = toScreen(group.localToWorld(new THREE.Vector3(wide, 0, 0))), top = toScreen(group.localToWorld(new THREE.Vector3(0, size, 0)));
        const row = rowList[line] ??= {text: "", x: foot.x, y: foot.y, width: 0, size: Math.abs(foot.y - top.y)};
        row.text = `${row.text} ${text}`.trim();
        row.width = end.x - row.x;
      });
      return rowList;
    },
    listFaceBoxes: () => (print?.cornerList ?? []).map(boundList),
  };
}

// The person's photo as a print that stands on the far edge of the lid and leans back to the viewer.
async function standPhoto(lid, {src, faceList = [], wide, tall}) {
  const group = new THREE.Group(), rim = 0.012, detail = 2600, room = {width: (wide - 2 * rim) * detail, height: (tall - 2 * rim) * detail}, canvas = makeCanvas(Math.round(wide * detail), Math.round(tall * detail)), pen = canvas.getContext("2d");
  const image = await loadImage(src), cut = placePhoto({image, faceList, src}, room, {leastPixels: 0.35, place: "on the desk"}), [left, top, cutWide, cutHigh] = cut;
  pen.fillStyle = "#f7f3e8";
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.imageSmoothingQuality = "high";
  pen.drawImage(image, ...cut, rim * detail, rim * detail, room.width, room.height);
  const card = new THREE.Mesh(new THREE.BoxGeometry(wide, tall, 0.004), new THREE.MeshStandardMaterial({color: "#efe9da", roughness: 0.9})), face = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), new THREE.MeshBasicMaterial({map: toTexture(canvas, true)}));
  card.position.y = tall / 2;
  card.castShadow = true;
  face.position.set(0, tall / 2, 0.0025);
  group.add(card, face);
  group.position.set(0, 0.292, 0.012);
  group.rotation.x = 1.02;
  lid.add(group);
  lid.updateWorldMatrix(true, true);
  group.updateWorldMatrix(true, true);
  const place = (u, v) => group.localToWorld(new THREE.Vector3(-wide / 2 + rim + (u * image.naturalWidth - left) / cutWide * (wide - 2 * rim), tall - rim - (v * image.naturalHeight - top) / cutHigh * (tall - 2 * rim), 0.0025));

  return {cornerList: faceList.map(({x, y, w, h}) => [place(x, y), place(x + w, y), place(x, y + h), place(x + w, y + h)])};
}

