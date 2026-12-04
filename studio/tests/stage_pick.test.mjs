// Which drawn piece a tap on the live view picks, without a browser: the pieces near the tap are measured by the page,
// and the choice among them is made here.
// Run: node --test studio/tests/stage_pick.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import * as stageText from "../web/src/stage_text.js";

const DESKTOP_SCALE = 0.26;             // a 1080 px wide board shown 280 px wide, as the critic measured on a desktop
const PHONE_SCALE = 0.18;               // the same board on a 390 px wide phone

test("a tap 15 screen pixels beside a word picks it, on a desktop and on a phone defect", () => {
  // Defect: the reach was 24 of the page's own pixels, which the live view shows at 6 screen pixels on a desktop and 4 on a
  // phone, so a finger a little beside a word picked nothing. Fix: the reach is in screen pixels, divided by the scale.
  for (const scale of [DESKTOP_SCALE, PHONE_SCALE]) {
    const word = {piece: "cell:ich", distance: 15 / scale, area: 5000, isArea: true, isDrawn: true};
    assert.deepEqual(stageText.pickNearestPiece([word], scale), {piece: "cell:ich", isDrawn: true}, `scale ${scale}`);
    const far = {...word, distance: 40 / scale};
    assert.equal(stageText.pickNearestPiece([far], scale), null, "a tap 40 screen pixels away picks nothing");
  }
});

test("a tap inside a diagram that an arrow's box crosses picks the diagram, and a tap on the arrow's line picks the arrow defect", () => {
  // Defect: the smallest box holding the tap won, and a diagonal arrow's box is a large, mostly empty rectangle, so a tap on
  // the diagram under it picked the arrow. Fix: the nearest drawn chalk wins; inside a word's or diagram's box counts as a
  // few screen pixels from it, so only a tap right on the arrow's line goes to the arrow.
  const scale = DESKTOP_SCALE;
  const chart = {piece: "cell:bars", distance: stageText.INSIDE_SCREEN_PX / scale, area: 25000, isArea: true, isDrawn: true};
  const arrowFar = {piece: "arrow:ich->wir", distance: 30, area: 11000, isArea: false, isDrawn: true};
  assert.equal(stageText.pickNearestPiece([arrowFar, chart], scale).piece, "cell:bars");
  const arrowOn = {...arrowFar, distance: 2};
  assert.equal(stageText.pickNearestPiece([chart, arrowOn], scale).piece, "arrow:ich->wir");
});

test("two pieces at the same distance give the tap to the smaller one, so a word inside its frame wins", () => {
  const frame = {piece: "frame:ich", distance: 0, area: 9000, isArea: true, isDrawn: true};
  const word = {piece: "cell:ich", distance: 0, area: 3000, isArea: true, isDrawn: true};
  assert.equal(stageText.pickNearestPiece([frame, word], DESKTOP_SCALE).piece, "cell:ich");
});

test("a thing not drawn yet is picked only when no drawn thing is in reach, and says it is not drawn defect", () => {
  // Defect: a tap where a sentence would be written later did nothing and said nothing. Fix: an undrawn piece in reach is
  // the second choice, and the pick says it is not drawn yet, so the studio can say so.
  const undrawn = {piece: "sentence:sum", distance: 0, area: 4000, isArea: true, isDrawn: false};
  assert.deepEqual(stageText.pickNearestPiece([undrawn], DESKTOP_SCALE), {piece: "sentence:sum", isDrawn: false});
  const drawn = {piece: "cell:du", distance: 10 / DESKTOP_SCALE, area: 3000, isArea: true, isDrawn: true};
  assert.equal(stageText.pickNearestPiece([undrawn, drawn], DESKTOP_SCALE).piece, "cell:du");
});

test("a thing not drawn yet is picked only by a tap on its own box, never from a finger's reach beside it defect", () => {
  // Defect: on a phone a tap on an empty-looking spot picked a sentence the board writes later, 20 screen pixels away, so
  // the person could not let a pick go there. Fix: nothing shows where an undrawn thing stands, so only its own box picks it.
  for (const isTouch of [false, true]) {
    const beside = {piece: "sentence:sum", distance: 20 / PHONE_SCALE, area: 4000, isArea: true, isDrawn: false};
    assert.equal(stageText.pickNearestPiece([beside], PHONE_SCALE, isTouch), null, `a tap beside it picks nothing (touch ${isTouch})`);
    const onIt = {...beside, distance: 0};
    assert.deepEqual(stageText.pickNearestPiece([onIt], PHONE_SCALE, isTouch), {piece: "sentence:sum", isDrawn: false});
  }
});

test("a finger 35 screen pixels from an arrow or a drawn line picks it on a touch screen, a mouse does not defect", () => {
  // Defect: an arrow is a thin chalk line, and a finger had to land within 22 screen pixels of it, closer than a finger's
  // own width. Fix: on a touch screen a line's reach is 40 screen pixels; a word's stays 22, and a mouse keeps 22 for both.
  const arrow = {piece: "arrow:ich->wir", distance: 35 / PHONE_SCALE, area: 11000, isArea: false, isDrawn: true};
  const drawing = {piece: "drawing:drawing", distance: 35 / PHONE_SCALE, area: 11000, isArea: false, isDrawn: true};
  const word = {piece: "cell:ich", distance: 35 / PHONE_SCALE, area: 3000, isArea: true, isDrawn: true};
  assert.equal(stageText.pickNearestPiece([arrow], PHONE_SCALE, true).piece, "arrow:ich->wir");
  assert.equal(stageText.pickNearestPiece([drawing], PHONE_SCALE, true).piece, "drawing:drawing");
  assert.equal(stageText.pickNearestPiece([word], PHONE_SCALE, true), null);
  assert.equal(stageText.pickNearestPiece([arrow], PHONE_SCALE, false), null);
  assert.equal(stageText.isAreaPiece("drawing:drawing"), false, "a drawing is a line: its box is mostly empty");
});

test("only words, sentences, headings and their frames count a tap inside their box as a hit; lines do not", () => {
  for (const piece of ["cell:ich", "cell:bars:2", "frame:ich", "note:ich", "sentence:s", "title", "heading:zwei"]) {
    assert.equal(stageText.isAreaPiece(piece), true, piece);
  }
  for (const piece of ["arrow:a->b", "line:s", "mark:ich", "title-line", "heading-line:zwei"]) {
    assert.equal(stageText.isAreaPiece(piece), false, piece);
  }
});

test("a tap inside a drawn diagram's axes area is read as the diagram's own numbers defect", () => {
  // Defect: a tap on a picked drawn diagram only picked it again; a point could be added only by typing its numbers.
  // Fix: the board page marks the area between the axes with their ranges, and a tap there is turned into numbers.
  const box = {left: 100, top: 50, width: 200, height: 100};
  const axes = {x: [-1, 7], y: [0, 4]};
  assert.deepEqual(stageText.readAxesNumbers(box, axes, 100, 150), {x: -1, y: 0}, "the bottom left corner");
  assert.deepEqual(stageText.readAxesNumbers(box, axes, 300, 50), {x: 7, y: 4}, "the top right corner: up is a larger y");
  assert.deepEqual(stageText.readAxesNumbers(box, axes, 200, 100), {x: 3, y: 2}, "the middle");
  assert.equal(stageText.readAxesNumbers(box, axes, 99, 100), null, "left of the area");
  assert.equal(stageText.readAxesNumbers(box, axes, 200, 151), null, "under the area");
});

test("a press on a matrix's numbers names the row it lands in, a press off them names nothing defect", () => {
  // Defect (round 21's B9): an arrow from a matrix's row 1 could only be chosen in the arrow's card, from a list of 14
  // places. Fix: the Arrow tool's drag that starts or ends on a row of the matrix's numbers names that row.
  const entry = (matrix, row, column, left, top) => ({matrix, row, column, box: {left, top, right: left + 20, bottom: top + 20}});
  const oneMatrix = [entry(1, 1, 1, 100, 100), entry(1, 1, 2, 130, 100), entry(1, 2, 1, 100, 130), entry(1, 2, 2, 130, 130)];
  assert.equal(stageText.findMatrixRowAt(oneMatrix, 140, 110), "row 1");
  assert.equal(stageText.findMatrixRowAt(oneMatrix, 125, 128), "row 2", "the gap between two entries counts for the nearer row");
  assert.equal(stageText.findMatrixRowAt(oneMatrix, 60, 110), "", "on the bracket or beside the numbers: the whole formula");
  const twoMatrices = [...oneMatrix, entry(2, 1, 1, 200, 100), entry(2, 2, 1, 200, 130)];
  assert.equal(stageText.findMatrixRowAt(twoMatrices, 210, 140), "matrix 2 row 2");
  assert.equal(stageText.findMatrixRowAt(twoMatrices, 110, 105), "matrix 1 row 1");
  assert.equal(stageText.findMatrixRowAt([], 110, 105), "", "a word has no matrix");
});
