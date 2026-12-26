// A show case stands on a table in the sun. It holds the person's photo over their words, or the gold medals they won, which can be melted in a pot
// that stands before it.
import * as THREE from "three";

import {FONT} from "./boardgame_pieces.mjs";
import {ease, lightRoom, makeGatherer, mix, noise, openRenderer, share, smoothNoise} from "./daylight_room.mjs";
import {buildCase, buildCoins, buildMedal, buildPhoto, buildPot, buildRoom, buildWords, findRest, MEDAL} from "./medal_pieces.mjs";

const FONT_FILE = "../../assets/downloaded/fonts/PlayfairDisplay-Variable.ttf", SUN = {place: [-3.4, -5.4, 6.4], target: [0, 0.2, 1.3], power: 470, angle: 0.62}, SUN_REACH = {near: 1, far: 20}, ROOM_LIGHT = 0.75;
const FULL_SAMPLES = 16, QUICK_SAMPLES = 3, SHUTTER = 1 / 60, LENS = 0.012, GOLDEN = Math.PI * (3 - Math.sqrt(5));     // the pictures of one frame: how far apart in seconds, and how wide the lens is open
const VIEW_SECONDS = 1.6, VIEW_FIELDS = ["x", "y", "z", "far", "up", "side"], NO_REST = {x: 0, y: 0, z: 0, turn: [0, 0, 0]};

// quote: {src, faceList, textList, momentList} or null. medals: {name, coinName, medalList, pot, coinList} as `medal_plan.mjs` gives them, or null.
// viewList: [{from, seconds?, x, y, z, far, up, side}]. tool: the name a refusal says.
export async function openMedalCase({canvas, width, height, quote = null, medals = null, viewList, tool, isQuick = false}) {
  document.fonts.add(await new FontFace(FONT, `url(${FONT_FILE})`, {weight: "400 900"}).load());
  const renderer = openRenderer(canvas, width, height), gatherer = makeGatherer(renderer, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, width / height, 0.05, 60);
  camera.up.set(0, 0, 1);
  const {sun, moveSun} = await lightRoom(scene, renderer, SUN);
  Object.assign(sun.shadow.camera, SUN_REACH);
  scene.environmentIntensity = ROOM_LIGHT;
  const group = buildCase(scene, await buildRoom(scene)), photo = quote && await buildPhoto(group, quote), words = quote && buildWords(group, quote, tool);
  const madeList = (medals?.medalList || []).map((spec, k) => buildMedal(scene, group, {...spec, name: medals.name}, medals.pot ? findRest(medals.pot, k) : NO_REST)), stepList = madeList.map(({step}) => step);
  if (medals?.pot) {
    stepList.push(buildPot(scene, medals.pot, madeList));                             // after the medals: it sinks them
  }
  if (medals?.coinList.length) {
    stepList.push(buildCoins(scene, {name: medals.coinName, coinList: medals.coinList}));
  }

  const setTo = (time) => stepList.forEach((step) => step(time));
  const setCamera = (time, ringX = 0, ringY = 0) => {
    const {x, y, z, far, up, side} = viewList.slice(1).reduce((now, view) => {
      const part = ease(share(time, view.from, view.from + (view.seconds || VIEW_SECONDS)));
      return Object.fromEntries(VIEW_FIELDS.map((name) => [name, mix(now[name], view[name], part)]));
    }, viewList[0]), turn = side + 0.03 * (smoothNoise(time * 0.2) - 0.5);
    camera.position.set(x + far * Math.sin(turn) * Math.cos(up) + ringX, y - far * Math.cos(turn) * Math.cos(up), z + far * Math.sin(up) + ringY);
    camera.lookAt(x, y, z);
    camera.updateMatrixWorld();
  };
  const setStill = (time) => {
    setTo(time);
    camera.clearViewOffset();
    setCamera(time);
  };
  const toScreen = (place) => {
    place.project(camera);
    return {x: (place.x + 1) / 2 * width, y: (1 - place.y) / 2 * height};
  };
  const findOnCard = (x, y) => {
    words.front.updateWorldMatrix(true, false);
    return toScreen(words.front.localToWorld(new THREE.Vector3(x, y, 0)));
  };

  return {
    // The written lines of the card where they stand, and the part of the photo in the case: {rowList: [{text, x, y, width, size}], photo}.
    placePage(_, time = 0) {
      setStill(time);
      const rowList = [];
      for (let row = 0; words.wordList.some((word) => word.row === row); row += 1) {
        const rowWords = words.wordList.filter((word) => word.row === row), last = rowWords.at(-1), from = findOnCard(rowWords[0].left, rowWords[0].base), to = findOnCard(last.left + last.roomWidth, last.base);
        rowList.push({text: rowWords.map((word) => word.text).join(" "), x: from.x, y: from.y, width: to.x - from.x, size: last.size * (to.x - from.x) / (last.x + last.width - rowWords[0].x)});
      }

      return {rowList, photo};
    },
    // What a viewer sees at a second: {medalList: [{id, isHanging, isInPot, x, y, radius}], isMolten, coinCount}; x, y and radius are places in the picture.
    readCase(time) {
      setStill(time);
      const {medalList, pot, coinList} = medals;
      return {
        medalList: medalList.map(({id, from, leaves}, k) => {
          const {disc} = madeList[k], middle = toScreen(disc.position.clone()), edge = toScreen(disc.position.clone().add(new THREE.Vector3(MEDAL.radius * MEDAL.size, 0, 0)));
          return {id, isHanging: time >= from && time < leaves, isInPot: Boolean(pot) && time >= pot.melts, ...middle, radius: Math.abs(edge.x - middle.x)};
        }),
        isMolten: Boolean(pot) && time >= pot.isMolten,
        coinCount: coinList.filter(({from}) => time > from).length,
      };
    },
    draw(time) {
      const count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;
      words?.write(time);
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
