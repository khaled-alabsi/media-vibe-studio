// One scene of the poker table look, for its tools (`poker_roles`, `poker_photo`, `poker_place`, `poker_bet`, `poker_quote`, `poker_farewell`): reads
// the photos and their faces and prints them on cards, opens the table, and keeps the unseen words at the place of the drawn letters.
import { LETTERS, PRINT, makeCard, printBack, printPhoto, toTexture } from "./poker_cards.mjs";
import { openTableFilm } from "./poker_film.mjs";
import { makeHand } from "./poker_gloves.mjs";
import { LARGE_CARD, between, smooth } from "./poker_plan.mjs";

export const CARD_BACK = "#8c1d1a";
const HAND_POSES = { dealer: ["push"], setter: ["hold"], lady: ["push", { isLady: true }], rival: ["push"] };
const PRINT_ROOM = { width: PRINT.width - 2 * PRINT.rim, height: PRINT.height - 2 * PRINT.rim };     // the photo inside the card's rim, in the card's pixels
const PHOTO_MIDDLE = { x: 0.5, y: 0.4 };                                                              // moved only to keep a face whole
const CARD_ON_SCREEN = 830;                                                                          // about the widest a photo's card gets in the frame, in pixels
const FACE_ROOM_PX = 12;                                                                             // kept between a plate or the words and a face

const isQuickView = (timeline) => timeline.isLiveView === true || timeline.layoutOnly === true;
export const findSceneEnd = (timeline) => timeline.duration || Math.max(...timeline.animations.map((one) => one.end));
export async function loadPicture(source) {
  const image = new Image();
  image.src = source.startsWith("/") && location.protocol === "file:" ? `file://${source}` : source;
  await image.decode();
  return image;
}

// A photo printed on a card from rim to rim, with every face of it whole; `faceList` holds the faces' boxes on the card, from its middle, as shares of its size.
async function readPhoto({ timeline, kit, toolName, photo }) {
  const image = await loadPicture(photo.src), wide = image.naturalWidth, tall = image.naturalHeight, onScreen = CARD_ON_SCREEN / PRINT.width;
  kit.findCoverScale(wide, tall, PRINT_ROOM.width * onScreen, PRINT_ROOM.height * onScreen, photo.src);     // refuses a photo that would turn soft
  const scale = Math.max(PRINT_ROOM.width / wide, PRINT_ROOM.height / tall), shown = { x: Math.min(1, PRINT_ROOM.width / (wide * scale)), y: Math.min(1, PRINT_ROOM.height / (tall * scale)) };
  const foundList = (timeline.data.photo_faces || []).find((one) => one.src === photo.src)?.faces || [];
  const middle = PhotoCameraKit.holdFacesWhole({ toolName, photoName: `the photo ${photo.id ?? photo.src}`, move: { from: PHOTO_MIDDLE, to: PHOTO_MIDDLE }, faceList: foundList, wideShown: shown, closeShown: shown }).to;
  const place = PhotoCameraKit.placePhoto({ photoWidth: wide, photoHeight: tall, scale, middleX: middle.x, middleY: middle.y, areaWidth: PRINT_ROOM.width, areaHeight: PRINT_ROOM.height });
  const faceList = foundList.map((face) => ({
    x: (PRINT.rim + place.left + (face.x + face.w / 2) * place.width) / PRINT.width - 0.5, y: 0.5 - (PRINT.rim + place.top + (face.y + face.h / 2) * place.height) / PRINT.height,
    width: face.w * place.width / PRINT.width, height: face.h * place.height / PRINT.height }));
  return { ...photo, faceList, front: toTexture(printPhoto(image, place)) };
}

// `prepare({photoList, hands, back, duration})` lays the scene and gives {thingList, moveAll, findEye, findLight?, wordList?, standList?, momentDict?}:
//   wordList    [{id, text, thing, box, from, until, field}]: letters on a thing, `box` from the thing's middle in the table's unit
//   standList   [{photo, card, from, until}]: the seconds in which a photo's card is what the viewer looks at
//   momentDict  an event's action, or `action:target`, to the second its picture stands, for the layout report
export async function openPokerScene({ timeline, kit, toolName, photoList: specList = [], handNameList = [], prepare }) {
  kit.keepWholeFrame();
  await Promise.all(["400", "700"].map((weight) => document.fonts.load(`${weight} 40px "${LETTERS}"`)));
  const { width, height } = kit.frame(), duration = findSceneEnd(timeline);
  const canvas = Object.assign(document.getElementById("picture"), { width, height }), texts = document.getElementById("texts");
  const [photoList, handList] = await Promise.all([Promise.all(specList.map((photo) => readPhoto({ timeline, kit, toolName, photo }))), Promise.all(handNameList.map((name) => makeHand(...HAND_POSES[name])))]);
  const hands = Object.fromEntries(handNameList.map((name, n) => [name, handList[n]]));
  const { thingList, moveAll, findEye, findLight, wordList = [], standList = [], momentDict = {} } = prepare({ photoList, hands, back: toTexture(printBack(CARD_BACK)), duration });
  const film = await openTableFilm({ canvas, isQuick: isQuickView(timeline), moveAll, findEye, findLight });
  film.scene.add(...thingList, ...handList);

  const findFaceBoxes = ({ photo, card }) => photo.faceList.map((face) => film.toFrame(card, { x: face.x * card.userData.width, y: face.y * card.userData.height, width: face.width * card.userData.width, height: face.height * card.userData.height }));
  const isShownAt = (time) => ({ from, until }) => time >= from && time <= until;

  // Neither letters nor the plate or card they are on stand over a face; a plate farther from the viewer than the photo hides nothing of it.
  for (const words of wordList) {
    const time = Math.min(words.until, words.from + 0.5), stand = standList.find(isShownAt(time));
    film.placeAll(time);
    const isBeforePhoto = stand !== undefined && words.thing.position.z > stand.card.position.z;
    const box = film.toFrame(words.thing, isBeforePhoto ? { x: 0, y: 0, width: words.thing.userData.width, height: words.thing.userData.height } : words.box);
    if (stand && findFaceBoxes(stand).some((face) => face.left < box.right + FACE_ROOM_PX && face.right > box.left - FACE_ROOM_PX && face.top < box.bottom + FACE_ROOM_PX && face.bottom > box.top - FACE_ROOM_PX)) {
      throw new Error(`${toolName}: the words "${words.text}" would stand on a face of the photo ${stand.photo.id ?? stand.photo.src}: choose a photo with the face in its upper two thirds, or cut it with more room under the chin`);
    }
  }

  const elementList = wordList.map((words) => {
    const element = Object.assign(document.createElement("div"), { className: "poker-words", textContent: words.text });
    element.style.fontSize = "100px";
    texts.append(element);
    const natural = element.offsetWidth / 100;
    kit.registerText(words.id, element); kit.markField(element, words.field, words.field);
    return { ...words, element, natural };
  });
  const printList = standList.map((stand) => {
    const element = Object.assign(document.createElement("div"), { className: "poker-print" });
    texts.prepend(element); kit.markField(element, stand.photo.field, stand.photo.srcField ?? `${stand.photo.field}.src`);
    return { ...stand, element };
  });
  kit.setFaceBoxProvider(() => window.pokerState.faceList.map(({ left, top, right, bottom }) => ({ box: [left, top, right, bottom] })));

  const drawMoment = (time) => {
    film.seek(time);
    const stand = printList.findLast(isShownAt(time)) ?? null, shownList = [];
    for (const one of printList) {
      one.element.style.display = one === stand ? "block" : "none";
      if (one !== stand) continue;
      const box = film.toFrame(one.card, { x: 0, y: 0, width: one.card.userData.width, height: one.card.userData.height });
      Object.assign(one.element.style, { left: `${box.left}px`, top: `${box.top}px`, width: `${box.right - box.left}px`, height: `${box.bottom - box.top}px` });
    }
    for (const words of elementList) {
      const isShown = isShownAt(time)(words);
      words.element.style.visibility = isShown ? "visible" : "hidden";
      if (!isShown) continue;
      const box = film.toFrame(words.thing, words.box), size = (box.right - box.left) / words.natural;
      Object.assign(words.element.style, { left: `${box.left}px`, top: `${(box.top + box.bottom - size) / 2}px`, fontSize: `${size}px` });
      shownList.push({ id: words.text, ...box });
    }
    window.pokerState = { time, photoId: stand ? stand.photo.id ?? stand.photo.src : null, wordList: shownList, faceList: stand ? findFaceBoxes(stand) : [] };     // what a test reads off the page
  };
  kit.onSeek(drawMoment);
  drawMoment(0);

  // The layout report looks once each event's picture stands.
  for (const event of timeline.events) {
    const ready = momentDict[`${event.action}:${event.targets[0]}`] ?? momentDict[event.action] ?? kit.findEventStart(timeline, event) + 1.4;
    kit.addLayoutMoment(event.animation, Math.min(duration - 0.1, ready));
  }
  if (timeline.events.length === 0) kit.addLayoutMoment(timeline.animations[0].index, Math.min(duration - 0.1, 1.5));
}

// A standing card the gloved hand puts down at `at`: its place at any second, and the hand's work. `base` is what it stands on.
export function setDown({ x, z, at, base, height = LARGE_CARD.height, width = LARGE_CARD.width, from = [0.5, 1.5, 0.25], lean = -0.45, away = [1.9, 1.9, 0.3] }) {
  const find = (time) => { const far = 1 - smooth(between(time, at, at + 0.75)); return { x: x + from[0] * far, y: base + from[1] * far, z: z + from[2] * far }; };
  const work = { come: at - 0.01, touch: at, release: at + 0.76, gone: at + 1.12, lean, away, at: (time) => { const place = find(time); return [place.x + width * 0.38, place.y + height - 0.06, place.z - 0.04]; } };
  return { find, work };
}
export const makeStandingCard = (photo, back) => makeCard(photo.front, back, LARGE_CARD);
