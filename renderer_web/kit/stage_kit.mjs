// The 3D stage (`stage_3d`): scanned models and simple shapes stand in a photo studio, turn, are cut open and are looked at from close by. What the
// things are made of is worked out in `stage_pieces.mjs`. Every frame is worked out from the time alone. y is up.
import * as THREE from "three";
import {RoomEnvironment} from "three/addons/environments/RoomEnvironment.js";

import {ease, makeCanvas, makeGatherer, mix, noise, openRenderer, share, smoothNoise, toTexture} from "./daylight_room.mjs";
import {buildThing} from "./stage_pieces.mjs";

const FULL_SAMPLES = 14, SOFTWARE_SAMPLES = 6, QUICK_SAMPLES = 2;       // the pictures of one frame: fewer where the processor draws, which needs seconds for each frame
const SOFTWARE_NAMES = /swiftshader|llvmpipe|software|basic render/i;    // what WebGL calls itself on a machine with no graphics card
const GOLDEN = Math.PI * (3 - Math.sqrt(5)), FIELD = 26;                // FIELD: the lens in degrees
const RADIAN = Math.PI / 180, MIDDLE = 0.455;             // where the middle of what one looks at stands, from the top of the frame: the subtitles have the foot
const ROOM = 1.1;                                       // the air round the things when the whole stage is seen
const SHOW_SECONDS = 0.9, HIDE_SECONDS = 0.6, TURN_SECONDS = 4, CUT_SECONDS = 2.2, LOOK_SECONDS = 2;
const WHOLE = "whole";                                    // what a `look` names to go back to the whole stage
const START_VIEW ={near: 1, side: 24, up: 12};           // where the viewer stands until a `look` says otherwise
const SWAY = 3;                                           // the camera is never quite still: degrees to each side
// The studio's backdrop: the glow behind the things, its edge, the key light, the light of the room, and how dark a shadow falls.
const BACKDROPS = {
  light: {glow: "#f3f1ec", edge: "#b9b6af", key: 3.1, room: 0.62, shadow: 0.34},
  dark: {glow: "#3d444d", edge: "#0d0f12", key: 3.6, room: 0.3, shadow: 0.6},
  blue: {glow: "#4a7fa5", edge: "#0f2a42", key: 3.3, room: 0.45, shadow: 0.5},
};

function paintBackdrop({glow, edge}, width, height) {
  const canvas = makeCanvas(Math.round(width / 4), Math.round(height / 4)), pen = canvas.getContext("2d");
  const light = pen.createRadialGradient(canvas.width / 2, canvas.height * 0.44, 0, canvas.width / 2, canvas.height * 0.44, canvas.height * 0.72);
  light.addColorStop(0, glow);
  light.addColorStop(1, edge);
  pen.fillStyle = light;
  pen.fillRect(0, 0, canvas.width, canvas.height);

  return toTexture(canvas, true);
}

// Give me how many pictures one frame is the mean of, by the name WebGL gives of what draws it.
export function choosePictureCount({isQuick, drawerName}) {
  if (isQuick) {
    return QUICK_SAMPLES;
  }

  return SOFTWARE_NAMES.test(drawerName) ? SOFTWARE_SAMPLES : FULL_SAMPLES;
}

function readDrawerName(renderer) {
  const pen = renderer.getContext(), info = pen.getExtension("WEBGL_debug_renderer_info");

  return String(pen.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : pen.RENDERER));
}

// A list of {from, seconds, ...} read at a second: how far each step has come, added up by `add`.
const readSteps = (stepList, time, start, add) => stepList.reduce((now, step) => add(now, step, ease(share(time, step.from, step.from + step.seconds))), start);

// objectList and partList as the scene's data gives them; eventList: [{action, targets, start, seconds?, ...}] in the order of their start.
export async function openStage({canvas, width, height, objectList, partList = [], eventList, backdrop = "light", stands = true, isQuick = false}) {
  const look = BACKDROPS[backdrop], renderer = openRenderer(canvas, width, height), gatherer = makeGatherer(renderer, width, height);
  const pictureCount = choosePictureCount({isQuick, drawerName: readDrawerName(renderer)});
  renderer.localClippingEnabled = true;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(FIELD, width / height, 0.1, 4000);
  scene.background = paintBackdrop(look, width, height);
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = look.room;

  // 1. The things, each round its own middle.
  const thingList = [];
  for (const spec of objectList) {
    const thing = await buildThing(spec);
    thing.holder.position.set(spec.x || 0, spec.y || 0, spec.z || 0);
    scene.add(thing.holder);
    thingList.push({...thing, id: spec.id, showList: [], turnList: [], cutList: []});
  }
  scene.updateMatrixWorld(true);
  const findThing = (id) => {
    const thing = thingList.find((one) => one.id === id);
    if (!thing) {
      throw new Error(`stage_3d: no object ${id} stands on the stage; there are ${thingList.map((one) => one.id).join(", ")}`);
    }
    return thing;
  };
  const whole = thingList.reduce((box, {holder}) => box.expandByObject(holder, true), new THREE.Box3()), middle = whole.getCenter(new THREE.Vector3());
  const reach = Math.max(...thingList.map(({holder, radius}) => holder.position.distanceTo(middle) + radius));         // how far the farthest thing reaches from the middle, however it turns

  // 2. The light: a large lamp from the upper left that throws the shadow, and one from behind that draws the edge.
  const key = new THREE.SpotLight("#fff4e6", look.key, 0, 0.42, 0.7, 0), rim = new THREE.DirectionalLight("#dfeaff", look.key * 0.42), fill = new THREE.DirectionalLight("#ffffff", look.key * 0.12);
  const keyPlace = new THREE.Vector3(-1.9, 2.6, 2.5).multiplyScalar(reach);
  key.target.position.copy(middle);
  key.castShadow = true;
  key.shadow.mapSize.set(isQuick ? 1024 : 2048, isQuick ? 1024 : 2048);
  Object.assign(key.shadow.camera, {near: reach * 1.5, far: reach * 9});
  Object.assign(key.shadow, {bias: -0.0005, normalBias: reach * 0.004, radius: 3});
  rim.position.copy(middle).add(new THREE.Vector3(2.2, 1.6, -2.6).multiplyScalar(reach));
  rim.target.position.copy(middle);
  fill.position.copy(middle).add(new THREE.Vector3(2, 0.4, 2.5).multiplyScalar(reach));
  fill.target.position.copy(middle);
  scene.add(key, key.target, rim, rim.target, fill, fill.target);
  if (stands) {
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(reach * 40, reach * 40), new THREE.ShadowMaterial({opacity: look.shadow}));
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = whole.min.y;
    floor.receiveShadow = true;
    scene.add(floor);
  }

  // 3. What happens when.
  const partDict = new Map(partList.map((part) => [part.id, {...part, thing: findThing(part.of), nameList: []}]));
  const viewList = [{...START_VIEW, from: -1, seconds: 0.5, target: null}];
  for (const event of eventList) {
    const from = event.start, turnedList = ["show", "hide", "turn", "cut"].includes(event.action) ? event.targets.map(findThing) : [];
    if (event.action === "show" || event.action === "hide") {
      turnedList.forEach((thing) => thing.showList.push({from, seconds: event.seconds ?? (event.action === "show" ? SHOW_SECONDS : HIDE_SECONDS), to: event.action === "show" ? 1 : 0}));
    } else if (event.action === "turn") {
      turnedList.forEach((thing) => thing.turnList.push({from, seconds: event.seconds ?? TURN_SECONDS, by: (event.degrees ?? 180) * RADIAN}));
    } else if (event.action === "cut") {
      turnedList.forEach((thing) => thing.cutList.push({from, seconds: event.seconds ?? CUT_SECONDS}));
    } else if (event.action === "look") {
      const last = viewList.at(-1);
      viewList.push({from, seconds: event.seconds ?? LOOK_SECONDS, near: event.near ?? 1, side: event.side ?? last.side, up: event.up ?? last.up, target: event.targets[0] === WHOLE ? null : event.targets[0]});
    } else if (event.action === "name") {
      event.targets.forEach((id) => {
        if (!partDict.has(id)) {
          throw new Error(`stage_3d: no part ${id} is written down; there are ${[...partDict.keys()].join(", ")}`);
        }
        partDict.get(id).nameList.push(from);
      });
    } else {
      throw new Error(`stage_3d has no action ${event.action}; it knows show, hide, turn, cut, look and name`);
    }
  }

  // 4. The stage at a second.
  const setThings = (time) => thingList.forEach(({holder, spinner, setCut, showList, turnList, cutList}) => {
    const size = readSteps(showList, time, showList.length && showList[0].to === 1 ? 0 : 1, (now, step, part) => mix(now, step.to, part));
    holder.visible = size > 0.001;
    holder.scale.setScalar(Math.max(size, 0.001));
    spinner.rotation.y = readSteps(turnList, time, 0, (now, step, part) => now + step.by * part);
    holder.updateMatrixWorld(true);
    setCut(readSteps(cutList, time, 0, (now, _, part) => Math.max(now, part)));
  });
  // The place of a part: 0 is the middle of its thing, 1 the edge of its box.
  const findPart = ({thing, at}) => thing.spinner.localToWorld(thing.half.clone().multiply(new THREE.Vector3(...at)));
  const readTarget = ({target, near}) => {
    if (!target) {
      return {place: middle, room: reach / near};
    }
    if (partDict.has(target)) {
      const part = partDict.get(target);
      return {place: findPart(part), room: part.thing.radius / near};
    }
    const thing = findThing(target);
    return {place: thing.holder.position, room: thing.radius / near};
  };
  const setCamera = (time, {ringX = 0, ringY = 0, jitterX = 0, jitterY = 0} = {}) => {
    const now = viewList.reduce((view, step) => {
      const part = ease(share(time, step.from, step.from + step.seconds)), aim = readTarget(step);
      return view ? {place: view.place.clone().lerp(aim.place, part), room: Math.exp(mix(Math.log(view.room), Math.log(aim.room), part)), side: mix(view.side, step.side, part), up: mix(view.up, step.up, part)}
        : {...aim, side: step.side, up: step.up};
    }, null);
    const side = (now.side + SWAY * (2 * smoothNoise(time * 0.13 + 3) - 1)) * RADIAN, up = now.up * RADIAN, narrow = Math.min(1, width / height), far = now.room * ROOM / Math.sin(Math.atan(Math.tan(FIELD / 2 * RADIAN) * narrow));
    camera.position.copy(now.place).add(new THREE.Vector3(Math.sin(side) * Math.cos(up), Math.sin(up), Math.cos(side) * Math.cos(up)).multiplyScalar(far));
    camera.near = far / 60;
    camera.far = far + reach * 60;
    camera.updateProjectionMatrix();
    camera.lookAt(now.place);
    camera.translateX(ringX * now.room);
    camera.translateY(ringY * now.room);
    camera.lookAt(now.place);
    camera.setViewOffset(width, height, jitterX, height * (0.5 - MIDDLE) + jitterY, width, height);
    camera.updateMatrixWorld();
  };

  return {
    // Where each named part stands in the picture: [{id, text, from, x, y, isSeen}], and each thing's box there.
    readStage(time) {
      setThings(time);
      setCamera(time);
      const toScreen = (place) => {
        const at = place.clone().project(camera);
        return {x: (at.x + 1) / 2 * width, y: (1 - at.y) / 2 * height, depth: at.z};
      };
      const thingBoxList = thingList.map(({id, holder, half, spinner}) => {
        const cornerList = [-1, 1].flatMap((x) => [-1, 1].flatMap((y) => [-1, 1].map((z) => toScreen(spinner.localToWorld(half.clone().multiply(new THREE.Vector3(x, y, z)))))));
        return {id, isShown: holder.visible, left: Math.min(...cornerList.map(({x}) => x)), right: Math.max(...cornerList.map(({x}) => x)), top: Math.min(...cornerList.map(({y}) => y)), bottom: Math.max(...cornerList.map(({y}) => y))};
      });
      const nameList = [...partDict.values()].filter(({nameList: fromList}) => fromList.length).map((part) => {
        const {x, y, depth} = toScreen(findPart(part));
        return {id: part.id, text: part.text, from: part.nameList[0], x, y, isSeen: part.thing.holder.visible && depth < 1 && x > 0 && x < width && y > 0 && y < height};
      });

      return {thingBoxList, nameList};
    },
    draw(time) {
      const count = pictureCount;
      setThings(time);
      gatherer.start();
      for (let k = 0; k < count; k += 1) {
        const ring = Math.sqrt((k + 0.5) / count), turn = k * GOLDEN;
        setCamera(time, {ringX: 0.012 * ring * Math.cos(turn), ringY: 0.012 * ring * Math.sin(turn), jitterX: noise(k * 3.1) - 0.5, jitterY: noise(k * 5.7) - 0.5});
        key.position.copy(middle).add(keyPlace).add(new THREE.Vector3(Math.cos(turn * 7.3), 0.6 * Math.sin(turn * 7.3), -Math.sin(turn * 7.3)).multiplyScalar(reach * 0.42 * ring));   // a wide lamp: the shadow's edge is soft
        gatherer.add(scene, camera, 1 / count);
      }
      gatherer.show(time);
    },
  };
}
