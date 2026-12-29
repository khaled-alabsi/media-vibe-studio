// A gramophone plays the singer's own record on a table in the sun, and the viewer walks round it: the needle goes down and is lifted, the record comes
// to speed and runs out, and sleeves with photos and a telegram are put down beside it. The build stops the video's music with the needle
// (`record_player_sound_service.py`).
import * as THREE from "three";

import {ARM, buildMachine, buildRoom, FONT, PIVOT} from "./gramophone_machine.mjs";
import {buildSleeve, buildTelegram, COME_SECONDS, LAY_SECONDS} from "./gramophone_sleeve.mjs";
import {clamp, ease, lightRoom, makeGatherer, mix, noise, openRenderer, share, smoothNoise} from "./daylight_room.mjs";

const FONT_FILE = "../../assets/downloaded/fonts/PlayfairDisplay-Variable.ttf", SUN = {place: [-3.4, -3.2, 4.3], target: [0.1, 0.4, 0.7], power: 330, angle: 0.5}, SHADOWS = {near: 1, far: 14}, ROOM_LIGHT = 0.46;
const FULL_SAMPLES = 16, QUICK_SAMPLES = 3, SHUTTER = 1 / 60, LENS = 0.012, GOLDEN = Math.PI * (3 - Math.sqrt(5));   // the pictures of one frame: how far apart in seconds, and how wide the lens is open
const TURNS_A_SECOND = 78 / 60, STEPS_A_SECOND = 60, SPEED_UP = 1 / 55, RUN_OUT = 1 / 110;                 // a record of 78 turns a minute comes to speed in a second and runs out in two
const NEEDLE_SECONDS = 0.55, SIDE_SECONDS = 180, VIEW_SECONDS = 1.6, VIEW_FIELDS = ["x", "y", "z", "far", "low", "side"];

// playList: [{from, on}]. Gives {findTurn(second), findLift(second), isOn(second)}: the record's turns so far, and how far the needle is lifted (1: off the record).
function followNeedle(playList, seconds) {
  const findStep = (time) => playList.findLast((one) => time >= one.from) || playList[0], turnList = [0];
  let speed = playList[0].on ? 1 : 0;
  for (let k = 0; k < Math.ceil(seconds + 2) * STEPS_A_SECOND; k += 1) {
    speed = clamp(speed + (findStep(k / STEPS_A_SECOND).on ? SPEED_UP : -RUN_OUT));
    turnList.push(turnList.at(-1) + speed * TURNS_A_SECOND / STEPS_A_SECOND);
  }

  return {
    isOn: (time) => findStep(time).on,
    findTurn(time) {
      const at = clamp(time * STEPS_A_SECOND, 0, turnList.length - 2), k = Math.floor(at);
      return mix(turnList[k], turnList[k + 1], at - k);
    },
    findLift(time) {
      const step = findStep(time), part = ease(share(time, step.from, step.from + NEEDLE_SECONDS));
      return step.on ? 1 - part : part;
    },
  };
}

// label: {singer, titleLines, year}; thingList: [{id, kind: "photo" | "telegram", from, to, src?, faceList?, name?, lines?, textList?, momentList?}];
// playList and viewList: as `gramophone_plan.mjs` gives them. tool: the name a refusal says.
export async function openGramophone({canvas, width, height, label, thingList, playList, viewList, seconds, tool, isQuick = false}) {
  document.fonts.add(await new FontFace(FONT, `url(${FONT_FILE})`, {weight: "400 900"}).load());
  const renderer = openRenderer(canvas, width, height), gatherer = makeGatherer(renderer, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, width / height, 0.05, 40);
  camera.up.set(0, 0, 1);
  const {sun, moveSun} = await lightRoom(scene, renderer, SUN);
  Object.assign(sun.shadow.camera, SHADOWS);
  scene.environmentIntensity = ROOM_LIGHT;
  await buildRoom(scene);
  const {record, arm} = buildMachine(scene, label), needle = followNeedle(playList, seconds), shownList = [];
  for (const [k, spec] of thingList.entries()) {
    shownList.push({...spec, thing: spec.kind === "photo" ? await buildSleeve(scene, spec, k, tool) : buildTelegram(scene, spec)});
  }

  const setTo = (time) => {
    const turn = needle.findTurn(time) * Math.PI * 2, lift = needle.findLift(time);
    record.rotation.set(0.006 * Math.sin(turn), 0.006 * Math.cos(turn), -turn);                             // no old record lies quite even
    arm.rotation.set(-0.16 * lift, 0, -mix(ARM.start, ARM.end, clamp(time / SIDE_SECONDS)) + 0.4 * lift);   // the needle goes slowly inward
    arm.position.z = PIVOT.z + 0.004 * Math.sin(turn);
    shownList.forEach(({thing, from, to}) => thing.move(time, from, to));
  };
  const setCamera = (time, ringX = 0, ringY = 0) => {
    const {x, y, z, far, low, side} = viewList.slice(1).reduce((now, view) => {
      const part = ease(share(time, view.from, view.from + (view.seconds || VIEW_SECONDS)));
      return Object.fromEntries(VIEW_FIELDS.map((name) => [name, mix(now[name], view[name], part)]));
    }, viewList[0]);
    const swing = side + 0.03 * (smoothNoise(time * 0.2) - 0.5);
    camera.position.set(x + far * Math.sin(swing) * Math.cos(low) + ringX, y - far * Math.cos(swing) * Math.cos(low), z + far * Math.sin(low) + ringY);
    camera.lookAt(x, y, z);
    camera.updateMatrixWorld();
  };
  const setStill = (time) => {
    setTo(time);
    camera.clearViewOffset();
    setCamera(time);
  };
  const findOnScreen = (part, x, y) => {
    part.updateWorldMatrix(true, false);
    const place = part.localToWorld(new THREE.Vector3(x, y, 0.012)).project(camera);
    return {x: (place.x + 1) / 2 * width, y: (1 - place.y) / 2 * height};
  };

  return {
    // The written lines of a sleeve where they stand: {rowList: [{text, x, y, width, size}]}.
    placePage(id, time = 0) {
      setStill(time);
      const {thing} = shownList.find((one) => one.id === id), rowList = [];
      for (let row = 0; thing.wordList.some((word) => word.row === row); row += 1) {
        // of Arabic words the first stands at the right: the row's ends are its leftmost and rightmost words
        const words = thing.wordList.filter((word) => word.row === row), sortedList = [...words].sort((one, other) => one.x - other.x);
        const first = sortedList[0], rightmost = sortedList.at(-1);
        const from = findOnScreen(thing.corners, first.left, first.base), to = findOnScreen(thing.corners, rightmost.left + rightmost.roomWidth, rightmost.base);
        rowList.push({text: words.map((word) => word.text).join(" "), x: from.x, y: from.y, width: to.x - from.x, size: rightmost.size * (to.x - from.x) / (rightmost.x + rightmost.width - first.x)});
      }

      return {rowList};
    },
    // What a viewer sees at a second: {shownId, isMoving, isPlaying, box}; `box` is the photo or the telegram at rest, null before.
    readTable(time) {
      setStill(time);
      const shown = shownList.findLast(({thing, to}) => thing.group.visible && time < to), isPlaying = needle.isOn(time);
      if (!shown) {
        return {shownId: null, isMoving: false, isPlaying, box: null};
      }
      const {thing, from, kind} = shown, [wide, high] = thing.half, isMoving = time < from + (kind === "photo" ? COME_SECONDS : LAY_SECONDS);
      const cornerList = [[-wide, -high], [wide, -high], [wide, high], [-wide, high]].map(([x, y]) => findOnScreen(thing.corners, x, y)), acrossList = cornerList.map((one) => one.x), downList = cornerList.map((one) => one.y);

      return {shownId: shown.id, isMoving, isPlaying, box: isMoving ? null : {left: Math.min(...acrossList), right: Math.max(...acrossList), top: Math.min(...downList), bottom: Math.max(...downList)}};
    },
    draw(time) {
      const count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;
      shownList.forEach(({thing}) => thing.write(time));
      gatherer.start();
      for (let k = 0; k < count; k += 1) {
        const ring = LENS * Math.sqrt((k + 0.5) / count), second = time + (k / count - 0.5) * SHUTTER;
        setTo(second);
        setCamera(second, ring * Math.cos(k * GOLDEN), ring * Math.sin(k * GOLDEN));
        camera.setViewOffset(width, height, noise(k * 3.1) - 0.5, noise(k * 5.7) - 0.5, width, height);      // edges as soft as a film's
        moveSun(k, count);
        gatherer.add(scene, camera, 1 / count);
      }
      gatherer.show(time);
    },
  };
}
