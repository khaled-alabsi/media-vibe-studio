// The small lines of a thing (a station's time, a stage's note), what the bar over the picture offers for them, and the names on the action buttons.
// Run: node --test studio/tests/small_lines.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addUnder, findItemMark, findUnderButton, isSmallLine, listPickedChoices, removeSmallLine, sayPickedName} from "../web/src/field_pick.js";
import {collectTargetChoices} from "../web/src/project_model.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const conveyor = readEntry("conveyor");
const cycle = readEntry("cycle");
const timed = {...conveyor.example.data, stations: [{id: "build", label: "Build", seconds: 0.6, time_label: "3 days"}, {id: "test", label: "Test", seconds: 1.8}, {id: "ship", label: "Ship", seconds: 0.4}]};

test("a small line picked by itself is named with its thing, and the bin empties that line only defect", () => {
  // Defect: a click on "3 days" named the line alone, and the bin beside it took the whole station with it.
  const scene = {data: timed, animations: []};
  assert.equal(isSmallLine(conveyor.dataSchema, timed, "stations.0", "stations.0.time_label"), true);
  assert.equal(isSmallLine(conveyor.dataSchema, timed, "stations.0", "stations.0.label"), false, "the name is the station itself");
  assert.equal(isSmallLine(conveyor.dataSchema, timed, "stations.1", "stations.1.time_label"), false, "an empty line is nothing to take away");
  assert.equal(sayPickedName(conveyor.dataSchema, scene, "stations.0", "stations.0.time_label", conveyor.actions), "3 days (Build)");
  const left = removeSmallLine(timed, "stations.0.time_label");
  assert.deepEqual(left.stations[0], {id: "build", label: "Build", seconds: 0.6});
  assert.equal(left.stations.length, 3);
});

test("a choice, a number and a needed text of a thing are no small lines", () => {
  const hardware = readEntry("hardware_stack");
  const {data} = hardware.example;
  assert.equal(isSmallLine(hardware.dataSchema, data, "blocks.0", "blocks.0.note"), true);
  assert.equal(isSmallLine(hardware.dataSchema, data, "blocks.0", "blocks.0.gb"), false);
  assert.equal(isSmallLine(hardware.dataSchema, {...data, blocks: [{...data.blocks[0], style: "primary"}]}, "blocks.0", "blocks.0.style"), false);
});

test("the bar adds the missing small line of a stage and of a station defect", () => {
  // Defect: a note under a stage's name came only from a box of the form.
  const {data} = cycle.example;
  assert.deepEqual(findUnderButton(cycle.dataSchema, data, "stages.1"), {words: "Add a note", isFull: false});
  const added = addUnder(data, "stages.1", "name", cycle.dataSchema);
  assert.deepEqual([added.field, added.textField, added.data.stages[1].note], ["stages.1", "stages.1.note", "New"]);
  assert.equal(findUnderButton(cycle.dataSchema, added.data, "stages.1"), null, "a stage that has its note takes no second one");
  assert.equal(findUnderButton(conveyor.dataSchema, timed, "stations.1").words, "Add a time");
});

test("the slowest station is chosen in the bar defect", () => {
  // Defect: which station the items pile up before was a number of seconds in the form. Fix: the two stations exchange their seconds.
  const mark = findItemMark(conveyor.dataSchema, timed, "stations.0");
  assert.deepEqual([mark.key, mark.words, mark.isMarked], ["stations", "Mark as the slowest", false]);
  assert.deepEqual(mark.value.map(({seconds}) => seconds), [1.8, 0.6, 0.4]);
  assert.equal(findItemMark(conveyor.dataSchema, timed, "stations.1").isMarked, true);
});

test("an action's buttons show the names on the picture, and no kind that only repeats the name defect", () => {
  // Defect: "Light up" offered `build` and `test`, and a part was called "Model (model)".
  assert.deepEqual(collectTargetChoices(conveyor, timed).map(({label}) => label), ["Build", "Test", "Ship"]);
  const hardware = readEntry("hardware_stack");
  assert.deepEqual(collectTargetChoices(hardware, hardware.example.data).map(({label}) => label), ["Graphics card", "Main memory", "Disk (SSD)", "Model", "Context"]);
  for (const [tool, kind] of [["data_structure", "counter"], ["function_plot", "curve"], ["physics", "body"], ["unit_chart", "group"]]) {
    const entry = readEntry(tool);
    const list = entry.dataSchema.properties[entry.ids[kind].split("[]")[0]];
    assert.equal(typeof list.shown_text, "string", `${tool}: the list of its ${kind}s names the text it is known by`);
  }
});

test("a stage of a cycle can be given a colour in the bar defect", () => {
  assert.equal(listPickedChoices(cycle.dataSchema, cycle.example.data, "stages.0")[0]?.isColour, true);
});
