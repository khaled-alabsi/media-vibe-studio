// Which frame a tool's picture is drawn for. Most tools draw in a wide and in a tall frame; a tool whose `madeFor` is "tall" or
// "wide" (the program's own lists, which the build of a video checks too) is offered only in a project of that shape.

export const TALL = "tall";
export const WIDE = "wide";
const FRAME_BY_SHAPE = {[TALL]: [1080, 1920], [WIDE]: [1920, 1080]};   // the frames the program makes

// Give me the shape of a frame, "tall" or "wide".
export function findFrameShape([width, height]) {
  return height > width ? TALL : WIDE;
}

// Say whether a tool can be chosen for a frame.
export function isMadeForFrame(entry, resolution) {
  return !entry.madeFor || entry.madeFor === findFrameShape(resolution);
}

// Give me the line a tool's card shows in a frame it is not made for, or "".
export function sayFrameNote(entry, resolution) {
  return isMadeForFrame(entry, resolution) ? "" : `Only for a ${entry.madeFor} video. This video is ${findFrameShape(resolution)}.`;
}

// Give me the frame a tool's example is drawn in: the project's own, or the one the tool is made for.
export function findExampleFrame(entry, resolution) {
  return isMadeForFrame(entry, resolution) ? resolution : FRAME_BY_SHAPE[entry.madeFor];
}
