// Photos as large cards that stand on the poker table one beside the other, each put down by a gloved hand, with a brass plate before it: the
// opening (`poker_photo`) and the death (`poker_farewell`).
import { moveHand } from "./poker_gloves.mjs";
import { placeCard } from "./poker_film.mjs";
import { FELT, LARGE_CARD, between, dimLight, lookAt, makeEyePath, smooth } from "./poker_plan.mjs";
import { makeStandingCard, setDown } from "./poker_scene.mjs";
import { makePlate, makeStack, standPlate } from "./poker_table.mjs";

const APART = 3.1, ROW_Z = 1.2;                       // from card to card, and how far the row stands from the table's middle
const SHORTEST_STAND = 2.6;                           // a card stands at least this long before the eye goes on to the next
const TRAVEL = 1.1;                                   // the seconds the eye takes from card to card
const FAR = 1.72, NEAR = 1.6;                         // how far the eye is from a card when it comes and when it goes on
const PLATE_BEFORE = 0.24, PLATE_SECONDS = 0.6;
const LEAST_REMEMBER = 3;                             // the name and the years stand at least this long before the next photo
// chips round each card: what, right of it, behind it
const STACKS = [[[["red", 9], ["cream", 1], ["red", 1]], -0.74, -0.55], [[["black", 6]], -1.12, -0.7], [[["green", 11], ["cream", 1]], 0.72, -0.8], [[["cream", 7]], 1.1, -0.5]];

// The photos in the order they come, each with the second its card is put down (`at`) and the one its plate comes (`plateAt`).
export function readStandingRow({ timeline, kit, toolName, photoList, plateList = null }) {
  const findStart = (action, id) => { const event = timeline.events.find((one) => one.action === action && one.targets[0] === id); return event ? kit.findEventStart(timeline, event) : null; };
  const rowList = photoList.map((photo, number) => ({ ...photo, at: number === 0 ? -0.35 : findStart("show", photo.id) })).filter(({ at }) => at !== null).sort((one, other) => one.at - other.at);
  rowList.forEach((photo, n) => {
    const plateAt = plateList ? plateList[n]?.at ?? null : photo.caption ? findStart("caption", photo.id) : null;
    photo.plate = plateAt === null ? null : { at: Math.max(plateAt, photo.at + 0.5), lineList: plateList ? plateList[n].lineList : [{ text: photo.caption, field: `${photo.field}.caption` }] };
    if (n > 0 && photo.at - Math.max(0, rowList[n - 1].at) < SHORTEST_STAND) throw new Error(`${toolName}: the photo ${photo.id} comes too soon after the one before: put its \`show\` at least ${SHORTEST_STAND} seconds later, or leave a photo out`);
    if (n === 1 && plateList && photo.at < rowList[0].plate.at + LEAST_REMEMBER) throw new Error(`${toolName}: the photo ${photo.id} is shown before the name and the years could be read: put its \`show\` at least ${LEAST_REMEMBER} seconds after \`remember\``);
  });
  return rowList;
}

export function layStandingRow({ photoList, hands, back, duration }, { dimAt = null } = {}) {
  const spotList = photoList.map((photo, n) => ({ photo, x: (n - (photoList.length - 1) / 2) * APART, card: makeStandingCard(photo, back), ...setDown({ x: (n - (photoList.length - 1) / 2) * APART, z: ROW_Z, at: photo.at, base: FELT }) }));
  const plateList = spotList.filter(({ photo }) => photo.plate).map((spot) => ({ spot, at: spot.photo.plate.at, lineList: spot.photo.plate.lineList, plate: makePlate(spot.photo.plate.lineList.map(({ text }) => text.toUpperCase())) }));
  const stackList = spotList.flatMap(({ x }, n) => STACKS.map(([partList, right, behind], k) => { const stack = makeStack(partList, 10 + n * 7 + k), side = n % 2 ? -1 : 1; stack.position.set(x + right * side, FELT * 0.3, ROW_Z + behind); return stack; }));
  const leaveAt = (n) => (n + 1 < photoList.length ? photoList[n + 1].at + 0.15 : duration + 1);
  // the eye is a little over the middle of the card and its plate, so both stand above the subtitles
  const look = LARGE_CARD.height * 0.42, keyList = spotList.flatMap(({ x, photo }, n) => [{ t: n ? photo.at + 0.15 + TRAVEL : 0, ...lookAt(x, ROW_Z, FAR, 0.78, look) }, { t: leaveAt(n), ...lookAt(x, ROW_Z, NEAR, 0.75, look) }]);
  const momentDict = {};
  for (const { photo } of spotList) momentDict[`show:${photo.id}`] = photo.at + 0.3 + TRAVEL;
  for (const { spot, at } of plateList) momentDict[dimAt === null ? `caption:${spot.photo.id}` : "remember"] = at + 0.8;
  return {
    thingList: [...spotList.map(({ card }) => card), ...plateList.map(({ plate }) => plate), ...stackList],
    findEye: makeEyePath(keyList), momentDict,
    ...(dimAt === null ? {} : { findLight: (time) => { const now = spotList.findLast(({ photo }) => time >= photo.at) ?? spotList[0]; return dimLight(time, { dimAt, x: now.x, z: ROW_Z }); } }),
    wordList: plateList.flatMap(({ spot, at, lineList, plate }) => lineList.map(({ text, field }, n) => {
      const line = plate.userData.lineList[n];
      return { id: `plate-${spot.photo.id ?? "person"}-${n}`, text, field, thing: plate, box: { x: 0, ...line }, from: at + PLATE_SECONDS, until: leaveAt(spotList.indexOf(spot)) };
    })),
    standList: spotList.map(({ photo, card }, n) => ({ photo, card, from: n ? photo.at + 0.9 : 0, until: leaveAt(n) })),
    moveAll: (time) => {
      for (const { photo, card, find } of spotList) { card.visible = time > photo.at; placeCard(card, { ...find(time), lie: 0, lean: 0.07 }); }
      for (const { spot, at, plate } of plateList) { plate.visible = time > at; standPlate(plate, { x: spot.x, z: ROW_Z + PLATE_BEFORE, rise: smooth(between(time, at, at + PLATE_SECONDS)) }); }
      moveHand(hands.setter, spotList.map(({ work }) => work), time);
    },
  };
}
