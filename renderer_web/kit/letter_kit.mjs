// Old post on a wooden desk by a window, seen from above: envelopes slide onto the desk and open, photos come out of them, letters and telegrams
// unfold, words come up on them in ink, and a whole post of envelopes can fall and be taken away again.
import * as THREE from "three";
import {ease, lightRoom, makeGatherer, mix, openRenderer, share, smoothNoise} from "./daylight_room.mjs";
import {FONT} from "./letter_paper.mjs";
import {OPEN_SECONDS} from "./letter_plan.mjs";
import {makeEnvelope, makePhoto, makeWrittenPaper} from "./letter_things.mjs";

const FONT_FILE = "../../assets/fonts/LibreCaslonText.ttf", WOOD_FOLDER = "../../assets/book/";
const SUN = {place: [-3.1, 2.9, 2.9], target: [0.05, 0.1, 0], power: 135, angle: 0.6}, ROOM_LIGHT = 0.55, SHADOWS_REACH = 12;
const FULL_SAMPLES = 16, QUICK_SAMPLES = 3, SHUTTER = 1 / 60, LENS = 0.012;         // the pictures of one frame: how far apart in seconds, and how wide the lens is open
const COME_SECONDS = 0.6, GO_SECONDS = 0.55, VIEW_SECONDS = 1.4, LEVEL = 0.062;     // LEVEL: how high one envelope of the post lies over the one before
const GOLDEN = Math.PI * (3 - Math.sqrt(5));

async function buildDesk(scene) {
  const loader = new THREE.TextureLoader();
  const [map, bumpMap, roughnessMap] = await Promise.all(["table-colour.jpg", "table-bumps.jpg", "table-shine.jpg"].map((name) => loader.loadAsync(WOOD_FOLDER + name)));
  [map, bumpMap, roughnessMap].forEach((one) => { one.wrapS = one.wrapT = THREE.RepeatWrapping; one.repeat.set(2.2, 2.2); one.anisotropy = 8; });
  map.colorSpace = THREE.SRGBColorSpace;
  const desk = new THREE.Mesh(new THREE.PlaneGeometry(11, 11), new THREE.MeshStandardMaterial({map, bumpMap, roughnessMap, bumpScale: 1.3}));
  desk.receiveShadow = true;
  scene.add(desk);
}

// thingList: [{id, kind: "photo" | "letter" | "telegram", src?, faceList?, textList?, momentList?, isOpen?, from, to, turn, side}]; a thing with `isOpen`
// lies there from the start, and its moments are the scene's seconds. postList and viewList: as `letter_plan.mjs` gives them. tool: the name a refusal says.
export async function openLetters({canvas, width, height, thingList, postList = [], viewList, tool, isQuick = false}) {
  document.fonts.add(await new FontFace(FONT, `url(${FONT_FILE})`).load());
  const renderer = openRenderer(canvas, width, height), gatherer = makeGatherer(renderer, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(27, width / height, 0.1, 40);
  const {sun, moveSun} = await lightRoom(scene, renderer, SUN);
  sun.shadow.camera.far = SHADOWS_REACH;
  scene.environmentIntensity = ROOM_LIGHT;
  await buildDesk(scene);

  const shownList = [];
  const lay = (spec, thing) => {
    const holder = new THREE.Group();
    holder.add(thing.group);
    scene.add(holder);
    shownList.push({x: 0, y: 0, level: 0, ...spec, thing, holder});
  };
  for (const [k, spec] of thingList.entries()) {
    lay(spec, spec.kind === "photo" ? await makePhoto(spec, k) : await makeWrittenPaper(spec, k, tool));
  }
  postList.forEach((spec, k) => { const envelope = makeEnvelope(k, spec.isFront); lay(spec, {group: envelope.group, move() { envelope.setOpen(0); }}); });

  const setTo = (time) => shownList.forEach(({thing, holder, from, to, isOpen, x, y, turn, side, level}) => {
    const came = isOpen ? 1 : 1 - (1 - share(time, from, from + COME_SECONDS)) ** 3, went = share(time, to, to + GO_SECONDS) ** 2, high = 0.5 * (1 - came) + 0.25 * went;
    holder.visible = (isOpen || time >= from) && went < 1;
    if (!holder.visible) {
      return;
    }
    holder.position.set(x + side * (2.1 * (1 - came) - 2.9 * went), y - 1.5 * (1 - came) + 0.5 * went, level * LEVEL + high);
    holder.rotation.set(0.25 * (1 - came), 0, turn + 0.9 * side * (1 - came) + 0.5 * went);
    thing.move(isOpen ? time : time - from);
  });
  // The viewer looks down at a point of the desk; a ring of places round their own softens what lies above it, as a lens does.
  const setCamera = (time, ringX = 0, ringY = 0) => {
    const {x, y, far} = viewList.slice(1).reduce((now, view) => {
      const part = ease(share(time, view.from, view.from + VIEW_SECONDS));
      return {x: mix(now.x, view.x, part), y: mix(now.y, view.y, part), far: mix(now.far, view.far, part)};
    }, viewList[0]);
    camera.position.set(x + 0.02 * Math.sin(time * 0.4) + ringX, y - 0.42 * far + ringY, 0.9 * far - 0.02 * smoothNoise(time * 0.2));
    camera.lookAt(x, y, 0);
    camera.updateMatrixWorld();
  };
  const findOnScreen = (part, x, y) => {
    part.updateWorldMatrix(true, false);
    const place = part.localToWorld(new THREE.Vector3(x, y, 0.02)).project(camera);
    return {x: (place.x + 1) / 2 * width, y: (1 - place.y) / 2 * height};
  };
  const setStill = (time) => {
    setTo(time);
    camera.clearViewOffset();
    setCamera(time);
  };

  return {
    // The written lines of a paper where they stand: {rowList: [{text, x, y, width, size}]}.
    placePage(id, time = 0) {
      setStill(time);
      const {thing} = shownList.find((one) => one.id === id), rowList = [];
      for (let row = 0; thing.wordList.some((word) => word.row === row); row += 1) {
        const words = thing.wordList.filter((word) => word.row === row), last = words.at(-1), from = findOnScreen(thing.corners, words[0].left, words[0].base), to = findOnScreen(thing.corners, last.left + last.roomWidth, last.base);
        rowList.push({text: words.map((word) => word.text).join(" "), x: from.x, y: from.y, width: to.x - from.x, size: last.size * (to.x - from.x) / (last.x + last.width - words[0].x)});
      }

      return {rowList};
    },
    // What a viewer sees at a second: {shownId, isMoving, postCount, box}; `box` is the photo or the paper that lies open, null before.
    readDesk(time) {
      setStill(time);
      const shown = shownList.findLast((one) => one.id && one.holder.visible && time < one.to), postCount = shownList.filter((one) => !one.id && one.holder.visible).length;
      if (!shown) {
        return {shownId: null, isMoving: false, postCount, box: null};
      }
      const {thing, from, isOpen} = shown, [wide, high] = thing.half, isMoving = !isOpen && time < from + OPEN_SECONDS;
      const cornerList = [[-wide, -high], [wide, -high], [wide, high], [-wide, high]].map(([x, y]) => findOnScreen(thing.corners, x, y));
      const [acrossList, downList] = [cornerList.map((one) => one.x), cornerList.map((one) => one.y)];

      return {shownId: shown.id, isMoving, postCount, box: isMoving ? null : {left: Math.min(...acrossList), right: Math.max(...acrossList), top: Math.min(...downList), bottom: Math.max(...downList)}};
    },
    draw(time) {
      const count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;
      gatherer.start();
      for (let k = 0; k < count; k += 1) {
        const ring = LENS * Math.sqrt((k + 0.5) / count), second = time + (k / count - 0.5) * SHUTTER;
        setTo(second);
        setCamera(second, ring * Math.cos(k * GOLDEN), ring * Math.sin(k * GOLDEN));
        camera.setViewOffset(width, height, smoothNoise(k * 3.1) - 0.5, smoothNoise(k * 5.7) - 0.5, width, height);   // edges as soft as a film's
        moveSun(k, count);
        gatherer.add(scene, camera, 1 / count);
      }
      gatherer.show(time);
    },
  };
}
