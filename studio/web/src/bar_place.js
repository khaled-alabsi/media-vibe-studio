// Give me where the bar of the picked thing stands in the frame, in the frame's own pixels: under the picture ({top}) where the stage has room
// there (`roomBelow`), so it covers nothing; else under the title ({top}), else, where it would hide the picked thing, right under that thing
// ({top}), else at the frame's foot ({}). `barHeight` holds the bar with its room above and below.
export function placeBar({titleBottom = 0, itemTop, itemBottom, barHeight = 0, frameHeight = Infinity, roomBelow = 0}) {
  if (barHeight > 0 && roomBelow >= barHeight) {
    return {top: frameHeight};
  }
  const isClearOfItem = itemTop === undefined || itemTop >= titleBottom + barHeight;
  if (isClearOfItem) {
    return {top: titleBottom};
  }
  const hasRoomUnderItem = itemBottom !== undefined && itemBottom >= titleBottom && itemBottom + barHeight <= frameHeight;
  return hasRoomUnderItem ? {top: itemBottom} : {};
}
