// Moving a thing on the chalkboard: a word, formula, diagram or sentence dragged on the live view, or stepped with the
// arrow keys, is stored as its `at`, where its middle stands, as fractions of the frame's width and height (across, then
// down); the board then leaves it out of its rows, so adding, removing or reordering other things never pushes it. Its
// frame, meaning, ring, lines and arrows are drawn from its place, so they go with it. A `move` (how far it stood from the
// place the board gives it) is still read from older scenes, and a new place replaces it.

export const MOVE_STEP = 0.01;          // an arrow key moves the picked thing a hundredth of the frame
export const MOVE_LARGE_STEP = 0.05;    // with Shift held, a twentieth
const MOVE_LIMIT = 1;                   // the contract's bound on each fraction
const MOVE_DIGITS = 1000;               // fractions are kept to three places: a thousandth of a 1920 px frame is 2 px

const MOVABLE_KIND_SET = new Set(["cell", "sentence", "drawing"]);   // a drawing moves by its points, the others by a place
const LIST_OF_KIND = {cell: "cells", sentence: "sentences"};
const ARROW_KEY_STEPS = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]};

// Give me true when a picked thing of kind `kind` can be moved (a word, formula, diagram or sentence; not an arrow, a
// part's heading or the title, whose places follow from other things).
export function isMovableKind(kind) {
  return MOVABLE_KIND_SET.has(kind);
}

// Give me the line under the board for the picked thing `picked` ({name, kind, isDrawn}): its name, and what a person
// can do with it (drag a thing that moves; for an arrow, a part's heading or the title, why it stays).
export function sayPickedLine(picked) {
  const head = `${picked.name} picked${picked.isDrawn ? "" : ": not drawn yet at this point of the timeline"}.`;
  if (picked.hasAxes) {                  // a drawn diagram whose axes the page marked: a tap inside them adds a point
    return `${head} Tap inside its axes to add a point there, or drag it to move it. Tap an empty spot to let go.`;
  }
  if (isMovableKind(picked.kind)) {
    return `${head} Drag it to move it, or press Tab to reach its handle and use the arrow keys. Tap an empty spot to let go.`;
  }
  if (picked.kind === "arrow") {
    return `${head} An arrow follows the two things it joins: move one of them.`;
  }
  return `${head} A part's heading and the title stand where the board puts them.`;
}

// Give me the same line for a phone, short enough for one line of its screen: the name, and one sentence of what a finger
// can do with the picked thing (no arrow keys, no empty spot to tap: a tap on the dark stage lets go).
export function sayPickedLineOnPhone(picked) {
  const head = `${picked.name} picked${picked.isDrawn ? "" : ": not drawn yet"}.`;
  if (picked.hasAxes) {
    return `${head} Tap inside its axes to add a point.`;
  }
  if (isMovableKind(picked.kind)) {
    return `${head} Drag it to move it.`;
  }
  if (picked.kind === "arrow") {
    return `${head} Move one of the two things it joins.`;
  }
  return head;
}

// Give me the shift [dx, dy], in frame pixels, cut so the box `box` ({left, top, width, height}) pushed by it stays
// inside a frame of `width` x `height`.
export function limitShift(box, dx, dy, width, height) {
  const cut = (value, start, size, whole) => Math.min(Math.max(value, -start), Math.max(-start, whole - start - size));
  return [cut(dx, box.left, box.width, width), cut(dy, box.top, box.height, height)];
}

// Give me the shift {dx, dy, guideList} after the box `box` pushed by `dx`, `dy` (frame pixels) snaps to the other things'
// boxes (`otherBoxList`, each {left, top, width, height}) and to the middle of a `width` x `height` frame: its left edge,
// middle or right edge lands on another's left edge, middle or right edge when it is `reach` pixels or nearer, and the same
// down the frame. `guideList` holds a line for each snap ({axis: "x", at} is a line down the frame at x = at).
export function snapShift(box, dx, dy, otherBoxList, width, height, reach) {
  const snapAxis = (start, size, shift, targetList) => {
    let best = null;
    for (const own of [start, start + size / 2, start + size]) {
      for (const target of targetList) {
        const gap = target - (own + shift);
        if (Math.abs(gap) <= reach && (best === null || Math.abs(gap) < Math.abs(best.gap))) {
          best = {gap, at: target};
        }
      }
    }
    return best;
  };
  const edgesOf = (startKey, sizeKey, whole) => [whole / 2, ...otherBoxList.flatMap((other) => [other[startKey], other[startKey] + other[sizeKey] / 2,
                                                                                                 other[startKey] + other[sizeKey]])];
  const snapX = snapAxis(box.left, box.width, dx, edgesOf("left", "width", width));
  const snapY = snapAxis(box.top, box.height, dy, edgesOf("top", "height", height));
  const guideList = [...(snapX ? [{axis: "x", at: snapX.at}] : []), ...(snapY ? [{axis: "y", at: snapY.at}] : [])];
  return {dx: dx + (snapX ? snapX.gap : 0), dy: dy + (snapY ? snapY.gap : 0), guideList};
}

function roundFraction(value) {
  return Math.round(Math.min(MOVE_LIMIT, Math.max(-MOVE_LIMIT, value)) * MOVE_DIGITS) / MOVE_DIGITS;
}

// Give me the move after `oldMove` (or none) is pushed by `dx` and `dy` frame pixels on a frame of `width` x `height`;
// undefined when the thing ends where the board puts it, so the scene keeps no empty setting.
export function addMove(oldMove, dx, dy, width, height) {
  const [oldX, oldY] = oldMove || [0, 0];
  const next = [roundFraction(oldX + dx / width), roundFraction(oldY + dy / height)];
  return next[0] === 0 && next[1] === 0 ? undefined : next;
}

// Give me the move after an arrow key `key` on `oldMove`, a large step with Shift; null when the key is no arrow key.
export function stepMove(oldMove, key, isLarge) {
  const direction = ARROW_KEY_STEPS[key];
  if (!direction) {
    return null;
  }
  const step = isLarge ? MOVE_LARGE_STEP : MOVE_STEP;
  return addMove(oldMove, direction[0] * step, direction[1] * step, 1, 1);
}

// Give me how far a thing with `move` stands from its place, in words a person reads ("5% right, 2% up of the frame");
// "" when it stands where the board puts it.
export function sayMove(move) {
  if (!move) {
    return "";
  }
  const [across, down] = move;
  const partList = [];
  if (across !== 0) {
    partList.push(`${Math.round(Math.abs(across) * 100)}% ${across > 0 ? "right" : "left"}`);
  }
  if (down !== 0) {
    partList.push(`${Math.round(Math.abs(down) * 100)}% ${down > 0 ? "down" : "up"}`);
  }
  return partList.length > 0 ? `${partList.join(", ")} of the frame` : "";
}

// Give me the place [across, down] (fractions of a `width` x `height` frame, kept from 0 to 1) of the middle of the box `box`
// ({left, top, width, height}, frame pixels) pushed by `dx` and `dy`: where a dragged thing now stands, for its `at`.
export function placeOf(box, dx, dy, width, height) {
  const fraction = (value) => Math.round(Math.min(1, Math.max(0, value)) * MOVE_DIGITS) / MOVE_DIGITS;
  return [fraction((box.left + box.width / 2 + dx) / width), fraction((box.top + box.height / 2 + dy) / height)];
}

// Give me where the round arrow handle of a size `size` stands beside the picked thing's box `box` ({left, top}, frame
// pixels): right of the box, else left, above or below it, the first of those inside the `width` x `height` frame that
// covers none of the other things' boxes (`otherBoxList`), so a finger on it never lands on the next word. With no such
// spot it stands right of the box, or left of it at the frame's right edge.
export function placeArrowHandle(box, size, width, height, otherBoxList) {
  const gap = size * 0.3;
  const middleTop = box.top + box.height / 2 - size / 2;
  const middleLeft = box.left + box.width / 2 - size / 2;
  const spotList = [
    {left: box.left + box.width + gap, top: middleTop},
    {left: box.left - size - gap, top: middleTop},
    {left: middleLeft, top: box.top - size - gap},
    {left: middleLeft, top: box.top + box.height + gap},
  ];
  const isInside = (spot) => spot.left >= 0 && spot.top >= 0 && spot.left + size <= width && spot.top + size <= height;
  const coveredArea = (spot) => otherBoxList.reduce((sum, other) => {
    const across = Math.min(spot.left + size, other.left + other.width) - Math.max(spot.left, other.left);
    const down = Math.min(spot.top + size, other.top + other.height) - Math.max(spot.top, other.top);
    return sum + (across > 0 && down > 0 ? across * down : 0);
  }, 0);
  const insideList = spotList.filter(isInside);
  if (insideList.length === 0) {
    return spotList[0].left + size <= width ? spotList[0] : spotList[1];
  }
  // the first free spot; on a small board where none is free, the one that covers the least of the others
  return insideList.reduce((best, spot) => (coveredArea(spot) < coveredArea(best) ? spot : best));
}

// Give me the place a tap at `point` ({left, top}, frame pixels) gives a thing whose box is `box` ({width, height}, or null
// before it is measured): its middle on the tap, pushed back inside the `width` x `height` frame where its box would cross
// an edge.
export function placeAtTap(point, box, width, height) {
  const size = box || {width: 0, height: 0};
  const centred = {left: point.left - size.width / 2, top: point.top - size.height / 2, width: size.width, height: size.height};
  const [dx, dy] = limitShift(centred, 0, 0, width, height);
  return placeOf(centred, dx, dy, width, height);
}

// Give me how much the box `box` shifted by `dx`, `dy` covers another thing's box of `otherBoxList`: the largest share,
// 0 to 1, of the smaller box of each pair that lies under the other one. A drag that lands a thing on another is shown,
// never stopped (round 21's B16).
export function findCoverShare(box, dx, dy, otherBoxList) {
  const moved = {left: box.left + dx, top: box.top + dy, width: box.width, height: box.height};
  let largest = 0;
  for (const other of otherBoxList) {
    const across = Math.min(moved.left + moved.width, other.left + other.width) - Math.max(moved.left, other.left);
    const down = Math.min(moved.top + moved.height, other.top + other.height) - Math.max(moved.top, other.top);
    const smaller = Math.min(moved.width * moved.height, other.width * other.height);
    if (across > 0 && down > 0 && smaller > 0) {
      largest = Math.max(largest, (across * down) / smaller);
    }
  }
  return largest;
}

// Give me the place after an arrow key `key` on the thing whose box is `box` (a large step with Shift), or null when the key
// is no arrow key.
export function stepPlace(box, key, isLarge, width, height) {
  const direction = ARROW_KEY_STEPS[key];
  if (!direction) {
    return null;
  }
  const step = isLarge ? MOVE_LARGE_STEP : MOVE_STEP;
  return placeOf(box, direction[0] * step * width, direction[1] * step * height, width, height);
}

// Give me the place `at` pushed by `dx` and `dy` frame pixels on a `width` x `height` frame, kept from 0 to 1: a thing that
// already has its own place moves from it, never from its chalk's box, whose middle can sit a few pixels off it.
export function shiftPlace(at, dx, dy, width, height) {
  const fraction = (value) => Math.round(Math.min(1, Math.max(0, value)) * MOVE_DIGITS) / MOVE_DIGITS;
  return [fraction(at[0] + dx / width), fraction(at[1] + dy / height)];
}

// Give me the place the scene's data holds for the picked thing `item` ({kind, id}): its `at`, or undefined.
export function readItemPlace(data, item) {
  const list = data[LIST_OF_KIND[item.kind]] || [];
  const found = list.find((entry) => entry.id === item.id);
  return found ? found.at : undefined;
}

// Give me the scene's data with the picked thing `item` ({kind, id}) standing at `at`, where nothing else on the board can
// push it; its `move` goes, since the place replaces it. `at` undefined puts it back where the board puts it (no `at`, no
// `move`).
export function setItemPlace(data, item, at) {
  const key = LIST_OF_KIND[item.kind];
  const list = (data[key] || []).map((entry) => {
    if (entry.id !== item.id) {
      return entry;
    }
    const next = {...entry};
    delete next.move;
    if (at === undefined) {
      delete next.at;
    } else {
      next.at = at;
    }
    return next;
  });
  return {...data, [key]: list};
}

// Give me the ids of the words, formulas and diagrams the board lays out in the same row as the cell `item` ({kind, id})
// (the same `stage` on the same part, with no place of their own): the board lays that row out again once `item` leaves it.
// A thing with its own place, or anything but a cell, has none.
export function listRowMates(data, item) {
  const cellList = data.cells || [];
  const own = item.kind === "cell" ? cellList.find((cell) => cell.id === item.id) : undefined;
  if (!own || own.at) {
    return [];
  }
  return cellList.filter((cell) => cell.id !== own.id && !cell.at && cell.stage === own.stage && cell.part === own.part)
    .map((cell) => cell.id);
}

// Give me the scene's data with each row-mate of `item` (`listRowMates` of the data as it was before the drag) given the
// place it stood on the board, from `placeDict` ({id: [across, down]}, measured on the page before the drop), so the
// first word dragged out of a row leaves the others where the person saw them. A row-mate not in `placeDict` keeps its row.
export function keepRowMatesInPlace(data, item, placeDict) {
  const mateSet = new Set(listRowMates({...data, cells: (data.cells || []).map((cell) => (cell.id === item.id ? {...cell, at: undefined} : cell))}, item));
  const cellList = (data.cells || []).map((cell) => (mateSet.has(cell.id) && placeDict[cell.id]
    ? (({move, ...rest}) => ({...rest, at: placeDict[cell.id]}))(cell) : cell));
  return {...data, cells: cellList};
}

// Give me the move the scene's data holds for the picked thing `item` ({kind, id}), or undefined.
export function readItemMove(data, item) {
  const list = data[LIST_OF_KIND[item.kind]] || [];
  const found = list.find((entry) => entry.id === item.id);
  return found ? found.move : undefined;
}

// Give me the scene's data with the picked thing `item` ({kind, id}) moved to `move` (undefined puts it back where the
// board puts it).
export function setItemMove(data, item, move) {
  const key = LIST_OF_KIND[item.kind];
  const list = (data[key] || []).map((entry) => {
    if (entry.id !== item.id) {
      return entry;
    }
    const next = {...entry};
    if (move === undefined) {
      delete next.move;
    } else {
      next.move = move;
    }
    return next;
  });
  return {...data, [key]: list};
}
