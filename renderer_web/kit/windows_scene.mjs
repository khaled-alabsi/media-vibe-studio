// One scene of the lit windows look, for its tools (`windows_roles`, `windows_photo`, `windows_door`, `windows_quote`, `windows_farewell`): reads the
// photos and their faces, builds the street with the house, and keeps the unseen words at the place of the drawn letters.
import { LETTERS, paintBlind, placeOnBlind, printPhoto } from "./windows_blinds.mjs";
import { openHouseFilm } from "./windows_film.mjs";
import { makeStreet } from "./windows_house.mjs";
import { BLIND, PANE_PX, SPOTS } from "./windows_plan.mjs";

const BLIND_ON_SCREEN = { width: 700, height: 830 };     // about the widest and the least a photo on a blind gets in the frame, in pixels
const FACE_ROOM_PX = 12;                                 // kept between the words and a face

const isQuickView = (timeline) => timeline.isLiveView === true || timeline.layoutOnly === true;
export const findSceneEnd = (timeline) => timeline.duration || Math.max(...timeline.animations.map((one) => one.end));
export async function loadPicture(source) {
  const image = new Image();
  image.src = source.startsWith("/") && location.protocol === "file:" ? `file://${source}` : source;
  await image.decode();
  return image;
}
// The box of something painted on a blind, from the blind's middle in the house's unit.
export const toBlindBox = ({ left, top, width, height }) => ({ x: (left + width / 2 - BLIND.wide / 2) / PANE_PX, y: (BLIND.high / 2 - top - height / 2) / PANE_PX, width: width / PANE_PX, height: height / PANE_PX });

// A photo printed on a blind, with every face of it whole in the upper pane: {...photo, blind (its canvas), place, faceList}.
async function readPhoto({ timeline, kit, toolName, photo }) {
  const image = await loadPicture(photo.src), width = image.naturalWidth, height = image.naturalHeight, foundList = (timeline.data.photo_faces || []).find((one) => one.src === photo.src)?.faces || [];
  kit.findCoverScale(width, height, BLIND_ON_SCREEN.width, BLIND_ON_SCREEN.height, photo.src);     // refuses a photo that would turn soft
  const place = placeOnBlind({ toolName, photoName: `the photo ${photo.id ?? photo.src}`, width, height, faceList: foundList, room: photo.room });
  return { ...photo, place, faceList: place.faceList.map((face) => toBlindBox({ left: face.left, top: face.top, width: face.right - face.left, height: face.bottom - face.top })), blind: paintBlind(printPhoto(image, place, { until: photo.until })) };
}

// `prepare({photoList, plain, duration})` gives the scene: {pictures?, goldText?, lay}. `pictures` holds a window's first blind (the others are plain),
// and `lay({windows, door})` gives {thingList?, moveAll, findEye, wordList?, standList?, momentDict?}:
//   wordList    [{id, text, thing, box, from, until, field}]: letters on a thing, `box` from the thing's middle in the house's unit
//   standList   [{photo, window, from, until}]: the seconds in which a photo's window is what the viewer looks at
//   momentDict  an event's action, or `action:target`, to the second its picture stands, for the layout report
export async function openWindowsScene({ timeline, kit, toolName, photoList: specList = [], prepare }) {
  kit.keepWholeFrame();
  await document.fonts.load(`800 40px "${LETTERS}"`);
  const { width, height } = kit.frame(), duration = findSceneEnd(timeline), canvas = Object.assign(document.getElementById("picture"), { width, height }), texts = document.getElementById("texts");
  const photoList = await Promise.all(specList.map((photo) => readPhoto({ timeline, kit, toolName, photo }))), plain = paintBlind(null);
  const { pictures = {}, goldText, lay } = prepare({ photoList, plain, duration });
  const { group, windows, door } = await makeStreet({ pictures: Object.fromEntries(Object.keys(SPOTS).map((spot) => [spot, pictures[spot] ?? plain])), goldText });
  const { thingList = [], moveAll, findEye, wordList = [], standList = [], momentDict = {} } = lay({ windows, door });
  const film = await openHouseFilm({ canvas, isQuick: isQuickView(timeline), moveAll, findEye });
  film.scene.add(group, ...thingList);

  const findFaceBoxes = ({ photo, window: one }) => photo.faceList.map((face) => film.toFrame(one.blind, face));
  const isShownAt = (time) => ({ from, until }) => time >= from && time <= until;

  // Letters never stand on a face.
  for (const words of wordList) {
    const time = Math.min(words.until, words.from + 0.5), stand = standList.find(isShownAt(time));
    film.placeAll(time);
    const box = film.toFrame(words.thing, words.box);
    if (stand && findFaceBoxes(stand).some((face) => face.left < box.right + FACE_ROOM_PX && face.right > box.left - FACE_ROOM_PX && face.top < box.bottom + FACE_ROOM_PX && face.bottom > box.top - FACE_ROOM_PX)) {
      throw new Error(`${toolName}: the words "${words.text}" would stand on a face of the photo ${stand.photo.id ?? stand.photo.src}: cut the photo so its faces stand in its upper half`);
    }
  }

  const elementList = wordList.map((words) => {
    const element = Object.assign(document.createElement("div"), { className: "window-words", textContent: words.text });
    element.style.fontSize = "100px";
    texts.append(element);
    const natural = element.offsetWidth / 100;
    kit.registerText(words.id, element); kit.markField(element, words.field, words.field);
    return { ...words, element, natural };
  });
  const printList = standList.map((stand) => {
    const element = Object.assign(document.createElement("div"), { className: "window-print" });
    texts.prepend(element); kit.markField(element, stand.photo.field, stand.photo.srcField ?? `${stand.photo.field}.src`);
    return { ...stand, element };
  });
  kit.setFaceBoxProvider(() => window.windowsState.faceList.map(({ left, top, right, bottom }) => ({ box: [left, top, right, bottom] })));

  const wholeBlind = toBlindBox({ left: 0, top: 0, width: BLIND.wide, height: BLIND.high });
  const drawMoment = (time) => {
    film.seek(time);
    const stand = printList.findLast(isShownAt(time)) ?? null, shownList = [];
    for (const one of printList) {
      one.element.style.display = one === stand ? "block" : "none";
      if (one !== stand) continue;
      const box = film.toFrame(one.window.blind, wholeBlind);
      Object.assign(one.element.style, { left: `${box.left}px`, top: `${box.top}px`, width: `${box.right - box.left}px`, height: `${box.bottom - box.top}px` });
    }
    for (const words of elementList) {
      const isShown = isShownAt(time)(words);
      words.element.style.visibility = isShown ? "visible" : "hidden";
      if (!isShown) continue;
      const box = film.toFrame(words.thing, words.box), size = (box.right - box.left) / words.natural;
      Object.assign(words.element.style, { left: `${box.left}px`, top: `${(box.top + box.bottom - size) / 2}px`, fontSize: `${size}px`, transform: `scaleY(${(box.bottom - box.top) / size})` });     // letters seen from below are flatter than they are wide
      shownList.push({ id: words.text, ...box });
    }
    window.windowsState = { time, photoId: stand ? stand.photo.id ?? stand.photo.src : null, wordList: shownList, faceList: stand ? findFaceBoxes(stand) : [] };     // what a test reads off the page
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
