// Real playing cards on a cloth in the daylight of a tall window, for the templates of the card look. A card carries a photo, words that come up in
// ink while they are spoken, or nothing; it is dealt, turned over, spread with others and taken away. Each frame is the mean of several pictures
// (`daylight_room.mjs`). The picture depends on the time alone.
import * as THREE from "three";
import {MOVE_SECONDS} from "./card_plan.mjs";
import {clamp, ease, inPrint, lightRoom, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, share, smoothNoise, toTexture} from "./daylight_room.mjs";

const FONT = "Libre Caslon Text", FONT_FILE = "../../assets/fonts/LibreCaslonText.ttf";
const PRINT = {width: 1000, height: 1400, corner: 62};      // the pixels of one card's face
const CARD = {width: 1, height: 1.4, thick: 0.007};
const GRID = {columns: 18, rows: 24};
const PHOTO = {left: 62, top: 62, corner: 26};              // the photo's edge inside the card's white rim
const INK = "#1d1a18", RED = "#b3241f", STOCK = "#fbf8ef";
const FULL_SAMPLES = 20, QUICK_SAMPLES = 3, SHUTTER = 0.5 / 30, LENS = 0.016;
const VIEW_SECONDS = 1.4;                                   // the camera takes this long from one view to the next
const LEAST_PRINT_PIXELS = 0.4;                             // photo pixels per pixel of the card's face: under it a print is soft on the screen

// ---------- the print ----------
const SUIT_SHAPES = {
  heart: "M0,-22 C-16,-52 -56,-44 -52,-8 C-50,16 -18,34 0,56 C18,34 50,16 52,-8 C56,-44 16,-52 0,-22 Z",
  diamond: "M0,-56 C12,-32 26,-14 42,0 C26,14 12,32 0,56 C-12,32 -26,14 -42,0 C-26,-14 -12,-32 0,-56 Z",
  spade: "M0,-56 C16,-32 52,-14 52,14 C52,40 22,44 8,26 C10,42 16,50 24,56 L-24,56 C-16,50 -10,42 -8,26 C-22,44 -52,40 -52,14 C-52,-14 -16,-32 0,-56 Z",
  club: "M0,-56 C24,-56 32,-28 16,-12 C40,-22 56,-4 52,14 C48,36 20,40 7,20 C9,40 15,50 24,56 L-24,56 C-15,50 -9,40 -7,20 C-20,40 -48,36 -52,14 C-56,-4 -40,-22 -16,-12 C-32,-28 -24,-56 0,-56 Z",
};
const isRed = (suit) => suit === "heart" || suit === "diamond";
function drawSuit(pen, suit, x, y, size) {
  pen.save();
  pen.translate(x, y);
  pen.scale(size / 112, size / 112);
  pen.fillStyle = isRed(suit) ? RED : INK;
  pen.fill(new Path2D(SUIT_SHAPES[suit]));
  pen.restore();
}
// Rank and suit in two corners, each on a white tab cut into the photo, as the court cards have them.
function drawIndex(pen, {rank, suit, textList = []}) {
  if (!rank) {
    return;
  }
  for (const half of textList.length ? [0] : [0, 1]) {                                              // words need the foot of the card

    pen.save();
    if (half) {
      pen.translate(PRINT.width, PRINT.height);
      pen.rotate(Math.PI);
    }
    pen.fillStyle = STOCK;
    pen.beginPath();
    pen.roundRect(0, 0, 186, 300, [PRINT.corner, 0, 30, 0]);
    pen.fill();
    Object.assign(pen, {fillStyle: isRed(suit) ? RED : INK, font: `700 ${rank.length > 1 ? 104 : 128}px "${FONT}"`, textAlign: "center"});
    pen.fillText(rank, 104, 158);
    drawSuit(pen, suit, 104, 226, 86);
    pen.restore();
  }
}
function layInk(pen, words, box, sizes) {
  for (let size = sizes.most; size >= sizes.least; size -= 2) {
    pen.font = `500 ${size}px "${FONT}"`;
    const gap = pen.measureText(" ").width, rowList = [[]];
    let used = 0;
    for (const text of words.map(inPrint)) {
      const width = pen.measureText(text).width;
      if (used && used + width > box.width) {
        rowList.push([]);
        used = 0;
      }
      rowList.at(-1).push({text, width});
      used += width + gap;
    }
    const step = size * 1.34, high = rowList.length * step;
    if (high > box.height || rowList.some((row) => row.length === 1 && row[0].width > box.width)) {
      continue;
    }
    rowList.forEach((row, k) => {
      let x = box.left + (box.width - row.reduce((sum, one) => sum + one.width + gap, -gap)) / 2;
      row.forEach((one) => { Object.assign(one, {row: k, x, y:box.top + (box.height - high) / 2 + step * k + size, size}); x += one.width + gap; });
    });
    return rowList.flat();
  }
  throw new Error(`the words "${words.slice(0, 8).join(" ")} ..." are too long for one card: give a part of them to a card of its own`);
}
// The back of the deck: fine red lines woven round a keyhole.
function printBack() {
  const canvas = makeCanvas(PRINT.width, PRINT.height), pen = canvas.getContext("2d");
  roundCard(pen);
  pen.fillStyle = "#a32c27";
  pen.beginPath();
  pen.roundRect(56, 56, PRINT.width - 112, PRINT.height - 112, 30);
  pen.fill();
  pen.clip();
  pen.lineWidth = 2.6;
  for (const [cx, cy, most, leaves, tone] of [[500, 700, 420, 12, "rgba(255,246,232,0.8)"], [56, 56, 330, 8, "rgba(255,238,220,0.55)"], [944, 56, 330, 8, "rgba(255,238,220,0.55)"],
                                              [56, 1344, 330, 8, "rgba(255,238,220,0.55)"], [944, 1344, 330, 8, "rgba(255,238,220,0.55)"]]) {
    pen.strokeStyle = tone;
    for (let ring = 0; ring < 16; ring += 1) {
      pen.beginPath();
      for (let k = 0; k <= 720; k += 1) {
        const turn = k / 360 * Math.PI, far = most * (0.34 + 0.66 * ring / 15) * (0.86 + 0.14 * Math.cos(leaves * turn + ring * 0.42));
        pen.lineTo(cx + far * Math.cos(turn), cy + far * Math.sin(turn));
      }
      pen.stroke();
    }
  }
  pen.fillStyle = "#a32c27";
  pen.beginPath();
  pen.arc(500, 700, 150, 0, 7);
  pen.fill();
  pen.lineWidth = 9;
  pen.strokeStyle = STOCK;
  pen.stroke();
  pen.fillStyle = STOCK;
  pen.beginPath();
  pen.arc(500, 668, 44, 0, 7);
  pen.fill();
  pen.beginPath();
  pen.moveTo(482, 690);
  pen.lineTo(518, 690);
  pen.lineTo(540, 784);
  pen.lineTo(460, 784);
  pen.fill();
  pen.lineWidth = 7;
  pen.strokeRect(80, 80, PRINT.width - 160, PRINT.height - 160);

  return toTexture(canvas, true);
}
function roundCard(pen) {
  pen.beginPath();
  pen.roundRect(0, 0, PRINT.width, PRINT.height, PRINT.corner);
  pen.fillStyle = STOCK;
  pen.fill();
}
// The linen press of a good card: tiny dents in rows, seen only where the light glances off.
function pressLinen() {
  const canvas = makeCanvas(500, 700), pen = canvas.getContext("2d");
  pen.fillStyle = "rgb(150,112,0)";
  pen.fillRect(0, 0, 500, 700);
  for (let y = 0; y < 700; y += 4) {
    for (let x = 0; x < 500; x += 4) {
      pen.fillStyle = (x / 4 + y / 4) % 2 ? "rgb(158,108,0)" : "rgb(138,120,0)";
      pen.fillRect(x, y, 3, 3);
    }
  }
  return toTexture(canvas, false);
}
function placePhoto({image, faceList, src}, box) {
  const scale = Math.max(box.width / image.naturalWidth, box.height / image.naturalHeight), wide = box.width / scale, high = box.height / scale, face = faceList[0];
  if (1 / scale < LEAST_PRINT_PIXELS) {
    throw new Error(`the photo ${src} is ${image.naturalWidth} x ${image.naturalHeight}, too small to stay sharp on a card: choose one of at least `
                    + `${Math.ceil(box.width * LEAST_PRINT_PIXELS)} x ${Math.ceil(box.height * LEAST_PRINT_PIXELS)}`);
  }
  const left = face ? clamp((face.x + face.w / 2) * image.naturalWidth - wide / 2, 0, image.naturalWidth - wide) : (image.naturalWidth - wide) / 2;
  const top = face ? clamp((face.y + face.h / 2) * image.naturalHeight - high * 0.4, 0, image.naturalHeight - high) : (image.naturalHeight - high) * 0.3;

  return [left, top, wide, high];
}
async function printFace(card) {
  const still = makeCanvas(PRINT.width, PRINT.height), pen = still.getContext("2d");
  roundCard(pen);
  const wide = PRINT.width - 2 * PHOTO.left, words = card.textList || [], photoHigh = words.length ? card.photoHeight || 760 : PRINT.height - 2 * PHOTO.top;
  if (card.src) {
    const box = {width: wide, height: photoHigh}, image = await loadImage(card.src);
    pen.save();
    pen.beginPath();
    pen.roundRect(PHOTO.left, PHOTO.top, wide, photoHigh, PHOTO.corner);
    pen.clip();
    pen.imageSmoothingQuality = "high";
    pen.drawImage(image, ...placePhoto({image, faceList: card.faceList || [], src: card.src}, box), PHOTO.left, PHOTO.top, wide, photoHigh);
    pen.restore();
    pen.strokeStyle = "rgba(60,44,30,0.55)";
    pen.lineWidth = 3;
    pen.stroke();
  }
  if (!card.src && !words.length) {                                                                // an empty card keeps its printed line
    pen.strokeStyle = "rgba(150,132,104,0.75)";
    pen.lineWidth = 4;
    pen.beginPath();
    pen.roundRect(PHOTO.left, PHOTO.top, wide, PRINT.height - 2 * PHOTO.top, PHOTO.corner);
    pen.stroke();
  }
  drawIndex(pen, card);
  const top = card.src ? PHOTO.top + photoHigh + 26 : 300;
  const wordList = words.length ? layInk(pen, words, {left: 96, top, width: PRINT.width - 192, height: PRINT.height - top - (card.src ? 84 : 300)}, {most: 92, least: 52}) : [];
  const live = wordList.length ? makeCanvas(PRINT.width, PRINT.height) : still;                    // only a card with words is drawn anew
  if (wordList.length) {
    live.getContext("2d").drawImage(still, 0, 0);
  }

  return {still, live, wordList, texture: toTexture(live, true), key: ""};
}
// Ink that rises out of the paper: a word is first a pale stain, then it is there.
function drawInk(face, momentList, time) {
  const reached = face.wordList.map((_, k) => (momentList ? share(time, momentList[k].from - 0.12, momentList[k].from + 0.45) : 1)), key = reached.map((one) => one.toFixed(2)).join(" ");
  if (face.key === key) {
    return;
  }
  face.key = key;
  const pen = face.live.getContext("2d");
  pen.drawImage(face.still, 0, 0);
  face.wordList.forEach((word, k) => {
    if (reached[k] <= 0) {
      return;
    }
    pen.save();
    Object.assign(pen, {font: `500 ${word.size}px "${FONT}"`, fillStyle: word.isStrong ? RED : INK, globalAlpha: ease(reached[k]), filter: `blur(${(9 * (1 - reached[k]) + 0.5).toFixed(1)}px)`});
    pen.fillText(word.text, word.x, word.y);
    pen.restore();
  });
  face.texture.needsUpdate = true;
}

// ---------- the cards as things ----------
function outline() {
  const list = [], round = PRINT.corner / PRINT.width, x = CARD.width / 2 - round, y = CARD.height / 2 - round;
  [[x, y, 0], [-x, y, 1], [-x, -y, 2], [x, -y, 3]].forEach(([cx, cy, quarter]) => {
    for (let k = 0; k <= 8; k += 1) {
      const turn = (quarter + k / 8) * Math.PI / 2;
      list.push([cx + round * Math.cos(turn), cy + round * Math.sin(turn)]);
    }
  });
  return [...list, list[0]];
}
const OUTLINE = outline();
// A card bends round its long axis like a sheet round a wide pipe, and keeps its width.
function bendPoint(u, v, side, bend) {
  const turn = u * bend, x = Math.abs(bend) < 1e-4 ? u : Math.sin(turn) / bend, z = Math.abs(bend) < 1e-4 ? 0 : (1 - Math.cos(turn)) / bend;

  return [x - side * Math.sin(turn) * CARD.thick / 2, v, z + side * Math.cos(turn) * CARD.thick / 2];
}
function makeCard(scene, back, linen) {
  const sheet = () => new THREE.PlaneGeometry(CARD.width, CARD.height, GRID.columns, GRID.rows);
  const paper = (extra) => new THREE.MeshPhysicalMaterial({roughness: 1, roughnessMap: linen, bumpMap: linen, bumpScale: 0.35, envMapIntensity: 0.8, specularIntensity: 0.35, clearcoat: 0.1, clearcoatRoughness: 0.4, alphaTest: 0.5, ...extra});
  const front = new THREE.Mesh(sheet(), paper({side: THREE.FrontSide})), rear = new THREE.Mesh(sheet(), paper({side: THREE.BackSide, map: back}));
  const print = rear.geometry.attributes.uv;
  for (let k = 0; k < print.count; k += 1) {
    print.setX(k, 1 - print.getX(k));                                                              // the back is read from behind
  }
  const rim = new THREE.BufferGeometry(), face = [];
  OUTLINE.forEach((_, k) => { if (k) { face.push(2 * k - 2, 2 * k, 2 * k - 1, 2 * k - 1, 2 * k, 2 * k + 1); } });
  rim.setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array(OUTLINE.length * 6), 3));
  rim.setIndex(face);
  const edge = new THREE.Mesh(rim, new THREE.MeshStandardMaterial({color: "#e6dfcf", roughness: 0.9, side: THREE.DoubleSide}));
  const group = new THREE.Group();
  group.add(front, rear, edge);
  [front, rear, edge].forEach((mesh) => Object.assign(mesh, {castShadow: true, receiveShadow: true, frustumCulled: false}));
  scene.add(group);
  let shaped = NaN;

  return {group, front, setBend(bend) {
    if (Math.abs(bend - shaped) < 1e-5) {
      return;
    }
    shaped = bend;
    [[front, 1], [rear, -1]].forEach(([mesh, side]) => {
      const place = mesh.geometry.attributes.position;
      for (let row = 0, k = 0; row <= GRID.rows; row += 1) {
        for (let column = 0; column <= GRID.columns; column += 1, k += 1) {
          place.setXYZ(k, ...bendPoint((column / GRID.columns - 0.5) * CARD.width, (0.5 - row / GRID.rows) * CARD.height, side, bend));
        }
      }
      place.needsUpdate = true;
      mesh.geometry.computeVertexNormals();
    });
    const place = rim.attributes.position;
    OUTLINE.forEach(([u, v], k) => { place.setXYZ(2 * k, ...bendPoint(u, v, 1, bend)); place.setXYZ(2 * k + 1, ...bendPoint(u, v, -1, bend)); });
    place.needsUpdate = true;
    rim.computeVertexNormals();
  }};
}

// ---------- how a card moves ----------
// A pose: {x, y, turn: in the table's plane, over: 0 face up, pi face down, level: how many cards lie under it}.
const levelHeight = (level) => (level + 0.6) * CARD.thick * 1.25;
function mixPose(from, to, part) {
  return Object.fromEntries(Object.keys(to).map((key) => [key, mix(from[key], to[key], part)]));
}
function findPose(card, time) {
  const move = card.moveList.findLast((one) => time >= one.from);
  if (!move) {
    return null;
  }
  const part = clamp((time - move.from) / (move.seconds || MOVE_SECONDS[move.kind])), {start, end} = move;
  if (part >= 1) {
    return move.kind === "take" ? null : {...end, z: levelHeight(end.level), bend: card.warp};
  }
  if (move.kind === "deal") {
    // thrown low over the cloth: fast at first, turning, then it slides to a stop
    const way = 1 - (1 - part) ** 2.6, fall = 1 - ease(share(part, 0, 0.62));
    return {...mixPose(start, end, way), z: levelHeight(end.level) + 0.34 * fall, bend: card.warp + 0.5 * Math.sin(Math.PI * share(part, 0, 0.7))};
  }
  if (move.kind === "turn") {
    const way = ease(part), over = mix(start.over, end.over, way), up = Math.sin(Math.PI * way);
    return {...mixPose(start, end, way), over, z: levelHeight(end.level) + CARD.width / 2 * Math.abs(Math.sin(over)) + 0.12 * up, bend: card.warp - 0.85 * up};
  }
  const way = ease(part), up = Math.sin(Math.PI * way);
  return {...mixPose(start, end, way), z: mix(levelHeight(start.level), levelHeight(end.level), way) + (move.kind === "take" ? 0.9 * way * way : 0.05 * up), bend: card.warp + 0.25 * up};
}

// ---------- the table ----------
function addCloth(scene, tone) {
  const colour = makeCanvas(1024, 1024), pen = colour.getContext("2d"), bumps = makeCanvas(1024, 1024), low = bumps.getContext("2d");
  pen.fillStyle = tone;
  pen.fillRect(0, 0, 1024, 1024);
  low.fillStyle = "#808080";
  low.fillRect(0, 0, 1024, 1024);
  for (let k = 0; k < 150000; k += 1) {                                                             // short wool hairs lying every way
    const x = noise(k) * 1024, y = noise(k + 0.37) * 1024, turn = noise(k * 1.9) * 7, long = 4 + 7 * noise(k * 2.7), light = noise(k * 4.1);
    [[pen, light > 0.5 ? `rgba(255,255,244,${0.07 * light})` : `rgba(24,34,24,${0.07 * (1 - light)})`], [low, light > 0.5 ? "rgba(255,255,255,0.12)" : "rgba(0,0,0,0.12)"]].forEach(([one, ink]) => {
      Object.assign(one, {strokeStyle: ink, lineWidth: 1});
      one.beginPath();
      one.moveTo(x, y);
      one.quadraticCurveTo(x + long * Math.cos(turn) * 0.5 + 3 * (light - 0.5), y + long * Math.sin(turn) * 0.5, x + long * Math.cos(turn + 0.5), y + long * Math.sin(turn + 0.5));
      one.stroke();
    });
  }
  const [map, bumpMap] = [toTexture(colour, true), toTexture(bumps, false)];
  [map, bumpMap].forEach((texture) => { texture.wrapS = texture.wrapT = THREE.RepeatWrapping; texture.repeat.set(9, 9); });
  const cloth = new THREE.Mesh(new THREE.PlaneGeometry(9, 9), new THREE.MeshStandardMaterial({map, bumpMap, bumpScale: 1.6, roughness: 1, envMapIntensity: 0.7}));
  cloth.receiveShadow = true;
  scene.add(cloth);
}

// cardList: [{id, src?, faceList?, rank?, suit?, textList?, momentList?, moveList: [{kind, from, start, end, seconds?}]}]; viewList: [{from, x, y, far}] (the camera's places).
export async function openCards({canvas, width, height, cardList: specList, viewList, dimList = [], cloth = "#8fa08c", isQuick = false}) {
  document.fonts.add(await new FontFace(FONT, `url(${FONT_FILE})`, {weight: "400 700"}).load());
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(27, width / height, 0.1, 30);
  const {sun, moveSun} = await lightRoom(scene, renderer, {target: [0.05, 0.1, 0], power: 105, angle: 0.52});
  addCloth(scene, cloth);
  const full = {sun: sun.intensity, room: scene.environmentIntensity};
  // The day goes and comes back: 1 is full light, 0 the last light of an evening.
  function setLight(time) {
    const part = dimList.reduce((now, {from, to, seconds}) => mix(now, to, ease(share(time, from, from + seconds))), 1);
    sun.intensity = full.sun * mix(0.03, 1, part);
    scene.environmentIntensity = full.room * mix(0.16, 1, part);
  }
  const back = printBack(), linen = pressLinen(), cardList = [];
  for (const [k, spec] of specList.entries()) {
    const face = await printFace(spec), thing = makeCard(scene, back, linen);
    thing.front.material.map = face.texture;
    cardList.push({...spec, face, thing, warp: 0.05 * (noise(k * 9.1) - 0.3)});
  }
  function setCards(time) {
    for (const card of cardList) {
      const pose = findPose(card, time), {group} = card.thing;
      group.visible = pose !== null;
      if (pose) {
        card.thing.setBend(pose.bend);
        group.position.set(pose.x, pose.y, pose.z);
        group.rotation.set(0, 0, 0);
        group.rotateZ(pose.turn);
        group.rotateY(pose.over);
      }
    }
  }
  function setCamera(time, lensX, lensY) {
    const {x, y, far} = viewList.slice(1).reduce((at, view) => {                                      // a view that comes while the camera is still on its way takes over from there
      const part = ease(share(time, view.from, view.from + VIEW_SECONDS));
      return {x: mix(at.x, view.x, part), y: mix(at.y, view.y, part), far: mix(at.far, view.far, part)};
    }, viewList[0]);
    camera.position.set(x + 0.012 * Math.sin(time * 0.43) + lensX * LENS, y - 0.36 * far + 0.012 * Math.sin(time * 0.37) + lensY * LENS, 0.93 * far - 0.02 * smoothNoise(time * 0.2));
    camera.lookAt(x + 0.006 * Math.sin(time * 0.31), y, 0);
  }
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES, golden = Math.PI * (3 - Math.sqrt(5));

  // Where a point of a card's face stands in the frame at a moment: {x, y} in the frame's pixels.
  function findOnScreen(card, time, printX, printY) {
    const pose = findPose(card, time), x = (printX / PRINT.width - 0.5) * CARD.width, y = (0.5 - printY / PRINT.height) * CARD.height;
    setCamera(time, 0, 0);
    camera.clearViewOffset();
    camera.updateMatrixWorld();
    const place = new THREE.Vector3(pose.x + x * Math.cos(pose.turn) - y * Math.sin(pose.turn), pose.y + x * Math.sin(pose.turn) + y * Math.cos(pose.turn), pose.z).project(camera);

    return {x: (place.x + 1) / 2 * width, y: (1 - place.y) / 2 * height};
  }
  // The printed lines of a card and its corners where they stand while it lies: {rowList: [{text, x, y, width, size}], box: {left, top, right, bottom}}.
  function placeCard(id, time) {
    const card = cardList.find((one) => one.id === id), {wordList} = card.face, rowList = [];
    for (let row = 0; wordList.some((word) => word.row === row); row += 1) {
      const words = wordList.filter((word) => word.row === row), last = words.at(-1), from = findOnScreen(card, time, words[0].x, words[0].y), to = findOnScreen(card, time, last.x + last.width, last.y);
      rowList.push({text: words.map((word) => word.text).join(" "), x: from.x, y: from.y, width: to.x - from.x, size: last.size * (to.x - from.x) / (last.x + last.width - words[0].x)});
    }
    const cornerList = [[0, 0], [PRINT.width, 0], [0, PRINT.height], [PRINT.width, PRINT.height]].map(([x, y]) => findOnScreen(card, time, x, y));
    const [across, down] = [cornerList.map((one) => one.x), cornerList.map((one) => one.y)];

    return {rowList, box: {left: Math.min(...across), top: Math.min(...down), right: Math.max(...across), bottom: Math.max(...down)}};
  }
  // The cards on the cloth at a moment: [{id, isMoving, isFaceDown, box}].
  function readTable(time) {
    return cardList.filter((card) => findPose(card, time)).map((card) => {
      const {kind, from, seconds, end} = card.moveList.findLast((one) => time >= one.from), pose = findPose(card, time);
      return {id: card.id, isMoving: time < from + (seconds || MOVE_SECONDS[kind]), isFaceDown: end.over > 1, isOff: Math.abs(pose.x) > 1.5 && Math.abs(pose.y) > 3 || Math.abs(pose.x) > 3, box: placeCard(card.id, time).box};
    });
  }

  return {placeCard, readTable, draw(time) {
    cardList.forEach((card) => { if (card.face.wordList.length) { drawInk(card.face, card.momentList, time); } });
    setLight(time);
    gatherer.start();
    for (let k = 0; k < count; k += 1) {
      const ring = Math.sqrt((k + 0.5) / count);
      setCards(time + (k / count - 0.5) * SHUTTER);
      setCamera(time, ring * Math.cos(k * golden), ring * Math.sin(k * golden));
      camera.setViewOffset(width, height, noise(k * 3.1) - 0.5, noise(k * 5.7) - 0.5, width, height);
      moveSun(k, count);
      gatherer.add(scene, camera, 1 / count);
    }
    gatherer.show(time);
  }};
}
