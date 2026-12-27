// A music box that is beautiful outside and clever inside (`musicbox_quote`, `musicbox_works`), and two paper rolls that run in step (`musicbox_rolls`). All
// places are in decimetres: the table's top lies at y 0, z comes to the viewer.
import * as THREE from "three";
import {HDRLoader} from "three/addons/loaders/HDRLoader.js";
import {clamp, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, placePhoto, toTexture} from "./daylight_room.mjs";
import {addBox, addRound, BOX, buildBox, buildWorks, cast, loadSurface, METAL, paint} from "./musicbox_pieces.mjs";
import {HOLES, ROLL, ROLL_LONG, SHUT_TRACK, TRACKS} from "./musicbox_plan.mjs";

const SHUTTER_SECONDS = 1 / 50, FULL_SAMPLES = 20, QUICK_SAMPLES = 8, STRIP = {wide: 3.04, tall: 1.78};
export const VIEW_DICT = {
  quote: {angle: 30, from: [0, 6.0, 13.5], to: [0, 0.82, -0.1]},
  shut: {angle: 30, from: [0, 8.4, 11.6], to: [0, 0.5, -0.5]},
  open: {angle: 30, from: [0, 7.8, 12.6], to: [0, 1.35, -0.4]},
  apart: {angle: 30, from: [0, 13.4, 14.8], to: [0, 0, 1.5]},
  rolls: {angle: 30, from: [0, 3.4, 16.2], to: [0, 2.2, 0]},
};

async function buildRoom(scene, {edge = 14, tableDeep = 24} = {}) {
  const wood = await loadSurface("hall/oak", {colour: "#f7ead2", repeat: [2.4, 2.4], roughness: 0.6, bumps: 0.6, extra: {envMapIntensity: 0.5}}), top = new THREE.Mesh(new THREE.BoxGeometry(30, 0.5, tableDeep), wood);
  top.position.set(0, -0.35, edge - tableDeep / 2);
  top.receiveShadow = true;
  top.castShadow = true;
  scene.add(top);
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(60, 40), paint("#cfd9dc", 0.95));
  wall.position.set(0, 5, edge - tableDeep - 0.2);
  wall.receiveShadow = true;
  scene.add(wall);
  if (edge < 10) {                                                                                  // the box stands on a chest of drawers: its front goes on under the paper
    [-1.28, -3.42].forEach((y) => {
      addBox(scene, wood, [9, 2.06, 0.3], [0, y - 0.38, edge - 0.32]);
      [-1.25, 1.25].forEach((x) => addRound(scene, METAL.brass(), [0.17, 0.24], [x, y - 0.38, edge - 0.08], {axis: "z", round: 40, end: 0.13}));
    });
    const deep = new THREE.Mesh(new THREE.PlaneGeometry(30, 20), paint("#6d5a45", 0.95));
    deep.position.set(0, -10.4, edge - 0.42);
    scene.add(deep);
  }
}

// The sun through a window with its bars, and the sky's soft light from all sides.
function lightRoom(scene, aimAt, half) {
  const sun = new THREE.DirectionalLight("#fff0d6", 4.1), dome = new THREE.DirectionalLight("#fdf7ee", 1.75), aim = new THREE.Vector3(...aimAt), from = new THREE.Vector3(-9, 13, 10);
  [[sun, half, 3], [dome, half, 1]].forEach(([light, wide, soft]) => {
    light.castShadow = true;
    light.shadow.mapSize.set(3072, 3072);
    Object.assign(light.shadow.camera, {left: -wide, right: wide, top: wide, bottom: -wide, near: 1, far: 50});
    Object.assign(light.shadow, {bias: -0.0005, normalBias: 0.02, radius: soft});
    light.target.position.copy(aim);
    scene.add(light, light.target);
  });

  return (k, count) => {
    const turn = k * 2.39996, ring = 0.7 * Math.sqrt((k + 0.5) / count), high = Math.acos(Math.sqrt(1 - (k + 0.5) / count * 0.94));
    sun.position.copy(aim).add(from).add(new THREE.Vector3(ring * Math.cos(turn), ring * Math.sin(turn), 0.5 * ring * Math.sin(turn * 1.7)));
    dome.position.set(aim.x + 20 * Math.sin(high) * Math.sin(turn), aim.y + 20 * Math.cos(high), aim.z + 20 * Math.sin(high) * Math.cos(turn) * (Math.cos(turn) < 0 ? 0.3 : 1));
  };
}

// scene kinds: "quote" (print: {src, faceList, lineList, font}), "works", "rolls" (names: {left, right}).
export async function openMusicBox({canvas, width, height, isQuick = false, kind, print = null, names = {}, font = "serif"}) {
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, width / height, 0.5, 90);
  const sky = await new HDRLoader().setDataType(THREE.FloatType).loadAsync("../../assets/book/reading-room.hdr");
  sky.mapping = THREE.EquirectangularReflectionMapping;
  Object.assign(scene, {environment: new THREE.PMREMGenerator(renderer).fromEquirectangular(sky).texture, environmentIntensity: 0.55, background: new THREE.Color("#cfd9dc")});
  await buildRoom(scene, kind === "quote" ? {edge: BOX.deep / 2 + 0.05} : {});
  const setLight = lightRoom(scene, kind === "works" ? [0, 0, 2.2] : [0, 1.4, 0], kind === "works" ? 7 : 5.5);

  let box = null, partList = [], card = null, rolls = null;
  if (kind === "rolls") {
    rolls = await buildRolls(scene, {names, font});
  } else {
    box = await buildBox({openAngle: kind === "quote" ? 1.72 : 1.85});
    box.box.position.y = 0.1;
    partList = buildWorks();
    partList.forEach(({group}) => box.box.add(group));
    scene.add(box.box);
    lineLid(box.lidInside);                                                                         // one box in the whole video: its lid is lined with satin, with and without the portrait
    if (print) { card = await layPrint({...print, box, font}); }
  }

  function setTo({lid = 1, outDict = {}, turned = 0, seen = () => 1, roll = null}) {
    box?.turn(lid);
    partList.forEach(({id, group, home, table, tilt, spin}, k) => {
      const out = outDict[id] ?? 0, high = Math.sin(Math.PI * out) * (2.1 + 0.12 * k);
      group.position.set(mix(home[0], table[0], out), mix(home[1], table[1] - 0.1, out) + high, mix(home[2], table[2], clamp(out * 1.25 - 0.18)));
      group.rotation.set(tilt[0] * out + spin * turned * (1 - out), tilt[1] * out, tilt[2] * out);
    });
    card?.write(seen);
    if (roll) { rolls?.setTo(roll); }
  }
  function placeCamera({view = {from: "quote", to: "quote", part: 0}, drift = 0}) {
    const a = VIEW_DICT[view.from], b = VIEW_DICT[view.to], aim = new THREE.Vector3(...a.to).lerp(new THREE.Vector3(...b.to), view.part);
    camera.fov = mix(a.angle, b.angle, view.part);
    camera.position.set(...a.from).lerp(new THREE.Vector3(...b.from), view.part).lerp(aim, 0.035 * drift);
    camera.lookAt(aim);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
  }
  const toScreen = (point) => { const spot = point.clone().project(camera); return {x: (spot.x + 1) / 2 * width, y: (1 - spot.y) / 2 * height}; };

  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;
  function draw(time, findState) {
    gatherer.start();
    for (let k = 0; k < count; k += 1) {
      const now = findState(time + ((k + 0.5) / count - 0.5) * SHUTTER_SECONDS);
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
  const findBox = (thing) => {
    const {min, max} = new THREE.Box3().setFromObject(thing), spotList = [min.x, max.x].flatMap((x) => [min.y, max.y].flatMap((y) => [min.z, max.z].map((z) => toScreen(new THREE.Vector3(x, y, z)))));
    return {left: Math.min(...spotList.map(({x}) => x)), right: Math.max(...spotList.map(({x}) => x)), top: Math.min(...spotList.map(({y}) => y)), bottom: Math.max(...spotList.map(({y}) => y))};
  };

  return {
    draw,
    listParts: () => partList.map(({id, group}) => ({id, ...findBox(group)})),
    listRows: () => card?.listRows(toScreen) ?? [],
    listNames: () => rolls?.listNames(toScreen) ?? [],
    listFaceBoxes: () => (card?.cornerList() ?? []).map((list) => {
      const spotList = list.map(toScreen), xList = spotList.map(({x}) => x), yList = spotList.map(({y}) => y);
      return {left: Math.min(...xList), right: Math.max(...xList), top: Math.min(...yList), bottom: Math.max(...yList)};
    }),
  };
}

// The lid's inside where no portrait lies in it: quilted red satin.
function lineLid(lidInside) {
  const satin = new THREE.Mesh(new THREE.PlaneGeometry(BOX.wide - 0.3, BOX.deep - 0.3, 90, 90), new THREE.MeshPhysicalMaterial({color: "#8e3444", roughness: 0.45, sheen: 0.7, sheenColor: new THREE.Color("#f2b3bd"), side: THREE.DoubleSide})), place = satin.geometry.getAttribute("position");
  for (let k = 0; k < place.count; k += 1) { place.setZ(k, 0.05 * Math.abs(Math.sin((place.getX(k) + place.getY(k)) * 5.2) * Math.sin((place.getX(k) - place.getY(k)) * 5.2))); }
  satin.geometry.computeVertexNormals();
  satin.receiveShadow = true;
  satin.position.z = 0.02;
  lidInside.add(satin);
}

// The person's photo in the open lid, and a strip of music paper that hangs out of the box, into which their words are punched.
async function layPrint({box, src, faceList = [], lineList, font}) {
  const detail = 580, wide = BOX.wide - 0.62, tall = BOX.deep - 0.52, image = await loadImage(src), canvas = makeCanvas(wide * detail, tall * detail), pen = canvas.getContext("2d");
  const cut = placePhoto({image, faceList, src}, {width: wide * detail, height: tall * detail}, {leastPixels: 0.35, place: "in the lid", faceAt: 0.44}), [left, top, cutWide, cutHigh] = cut;
  pen.imageSmoothingQuality = "high";
  pen.drawImage(image, ...cut, 0, 0, canvas.width, canvas.height);
  const sheet = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), new THREE.MeshStandardMaterial({map: toTexture(canvas, true), roughness: 0.55, envMapIntensity: 0.5}));
  sheet.receiveShadow = true;
  sheet.position.z = 0.09;
  box.lidInside.add(sheet);
  const brass = METAL.brass();
  [-1, 1].forEach((side) => {
    addBox(box.lidInside, brass, [0.06, tall + 0.1, 0.1], [side * (wide / 2 + 0.02), 0, 0.06]);
    addBox(box.lidInside, brass, [wide + 0.1, 0.06, 0.1], [0, side * (tall / 2 + 0.02), 0.06]);
  });

  // the paper: it comes over the box's front edge and hangs down before the table
  const size = 620, paper = makeCanvas(STRIP.wide * size, STRIP.tall * size), base = makeCanvas(paper.width, paper.height), brush = base.getContext("2d"), hand = paper.getContext("2d"), map = toTexture(paper, true);
  brush.fillStyle = "#f3ead2";
  brush.fillRect(0, 0, base.width, base.height);
  for (let k = 0; k < 5200; k += 1) {
    brush.fillStyle = `rgba(${noise(k) > 0.5 ? "255,252,240" : "150,120,70"},${0.05 + 0.07 * noise(k + 0.3)})`;
    brush.fillRect(noise(k + 0.1) * base.width, noise(k + 0.2) * base.height, 14 * noise(k + 0.7), 2);
  }
  const punch = (to, x, y, holeWide, holeTall) => {                                                 // a hole in the paper: dark inside, a pale lower edge that the light catches
    to.fillStyle = "rgba(255,255,255,0.9)";
    to.beginPath();
    to.roundRect(x + 1.5, y + 3, holeWide, holeTall, Math.min(holeWide, holeTall) / 2);
    to.fill();
    to.fillStyle = "#3a2a20";
    to.beginPath();
    to.roundRect(x, y, holeWide, holeTall, Math.min(holeWide, holeTall) / 2);
    to.fill();
  };
  for (let y = 26; y < base.height - 20; y += 58) { [36, base.width - 60].forEach((x) => punch(brush, x, y, 24, 24)); }
  const strip = new THREE.PlaneGeometry(STRIP.wide, STRIP.tall, 24, 60), place = strip.getAttribute("position");
  for (let k = 0; k < place.count; k += 1) { const down = 0.5 - place.getY(k) / STRIP.tall; place.setZ(k, 0.05 * Math.sin(down * 3.1) + 0.16 * down * down + 0.012 * Math.sin(place.getX(k) * 2.2 + 1)); }
  strip.computeVertexNormals();
  const hung = cast(new THREE.Mesh(strip, new THREE.MeshStandardMaterial({map, roughness: 0.85, side: THREE.DoubleSide, envMapIntensity: 0.6}))), slot = 0.74;
  hung.position.set(0, slot - STRIP.tall / 2, BOX.deep / 2 + 0.07);
  box.box.add(hung);
  addBox(box.box, brass, [STRIP.wide + 0.14, 0.09, 0.12], [0, slot + 0.02, BOX.deep / 2 + 0.05]);

  hand.font = "100px serif";
  const letters = (tall2) => { hand.font = `${tall2}px "${font}"`; }, measure = (text, tall2) => { letters(tall2); return hand.measureText(text).width; }, middle = STRIP.tall / 2 - 0.03;
  const wordList = lineList.flatMap(({text, size: high, y}, line) => {
    const own = high * size;
    let x = paper.width / 2 - measure(text, own) / 2;
    return text.split(" ").map((word) => { const one = {word, line, x, y: (middle - y) * size, own, wide: measure(word, own)}; x += one.wide + measure(" ", own); return one; });
  });
  let shown = "";

  return {
    write(seen) {
      const stateList = wordList.map((_, k) => clamp(seen(k))), key = stateList.map((one) => one.toFixed(2)).join();
      if (key === shown) { return; }
      shown = key;
      hand.drawImage(base, 0, 0);
      wordList.forEach(({word, x, y, own, wide: far}, k) => {
        if (!stateList[k]) { return; }
        hand.save();
        hand.beginPath();
        hand.rect(x - 0.1 * own, y - own * 1.1, (far + 0.2 * own) * stateList[k], own * 1.6);
        hand.clip();
        letters(own);
        hand.fillStyle = "rgba(255,255,255,0.95)";
        hand.fillText(word, x + 1.5, y + 3.5);
        hand.fillStyle = "#33241b";
        hand.fillText(word, x, y);
        hand.restore();
      });
      map.needsUpdate = true;
    },
    listRows(toScreen) {
      const spot = (x, y) => toScreen(hung.localToWorld(new THREE.Vector3(x / size - STRIP.wide / 2, STRIP.tall / 2 - y / size, 0.08)));
      return lineList.map(({text}, line) => {
        const mine = wordList.filter((one) => one.line === line), first = mine[0], last = mine.at(-1), a = spot(first.x, first.y), b = spot(last.x + last.wide, last.y), high = spot(first.x, first.y - first.own);
        return {text, x: a.x, y: a.y, width: b.x - a.x, size: Math.abs(a.y - high.y)};
      });
    },
    cornerList: () => faceList.map(({x, y, w, h}) => [[x, y], [x + w, y], [x, y + h], [x + w, y + h]].map(([u, v]) =>
      sheet.localToWorld(new THREE.Vector3(-wide / 2 + (u * image.naturalWidth - left) / cutWide * wide, tall / 2 - (v * image.naturalHeight - top) / cutHigh * tall, 0)))),
  };
}

// Two frames side by side, each with a paper roll that runs over a brass bar. Where a hole passes the bar, the lamp above its track lights up: the same one in both.
async function buildRolls(scene, {names, font}) {
  const wood = await loadSurface("book/table", {colour: "#ffc79a", repeat: [0.8, 0.8], roughness: 0.36, bumps: 0.3, extra: {clearcoat: 0.85, clearcoatRoughness: 0.12}}), brass = METAL.brass(), steel = METAL.steel();
  const wide = 1.62, tall = 4.7, apart = 1.06, paperWide = 1.26, detail = 380, step = paperWide * 0.84 / TRACKS, trackAt = (track) => (track - (TRACKS - 1) / 2) * step, barHigh = 2.75, sideList = [];
  const paper = makeCanvas(paperWide * detail, ROLL_LONG * detail), pen = paper.getContext("2d");
  pen.fillStyle = "#f3ead2";
  pen.fillRect(0, 0, paper.width, paper.height);
  pen.fillStyle = "rgba(160,120,70,0.28)";
  for (let track = 0; track < TRACKS; track += 1) { pen.fillRect((paperWide / 2 + trackAt(track)) * detail - 1, 0, 2, paper.height); }
  HOLES.forEach(({track, at}) => {
    const x = (paperWide / 2 + trackAt(track) - 0.052) * detail, y = at * detail;
    pen.fillStyle = "rgba(255,255,255,0.95)";
    pen.beginPath();
    pen.roundRect(x + 2, y + 4, 0.104 * detail, ROLL.hole * detail, 0.05 * detail);
    pen.fill();
    pen.fillStyle = "#33241b";
    pen.beginPath();
    pen.roundRect(x, y, 0.104 * detail, ROLL.hole * detail, 0.05 * detail);
    pen.fill();
  });
  [-1, 1].forEach((side) => {
    const frame = new THREE.Group(), map = Object.assign(toTexture(paper, true), {wrapT: THREE.RepeatWrapping}), glowList = [];
    frame.position.set(side * apart, 0, 0);
    [-1, 1].forEach((end) => addBox(frame, wood, [0.14, tall, 0.6], [end * (wide / 2 + 0.07), tall / 2, 0]));
    addBox(frame, wood, [wide + 0.28, 0.16, 0.7], [0, tall + 0.08, 0]);
    addBox(frame, wood, [wide + 0.28, 0.3, 0.7], [0, 0.05, 0]);
    addBox(frame, paint("#5a2d33", 0.95), [wide, tall, 0.04], [0, tall / 2, -0.26]);
    const drumList = [0.62, 4.3].map((y) => {                                                       // the two drums the paper goes round
      const drum = new THREE.Group();
      addRound(drum, paint("#efe5cb", 0.8), [0.24, paperWide], [0, 0, 0], {axis: "x", round: 60});
      [-1, 1].forEach((end) => { addRound(drum, brass, [0.31, 0.05], [end * (paperWide / 2 + 0.04), 0, 0], {axis: "x", round: 50}); addRound(drum, steel, [0.05, 0.2], [end * (paperWide / 2 + 0.12), 0, 0], {axis: "x", round: 20}); });
      drum.position.set(0, y, 0);
      frame.add(drum);
      return drum;
    });
    const long = drumList[1].position.y - drumList[0].position.y, sheet = cast(new THREE.Mesh(new THREE.PlaneGeometry(paperWide, long), new THREE.MeshStandardMaterial({map, roughness: 0.85, side: THREE.DoubleSide, envMapIntensity: 0.6})));
    map.repeat.set(1, -long / ROLL_LONG);
    sheet.position.set(0, (drumList[0].position.y + drumList[1].position.y) / 2, 0.245);
    frame.add(sheet);
    // the brass bar the holes pass, one lamp above each track
    addBox(frame, brass, [paperWide + 0.2, 0.09, 0.08], [0, barHigh - 0.1, 0.3]);
    addBox(frame, brass, [paperWide + 0.2, 0.24, 0.1], [0, barHigh + 0.22, 0.31]);
    for (let track = 0; track < TRACKS; track += 1) {
      const glass = new THREE.MeshStandardMaterial({color: "#75695a", emissive: "#ff7a08", emissiveIntensity: 0, roughness: 0.2}), lamp = cast(new THREE.Mesh(new THREE.SphereGeometry(0.066, 30, 20), glass));
      lamp.position.set(trackAt(track), barHigh + 0.22, 0.37);
      frame.add(lamp);
      glowList.push(glass);
    }
    const peg = new THREE.Group();                                                                  // what shuts one track: an iron clip that comes from the front
    addBox(peg, paint("#2d2f33", 0.45, {metalness: 0.6}), [0.15, 0.46, 0.09], [0, 0, 0]);
    addBox(peg, paint("#b3261e", 0.6), [0.17, 0.14, 0.11], [0, 0.02, 0]);
    peg.position.set(trackAt(SHUT_TRACK), barHigh + 0.1, 0.5);
    frame.add(peg);
    const plate = names[side < 0 ? "left" : "right"] ? buildPlate(names[side < 0 ? "left" : "right"], font, wide) : null;
    if (plate) { plate.mesh.position.set(0, tall + 0.52, 0.3); frame.add(plate.mesh); }
    scene.add(frame);
    sideList.push({side, map, glowList, peg, plate, drumList});
  });

  return {
    setTo({far, track, shut, names: seenDict}) {
      sideList.forEach(({side, map, glowList, peg, plate, drumList}) => {
        const barAt = barHigh - drumList[0].position.y;                                             // how high over the sheet's foot the holes are read
        map.offset.y = 1 - ((far - barAt) % ROLL_LONG) / ROLL_LONG;                                  // the paper runs down, and what lies `far` along it stands at the bar
        drumList.forEach((drum) => { drum.rotation.x = far / 0.24; });
        glowList.forEach((glass, k) => { glass.emissiveIntensity = k === track && !(shut > 0.5 && k === SHUT_TRACK) ? 1.5 : 0; });
        peg.visible = shut > 0;
        peg.position.z = mix(2.2, 0.42, shut);
        if (plate) { const seen = seenDict[side < 0 ? "left" : "right"]; plate.mesh.visible = seen > 0; plate.mesh.scale.setScalar(Math.max(0.01, mix(0.8, 1, seen))); }
      });
    },
    listNames: (toScreen) => sideList.filter(({plate}) => plate?.mesh.visible).map(({plate}) => {
      const [a, b] = [[-1, -1], [1, 1]].map(([x, y]) => toScreen(plate.mesh.localToWorld(new THREE.Vector3(x * plate.textWide / 2, y * plate.textTall / 2, 0.03))));
      return {text: plate.text, x: a.x, y: a.y, width: b.x - a.x, size: Math.abs(a.y - b.y)};
    }),
  };
}

// A small brass plate with a name cut into it.
function buildPlate(text, font, most) {
  const detail = 420, tall = 0.44, canvas = makeCanvas(most * detail, tall * detail), pen = canvas.getContext("2d");
  let size = 0.32 * detail;
  pen.font = `${size}px "${font}"`;
  size *= Math.min(1, (most - 0.2) * detail / pen.measureText(text).width);
  pen.font = `${size}px "${font}"`;
  const textWide = pen.measureText(text).width / detail;
  pen.fillStyle = "#f3e3b4";
  pen.fillRect(0, 0, canvas.width, canvas.height);
  Object.assign(pen, {textAlign: "center", textBaseline: "middle", fillStyle: "#2c2018"});
  pen.fillText(text, canvas.width / 2, canvas.height / 2 + 4);
  const wide = textWide + 0.24, mesh = new THREE.Group(), map = toTexture(canvas, true), face = new THREE.Mesh(new THREE.PlaneGeometry(wide, tall), new THREE.MeshStandardMaterial({map, roughness: 0.5}));
  map.repeat.set(wide / most, 1);
  map.offset.set((1 - wide / most) / 2, 0);
  addBox(mesh, METAL.brass(), [wide + 0.05, tall + 0.05, 0.05], [0, 0, 0]);
  face.position.z = 0.027;
  mesh.add(face);

  return {mesh, text, textWide, textTall: size / detail};
}
