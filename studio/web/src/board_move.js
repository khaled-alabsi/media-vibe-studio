// Moving a thing on the chalkboard: a word, formula, diagram or sentence dragged on the live view, or stepped with the
// arrow keys, is stored as its `move`, how far it stands from the place the board gives it, as fractions of the frame's
// width and height (across, then down). Its frame, meaning, ring, lines and arrows are drawn from its place, so they go
// with it.

export const MOVE_STEP = 0.01;          // an arrow key moves the picked thing a hundredth of the frame
export const MOVE_LARGE_STEP = 0.05;    // with Shift held, a twentieth
const MOVE_LIMIT = 1;                   // the contract's bound on each fraction
const MOVE_DIGITS = 1000;               // fractions are kept to three places: a thousandth of a 1920 px frame is 2 px

const MOVABLE_KIND_SET = new Set(["cell", "sentence"]);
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
  if (isMovableKind(picked.kind)) {
    return `${head} Drag it to move it, or use the arrow keys. Tap an empty spot to let go.`;
  }
  if (picked.kind === "arrow") {
    return `${head} An arrow follows the two things it joins: move one of them.`;
  }
  return `${head} A part's heading and the title stand where the board puts them.`;
}

// Give me the shift [dx, dy], in frame pixels, cut so the box `box` ({left, top, width, height}) pushed by it stays
// inside a frame of `width` x `height`.
export function limitShift(box, dx, dy, width, height) {
  const cut = (value, start, size, whole) => Math.min(Math.max(value, -start), Math.max(-start, whole - start - size));
  return [cut(dx, box.left, box.width, width), cut(dy, box.top, box.height, height)];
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
