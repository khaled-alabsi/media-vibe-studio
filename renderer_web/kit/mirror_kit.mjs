// An actor's dressing table by day: an old mirror swings on two posts before a pale wall, each side of it shows a photo or only the empty glass,
// words are written on the glass with a stick of red greasepaint, and bulbs beside the mirror come on and go out.
import * as THREE from "three";
import {clamp, ease, lightRoom, makeGatherer, mix, noise, openRenderer, share, smoothNoise} from "./daylight_room.mjs";
import {GLASS, HAND, makeSide, paintStreaks, RED} from "./mirror_glass.mjs";
import {SWING_SECONDS} from "./mirror_plan.mjs";

const HAND_FILE = "../../assets/downloaded/fonts/CaveatBrush-Regular.ttf", WOOD_FOLDER = "../../assets/book/";
const FRAME = 0.15, MIRROR_Y = 0.22, TABLE_TOP = -1.72, WALL = -1.95;               // the wall stands behind the circle in which the mirror swings
const SUN = {place: [-3.4, 3.1, 5.4], target: [0.1, 0.2, 0], power: 210, angle: 0.5}, ROOM_LIGHT = 0.75;
const BRASS = "#c8a04a", BULBS = {x: 1.86, each: 5, low: -1.2, step: 0.78};         // far behind the mirror they show just beside its posts
const FULL_SAMPLES = 16, QUICK_SAMPLES = 3, SHUTTER = 1 / 60, SOFT_EDGE = 0.55;     // the pictures of one frame; how far apart they stand, in seconds and in pixels
const VIEW_SECONDS = 1.4;

const roundedShape = (wide, high, round) => {
  const shape = new THREE.Shape(), x = wide / 2, y = high / 2;
  shape.moveTo(-x + round, -y);
  shape.lineTo(x - round, -y).quadraticCurveTo(x, -y, x, -y + round).lineTo(x, y - round).quadraticCurveTo(x, y, x - round, y);
  shape.lineTo(-x + round, y).quadraticCurveTo(-x, y, -x, y - round).lineTo(-x, -y + round).quadraticCurveTo(-x, -y, -x + round, -y);

  return shape;
};

// Puts a thing into the room: it throws a shadow and takes one.
function put(parent, geometry, material, [x, y, z] = [0, 0, 0], [turnX, turnY, turnZ] = [0, 0, 0]) {
  const thing = new THREE.Mesh(geometry, material);
  thing.position.set(x, y, z);
  thing.rotation.set(turnX, turnY, turnZ);
  thing.castShadow = thing.receiveShadow = true;
  parent.add(thing);

  return thing;
}
const paintWith = (colour, roughness, metalness = 0) => new THREE.MeshStandardMaterial({color: colour, roughness, metalness});

async function loadWood(across, down, tint) {
  const loader = new THREE.TextureLoader();
  const [map, bumpMap] = await Promise.all(["table-colour.jpg", "table-bumps.jpg"].map((name) => loader.loadAsync(WOOD_FOLDER + name)));
  [map, bumpMap].forEach((one) => { one.wrapS = one.wrapT = THREE.RepeatWrapping; one.repeat.set(across, down); });
  map.colorSpace = THREE.SRGBColorSpace;

  return new THREE.MeshStandardMaterial({map, bumpMap, bumpScale: 1.2, roughness: 0.5, color: tint});
}

async function buildTable(scene) {
  const brass = paintWith(BRASS, 0.3, 0.9);
  put(scene, new THREE.PlaneGeometry(16, 14), paintWith("#cfd9d6", 0.95), [0, 0, WALL]).castShadow = false;
  put(scene, new THREE.BoxGeometry(9, 0.16, 4.1), await loadWood(2.6, 1.3, "#ffffff"), [0, TABLE_TOP - 0.08, 0.1]);
  put(scene, new THREE.BoxGeometry(8.8, 1.6, 0.1), await loadWood(2.6, 0.5, "#e6d3c0"), [0, TABLE_TOP - 0.96, 2.02]);     // the drawers under it
  put(scene, new THREE.BoxGeometry(0.02, 1.2, 0.02), paintWith("#1c0e08", 1), [0, TABLE_TOP - 0.9, 2.075]);
  [-1, 1].forEach((side) => put(scene, new THREE.SphereGeometry(0.075, 28, 20), brass, [side * 0.85, TABLE_TOP - 0.62, 2.13]));
  // the powder box and three sticks of greasepaint
  put(scene, new THREE.CylinderGeometry(0.27, 0.27, 0.2, 48), paintWith("#e8d9c4", 0.6), [-0.95, TABLE_TOP + 0.1, 1.25]);
  put(scene, new THREE.CylinderGeometry(0.285, 0.285, 0.05, 48), brass, [-0.95, TABLE_TOP + 0.22, 1.25]);
  put(scene, new THREE.SphereGeometry(0.17, 40, 24, 0, Math.PI * 2, 0, Math.PI / 2), paintWith("#f3e6e2", 1), [-0.95, TABLE_TOP + 0.24, 1.25]);
  [["#a3121f", 0.75, 0.2], ["#d9a183", 0.98, -0.15], ["#3b2a22", 1.12, 0.35]].forEach(([colour, x, turn]) => {
    put(scene, new THREE.CylinderGeometry(0.055, 0.055, 0.42, 24), brass, [x, TABLE_TOP + 0.056, 1.35], [Math.PI / 2, 0, turn]);
    put(scene, new THREE.CylinderGeometry(0.04, 0.046, 0.12, 24), paintWith(colour, 0.5), [x + Math.sin(turn) * 0.27, TABLE_TOP + 0.056, 1.35 + Math.cos(turn) * 0.27], [Math.PI / 2, 0, turn]);
  });
}

// The mirror and its posts: {mirror, faceList: [front, back], streaks}.
function buildMirror(scene, wood) {
  const mirror = new THREE.Group(), outer = roundedShape(GLASS.wide + 2 * FRAME, GLASS.high + 2 * FRAME, 0.3);
  outer.holes.push(roundedShape(GLASS.wide - 0.03, GLASS.high - 0.03, 0.2));
  const frame = new THREE.ExtrudeGeometry(outer, {depth: 0.09, bevelEnabled: true, bevelSize: 0.035, bevelThickness: 0.035, bevelSegments: 5, curveSegments: 20});
  frame.translate(0, 0, -0.045);
  put(mirror, frame, wood);
  const glass = new THREE.ShapeGeometry(roundedShape(GLASS.wide, GLASS.high, 0.21), 20), place = glass.attributes.position, uv = glass.attributes.uv;
  for (let k = 0; k < place.count; k += 1) {
    uv.setXY(k, place.getX(k) / GLASS.wide + 0.5, place.getY(k) / GLASS.high + 0.5);
  }
  const streaks = paintStreaks(), faceList = [1, -1].map((side) => {
    const turn = side > 0 ? 0 : Math.PI, face = put(mirror, glass, new THREE.MeshPhysicalMaterial({roughness: 0.62, clearcoat: 1, clearcoatRoughness: 0.06, envMapIntensity: 0.9}), [0, 0, side * 0.02], [turn, 0, 0]);
    const shine = put(mirror, glass, new THREE.MeshBasicMaterial({map: streaks, transparent: true, opacity: 0.32, blending: THREE.AdditiveBlending, depthWrite: false}), [0, 0, side * 0.024], [turn, 0, 0]);
    face.castShadow = shine.castShadow = shine.receiveShadow = false;
    return face;
  });
  mirror.position.y = MIRROR_Y;
  scene.add(mirror);
  [-1, 1].forEach((side) => {
    const x = side * (GLASS.wide / 2 + FRAME + 0.13);
    put(scene, new THREE.CylinderGeometry(0.055, 0.075, 2.25, 28), wood, [x, TABLE_TOP + 1.12, 0]);
    put(scene, new THREE.SphereGeometry(0.1, 28, 20), wood, [x, TABLE_TOP + 2.32, 0]);
    put(scene, new THREE.CylinderGeometry(0.16, 0.2, 0.1, 32), wood, [x, TABLE_TOP + 0.05, 0]);
    put(scene, new THREE.BoxGeometry(0.2, 0.07, 0.9), wood, [x, TABLE_TOP + 0.035, 0]);
    put(scene, new THREE.CylinderGeometry(0.07, 0.07, 0.2, 24), wood, [x, MIRROR_Y, 0], [0, 0, Math.PI / 2]);
  });

  return {mirror, faceList, streaks};
}

// Two bars of bulbs at the wall: setBulbs(part) lights them one after the other, from 0 (all dark) to 1 (all burn).
function buildBulbs(scene, wood) {
  const bulbList = [-1, 1].flatMap((side) => {
    put(scene, new THREE.BoxGeometry(0.24, 3.9, 0.08), wood, [side * BULBS.x, 0.35, WALL + 0.05]);
    return Array.from({length: BULBS.each}, (_, k) => {
      const bulb = put(scene, new THREE.SphereGeometry(0.125, 32, 24), new THREE.MeshStandardMaterial({emissive: "#ffd89a", roughness: 0.25}), [side * BULBS.x, BULBS.low + k * BULBS.step, WALL + 0.2]);
      const glow = new THREE.PointLight("#ffd9a0", 0, 3.6, 2);
      bulb.castShadow = false;
      glow.position.set(side * BULBS.x, BULBS.low + k * BULBS.step, WALL + 0.45);
      scene.add(glow);
      return {bulb, glow, order: 2 * k + (side + 1) / 2};
    });
  });
  const dark = new THREE.Color("#8f8a80"), warm = new THREE.Color("#fff6e4");

  return (lit) => bulbList.forEach(({bulb, glow, order}) => {
    const part = clamp(lit * bulbList.length - order);
    bulb.material.emissiveIntensity = 1.5 * part;
    bulb.material.color.copy(dark).lerp(warm, part);
    glow.intensity = 0.9 * part;
  });
}

function buildStick(scene) {
  const stick = new THREE.Group();
  put(stick, new THREE.CylinderGeometry(0.052, 0.03, 0.16, 24), paintWith(RED, 0.45), [0, 0.08, 0]);
  put(stick, new THREE.CylinderGeometry(0.062, 0.062, 0.62, 28), paintWith(BRASS, 0.28, 0.9), [0, 0.46, 0]);
  put(stick, new THREE.CylinderGeometry(0.066, 0.066, 0.05, 28), paintWith("#8d6a24", 0.3, 0.9), [0, 0.2, 0]);
  stick.rotation.set(0.95, 0, -0.62);
  scene.add(stick);

  return stick;
}

// The mirror's swing: quick, a little past its place, and then at rest.
const swing = (part) => part >= 1 ? 1 : ease(clamp(part / 0.72)) + (part > 0.72 ? 0.035 * Math.sin((part - 0.72) / 0.28 * Math.PI * 2) * (1 - part) / 0.28 : 0);

// The value of a list of moments ([{from, <name>, seconds?}]) at a second; a moment that comes while the last one is still on its way takes over from there.
const follow = (list, time, name) => list.slice(1).reduce((now, one) => mix(now, one[name], ease(share(time, one.from, one.from + (one.seconds ?? VIEW_SECONDS)))), list[0][name]);

// sideList: [{id, src?, faceList?, textList?, momentList?}], one for each state of the mirror, the first at the start; turnList: the second of each swing;
// viewList: [{from, x, y, far, seconds?}]; bulbList: [{from, lit, seconds?}].
export async function openMirror({canvas, width, height, sideList, turnList = [], viewList, bulbList = [{from: -9, lit: 0}], isQuick = false}) {
  document.fonts.add(await new FontFace(HAND, `url(${HAND_FILE})`).load());
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, width / height, 0.1, 60);
  const {moveSun} = await lightRoom(scene, renderer, SUN);
  scene.environmentIntensity = ROOM_LIGHT;
  await buildTable(scene);
  const wood = await loadWood(0.45, 0.45, "#e2bd92"), {mirror, faceList, streaks} = buildMirror(scene, wood), setBulbs = buildBulbs(scene, wood), stick = buildStick(scene);
  const paintedDict = {};                                                             // a photo that comes back is painted once
  const sides = [];
  for (const [k, side] of sideList.entries()) {
    sides.push(paintedDict[side.id] ??= await makeSide(side, 7 + 3.1 * k));
  }

  // How often the mirror has swung at a second: 1.5 is half way between its second and its third side.
  const findTurn = (time) => {
    const turned = turnList.filter((from) => time >= from).length;
    return turned ? turned - 1 + swing(share(time, turnList[turned - 1], turnList[turned - 1] + SWING_SECONDS)) : 0;
  };
  const setCamera = (time) => {
    const x = follow(viewList, time, "x") + (smoothNoise(time * 0.21) - 0.5) * 0.05, y = follow(viewList, time, "y") + (smoothNoise(time * 0.17 + 9) - 0.5) * 0.04;
    camera.position.set(x * 0.6, y + 0.55, follow(viewList, time, "far"));
    camera.lookAt(x, y, 0);
  };
  const setTo = (time) => {
    const turn = findTurn(time), shown = Math.floor(turn + 1e-6);
    mirror.rotation.x = -Math.PI * turn - 0.05;
    streaks.offset.y = 0.12 + 1.6 * turn + 0.05 * Math.sin(time * 0.35);
    faceList.forEach((face, side) => {                                                // the side that faces the viewer, and the one that comes next
      const {texture} = sides[Math.min(shown % 2 === side ? shown : shown + 1, sides.length - 1)];
      if (face.material.map !== texture) {
        face.material.map = texture;
        face.material.needsUpdate = true;
      }
    });
    const tip = sides[Math.min(shown, sides.length - 1)].write(time);
    stick.visible = tip !== null;
    if (tip) {
      stick.position.set(tip.x, MIRROR_Y + tip.y, 0.05);
    }
    setBulbs(follow(bulbList, time, "lit"));
    setCamera(time);
  };
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES, golden = Math.PI * (3 - Math.sqrt(5));

  // Where a point of the resting glass stands in the frame at a second, in the frame's pixels.
  const findOnScreen = (time, x, y) => {
    setCamera(time);
    camera.clearViewOffset();
    camera.updateMatrixWorld();
    const place = new THREE.Vector3(x, MIRROR_Y + y * Math.cos(0.05), 0.02 - y * Math.sin(0.05)).project(camera);
    return {x: (place.x + 1) / 2 * width, y: (1 - place.y) / 2 * height};
  };

  return {
    // The written lines where they stand: {rowList: [{text, x, y, width, size}]}.
    placePage(id, time = 0) {
      const {wordList} = sides[sideList.findIndex((side) => side.id === id)], rowList = [];
      for (let row = 0; wordList.some((word) => word.row === row); row += 1) {
        const words = wordList.filter((word) => word.row === row), last = words.at(-1), from = findOnScreen(time, words[0].left, words[0].base), to = findOnScreen(time, last.left + last.roomWidth, last.base);
        rowList.push({text: words.map((word) => word.text).join(" "), x: from.x, y: from.y, width: to.x - from.x, size: last.size * (to.x - from.x) / (last.x + last.width - words[0].x)});
      }

      return {rowList};
    },
    // What a viewer sees at a second: {shownId, isMoving, litShare, frameBox}; `frameBox` is the mirror's frame at rest.
    readMirror(time) {
      const turn = findTurn(time), corner = [GLASS.wide / 2 + FRAME, GLASS.high / 2 + FRAME], [left, right] = [findOnScreen(time, -corner[0], corner[1]), findOnScreen(time, corner[0], -corner[1])];
      return {shownId: sideList[Math.min(Math.round(turn), sideList.length - 1)].id, isMoving: turnList.some((from) => time >= from && time < from + SWING_SECONDS), litShare: follow(bulbList, time, "lit"),
              frameBox: {left: left.x, top: left.y, right: right.x, bottom: right.y}};
    },
    draw(time) {
      gatherer.start();
      for (let k = 0; k < count; k += 1) {
        const ring = SOFT_EDGE * Math.sqrt((k + 0.5) / count);
        setTo(time + (k / count - 0.5) * SHUTTER);
        moveSun(k, count);
        camera.setViewOffset(width, height, ring * Math.cos(k * golden), ring * Math.sin(k * golden), width, height);
        gatherer.add(scene, camera, 1 / count);
      }
      gatherer.show(time);
    },
  };
}
