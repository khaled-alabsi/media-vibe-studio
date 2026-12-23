// The results table and the heat map changed from the picture: a new cell is empty, a cell is lit and a row is flagged from the bar, and the notes name
// a column by its words and say the way it moved.
// Run: node --test studio/tests/table_and_grid.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {listPickedChoices, sayPickedName, sayTyped, writePickedChoice} from "../web/src/field_pick.js";
import {chooseTypingBox, sayNotNumber} from "../web/src/picture_typing.js";
import {followAddedPlace, followPlaces} from "../web/src/schema_rules.js";
import {listThingActions, toggleThingAction} from "../web/src/thing_actions.js";
import {sayItemMoved, sayPlainItem} from "../web/src/undo_words.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const grid = readEntry("heat_map");
const table = readEntry("results_table");
const makeScene = (entry, data, ...eventLists) => ({id: "scene-1", title: "T", template: entry.name, data, animations: eventLists.map((events) => ({words: "said", events}))});
const GRID_DATA = {rows: ["North", "South"], columns: ["Jan", "Jul"], values: [[2, 18], [9, 27]]};

test("a new row or column of a heat map is empty until its numbers are typed defect", () => {
  // Defect: Add filled the new cells with 0, which took the lowest colour and moved the whole scale. Fix: a new cell holds no number.
  const wider = {...GRID_DATA, columns: ["Jan", "Oct", "Jul"]};
  assert.deepEqual(followAddedPlace(grid.dataSchema, wider, "columns", 1).values, [[2, null, 18], [9, null, 27]]);
  const longer = {...GRID_DATA, rows: ["North", "South", "East"]};
  assert.deepEqual(followAddedPlace(grid.dataSchema, longer, "rows", 2).values, [[2, 18], [9, 27], [null, null]]);
  assert.deepEqual(followPlaces(grid.dataSchema, longer, "rows", {kind: "add", index: 2}).values, [[2, 18], [9, 27], [null, null]]);
  assert.deepEqual(followPlaces(grid.dataSchema, wider, "columns", {kind: "add", index: 2}).values, [[2, 18, null], [9, 27, null]]);
});

test("one cell of a heat map is lit from the bar defect", () => {
  // Defect: a picked cell had no "In animation N", so its frame was set in the form only. Fix: an action that may name a cell is offered for it.
  const scene = makeScene(grid, GRID_DATA, [{action: "show"}], [{action: "highlight", targets: ["South|Jul"]}]);
  const say = (place, field) => listThingActions(grid, scene, place, field).map(({label, isOn}) => `${label}${isOn ? " (on)" : ""}`);
  assert.deepEqual(say(1, "values.1.1"), ["Put a frame round (on)"]);
  assert.deepEqual(say(1, "values.0.1"), ["Put a frame round"]);
  const lit = toggleThingAction(grid, scene, 1, "values.0.1", "highlight");
  assert.deepEqual(lit.animations[1].events, [{action: "highlight", targets: ["South|Jul", "North|Jul"]}]);
  assert.deepEqual(toggleThingAction(grid, scene, 1, "values.1.1", "highlight").animations[1].events, []);
});

test("a row is flagged as a failure from the bar defect", () => {
  // Defect: the red mark of a failure was a tick box deep in the form. Fix: the bar of the picked row offers it.
  const data = {columns: ["Model", "Works"], rows: [{id: "a", cells: ["A", "1"]}, {id: "b", cells: ["B", "0"], flagged: true}]};
  const [free] = listPickedChoices(table.dataSchema, data, "rows.0");
  assert.deepEqual([free.path, free.value, free.optionList.map(({value}) => value)], ["rows.0.flagged", "", ["", true]]);
  assert.equal(writePickedChoice(data, free, true).rows[0].flagged, true);
  const [flagged] = listPickedChoices(table.dataSchema, data, "rows.1");
  assert.equal(flagged.value, true);
  assert.equal("flagged" in writePickedChoice(data, flagged, "").rows[1], false);
});

test("the notes name a column by its words and say the way it moved defect", () => {
  // Defect: "Removed Column titles 2." and "Moved Column titles 3 up." for a column that went to the left. Fix: its words, and the way the picture shows.
  assert.equal(sayPlainItem("Works", {type: "string"}), "Works");
  assert.equal(sayPlainItem(12, {type: ["string", "number"]}), "12");
  assert.equal(sayPlainItem(3, {type: "number"}), undefined, "a number of numbers alone has no name");
  assert.equal(sayPlainItem("  ", {type: "string"}), undefined);
  assert.equal(sayItemMoved("Broken", -1, {isAcross: true}), "Moved Broken left");
  assert.equal(sayItemMoved("Broken", 1, {isAcross: true}), "Moved Broken right");
  assert.equal(sayItemMoved("12", 1, {isUpwards: true}), "Moved 12 up", "a stack's next one stands above");
  assert.equal(sayItemMoved("Pay", 1, {}), "Moved Pay down");
});

test("a cell of a heat map is named by its number, an empty one in words, and the note says it once defect", () => {
  // Defect: typing under the phone's picture gave "Number of Number 18 changed", and an empty cell was called "This item".
  // Fix: a cell is "Number 18" or "No number yet", and the note is "Number 18 changed" or "Number changed".
  const scene = makeScene(grid, {...GRID_DATA, values: [[2, 18], [9, null]]}, [{action: "show"}]);
  const sayNote = (field) => sayTyped(grid.dataSchema, {field, textField: field}, sayPickedName(grid.dataSchema, scene, field, field, grid.actions), true);
  assert.equal(sayPickedName(grid.dataSchema, scene, "values.1.1", "values.1.1", grid.actions), "No number yet");
  assert.equal(sayNote("values.0.1"), "Number 18 changed");
  assert.equal(sayNote("values.1.1"), "Number changed");
});

test("an empty cell of a table is typed into itself, never into the row's name behind it defect", () => {
  // Defect: a double-click on an empty cell opened the row's name and typed over it, since the row's words were the only ones under the mouse.
  // Fix: a marked part that writes nothing, with nothing in its own box, is that box.
  const makeBox = (value) => ({type: "text", value, classList: {contains: () => false}});
  const [nameBox, emptyBox] = [makeBox("Claude Haiku"), makeBox("")];
  const under = {fieldBox: emptyBox, matchText: "Claude Haiku", matchList: [nameBox], itemBoxList: [nameBox, emptyBox], textList: ["Claude Haiku"], isMarkedPage: true};
  assert.equal(chooseTypingBox({...under, isEmptyPart: true}).box, emptyBox);
  assert.equal(chooseTypingBox({...under, isEmptyPart: false}).box, nameBox, "a press on the row's own words types into the name");
  const fullBox = makeBox("Speed");
  assert.equal(chooseTypingBox({...under, fieldBox: fullBox, itemBoxList: [nameBox, fullBox], isEmptyPart: true}).box, nameBox, "a box with words the part does not show is not it");
});

test("a word typed for a number under the phone's picture is refused in words defect", () => {
  // Defect: the word stayed in the box, the picture kept its number, and nothing said why. Fix: the sentence the desktop shows.
  assert.equal(sayNotNumber("many", 18), "“many” is no number. It stays 18.");
  assert.equal(sayNotNumber("many", null), "“many” is no number. It stays empty.");
  assert.deepEqual(["", "-", "5.", "1,", "12", "2.5"].map((text) => sayNotNumber(text, 18)), ["", "", "", "", "", ""], "on the way to a number");
});
