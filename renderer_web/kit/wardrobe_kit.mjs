// Clothes that say who chose them (`wardrobe_quote`, `wardrobe_rail`): a clothes rail in a sunlit room, on which garments come, hang and go. All places are in metres: the wall stands at z 0, y goes up from the floor, z to the viewer.
import * as THREE from "three";
import {HDRLoader} from "three/addons/loaders/HDRLoader.js";
import {clamp, ease, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, share, toTexture} from "./daylight_room.mjs";
import {buildGarment, buildHanger, cast, paint, weave} from "./wardrobe_pieces.mjs";

const SHUTTER_SECONDS = 1 / 50, FULL_SAMPLES = 20, QUICK_SAMPLES = 8;
export const RAIL = {high: 1.86, away: 0.72, half: 1.9};
const HANGER_DICT = {robe: 0.41, gown: 0.35, jacket: 0.39, dancer: 0.25, evening: 0.26, coat_a: 0.27, coat_b: 0.28, coat_c: 0.27};
export const CLOTHES_DICT = {
  school_dress: {shape: "coat_c", cloth: "tweed", colour: "#5b7391", trim: "#fbf6ea", detail: "school"},
  // six small coats, in the order the girl puts them on
  coat_1: {shape: "coat_a", cloth: "wool", colour: "#b23a2e", trim: "#8c2a22", trimCloth: "velvet", detail: "coat"},
  coat_2: {shape: "coat_c", cloth: "tweed", colour: "#7b8f6a", trim: "#5b6b4c", trimCloth: "wool", detail: "coat"},
  coat_3: {shape: "coat_b", cloth: "wool", colour: "#d29a3a", trim: "#7a4f22", trimCloth: "velvet", detail: "coat"},
  coat_4: {shape: "coat_a", cloth: "tweed", colour: "#4f6f95", trim: "#31486a", trimCloth: "velvet", detail: "coat"},
  coat_5: {shape: "coat_b", cloth: "check", colour: "#ffffff", trim: "#3a3330", trimCloth: "velvet", detail: "coat"},
  coat_6: {shape: "coat_c", cloth: "wool", colour: "#8a4a63", trim: "#5f2f43", trimCloth: "velvet", detail: "coat"},
  dancer: {shape: "dancer", cloth: "satin", colour: "#c9a04c", trim: "#e9cf8e", detail: "beads"},
  evening: {shape: "evening", cloth: "satin", colour: "#8f1d2b", trim: "#5c1019"},
  jacket: {shape: "jacket", cloth: "tweed", colour: "#8a8378", detail: "jacket"},
  robe: {shape: "robe", cloth: "brocade", colour: "#2f5f5a", trim: "#c8a24e", trimCloth: "lattice", detail: "robe"},
  suit: {shape: "jacket", cloth: "wool", colour: "#2e2c30", detail: "jacket"},
  dress: {shape: "evening", cloth: "satin", colour: "#7f93a8", trim: "#5b6c7e"},
  gown: {shape: "gown", cloth: "brocade", colour: "#c4473a", trim: "#f0d9a4", detail: "gown"},
  gown_blue: {shape: "gown", cloth: "brocade", colour: "#3f6d8f", trim: "#e8dfc6", detail: "gown"},
  gown_green: {shape: "gown", cloth: "brocade", colour: "#6f9a77", trim: "#f1e8cd", detail: "gown"},
  gown_cream: {shape: "gown", cloth: "brocade", colour: "#e5d3ae", trim: "#a8453a", detail: "gown"},
};
const ANGLE = 36, RAIL_DOWN = 0.17, QUOTE_VIEW = {angle: 34.2, from: [0, 1.1, 3.6], to: [0, 1.045, 0.72]}, PIN = {short: 0.075, long: 0.15};

const box = (parent, material, size, at) => { const one = cast(new THREE.Mesh(new THREE.BoxGeometry(...size), material)); one.position.set(...at); parent.add(one); return one; };

async function loadFloor() {
  const load = async (name, isColour) => {
    const map = Object.assign(await new THREE.TextureLoader().loadAsync(`../../assets/recital/floor-${name}.jpg`), {wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 16, colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace});
    map.repeat.set(4, 3);
    return map;
  };
  return new THREE.MeshStandardMaterial({map: await load("colour", true), normalMap: await load("bumps", false), roughnessMap: await load("rough", false), color: new THREE.Color(1.75, 1.62, 1.45), envMapIntensity: 0.5});
}

async function loadPlaster(colour) {
  const load = async (name, isColour) => {
    const map = Object.assign(await new THREE.TextureLoader().loadAsync(`../../assets/cell/wall-${name}.jpg`), {wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 16, colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace});
    map.repeat.set(3, 1.6);
    return map;
  };
  return new THREE.MeshStandardMaterial({color: colour, normalMap: await load("bumps", false), normalScale: new THREE.Vector2(0.35, 0.35), roughness: 0.95});
}

// The room: its wall, its floor, and the window that the sun comes through, off the picture at the left.
async function buildRoom(scene) {
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(9, 4.6), await loadPlaster("#bccbc3")), floor = new THREE.Mesh(new THREE.PlaneGeometry(9, 7), await loadFloor());
  wall.position.set(0, 2.3, 0);
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(0, 0, 3.5);
  [wall, floor].forEach((one) => { one.receiveShadow = true; });
  scene.add(wall, floor);
  box(scene, paint("#d8cfbb", 0.5), [9, 0.15, 0.022], [0, 0.075, 0.011]);
  box(scene, paint("#d8cfbb", 0.5), [9, 0.022, 0.036], [0, 0.158, 0.018]);
  const frame = paint("#ffffff", 0.9), window = new THREE.Group();                                 // seen only as the shade it throws
  [[-0.95, 0.5, 2.6], [0.95, 0.5, 2.6], [0, 0.045, 2.6]].forEach(([x, wide, tall]) => box(window, frame, [wide, tall, 0.04], [x, 0, 0]));
  [[1.55, 0.7], [-1.55, 0.7], [0.45, 0.045], [-0.45, 0.045]].forEach(([y, tall]) => box(window, frame, [2.4, tall, 0.04], [0, y, 0]));
  scene.add(window);

  return window;
}

function lightRoom(scene, window, target) {
  const sun = new THREE.DirectionalLight("#ffeecf", 4.6), dome = new THREE.DirectionalLight("#fff6e8", 1.7), aim = new THREE.Vector3(...target), from = new THREE.Vector3(-2.9, 2.35, 4.3);
  [[sun, 2.7, 3], [dome, 2.6, 1]].forEach(([light, half, soft]) => {
    light.castShadow = true;
    light.shadow.mapSize.set(3072, 3072);
    Object.assign(light.shadow.camera, {left: -half, right: half, top: half, bottom: -half, near: 0.5, far: 14});
    Object.assign(light.shadow, {bias: -0.0004, normalBias: 0.005, radius: soft});
    light.target.position.copy(aim);
    scene.add(light, light.target);
  });
  window.position.copy(aim).addScaledVector(from, 0.5);
  window.lookAt(aim.clone().add(from));

  return (k, count) => {
    const turn = k * 2.39996, ring = 0.11 * Math.sqrt((k + 0.5) / count), high = Math.acos(Math.sqrt(1 - (k + 0.5) / count * 0.96));
    sun.position.copy(aim).add(from).add(new THREE.Vector3(ring * Math.cos(turn), ring * Math.sin(turn), 0.5 * ring * Math.sin(turn * 1.7)));
    dome.position.set(aim.x + 6 * Math.sin(high) * Math.sin(turn), aim.y + 6 * Math.cos(high), aim.z + 6 * Math.abs(Math.sin(high) * Math.cos(turn)) + 0.4);
  };
}

// clothes: [{id, kind}], a kind being a name of CLOTHES_DICT or "cloth", a length of old cloth thrown over the rail. pins: [{id, group, k}], pins that get
// stuck into a garment, a later group's pins longer. print: {src, faceList, lineList, font}.
export async function openWardrobe({canvas, width, height, isQuick = false, clothes = [], pins = [], print = null}) {
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, width / height, 0.05, 60);
  const sky = await new HDRLoader().setDataType(THREE.FloatType).loadAsync("../../assets/book/reading-room.hdr");
  sky.mapping = THREE.EquirectangularReflectionMapping;
  Object.assign(scene, {environment: new THREE.PMREMGenerator(renderer).fromEquirectangular(sky).texture, environmentIntensity: 0.4, background: new THREE.Color("#e9e6dc")});
  const window = await buildRoom(scene), setLight = lightRoom(scene, window, [0, 1.15, 0.6]), wornDict = {};

  // 1. The rail, and what hangs on it.
  {
    const brass = paint("#c9a765", 0.28, {metalness: 0.95}), wood = paint("#7a5230", 0.45), rod = cast(new THREE.Mesh(new THREE.CylinderGeometry(0.013, 0.013, 2 * RAIL.half + 0.1, 24), brass));
    rod.rotation.z = Math.PI / 2;
    rod.position.set(0, RAIL.high, RAIL.away);
    scene.add(rod);
    [-1, 1].forEach((side) => {
      box(scene, wood, [0.04, RAIL.high + 0.02, 0.04], [side * RAIL.half, (RAIL.high + 0.02) / 2, RAIL.away]);
      box(scene, wood, [0.05, 0.045, 0.6], [side * RAIL.half, 0.05, RAIL.away]);
    });
    for (const {id, kind} of clothes) {
      if (kind === "cloth") {
        wornDict[id] = await hangLength(scene);
        continue;
      }
      const holder = new THREE.Group(), {shape} = CLOTHES_DICT[kind], garment = await buildGarment(CLOTHES_DICT[kind]), hanger = buildHanger(HANGER_DICT[shape]);
      garment.position.y = shape === "dancer" || shape === "evening" ? -0.036 : -0.006;            // a strap lies on the hanger, further down than a neck
      garment.scale.z = 0.66;                                                                      // clothes beside each other on a rail press each other flat
      holder.add(hanger, garment);
      holder.userData.drop = hanger.rodOver;
      scene.add(holder);
      wornDict[id] = holder;
    }
  }
  const pinList = pins.map((pin) => ({...pin, ...stickPin(wornDict[pin.id], pin)})), card = print && await hangPrint(scene, print);

  // 2. One moment of `planRail`, or of the print: seen(k) says how far its k-th word is woven in.
  function setTo({itemDict = {}, pinList: pinnedList = [], seen = () => 1}) {
    Object.entries(wornDict).forEach(([id, holder]) => {
      const now = itemDict[id];
      holder.visible = Boolean(now);
      if (now) {
        holder.position.set(now.x, RAIL.high - holder.userData.drop - 0.012, RAIL.away);
        holder.rotation.set(0, now.turn, now.sway);
      }
    });
    pinList.forEach(({id, mesh, end, way, long}, k) => {
      const part = pinnedList[k]?.part ?? 0, deep = (long - 0.02) * (1 - (itemDict[id]?.front ?? 1));   // the next garment presses the pins in, so none sticks through it
      mesh.visible = part > 0;
      mesh.position.copy(end).addScaledVector(way, 0.3 * (1 - part) ** 2 - deep);
    });
    card?.write(seen);
  }

  // The camera steps back until all that hangs there is in the picture, and comes close to the garment it looks at.
  function placeCamera({span = null, look = {part: 0}, drift = 0}) {
    if (span === null) {
      const {angle, from, to} = QUOTE_VIEW, aim = new THREE.Vector3(...to);
      camera.fov = angle;
      camera.position.set(...from).lerp(aim, 0.045 * drift);
      camera.lookAt(aim);
    } else {
      const tall = mix(span, 0.66, look.part) * height / width, x = look.part * (look.x ?? 0), y = mix(RAIL.high - (0.5 - RAIL_DOWN) * tall, 1.36, look.part), far = tall / 2 / Math.tan(ANGLE / 2 / 180 * Math.PI);
      camera.fov = ANGLE;
      camera.position.set(x + 0.1 - 0.12 * drift, y + 0.08, RAIL.away + far);
      camera.lookAt(x, y, RAIL.away);
    }
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
  }
  const toScreen = (point) => { const spot = point.clone().project(camera); return {x: (spot.x + 1) / 2 * width, y: (1 - spot.y) / 2 * height}; };

  // 3. One frame: the mean of several pictures, each lit from another side, so it is dark in every fold and soft at every edge.
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;
  function draw(time, findState) {
    gatherer.start();
    for (let k = 0; k < count; k += 1) {
      const moment = time + ((k + 0.5) / count - 0.5) * SHUTTER_SECONDS, now = findState(moment);
      setTo(now);
      placeCamera(now);
      setLight(k, count);
      camera.setViewOffset(width, height, noise(k) - 0.5, noise(k + 0.5) - 0.5, width, height);
      gatherer.add(scene, camera, 1 / count);
    }
    gatherer.show(time);
    camera.clearViewOffset();
    const now = findState(time);
    setTo(now);
    placeCamera(now);
    scene.updateMatrixWorld(true);
  }
  // Where each garment stands in the picture, from its hanger to its hem.
  const listGarments = () => Object.entries(wornDict).filter(([, holder]) => holder.visible).map(([id, holder]) => {
    const {min, max} = new THREE.Box3().setFromObject(holder), spotList = [min.x, max.x].flatMap((x) => [min.y, max.y].map((y) => toScreen(new THREE.Vector3(x, y, (min.z + max.z) / 2))));
    return {id, left: Math.min(...spotList.map(({x}) => x)), right: Math.max(...spotList.map(({x}) => x)), top: Math.min(...spotList.map(({y}) => y)), bottom: Math.max(...spotList.map(({y}) => y))};
  });

  return {draw, listGarments, listRows: () => card?.listRows(toScreen) ?? [], listFaceBoxes: () => (card?.cornerList() ?? []).map((list) => {
    const spotList = list.map(toScreen), xList = spotList.map(({x}) => x), yList = spotList.map(({y}) => y);
    return {left: Math.min(...xList), right: Math.max(...xList), top: Math.min(...yList), bottom: Math.max(...yList)};
  })};
}

// A pin with a glass head that goes into the front of a garment, its point first; a later group's pins are longer.
function stickPin(holder, {group, k}) {
  const long = group ? PIN.long : PIN.short, mesh = new THREE.Group(), steel = paint("#d9d8d4", 0.2, {metalness: 0.95}), glass = new THREE.MeshPhysicalMaterial({color: group ? "#f4c430" : "#e8e4da", roughness: 0.12, clearcoat: 1});
  const at = [[-0.05, -0.2], [0.045, -0.25], [-0.015, -0.33]][k], [garment] = holder.children.slice(-1), ray = new THREE.Raycaster(new THREE.Vector3(at[0], at[1], 1), new THREE.Vector3(0, 0, -1));
  holder.updateMatrixWorld(true);
  const point = holder.worldToLocal((ray.intersectObject(garment, true)[0]?.point ?? new THREE.Vector3(at[0], at[1], 0.08)).clone()), way = new THREE.Vector3(0.75 - 0.18 * k, 0.5 + 0.12 * k, 1).normalize();
  const shaft = cast(new THREE.Mesh(new THREE.CylinderGeometry(0.0017, 0.0012, long, 12), steel)), head = cast(new THREE.Mesh(new THREE.SphereGeometry(group ? 0.0095 : 0.0078, 24, 16), glass));
  shaft.position.y = long / 2 - 0.012;
  head.position.y = long - 0.012;
  mesh.add(shaft, head);
  mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), way);
  holder.add(mesh);

  return {mesh, end: point, way, long};
}

// A length of cloth thrown over the rail, its two ends hanging down in folds.
async function hangLength(scene, {cloth = "brocade", colour = "#c4473a"} = {}) {
  const wide = 0.5, front = 0.86, back = 1.12, shape = new THREE.PlaneGeometry(1, 1, 120, 160), place = shape.getAttribute("position"), uv = shape.getAttribute("uv"), all = front + back, bend = 0.03;
  for (let k = 0; k < place.count; k += 1) {
    const across = place.getX(k) + 0.5, along = (0.5 - place.getY(k)) * all, isFront = along < front, down = isFront ? front - along : along - front, deep = clamp((down - 0.02) / 0.9);
    const fold = (0.008 + 0.034 * deep) * (Math.sin(across * 21 + (isFront ? 0.4 : 2)) + 0.45 * Math.sin(across * 47 + 1.3)), near = clamp(1 - down / 0.03);
    place.setXYZ(k, (across - 0.5) * wide * (1 - (isFront ? 0.16 : 0.04) * deep) + 0.012 * Math.sin(down * 5) + (isFront ? -0.02 : 0.05) * deep, 0.016 * Math.sqrt(1 - (1 - near) ** 2) - Math.max(0, down - 0.02) + 0.012 * deep * Math.sin(across * 9), (isFront ? 1 : -1) * bend * (1 - near * 0.55) + (isFront ? fold : fold * 0.7));
    uv.setXY(k, across * wide, along);
  }
  shape.computeVertexNormals();
  const holder = new THREE.Group(), panel = cast(new THREE.Mesh(shape, await weave(cloth, colour)));
  panel.position.y = 0.016;                                                                        // it lies on the rail itself, with no hanger
  holder.userData.drop = 0;
  holder.add(panel);
  scene.add(holder);

  return holder;
}

// The person's photo as a large print that two clips hold on a hanger, and under it a woven label with their words.
async function hangPrint(scene, {src, faceList = [], lineList, font, wide = 0.74, tall = 0.7, label = {wide: 0.76, tall: 0.35, drop: 0.012}}) {
  const holder = new THREE.Group(), hanger = buildHanger(0.44), detail = 2200, rim = 0, image = await loadImage(src), canvas = makeCanvas(Math.round(wide * detail), Math.round(tall * detail)), pen = canvas.getContext("2d");
  const room = {width: (wide - 2 * rim) * detail, height: (tall - 2 * rim) * detail}, cut = placePhoto({image, faceList, src}, room, {leastPixels: 0.35, place: "on the print", faceAt: 0.42}), [left, top, cutWide, cutHigh] = cut;
  pen.fillStyle = "#f6f3ea";
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.imageSmoothingQuality = "high";
  pen.drawImage(image, ...cut, rim * detail, rim * detail, room.width, room.height);
  const paper = new THREE.PlaneGeometry(wide, tall, 40, 40), place = paper.getAttribute("position");
  for (let k = 0; k < place.count; k += 1) {                                                       // the print bows a little, as heavy paper does that hangs by its top edge
    const x = place.getX(k) / wide, down = 0.5 - place.getY(k) / tall;
    place.setZ(k, 0.05 * down * (4 * x * x - 0.4) * down);
  }
  paper.computeVertexNormals();
  const sheet = cast(new THREE.Mesh(paper, new THREE.MeshStandardMaterial({map: toTexture(canvas, true), roughness: 0.62, side: THREE.DoubleSide, envMapIntensity: 0.6}))), head = -0.13;
  sheet.position.set(0, head - tall / 2, 0.012);
  const steel = paint("#c9c6bd", 0.28, {metalness: 0.9}), bar = cast(new THREE.Mesh(new THREE.CylinderGeometry(0.005, 0.005, 0.44, 16), steel));
  bar.rotation.z = Math.PI / 2;
  bar.position.y = -0.1;
  holder.add(hanger, sheet, bar);
  [-0.2, 0.2].forEach((x) => {
    box(holder, steel, [0.044, 0.052, 0.022], [x, -0.127, 0.012]);
    box(holder, steel, [0.012, 0.03, 0.03], [x, -0.108, 0.01]);
  });

  // the label: white silk, woven edge to edge, sewn on with a stitch at each corner
  const silk = makeCanvas(Math.round(label.wide * 2000), Math.round(label.tall * 2000)), base = makeCanvas(silk.width, silk.height), brush = base.getContext("2d"), hand = silk.getContext("2d"), map = toTexture(silk, true), size = 2000;
  brush.fillStyle = "#f4eddc";
  brush.fillRect(0, 0, base.width, base.height);
  for (let y = 0; y < base.height; y += 3) {
    brush.fillStyle = `rgba(${noise(y) > 0.5 ? "255,255,255" : "150,130,95"},${0.05 + 0.08 * noise(y + 0.5)})`;
    brush.fillRect(0, y, base.width, 1.5);
  }
  brush.fillStyle = "#a8322a";
  [0.03, 0.043].forEach((from, k) => { [from * size, base.height - from * size - (k ? 3 : 10)].forEach((y) => brush.fillRect(0, y, base.width, k ? 3 : 10)); });
  const tag = new THREE.PlaneGeometry(label.wide, label.tall, 60, 24), tagPlace = tag.getAttribute("position");
  for (let k = 0; k < tagPlace.count; k += 1) {
    tagPlace.setZ(k, 0.004 * Math.sin(tagPlace.getX(k) * 17 + 1) * (0.5 - tagPlace.getY(k) / label.tall) + 0.002 * Math.sin(tagPlace.getX(k) * 41));
  }
  tag.computeVertexNormals();
  const sewn = cast(new THREE.Mesh(tag, new THREE.MeshPhysicalMaterial({map, roughness: 0.55, sheen: 0.5, sheenRoughness: 0.4, sheenColor: new THREE.Color("#ffffff"), side: THREE.DoubleSide})));
  sewn.position.set(0, head - tall - label.drop - label.tall / 2, 0.03);
  holder.add(sewn);
  [-1, 1].forEach((side) => box(holder, paint("#a8322a", 0.7), [0.003, 0.03, 0.003], [side * (label.wide / 2 - 0.05), head - tall - label.drop / 2, 0.026]));
  holder.position.set(0, RAIL.high - hanger.rodOver - 0.012, RAIL.away);
  scene.add(holder);
  scene.updateMatrixWorld(true);

  hand.font = "100px serif";
  const measure = (text, tallLetters) => { hand.font = `${tallLetters}px "${font}"`; return hand.measureText(text).width; };
  const wordList = lineList.flatMap(({text, size: high, y}, line) => {
    const letters = high * size;
    let x = silk.width / 2 - measure(text, letters) / 2;
    return text.split(" ").map((word) => { const one = {word, line, x, y: silk.height / 2 - y * size, letters, wide: measure(word, letters)}; x += one.wide + measure(" ", letters); return one; });
  });
  let shown = "";

  return {
    // Each word is woven in from its left end, dark thread on the pale silk.
    write(seen) {
      const stateList = wordList.map((_, k) => clamp(seen(k))), key = stateList.map((one) => one.toFixed(2)).join();
      if (key === shown) { return; }
      shown = key;
      hand.drawImage(base, 0, 0);
      wordList.forEach(({word, x, y, letters, wide: far}, k) => {
        if (!stateList[k]) { return; }
        hand.save();
        hand.beginPath();
        hand.rect(x - 0.1 * letters, y - letters * 1.1, (far + 0.2 * letters) * stateList[k], letters * 1.6);
        hand.clip();
        hand.font = `${letters}px "${font}"`;
        hand.fillStyle = "rgba(255,255,255,0.8)";
        hand.fillText(word, x, y + 3);
        hand.fillStyle = "#2c2220";
        hand.fillText(word, x, y);
        hand.globalCompositeOperation = "source-atop";
        hand.restore();
      });
      map.needsUpdate = true;
    },
    listRows(toScreen) {
      const spot = (x, y) => toScreen(sewn.localToWorld(new THREE.Vector3(x / size - label.wide / 2, label.tall / 2 - y / size, 0.004)));
      return lineList.map(({text}, line) => {
        const own = wordList.filter((one) => one.line === line), first = own[0], last = own.at(-1), a = spot(first.x, first.y), b = spot(last.x + last.wide, last.y), top = spot(first.x, first.y - first.letters);
        return {text, x: a.x, y: a.y, width: b.x - a.x, size: Math.abs(a.y - top.y)};
      });
    },
    cornerList: () => faceList.map(({x, y, w, h}) => [[x, y], [x + w, y], [x, y + h], [x + w, y + h]].map(([u, v]) =>
      sheet.localToWorld(new THREE.Vector3(-wide / 2 + rim + (u * image.naturalWidth - left) / cutWide * (wide - 2 * rim), tall / 2 - rim - (v * image.naturalHeight - top) / cutHigh * (tall - 2 * rim), 0)))),
  };
}

export {share};
