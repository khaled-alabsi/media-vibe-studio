// Features of the chalkboard's editor that need no browser: a formula's matrices and the places an arrow can name in
// them, the cells, arrows, sentences and parts of a board changed by the buttons with every action following, the steps
// of a diagram, and the ids each action of the chalkboard can name.
// Run: node --test studio/tests/chalkboard_model.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as formula from "../web/src/chalk_formula.js";
import * as board from "../web/src/chalkboard_model.js";

const CONTRACT_FILE = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates/chalkboard.contract.json");
const CONTRACT = JSON.parse(readFileSync(CONTRACT_FILE, "utf8"));
const TWO_MATRICES = "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix} + \\begin{bmatrix} 5 & 6 & 7 \\end{bmatrix}";

function buildScene() {
  return {
    id: "scene-1", title: "T", template: "chalkboard",
    data: {
      parts: ["rules", "plural"], part_titles: {plural: "Plural"}, starts_on: "rules",
      cells: [
        {id: "A", math: "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}", stage: 1},
        {id: "ich", text: "ich", note: "I", frame: "box", stage: 1, part: "plural"},
        {id: "bars", chart: {kind: "bar_chart", names: ["a", "b", "c"], values: [1, 2, 3]}, stage: 2},
      ],
      arrows: [{from: "A:row 1", to: "A:row 2"}, {from: "ich", to: "bars"}],
      sentences: [{id: "sum", text: "ich + du = wir", underline: "pink"}],
    },
    animations: [
      {words: "one", mood: "calm", events: [{action: "write", targets: ["A", "ich"]}]},
      {words: "two", mood: "calm", events: [{action: "arrow", targets: ["A:row 1->A:row 2", "ich->bars"]},
                                             {action: "go", targets: ["plural"]}, {action: "mark", targets: ["ich"]}]},
    ],
  };
}

test("a formula's matrices are counted and every row, column and entry is a place an arrow can name", () => {
  assert.deepEqual(formula.findMatrices(TWO_MATRICES), [{rowCount: 2, columnCount: 2}, {rowCount: 1, columnCount: 3}]);
  assert.deepEqual(formula.listMatrixPlaces("\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}"),
                   ["row 1", "row 2", "column 1", "column 2", "entry 1 1", "entry 1 2", "entry 2 1", "entry 2 2"]);
  assert.equal(formula.listMatrixPlaces("x^{2}").length, 0);
  assert.ok(formula.listMatrixPlaces(TWO_MATRICES).includes("matrix 2 column 3"), "a second matrix is named by its number");
});

test("the word to ring is chosen from the sentence's own words, and a ring waits until its thing is written defect", () => {
  // Defect: the word to ring was typed a second time into an empty box, and "Ring it in animation 2" rang a sentence the
  // board writes only in animation 3. Fix: the sentence's words are buttons, and the ring goes into the later of the two.
  assert.deepEqual(board.listRingWords("Kommst du mit? Ja, du!", 22), ["Kommst", "du", "mit", "Ja"]);
  assert.deepEqual(board.listRingWords("a verylongwordthatisovertheboardslimit b", 10), ["a", "b"]);
  assert.deepEqual(board.listRingWords("", 22), []);
  const animationList = [{events: []}, {events: []}, {events: [{action: "write", targets: ["s"]}]}];
  assert.equal(board.findRingAnimation(animationList, 1, "s", "write"), 2, "animation 2 shows; the sentence is written in 3");
  assert.equal(board.findRingAnimation(animationList, 2, "s", "write"), 2);
  assert.equal(board.findRingAnimation([{events: []}], 0, "s", "write"), 0, "a thing on the board from the start");
});

test("a matrix is edited as a grid of boxes, not by typing & and \\\\ into its LaTeX defect", () => {
  // Defect: a matrix's entries could be changed only inside its LaTeX, between `&` and `\\`. Fix: the card shows each
  // matrix as a grid of boxes with a row and a column to add or take off, written back into the formula.
  const twoByTwo = "A = \\begin{bmatrix} 1 & 2 \\\\ 3 & 4 \\end{bmatrix} + x";
  assert.deepEqual(formula.readMatrixGrid(twoByTwo, 0), [["1", "2"], ["3", "4"]]);
  assert.equal(formula.readMatrixGrid(twoByTwo, 1), null);
  assert.equal(formula.writeMatrixGrid(twoByTwo, 0, [["1", "2"], ["3", "$5"]]), "A = \\begin{bmatrix} 1 & 2 \\\\ 3 & $5 \\end{bmatrix} + x",
               "the brackets and the rest of the formula stay; a $ in an entry is written as it is");
  const grown = formula.resizeMatrixGrid(formula.resizeMatrixGrid([["1", "2"], ["3", "4"]], "row"), "column");
  assert.deepEqual(grown, [["1", "2", "0"], ["3", "4", "0"], ["0", "0", "0"]]);
  assert.deepEqual(formula.resizeMatrixGrid(grown, "-row"), [["1", "2", "0"], ["3", "4", "0"]]);
  assert.deepEqual(formula.resizeMatrixGrid([["7"]], "-column"), [["7"]], "one box stays");
  assert.deepEqual(formula.readMatrixGrid("\\begin{pmatrix} 1 & 2 \\\\ 3 \\end{pmatrix}", 0), [["1", "2"], ["3", ""]], "a short row is filled");
  assert.equal(formula.writeMatrixGrid(TWO_MATRICES, 1, [["9"]]).match(/9/g).length, 1, "only the second matrix changes");
});

test("every place the page lists for a formula is one the board's own grammar reads", () => {
  const board_pattern = /^(?:matrix\s*(\d+)\s+)?(row|column|entry)\s*(\d+)(?:\s*,?\s*(\d+))?$/i;   // chalkboard.html's PLACE
  for (const place of formula.listMatrixPlaces(TWO_MATRICES)) {
    assert.match(place, board_pattern);
  }
});

test("a new cell of each kind gets an id no other cell has, and holds only its own kind of content", () => {
  const cellList = [{id: "word", text: "x", stage: 1}];
  const word = board.buildEmptyCell("text", cellList);
  const math = board.buildEmptyCell("math", cellList);
  const chart = board.buildEmptyCell("chart", cellList);
  const plot = board.buildEmptyCell("plot", cellList);
  assert.deepEqual([word.id, math.id, chart.id, plot.id], ["word2", "formula", "chart", "diagram"]);
  assert.deepEqual(board.CELL_KIND_LIST.map((kind) => board.findCellKind({[kind.key]: kind.key === "text" ? "" : {}})),
                   ["text", "math", "chart", "plot"]);
  assert.equal(board.findCellKind(plot), "plot");
  assert.equal(Object.keys(chart).filter((key) => ["text", "math", "chart", "plot"].includes(key)).length, 1);
});

test("changing what a cell holds keeps its id, frame, colour, stage and part and drops the old content", () => {
  const cell = {id: "ich", text: "ich", note: "I", frame: "circle", colour: "pink", stage: 2, part: "plural"};
  const formulaCell = board.switchCellKind(cell, "math");
  assert.equal(formulaCell.text, undefined);
  assert.deepEqual({id: formulaCell.id, frame: formulaCell.frame, colour: formulaCell.colour, stage: formulaCell.stage,
                    part: formulaCell.part, math: formulaCell.math}, {id: "ich", frame: "circle", colour: "pink", stage: 2,
                                                                      part: "plural", math: ""});
});

test("a ready-made diagram of every kind the contract names starts with numbers the board can draw, and its steps are counted", () => {
  const kindList = CONTRACT.data_schema.properties.cells.items.properties.chart.properties.kind.enum;
  assert.deepEqual(Object.keys(board.CHART_FIELD_DICT).sort(), [...kindList].sort(), "the page knows every kind, and no other");
  for (const kind of kindList) {
    const chart = board.switchChartKind({kind: "bar_chart", colour: "pink", labels: ["x", "y"]}, kind);
    assert.equal(chart.kind, kind);
    const unknown = Object.keys(chart).filter((key) => key !== "kind" && !board.CHART_FIELD_DICT[kind].includes(key));
    assert.deepEqual(unknown, [], `${kind} starts with a setting its own form does not show`);
    assert.ok(board.countDiagramSteps({id: "c", chart}) >= 1);
  }
  assert.equal(board.switchChartKind({kind: "bar_chart", colour: "pink"}, "pie_chart").colour, "pink", "the colour carries over");
  assert.equal(board.countDiagramSteps({id: "c", chart: {kind: "bar_chart", values: [1, 2, 3]}}), 4);
  assert.equal(board.countDiagramSteps({id: "c", chart: {kind: "histogram", values: [1], curve: false}}), 2);
  assert.equal(board.countDiagramSteps({id: "c", chart: {kind: "scatter_clusters", groups: [[[1, 1]], [[2, 2]]]}}), 4);
  assert.equal(board.countDiagramSteps({id: "c", chart: {kind: "network", edges: [["a", "b"], ["b", "c"]]}}), 3);
});

test("a drawn diagram has as many steps as its highest numbered piece, and a step is named `<cell id>:<step>`", () => {
  const cell = {id: "d", plot: {points: [{at: [1, 1], step: 2}], lines: [{through: [[0, 0], [1, 1]], step: "4"}]}};
  assert.equal(board.countDiagramSteps(cell), 4);
  assert.deepEqual(board.listStepIds(cell), ["d:2", "d:3", "d:4"]);
  assert.equal(board.countDiagramSteps({id: "d", plot: {points: [{at: [1, 1]}]}}), 1);
  assert.deepEqual(board.listStepIds({id: "w", text: "x"}), []);
});

test("every piece a drawn diagram can hold is one of the contract's, with a start the contract accepts", () => {
  const plotProperties = CONTRACT.data_schema.properties.cells.items.properties.plot.properties;
  const pieceKeyList = board.PLOT_PIECE_LIST.map((piece) => piece.key).sort();
  const contractPieceList = Object.keys(plotProperties).filter((key) => plotProperties[key].type === "array" && key !== "labels"
    && key !== "x" && key !== "y" && key !== "z").sort();
  assert.deepEqual(pieceKeyList, contractPieceList);
  for (const piece of board.PLOT_PIECE_LIST) {
    for (const required of plotProperties[piece.key].items.required) {
      assert.ok(piece.start[required] !== undefined, `a new ${piece.key} entry holds its required ${required}`);
    }
  }
});

test("a copied cell is a separate cell right after the first, with an id of its own", () => {
  const scene = buildScene();
  const copied = board.duplicateCell(scene.data.cells, 1);
  assert.deepEqual(copied.map((cell) => cell.id), ["A", "ich", "ich2", "bars"]);
  copied[2].note = "changed";
  assert.equal(copied[1].note, "I");
});

test("moving an item stays put at the ends and swaps with its neighbour elsewhere", () => {
  assert.deepEqual(board.moveItem(["a", "b", "c"], 0, -1), ["a", "b", "c"]);
  assert.deepEqual(board.moveItem(["a", "b", "c"], 2, 1), ["a", "b", "c"]);
  assert.deepEqual(board.moveItem(["a", "b", "c"], 1, 1), ["a", "c", "b"]);
});

test("renaming a cell renames it in the arrows' ends, in an arrow's name and in the actions that write, point or mark it", () => {
  const renamed = board.renameItemId(buildScene(), "cell", "A", "left");
  assert.deepEqual(renamed.data.cells.map((cell) => cell.id), ["left", "ich", "bars"]);
  assert.deepEqual(renamed.data.arrows, [{from: "left:row 1", to: "left:row 2"}, {from: "ich", to: "bars"}]);
  assert.deepEqual(renamed.animations[0].events[0].targets, ["left", "ich"]);
  assert.deepEqual(renamed.animations[1].events[0].targets, ["left:row 1->left:row 2", "ich->bars"]);
  assert.equal(buildScene().data.cells[0].id, "A", "the scene given is not changed");
});

test("renaming a cell leaves a cell whose id only starts with the same letters alone", () => {
  const scene = buildScene();
  scene.data.cells.push({id: "Ab", text: "ab", stage: 1});
  scene.animations[0].events[0].targets.push("Ab");
  const renamed = board.renameItemId(scene, "cell", "A", "left");
  assert.deepEqual(renamed.animations[0].events[0].targets, ["left", "ich", "Ab"]);
  assert.equal(renamed.data.cells[3].id, "Ab");
});

test("renaming a sentence renames it in the actions", () => {
  const scene = buildScene();
  scene.animations.push({words: "three", mood: "calm", events: [{action: "write", targets: ["sum"]}]});
  const renamed = board.renameItemId(scene, "sentence", "sum", "total");
  assert.equal(renamed.data.sentences[0].id, "total");
  assert.deepEqual(renamed.animations[2].events[0].targets, ["total"]);
});

test("removing a cell removes its arrows and its targets, and an action left with nothing to name goes too", () => {
  const removed = board.removeItem(buildScene(), "cell", "ich");
  assert.deepEqual(removed.data.cells.map((cell) => cell.id), ["A", "bars"]);
  assert.deepEqual(removed.data.arrows, [{from: "A:row 1", to: "A:row 2"}]);
  assert.deepEqual(removed.animations[0].events[0].targets, ["A"]);
  assert.deepEqual(removed.animations[1].events.map((event) => event.action), ["arrow", "go"], "the mark that named only ich is gone");
  assert.deepEqual(removed.animations[1].events[0].targets, ["A:row 1->A:row 2"]);
});

test("removing the cell an arrow ends at removes that arrow too", () => {
  const removed = board.removeItem(buildScene(), "cell", "bars");
  assert.deepEqual(removed.data.arrows, [{from: "A:row 1", to: "A:row 2"}]);
  assert.deepEqual(removed.animations[1].events[0].targets, ["A:row 1->A:row 2"]);
});

test("changing or removing one arrow changes the action that names it", () => {
  const scene = buildScene();
  const replaced = board.replaceArrow(scene, 1, {from: "ich", to: "A"});
  assert.deepEqual(replaced.animations[1].events[0].targets, ["A:row 1->A:row 2", "ich->A"]);
  const removed = board.removeArrow(scene, 0);
  assert.deepEqual(removed.data.arrows, [{from: "ich", to: "bars"}]);
  assert.deepEqual(removed.animations[1].events[0].targets, ["ich->bars"]);
});

test("renaming a part renames it for the cells, the sentences, the heading, the starting part and the camera's moves", () => {
  const renamed = board.renamePart(buildScene(), "plural", "many");
  assert.deepEqual(renamed.data.parts, ["rules", "many"]);
  assert.equal(renamed.data.cells[1].part, "many");
  assert.deepEqual(renamed.data.part_titles, {many: "Plural"});
  assert.deepEqual(renamed.animations[1].events[1].targets, ["many"]);
  const first = board.renamePart(buildScene(), "rules", "start");
  assert.equal(first.data.starts_on, "start");
});

test("removing a part puts what stood on it back on the first part and drops the camera's move to it", () => {
  const removed = board.removePart(buildScene(), "plural");
  assert.deepEqual(removed.data.parts, ["rules"]);
  assert.equal("part" in removed.data.cells[1], false);
  assert.equal("part_titles" in removed.data, false);
  assert.deepEqual(removed.animations[1].events.map((event) => event.action), ["arrow", "mark"]);
  const none = board.removePart(removed, "rules");
  assert.equal("parts" in none.data || "starts_on" in none.data, false, "a board with no parts is one screen again");
});

test("each action of the chalkboard offers only the ids it can name, in groups", () => {
  const data = buildScene().data;
  const idsOf = (action) => board.groupActionTargets(action, data).map((group) => group.idList);
  assert.deepEqual(idsOf("write"), [["A", "ich", "bars"], ["bars:2", "bars:3", "bars:4"], ["sum"]]);
  assert.deepEqual(idsOf("arrow"), [["A:row 1->A:row 2", "ich->bars"]]);
  assert.deepEqual(idsOf("erase"), idsOf("arrow"));
  assert.deepEqual(idsOf("go"), [["rules", "plural"]]);
  assert.deepEqual(idsOf("mark"), [["A", "ich", "bars"], ["sum"]]);
  const point = idsOf("point");
  assert.ok(point[1].includes("A:entry 2 1"), "the laser dot can name one entry of a matrix");
});

test("the actions the chalkboard offers are the contract's, and each has a list of targets", () => {
  assert.deepEqual(Object.keys(CONTRACT.actions).sort(), ["arrow", "erase", "go", "mark", "point", "write"]);
  const data = buildScene().data;
  for (const action of Object.keys(CONTRACT.actions)) {
    assert.ok(board.groupActionTargets(action, data).length > 0, `${action} has ids to pick from`);
  }
});

test("the laser's choice offers no resting dot, and the contract says the dot never rests defect", () => {
  // Defect: the laser's choice offered "Rests on it", the dot standing in the middle of a matrix, which the owner found
  // confusing ("it does not say the whole object is meant"). Fix: the choice is automatic, underlines it or circles it.
  assert.deepEqual(board.LASER_TRACES.map(([value]) => value), ["", "underline", "circle"]);
  assert.equal(board.LASER_TRACES.some(([, label]) => /rests on/i.test(label)), false, "no choice leaves the dot resting");
  assert.match(board.LASER_TRACES[0][1], /^Automatic/, "the empty choice is the board's own pick from the target");
  assert.match(CONTRACT.actions.point.does, /never resting on a point/, "the contract tells the workers the dot never rests");
  assert.match(CONTRACT.actions.point.does, /circle/, "the contract names the circle");
  assert.match(CONTRACT.actions.point.does, /underline/, "the contract names the underline");
});

test("the laser marks by underlining or circling, and clearing it leaves the board to choose from the target", () => {
  const event = {action: "point", targets: ["ich"]};
  assert.deepEqual(board.setLaserTrace(event, "underline"), {action: "point", targets: ["ich"], trace: "underline"});
  assert.deepEqual(board.setLaserTrace({...event, trace: "underline"}, "circle"), {action: "point", targets: ["ich"], trace: "circle"});
  assert.deepEqual(board.setLaserTrace({...event, trace: "circle"}, ""), event, "the empty choice leaves no trace");
  assert.deepEqual(board.setLaserTrace(event, "zigzag"), event, "a way the laser does not have leaves no trace");
  assert.equal("trace" in event, false, "the event handed in is not changed");
  assert.match(CONTRACT.actions.point.does, /`trace`/, "the contract tells the workers about the trace");
  assert.doesNotMatch(CONTRACT.actions.point.does, /`size`/, "the laser's dot has no size to set");
});

test("the form's counters and list limits are the contract's own, a word and a meaning and a sentence each with theirs defect", () => {
  // Defect: the form counted 56 characters for a word and for its meaning (only a sentence may hold 56), so a 34-letter
  // word showed "34/56" in grey while the board refused it; and it offered a ninth cell, a seventh sentence and a ninth
  // arrow, which empty the picture.
  // Fix: every limit is read from the contract's data schema.
  const limits = board.readBoardLimits(CONTRACT.data_schema);
  const {cells, arrows, sentences, parts, part_titles: partTitles} = CONTRACT.data_schema.properties;
  assert.equal(limits.wordChars, cells.items.properties.text.maxLength);
  assert.equal(limits.noteChars, cells.items.properties.note.maxLength);
  assert.equal(limits.sentenceChars, sentences.items.properties.text.maxLength);
  assert.equal(limits.markWordChars, sentences.items.properties.mark_word.maxLength);
  assert.equal(limits.partChars, parts.items.maxLength);
  assert.equal(limits.headingChars, partTitles.additionalProperties.maxLength);
  assert.deepEqual([limits.cellCount, limits.arrowCount, limits.sentenceCount], [cells.maxItems, arrows.maxItems, sentences.maxItems]);
  assert.ok(limits.wordChars < limits.sentenceChars && limits.noteChars < limits.sentenceChars, "a word is shorter than a sentence");
});

test("a formula and a matrix's places are named in plain maths, never in LaTeX or by their stored end defect", () => {
  // Defect: a formula was named by its LaTeX ("Formula: \frac{1}{2}\sqrt{9}\begin{pma…") and an arrow to a matrix row
  // read "Arrow: M:row 1 to M:row 2". Fix: the formula is read as a person writes it, and a place is said in words.
  assert.equal(board.sayFormula("\\frac{1}{2} + \\sqrt{9} = x_{1}"), "1/2 + √9 = x₁");
  assert.equal(board.sayFormula("\\frac{a+b}{2} \\leq \\pi r^{2}"), "(a+b)/2 ≤ π r²");
  // round 21's B9: two matrices both read "(matrix)", so "(matrix), row 1" was listed twice; a matrix is said by its numbers
  assert.equal(board.sayFormula("A = \\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}"), "A = (1 2; 3 4)");
  assert.equal(board.sayFormula("\\begin{bmatrix} a & b \\end{bmatrix} \\begin{bmatrix} 5 \\\\ 6 \\end{bmatrix}"), "(a b) (5; 6)");
  const data = {cells: [{id: "M", math: "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}"}, {id: "c", chart: {kind: "pie_chart", names: ["a", "b"], values: [1, 2]}}],
                arrows: [{from: "M:row 1", to: "M:entry 2 1"}]};
  assert.equal(board.sayBoardItem(data, {kind: "arrow", id: "M:row 1->M:entry 2 1"}), "Arrow: (1 2; 3 4), row 1 to (1 2; 3 4), row 2 column 1");
  assert.equal(board.sayArrowEnd(data, "c:2"), "Pie chart, step 2");
});

test("the maths keys put a piece where the cursor stands and select the letter to replace", () => {
  // Defect: a key added raw text and left "a", "b", "x" to be found and typed over. Fix: its first letter is selected.
  const fraction = formula.FORMULA_PIECE_LIST.find((piece) => piece.label === "Fraction");
  assert.deepEqual(formula.insertFormulaPiece("y = ", 4, 4, fraction), {value: "y = \\frac{a}{b}", selection: [10, 11]});
  const pi = formula.FORMULA_PIECE_LIST.find((piece) => piece.label === "Pi");
  assert.deepEqual(formula.insertFormulaPiece("2r", 0, 0, pi), {value: "\\pi 2r", selection: [4, 4]});
  assert.ok(formula.FORMULA_PIECE_LIST.every((piece) => piece.sign && !piece.sign.includes("\\")), "every key shows its piece, not its LaTeX");
});

test("a card is titled by what the board shows, never by a cell number", () => {
  assert.equal(board.sayCellName({id: "w1", text: "Hallo", stage: 1}), "Word: Hallo");
  assert.equal(board.sayCellName({id: "f", math: "x^{2} + 1 = 5", stage: 1}), "Formula: x² + 1 = 5");
  assert.equal(board.sayCellName({id: "w2", text: "", stage: 1}), "Word (still empty)");
  assert.equal(board.sayCellName({id: "c", chart: {kind: "bar_chart"}, stage: 1}), "Bar chart");
  assert.equal(board.sayCellName({id: "p", chart: {kind: "pie_chart"}, stage: 1}), "Pie chart");
  assert.equal(board.sayCellName({id: "m", math: "a".repeat(60), stage: 1}), `Formula: ${"a".repeat(29)}…`, "a long formula is shortened");
});

test("a piece the board drew names the thing of the scene it belongs to, so a tap on it picks that thing", () => {
  const data = {...buildScene().data, cells: [...buildScene().data.cells, {id: "ich:x", text: "x", stage: 1}]};
  assert.deepEqual(board.findBoardItemOfPiece(data, "cell:ich"), {kind: "cell", id: "ich"});
  assert.deepEqual(board.findBoardItemOfPiece(data, "frame:ich"), {kind: "cell", id: "ich"});
  assert.deepEqual(board.findBoardItemOfPiece(data, "note:ich"), {kind: "cell", id: "ich"});
  assert.deepEqual(board.findBoardItemOfPiece(data, "mark:ich"), {kind: "cell", id: "ich"});
  assert.deepEqual(board.findBoardItemOfPiece(data, "cell:bars:bar 2"), {kind: "cell", id: "bars"}, "a step of a diagram is its cell");
  assert.deepEqual(board.findBoardItemOfPiece(data, "cell:ich:x"), {kind: "cell", id: "ich:x"}, "the longest id that fits wins");
  assert.deepEqual(board.findBoardItemOfPiece(data, "sentence:sum"), {kind: "sentence", id: "sum"});
  assert.deepEqual(board.findBoardItemOfPiece(data, "line:sum"), {kind: "sentence", id: "sum"});
  assert.deepEqual(board.findBoardItemOfPiece(data, "mark:sum"), {kind: "sentence", id: "sum"});
  assert.deepEqual(board.findBoardItemOfPiece(data, "arrow:ich->bars"), {kind: "arrow", id: "ich->bars"});
  assert.deepEqual(board.findBoardItemOfPiece(data, "heading:plural"), {kind: "part", id: "plural"});
  assert.deepEqual(board.findBoardItemOfPiece(data, "title"), {kind: "board", id: "title"});
  assert.deepEqual(board.findBoardItemOfPiece(data, "title-line"), {kind: "board", id: "title"});
  assert.equal(board.findBoardItemOfPiece(data, "cell:gone"), null, "a piece of nothing the scene holds picks nothing");
  assert.equal(board.findBoardItemOfPiece(data, "sentence:subtitle"), null);
});

test("the thing picked on the board is named by what it shows, for the line under the stage", () => {
  const data = {cells: [{id: "ich", text: "ich", stage: 1}], sentences: [{id: "sum", text: "ich + du = wir"}],
                arrows: [{from: "ich", to: "du"}], parts: ["main", "zwei"], part_titles: {zwei: "Plural"}};
  assert.equal(board.sayBoardItem(data, {kind: "cell", id: "ich"}), "Word: ich");
  assert.equal(board.sayBoardItem(data, {kind: "sentence", id: "sum"}), "Sentence: ich + du = wir");
  assert.equal(board.sayBoardItem(data, {kind: "arrow", id: "ich->du"}), "Arrow: ich to du");
  assert.equal(board.sayBoardItem(data, {kind: "part", id: "zwei"}), "Part: Plural");
  assert.equal(board.sayBoardItem(data, {kind: "part", id: "main"}), "Part: main");
  assert.equal(board.sayBoardItem(data, {kind: "board", id: "title"}), "The board's title");
});

test("every piece the board drew for a thing belongs to it, and no other thing's", () => {
  const data = {cells: [{id: "a", text: "a", stage: 1}, {id: "ab", text: "ab", stage: 1}], arrows: [{from: "a", to: "ab"}]};
  const pieceList = ["cell:a", "frame:a", "note:a", "mark:a", "cell:ab", "frame:ab", "arrow:a->ab", "title"];
  assert.deepEqual(board.listPiecesOfItem(data, pieceList, {kind: "cell", id: "a"}), ["cell:a", "frame:a", "note:a", "mark:a"]);
  assert.deepEqual(board.listPiecesOfItem(data, pieceList, {kind: "arrow", id: "a->ab"}), ["arrow:a->ab"]);
});

test("a cell's boxes are named by what it holds and its place among the same kind, never as a cell number defect", () => {
  // Defect: a word's boxes were named "Cell 1 word", "Cell 3 note": a word of the code the person never sees on the board.
  // Fix: they are named "Word 1", "Formula 1", counted among the cells that hold the same kind of thing.
  const cellList = [{id: "a", text: "a"}, {id: "f", math: "x^2"}, {id: "b", text: "b"}, {id: "c", chart: {kind: "bar"}}];
  assert.deepEqual(cellList.map((_, index) => board.sayCellPlace(cellList, index)), ["Word 1", "Formula 1", "Word 2", "Ready-made diagram 1"]);
});

test("a thing picked on the board and then removed or renamed is no longer there", () => {
  const data = {cells: [{id: "a", text: "a"}], sentences: [{id: "s", text: "x"}], arrows: [{from: "a", to: "s"}], parts: ["main"]};
  for (const item of [{kind: "cell", id: "a"}, {kind: "sentence", id: "s"}, {kind: "arrow", id: "a->s"}, {kind: "part", id: "main"}, {kind: "board", id: "title"}]) {
    assert.equal(board.hasBoardItem(data, item), true, item.kind);
  }
  for (const item of [{kind: "cell", id: "b"}, {kind: "sentence", id: "a"}, {kind: "arrow", id: "s->a"}, {kind: "part", id: "zwei"}]) {
    assert.equal(board.hasBoardItem(data, item), false, `${item.kind} ${item.id}`);
  }
});

// Round 4, adding things: the row of add buttons under the board, what each add makes, and the example left on a board.
const LIMITS = board.readBoardLimits(CONTRACT.data_schema || CONTRACT.dataSchema);

test("a new word stands after the things already on the board, so adding it moves none of them defect", () => {
  // Defect: every new word, formula or diagram got order 1, so the board laid out all its things again and an arrow ran
  // through the new word. Fix: a new cell takes the order after the highest one in use, up to the board's last.
  assert.equal(board.buildEmptyCell("text", []).stage, 1);
  assert.equal(board.buildEmptyCell("text", [{id: "a", text: "a", stage: 1}, {id: "b", text: "b", stage: 2}]).stage, 3);
  assert.equal(board.buildEmptyCell("math", [{id: "a", text: "a"}]).stage, 2, "a cell with no order counts as order 1");
  assert.equal(board.buildEmptyCell("chart", [{id: "a", text: "a", stage: board.MAX_STAGE}]).stage, board.MAX_STAGE);
});

test("each add under the board makes its thing, names it for Undo, and gives it back to be picked", () => {
  const data = {cells: [{id: "ich", text: "ich", stage: 1}, {id: "du", text: "du", stage: 1}], sentences: [{id: "sentence", text: "x"}]};
  const word = board.addBoardThing(data, "text", null);
  assert.deepEqual(word.item, {kind: "cell", id: "word"});
  // round 10: a third word joins the row of two, so three words added one after another stand in a row
  assert.deepEqual(word.data.cells[2], {id: "word", text: "", stage: 1});
  const fourth = board.addBoardThing(word.data, "text", null);
  assert.equal(fourth.data.cells[3].stage, 2, "a full row of three starts a new row");
  const beside = board.addBoardThing({cells: [{id: "a", text: "a", stage: 1}, {id: "b", text: "b", stage: 2}]}, "text", {kind: "cell", id: "a"});
  assert.equal(beside.data.cells[2].stage, 1, "a word goes beside the picked word");
  assert.equal(word.undoLabel, "Word added");
  const sentence = board.addBoardThing(data, "sentence", null);
  assert.deepEqual(sentence.item, {kind: "sentence", id: "sentence2"});
  assert.deepEqual(sentence.data.sentences[1], {id: "sentence2", text: ""});
  assert.equal(sentence.undoLabel, "Sentence added");
  assert.equal(board.addBoardThing(data, "chart", null).undoLabel, "Ready-made diagram added");
  assert.deepEqual(data.cells.length, 2, "the data it was given is left as it was");
});

test("a new arrow starts at the picked word, else at the first, and ends at another one", () => {
  const data = {cells: [{id: "ich", text: "ich"}, {id: "du", text: "du"}, {id: "wir", text: "wir"}]};
  const fromPicked = board.addBoardThing(data, "arrow", {kind: "cell", id: "wir"});
  assert.deepEqual(fromPicked.data.arrows, [{from: "wir", to: "ich"}]);
  assert.deepEqual(fromPicked.item, {kind: "arrow", id: "wir->ich"});
  assert.equal(fromPicked.undoLabel, "Arrow added");
  assert.deepEqual(board.addBoardThing(data, "arrow", null).data.arrows, [{from: "ich", to: "du"}]);
  assert.deepEqual(board.addBoardThing(data, "arrow", {kind: "sentence", id: "s"}).data.arrows, [{from: "ich", to: "du"}],
                   "a picked sentence is no end an arrow can take");
});

test("the row under the board offers each kind until the board is full, and an arrow only with two things to join", () => {
  const oneWord = {cells: [{id: "a", text: "a"}]};
  const choiceList = board.listBoardAddChoices(oneWord, LIMITS);
  assert.deepEqual(choiceList.map((choice) => choice.label), ["Word", "Formula", "Sentence", "Ready-made diagram", "Drawn diagram", "Arrow"]);
  const arrow = choiceList.find((choice) => choice.key === "arrow");
  assert.equal(arrow.isBlocked, true);
  assert.equal(arrow.hint, "An arrow joins two things on the board: add a second one first.");
  assert.equal(choiceList.filter((choice) => choice.isBlocked).length, 1, "only the arrow waits for a second thing");
});

test("a full board keeps every add button, the full kinds blocked with why, so the row under the board keeps its size defect", () => {
  // Defect: once the board held its most words, the Word, Formula and diagram buttons vanished, the row got shorter and the board jumped.
  // Fix: a kind the board is full of stays in the row, blocked, and its hint says how many the board holds.
  const full = {cells: Array.from({length: LIMITS.cellCount}, (_, index) => ({id: `w${index}`, text: "w"})),
                sentences: Array.from({length: LIMITS.sentenceCount}, (_, index) => ({id: `s${index}`, text: "s"}))};
  const choiceList = board.listBoardAddChoices(full, LIMITS);
  assert.deepEqual(choiceList.map((choice) => choice.key), board.BOARD_ADD_LIST.map((choice) => choice.key), "every button stays");
  assert.deepEqual(choiceList.filter((choice) => choice.isBlocked).map((choice) => choice.key), ["text", "math", "sentence", "chart", "plot"]);
  assert.equal(choiceList[0].hint, `The board holds ${LIMITS.cellCount} words, formulas and diagrams: remove one first.`);
  assert.equal(choiceList.find((choice) => choice.key === "arrow").isBlocked, false, "the arrow still fits");
});

test("the first part added makes two parts, named by their place on the board defect", () => {
  // Defect: new parts were named "part" and "part2", words of the code the person then read in every menu.
  // Fix: they are "Part 1", "Part 2", and a name already taken is skipped.
  assert.deepEqual(board.addPart([]), ["Part 1", "Part 2"]);
  assert.deepEqual(board.addPart(["Part 1", "Part 2"]), ["Part 1", "Part 2", "Part 3"]);
  assert.deepEqual(board.addPart(["rules", "Part 3"]), ["rules", "Part 3", "Part 4"]);
});

test("a thing added on a board whose animation has no action yet is written by that animation defect", () => {
  // Defect: after "Remove the example" the animations named nothing, so a word added under the board was never drawn and
  // the board kept showing the old example.
  // Fix: the first animation with no action gets a "write" of the new thing; an animation that has one is left alone.
  const animationList = [{words: "a", events: [{action: "write", targets: ["x"]}]}, {words: "b", events: []}, {words: "c"}];
  const written = board.writeAddedThing(animationList, {kind: "cell", id: "word"});
  assert.deepEqual(written[1].events, [{action: "write", targets: ["word"]}]);
  assert.equal(written[0], animationList[0], "an animation with an action is left as it was");
  assert.equal(written[2], animationList[2], "only the first empty animation writes it");
  // Defect (round 10): with every animation busy, the fourth thing added stood on the board before the first word. Fix: a
  // new animation at the end writes it.
  const busy = [{words: "a", events: [{action: "write", targets: ["x"]}]}];
  const grown = board.writeAddedThing(busy, {kind: "sentence", id: "s"});
  assert.equal(grown.length, 2);
  assert.equal(grown[0], busy[0]);
  assert.deepEqual(grown[1], {words: "", mood: "calm", events: [{action: "write", targets: ["s"]}]});
});

test("a ready-made diagram added on the board is written with all its steps, so no label stands there first defect", () => {
  // Defect (round 21's B1): a new pie was written as `chart` alone, so its steps `chart:2` to `chart:4` (the names, the
  // shares and the spokes) were named by no action and stood on the board from the first frame, before the pie itself.
  // Fix: the animation that writes the diagram writes its later steps with it.
  const written = board.writeAddedThing([{words: "a", events: []}], {kind: "cell", id: "chart"}, ["chart:2", "chart:3", "chart:4"]);
  assert.deepEqual(written[0].events, [{action: "write", targets: ["chart", "chart:2", "chart:3", "chart:4"]}]);
  const grown = board.writeAddedThing([{words: "a", events: [{action: "write", targets: ["x"]}]}], {kind: "cell", id: "chart"}, ["chart:2"]);
  assert.deepEqual(grown[1].events, [{action: "write", targets: ["chart", "chart:2"]}]);
});

test("a new arrow is drawn by an arrow action once both its ends are written, never from the first frame defect", () => {
  // Defect: an arrow added under the board or with the round handle got no action, so it stood on the board from the
  // first frame, drawn to things written only later. Fix: the animation that writes the later of its two ends draws it.
  const animationList = [{words: "a", events: [{action: "write", targets: ["hallo"]}]},
                         {words: "b", events: [{action: "write", targets: ["M"]}]}, {words: "c", events: []}];
  const drawn = board.writeAddedThing(animationList, {kind: "arrow", id: "hallo->M:row 1"});
  assert.deepEqual(drawn[1].events, [{action: "write", targets: ["M"]}, {action: "arrow", targets: ["hallo->M:row 1"]}],
                   "the end in a matrix of M counts as written with M");
  assert.equal(drawn[0], animationList[0]);
  assert.equal(drawn[2], animationList[2]);
  const second = board.writeAddedThing(drawn, {kind: "arrow", id: "M->hallo"});
  assert.deepEqual(second[1].events[1].targets, ["hallo->M:row 1", "M->hallo"], "an arrow action there already draws it too");
  const fromStart = board.writeAddedThing([{words: "a", events: []}], {kind: "arrow", id: "x->y"});
  assert.deepEqual(fromStart[0].events, [{action: "arrow", targets: ["x->y"]}], "ends on the board from the start: the first animation draws it");
  assert.deepEqual(board.writeAddedThing([], {kind: "arrow", id: "x->y"}), []);
});

test("the animation that first writes a thing is found, a diagram's later step counting as the diagram", () => {
  const animationList = [{events: [{action: "point", targets: ["w"]}]}, {events: [{action: "write", targets: ["c:2", "w"]}]}];
  assert.equal(board.findWritingAnimation(animationList, "w"), 1, "a point is no write");
  assert.equal(board.findWritingAnimation(animationList, "c"), 1);
  assert.equal(board.findWritingAnimation(animationList, "none"), -1, "on the board from the start");
});

test("a chip of a write moves the thing into this animation, and an action left with no target goes defect", () => {
  // Defect: pressing a word's chip in animation 2 kept it written by animation 1 as well (the board draws it the first
  // time only, so nothing moved). Fix: a chip of a write takes the thing out of every other write, and another write
  // left with nothing by it is removed.
  const animationList = [{events: [{action: "write", targets: ["a", "b"]}]}, {events: [{action: "write", targets: ["c"]}, {action: "mark", targets: ["c"]}]}];
  const moved = board.setChalkTargets(animationList, 1, 0, ["c", "a"]);
  assert.deepEqual(moved[0].events, [{action: "write", targets: ["b"]}]);
  assert.deepEqual(moved[1].events[0].targets, ["c", "a"]);
  const emptied = board.setChalkTargets(moved, 1, 0, ["c", "a", "b"]);
  assert.deepEqual(emptied[0].events, [], "the write left with nothing goes");
  const pointed = board.setChalkTargets([{events: [{action: "point", targets: ["a"]}]}, {events: [{action: "point", targets: []}]}], 1, 0, ["a"]);
  assert.deepEqual(pointed[0].events[0].targets, ["a"], "only a write moves: pointing at a thing twice is two points");
});

test("taking the only chip off an action keeps the action, so another thing can be chosen for it defect", () => {
  // Defect: a new "Points at" action starts on the first word; taking that chip off to choose a formula's place removed
  // the whole action, so the person could never point at anything but the first word. Fix: the action being set stays
  // with no target until the next chip, and only other writes emptied by a move go.
  const animationList = [{events: [{action: "write", targets: ["c"]}, {action: "point", targets: ["c"]}]}];
  const emptied = board.setChalkTargets(animationList, 0, 1, []);
  assert.deepEqual(emptied[0].events, [{action: "write", targets: ["c"]}, {action: "point", targets: []}]);
  const chosen = board.setChalkTargets(emptied, 0, 1, ["M:entry 1 2"]);
  assert.deepEqual(chosen[0].events[1], {action: "point", targets: ["M:entry 1 2"]});
});

test("a picked word steps one order earlier or later on the board, kept from 1 to the contract's highest", () => {
  const cellList = [{id: "a", text: "a", stage: 1}, {id: "b", text: "b"}, {id: "c", text: "c", stage: board.MAX_STAGE}];
  assert.equal(board.shiftCellOrder(cellList, "a", 1)[0].stage, 2);
  assert.equal(board.shiftCellOrder(cellList, "a", -1)[0].stage, 1, "order 1 is the first");
  assert.equal(board.shiftCellOrder(cellList, "b", 1)[1].stage, 2, "a word with no order stands in order 1");
  assert.equal(board.shiftCellOrder(cellList, "c", 1)[2].stage, board.MAX_STAGE, "the last order is the contract's highest");
  assert.equal(board.shiftCellOrder(cellList, "a", 1)[1], cellList[1], "the other words are left as they were");
});

test("an arrow's ends and an action's chips are named by what the thing shows, never only by its id", () => {
  const data = {cells: [{id: "word", text: "Haus"}, {id: "M", math: "\\begin{pmatrix} 1 \\\\ 2 \\end{pmatrix}"}, {id: "chart", chart: {kind: "bar_chart"}}],
                sentences: [{id: "sum", text: "ich + du = wir"}], arrows: [{from: "word", to: "M"}], parts: ["Part 1", "Part 2"]};
  const ends = board.listArrowEndChoices(data);
  assert.deepEqual(ends.thingList[0], {value: "word", label: "Word: Haus"});
  assert.equal(ends.thingList[2].label, "Bar chart");
  assert.ok(ends.placeIdList.includes("M:row 1"), "the places in a formula's matrix stay offered");
  const choiceById = new Map(board.listBoardTargetChoices(data).map((choice) => [choice.id, choice]));
  assert.equal(choiceById.get("word").label, "Word: Haus");
  assert.equal(choiceById.get("word").title, "word");
  assert.equal(choiceById.get("sum").label, "Sentence: ich + du = wir");
  assert.equal(choiceById.get("word->M").label.startsWith("Arrow: Haus to"), true);
  assert.equal(choiceById.get("Part 2").label, "Part: Part 2");
});

test("the words of a picked word, formula or sentence can be written from under the board, and a diagram's cannot", () => {
  const data = {cells: [{id: "w", text: "Haus"}, {id: "f", math: "x"}, {id: "c", chart: {kind: "bar_chart"}}], sentences: [{id: "s", text: "Hi"}]};
  assert.equal(board.readBoardItemText(data, {kind: "cell", id: "w"}), "Haus");
  assert.equal(board.readBoardItemText(data, {kind: "cell", id: "f"}), "x");
  assert.equal(board.readBoardItemText(data, {kind: "sentence", id: "s"}), "Hi");
  assert.equal(board.readBoardItemText(data, {kind: "cell", id: "c"}), null);
  assert.equal(board.readBoardItemText(data, {kind: "arrow", id: "w->f"}), null);
  assert.equal(board.setBoardItemText(data, {kind: "cell", id: "f"}, "x^2").cells[1].math, "x^2");
  assert.equal(board.setBoardItemText(data, {kind: "sentence", id: "s"}, "Hallo").sentences[0].text, "Hallo");
  assert.equal(data.cells[1].math, "x", "the data it was given is left as it was");
});

test("a board still holding an example word after one add still shows the example defect", () => {
  // Defect: one added word made the board count as the person's own, so the "Example" note went away while "ich, du,
  // wir" still stood on it. Fix: the example's things left unchanged are counted, and one button removes them.
  const exampleData = CONTRACT.example.data;
  const data = {...structuredClone(exampleData), cells: [...structuredClone(exampleData.cells), {id: "word", text: "Haus", stage: 3}]};
  data.cells[0] = {...data.cells[0], text: "ich bin"};                 // a word the person changed is theirs
  const leftList = board.listExampleThingsLeft(data, exampleData);
  assert.deepEqual(leftList, [{kind: "cell", id: "du"}, {kind: "cell", id: "wir"}, {kind: "arrow", id: "ich->wir"}, {kind: "arrow", id: "du->wir"},
                              {kind: "sentence", id: "sum"}]);
  const scene = {id: "s", template: "chalkboard", data, animations: [{words: "", events: [{action: "write", targets: ["wir", "word"]}]}]};
  const cleared = board.removeExampleThings(scene, exampleData);
  assert.deepEqual(cleared.data.cells.map((cell) => cell.id), ["ich", "word"]);
  assert.deepEqual(cleared.data.arrows || [], []);
  assert.deepEqual(cleared.data.sentences || [], []);
  assert.deepEqual(cleared.animations[0].events[0].targets, ["word"], "an action naming a removed example thing no longer names it");
  assert.deepEqual(board.listExampleThingsLeft({cells: [{id: "word", text: "Haus"}]}, exampleData), []);
});

test("a board emptied of its example is one the stage shows as empty, not as a faded example defect", () => {
  // Defect: after "Remove the example" the stage kept the old example faded under "Words and diagrams needs at least 1
  // items". Fix: a board with no word, formula or diagram cannot be drawn, and the stage shows an empty board instead.
  const exampleData = CONTRACT.example.data;
  const scene = {id: "s", template: "chalkboard", data: structuredClone(exampleData), animations: []};
  assert.equal(board.canDrawBoard(scene.data), true);
  const cleared = board.removeExampleThings(scene, exampleData);
  assert.equal(board.canDrawBoard(cleared.data), false, "the emptied example board");
  assert.equal(board.canDrawBoard({sentences: [{id: "s", text: "Hallo"}]}), false, "a sentence alone is no word, formula or diagram");
  assert.equal(board.canDrawBoard({}), false);
});

test("an arrow drawn from one word to another joins the two the person chose defect", () => {
  // Defect: the only way to an arrow was the Arrow button, which joined the picked word to the first other word of the
  // list ("wir to ich" when "ich to wir" was wanted). Fix: a drag from one word to another joins exactly those two.
  const limits = {cellCount: 8, sentenceCount: 4, arrowCount: 3};
  const data = {cells: [{id: "ich", text: "ich"}, {id: "du", text: "du"}, {id: "wir", text: "wir"}], arrows: [{from: "du", to: "wir"}]};
  const joined = board.joinCells(data, "ich", "wir", limits);
  assert.deepEqual(joined.data.arrows, [{from: "du", to: "wir"}, {from: "ich", to: "wir"}]);
  assert.deepEqual(joined.item, {kind: "arrow", id: "ich->wir"});
  assert.equal(joined.undoLabel, "Arrow added");
  assert.equal(data.arrows.length, 1, "the data it was given is left as it was");
  assert.equal(board.joinCells(data, "ich", "ich", limits).problem, "An arrow joins two different things: let go on another one.");
  assert.equal(board.joinCells(data, "du", "wir", limits).problem, "An arrow from du to wir is already on the board.");
  assert.equal(board.joinCells({...data, arrows: [1, 2, 3]}, "ich", "du", limits).problem, "The board holds 3 arrows: remove one first.");
});

test("a line drawn on the board with a finger is kept as a chalk drawing, thinned and named defect", () => {
  // Defect: nothing on the board could be drawn by hand: a free line had no place in the scene. Fix: a drag with the Line
  // or Pen tool keeps a drawing, its points fractions of the frame; a long pen stroke is thinned to at most 40 points.
  const data = {cells: [{id: "ich", text: "ich"}]};
  const stroke = Array.from({length: 200}, (_, index) => [index / 200, 0.5 + 0.1 * Math.sin(index / 10)]);
  const thinned = board.thinPoints(stroke, 40);
  assert.ok(thinned.length <= 40 && thinned.length >= 2, `at most 40 points: ${thinned.length}`);
  assert.deepEqual(thinned[0], stroke[0], "the first point stays");
  assert.deepEqual(thinned[thinned.length - 1], stroke[stroke.length - 1], "the last point stays");
  const pen = board.addDrawing(data, stroke, {isLine: false, partName: undefined}, {drawingCount: 12});
  assert.equal(pen.data.drawings.length, 1);
  assert.equal(pen.data.drawings[0].id, "drawing");
  assert.ok(pen.data.drawings[0].points.length <= 40);
  assert.ok(pen.data.drawings[0].points.every(([x, y]) => x === Math.round(x * 1000) / 1000 && y === Math.round(y * 1000) / 1000), "three decimals");
  assert.deepEqual(pen.item, {kind: "drawing", id: "drawing"});
  assert.equal(pen.undoLabel, "Drawing added");
  const line = board.addDrawing(pen.data, stroke, {isLine: true, partName: "B"}, {drawingCount: 12});
  assert.deepEqual(line.data.drawings[1], {id: "drawing2", points: [[0, 0.5], [0.995, Math.round((0.5 + 0.1 * Math.sin(19.9)) * 1000) / 1000]], part: "B"});
  assert.equal(line.undoLabel, "Line drawn");
  assert.equal(board.addDrawing(data, [[0.5, 0.5], [0.5, 0.5]], {isLine: false}, {drawingCount: 12}).problem,
               "Drag across the board to draw: the line was too short.");
  assert.equal(board.addDrawing({drawings: [1, 2]}, stroke, {isLine: false}, {drawingCount: 2}).problem,
               "The board holds 2 drawings: remove one first.");
  assert.deepEqual(board.findBoardItemOfPiece(line.data, "drawing:drawing2"), {kind: "drawing", id: "drawing2"});
  assert.equal(board.sayBoardItem(line.data, {kind: "drawing", id: "drawing2"}), "Line 2");
  assert.equal(board.sayBoardItem(line.data, {kind: "drawing", id: "drawing"}), "Drawing 1");
  assert.equal(board.hasBoardItem(line.data, {kind: "drawing", id: "drawing"}), true);
  const scene = {id: "s", template: "chalkboard", data: line.data, animations: [{words: "", events: [{action: "write", targets: ["ich", "drawing"]}]}]};
  const without = board.removeBoardItem(scene, {kind: "drawing", id: "drawing"});
  assert.deepEqual(without.data.drawings.map((drawing) => drawing.id), ["drawing2"]);
  assert.deepEqual(without.animations[0].events[0].targets, ["ich"], "the action writing it no longer names it");
  assert.equal(board.canRemoveBoardItem({kind: "drawing"}), true);
  const parted = {cells: [{id: "a", text: "a", part: "B"}, {id: "b", text: "b"}], arrows: [{from: "a", to: "b"}], drawings: line.data.drawings};
  assert.equal(board.findBoardItemPart(parted, {kind: "cell", id: "a"}), "B");
  assert.equal(board.findBoardItemPart(parted, {kind: "cell", id: "b"}), undefined);
  assert.equal(board.findBoardItemPart(parted, {kind: "arrow", id: "a->b"}), "B", "an arrow stands where it starts");
  assert.equal(board.findBoardItemPart(parted, {kind: "drawing", id: "drawing2"}), "B");
  assert.equal(board.findBoardItemPart(parted, {kind: "part", id: "B"}), "B");
  assert.deepEqual(board.listBoardTargetChoices(line.data).map((choice) => choice.label).slice(-2), ["Drawing 1", "Line 2"]);
});

test("a new point, line or bar of a drawn diagram starts next to the last one, not on top of it at (1, 1) defect", () => {
  // Defect: every new point of a drawn diagram started at (1, 1), so the second one hid under the first. Fix: it starts
  // one unit to the right of the last one, and a point named by a letter takes the next letter.
  const points = board.PLOT_PIECE_LIST.find((piece) => piece.key === "points");
  assert.deepEqual(board.startPieceNear(points, [{at: [2, 3], name: "A"}]), {at: [3, 3], name: "B"});
  assert.deepEqual(board.startPieceNear(points, []), {at: [1, 1], name: "A"}, "the first one starts where it always did");
  const lines = board.PLOT_PIECE_LIST.find((piece) => piece.key === "lines");
  assert.deepEqual(board.startPieceNear(lines, [{through: [[4, 1], [6, 2]]}]), {through: [[5, 1], [8, 3]]});
  const bars = board.PLOT_PIECE_LIST.find((piece) => piece.key === "bars");
  assert.deepEqual(board.startPieceNear(bars, [{at: 3, height: 5}]), {at: 4, height: 2});
  const arcs = board.PLOT_PIECE_LIST.find((piece) => piece.key === "arcs");
  assert.deepEqual(board.startPieceNear(arcs, [{centre: [2, 2], radius: 1, from: 0, to: 90}]), {centre: [3, 2], radius: 1, from: 0, to: 90},
                   "an arc's angles stay angles");
});

test("underline it puts a chalk line under the picked word or sentence, and a second press takes it away defect", () => {
  // Defect: a word had no underline at all, and a sentence's line was a colour menu deep in its card. Fix: one button on
  // the Picked card underlines the picked word or sentence in yellow chalk, or takes the line away.
  const data = {cells: [{id: "ich", text: "ich"}], sentences: [{id: "s", text: "Hallo", underline: "pink"}]};
  const lined = board.toggleUnderline(data, {kind: "cell", id: "ich"});
  assert.equal(lined.cells[0].underline, "yellow");
  assert.equal(board.isUnderlined(lined, {kind: "cell", id: "ich"}), true);
  assert.equal("underline" in board.toggleUnderline(lined, {kind: "cell", id: "ich"}).cells[0], false);
  assert.equal(board.isUnderlined(data, {kind: "sentence", id: "s"}), true);
  assert.equal("underline" in board.toggleUnderline(data, {kind: "sentence", id: "s"}).sentences[0], false, "the sentence's own line goes");
  assert.equal(data.cells[0].underline, undefined, "the board it was given is left as it was");
});

test("ring it when the voice says it adds the ring to the animation shown, once defect", () => {
  // Defect: a word's ring was a colour in one panel and a `mark` action in another, and nothing on the picked word
  // drew it. Fix: one button on the Picked card adds the ring to the animation shown on the stage, or takes it away.
  const animationList = [{words: "a", events: [{action: "write", targets: ["ich"]}]}, {words: "b", events: []}];
  const ringed = board.toggleRingAt(animationList, 1, "ich");
  assert.deepEqual(ringed[1].events, [{action: "mark", targets: ["ich"]}]);
  assert.equal(board.isRingedAt(ringed, 1, "ich"), true);
  assert.equal(board.isRingedAt(ringed, 0, "ich"), false);
  const twice = board.toggleRingAt(board.toggleRingAt(ringed, 1, "du"), 1, "du");
  assert.deepEqual(twice[1].events, [{action: "mark", targets: ["ich"]}], "a second press takes the ring away");
  const both = board.toggleRingAt(ringed, 1, "du");
  assert.deepEqual(both[1].events, [{action: "mark", targets: ["ich", "du"]}], "one mark action rings both");
  assert.deepEqual(board.toggleRingAt(both, 1, "ich")[1].events, [{action: "mark", targets: ["du"]}]);
  assert.deepEqual(animationList[1].events, [], "the animations it was given are left as they were");
});

test("point at it adds the picked thing to the animation's laser action, once, and takes it away again defect", () => {
  // Defect: the laser could be set only in the long list of actions under the form (add an action, choose "Points at", tick
  // the thing among every chip), while the ring had a button on the Picked card. Fix: `toggleLaserAt` adds the thing to the
  // `point` action of the animation shown, or a new `point` action, and a second press takes it away again.
  const animationList = [{words: "a", events: [{action: "write", targets: ["pie"]}]}, {words: "b", events: [{action: "write", targets: ["ich"]}]}];
  const pointed = board.toggleLaserAt(animationList, 1, "pie");
  assert.deepEqual(pointed[1].events, [{action: "write", targets: ["ich"]}, {action: "point", targets: ["pie"]}]);
  assert.deepEqual(pointed[0], animationList[0], "the other animations stay as they were");
  const both = board.toggleLaserAt(pointed, 1, "ich");
  assert.deepEqual(both[1].events[1], {action: "point", targets: ["pie", "ich"]}, "one point action names both, in the order they were added");
  assert.deepEqual(board.toggleLaserAt(both, 1, "pie")[1].events[1], {action: "point", targets: ["ich"]}, "a second press takes only that thing away");
  assert.deepEqual(board.toggleLaserAt(pointed, 1, "pie")[1].events, [{action: "write", targets: ["ich"]}], "a point action left with no target goes");
  const traced = [{events: [{action: "point", targets: ["pie"], trace: "circle"}]}];
  assert.deepEqual(board.toggleLaserAt(traced, 0, "ich")[0].events, [{action: "point", targets: ["pie", "ich"], trace: "circle"}], "the laser's own setting stays");
  assert.deepEqual(board.toggleLaserAt(animationList, 7, "pie"), animationList, "an animation that is not there changes nothing");
  assert.deepEqual(animationList[1].events, [{action: "write", targets: ["ich"]}], "the animations it was given are left as they were");
});

test("a thing picked on the board is removed with its arrows and the actions naming it defect", () => {
  // Defect: a phone had no way to remove a picked thing from the board, and a desktop only through its card.
  const scene = {id: "s", template: "chalkboard",
                 data: {cells: [{id: "ich", text: "ich"}, {id: "du", text: "du"}], arrows: [{from: "ich", to: "du"}], sentences: [{id: "s1", text: "Hi"}]},
                 animations: [{words: "", events: [{action: "write", targets: ["ich", "du"]}, {action: "arrow", targets: ["ich->du"]}]}]};
  const noWord = board.removeBoardItem(scene, {kind: "cell", id: "ich"});
  assert.deepEqual(noWord.data.cells.map((cell) => cell.id), ["du"]);
  assert.deepEqual(noWord.data.arrows, []);
  assert.deepEqual(noWord.animations[0].events.map((event) => event.targets), [["du"]], "the arrow's action, left with no target, goes");
  const noArrow = board.removeBoardItem(scene, {kind: "arrow", id: "ich->du"});
  assert.deepEqual(noArrow.data.arrows, []);
  assert.equal(noArrow.data.cells.length, 2);
  assert.deepEqual(board.removeBoardItem(scene, {kind: "sentence", id: "s1"}).data.sentences, []);
  assert.equal(board.removeBoardItem(scene, {kind: "part", id: "A"}), scene, "a part's heading is not removed from the board");
  assert.equal(board.canRemoveBoardItem({kind: "cell"}) && board.canRemoveBoardItem({kind: "arrow"}) && !board.canRemoveBoardItem({kind: "board"}), true);
});

test("the Picked card's written-in choice moves a thing to one animation or to the first frame defect", () => {
  // Defect: nothing on the Picked card said when the picked word appears, and moving it meant finding its chip in another
  // animation's action. Fix: "Written in" names the animation and a choice moves the word there.
  const animationList = [{events: [{action: "write", targets: ["a", "b"]}]}, {events: [{action: "mark", targets: ["a"]}]}];
  assert.equal(board.findAppearingAnimation(animationList, "b", "write"), 0);
  const later = board.moveWritingTo(animationList, "b", 1);
  assert.deepEqual(later[0].events[0].targets, ["a"]);
  assert.deepEqual(later[1].events, [{action: "mark", targets: ["a"]}, {action: "write", targets: ["b"]}]);
  const atStart = board.moveWritingTo(later, "a", -1);
  assert.deepEqual(atStart[0].events, [], "the emptied write goes: a stands on the board from the first frame");
  assert.equal(board.findAppearingAnimation(atStart, "a", "write"), -1);
  const drawn = board.moveWritingTo([{events: [{action: "arrow", targets: ["a->b"]}]}, {events: []}], "a->b", 1, "arrow");
  assert.deepEqual(drawn.map((animation) => animation.events), [[], [{action: "arrow", targets: ["a->b"]}]]);
});

test("a thing of another part names its part and the animation whose camera shows it defect", () => {
  // Defect: a word picked while it stood in another part of the board got a box out on the dark stage, and nothing said
  // where it was. Fix: the page names its part and offers the animation that shows it.
  const scene = {data: {parts: ["rules", "plural"], part_titles: {plural: "Plural"}, cells: [{id: "a"}, {id: "b", part: "plural"}]},
                 animations: [{events: [{action: "write", targets: ["a"]}]}, {events: [{action: "go", targets: ["plural"]}]}]};
  assert.deepEqual(board.findPartOfItem(scene, {kind: "cell", id: "b"}), {part: "plural", title: "Plural", index: 1}, "shown by the go");
  assert.deepEqual(board.findPartOfItem(scene, {kind: "cell", id: "a"}), {part: "rules", title: "rules", index: 0}, "shown where it is written");
  assert.equal(board.findPartOfItem({data: {cells: [{id: "a"}]}, animations: []}, {kind: "cell", id: "a"}), null, "a board of one part");
});

test("the when-it-appears list moves a thing one place, across animations at the ends defect", () => {
  // Defect: the order things are written in was spread over the action chips of every animation, with no way to step a
  // thing earlier or later. Fix: one list in the writing order, and a step past the end goes into the next animation.
  const animationList = [{events: [{action: "write", targets: ["a", "b"]}, {action: "arrow", targets: ["a->b"]}]}, {events: [{action: "write", targets: ["c"]}]}];
  assert.deepEqual(board.listAppearances(animationList).map((entry) => entry.list.map((each) => each.target)), [["a", "b", "a->b"], ["c"]]);
  assert.deepEqual(board.moveAppearance(animationList, 0, "write", "b", -1)[0].events[0].targets, ["b", "a"]);
  const crossed = board.moveAppearance(animationList, 0, "write", "b", 1);
  assert.deepEqual(crossed[0].events[0].targets, ["a"]);
  assert.deepEqual(crossed[1].events[0].targets, ["b", "c"], "b is written first in animation 2");
  const back = board.moveAppearance(crossed, 1, "write", "b", -1);
  assert.deepEqual(back[0].events[0].targets, ["a", "b"], "and back at the end of animation 1");
  assert.equal(board.moveAppearance(animationList, 0, "write", "a", -1), animationList, "the very first stays");
  const emptied = board.moveAppearance(animationList, 1, "write", "c", -1);
  assert.deepEqual(emptied[1].events, [], "an action left with no target goes");
});

test("the animation that brings a new thing in is found, so the stage can show it while it is written defect", () => {
  // Defect: a formula added while the stage stood on animation 1 was a dashed empty box until the person found animation
  // 2 on the timeline. Fix: the add moves the stage to the animation that writes it (an arrow: the one that draws it).
  const animationList = [{events: [{action: "write", targets: ["a"]}]}, {events: []}];
  const written = board.writeAddedThing(animationList, {kind: "cell", id: "f"});
  assert.equal(board.findShowingAnimation(written, {kind: "cell", id: "f"}), 1);
  const arrowed = [{events: [{action: "write", targets: ["a", "b"]}]}, {events: [{action: "arrow", targets: ["a->b"]}]}];
  assert.equal(board.findShowingAnimation(arrowed, {kind: "arrow", id: "a->b"}), 1);
  assert.equal(board.findShowingAnimation(animationList, {kind: "cell", id: "none"}), -1);
});

test("a tap on a picked drawn diagram's axes adds a point there, and its axes stay put defect", () => {
  // Defect: a drawn diagram's points could only be typed as numbers in the Details tab. Fix: a tap inside its axes adds a
  // point at the tapped numbers, rounded to a half; the first one writes the drawn ranges so the axes do not move.
  const data = {cells: [{id: "plot", stage: 1, plot: {axes: "2d"}}, {id: "w", stage: 1, text: "w"}]};
  const axes = {x: [-1, 6], y: [0, 4]};
  const once = board.addPlotPoint(data, "plot", 2.3, 1.8, axes, 40);
  assert.deepEqual(once.cells[0].plot, {axes: "2d", x: [-1, 6], y: [0, 4], points: [{at: [2.5, 2]}]});
  const twice = board.addPlotPoint(once, "plot", 4.1, 3.2, {x: [0, 9], y: [0, 9]}, 40);
  assert.deepEqual(twice.cells[0].plot.x, [-1, 6], "the ranges written first stay");
  assert.equal(twice.cells[0].plot.points.length, 2);
  assert.equal(board.addPlotPoint(twice, "plot", 1, 1, axes, 2), twice, "a full diagram is left as it is");
  assert.equal(once.cells[1], data.cells[1]);
});

test("a drawn line is moved whole and stops at the frame's edge defect", () => {
  // Defect: a drawn line could be picked but not moved, and the line under the board gave a heading's reason. Fix: a drag
  // shifts every point of the drawing the same way, kept inside the frame.
  const data = {drawings: [{id: "d", points: [[0.1, 0.2], [0.3, 0.4]]}, {id: "e", points: [[0.5, 0.5], [0.6, 0.6]]}]};
  assert.deepEqual(board.moveDrawing(data, "d", 0.1, -0.1).drawings[0].points, [[0.2, 0.1], [0.4, 0.3]]);
  assert.deepEqual(board.moveDrawing(data, "d", -0.5, 0).drawings[0].points, [[0, 0.2], [0.2, 0.4]], "stops at the left edge, shape kept");
  assert.equal(board.moveDrawing(data, "d", 0.1, 0).drawings[1], data.drawings[1], "another drawing stays");
});

test("the chalk of a picked word, sentence, drawing or arrow is read and changed under a phone's board", () => {
  const data = {cells: [{id: "w", text: "Haus", colour: "pink"}], sentences: [{id: "s", text: "Ja"}],
                drawings: [{id: "d", points: [[0.1, 0.1], [0.2, 0.2]]}], arrows: [{from: "w", to: "s"}], parts: ["Part 1"]};
  assert.equal(board.readItemChalk(data, {kind: "cell", id: "w"}), "pink");
  assert.equal(board.readItemChalk(data, {kind: "sentence", id: "s"}), "", "no chalk of its own reads as the board's white");
  assert.equal(board.readItemChalk(data, {kind: "part", id: "Part 1"}), undefined, "a part has no chalk");
  const arrowId = board.findArrowId(data.arrows[0]);
  const changed = board.setItemChalk(board.setItemChalk(data, {kind: "arrow", id: arrowId}, "blue"), {kind: "drawing", id: "d"}, "green");
  assert.equal(changed.arrows[0].colour, "blue");
  assert.equal(changed.drawings[0].colour, "green");
  assert.deepEqual(board.setItemChalk(data, {kind: "cell", id: "w"}, "").cells[0], {id: "w", text: "Haus"}, "white takes the key away");
  assert.equal(board.setItemChalk(data, {kind: "part", id: "Part 1"}, "blue"), data, "a part is left as it was");
});

test("a word goes on down past row 4, up to as many rows as a board holds things defect", () => {
  // Defect (round 21's open item "rows stop at 4"): a board holds 8 things, but "Move down a row" stopped at row 4, so a
  // person who wanted each word on its own row could not have more than 4. Fix: the rows go up to the most things a board
  // holds, in the contract and in the page alike.
  const stage = CONTRACT.data_schema.properties.cells.items.properties.stage;
  assert.equal(stage.maximum, CONTRACT.data_schema.properties.cells.maxItems, "one row for each thing the board holds");
  assert.equal(board.MAX_STAGE, stage.maximum, "the page offers the rows the contract allows");
  assert.equal(board.shiftCellOrder([{id: "w", text: "Wort", stage: 4}], "w", 1)[0].stage, 5);
});

test("a line drawn under a sentence is written right after it in the sentence's animation defect", () => {
  // Defect (round 21's B14): a line drawn under the sentence of animation 2 got a new animation 3 of its own, with two
  // silent seconds, while the teacher wanted it under the sentence as it is written. Fix: a drawing that starts, ends or
  // runs within reach of a written thing is written right after that thing, in its animation.
  const animationList = [{words: "a", events: [{action: "write", targets: ["w"]}]},
                         {words: "b", events: [{action: "write", targets: ["s", "x"]}, {action: "mark", targets: ["s"]}]}];
  const written = board.writeAddedDrawing(animationList, {kind: "drawing", id: "d"}, "s");
  assert.equal(written.length, 2, "no new animation");
  assert.deepEqual(written[1].events[0].targets, ["s", "d", "x"]);
  assert.equal(written[0], animationList[0], "the other animation stays");
  // near nothing, or near a thing no animation writes: its own new animation, as before
  assert.equal(board.writeAddedDrawing(animationList, {kind: "drawing", id: "d"}, null).length, 3);
  assert.equal(board.writeAddedDrawing(animationList, {kind: "drawing", id: "d"}, "free").length, 3);
});
