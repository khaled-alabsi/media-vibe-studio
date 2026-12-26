// A real old board game lies on a table by a window, and a paper figure of the person hops from field to field of their journey. The viewer goes beside
// the figure, sees the whole way, and stands in the storm with it. x to the right, y away from the viewer, z up from the table.
import * as THREE from "three";

import {BOARD, buildBoard, buildCard, buildFigure, buildPawn, buildRain, buildTable, FIGURE, FONT} from "./boardgame_pieces.mjs";
import {clamp, ease, lightRoom, makeGatherer, mix, noise, openRenderer, share, smoothNoise} from "./daylight_room.mjs";

const FONT_FILE = "../../assets/downloaded/fonts/PlayfairDisplay-Variable.ttf", SUN = {place: [-4.4, -1.6, 3.9], target: [0, -0.9, 0.2], power: 310, angle: 0.9}, SUN_REACH = 14, ROOM_LIGHT = 0.6;
const FULL_SAMPLES = 16, QUICK_SAMPLES = 3, SHUTTER = 1 / 60, LENS = 0.011, GOLDEN = Math.PI * (3 - Math.sqrt(5));     // the pictures of one frame: how far apart in seconds, and how wide the lens is open
const VIEW_SECONDS = 1.6, VIEW_FIELDS = ["x", "y", "far", "low", "up"], VIEW_BASE = -0.12, FOLLOW = {steps: 15, seconds: 0.09};
const HOP = {high: 0.17, air: 0.8}, FIELD_FOOT = 0.17, PAWN_BESIDE = 0.06, FLOOR = BOARD.thick + 0.008, FIGURE_TURN = 0.14;
const STORM = {fade: 0.7, dark: 0.8, roomDark: 0.55, roll: 0.075, sway: 0.2, flash: 1.02, every: 2.3, first: 0.9, second: 0.22};
export const CARD_PLACE = {x: -0.35, y: -2.75, turn: -0.1};

// Where a piece of `hopList` is at a second: on a field, or in the air between two.
function findPiece(hopList, toPlace, time) {
  const done = hopList.filter((hop) => time >= hop.from), now = done.at(-1) || hopList[0], gone = share(time, now.from, now.from + now.seconds), part = share(gone, 0, HOP.air), land = share(gone, HOP.air, 1);
  const to = toPlace(now.field), from = toPlace((done.at(-2) || now).field), way = ease(part);

  return {field: now.field, isHopping: time < now.from + now.seconds, x: mix(from.x, to.x, way), y: mix(from.y, to.y, way) - FIELD_FOOT, up: HOP.high * Math.sin(Math.PI * part),
          lean: 0.16 * Math.sin(Math.PI * 2 * part) + 0.03 * Math.sin(land * Math.PI * 3) * (1 - land)};
}

const findStorm = (stormList, time) => Math.max(0, ...stormList.map(({from, to}) => ease(share(time, from, from + STORM.fade)) * (to === Infinity ? 1 : 1 - ease(share(time, to - STORM.fade, to)))));

// Lightning: two quick lights in each round, the second weaker.
const findFlash = (stormList, time) => stormList.reduce((sum, {from, to}) => {
  const after = (time - from - STORM.first) % STORM.every;
  return time < from + STORM.first || time > to - STORM.fade ? sum : sum + Math.exp(-after * 9) + (after > STORM.second ? 0.6 * Math.exp(-(after - STORM.second) * 9) : 0);
}, 0);

// board: the picture's file. trip: {figure, placeDict: {field: {x, y}}, hopList, rivalList, stormList, viewList} as `boardgame_plan.mjs` gives them, or null.
// card: {src, faceList, textList, momentList} or null. tool: the name a refusal says.
export async function openBoardGame({canvas, width, height, board: boardFile, trip = null, card: cardSpec = null, viewList, tool, isQuick = false}) {
  document.fonts.add(await new FontFace(FONT, `url(${FONT_FILE})`, {weight: "400 900"}).load());
  const renderer = openRenderer(canvas, width, height), gatherer = makeGatherer(renderer, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, width / height, 0.05, 40);
  const {sun, moveSun} = await lightRoom(scene, renderer, SUN);
  sun.shadow.camera.far = SUN_REACH;
  await buildTable(scene);
  const board = await buildBoard(scene, boardFile, tool), card = cardSpec && await buildCard(scene, {...cardSpec, ...CARD_PLACE}, tool);
  const {figure, contact, half} = trip ? await buildFigure(scene, trip.figure, tool) : {}, pawn = trip?.rivalList.length ? buildPawn(scene) : null, fall = trip?.stormList.length ? buildRain(scene) : null;
  const toPlace = (field) => board.toPlace(trip.placeDict[field]), findFigure = (time) => findPiece(trip.hopList, toPlace, time), stormList = trip?.stormList || [], sunPower = sun.intensity;

  const setTo = (time) => {
    const storm = findStorm(stormList, time);
    sun.intensity = sunPower * (1 - STORM.dark * storm + STORM.flash * findFlash(stormList, time));
    scene.environmentIntensity = ROOM_LIGHT * (1 - STORM.roomDark * storm);
    if (!trip) {
      return;
    }
    const at = findFigure(time);
    figure.position.set(at.x, at.y, FLOOR + at.up);
    figure.rotation.set(0, at.lean + STORM.sway * storm * Math.sin(time * 4.1), FIGURE_TURN);
    contact.position.set(at.x, at.y, FLOOR + 0.002);
    contact.material.opacity = 1 - 0.85 * clamp(at.up / HOP.high);
    fall?.(time, at, storm);
    if (pawn) {
      const other = findPiece(trip.rivalList, toPlace, time);
      pawn.visible = time >= trip.rivalList[0].from;
      pawn.position.set(other.x + PAWN_BESIDE, other.y + PAWN_BESIDE, FLOOR + other.up);
      pawn.rotation.set(0, other.lean, 0);
    }
  };
  const setCamera = (time, ringX = 0, ringY = 0) => {
    // The viewer glides after the figure: the middle of its places round this moment.
    const stepList = trip ? Array.from({length: FOLLOW.steps}, (_, k) => findFigure(time + (k - (FOLLOW.steps - 1) / 2) * FOLLOW.seconds)) : [], findMiddle = (name) => stepList.reduce((sum, at) => sum + at[name], 0) / stepList.length;
    const toStand = (view) => (view.isFollowing ? {...view, x: findMiddle("x") + view.x, y: findMiddle("y") + view.y} : view);
    const {x, y, far, low, up} = viewList.slice(1).map(toStand).reduce((now, view) => {
      const part = ease(share(time, view.from, view.from + (view.seconds || VIEW_SECONDS)));
      return Object.fromEntries(VIEW_FIELDS.map((name) => [name, mix(now[name], view[name], part)]));
    }, toStand(viewList[0]));
    camera.position.set(x + 0.02 * far * (smoothNoise(time * 0.23) - 0.5) + ringX, y - far * Math.cos(low), up + VIEW_BASE + far * Math.sin(low) + ringY);
    camera.lookAt(x, y, up);
    camera.rotateZ(STORM.roll * findStorm(stormList, time) * Math.sin(time * 2.2));   // the board rocks like a ship's deck
    camera.updateMatrixWorld();
  };
  const setStill = (time) => {
    setTo(time);
    camera.clearViewOffset();
    setCamera(time);
  };
  const findOnScreen = (part, x, y, z) => {
    part.updateWorldMatrix(true, false);
    const place = part.localToWorld(new THREE.Vector3(x, y, z)).project(camera);
    return {x: (place.x + 1) / 2 * width, y: (1 - place.y) / 2 * height};
  };

  return {
    // The written lines of the card where they stand, and the part of the photo it shows, in shares of the photo's height: {rowList: [{text, x, y, width,
    // size}], photo: {top, bottom}}.
    placePage(_, time = 0) {
      setStill(time);
      const rowList = [];
      for (let row = 0; card.wordList.some((word) => word.row === row); row += 1) {
        const words = card.wordList.filter((word) => word.row === row), last = words.at(-1), from = findOnScreen(card.front, words[0].left, words[0].base, 0.008), to = findOnScreen(card.front, last.left + last.roomWidth, last.base, 0.008);
        rowList.push({text: words.map((word) => word.text).join(" "), x: from.x, y: from.y, width: to.x - from.x, size: last.size * (to.x - from.x) / (last.x + last.width - words[0].x)});
      }

      return {rowList, photo: card.photo};
    },
    // What a viewer sees at a second: {field, isHopping, rivalField, storm, box}; `box` is the figure's place in the picture.
    readTrip(time) {
      setStill(time);
      const at = findFigure(time), cornerList = [[-half, 0], [half, 0], [half, FIGURE.high], [-half, FIGURE.high]].map(([x, z]) => findOnScreen(figure, x, 0, z)), acrossList = cornerList.map((one) => one.x), downList = cornerList.map((one) => one.y);
      return {field: at.field, isHopping: at.isHopping, rivalField: pawn?.visible ? findPiece(trip.rivalList, toPlace, time).field : null, storm: findStorm(stormList, time),
              box: {left: Math.min(...acrossList), right: Math.max(...acrossList), top: Math.min(...downList), bottom: Math.max(...downList)}};
    },
    draw(time) {
      const count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;
      card?.write(time);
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
