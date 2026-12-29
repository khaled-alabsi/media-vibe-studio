// What is put down beside the gramophone (`gramophone_kit.mjs`): a record's sleeve with a photo of the singer, a name or their words under it, and a
// telegram that lies down on the still record.
import * as THREE from "three";

import {cast, DISC, FONT, standard} from "./gramophone_machine.mjs";
import {ease, inPrint, loadImage, makeCanvas, mix, noise, placePhoto, share, toTexture} from "./daylight_room.mjs";
import {inGuillemets, isRightToLeft, mirrorRow, setPenDirection} from "./right_to_left.mjs";

export const COME_SECONDS = 0.7, LAY_SECONDS = 1, GO_SECONDS = 0.6;                  // a sleeve is set down, a telegram laid down, and both are taken away in this long
const SLEEVE = {wide: 1.15, high: 1.62, lean: 0.13, thick: 0.022, x: -0.42, y: -1.5, turn: 0.1}, WIRE = {wide: 1.25, high: 0.79};
const PIXELS = {wide: 1000, high: 1409, edge: 58, photoOverWords: 800, nameRoom: 120}, WIRE_PIXELS = {wide: 1200, high: 760, first: 270, step: 112, size: 66};
const PAPER_LIST = [["#cdb48a", "#3a2417"], ["#c9a48c", "#3a2417"], ["#4a4038", "#cbb894"]];                // the sleeves' papers, one after the other, each with its ink
const LEAST_PHOTO_PIXELS = 0.35, LETTERS = {most: 200, least: 50, gap: 1.28}, WORD_SECONDS = 0.35;

// The words in centred lines, in the largest letters that fit the box: [{text, row, x, y, size, width}].
function layWords(pen, textList, box, tool) {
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
      const isMirrored = isRightToLeft(textList.join(" "));
      return rowList.flatMap((row, k) => {
        let x = box.left + (box.width - pen.measureText(row.join(" ")).width) / 2;
        const placedList = row.map((text) => {
          const word = {text, row: k, x, y: box.top + size * (1 + k * LETTERS.gap), size, width: pen.measureText(text).width};
          x += pen.measureText(`${text} `).width;
          return word;
        });
        if (isMirrored) {
          mirrorRow(placedList);
        }
        return placedList;
      });
    }
  }
  throw new Error(`${tool}: the words are too long for the sleeve they stand on: cut them to the strongest sentence`);
}

function paintPaper(pen, paper, ink, seed) {
  pen.fillStyle = paper;
  pen.fillRect(0, 0, PIXELS.wide, PIXELS.high);
  for (let k = 0; k < 500; k += 1) {
    pen.fillStyle = noise(k + seed) > 0.5 ? "rgba(255,245,220,0.05)" : "rgba(80,50,20,0.045)";
    pen.fillRect(noise(k * 1.9) * PIXELS.wide, noise(k * 2.3) * PIXELS.high, 40 * noise(k * 3.1), 3);
  }
  pen.strokeStyle = ink;
  pen.lineWidth = 5;
  pen.strokeRect(24, 24, PIXELS.wide - 48, PIXELS.high - 48);
}

// {src, faceList, name?, textList?, momentList?}: with a textList each word comes up at its moment ([{from}]). Gives {corners, half, wordList, write(second), move(second, from, to)}.
export async function buildSleeve(scene, {src, faceList, name = "", textList = [], momentList = []}, number, tool) {
  const {edge} = PIXELS, canvas = makeCanvas(PIXELS.wide, PIXELS.high), pen = canvas.getContext("2d"), image = await loadImage(src), [paper, ink] = PAPER_LIST[number % PAPER_LIST.length];
  const box = {width: PIXELS.wide - 2 * edge, height: textList.length ? PIXELS.photoOverWords : PIXELS.high - 2 * edge - (name ? PIXELS.nameRoom : 0)}, below = edge + box.height + 26;

  // 1. what never changes: the paper, the photo and the name
  paintPaper(pen, paper, ink, number);
  pen.imageSmoothingQuality = "high";
  pen.drawImage(image, ...placePhoto({image, faceList, src}, box, {leastPixels: LEAST_PHOTO_PIXELS, place: "on the sleeve"}), edge, edge, box.width, box.height);
  pen.fillStyle = ink;
  if (name) {
    Object.assign(pen, {textAlign: "center", font: `700 74px "${FONT}"`});
    pen.fillText(name, PIXELS.wide / 2, PIXELS.high - 72, box.width);
    pen.textAlign = "left";
  }
  const wordList = textList.length ? layWords(pen, textList, {left: edge, top: below, width: box.width, height: PIXELS.high - below - edge}, tool) : [];
  const still = makeCanvas(PIXELS.wide, PIXELS.high);
  still.getContext("2d").drawImage(canvas, 0, 0);
  setPenDirection(pen, textList.join(" "));

  // 2. the sleeve leans back a little, as against a stand
  const map = toTexture(canvas, true), side = standard({color: paper, roughness: 0.9}), group = new THREE.Group();
  const front = cast(new THREE.Mesh(new THREE.BoxGeometry(SLEEVE.wide, SLEEVE.high, SLEEVE.thick), [side, side, side, side, standard({map, roughness: 0.78}), side]));
  front.position.z = SLEEVE.high / 2 * Math.cos(SLEEVE.lean) + 0.004;
  front.rotation.x = Math.PI / 2 - SLEEVE.lean;
  group.rotation.z = SLEEVE.turn;
  group.add(front);
  scene.add(group);
  let shown = "";

  return {
    group, corners: front, half: [SLEEVE.wide / 2, SLEEVE.high / 2], wordList: wordList.map((word) => ({...word, left: (word.x / PIXELS.wide - 0.5) * SLEEVE.wide, base: (0.5 - word.y / PIXELS.high) * SLEEVE.high, roomWidth: word.width / PIXELS.wide * SLEEVE.wide})),
    write(second) {
      const partList = wordList.map((_, k) => share(second, momentList[k].from, momentList[k].from + WORD_SECONDS)), now = partList.map((part) => part.toFixed(2)).join();
      if (now === shown) {
        return;
      }
      shown = now;
      pen.drawImage(still, 0, 0);
      wordList.forEach(({text, x, y, size}, k) => {
        Object.assign(pen, {globalAlpha: partList[k], fillStyle: ink, font: `600 ${size}px "${FONT}"`});
        pen.fillText(text, x, y);
      });
      pen.globalAlpha = 1;
      map.needsUpdate = true;
    },
    // It is set down from above the picture, and taken away the same way.
    move(second, from, to) {
      const down = ease(share(second, from, from + COME_SECONDS)), gone = ease(share(second, to, to + GO_SECONDS));
      group.visible = second > from && gone < 1;
      group.position.set(SLEEVE.x, SLEEVE.y - 0.25 * (1 - down) - 0.3 * gone, 3.4 * (1 - down) + 3.6 * gone);
      front.rotation.y = 0.1 * (1 - down);
    },
  };
}

export const inQuotationMarks = (words) => (isRightToLeft(words) ? inGuillemets(words) : inPrint(`"${String(words).trim().replaceAll('"', "")}"`)).split(/\s+/);

// A telegram that was folded and lies uneven on the record. {lines}. Gives the same parts as a sleeve.
export function buildTelegram(scene, {lines}) {
  const canvas = makeCanvas(WIRE_PIXELS.wide, WIRE_PIXELS.high), pen = canvas.getContext("2d"), middle = WIRE_PIXELS.wide / 2;
  pen.fillStyle = "#e2c887";
  pen.fillRect(0, 0, WIRE_PIXELS.wide, WIRE_PIXELS.high);
  pen.fillStyle = "#33261a";
  pen.textAlign = "center";
  pen.font = `600 64px "${FONT}"`;
  pen.fillText("TELEGRAM", middle, 110);
  pen.fillRect(60, 144, WIRE_PIXELS.wide - 120, 6);
  pen.font = `700 ${WIRE_PIXELS.size}px "Courier New", monospace`;
  lines.forEach((line, k) => pen.fillText(line, middle, WIRE_PIXELS.first + k * WIRE_PIXELS.step, WIRE_PIXELS.wide - 120));

  const sheet = new THREE.PlaneGeometry(WIRE.wide, WIRE.high, 40, 26), place = sheet.attributes.position;
  for (let k = 0; k < place.count; k += 1) {
    const across = place.getX(k), up = place.getY(k);
    place.setZ(k, 0.05 * Math.abs(up) + 0.02 * Math.sin(across * 5 + up * 3) + 0.05 * Math.max(0, across - 0.35));
  }
  sheet.computeVertexNormals();
  const mesh = cast(new THREE.Mesh(sheet, standard({map: toTexture(canvas, true), roughness: 0.85, side: THREE.DoubleSide})));
  scene.add(mesh);

  return {
    group: mesh, corners: mesh, half: [WIRE.wide / 2, WIRE.high / 2], wordList: [], write() {},
    move(second, from, to) {
      const down = ease(share(second, from, from + LAY_SECONDS)), gone = ease(share(second, to, to + GO_SECONDS));
      mesh.visible = second > from && gone < 1;
      mesh.position.set(-0.08, mix(-1.5, -0.3, down) - 1.5 * gone, DISC.z + 0.06 + 0.9 * (1 - down) + 1.2 * gone);
      mesh.rotation.set(0.35 * (1 - down), 0.2 * (1 - down), 0.05 + 0.3 * (1 - down));
    },
  };
}
