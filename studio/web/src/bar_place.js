import {isShown} from "./stage_text.js";

// Give me where the bar of the picked thing stands in the frame, in the frame's own pixels: under the picture ({top}) where the stage has room
// there (`roomBelow`), so it covers nothing; else under the title ({top}), else, where it would hide the picked thing, right under that thing
// ({top}), else at the frame's foot ({}). Of those that leave the picked thing free, the one is taken that covers
// the fewest of the other drawn things (`drawnList`, each {top, bottom}). `barHeight` holds the bar with its room above and below.
// While a note stands at the foot (`isFootTaken`: why the scene cannot be drawn), the bar stays under the title.
export function placeBar({titleBottom = 0, itemTop, itemBottom, barHeight = 0, frameHeight = Infinity, roomBelow = 0, drawnList = [], isFootTaken = false}) {
  if (isFootTaken) {
    return {top: titleBottom};
  }
  if (barHeight > 0 && roomBelow >= barHeight) {
    return {top: frameHeight};
  }
  const footTop = frameHeight + Math.max(0, roomBelow) - barHeight;      // the strip under the picture, too low for the whole bar, takes what it can of it
  const isClearOfItem = itemTop === undefined || itemTop >= titleBottom + barHeight;
  const hasRoomUnderItem = itemBottom !== undefined && itemBottom >= titleBottom && itemBottom <= footTop;
  const isFootClear = itemBottom === undefined || itemBottom <= footTop;
  const everyPlaceList = [
    {from: titleBottom, spot: {top: titleBottom}, leavesItemFree: isClearOfItem},
    {from: itemBottom, spot: {top: itemBottom}, leavesItemFree: hasRoomUnderItem},
    {from: footTop, spot: roomBelow > 0 ? {top: footTop} : {}, leavesItemFree: isFootClear},
  ];
  const freeList = everyPlaceList.filter(({leavesItemFree}) => leavesItemFree);
  // a photo that fills the frame is under the bar wherever it stands: then only what is drawn on the photo counts
  const placeList = freeList.length > 0 ? freeList : [everyPlaceList[2], everyPlaceList[0]];
  const countCovered = ({from}) => drawnList.filter(({top, bottom}) => top < from + barHeight && bottom > from).length;
  const fewest = Math.min(...placeList.map(countCovered));
  return placeList.find((place) => countCovered(place) === fewest)?.spot ?? {};
}

// Give me where the picked thing begins and ends ({itemTop, itemBottom}) over all its parts shown now, a row's name and its bars; {} when none is shown.
export function measureItem(pageDocument, field) {
  const boxList = [...(pageDocument?.querySelectorAll("[data-field]") || [])].filter((element) => element.dataset.field === field && isShown(element))
    .map((element) => element.getBoundingClientRect()).filter((box) => box.width > 0 && box.height > 0);
  return boxList.length ? {itemTop: Math.min(...boxList.map((box) => box.top)), itemBottom: Math.max(...boxList.map((box) => box.bottom))} : {};
}

const GROUND_SHARE = 0.4;     // a drawn thing taller than this share of the frame is the ground others stand on (a half, a photo): the bar may lie on it

// Give me the drawn things of the page beside the picked one, each {top, bottom} in the frame's pixels: those shown now that can be picked.
export function listDrawnBeside(pageDocument, field, frameHeight) {
  return [...(pageDocument?.querySelectorAll("[data-field]") || [])]
    .filter((element) => element.dataset.field !== field && isShown(element))
    .map((element) => element.getBoundingClientRect())
    .filter((box) => box.width > 0 && box.height > 0 && box.height <= frameHeight * GROUND_SHARE)
    .map(({top, bottom}) => ({top, bottom}));
}
