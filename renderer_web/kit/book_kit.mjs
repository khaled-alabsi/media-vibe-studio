// An old open book on a wooden table in the daylight of a tall window, for the templates of the book look (`book_quote`, `book_pages`).
// Each page holds photos laid in as real prints and words in book type; pages turn and tear as `book_paper.mjs` moves them, and a pencil line
// can run under the words of a page while the voice reads them. Each frame is the mean of several pictures (a lens with depth, a window with a
// size, an open shutter), so edges, shadows and quick movements are as soft as in a film. The picture depends on the time alone.
import * as THREE from "three";
import {clamp, ease, inPrint, lightRoom, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, share, smoothNoise, toTexture} from "./daylight_room.mjs";
import {PAGE, TEAR_FROM, TEAR_GRID, TEAR_SECONDS, TURN_GRID, TURN_SECONDS, bookHeight, flatSheet, unpackStates} from "./book_paper.mjs";
import {isRightToLeft, setPenDirection} from "./right_to_left.mjs";

const ASSETS_DIR = "../../assets/book/", FONT_FILE = "../../assets/fonts/LibreCaslonText.ttf";
const FONT = "Libre Caslon Text", ARABIC_FONT = "Inter";    // the page's own style sheet gives "Inter" its Arabic letters, which are Amiri's: a book type
export const BOOK_FONTS = `"${FONT}", "${ARABIC_FONT}"`;
const SHEET = {width: 1500, height: 2400};                  // the pixels of one printed page
const SURFACE = 0.5;                                        // the size of the maps for shine and height, as a share of the print
const FULL_SAMPLES = 20, QUICK_SAMPLES = 3;                 // the pictures one frame is the mean of: in the video, and in the Studio and the layout checks
export const TURN_LEAD_SECONDS = 1.0;                       // a page starts to turn this long before its word
const TORN_AFTER_ARRIVAL_SECONDS = 1.0;                     // a page lies open at least this long before it tears
const SHUTTER = 0.5 / 30, LENS = 0.011;
const KEPT_PAGE_COUNT = 4;                                  // the printed pages held at once: one takes about 40 MB
const INK = "#211a14";
const PRINT_AREA = {left: 158, right: 1312, last: 1930, first: 300, photoTop: 176, photoGap: 112, photoRim: 20};   // inside the part of the frame a phone shows free
const TYPE = {
  story: {most: 78, least: 62, step: 1.36, leastPhotoPx: 820},
  quote: {most: 100, least: 72, step: 1.29, leastPhotoPx: 1000},
};
const MOST_CUT_SHARE = 0.25;                                // a photo loses at most this share of its height to the page; past it the print is narrower
const LEAST_PRINT_PIXELS = 0.32;                            // photo pixels per pixel of the page, which stands at half its size on the screen: under it a print is soft

// How the paper moves, worked out once by `make_book_moves.mjs`.
const loadMove = async (name, grid) => unpackStates(new Int16Array(await new THREE.FileLoader().setResponseType("arraybuffer").loadAsync(`${ASSETS_DIR}${name}.bin`)), grid);

// ---------- the print ----------
// A word as a printer sets it; an Arabic one stands between « ».
const setInType = (text) => (isRightToLeft(text) ? text.replace(/^["“]/, "«").replace(/["”]/g, "»") : inPrint(text));
// Where a word laid from the left edge of the print stands when the line is read from the right edge.
const mirrorPlace = (x, width) => PRINT_AREA.left + PRINT_AREA.right - x - width;

// The words of a page in lines set full, as a book is, as large as they fit under the photos: {rowList, size, top} with each word's {text, x, y, width}.
// An Arabic page (`isMirrored`) is laid from its right edge.
function layWords(textList, kind, {hasPhotos, isMirrored, name}) {
  const pen = makeCanvas(8, 8).getContext("2d"), wide = PRINT_AREA.right - PRINT_AREA.left;
  const highest = hasPhotos ? PRINT_AREA.photoTop + kind.leastPhotoPx + PRINT_AREA.photoGap : PRINT_AREA.first;
  for (let size = kind.most; size >= kind.least; size -= 2) {
    pen.font = `500 ${size}px ${BOOK_FONTS}`;
    const gap = pen.measureText(" ").width, rowList = [[]];
    let used = 0;
    for (const text of textList) {
      const word = {text: setInType(text), width: pen.measureText(setInType(text)).width, size};
      if (used && used + word.width > wide) {
        rowList.push([]);
        used = 0;
      }
      rowList.at(-1).push(word);
      used += word.width + gap;
    }
    const top = PRINT_AREA.last - (rowList.length - 1) * size * kind.step;
    if (top - size * 0.8 < highest) {
      continue;
    }
    rowList.forEach((row, k) => {
      const words = row.reduce((sum, word) => sum + word.width, 0), isLast = k === rowList.length - 1;
      const space = isLast || row.length < 2 ? gap : Math.min(gap * 1.7, (wide - words) / (row.length - 1));
      let x = PRINT_AREA.left;
      for (const word of row) {
        Object.assign(word, {x: isMirrored ? mirrorPlace(x, word.width) : x, y: top + k * size * kind.step});
        x += word.width + space;
      }
    });

    return {rowList, size, top};
  }
  throw new Error(`the words of ${name} are too long for one page of the book: "${textList.join(" ").slice(0, 50)}...". Give a part of them to a page of its own`);
}

// Where a photo lies on the page and which part of it is printed: its own shape when it is wide, cut a little when it is tall, the faces whole.
function placePrint({image, faceList, src}, box) {
  const rim = PRINT_AREA.photoRim, shape = image.naturalWidth / image.naturalHeight;
  let width = box.width - 2 * rim, height = Math.min(box.height - 2 * rim, width / shape);
  if (height < width / shape * (1 - MOST_CUT_SHARE)) {
    width = height * shape / (1 - MOST_CUT_SHARE);
  }
  const scale = Math.max(width / image.naturalWidth, height / image.naturalHeight);
  if (1 / scale < LEAST_PRINT_PIXELS) {
    throw new Error(`the photo ${src} is ${image.naturalWidth} x ${image.naturalHeight}, too small to stay sharp on a page of the book: choose one of at least `
                    + `${Math.ceil(width * LEAST_PRINT_PIXELS)} x ${Math.ceil(height * LEAST_PRINT_PIXELS)}`);
  }
  const wide = width / scale, high = height / scale, face = faceList[0];
  const top = face ? clamp((face.y + face.h / 2) * image.naturalHeight - high * 0.42, 0, image.naturalHeight - high) : (image.naturalHeight - high) * 0.2;
  const left = face ? clamp((face.x + face.w / 2) * image.naturalWidth - wide / 2, 0, image.naturalWidth - wide) : (image.naturalWidth - wide) / 2;

  return {left: box.left + (box.width - width) / 2 - rim, top: box.top + (box.height - height) / 2 - rim, width: width + 2 * rim, height: height + 2 * rim, part: {left, top, wide, high}};
}

// A real print on card, laid into the page: it has an edge, a shadow, and more shine than the paper.
function drawPrint(pen, surface, image, {left, top, width, height, part}, tilt) {
  const rim = PRINT_AREA.photoRim;
  const place = (one, by) => { one.save(); one.scale(by, by); one.translate(left + width / 2, top + height / 2); one.rotate(tilt); one.translate(-width / 2, -height / 2); };
  place(pen, 1);
  pen.save();
  Object.assign(pen, {shadowColor: "rgba(45,28,12,0.55)", shadowBlur: 26, shadowOffsetX: 9, shadowOffsetY: 13, fillStyle: "#e9dfc9"});
  pen.beginPath();
  pen.roundRect(0, 0, width, height, 9);
  pen.fill();
  pen.restore();
  pen.imageSmoothingQuality = "high";
  pen.drawImage(image, part.left, part.top, part.wide, part.high, rim, rim, width - 2 * rim, height - 2 * rim);
  pen.fillStyle = "rgba(150,112,60,0.10)";                                                      // the print has yellowed a little
  pen.fillRect(rim, rim, width - 2 * rim, height - 2 * rim);
  const worn = pen.createRadialGradient(width / 2, height / 2, Math.min(width, height) * 0.42, width / 2, height / 2, Math.hypot(width, height) * 0.56);
  worn.addColorStop(0, "rgba(226,206,166,0)");
  worn.addColorStop(1, "rgba(226,206,166,0.34)");
  pen.fillStyle = worn;
  pen.fillRect(rim, rim, width - 2 * rim, height - 2 * rim);
  pen.restore();
  // green: how dull it is, red: how high it lies
  place(surface, SURFACE);
  surface.filter = "blur(1.2px)";
  surface.fillStyle = "rgb(190,165,0)";
  surface.beginPath();
  surface.roundRect(0, 0, width, height, 9);
  surface.fill();
  surface.restore();
}

// The pencil: a soft grey line with an uneven pressure, a little under the words, never quite straight; red under a word that carries the quotation.
// It runs as the words are read, so from the right on an Arabic page.
function drawPencil(pen, word, {reached, seed, isMirrored}) {
  if (reached <= 0) {
    return;
  }
  const long = word.width + 6 + (word.isJoined ? 26 : 4), drawn = long * reached, y = word.y + word.size * 0.23;
  pen.save();
  pen.globalCompositeOperation = "multiply";
  for (let way = 0; way < drawn; way += 1.5) {
    const x = isMirrored ? word.x + word.width + 6 - way : word.x - 6 + way;
    const press = 0.45 + 0.4 * smoothNoise(x * 0.021 + seed) - 0.35 * (noise(x * 3.1) > 0.8);
    pen.fillStyle = word.isStrong ? `rgba(168,40,30,${press})` : `rgba(62,60,64,${press})`;
    const thick = (word.isStrong ? 6.4 : 4.2) * (0.75 + 0.5 * smoothNoise(x * 0.013 + seed + 9));
    pen.fillRect(x, y + 5 * (smoothNoise(x * 0.0052 + word.y) - 0.5) + 1.6 * (noise(x) - 0.5), 2.2, thick);
  }
  pen.restore();
}

function drawPaper(pen, pictures) {
  pen.drawImage(pictures.paper, 0, 0, SHEET.width, SHEET.height);
  pen.globalCompositeOperation = "multiply";
  pen.globalAlpha = 0.6;
  pen.drawImage(pictures.behind, 0, 0, SHEET.width, SHEET.height);
  pen.globalAlpha = 1;
  pen.globalCompositeOperation = "source-over";
  const edge = pen.createLinearGradient(0, 0, SHEET.width, 0);                                    // old paper is browner at its edges
  [[0, "rgba(120,84,40,0.16)"], [0.1, "rgba(120,84,40,0)"], [0.9, "rgba(140,98,48,0)"], [1, "rgba(140,98,48,0.24)"]].forEach(([stop, tone]) => edge.addColorStop(stop, tone));
  pen.fillStyle = edge;
  pen.fillRect(0, 0, SHEET.width, SHEET.height);
}

// The back of a page: the words of the story, printed small from edge to edge, as the pages one does not read look.
function printBack(textList, pictures, start) {
  const canvas = makeCanvas(SHEET.width, SHEET.height), pen = canvas.getContext("2d");
  pen.translate(SHEET.width, 0);
  pen.scale(-1, 1);
  drawPaper(pen, pictures);
  const isMirrored = isRightToLeft(textList.join(" "));
  Object.assign(pen, {fillStyle: INK, font: `500 44px ${BOOK_FONTS}`, globalAlpha: 0.86});
  setPenDirection(pen, textList.join(" "));
  const gap = pen.measureText(" ").width;
  let k = start, row = [], used = 0;
  for (let y = 260; y < 2180; y += 66) {
    while (textList.length) {
      const text = textList[k % textList.length], width = pen.measureText(text).width;
      if (used + width > PRINT_AREA.right - PRINT_AREA.left) {
        break;
      }
      row.push({text, width});
      used += width + gap;
      k += 1;
    }
    const space = row.length > 1 ? (PRINT_AREA.right - PRINT_AREA.left - row.reduce((sum, word) => sum + word.width, 0)) / (row.length - 1) : gap;
    let x = PRINT_AREA.left;
    for (const {text, width} of row) {
      pen.fillText(text, isMirrored ? mirrorPlace(x, width) : x, y);
      x += width + space;
    }
    row = [];
    used = 0;
  }

  return toTexture(canvas, true);
}

// ---------- the sheets ----------
const paperMaterial = (extra) => new THREE.MeshStandardMaterial({roughness: 1, metalness: 0, envMapIntensity: 0.75, bumpScale: 2.2, ...extra});
function sheetGeometry({columns, rows}, from) {
  const geometry = new THREE.PlaneGeometry(1, 1, columns, rows), print = geometry.attributes.uv;
  for (let k = 0; k < print.count; k += 1) {
    print.setX(k, mix(from, 1, print.getX(k)));
  }

  return geometry;
}
function shapeSheet(geometry, points) {
  geometry.attributes.position.array.set(points);
  geometry.attributes.position.needsUpdate = true;
  geometry.computeVertexNormals();
}
function mixStates(stateList, time, seconds) {
  const at = clamp(time / seconds) * (stateList.length - 1), low = Math.floor(at), high = Math.min(stateList.length - 1, low + 1), part = at - low;

  return stateList[low].map((value, k) => mix(value, stateList[high][k], part));
}

// The way of a tear down the page, as shares of its width: long slow bends with finer and finer ones on them.
const TEAR_ROWS = 1200;
const TEAR_WAY = Array.from({length: TEAR_ROWS + 1}, (_, k) => {
  let x = 0.5, size = 0.034, often = 0.006;
  for (let octave = 0; octave < 7; octave += 1) {
    x += size * (smoothNoise(k * often + octave * 31) - 0.5);
    size *= 0.52;
    often *= 2.3;
  }
  return x;
});
// One half of the torn page: the print ends unevenly, and beyond it the white inside of the paper runs out in fibres.
function cutHalf(source, isRight) {
  const canvas = makeCanvas(SHEET.width, SHEET.height), pen = canvas.getContext("2d"), side = isRight ? 1 : -1;
  const cut = (shiftOf) => {
    pen.beginPath();
    pen.moveTo(isRight ? SHEET.width : 0, 0);
    TEAR_WAY.forEach((x, k) => pen.lineTo(x * SHEET.width - side * shiftOf(k), k / TEAR_ROWS * SHEET.height));
    pen.lineTo(isRight ? SHEET.width : 0, SHEET.height);
    pen.closePath();
  };
  const fibre = (k) => 5 + (isRight ? 22 : 13) * smoothNoise(k * 0.035 + (isRight ? 50 : 0)) + 5 * noise(k * 1.3);
  cut(fibre);
  pen.fillStyle = "#f4ecdc";
  pen.fill();
  for (let k = 0; k < TEAR_ROWS; k += 1) {
    const y = k / TEAR_ROWS * SHEET.height, edge = TEAR_WAY[k] * SHEET.width - side * fibre(k), long = 3 + 9 * noise(k * 5.1);
    pen.strokeStyle = `rgba(250,244,232,${0.35 + 0.5 * noise(k * 2.9)})`;
    pen.lineWidth = 1 + noise(k) * 1.2;
    pen.beginPath();
    pen.moveTo(edge + side * 4, y);
    pen.lineTo(edge - side * long, y + 7 * (noise(k * 4.4) - 0.5));
    pen.stroke();
  }
  pen.save();
  cut(() => 0);
  pen.clip();
  pen.drawImage(source, 0, 0);
  pen.restore();

  return toTexture(canvas, true);
}

// ---------- the table, the cover and the light ----------
function addBlock(scene, sideways) {
  // the cut edges of the many pages: at the outer side, and at the foot, where they follow the curve of the book
  const canvas = makeCanvas(1024, 256), pen = canvas.getContext("2d");
  pen.fillStyle = "#dccaa6";
  pen.fillRect(0, 0, 1024, 256);
  for (let row = 0; row < 256; row += 1) {
    const tone = noise(row * 3.7);
    pen.fillStyle = tone > 0.55 ? `rgba(96,66,34,${0.12 + 0.4 * (tone - 0.55)})` : `rgba(255,246,224,${0.3 * tone})`;
    for (let x = 0; x < 1024; x += 64) {
      pen.fillRect(x, row + 1.6 * (noise(x + row * 0.02) - 0.5), 64, 1);
    }
  }
  const material = new THREE.MeshStandardMaterial({map: toTexture(canvas, true), roughness: 1, side: THREE.DoubleSide, envMapIntensity: 0.7});
  const addStrip = (pointList) => {                                                                // pointList: [[x, y, top], ...]
    const place = [], print = [], face = [];
    pointList.forEach(([x, y, top], k) => {
      place.push(x, y, 0.004, x, y, top);
      print.push(k / (pointList.length - 1), 0, k / (pointList.length - 1), top / 0.13);
      if (k) { face.push(2 * k - 2, 2 * k, 2 * k - 1, 2 * k - 1, 2 * k, 2 * k + 1); }
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(place, 3));
    geometry.setAttribute("uv", new THREE.Float32BufferAttribute(print, 2));
    geometry.setIndex(face);
    geometry.computeVertexNormals();
    scene.add(Object.assign(new THREE.Mesh(geometry, material), {castShadow: true, receiveShadow: true}));
  };
  const laid = flatSheet({columns: 60, rows: 1, sideways}), outer = laid[60 * 3], half = PAGE.height / 2;
  const curve = Array.from({length: 61}, (_, k) => [laid[k * 3], laid[k * 3 + 2] - 0.002]);
  addStrip(curve.map(([x, z]) => [x, -half, z]));
  addStrip(curve.map(([x, z]) => [x, half, z]));
  addStrip([[outer, -half, curve[60][1]], [outer, half, curve[60][1]]]);
}
function addTable(scene, wood) {
  const cloth = makeCanvas(512, 512), pen = cloth.getContext("2d");
  pen.fillStyle = "#4d6457";
  pen.fillRect(0, 0, 512, 512);
  for (let k = 0; k < 512; k += 2) {
    pen.fillStyle = `rgba(20,30,24,${0.1 + 0.22 * noise(k)})`;
    pen.fillRect(0, k, 512, 1);
    pen.fillStyle = `rgba(190,206,190,${0.04 + 0.12 * noise(k + 0.3)})`;
    pen.fillRect(k, 0, 1, 512);
  }
  const clothTexture = toTexture(cloth, true);
  clothTexture.wrapS = clothTexture.wrapT = THREE.RepeatWrapping;
  clothTexture.repeat.set(5, 4);
  const board = new THREE.Mesh(new THREE.BoxGeometry(2.09, PAGE.height + 0.07, 0.022), new THREE.MeshStandardMaterial({map: clothTexture, roughness: 0.85}));
  board.position.z = -0.008;
  const table = new THREE.Mesh(new THREE.PlaneGeometry(6, 6), new THREE.MeshStandardMaterial({map: wood.colour, normalMap: wood.bumps, roughnessMap: wood.shine, color: new THREE.Color(1.75, 2.15, 2.7)}));
  table.position.z = -0.02;
  [board, table].forEach((mesh) => { Object.assign(mesh, {castShadow: true, receiveShadow: true}); scene.add(mesh); });
}
async function loadWood(name, isColour) {
  const texture = await new THREE.TextureLoader().loadAsync(`${ASSETS_DIR}table-${name}.jpg`);
  Object.assign(texture, {wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 8, colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace});
  texture.repeat.set(2, 2);

  return texture;
}

// Refuses a plan the paper cannot follow: a page turned before the one before it lies, and a page torn too early or with no page under it.
function checkMoments(pageList) {
  pageList.forEach((page, k) => {
    const next = pageList[k + 1];
    if (next && k && next.from - page.from < TURN_SECONDS + 0.2) {
      throw new Error(`the page "${next.id}" is turned to ${(next.from - page.from).toFixed(1)} s after "${page.id}": a page needs at least ${(TURN_SECONDS + 0.2).toFixed(1)} s. Leave one of the two out or say more over the first`);
    }
    if (page.tearAt === undefined) {
      return;
    }
    if (!next) {
      throw new Error(`the page "${page.id}" is torn and no page follows it: give the scene a page after it, which the tear lays open`);
    }
    if (page.tearAt < (k ? page.from : 0) + TORN_AFTER_ARRIVAL_SECONDS) {
      throw new Error(`the page "${page.id}" is torn before the viewer has seen it whole: put its "tear" at least ${TORN_AFTER_ARRIVAL_SECONDS} s after its "turn"`);
    }
    if (next.from - TURN_LEAD_SECONDS < page.tearAt + TEAR_SECONDS) {
      throw new Error(`the page "${page.id}" is still being torn when "${next.id}" is turned to: put that "turn" at least ${(TEAR_SECONDS + TURN_LEAD_SECONDS).toFixed(1)} s after the "tear"`);
    }
  });
}

// pageList: [{id, kind: "story" | "quote", photoList: [{src, faceList}], textList, momentList?: [{from, to}] (the pencil runs under each word then), strongList?: [place of a word], from, tearAt?}],
// the first page open from the start. Gives {draw(time), placeWords(id), findOpenPage(time)}.
export async function openBook({canvas, width, height, pageList: specList, title = "", firstNumber = 1, sceneEnd, isQuick = false, isStill = false}) {
  const face = new FontFace(FONT, `url(${FONT_FILE})`, {weight: "400 700"});
  document.fonts.add(await face.load());
  const allWords = [title, ...specList.flatMap((spec) => spec.textList)].join(" ");
  if (isRightToLeft(allWords)) {
    await document.fonts.load(`500 44px "${ARABIC_FONT}"`, allWords);
  }
  const [paper, behind] = await Promise.all(["old-paper", "print-behind-paper"].map((name) => loadImage(`${ASSETS_DIR}${name}.jpg`)));
  const pictures = {paper, behind};
  const pageList = [];
  for (const [k, spec] of specList.entries()) {
    const kind = TYPE[spec.kind], name = `the page "${spec.id}"`;
    const isMirrored = isRightToLeft(spec.textList.join(" "));
    const {rowList, size, top} = spec.textList.length ? layWords(spec.textList, kind, {hasPhotos: spec.photoList.length > 0, isMirrored, name}) :{rowList: [], size: 0, top: PRINT_AREA.last + PRINT_AREA.photoGap};
    const wordList = rowList.flatMap((row) => row.map((word, place) => Object.assign(word, {isJoined: place < row.length - 1})));
    (spec.strongList || []).forEach((place) => { wordList[place].isStrong = true; });
    const photoBottom = top - (rowList.length ? PRINT_AREA.photoGap : 0), gap = 44;
    const wide = (PRINT_AREA.right - PRINT_AREA.left - gap * (spec.photoList.length - 1)) / Math.max(1, spec.photoList.length);
    const printList = await Promise.all(spec.photoList.map(async (photo, place) => {
      const image = await loadImage(photo.src);
      return {image, tilt: spec.photoList.length > 1 ? 0 : 0.006 * (k % 2 ? 1 : -1),
              place: placePrint({...photo, image}, {left: PRINT_AREA.left + place * (wide + gap), top: PRINT_AREA.photoTop, width: wide, height: photoBottom - PRINT_AREA.photoTop})};
    }));
    pageList.push({...spec, number: firstNumber + 2 * k, isMirrored, rowList, wordList, size, printList, printed: null});
  }
  checkMoments(pageList);

  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(27, width / height, 0.1, 30);
  const {moveSun} = await lightRoom(scene, renderer);
  const [colour, bumps, shine] = await Promise.all([loadWood("colour", true), loadWood("bumps", false), loadWood("shine", false)]);
  addTable(scene, {colour, bumps, shine});
  [1, -1].forEach((sideways) => addBlock(scene, sideways));

  // ---------- printing a page when it is needed, and letting go of the one not used longest ----------
  const usedList = [];
  function release(page) {
    [page.printed.texture, page.printed.surfaceTexture, ...Object.values(page.printed.torn || {})].forEach((texture) => texture.dispose());
    page.printed = null;
  }
  function printPage(page, number) {
    const still = makeCanvas(SHEET.width, SHEET.height), pen = still.getContext("2d");
    const surfaceCanvas = makeCanvas(SHEET.width * SURFACE, SHEET.height * SURFACE), surface = surfaceCanvas.getContext("2d");
    drawPaper(pen, pictures);
    surface.fillStyle = "rgb(120,236,0)";
    surface.fillRect(0, 0, surfaceCanvas.width, surfaceCanvas.height);
    for (let k = 0; k < 26000; k += 1) {
      surface.fillStyle = `rgba(${108 + 26 * noise(k * 1.7)},236,0,0.5)`;
      surface.fillRect(noise(k) * surfaceCanvas.width, noise(k + 0.5) * surfaceCanvas.height, 1 + 3 * noise(k * 2.3), 1.4);
    }
    page.printList.forEach(({image, place, tilt}) => drawPrint(pen, surface, image, place, tilt));
    Object.assign(pen, {fillStyle: INK, globalCompositeOperation: "multiply", filter: "blur(0.6px)"});
    if (page.printList.length || page.wordList.length) {                                            // an empty page has no head either
      Object.assign(pen, {font: `${isRightToLeft(title) ? "" : "italic "}500 44px ${BOOK_FONTS}`, textAlign: "center"});     // Arabic type has no italic
      pen.fillText(title, SHEET.width / 2, 116);
      Object.assign(pen, {font: `500 44px "${FONT}"`, textAlign: "right"});
      pen.fillText(String(page.number), PRINT_AREA.right, 116);
    }
    setPenDirection(pen, page.textList.join(" "));
    page.wordList.forEach((word, k) => {
      pen.font = `500 ${word.size}px ${BOOK_FONTS}`;
      pen.globalAlpha = 0.86 + 0.12 * noise(k * 7.7);                                               // metal type leaves its ink a little unevenly
      pen.fillText(word.text, word.x, word.y);
    });
    const live = makeCanvas(SHEET.width, SHEET.height);
    live.getContext("2d").drawImage(still, 0, 0);
    page.printed = {still, live, texture: toTexture(live, true), surfaceTexture: toTexture(surfaceCanvas, false), key: "", back: backList[number % 2]};
  }
  function readPage(number) {
    const page = pageList[number];
    if (!page.printed) {
      printPage(page, number);
    }
    usedList.splice(0, usedList.length, page, ...usedList.filter((one) => one !== page && one.printed));
    while (usedList.length > KEPT_PAGE_COUNT) {
      release(usedList.pop());
    }

    return page.printed;
  }
  function drawPencilTo(page, time) {
    if (!page.momentList) {
      return;
    }
    const {printed} = page, reachedList = page.momentList.map(({from, to}) => share(time, from, to)), key = reachedList.map((reached) => reached.toFixed(2)).join(" ");
    if (printed.key === key) {
      return;
    }
    printed.key = key;
    const pen = printed.live.getContext("2d");
    pen.drawImage(printed.still, 0, 0);
    page.wordList.forEach((word, k) => drawPencil(pen, word, {reached: reachedList[k], seed: k * 3.3, isMirrored: page.isMirrored}));
    printed.texture.needsUpdate = true;
  }
  function readTorn(number) {
    const printed = readPage(number);
    printed.torn = printed.torn || {left: cutHalf(printed.live, false), right: cutHalf(printed.live, true), leftBack: cutHalf(printed.back.image, false), rightBack: cutHalf(printed.back.image, true)};

    return printed.torn;
  }

  // ---------- the sheets of the open book ----------
  const backWords = specList.flatMap((spec) => spec.textList).map(setInType), backList = [0, 1].map((side) => printBack(backWords, pictures, side * 7));
  function makeSheet(grid, from = 0) {
    const geometry = sheetGeometry(grid, from), group = new THREE.Group();
    const [front, back] = [THREE.FrontSide, THREE.BackSide].map((side) => new THREE.Mesh(geometry, paperMaterial({side, shadowSide: THREE.DoubleSide})));
    [front, back].forEach((mesh) => Object.assign(mesh, {castShadow: true, receiveShadow: true, frustumCulled: false}));
    Object.assign(back.material, {map: backList[0], roughness: 0.95});
    group.add(front, back);
    scene.add(group);

    return {geometry, front, back, group};
  }
  const under = makeSheet(TURN_GRID), left = makeSheet(TURN_GRID), moving = makeSheet(TURN_GRID), stub = makeSheet(TURN_GRID), half = makeSheet(TEAR_GRID, TEAR_FROM);
  shapeSheet(under.geometry, flatSheet({...TURN_GRID, over: 0}));
  shapeSheet(left.geometry, flatSheet({...TURN_GRID, sideways: -1, over: 0}));
  [stub, half].forEach((sheet) => [sheet.front, sheet.back].forEach(({material}) => { material.alphaTest = 0.5; }));
  const dress = (sheet, printed, map = printed.texture) => Object.assign(sheet.front.material, {map, roughnessMap: printed.surfaceTexture, bumpMap: printed.surfaceTexture});
  const turnStates = pageList.length > 1 ? await loadMove("page-turn", TURN_GRID) : null;
  const tearStates = pageList.some((page) => page.tearAt !== undefined) ? await loadMove("page-tear", TEAR_GRID) : null;
  const lying = flatSheet(TURN_GRID), raise = (points, height) => { for (let k = 0; k < points.length; k += 3) { points[k + 2] += height * clamp(lying[k] / 0.5) ** 3; } };

  const findOpenNumber = (time) => pageList.reduce((found, page, k) => (k && time >= page.from - TURN_LEAD_SECONDS ? k : found), 0);
  function setBook(time) {
    const number = findOpenNumber(time), open = pageList[number], turning = number ? time - (open.from - TURN_LEAD_SECONDS) : Infinity, isTurning = turning < TURN_SECONDS;
    [moving, stub, half].forEach((sheet) => { sheet.group.visible = false; });
    left.back.material.map = backList[(number - isTurning) % 2 ? 0 : 1];
    if (open.tearAt !== undefined && time >= open.tearAt) {
      const tearing = time - open.tearAt, printed = readPage(number), torn = readTorn(number), points = flatSheet(TURN_GRID);
      dress(under, readPage(number + 1));
      dress(stub, printed, torn.left);
      stub.back.material.map = torn.leftBack;
      stub.group.visible = true;
      raise(points, 0.05 * ease(clamp(tearing / 0.9)));                                            // the edge that is left stands up a little
      shapeSheet(stub.geometry, points);
      if (tearing < TEAR_SECONDS) {
        dress(half, printed, torn.right);
        half.back.material.map = torn.rightBack;
        half.group.visible = true;
        shapeSheet(half.geometry, mixStates(tearStates, tearing, TEAR_SECONDS));
      }
      return;
    }
    dress(under, readPage(number));
    if (isTurning) {
      const isTorn = pageList[number - 1].tearAt !== undefined, sheet = isTorn ? stub : moving, printed = readPage(number - 1), torn = isTorn ? readTorn(number - 1) : null;
      dress(sheet, printed, isTorn ? torn.left : printed.texture);
      sheet.back.material.map = isTorn ? torn.leftBack : backList[number % 2 ? 0 : 1];
      sheet.group.visible = true;
      const points = mixStates(turnStates, turning, TURN_SECONDS);
      if (isTorn) {
        raise(points, 0.05 * (1 - ease(clamp(turning / 0.4))));                                    // the edge that stood up goes over into the turn
      }
      shapeSheet(sheet.geometry, points);
    }
  }
  // The reader bends nearer while a page is read, and sits back a little while it turns.
  function findNearness(time) {
    return pageList.reduce((near, page, k) => {
      const from = k ? page.from + 0.6 : 0, to = k + 1 < pageList.length ? pageList[k + 1].from - TURN_LEAD_SECONDS - 0.2 : sceneEnd + 9;
      return near + ease(share(time, from, from + 3.2)) * (1 - ease(share(time, to - 0.9, to + 0.5))) * clamp((to - from) / 4);
    }, 0);
  }
  function setCamera(time, near, lensX = 0, lensY = 0) {
    camera.position.set(0.5 + 0.012 * Math.sin(time * 0.43) + 0.006 * Math.sin(time * 0.97) + lensX * LENS, -0.98 + 0.012 * Math.sin(time * 0.37) + lensY * LENS, 3.92 - 0.12 * near);
    camera.lookAt(0.487 + 0.006 * Math.sin(time * 0.31), 0.03 * near + 0.004 * Math.sin(time * 0.47), 0.1);
  }

  const gatherer = makeGatherer(renderer, width, height), sampleCount = isQuick ? QUICK_SAMPLES : FULL_SAMPLES, golden = Math.PI * (3 - Math.sqrt(5));
  function draw(second) {
    const time = isStill ? 0 : second, near = findNearness(time);
    pageList.forEach((page) => { if (page.momentList && page.printed) { drawPencilTo(page, time); } });
    const number = findOpenNumber(time);
    readPage(number);
    drawPencilTo(pageList[number], time);
    gatherer.start();
    for (let k = 0; k < sampleCount; k += 1) {
      const ring = Math.sqrt((k + 0.5) / sampleCount), turn = k * golden;
      setBook(time + (k / sampleCount - 0.5) * SHUTTER);
      setCamera(time, near, ring * Math.cos(turn), ring * Math.sin(turn));
      camera.setViewOffset(width, height, noise(k * 3.1) - 0.5, noise(k * 5.7) - 0.5, width, height);
      moveSun(k, sampleCount);
      gatherer.add(scene, camera, 1 / sampleCount);
    }
    gatherer.show(time);
  }

  // Where a point of the open right-hand page stands on the screen, while the page is read: {x, y} in the frame's pixels.
  function findOnScreen(sheetX, sheetY) {
    setCamera(0, 1);
    camera.clearViewOffset();
    camera.updateMatrixWorld();
    const across = sheetX / SHEET.width, place = new THREE.Vector3(across, PAGE.height * (0.5 - sheetY / SHEET.height), bookHeight(across)).project(camera);

    return {x: (place.x + 1) / 2 * width, y: (1 - place.y) / 2 * height};
  }
  // The lines of a page and its photos where they stand on the screen: {rowList: [{text, x, y, width, size}], photoList: [{left, top, right, bottom}]}.
  function placePage(id) {
    const page = pageList.find((one) => one.id === id);
    const rowList = page.rowList.map((row) => {
      const [left, right] = page.isMirrored ? [row.at(-1), row[0]] : [row[0], row.at(-1)];
      const from = findOnScreen(left.x, left.y), to = findOnScreen(right.x + right.width, right.y);
      return {text: row.map((word) => word.text).join(" "), x: from.x, y: from.y, width: to.x - from.x, size: page.size * (findOnScreen(750, 1300).x - findOnScreen(650, 1300).x) / 100};
    });
    const photoList = page.printList.map(({place}) => {
      const from = findOnScreen(place.left, place.top), to = findOnScreen(place.left + place.width, place.top + place.height);
      return {left: from.x, top: from.y, right: to.x, bottom: to.y};
    });

    return {rowList, photoList};
  }
  // {id, isMoving, isTorn}: the page that lies open at a moment.
  function readState(second) {
    const time = isStill ? 0 : second, number = findOpenNumber(time), page = pageList[number];
    const isTurning = number > 0 && time - (page.from - TURN_LEAD_SECONDS) < TURN_SECONDS, isTorn = page.tearAt !== undefined && time >= page.tearAt;

    return {id: page.id, number, isMoving: isTurning || isTorn && time < page.tearAt + TEAR_SECONDS, isTorn, settledAt: number ? page.from - TURN_LEAD_SECONDS + TURN_SECONDS : 0};
  }

  return {draw, placePage, readState};
}
