// What stands on the table of the board game (`boardgame_kit.mjs`): a real old board, the person's paper figure on a wooden foot, the other player's
// pawn, the card with the person's words, and the rain of a storm.
import * as THREE from "three";

import {clamp, inPrint, loadImage, makeCanvas, noise, placePhoto, share, toTexture} from "./daylight_room.mjs";

export const FONT = "Playfair Display";
export const BOARD = {wide: 4.2, thick: 0.045}, FIGURE = {high: 0.6, layers: 9, thick: 0.016, foot: 0.012}, CARD = {wide: 1.1, high: 1.65, lean: 0.2};
const WOOD_FOLDER = "../../assets/book/", LEAST_BOARD_PIXELS = 1600, LEAST_FIGURE_PIXELS = 500;
const PIXELS = {wide: 1000, high: 1500, edge: 62, photo: 830, gap: 36, pad: 10}, LETTERS = {most: 200, least: 46, gap: 1.28}, WORD_SECONDS = 0.35, LEAST_PHOTO_PIXELS = 0.5;
const RAIN = {drops: 420, speed: 5.2, high: 2.6, wide: 3.2, deep: 2.6, near: 0.75, slant: 0.29};

function cast(mesh) {
  mesh.castShadow = mesh.receiveShadow = true;

  return mesh;
}

export async function buildTable(scene) {
  const loader = new THREE.TextureLoader(), [map, bumpMap, roughnessMap] = await Promise.all(["table-colour.jpg", "table-bumps.jpg", "table-shine.jpg"].map((name) => loader.loadAsync(WOOD_FOLDER + name)));
  [map, bumpMap, roughnessMap].forEach((one) => {
    one.wrapS = one.wrapT = THREE.RepeatWrapping;
    one.repeat.set(3, 3);
    one.anisotropy = 8;
  });
  map.colorSpace = THREE.SRGBColorSpace;
  const table = new THREE.Mesh(new THREE.PlaneGeometry(16, 16), new THREE.MeshStandardMaterial({map, bumpMap, roughnessMap, bumpScale: 1.3})), wall = new THREE.Mesh(new THREE.PlaneGeometry(24, 12), new THREE.MeshStandardMaterial({color: "#d9cfb8", roughness: 0.95}));
  wall.rotation.x = Math.PI / 2;
  wall.position.set(0, 4.4, 5.9);
  table.receiveShadow = wall.receiveShadow = true;
  scene.add(table, wall);
}

const toMap = (image) => Object.assign(new THREE.Texture(image), {colorSpace: THREE.SRGBColorSpace, anisotropy: 16, needsUpdate: true});

// The board as wide as BOARD.wide, in two halves with the fold between them, each lying a little uneven. Gives {high, toPlace({x, y})}: a point of the
// picture, in parts of 100 from its left and its top, on the table.
export async function buildBoard(scene, src, tool) {
  const image = await loadImage(src);
  if (Math.min(image.naturalWidth, image.naturalHeight) < LEAST_BOARD_PIXELS) {
    throw new Error(`${tool}: the picture of the board ${src} is ${image.naturalWidth} x ${image.naturalHeight}, too small to go near its fields: give one of at least ${LEAST_BOARD_PIXELS} px on its short side`);
  }
  const high = BOARD.wide * image.naturalHeight / image.naturalWidth, paper = new THREE.MeshStandardMaterial({map: toMap(image), roughness: 0.72, envMapIntensity: 0.8}), edge = new THREE.MeshStandardMaterial({color: "#5a4632", roughness: 1});
  [1, -1].forEach((side) => {
    const half = new THREE.BoxGeometry(BOARD.wide, high / 2 - 0.0008, BOARD.thick), uv = half.attributes.uv;
    for (let k = 16; k < 20; k += 1) {                                                // the upper side of the box shows its half of the picture
      uv.setY(k, uv.getY(k) / 2 + (side > 0 ? 0.5 : 0));
    }
    const mesh = cast(new THREE.Mesh(half, [edge, edge, edge, edge, paper, edge]));
    mesh.position.set(0, side * high / 4, BOARD.thick / 2 + 0.006);
    mesh.rotation.x = -side * 0.0015;
    scene.add(mesh);
  });

  return {high, toPlace: ({x, y}) => ({x: (x / 100 - 0.5) * BOARD.wide, y: (0.5 - y / 100) * high})};
}

// The dark right under a foot.
function buildContact() {
  const canvas = makeCanvas(256, 256), pen = canvas.getContext("2d"), fade = pen.createRadialGradient(128, 128, 20, 128, 128, 126);
  fade.addColorStop(0, "rgba(20,10,4,0.7)");
  fade.addColorStop(1, "rgba(20,10,4,0)");
  pen.fillStyle = fade;
  pen.fillRect(0, 0, 256, 256);

  return new THREE.Mesh(new THREE.PlaneGeometry(0.42, 0.26), new THREE.MeshBasicMaterial({map: toTexture(canvas, true), transparent: true, depthWrite: false}));
}

// The cut-out of the person on thick card, in a wooden foot. Gives {figure, contact, half}: half its width.
export async function buildFigure(scene, src, tool) {
  const image = await loadImage(src), corner = makeCanvas(1, 1), pen = corner.getContext("2d");
  if (image.naturalHeight < LEAST_FIGURE_PIXELS) {
    throw new Error(`${tool}: the figure ${src} is ${image.naturalHeight} px high, too small to stay sharp: give one of at least ${LEAST_FIGURE_PIXELS} px`);
  }
  pen.drawImage(image, 0, 0, 1, 1, 0, 0, 1, 1);
  if (pen.getImageData(0, 0, 1, 1).data[3] > 128) {
    throw new Error(`${tool}: the figure ${src} still has its background: give a .png of the person cut out, with nothing behind them`);
  }
  const print = toMap(image), figure = new THREE.Group(), wide = FIGURE.high * image.naturalWidth / image.naturalHeight;
  for (let k = 0; k < FIGURE.layers; k += 1) {                                       // the card's thickness, cut along the outline
    const isFace = k === 0 || k === FIGURE.layers - 1, material = new THREE.MeshStandardMaterial({map: print, color: isFace ? "#ffffff" : "#d9c7a4", roughness: 0.8, alphaTest: 0.5, side: THREE.DoubleSide});
    if (!isFace) {
      material.onBeforeCompile = (shader) => {
        shader.fragmentShader = shader.fragmentShader.replace("#include <map_fragment>", "#include <map_fragment>\n diffuseColor.rgb = diffuse;");
      };
    }
    const card = cast(new THREE.Mesh(new THREE.PlaneGeometry(wide, FIGURE.high), material));
    card.customDepthMaterial = new THREE.MeshDepthMaterial({depthPacking: THREE.RGBADepthPacking, map: print, alphaTest: 0.5});
    card.position.set(0, (k / (FIGURE.layers - 1) - 0.5) * FIGURE.thick, FIGURE.high / 2 + FIGURE.foot);
    card.rotation.x = Math.PI / 2;
    figure.add(card);
  }
  const wood = new THREE.MeshStandardMaterial({color: "#8a5a34", roughness: 0.55});
  [-1, 1].forEach((side) => {                                                        // two halves of wood hold the card
    const foot = cast(new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.034, 0.036), wood));
    foot.position.set(0, side * (0.017 + FIGURE.thick / 2), 0.018);
    figure.add(foot);
  });
  const contact = buildContact();
  scene.add(figure, contact);

  return {figure, contact, half: wide / 2};
}

// The other player: a turned wooden pawn, painted blue.
export function buildPawn(scene) {
  const profile = [[0, 0], [0.1, 0], [0.105, 0.02], [0.095, 0.05], [0.06, 0.075], [0.04, 0.14], [0.034, 0.22], [0.05, 0.235], [0.05, 0.25], [0.03, 0.262]].map(([wide, high]) => new THREE.Vector2(wide, high));
  for (let k = 0; k <= 16; k += 1) {
    const turn = -1.1 + (Math.PI / 2 + 1.1) * k / 16;
    profile.push(new THREE.Vector2(Math.max(0, 0.062 * Math.cos(turn)), 0.315 + 0.062 * Math.sin(turn)));
  }
  const turned = cast(new THREE.Mesh(new THREE.LatheGeometry(profile, 56), new THREE.MeshPhysicalMaterial({color: "#1f4f8f", roughness: 0.42, clearcoat: 0.6, clearcoatRoughness: 0.3}))), pawn = new THREE.Group();
  turned.rotation.x = Math.PI / 2;
  turned.scale.setScalar(1.25);
  pawn.add(turned);
  scene.add(pawn);

  return pawn;
}

// Gives fall(second, {x, y}, strength): the rain round a place of the board, from none (0) to a storm (1).
export function buildRain(scene) {
  const rain = new THREE.InstancedMesh(new THREE.BoxGeometry(0.0035, 0.0035, 0.13), new THREE.MeshBasicMaterial({color: "#dfe8ee", transparent: true, opacity: 0.55}), RAIN.drops), drop = new THREE.Object3D();
  rain.frustumCulled = false;
  scene.add(rain);

  return (second, place, strength) => {
    rain.visible = strength > 0;
    rain.count = Math.round(RAIN.drops * strength);
    for (let k = 0; k < rain.count; k += 1) {
      const up = RAIN.high - (noise(k * 1.7) * RAIN.high + second * RAIN.speed * (0.85 + 0.3 * noise(k * 2.9))) % RAIN.high;
      drop.position.set(place.x + (noise(k * 4.3) - 0.5) * RAIN.wide - RAIN.slant * up, place.y - RAIN.near + noise(k * 7.9) * RAIN.deep, up);
      drop.rotation.set(0, -RAIN.slant, 0);
      drop.updateMatrix();
      rain.setMatrixAt(k, drop.matrix);
    }
    rain.instanceMatrix.needsUpdate = true;
  };
}

export const inQuotationMarks = (words) => inPrint(`"${String(words).trim().replaceAll('"', "")}"`).split(/\s+/);

// The words in centred lines, in the largest letters that fit the box: [{text, row, x, y, size, width}].
export function layWords(pen, textList, box, tool) {
  for (let size = LETTERS.most; size >= LETTERS.least; size -= 2) {
    pen.font = `600 ${size}px "${FONT}"`;
    const rowList = [[]];
    textList.forEach((text) => {
      if (rowList.at(-1).length && pen.measureText([...rowList.at(-1), text].join(" ")).width > box.width) {
        rowList.push([]);
      }
      rowList.at(-1).push(text);
    });
    if (rowList.length * size * LETTERS.gap <= box.height && rowList.every((row) => pen.measureText(row.join(" ")).width <= box.width)) {
      return rowList.flatMap((row, k) => {
        let x = box.left + (box.width - pen.measureText(row.join(" ")).width) / 2;
        return row.map((text) => {
          const word = {text, row: k, x, y: box.top + size * (1 + k * LETTERS.gap), size, width: pen.measureText(text).width};
          x += pen.measureText(`${text} `).width;
          return word;
        });
      });
    }
  }
  throw new Error(`${tool}: the words are too long for the card under the photo: cut them to the strongest sentence`);
}

// A card of the game, folded like a tent: the person's photo is printed on it, and each word comes up at its moment ([{from}]). Gives {front, photo: {top,
// bottom}, wordList, write(second)}; `photo` is the part of the photo on the card, in shares of its height, and a word's `left`, `base` and `roomWidth` are its place on the card.
export async function buildCard(scene, {src, faceList, textList, momentList, x, y, turn}, tool) {
  const canvas = makeCanvas(PIXELS.wide, PIXELS.high), pen = canvas.getContext("2d"), {edge, gap, pad} = PIXELS, box = {width: PIXELS.wide - 2 * edge, height: PIXELS.photo}, below = edge + box.height + gap;

  // 1. what never changes: the card, its two printed lines and the photo
  pen.fillStyle = "#efe2c2";
  pen.fillRect(0, 0, PIXELS.wide, PIXELS.high);
  [["#b3322a", 26, 12], ["#c9a227", 42, 5]].forEach(([ink, inset, wide]) => {
    pen.strokeStyle = ink;
    pen.lineWidth = wide;
    pen.strokeRect(inset, inset, PIXELS.wide - 2 * inset, PIXELS.high - 2 * inset);
  });
  pen.imageSmoothingQuality = "high";
  const image = await loadImage(src), cut = placePhoto({image, faceList, src}, box, {leastPixels: LEAST_PHOTO_PIXELS, place: "on the card"});
  pen.drawImage(image, ...cut, edge, edge, box.width, box.height);
  const wordList = layWords(pen, textList, {left: edge + pad, top: below, width: box.width - 2 * pad, height: PIXELS.high - below - edge - 2 * pad}, tool), still = makeCanvas(PIXELS.wide, PIXELS.high);
  still.getContext("2d").drawImage(canvas, 0, 0);

  // 2. the two sides of the tent
  const map = toTexture(canvas, true), side = new THREE.MeshStandardMaterial({color: "#d8c7a0", roughness: 0.9}), printed = new THREE.MeshStandardMaterial({map, roughness: 0.7, envMapIntensity: 0.9}), card = new THREE.Group();
  const [front, back] = [[side, side, side, side, printed, side], side].map((material) => cast(new THREE.Mesh(new THREE.BoxGeometry(CARD.wide, CARD.high, 0.014), material)));
  [[front, -1], [back, 1]].forEach(([one, way]) => {
    one.position.set(0, way * Math.sin(CARD.lean) * CARD.high / 2, Math.cos(CARD.lean) * CARD.high / 2);
    one.rotation.x = Math.PI / 2 + way * CARD.lean;
  });
  card.add(front, back);
  card.position.set(x, y, 0.004);
  card.rotation.z = turn;
  scene.add(card);
  let shown = "";

  return {
    front, photo: {top: cut[1] / image.naturalHeight, bottom: (cut[1] + cut[3]) / image.naturalHeight},
    wordList: wordList.map((word) => ({...word, left: (word.x / PIXELS.wide - 0.5) * CARD.wide, base: (0.5 - word.y / PIXELS.high) * CARD.high, roomWidth: word.width / PIXELS.wide * CARD.wide})),
    write(second) {
      const partList = wordList.map((_, k) => clamp(share(second, momentList[k].from, momentList[k].from + WORD_SECONDS))), now = partList.map((part) => part.toFixed(2)).join();
      if (now === shown) {
        return;
      }
      shown = now;
      pen.drawImage(still, 0, 0);
      wordList.forEach(({text, x: left, y: base, size}, k) => {
        Object.assign(pen, {globalAlpha: partList[k], fillStyle: "#2b2019", font: `600 ${size}px "${FONT}"`});
        pen.fillText(text, left, base);
      });
      pen.globalAlpha = 1;
      map.needsUpdate = true;
    },
  };
}
