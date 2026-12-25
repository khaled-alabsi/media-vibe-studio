// A street march for the templates of the march look (`march_rise`, `march_walk`, `march_quote`, `march_farewell`): printed cards on wooden laths,
// carried past a brick wall in low sun. Nobody is seen: the hands are below the frame. One unit is 1000 px of the frame at the signs' depth, so a sign
// is placed in the frame's own pixels. Each frame is the mean of several pictures (`daylight_room.mjs`). The picture depends on the time alone.
import * as THREE from "three";
import {clamp, ease, makeCanvas, makeGatherer, mix, noise, openRenderer, share, smoothNoise, toTexture} from "./daylight_room.mjs";

export {clamp, ease, makeCanvas, mix, share};
export const FONT = "Anton";
const FONT_FILE = "../../assets/downloaded/fonts/Anton-Regular.ttf", PICTURE_DIR = "../../assets/template-pictures/march/";
export const SAFE = {side: 120, top: 240, bottom: 1500};
// a card's colour and the colour of its print, as the union printers of the nineteen sixties made them
export const CARD_TONES = {white: {card: "#f4f0e6", ink: "#1a191b"}, red: {card: "#bf2a22", ink: "#fbf6ea"}, blue: {card: "#1d4f96", ink: "#fbf6ea"}, yellow: {card: "#f2bd2c", ink: "#1a191b"}};
export const RAISE_SECONDS = 0.8;
const UNIT = 1000, FAR = 4.2, THICK = 0.009, LENS = 0.034;
const LATH = {width: 0.04, thick: 0.018, long: 4.2};
const HAND_BELOW = 1.25;                       // the hands hold the lath this far under the sign's middle: it turns round them
const STEP_SECONDS = 0.62;                     // one step of somebody who walks with others
const FULL_SAMPLES = 20, QUICK_SAMPLES = 2, SHUTTER = 0.5 / 30;
const WALL = {behind: 0.3, metres: 2.1};       // the wall's distance behind the signs, and how wide one copy of its photo is

export async function loadLetters() {
  document.fonts.add(await new FontFace(FONT, `url(${FONT_FILE})`).load());
  await document.fonts.load('100px "Anton Signs"');
}

// ---------- the print of a card ----------
// Paper that has been carried: fibres, a few soft stains, darker at its worn edge.
function printPaper(pen, width, height, colour, seed) {
  pen.fillStyle = colour;
  pen.fillRect(0, 0, width, height);
  for (let k = 0; k < width * height / 900; k += 1) {
    const x = noise(seed + k * 1.3) * width, y = noise(seed + k * 2.1 + 0.4) * height, turn = noise(k * 3.7) * 7, long = 4 + 14 * noise(k * 5.1);
    pen.strokeStyle = noise(k * 7.9) > 0.5 ? "rgba(255,255,255,0.10)" : "rgba(60,40,20,0.07)";
    pen.beginPath();
    pen.moveTo(x, y);
    pen.lineTo(x + long * Math.cos(turn), y + long * Math.sin(turn));
    pen.stroke();
  }
  pen.save();
  pen.strokeStyle = "rgba(70,48,24,0.22)";
  pen.lineWidth = 10;
  pen.filter = "blur(7px)";
  pen.strokeRect(0, 0, width, height);
  pen.restore();
}

// The rows of `text` that let its letters stand as large as the box allows: {size, rowList}.
export function fitWords(text, {width, height, mostRows = 4, mostSize = 400}) {
  const pen = makeCanvas(8, 8).getContext("2d"), wordList = text.trim().toUpperCase().split(/\s+/);
  const measure = (words) => { pen.font = `100px "${FONT}"`; return pen.measureText(words.join(" ")).width / 100; };
  let best = {size: 0, rowList: []};
  const tryRows = (rowList, from) => {
    if (from === wordList.length) {
      const size = Math.min(mostSize, height / (rowList.length * ROW_SHARE), ...rowList.map((row) => width / measure(row)));
      if (size > best.size) {
        best = {size, rowList: rowList.map((row) => row.join(" "))};
      }
      return;
    }
    if (rowList.length === mostRows) {
      return;
    }
    for (let to = from + 1; to <= wordList.length; to += 1) {
      tryRows([...rowList, wordList.slice(from, to)], to);
    }
  };
  tryRows([], 0);

  return best;
}
const CAPITAL = 0.86, ROW_SHARE = 1.02;         // a capital's height and a row's height, of the letters' size

// Heavy block letters in the middle of the box, their ink a little uneven, as a wooden type leaves it.
export function printWords(pen, {text, box, ink, mostRows, mostSize}) {
  const {size, rowList} = fitWords(text, {width: box.width, height: box.height, mostRows, mostSize});
  const layer = makeCanvas(Math.ceil(box.width) + 40, Math.ceil(box.height) + 40), page = layer.getContext("2d");
  Object.assign(page, {font: `${size}px "${FONT}"`, fillStyle: ink, textAlign: "center", textBaseline: "alphabetic"});
  const top = 20 + (box.height - rowList.length * size * ROW_SHARE) / 2;
  rowList.forEach((row, k) => page.fillText(row, layer.width / 2, top + (k + 0.5) * size * ROW_SHARE + CAPITAL * size / 2));
  page.globalCompositeOperation = "destination-out";
  for (let k = 0; k < layer.width * layer.height / 420; k += 1) {
    page.fillStyle = `rgba(0,0,0,${0.10 + 0.4 * noise(k * 4.3) ** 3})`;
    page.beginPath();
    page.arc(noise(k * 1.7 + 9) * layer.width, noise(k * 2.9 + 3) * layer.height, 0.5 + 1.5 * noise(k * 6.1), 0, 7);
    page.fill();
  }
  pen.drawImage(layer, box.left - 20, box.top - 20);

  return {size, rowList};
}

// ---------- a sign as a thing ----------
const loadPicture = (name, isColour) => new THREE.TextureLoader().loadAsync(PICTURE_DIR + name).then((texture) => Object.assign(texture, {
  colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 8}));
// A card that carried a little wind: bent round its upright lath, its corners softly forward.
function makeCardBody(width, height, bend, seed) {
  const body = new THREE.BoxGeometry(width, height, THICK, 24, 24, 1), place = body.attributes.position;
  for (let k = 0; k < place.count; k += 1) {
    const x = place.getX(k) / (width / 2), y = place.getY(k) / (height / 2);
    const curl = bend * x * x + 0.35 * bend * (x * y * (noise(seed) - 0.5) * 2) + 0.2 * bend * y * y;
    place.setZ(k, place.getZ(k) + curl);
  }
  body.computeVertexNormals();

  return body;
}

const toX = (px) => (px - 540) / UNIT, toY = (px) => (960 - px) / UNIT;

export async function openMarch({canvas, width, height, place = "wall", isQuick = false}) {
  await loadLetters();
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(2 * Math.atan(height / 2 / UNIT / FAR) * 180 / Math.PI, width / height, 0.5, 60);
  const [brick, relief, wood] = await Promise.all([loadPicture("brick-colour.jpg", true), loadPicture("brick-relief.jpg", false), loadPicture("lath-colour.jpg", true)]);
  const lathStuff = new THREE.MeshStandardMaterial({map: wood, roughness: 0.85, color: "#ffe9c8"});
  const stapleStuff = new THREE.MeshStandardMaterial({color: "#c9c9c4", roughness: 0.35, metalness: 0.6});

  // 1. The light: a low morning sun from the left, the blue of the sky from above, the street's warm light from below.
  const sun = new THREE.DirectionalLight("#fff0d6", 3.0);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {left: -2, right: 2, top: 2, bottom: -2, near: 0.5, far: 9});
  Object.assign(sun.shadow, {bias: -0.0006, normalBias: 0.006, radius: 2});
  scene.add(sun, sun.target, new THREE.HemisphereLight("#dfeaff", "#d8b18e", 1.35));

  // 2. Where the march goes past.
  const makeBrick = (wide, high) => {
    const [map, normalMap] = [brick, relief].map((texture) => { const one = texture.clone(); one.repeat.set(wide / WALL.metres, high / WALL.metres); one.needsUpdate = true; return one; });
    const wall = new THREE.MeshStandardMaterial({map, normalMap, normalScale: new THREE.Vector2(1.5, 1.5), roughness: 0.95, color: new THREE.Color(1.45, 1.4, 1.36)});

    return {wall, move(across) { map.offset.x = normalMap.offset.x = across / WALL.metres; }};
  };
  let ground = null;
  if (place === "wall") {
    ground = makeBrick(4.2, 4.2);
    const wall = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 4.2), ground.wall);
    wall.position.z = -WALL.behind;
    wall.receiveShadow = true;
    scene.add(wall);
  } else {
    ground = makeBrick(4.2, 1.6);
    addLowWall(scene, ground.wall);
    addSky(scene);
  }

  // 3. The signs.
  const signList = [];
  function addSign({widthPx, heightPx, tone = "white", lathList = [0], isBack = false, bend = 0.03, paint = () => {}}) {
    const seed = signList.length + 1, wide = widthPx / UNIT, high = heightPx / UNIT, page = makeCanvas(widthPx, heightPx), pen = page.getContext("2d");
    printPaper(pen, widthPx, heightPx, CARD_TONES[tone].card, seed);
    const paper = makeCanvas(widthPx, heightPx);
    paper.getContext("2d").drawImage(page, 0, 0);
    paint(pen);
    const texture = toTexture(page, true), rim = new THREE.MeshStandardMaterial({color: "#d9cbb0", roughness: 0.95});
    const face = new THREE.MeshStandardMaterial({map: texture, roughness: 0.78}), rear = new THREE.MeshStandardMaterial({color: ["#d8bf9a", "#e9dfca", "#c9a878", "#efe8d8"][seed % 4], roughness: 0.95});
    const inner = new THREE.Group(), outer = new THREE.Group();
    const card = new THREE.Mesh(makeCardBody(wide, high, bend, seed), [rim, rim, rim, rim, isBack ? rear : face, rear]);
    inner.add(card);
    for (const at of lathList) {
      const lath = new THREE.Mesh(new THREE.BoxGeometry(LATH.width, LATH.long, LATH.thick), lathStuff);
      lath.position.set(at / UNIT, high / 2 - 0.05 - LATH.long / 2, (isBack ? 1 : -1) * (THICK / 2 + LATH.thick / 2));
      inner.add(lath);
      if (!isBack) {
        for (const up of [high / 2 - 0.013, -high / 2 + 0.013]) {
          for (const side of [-0.012, 0.012]) {
            const staple = new THREE.Mesh(new THREE.BoxGeometry(0.013, 0.003, 0.004), stapleStuff);
            staple.position.set(at / UNIT + side, up, THICK / 2 + 0.002 + bend * ((at / UNIT) / (wide / 2)) ** 2 + 0.2 * bend);
            inner.add(staple);
          }
        }
      }
    }
    inner.traverse((mesh) => { mesh.castShadow = mesh.receiveShadow = true; });
    inner.position.y = HAND_BELOW;
    outer.add(inner);
    scene.add(outer);
    const sign = {
      widthPx, heightPx, seed, page, pen, paper, texture,
      // {x, y}: the sign's middle in the frame's pixels; z towards the viewer; turn, lean (back) and yaw in radians
      setPose(pose) {
        outer.visible = Boolean(pose);
        if (pose) {
          const {x, y, z = 0, turn = 0, lean = 0, yaw = 0, size = 1} = pose;
          outer.scale.setScalar(size);
          outer.position.set(toX(x), toY(y) - HAND_BELOW * size, z);
          outer.rotation.set(-lean, yaw, turn);
        }
      },
    };
    signList.push(sign);

    return sign;
  }

  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES, golden = Math.PI * (3 - Math.sqrt(5));
  function draw(time, setMoment) {
    gatherer.start();
    for (let k = 0; k < count; k += 1) {
      const ring = Math.sqrt((k + 0.5) / count), turn = 7.3 * k * golden, moment = time + (k / count - 0.5) * SHUTTER;
      const {walked = 0} = setMoment(moment) || {};
      ground.move(walked / UNIT);
      sun.position.set(-2.1 + 0.10 * ring * Math.cos(turn), 2.5 + 0.10 * ring * Math.sin(turn), 3.2);
      camera.position.set(LENS * ring * Math.cos(k * golden), LENS * ring * Math.sin(k * golden), FAR);
      camera.lookAt(0, 0, 0);
      camera.setViewOffset(width, height, noise(k * 3.1) - 0.5, noise(k * 5.7) - 0.5, width, height);
      gatherer.add(scene, camera, 1 / count);
    }
    gatherer.show(time);
  }

  return {addSign, draw, far: FAR};
}

// A low garden wall with a stone top, for the sign that is set down: the march goes on behind it, before a wide morning sky.
export const LOW_WALL = {topPx: 1130, z: -0.12};
function addLowWall(scene, stuff) {
  const top = toY(LOW_WALL.topPx), front = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 1.6), stuff);
  front.position.set(0, top - 0.8, LOW_WALL.z);
  const page = makeCanvas(1024, 256), pen = page.getContext("2d");
  printPaper(pen, 1024, 256, "#c9bfae", 5);
  for (let k = 0; k < 9000; k += 1) {
    pen.fillStyle = noise(k * 2.3) > 0.5 ? "rgba(255,250,235,0.16)" : "rgba(70,60,48,0.16)";
    pen.fillRect(noise(k * 1.1) * 1024, noise(k * 3.3) * 256, 1 + 3 * noise(k * 5.9), 1 + 3 * noise(k * 7.7));
  }
  const stone = new THREE.MeshStandardMaterial({map: toTexture(page, true), bumpMap: toTexture(page, false), bumpScale: 2, roughness: 0.95});
  for (let k = -2; k <= 2; k += 1) {
    const slab = new THREE.Mesh(new THREE.BoxGeometry(0.795, 0.085, 0.34), stone);
    slab.position.set(k * 0.8 + 0.22, top + 0.03, LOW_WALL.z - 0.13);
    slab.castShadow = slab.receiveShadow = true;
    scene.add(slab);
  }
  front.receiveShadow = true;
  scene.add(front);
}
function addSky(scene) {
  const page = makeCanvas(1024, 1024), pen = page.getContext("2d"), light = pen.createLinearGradient(0, 0, 0, 1024);
  [[0, "#6fa6d8"], [0.42, "#b9d6ec"], [0.62, "#f6e3c4"], [1, "#f3cfa2"]].forEach(([at, colour]) => light.addColorStop(at, colour));
  pen.fillStyle = light;
  pen.fillRect(0, 0, 1024, 1024);
  for (let k = 0; k < 130; k += 1) {                                                                // thin morning clouds, far out of focus
    const bank = Math.floor(k / 26), x = 140 + 210 * bank + (noise(k * 3.1) - 0.5) * 340, y = 210 + 120 * noise(bank * 5.3) + (noise(k * 1.7) - 0.5) * 70 + 40 * bank;
    pen.filter = `blur(${18 + 20 * noise(k * 9.1)}px)`;
    pen.fillStyle = `rgba(255,250,240,${0.10 + 0.16 * noise(k * 4.9)})`;
    pen.beginPath();
    pen.ellipse(x, y, 50 + 90 * noise(k * 2.2), 10 + 22 * noise(k * 6.6), 0, 0, 7);
    pen.fill();
  }
  const sky = new THREE.Mesh(new THREE.PlaneGeometry(9.5, 9.5), new THREE.MeshBasicMaterial({map: toTexture(page, true)}));
  sky.position.set(0, 1.2, -9);
  scene.add(sky);
}

// ---------- how a carried sign moves ----------
// Somebody walks and holds the lath with both hands: a small dip at each step, a slow sway, never the same twice.
export function carry(pose, time, seed, amount = 1) {
  const step = time / STEP_SECONDS + noise(seed * 3.3), dip = Math.abs(Math.sin(Math.PI * step));
  return {...pose, x: pose.x + amount * 5 * (smoothNoise(time * 0.55 + seed * 9) - 0.5), y: pose.y - amount * 7 * dip,
          turn: (pose.turn || 0) + amount * (0.006 * Math.sin(Math.PI * step) + 0.012 * (smoothNoise(time * 0.4 + seed * 17) - 0.5)),
          yaw: (pose.yaw || 0) + amount * 0.07 * (smoothNoise(time * 0.35 + seed * 31) - 0.5), lean: (pose.lean || 0) + amount * 0.03 * (smoothNoise(time * 0.45 + seed * 5) - 0.5)};
}
// A sign that is raised from below the frame: up fast, a little past its place, and still. `part` is 0 before and 1 when it stands.
export function raise(pose, time, start, {fromPx = 1500, seconds = RAISE_SECONDS, side = 1} = {}) {
  if (time <= start) {
    return null;
  }
  const part = (time - start) / seconds, left = Math.exp(-5.2 * part) * Math.cos(4.4 * part);

  return {...pose, y: pose.y + fromPx * left * (left < 0 ? 0.35 : 1), turn: (pose.turn || 0) + side * 0.16 * left};
}
