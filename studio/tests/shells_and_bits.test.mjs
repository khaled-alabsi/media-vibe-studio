// Things counted by their place (an atom's shells) and a row of digits (bits): their names, one more and one less from the bar, the chips in the picture's
// own order, and a number typed for the bits it makes.
// Run: node --test studio/tests/shells_and_bits.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, findListLimits, readBoxSchema, sayItemName, sayPickedName, sayPullHint, sayTyped, writeScenePaths} from "../web/src/field_pick.js";
import {listCountSteps, cleanDigits, writeNumberAsDigits} from "../web/src/counted_things.js";
import {buildListItem} from "../web/src/new_item.js";
import * as model from "../web/src/project_model.js";
import {writeTyped} from "../web/src/picture_typing.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const atom = readEntry("atom");
const bits = readEntry("bits");
const sodium = {symbol: "Na", name: "Sodium", protons: 11, neutrons: 12, shells: [2, 8, 1]};
const makeScene = (data, ...eventLists) => ({data, animations: eventLists.map((events) => ({words: "", events}))});

test("a shell is named by its place and its electrons defect", () => {
  // Defect: the bar said "Electrons on each shell, number 2", the box on a phone had no name and a chip said "2 (1)".
  assert.equal(sayItemName(atom.dataSchema, sodium, "shells.1"), "Shell 2: 8 electrons");
  assert.equal(sayItemName(atom.dataSchema, sodium, "shells.2"), "Shell 3: 1 electron");
  assert.equal(sayPickedName(atom.dataSchema, makeScene(sodium), "shells.1", "shells.1", atom.actions), "Shell 2: 8 electrons");
  assert.equal(readBoxSchema(atom.dataSchema, sodium, "shells.1").title, "Electrons on shell 2");
  assert.equal(sayTyped(atom.dataSchema, {field: "shells.1", textField: "shells.1"}, "Shell 2: 8 electrons", true), "Electrons on shell 2 changed");
  assert.deepEqual(model.listPlaceLabels(atom, "add", null, sodium), {1: "Shell 1: 2 electrons", 2: "Shell 2: 8 electrons", 3: "Shell 3: 1 electron"});
  assert.match(sayPullHint(atom.dataSchema, sodium, "shells.1", true), /electron/);
});

test("one electron more or less is one press defect", () => {
  // Defect: the bar had no button for it, so the number was typed.
  const {less, more} = listCountSteps(atom, makeScene(sodium, []), "shells.1");
  assert.deepEqual([less.values, more.values], [{"shells.1": 7}, {"shells.1": 9}]);
  assert.equal(more.words, "One electron more");
  assert.equal(more.label, "Shell 2: 9 electrons");
  assert.equal(listCountSteps(atom, makeScene({...sodium, shells: [0, 18]}, []), "shells.0").less.whyNot, "The least is 0");
  assert.equal(listCountSteps(atom, makeScene({...sodium, shells: [0, 18]}, []), "shells.1").more.whyNot, "The most is 18");
  assert.equal(listCountSteps(atom, makeScene(sodium, []), "protons"), null);
});

test("a new shell stands outside the others and holds an electron defect", () => {
  // Defect: Add put a copy of the picked shell between two others, and the form's Add an empty one.
  const added = addBeside(sodium, "shells.0", "0", atom.dataSchema);
  assert.deepEqual([added.data.shells, added.field], [[2, 8, 1, 1], "shells.3"]);
  const made = buildListItem({listSchema: atom.dataSchema.properties.shells, itemList: [2, 8], exampleList: [2, 8, 1], idWord: "shell", record: sodium, dataSchema: atom.dataSchema, data: sodium});
  assert.equal(made, 1);
  assert.notEqual(findListLimits(atom.dataSchema, sodium, "shells.1").orderUnseen, "", "shells never change places");
});

test("an action on an electron starts at the outermost shell that holds one defect", () => {
  // Defect: "Add an electron" and "Take an electron away" started at the innermost shell.
  const startOf = (action, data, priorEvents = []) => model.startWithOwn(atom, action, model.listActionTargetIds(atom, action, data), data, priorEvents)[0];
  assert.equal(startOf("remove", sodium), 3);
  assert.equal(startOf("add", {...sodium, shells: [2, 8, 0]}), 2);
  assert.equal(startOf("remove", sodium, [{action: "remove", targets: [3]}]), 2, "the one electron of shell 3 is gone already");
  assert.equal(startOf("highlight", sodium), 1);
});

test("the chips of the bits stand as the picture does, by their place values defect", () => {
  // Defect: the chips ran 0, 1, 2 ... from the left, against the cells 128, 64 ... 1.
  assert.deepEqual(model.listTargetNumbers(bits, "flip", {bits: "0110"}), [3, 2, 1, 0]);
  assert.deepEqual(model.listPlaceLabels(bits, "flip", null, {bits: "0110"}), {0: "1", 1: "2", 2: "4", 3: "8"});
  assert.deepEqual(model.listSlotPositionLists(bits, "set", {bits: "0110"})[0], [3, 2, 1, 0]);
  assert.deepEqual(model.listPlaceLabels(bits, "set", 0, {bits: "0110"}), {0: "1", 1: "2", 2: "4", 3: "8"});
  assert.equal(model.startWithOwn(bits, "flip", [3, 2, 1, 0], {bits: "0110"})[0], 0, "a new action starts at the lowest bit, as before");
  assert.deepEqual(model.completeEvent(bits, {bits: "0110"}, {action: "set", targets: []}, "show").targets, [0, 0]);
});

test("a bit is added and taken away on the bar defect", () => {
  // Defect: the number of bits was changed in the form's box only.
  const {less, more} = listCountSteps(bits, makeScene({bits: "0110"}, [{action: "show"}]), "bits");
  assert.deepEqual([less.values, more.values], [{bits: "110"}, {bits: "00110"}]);
  assert.equal(more.words, "One bit more");
  assert.equal(listCountSteps(bits, makeScene({bits: "1".repeat(12)}, []), "bits").more.whyNot, "The most is 12");
  assert.equal(listCountSteps(bits, makeScene({bits: "1"}, []), "bits").less.whyNot, "The least is 1");
  const used = listCountSteps(bits, makeScene({bits: "0110"}, [{action: "show"}], [{action: "flip", targets: [3]}]), "bits");
  assert.equal(used.less.whyNot, "Animation 2 uses the left bit");
  const slot = listCountSteps(bits, makeScene({bits: "0110"}, [{action: "set", targets: [3, 1]}]), "bits");
  assert.equal(slot.less.whyNot, "Animation 1 uses the left bit");
});

test("bits typed with spaces are the same bits defect", () => {
  // Defect: "0010 1101" was refused.
  const box = bits.dataSchema.properties.bits;
  assert.equal(cleanDigits(box, "0010 1101"), "00101101");
  assert.equal(cleanDigits({type: "string"}, "a b"), "a b");
});

test("a number typed on the picture fills the bits defect", () => {
  // Defect: the number under the bits could not be typed, a person had to work the bits out.
  const write = (text, held = "00101101", base = "decimal") => writeNumberAsDigits(text, held, {base, most: 12});
  assert.deepEqual(write("200"), {digits: "11001000"});
  assert.deepEqual(write("= 7"), {digits: "00000111"});
  assert.deepEqual(write("0x2D"), {digits: "00101101"});
  assert.deepEqual(write("0o17"), {digits: "00001111"});
  assert.deepEqual(write("300"), {digits: "100101100"}, "as many bits as it needs");
  assert.match(write("5000").note, /4,?095/);
  assert.deepEqual(write("-1", "00101101", "signed"), {digits: "11111111"});
  assert.match(write("-1").note, /below 0/);
  assert.match(write("abc").note, /no number/);
});

test("the typing box over the number writes the bits", () => {
  const written = [];
  const target = {box: {type: "text", value: "45"}, digits: {box: {type: "text", value: "00101101"}, held: "00101101", base: "decimal", most: 12}};
  const note = writeTyped(target, "200", {write: (box, value) => written.push([box === target.digits.box, value])});
  assert.deepEqual([written, note], [[[true, "11001000"]], ""]);
  assert.match(writeTyped(target, "9999", {write: () => written.push("no")}), /4,?095/);
  assert.equal(written.length, 1);
});

test("a step written away leaves the others in their list", () => {
  const scene = makeScene({bits: "01"}, [{action: "show"}], [{action: "flip", targets: [1]}, {action: "highlight", targets: [0]}]);
  assert.deepEqual(writeScenePaths(scene, {"animations.1.events.0": undefined}).animations[1].events, [{action: "highlight", targets: [0]}]);
});
