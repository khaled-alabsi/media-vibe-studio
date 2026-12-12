// Moving a thing on the chalkboard: what a drag or an arrow key writes into the scene.
// Run: node --test studio/tests/board_move.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {addMove, findCoverShare, isMovableKind, keepRowMatesInPlace, limitShift, listRowMates, placeArrowHandle, placeAtTap, placeOf, readItemMove, readItemPlace, sayMove, sayPickedLine,
        setItemMove, setItemPlace, shiftPlace, snapShift, stepMove, stepPlace} from "../web/src/board_move.js";

test("the first drag of a word out of its row keeps the row's other words where they stood defect", () => {
  const data = {cells: [
    {id: "ich", text: "ich", stage: 1}, {id: "du", text: "du", stage: 1}, {id: "er", text: "er", stage: 1, at: [0.9, 0.9]},
    {id: "wir", text: "wir", stage: 2}, {id: "sie", text: "sie", stage: 1, part: "Part 2"}]};
  // "er" has its own place and "wir" stands in another row; "sie" is in row 1 of another part
  assert.deepEqual(listRowMates(data, {kind: "cell", id: "ich"}), ["du"]);
  const moved = keepRowMatesInPlace(setItemPlace(data, {kind: "cell", id: "ich"}, [0.2, 0.7]), {kind: "cell", id: "ich"},
    {du: [0.6, 0.3]});
  assert.deepEqual(moved.cells.map((cell) => cell.at), [[0.2, 0.7], [0.6, 0.3], [0.9, 0.9], undefined, undefined]);
  // a word that already had its own place, or a sentence, has no row to keep
  assert.deepEqual(listRowMates(data, {kind: "cell", id: "er"}), []);
  assert.deepEqual(listRowMates(data, {kind: "sentence", id: "s1"}), []);
  // a row-mate the page did not measure keeps its row
  assert.equal(keepRowMatesInPlace(data, {kind: "cell", id: "ich"}, {}).cells[1].at, undefined);
});

test("a dragged box near another thing's edge or the board's middle snaps onto it, and shows a guide there", () => {
  const box = {left: 100, top: 100, width: 50, height: 20};
  const other = {left: 300, top: 400, width: 80, height: 40};
  // the box's left edge would land at 296, 4 px from the other's left edge at 300
  assert.deepEqual(snapShift(box, 196, 0, [other], 1920, 1080, 8), {dx: 200, dy: 0, guideList: [{axis: "x", at: 300}]});
  // its middle would land at 935 + 25 = 960 - 2, by the board's middle
  const centred = snapShift(box, 833, 0, [], 1920, 1080, 8);
  assert.equal(centred.dx, 835);
  assert.deepEqual(centred.guideList, [{axis: "x", at: 960}]);
  // down the frame: its bottom (120 + dy) lands on the other's top at 400
  assert.deepEqual(snapShift(box, 0, 283, [other], 1920, 1080, 8).guideList, [{axis: "y", at: 400}]);
});

test("a dropped thing keeps the place it was put in, which no other thing can push defect", () => {
  // Defect: a drag was kept as a distance from the place the board gives, and that place moved with every add, remove or
  // order change, so a word put beside a formula slid away when another word was added.
  // Fix: a drop writes where the thing's middle stands (`at`, fractions of the frame), and the board leaves it out of its rows.
  const box = {left: 100, top: 200, width: 200, height: 100};
  assert.deepEqual(placeOf(box, 280, -50, 1920, 1080), [0.25, 0.185]);     // its middle (200, 250) lands at (480, 200)
  assert.deepEqual(placeOf(box, -900, 2000, 1920, 1080), [0, 1], "a place stays on the frame");
  const data = {cells: [{id: "a", text: "a", move: [0.1, 0]}, {id: "b", text: "b"}]};
  const placed = setItemPlace(data, {kind: "cell", id: "a"}, [0.3, 0.2]);
  assert.deepEqual(placed.cells[0], {id: "a", text: "a", at: [0.3, 0.2]}, "the place replaces the old move");
  assert.deepEqual(readItemPlace(placed, {kind: "cell", id: "a"}), [0.3, 0.2]);
  assert.deepEqual(setItemPlace(placed, {kind: "cell", id: "a"}, undefined).cells[0], {id: "a", text: "a"}, "Put it back takes both away");
  assert.equal(placed.cells[1], data.cells[1]);
  assert.deepEqual(stepPlace(box, "ArrowRight", false, 1920, 1080), [0.114, 0.231]);   // a hundredth of the frame right of 200 / 1920
  assert.equal(stepPlace(box, "Enter", false, 1920, 1080), null);
  assert.deepEqual(shiftPlace([0.3, 0.2], 192, 10.8, 1920, 1080), [0.4, 0.21], "a placed thing moves from its own place");
  assert.deepEqual(shiftPlace([0.95, 0.5], 192, 0, 1920, 1080), [1, 0.5], "and stays on the frame");
});

test("a dragged box farther than the reach from every edge is left where the pointer puts it", () => {
  const box = {left: 100, top: 100, width: 50, height: 20};
  assert.deepEqual(snapShift(box, 37, 13, [{left: 500, top: 500, width: 10, height: 10}], 1920, 1080, 8), {dx: 37, dy: 13, guideList: []});
});

test("a drag of 192 px right and 54 px up on a 1920 x 1080 frame is a tenth across and a twentieth up", () => {
  assert.deepEqual(addMove(undefined, 192, -54, 1920, 1080), [0.1, -0.05]);
});

test("a drag adds to where the thing was moved before", () => {
  assert.deepEqual(addMove([0.1, 0.1], 96, 0, 1920, 1080), [0.15, 0.1]);
});

test("a drag back to the board's own place leaves no move in the scene", () => {
  assert.equal(addMove([0.05, 0], -96, 0, 1920, 1080), undefined);
});

test("a drag past the frame stops at the contract's bound of one whole frame", () => {
  assert.deepEqual(addMove([0.9, 0], 960, 0, 1920, 1080), [1, 0]);
});

test("an arrow key steps a hundredth, with Shift a twentieth; another key does nothing", () => {
  assert.deepEqual(stepMove(undefined, "ArrowRight", false), [0.01, 0]);
  assert.deepEqual(stepMove([0.01, 0], "ArrowDown", true), [0.01, 0.05]);
  assert.equal(stepMove(undefined, "Enter", false), null);
});

test("words, formulas, diagrams and sentences move; arrows, headings and the title do not", () => {
  assert.deepEqual(["cell", "sentence", "arrow", "part", "board"].map(isMovableKind), [true, true, false, false, false]);
});

test("a move is written on the picked thing only, and taken off again when it is put back", () => {
  const data = {cells: [{id: "ich", text: "ich"}, {id: "du", text: "du"}], sentences: [{id: "s", text: "ich + du"}]};
  const moved = setItemMove(data, {kind: "cell", id: "du"}, [0.1, 0]);
  assert.deepEqual(moved.cells, [{id: "ich", text: "ich"}, {id: "du", text: "du", move: [0.1, 0]}]);
  assert.deepEqual(readItemMove(moved, {kind: "cell", id: "du"}), [0.1, 0]);
  assert.deepEqual(setItemMove(moved, {kind: "cell", id: "du"}, undefined).cells[1], {id: "du", text: "du"});
  assert.deepEqual(setItemMove(data, {kind: "sentence", id: "s"}, [0, 0.2]).sentences[0].move, [0, 0.2]);
});

test("a move is said as how far right or left and up or down, in hundredths of the frame", () => {
  assert.equal(sayMove([0.05, -0.02]), "5% right, 2% up of the frame");
  assert.equal(sayMove([-0.1, 0]), "10% left of the frame");
  assert.equal(sayMove([0, 0.3]), "30% down of the frame");
  assert.equal(sayMove(undefined), "");
});

test("a drop that would push the thing off the board stops at the board's edge (defect)", () => {
  // Defect: a word dragged past the side of the board was saved there, out of sight, with nothing to drag back.
  // Fix: the drop is cut so the thing's box stays inside the frame.
  const box = {left: 100, top: 50, width: 200, height: 80};
  assert.deepEqual(limitShift(box, -500, 20, 1920, 1080), [-100, 20]);
  assert.deepEqual(limitShift(box, 3000, 2000, 1920, 1080), [1620, 950]);
  assert.deepEqual(limitShift(box, 40, -10, 1920, 1080), [40, -10]);
});

test("the line under the board says what the picked thing can do (defect)", () => {
  // Defect: the line said only "picked. Tap an empty spot to let go."; nothing said the word could be dragged, or why an
  // arrow or a heading would not move.
  // Fix: the line says how to move a word, formula, diagram or sentence, and why an arrow, a heading or the title stays.
  assert.equal(sayPickedLine({name: "Word: du", kind: "cell", isDrawn: true}),
               "Word: du picked. Drag it to move it, or press Tab to reach its handle and use the arrow keys. Tap an empty spot to let go.");
  assert.equal(sayPickedLine({name: "Arrow: ich to du", kind: "arrow", isDrawn: true}),
               "Arrow: ich to du picked. An arrow follows the two things it joins: move one of them.");
  assert.equal(sayPickedLine({name: "Title", kind: "board", isDrawn: false}),
               "Title picked: not drawn yet at this point of the timeline. A part's heading and the title stand where the board puts them.");
  // a drawn diagram with axes also takes a point where a tap inside its axes lands
  assert.equal(sayPickedLine({name: "Drawn diagram", kind: "cell", isDrawn: true, hasAxes: true}),
               "Drawn diagram picked. Tap inside its axes to add a point there, or drag it to move it. Tap an empty spot to let go.");
});

test("the arrow handle stands where it covers no other word defect", () => {
  // Defect: the handle stood right of the picked word even when the next word stood there, so a finger on the handle
  // could land on that word. Fix: right, left, above or below, the first spot that covers no other thing.
  const box = {left: 400, top: 900, width: 200, height: 100};
  assert.deepEqual(placeArrowHandle(box, 100, 1080, 1920, []), {left: 630, top: 900}, "right of the word when that is free");
  const rightWord = {left: 620, top: 880, width: 200, height: 140};
  assert.deepEqual(placeArrowHandle(box, 100, 1080, 1920, [rightWord]), {left: 270, top: 900}, "left of it when a word stands right");
  const leftWord = {left: 150, top: 880, width: 200, height: 140};
  assert.deepEqual(placeArrowHandle(box, 100, 1080, 1920, [rightWord, leftWord]), {left: 450, top: 770}, "above it when both sides are taken");
  // a phone's small board: the handle is as big as a word there, and no side is free
  const corner = {left: 20, top: 100, width: 200, height: 100};
  const beside = {left: 230, top: 80, width: 120, height: 140};
  const below = {left: 0, top: 230, width: 1080, height: 40};
  assert.deepEqual(placeArrowHandle(corner, 240, 1080, 1920, [beside, below]), {left: 0, top: 272},
                   "below, which covers less of the others than the word beside it");
});

test("a word placed by a tap near the board's edge stands whole on the board defect", () => {
  // Defect: the tap's point became the word's middle with no regard to its size, so a word tapped near the edge stood half
  // off the board. Fix: the word's own box is centred on the tap and pushed back inside the frame.
  const box = {width: 216, height: 100};
  assert.deepEqual(placeAtTap({left: 20, top: 960}, box, 1080, 1920), [0.1, 0.5], "pushed in from the left edge: its middle at 108 of 1080");
  assert.deepEqual(placeAtTap({left: 540, top: 1900}, box, 1080, 1920), [0.5, 1870 / 1920].map((value) => Math.round(value * 1000) / 1000),
                   "pushed up from the bottom edge");
  assert.deepEqual(placeAtTap({left: 540, top: 960}, box, 1080, 1920), [0.5, 0.5], "a tap in the middle stays");
  assert.deepEqual(placeAtTap({left: 540, top: 960}, null, 1080, 1920), [0.5, 0.5], "no box yet: the tap's point");
});

test("a dragged thing that lands on another says how much of the smaller one it covers defect", () => {
  // Defect (round 21's B16): the pie dragged into the drawn diagram's axes stood there with no sign. Fix: while it is
  // dragged, the share of the smaller of the two boxes that the dragged box covers is measured; past 30 percent the
  // pick box turns red and the line under the board says so. The drop is never stopped.
  const pie = {left: 0, top: 0, width: 200, height: 200};
  const axes = {left: 300, top: 0, width: 400, height: 400};
  assert.equal(findCoverShare(pie, 0, 0, [axes]), 0, "apart");
  assert.equal(findCoverShare(pie, 300, 0, [axes]), 1, "the whole pie inside the axes");
  assert.equal(findCoverShare(pie, 200, 0, [axes]), 0.5, "half the pie over the axes");
  const word = {left: 450, top: 450, width: 100, height: 40};
  assert.equal(findCoverShare(pie, 400, 400, [axes, word]), 1, "the word lies wholly under the pie: the larger share wins");
  assert.equal(findCoverShare(pie, 0, 0, []), 0, "nothing else on the board");
});
