// A page of printed sheet music on a wooden table in daylight (`sheet_secret`, `sheet_quote`, `sheet_farewell`): a photo printed on it, staves of music, print
// that comes onto the page, and handwriting between the staves that comes up where warmth has been, or is written in ink.
import * as THREE from "three";
import {clamp, ease, lightRoom, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, share, toTexture} from "./daylight_room.mjs";
import {isRightToLeft, mirrorRow, setPenDirection} from "./right_to_left.mjs";
import {drawStaff, STAFF_HIGH} from "./sheet_music.mjs";

export {clamp, ease, mix, share};
export const PAGE = {width: 1700, height: 2380, left: 245, right: 1455};     // the page's own measure; the staves and the words keep to left and right
const SHARPNESS = 1.5;                                                       // the page's picture has this many pixels for one of its measure
const INK_LIST = {warmed: "#6b3410", written: "#1c2a4a", printed: "#1d1712"};
const WRITING = {room: 270, base: 175, slope: 90};                           // the height of a line's own picture, where its letters stand in it, and the soft edge it appears with
const CAMERA = {angle: 27, tilt: [0, -0.1728, 0.985], whole: {x: 0, y: -0.02, away: 3.47}, drift: 0.018};
const SHUTTER_SECONDS = 1 / 50;

const toWorld = (x, y) => [x / PAGE.width - 0.5, PAGE.height / PAGE.width / 2 - y / PAGE.width];
const fontOf = ({font, size}) => `${size}px "${font}"`;

// A line of handwriting as a picture of its own: no two words stand quite alike, as a hand writes them.
function paintWriting({text, size, ink, isWarmed}) {
  const canvas = makeCanvas((PAGE.right - PAGE.left + 80) * SHARPNESS, WRITING.room * SHARPNESS), pen = canvas.getContext("2d");
  pen.scale(SHARPNESS, SHARPNESS);
  pen.font = fontOf({font: "Sheet Hand", size});
  const space = pen.measureText(" ").width, isMirrored = isRightToLeft(text);
  const passList = isWarmed ? [{blur: 8, alpha: 0.3}, {blur: 0.8, alpha: 0.95}] : [{blur: 0.7, alpha: 0.95}];
  let x = 30;
  const placedList = text.split(" ").map((word, k) => {
    const seed = text.length * 3.1 + k * 7.7, grow = 1 + 0.07 * (noise(seed + 2) - 0.5), placed = {word, seed, grow, x, width: pen.measureText(word).width * grow};
    x += placed.width + space * mix(0.85, 1.25, noise(seed + 4));
    return placed;
  });
  if (isMirrored) {
    mirrorRow(placedList);
  }
  setPenDirection(pen, text);
  placedList.forEach(({word, seed, grow, x: left}) => {
    const turn = 0.028 * (noise(seed) - 0.5), up = 9 * (noise(seed + 1) - 0.5);
    pen.save();
    pen.translate(left, WRITING.base + up);
    pen.rotate(turn);
    pen.scale(grow, grow);
    passList.forEach(({blur, alpha}) => { Object.assign(pen, {filter: `blur(${blur * SHARPNESS}px)`, globalAlpha: alpha * mix(0.86, 1, noise(seed + 3)), fillStyle: ink}); pen.fillText(word, 0, 0); });
    pen.restore();
  });
  const last = isMirrored ? placedList[0] : placedList.at(-1);

  return {canvas, wide: last.x + last.width, isMirrored};
}

// The size at which a line of handwriting fills the staves' width, at most `most`.
function fitWriting(pen, text, most) {
  pen.font = fontOf({font: "Sheet Hand", size: most});

  return Math.min(most, most * (PAGE.right - PAGE.left - 70) / (pen.measureText(text).width * 1.06));
}

// Lays the sheet out and gives {draw(time, findState), findBox(box), faceBoxList, wordTop}. All places are in the page's measure.
//   photo {src, faceList, top, bottom}; staffList [{top, line}]; printList [{id, text, y, size, font?}] in the middle of the page;
//   writingList [{id, text, y, size, isWarmed}] with `y` the line the letters stand on; strikeList [{id, from, to, y}].
// `findState(moment)` gives {near: 0..1, shown: {id: 0..1}, pale: 0..1, warmth: null or {x, y, power}}.
export async function openSheet({canvas, width, height, isQuick, photo, staffList, printList = [], writingList = [], strikeList = []}) {
  await Promise.all([["Sheet Hand", "LaBelleAurore.ttf"], ["Sheet Notes", "Bravura.otf"], ["Sheet Print", "LibreCaslonText.ttf"]].map(async ([name, file]) => {
    document.fonts.add(await new FontFace(name, `url(../../assets/fonts/${file})`).load());
  }));

  // 1. What never changes on the page: the paper and the music.
  const paper = await loadImage("../../assets/book/old-paper.jpg"), base = makeCanvas(PAGE.width * SHARPNESS, PAGE.height * SHARPNESS), basePen = base.getContext("2d");
  basePen.scale(SHARPNESS, SHARPNESS);
  basePen.drawImage(paper, 0, 0, PAGE.width, PAGE.height);
  basePen.fillStyle = "rgba(255,250,238,0.3)";
  basePen.fillRect(0, 0, PAGE.width, PAGE.height);
  staffList.forEach(({top, line, isLast}) => drawStaff(basePen, {left: PAGE.left, right: PAGE.right, top, line, isLast, ink: INK_LIST.printed}));

  // 2. The photo, printed in one brown tone, whatever year it is from.
  const box = {left: PAGE.left, top: photo.top, width: PAGE.right - PAGE.left, height: photo.bottom - photo.top}, image = await loadImage(photo.src);
  const cut = placePhoto({image, faceList: photo.faceList, src: photo.src}, box, {leastPixels: 0.6, place: "on the sheet", faceAt: 0.53});     // room for the hair or a hat
  const print = makeCanvas(box.width * SHARPNESS, box.height * SHARPNESS), printPen = print.getContext("2d");
  printPen.filter = "grayscale(1) contrast(1.06) sepia(0.32)";
  printPen.imageSmoothingQuality = "high";
  printPen.drawImage(image, ...cut, 0, 0, print.width, print.height);
  const faceList = photo.faceList.map((face) => ({
    left: box.left + (face.x * image.naturalWidth - cut[0]) * box.width / cut[2], right: box.left + ((face.x + face.w) * image.naturalWidth - cut[0]) * box.width / cut[2],
    top: box.top + (face.y * image.naturalHeight - cut[1]) * box.height / cut[3], bottom: box.top + ((face.y + face.h) * image.naturalHeight - cut[1]) * box.height / cut[3]}));

  // 3. The page as it is at one moment.
  const page = makeCanvas(base.width, base.height), pen = page.getContext("2d"), texture = toTexture(page, true), mask = makeCanvas(8, 8), maskPen = mask.getContext("2d");
  const lineList = writingList.map((one) => {
    const size = fitWriting(basePen, one.text, one.size);

    const painted = paintWriting({text: one.text, size, isWarmed: one.isWarmed, ink: one.isWarmed ? INK_LIST.warmed : INK_LIST.written});
    // Arabic writing keeps to the right of the staves, where its lines start
    const x = one.x ?? (painted.isMirrored ? PAGE.right - painted.wide - 10 : undefined);

    return {...one, x, size, ...painted};
  });
  Object.assign(mask, {width: lineList[0]?.canvas.width ?? 8, height: lineList[0]?.canvas.height ?? 8});
  let paintedAs = "";
  function paintPage({shown, pale = 0}) {
    const state = JSON.stringify([shown, pale]);
    if (state === paintedAs) {
      return;
    }
    paintedAs = state;
    pen.setTransform(1, 0, 0, 1, 0, 0);
    Object.assign(pen, {globalAlpha: 1, globalCompositeOperation: "source-over"});
    pen.drawImage(base, 0, 0);
    pen.scale(SHARPNESS, SHARPNESS);
    pen.globalCompositeOperation = "multiply";
    pen.globalAlpha = 1 - 0.42 * pale;
    pen.drawImage(print, box.left, box.top, box.width, box.height);
    Object.assign(pen, {fillStyle: INK_LIST.printed, strokeStyle: INK_LIST.written, textAlign: "center", lineCap: "round"});
    printList.forEach((one) => {
      pen.globalAlpha = 0.94 * (shown[one.id] ?? 0);
      pen.font = fontOf({font: "Sheet Print", size: one.size});
      pen.fillText(one.text, (PAGE.left + PAGE.right) / 2, one.y);
    });
    lineList.forEach((one) => {
      const part = shown[one.id] ?? 0;
      if (part <= 0) {
        return;
      }
      const front = (-WRITING.slope + (one.wide + 2 * WRITING.slope) * part) * SHARPNESS, edge = WRITING.slope * SHARPNESS;
      maskPen.globalCompositeOperation = "copy";
      maskPen.drawImage(one.canvas, 0, 0);
      maskPen.globalCompositeOperation = "destination-in";
      // the line comes up from where it is started: from the right for Arabic
      const start = one.isMirrored ? (one.wide + 30) * SHARPNESS - front : front;
      const wipe = maskPen.createLinearGradient(start, 0, start + (one.isMirrored ? -edge : edge), 0);
      wipe.addColorStop(0, "rgba(0,0,0,1)");
      wipe.addColorStop(1, "rgba(0,0,0,0)");
      maskPen.fillStyle = wipe;
      maskPen.fillRect(0, 0, mask.width, mask.height);
      pen.globalAlpha = 1;
      pen.drawImage(mask, (one.x ?? PAGE.left) - 10, one.y - WRITING.base, mask.width / SHARPNESS, mask.height / SHARPNESS);
    });
    strikeList.forEach(({id, from, to, y}) => {                                                    // a line of ink through a printed word
      const part = shown[id] ?? 0;
      if (part <= 0) {
        return;
      }
      Object.assign(pen, {globalAlpha: 0.95, lineWidth: 8});
      pen.beginPath();
      pen.moveTo(from, y + 5);
      for (let step = 1; step <= 20; step += 1) {
        const at = Math.min(step / 20, part);
        pen.lineTo(mix(from, to, at), y + 5 - 13 * at + 4 * Math.sin(at * 7));
      }
      pen.stroke();
    });
    texture.needsUpdate = true;
  }

  // 4. The table, two sheets one on the other, and the light.
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(CAMERA.angle, width / height, 0.1, 30);
  const {moveSun} = await lightRoom(scene, renderer, {power: 92});
  const loadWood = async (name, isColour) => {
    const wood = await new THREE.TextureLoader().loadAsync(`../../assets/book/table-${name}.jpg`);
    Object.assign(wood, {wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 8, colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace});
    wood.repeat.set(2, 2);

    return wood;
  };
  const [map, normalMap, roughnessMap] = await Promise.all([loadWood("colour", true), loadWood("bumps", false), loadWood("shine", false)]);
  const table = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.MeshStandardMaterial({map, normalMap, roughnessMap, color: new THREE.Color(1.75, 2.15, 2.7)}));
  table.receiveShadow = true;
  scene.add(table);
  const TALL = PAGE.height / PAGE.width;
  function addPaper(print3d, {x = 0, y = 0, turn = 0, lift = 0, seed = 1}) {
    const geometry = new THREE.PlaneGeometry(1, TALL, 70, 98), place = geometry.attributes.position;
    for (let k = 0; k < place.count; k += 1) {                                                     // a used sheet: a soft swell, a fold across its middle, and corners that stand up
      const u = place.getX(k) + 0.5, v = place.getY(k) / TALL + 0.5, low = Math.max(0, u + (1 - v) - 1.6), high = Math.max(0, (1 - u) + v - 1.72);
      const swell = 0.014 * Math.sin(3.1 * u + seed) ** 2 * Math.sin(2.6 * v + seed) ** 2, fold = 0.0035 * Math.exp(-(((v - 0.5) / 0.012) ** 2));
      place.setZ(k, lift + 0.004 + swell + fold + 0.55 * low ** 2 + 0.7 * high ** 2);
    }
    geometry.computeVertexNormals();
    const sheet = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({map: print3d, roughness: 0.92, side: THREE.DoubleSide, envMapIntensity: 0.8}));
    sheet.position.set(x, y, 0);
    sheet.rotation.z = turn;
    Object.assign(sheet, {castShadow: true, receiveShadow: true});
    scene.add(sheet);
  }
  const under = makeCanvas(850, 1190), underPen = under.getContext("2d");
  underPen.drawImage(paper, 0, 0, 850, 1190);
  addPaper(toTexture(under, true), {x: 0.05, y: 0.045, turn: -0.05, seed: 2.2});
  addPaper(texture, {lift: 0.014, seed: 1});
  const lamp = new THREE.PointLight("#ff9a3c", 0, 1.5, 2);                                          // the warmth that is held over the page
  scene.add(lamp);

  // 5. The camera: close on the photo first, then the whole sheet. Close, the photo fills the frame and the face stays whole.
  const face = faceList[0], frameHigh = 2 * Math.tan((CAMERA.angle / 2) * Math.PI / 180) * PAGE.width, frameWide = frameHigh * width / height;
  const faceRoom = face ? Math.max((face.right - face.left) * 1.45 / frameWide, (face.bottom - face.top) * 1.45 / frameHigh) : 0;
  const nearAway = Math.min(CAMERA.whole.away, Math.max(0.93 * box.height / frameHigh, faceRoom)), [wideHalf, highHalf] = [nearAway * frameWide / 2, nearAway * frameHigh / 2];
  const holdIn = (at, from, to, half) => (to - from > 2 * half ? clamp(at, from + half, to - half) : (from + to) / 2);
  const nearX = holdIn(face ? (face.left + face.right) / 2 : (box.left + box.width / 2), box.left, box.left + box.width, wideHalf);
  const nearY = holdIn(face ? (face.top + face.bottom) / 2 + 0.12 * highHalf : box.top + box.height / 2, box.top, box.top + box.height, highHalf);
  const [nearWorldX, nearWorldY] = toWorld(nearX, nearY);
  function placeCamera(near, drift) {
    const x = mix(CAMERA.whole.x, nearWorldX, near), y = mix(CAMERA.whole.y, nearWorldY, near), away = CAMERA.whole.away * (nearAway / CAMERA.whole.away) ** near * (1 - CAMERA.drift * drift);
    camera.position.set(x + CAMERA.tilt[0] * away, y + CAMERA.tilt[1] * away, CAMERA.tilt[2] * away);
    camera.lookAt(x, y, 0);
    camera.updateMatrixWorld();
  }
  const project = (x, y) => {
    const at = new THREE.Vector3(...toWorld(x, y), 0.02).project(camera);

    return [(at.x + 1) / 2 * width, (1 - at.y) / 2 * height];
  };

  // 6. One frame: the mean of several pictures, so shadows, edges and the camera's way are soft.
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? 4 : 14;
  function draw(time, findState) {
    const now = findState(time);
    paintPage(now);
    lamp.intensity = now.warmth ? 0.62 * now.warmth.power : 0;
    if (now.warmth) {
      const [x, y] = toWorld(now.warmth.x, now.warmth.y);
      lamp.position.set(x, y, 0.3);
    }
    gatherer.start();
    for (let k = 0; k < count; k += 1) {
      const {near, drift} = findState(time + ((k + 0.5) / count - 0.5) * SHUTTER_SECONDS);
      placeCamera(near, drift);
      moveSun(k, count);
      camera.setViewOffset(width, height, noise(k) - 0.5, noise(k + 0.5) - 0.5, width, height);
      gatherer.add(scene, camera, 1 / count);
    }
    gatherer.show(time);
    camera.clearViewOffset();
    placeCamera(now.near, now.drift);
  }
  // Where a box of the page stands in the frame at the last drawn moment.
  const findBox = ({left, right, top, bottom}) => {
    const cornerList = [project(left, top), project(right, top), project(left, bottom), project(right, bottom)], xList = cornerList.map(([x]) => x), yList = cornerList.map(([, y]) => y);

    return {left: Math.min(...xList), right: Math.max(...xList), top: Math.min(...yList), bottom: Math.max(...yList)};
  };
  const measurePrint = (one) => { basePen.font = fontOf({font: "Sheet Print", size: one.size}); return basePen.measureText(one.text).width; };
  const boxDict = Object.fromEntries([
    ...printList.map((one) => { const half = measurePrint(one) / 2, middle = (PAGE.left + PAGE.right) / 2; return [one.id, {left: middle - half, right: middle + half, top: one.y - 0.76 * one.size, bottom: one.y + 0.2 * one.size}]; }),
    ...lineList.map((one) => [one.id, {left: (one.x ?? PAGE.left) + 20, right: (one.x ?? PAGE.left) - 10 + one.wide, top: one.y - 0.62 * one.size, bottom: one.y + 0.24 * one.size}])]);

  return {draw, findBox, boxDict, listFaceBoxes: () => faceList.map(findBox)};
}

// The words of the page once more, unseen, at the same place: the page's checks read them and a click in the studio finds its line.
export function addSheetTexts({kit, parent, sheet, textList}) {
  const lineList = textList.map(({id, text, field}) => {
    const line = Object.assign(document.createElement("div"), {className: "sheet-words", textContent: text});
    Object.assign(line.style, {position: "absolute", whiteSpace: "pre", color: "transparent", lineHeight: "1", visibility: "hidden", fontFamily: '"Sheet Print"', transformOrigin: "0 0"});
    parent.appendChild(line);
    kit.registerText(id, line);

    return {id, line, field};
  });

  return (isShown) => lineList.forEach(({id, line, field}) => {
    const box = sheet.findBox(sheet.boxDict[id]), isUp = isShown(id);
    line.style.fontSize = `${box.bottom - box.top}px`;
    line.style.transform = "none";
    Object.assign(line.style, {left: `${box.left}px`, top: `${box.top}px`, visibility: isUp ? "visible" : "hidden"});
    line.style.transform = `scaleX(${(box.right - box.left) / Math.max(1, line.offsetWidth)})`;
    kit.markField(line, isUp ? field : null, field);
  });
}

// How far print has come onto the page, and how far a hand or the warmth has come along a line.
export const PRINT_SECONDS = 0.45;
export const OPEN_SECONDS = 2.2;
export const comePrint = (moment, start) => ease(share(moment, start, start + PRINT_SECONDS));
export {STAFF_HIGH};
