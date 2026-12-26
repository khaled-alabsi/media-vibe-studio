// What stands in the room of the medals (`medal_kit.mjs`): a show case of wood and blue velvet on a table, the person's photo and their words in it, gold
// medals on silk ribbons, the melting pot, and the silver coins. x to the right, y away from the viewer, z up from the table.
import * as THREE from "three";

import {FONT, layWords} from "./boardgame_pieces.mjs";
import {clamp, ease, loadImage, makeCanvas, mix, noise, placePhoto, share, smoothNoise, toTexture} from "./daylight_room.mjs";

export const CASE = {wide: 2.5, high: 3.5, deep: 0.3, frame: 0.13, back: 0.6}, MEDAL = {radius: 0.17, thick: 0.034, ribbon: 0.3, size: 1.5}, FALL_SECONDS = 1.1;
const WOOD_FOLDER = "../../assets/book/", SWING = {seconds: 2.2, turn: 0.5, beat: 5.2}, COME = {seconds: 0.5, far: 1.6, high: 0.3}, GOLD = "#e8b04a", SILVER = "#c9ccd1", RELIEF_PX = 512;
const PHOTO = {wide: 1.7, high: 1.9, edge: 26, pixels: 1000, least: 0.5}, WORDS = {wide: 1.9, high: 1, pixels: 1400, pad: 62}, WORD_SECONDS = 0.35;
const LETTER_TURN = {step: 0.215, most: 5}, SILK = {red: ["#6d1420", "#c9b98f", "#6d1420"], green: ["#123f2a", "#a8832c", "#123f2a"], blue: ["#1b3566", "#b9ad94", "#1b3566"], white: ["#b9ad94", "#1b3566", "#b9ad94"]};

function setShadows(...meshList) {
  meshList.forEach((mesh) => { mesh.castShadow = mesh.receiveShadow = true; });
}

// The table and the wall behind it. Gives makeWood(repeat): the dark wood of the case's frame.
export async function buildRoom(scene) {
  const loader = new THREE.TextureLoader(), [map, bumpMap, roughnessMap] = await Promise.all(["table-colour.jpg", "table-bumps.jpg", "table-shine.jpg"].map((name) => loader.loadAsync(WOOD_FOLDER + name)));
  [map, bumpMap, roughnessMap].forEach((one) => {
    one.wrapS = one.wrapT = THREE.RepeatWrapping;
    one.anisotropy = 8;
  });
  map.colorSpace = THREE.SRGBColorSpace;
  const turnTo = (one, repeat) => { const copy = one.clone(); copy.repeat.set(...repeat); return copy; };
  const table = new THREE.Mesh(new THREE.PlaneGeometry(24, 8), new THREE.MeshStandardMaterial({map: turnTo(map, [4.5, 1.5]), bumpMap: turnTo(bumpMap, [4.5, 1.5]), roughnessMap: turnTo(roughnessMap, [4.5, 1.5]), bumpScale: 1.3}));
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(40, 14), new THREE.MeshStandardMaterial({color: "#ddd3bd", roughness: 0.95}));
  table.position.y = -2.4;
  wall.rotation.x = Math.PI / 2;
  wall.position.set(0, 1.5, 5);
  setShadows(table, wall);
  scene.add(table, wall);

  return (repeat) => new THREE.MeshStandardMaterial({map: turnTo(map, repeat), bumpMap: turnTo(bumpMap, repeat), roughnessMap: turnTo(roughnessMap, repeat), bumpScale: 0.8, color: "#c98d5c"});
}

// Dark blue velvet: a nap of short strokes, lighter where it is brushed the other way.
function makeVelvet() {
  const canvas = makeCanvas(1024, 1024), pen = canvas.getContext("2d");
  pen.fillStyle = "#1d2f55";
  pen.fillRect(0, 0, 1024, 1024);
  for (let k = 0; k < 90000; k += 1) {
    pen.fillStyle = noise(k * 1.3) > 0.5 ? "rgba(255,255,255,0.04)" : "rgba(0,0,0,0.1)";
    pen.fillRect(noise(k * 3.7) * 1024, noise(k * 5.9) * 1024, 1.4, 4);
  }
  const map = toTexture(canvas, true);

  return new THREE.MeshPhysicalMaterial({map, bumpMap: map, bumpScale: 0.6, roughness: 1, sheen: 0.7, sheenColor: new THREE.Color("#6f8cc4"), sheenRoughness: 0.5});
}

// The open show case, standing on the table. Gives its group: x from its middle, z from the lower edge of its velvet.
export function buildCase(scene, makeWood) {
  const group = new THREE.Group(), {wide, high, deep, frame} = CASE, back = new THREE.Mesh(new THREE.BoxGeometry(wide, high, 0.05), makeVelvet());
  back.rotation.x = Math.PI / 2;
  back.position.set(0, 0, high / 2);
  setShadows(back);
  group.add(back);
  [[wide + 2 * frame, frame, 0, -frame / 2, [2, 0.2]], [wide + 2 * frame, frame, 0, high + frame / 2, [2, 0.2]], [frame, high, -(wide + frame) / 2, high / 2, [0.2, 2]], [frame, high, (wide + frame) / 2, high / 2, [0.2, 2]]].forEach(([across, up, x, z, repeat]) => {
    const beam = new THREE.Mesh(new THREE.BoxGeometry(across, deep, up), makeWood(repeat));
    beam.position.set(x, -deep / 2 + 0.03, z);
    setShadows(beam);
    group.add(beam);
  });
  group.position.set(0, CASE.back, CASE.frame);
  scene.add(group);

  return group;
}

// A sheet of card on the velvet with a picture on its front. Gives the front.
function buildSheet(group, {wide, high, z, texture}) {
  const card = new THREE.Mesh(new THREE.BoxGeometry(wide, 0.02, high), new THREE.MeshStandardMaterial({color: "#d9ccb0", roughness: 0.9})), front = new THREE.Mesh(new THREE.PlaneGeometry(wide, high), new THREE.MeshStandardMaterial({map: texture, color: "#c4beb2", roughness: 0.7}));
  front.rotation.x = Math.PI / 2;
  front.position.y = -0.0115;
  front.receiveShadow = true;
  card.add(front);
  card.position.set(0, -0.05, z);
  setShadows(card);
  group.add(card);

  return front;
}

// The person's photo as a print with a pale edge. Gives {top, bottom, left, right}: the part of the photo it shows, in shares of its size.
export async function buildPhoto(group, {src, faceList}) {
  const canvas = makeCanvas(PHOTO.pixels, Math.round(PHOTO.pixels * PHOTO.high / PHOTO.wide)), pen = canvas.getContext("2d"), {edge} = PHOTO, box = {width: canvas.width - 2 * edge, height: canvas.height - 2 * edge};
  const image = await loadImage(src), cut = placePhoto({image, faceList, src}, box, {leastPixels: PHOTO.least, place: "in the case"});
  pen.fillStyle = "#efe6d2";
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.imageSmoothingQuality = "high";
  pen.drawImage(image, ...cut, edge, edge, box.width, box.height);
  buildSheet(group, {wide: PHOTO.wide, high: PHOTO.high, z: CASE.high - 0.2 - PHOTO.high / 2, texture: toTexture(canvas, true)});

  return {top: cut[1] / image.naturalHeight, bottom: (cut[1] + cut[3]) / image.naturalHeight, left: cut[0] / image.naturalWidth, right: (cut[0] + cut[2]) / image.naturalWidth};
}

// The printed card under the photo: each word comes up at its moment ([{from}]). Gives {front, wordList, write(second)}; a word's `left`, `base` and
// `roomWidth` are its place on the card.
export function buildWords(group, {textList, momentList}, tool) {
  const canvas = makeCanvas(WORDS.pixels, Math.round(WORDS.pixels * WORDS.high / WORDS.wide)), pen = canvas.getContext("2d"), {pad} = WORDS;
  const wordList = layWords(pen, textList, {left: pad, top: pad - 14, width: canvas.width - 2 * pad, height: canvas.height - 2 * pad + 28}, tool), map = toTexture(canvas, true), front = buildSheet(group, {wide: WORDS.wide, high: WORDS.high, z: 0.2 + WORDS.high / 2, texture: map});
  let shown = "";

  return {
    front,
    wordList: wordList.map((word) => ({...word, left: (word.x / canvas.width - 0.5) * WORDS.wide, base: (0.5 - word.y / canvas.height) * WORDS.high, roomWidth: word.width / canvas.width * WORDS.wide})),
    write(second) {
      const partList = wordList.map((_, k) => clamp(share(second, momentList[k].from, momentList[k].from + WORD_SECONDS))), now = partList.map((part) => part.toFixed(2)).join();
      if (now === shown) {
        return;
      }
      shown = now;
      Object.assign(pen, {globalAlpha: 1, fillStyle: "#efe4cc", strokeStyle: "#a57c2c", lineWidth: 7});
      pen.fillRect(0, 0, canvas.width, canvas.height);
      pen.strokeRect(24, 24, canvas.width - 48, canvas.height - 48);
      wordList.forEach(({text, x, y, size}, k) => {
        Object.assign(pen, {globalAlpha: partList[k], fillStyle: "#241c16", font: `600 ${size}px "${FONT}"`});
        pen.fillText(text, x, y);
      });
      map.needsUpdate = true;
    },
  };
}

// ---------- medals ----------
const SIGN_PAINTER_DICT = {
  target(pen) {
    [130, 88, 46].forEach((radius) => { pen.beginPath(); pen.arc(0, 0, radius, 0, Math.PI * 2); pen.stroke(); });
    pen.beginPath();
    pen.arc(0, 0, 14, 0, Math.PI * 2);
    pen.fill();
  },
  rifles(pen) {
    [-1, 1].forEach((side) => {
      pen.save();
      pen.rotate(side * 0.72);
      pen.fillRect(-10, -140, 20, 195);
      pen.beginPath();
      [[-12, 50], [12, 50], [32, 138], [-26, 144]].forEach(([x, y]) => pen.lineTo(x, y));
      pen.closePath();
      pen.fill();
      pen.restore();
    });
  },
  star(pen) {
    pen.beginPath();
    for (let k = 0; k < 10; k += 1) {
      const reach = k % 2 ? 56 : 138, turn = k * Math.PI / 5;
      pen.lineTo(reach * Math.sin(turn), -reach * Math.cos(turn));
    }
    pen.closePath();
    pen.fill();
  },
  laurel(pen) {
    for (let k = 0; k < 22; k += 1) {
      const turn = 0.45 + (k % 11) * 0.24, side = k < 11 ? 1 : -1;
      pen.save();
      pen.rotate(Math.PI - side * turn);
      pen.translate(0, -130);
      pen.rotate(side * 0.9);
      pen.beginPath();
      pen.ellipse(0, 0, 13, 34, 0, 0, Math.PI * 2);
      pen.fill();
      pen.restore();
    }
    pen.font = `700 170px "${FONT}"`;
    pen.fillText("1", 0, 10);
  },
};

// What stands out of a medal or a coin: its sign, and words round it over three dots. White is high.
function paintRelief({sign, name}) {
  const canvas = makeCanvas(RELIEF_PX, RELIEF_PX), pen = canvas.getContext("2d"), letterList = [...name.toUpperCase()], step = Math.min(LETTER_TURN.step, LETTER_TURN.most / letterList.length);
  pen.fillStyle = "#4a4a4a";
  pen.fillRect(0, 0, RELIEF_PX, RELIEF_PX);
  pen.translate(RELIEF_PX / 2, RELIEF_PX / 2);
  Object.assign(pen, {strokeStyle: "#fff", fillStyle: "#fff", lineWidth: 12, font: `700 46px "${FONT}"`, textAlign: "center", textBaseline: "middle"});
  [238, 168].forEach((radius) => { pen.beginPath(); pen.arc(0, 0, radius, 0, Math.PI * 2); pen.stroke(); });
  letterList.forEach((letter, k) => {
    pen.save();
    pen.rotate((k - (letterList.length - 1) / 2) * step);
    pen.fillText(letter, 0, -203);
    pen.restore();
  });
  [-1, 0, 1].forEach((k) => {
    pen.beginPath();
    pen.arc(203 * Math.sin(k * 0.17), 203 * Math.cos(k * 0.17), 9, 0, Math.PI * 2);
    pen.fill();
  });
  SIGN_PAINTER_DICT[sign](pen);

  return toTexture(canvas, false);
}

// A struck disc of metal that stands upright and faces the viewer: {disc, materialList}.
function buildDisc(spec, colour, size) {
  const relief = paintRelief(spec), metal = {color: colour, metalness: 1, envMapIntensity: 2}, face = new THREE.MeshPhysicalMaterial({...metal, roughness: 0.36, bumpMap: relief, bumpScale: 7}), side = new THREE.MeshPhysicalMaterial({...metal, roughness: 0.3});
  const {radius, thick} = MEDAL, plate = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, thick, 72), [side, face, face]), rim = new THREE.Mesh(new THREE.TorusGeometry(radius, 0.012, 14, 90), side), disc = new THREE.Group();
  plate.rotation.y = Math.PI / 2;                                                     // the relief stands upright
  rim.rotation.x = Math.PI / 2;
  setShadows(plate, rim);
  disc.add(plate, rim);
  disc.scale.setScalar(size);

  return {disc, materialList: [face, side]};
}

function makeSilk(colourList) {
  const canvas = makeCanvas(256, 256), pen = canvas.getContext("2d"), wide = 256 / colourList.length;
  colourList.forEach((colour, k) => {
    pen.fillStyle = colour;
    pen.fillRect(k * wide, 0, wide + 1, 256);
  });
  for (let k = 0; k < 256; k += 2) {
    pen.fillStyle = k % 4 ? "rgba(255,255,255,0.05)" : "rgba(0,0,0,0.12)";
    pen.fillRect(0, k, 256, 1);
  }

  return new THREE.MeshPhysicalMaterial({map: toTexture(canvas, true), roughness: 0.75, sheen: 0.25, sheenColor: new THREE.Color("#ffffff"), side: THREE.DoubleSide});
}

// spec: {x, z, sign, name, silk, from, leaves}: the medal is hung on its pin at `from`, swings until it is still, and at `leaves` its disc falls from the
// ribbon to `rest` in the pot. Gives {disc, materialList, rest, step(time)}.
export function buildMedal(scene, group, spec, rest) {
  const {size} = MEDAL, {disc, materialList} = buildDisc(spec, GOLD, size), {radius, ribbon} = MEDAL, hanging = new THREE.Group(), silk = new THREE.Mesh(new THREE.PlaneGeometry(0.17, ribbon, 1, 8), makeSilk(SILK[spec.silk])), hook = new THREE.Object3D();
  const gold = new THREE.MeshPhysicalMaterial({color: GOLD, metalness: 1, roughness: 0.3, envMapIntensity: 1.8}), bar = new THREE.Mesh(new THREE.BoxGeometry(0.23, 0.026, 0.05), gold), ring = new THREE.Mesh(new THREE.TorusGeometry(0.032, 0.008, 10, 30), gold);
  silk.rotation.x = Math.PI / 2;
  silk.position.set(0, 0, -ribbon / 2);
  ring.rotation.y = Math.PI / 2;
  ring.position.set(0, -0.008, -ribbon - 0.012);
  hook.position.set(0, -0.012, -ribbon - 0.035 - radius);
  setShadows(silk, bar, ring);
  hanging.add(silk, bar, ring, hook);
  hanging.scale.setScalar(size);
  group.add(hanging);
  scene.add(disc);
  const start = new THREE.Vector3(), startTurn = new THREE.Quaternion(), restTurn = new THREE.Quaternion().setFromEuler(new THREE.Euler(...rest.turn));

  return {disc, materialList, rest, step(time) {
    const after = time - spec.from, come = ease(clamp(after / COME.seconds + 1)), swing = after > 0 ? SWING.turn * Math.exp(-after * 3 / SWING.seconds) * Math.sin(after * SWING.beat) : 0;
    hanging.visible = disc.visible = after > -COME.seconds;
    hanging.position.set(spec.x, -0.075 - COME.far * (1 - come), spec.z + COME.high * (1 - come));
    hanging.rotation.y = 0.35 * swing + 0.012 * Math.sin(time * 1.1 + spec.x * 9);
    hanging.updateWorldMatrix(true, true);
    hook.getWorldPosition(start);
    hook.getWorldQuaternion(startTurn);
    const part = share(time, spec.leaves, spec.leaves + FALL_SECONDS), along = ease(part);
    disc.position.set(mix(start.x, rest.x, along), mix(start.y, rest.y, along), mix(start.z, rest.z, along) + 0.9 * Math.sin(Math.PI * part) * (1 - 0.4 * part));
    disc.quaternion.slerpQuaternions(startTurn, restTurn, along);
  }};
}

// ---------- the melting pot ----------
function makeClay() {
  const soot = makeCanvas(1024, 512), pen = soot.getContext("2d");
  pen.fillStyle = "#77706a";
  pen.fillRect(0, 0, 1024, 512);
  for (let k = 0; k < 9000; k += 1) {
    const high = noise(k * 2.3);
    pen.fillStyle = noise(k * 7.7) > 0.45 ? `rgba(20,17,15,${0.1 * high})` : "rgba(214,200,180,0.05)";
    pen.beginPath();
    pen.arc(noise(k * 1.9) * 1024, 512 - high * 512, 1 + 7 * noise(k * 3.1) ** 2, 0, Math.PI * 2);
    pen.fill();
  }
  const map = toTexture(soot, true);

  return new THREE.MeshStandardMaterial({map, bumpMap: map, bumpScale: 1.5, roughness: 0.95, side: THREE.DoubleSide});
}

// Liquid gold: brighter veins in a darker skin that drifts.
function makeMolten() {
  const skin = makeCanvas(1024, 1024), pen = skin.getContext("2d");
  pen.fillStyle = "#b4b4b4";
  pen.fillRect(0, 0, 1024, 1024);
  pen.filter = "blur(14px)";
  for (let k = 0; k < 90; k += 1) {
    const from = noise(k) * 6.3;
    pen.strokeStyle = k % 3 ? "rgba(70,70,70,0.5)" : "rgba(255,255,255,0.75)";
    pen.lineWidth = 6 + 26 * noise(k * 4.1);
    pen.beginPath();
    pen.arc(512 + 90 * (noise(k * 1.7) - 0.5), 512 + 90 * (noise(k * 2.9) - 0.5), 30 + 480 * noise(k * 3.3), from, from + 0.7 + 2 * noise(k * 5.3));
    pen.stroke();
  }
  const map = toTexture(skin, false);

  return new THREE.MeshPhysicalMaterial({color: "#d98a1c", metalness: 0.85, roughness: 0.2, bumpMap: map, bumpScale: 2, emissive: "#ff6a08", emissiveMap: map, emissiveIntensity: 0, envMapIntensity: 1.8});
}

// The pot is set down at `from`; the medals in it turn red, sink and run together from `melts` to `isMolten`. Gives step(time), to run after the medals'.
export function buildPot(scene, {from, melts, isMolten, x, y}, medalList) {
  const profile = [[0, 0], [0.42, 0], [0.47, 0.03], [0.6, 0.36], [0.68, 0.66], [0.7, 0.72], [0.67, 0.74], [0.62, 0.7], [0.54, 0.38], [0.42, 0.1], [0, 0.08]].map(([wide, high]) => new THREE.Vector2(wide, high));
  const pot = new THREE.Group(), clay = new THREE.Mesh(new THREE.LatheGeometry(profile, 96), makeClay()), molten = new THREE.Mesh(new THREE.CircleGeometry(1, 96), makeMolten()), glow = new THREE.PointLight("#ff8a2a", 0, 5, 2);
  clay.rotation.x = Math.PI / 2;
  setShadows(clay);
  glow.position.set(0, 0, 0.95);
  pot.add(clay, molten, glow);
  scene.add(pot);
  const cold = new THREE.Color(GOLD), warm = new THREE.Color("#ff5a14"), {size} = MEDAL;

  return (time) => {
    const come = ease(share(time, from - 0.6, from)), heat = share(time, melts, mix(melts, isMolten, 0.55)), sink = ease(share(time, mix(melts, isMolten, 0.35), isMolten)), cool = share(time, isMolten + 1.5, isMolten + 6);
    pot.visible = come > 0;
    pot.position.set(x, y - 0.5 * (1 - come), 1.6 * (1 - come));
    medalList.forEach(({disc, materialList, rest}, k) => {
      if (sink > 0) {
        disc.position.z = rest.z - (0.16 + 0.03 * k) * sink;
        disc.visible = sink < 1;
      }
      disc.scale.set(size * (1 + 0.12 * sink), size * (1 - 0.5 * sink), size * (1 + 0.12 * sink));
      materialList.forEach((one) => {
        one.emissive = warm;
        one.emissiveIntensity = 1.1 * heat ** 2;
        one.color.lerpColors(cold, warm, 0.35 * heat);
        if (one.bumpMap) {
          one.bumpScale = 7 * (1 - sink);
        }
      });
    });
    const high = mix(0.14, 0.52, sink);
    molten.visible = sink > 0;
    molten.position.z = high;
    molten.scale.setScalar((high < 0.38 ? 0.42 + (high - 0.1) * 0.43 : 0.54 + (high - 0.38) * 0.25) + 0.005);    // the inside of the pot at this height
    molten.rotation.z = 0.12 * time;
    molten.material.emissiveIntensity = 0.95 * heat * (1 - 0.6 * cool);
    glow.intensity = 6 * heat ** 2 * (1 - 0.8 * cool) * (0.92 + 0.08 * smoothNoise(time * 7));
  };
}

// Where the k-th medal comes to rest in the pot: the first in the middle, the others leaning round it.
export function findRest(pot, k) {
  const turn = k * 2.39996, out = k ? 0.3 : 0;

  return {x: pot.x + out * Math.cos(turn), y: pot.y + out * Math.sin(turn), z: 0.42 + 0.05 * k, turn: [-Math.PI / 2 + 0.35 * Math.cos(turn), 0.35 * Math.sin(turn * 1.7), turn * 0.6]};
}

// Silver coins fall on the table before the pot, one after the other ([{x, y, turn, from}]), each with a small bounce. Gives step(time).
export function buildCoins(scene, {name, coinList}) {
  const madeList = coinList.map(({x, y, turn, from}) => {
    const {disc} = buildDisc({sign: "laurel", name}, SILVER, 1.05), holder = new THREE.Group();
    disc.rotation.x = -Math.PI / 2;
    holder.add(disc);
    holder.position.set(x, y, 0);
    scene.add(holder);
    return {holder, turn, from};
  });

  return (time) => madeList.forEach(({holder, turn, from}) => {
    const after = time - from, fall = share(after, 0, 0.4), landed = after - 0.4, bounce = landed > 0 ? 0.1 * Math.abs(Math.sin(landed * 9)) * Math.exp(-landed * 6) : 0;
    holder.visible = after > 0;
    holder.position.z = 0.022 + 1.7 * (1 - fall ** 2) + bounce;
    holder.rotation.set(0.5 * (1 - fall) + bounce * 1.6, 0.7 * (1 - fall) - bounce, turn);
  });
}
