// Blocks of large numbers and a number line (stat_blocks, number_line): a number keeps the unit typed with it, a new block invents no result, a
// new point or jump stands on a free place, and a line with other ends says at once what no longer stands on it.
// Run: node --test studio/tests/blocks_and_line.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, sayPickedName} from "../web/src/field_pick.js";
import {findRemedy, listImpossible} from "../web/src/impossible_values.js";
import {buildListItem, findOneOfKeys} from "../web/src/new_item.js";
import {isValueDrawn} from "../web/src/picture_typing.js";
import {changeSceneContent, collectTargetChoices} from "../web/src/project_model.js";
import {followTypedNumbers} from "../web/src/schema_rules.js";
import {sayMenuTitle} from "../web/src/thing_actions.js";
import {sayRuleChange} from "../web/src/tool_rules.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, hint: contract.hint, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const [blocks, line] = ["stat_blocks", "number_line"].map(readEntry);
const makeScene = (entry, data = entry.example.data) => {
  const count = Math.max(...entry.example.events.map((event) => event.animation));
  return {id: "scene-1", title: "T", template: entry.name, data, animations: Array.from({length: count}, (_, place) => (
    {words: "", mood: "calm", events: entry.example.events.filter((event) => event.animation === place + 1).map(({animation, ...event}) => event)}))};
};
const numberSchema = blocks.dataSchema.properties.blocks.items.properties.numbers.items;

test("a number typed with its unit keeps the unit and sets the number defect", () => {
  // Defect: "45%" typed on a big number left 45, and "€5M" left 5. Fix: the words are kept whole and set the number.
  assert.equal(numberSchema.properties.text.sets_number, "value");
  const typed = followTypedNumbers(numberSchema, {value: 715, unit: "of all"}, {value: 715, text: "45%", unit: "of all"}, "text");
  assert.deepEqual(typed, {value: 45, text: "45%", unit: "of all"});
});

test("the BEST tag reads numbers with one unit, and compares none with two", () => {
  const write = (textList) => ({...blocks.example.data, blocks: blocks.example.data.blocks.map((block, at) => ({...block, numbers: [{value: at, text: textList[at], unit: "a year"}]}))});
  const tagOf = (before, after) => changeSceneContent(blocks, makeScene(blocks, write(before)), write(after)).animations[2].events[0].targets;
  assert.deepEqual(tagOf(["10%", "45%", "20%"], ["80%", "45%", "20%"]), ["short"]);
  assert.deepEqual(tagOf(["10%", "45%", "20%"], ["900K", "45%", "20%"]), ["long"], "900 thousand and 45 percent have no order");
});

test("the note says to whom the BEST tag went defect", () => {
  // Defect: a changed number moved the tag to another block without a word. Fix: the note names the block and why.
  const before = makeScene(blocks);
  const data = {...before.data, blocks: before.data.blocks.map((block, at) => (at === 1 ? {...block, numbers: [{...block.numbers[0], value: 100}, block.numbers[1]]} : block))};
  const after = changeSceneContent(blocks, before, data);
  assert.equal(sayRuleChange(before, after), "The BEST tag went to “133,000 tokens in the prompt”: its number is the best now.");
  assert.equal(sayRuleChange(before, {...before, animations: after.animations}), "", "a tag given by hand needs no word");
  assert.equal(blocks.actions.highlight.max_targets, 1, "one block has the tag");
});

test("a new block has its neighbour's units and no result of its own defect", () => {
  // Defect: Add made a block with the neighbour's 715 and the unit "New", which reads as a measured result. Fix: the same units, each number 0.
  const expected = [{value: 0, unit: "tokens a second reading"}, {value: 0, unit: "tokens a second writing"}];
  const beside = addBeside(blocks.example.data, "blocks.0", "label", blocks.dataSchema);
  assert.deepEqual(beside.data.blocks[1].numbers, expected);
  const listSchema = blocks.dataSchema.properties.blocks;
  const byForm = buildListItem({listSchema, itemList: blocks.example.data.blocks, exampleList: blocks.example.data.blocks, idWord: "block", record: blocks.example.data,
                                dataSchema: blocks.dataSchema, data: blocks.example.data});
  assert.deepEqual(byForm.numbers, expected);
});

test("the bar's menu names both animations: the one a thing comes in with and the one on the screen defect", () => {
  // Defect: the button said "Its turn: animation 2" and the menu under it was about animation 3. Fix: the menu says both.
  const name = "Paris";
  assert.equal(sayMenuTitle(name, {number: 3, comesIn: 2, doesSomething: false, isThereFromStart: true}), "“Paris” has its turn in animation 2. In animation 3 it can:");
  assert.equal(sayMenuTitle(name, {number: 3, comesIn: 2, doesSomething: false, isThereFromStart: false}), "“Paris” is here since animation 2. In animation 3 it can:");
  assert.equal(sayMenuTitle(name, {number: 1, comesIn: 2, doesSomething: false, isThereFromStart: false}), "“Paris” comes in with animation 2. In animation 1 it can:");
  assert.equal(sayMenuTitle(name, {number: 3, comesIn: 3, doesSomething: true, isThereFromStart: true}), "What “Paris” does in animation 3");
});

test("the box typed in lies over the whole drawn number defect", () => {
  // Defect: the box for 1286 was small and lay across "1,286", since the drawn letters are not those of the box. Fix: a number is found by its value.
  assert.equal(isValueDrawn("1,286", "1286", true), true);
  assert.equal(isValueDrawn("−3", "-3", true), true);
  assert.equal(isValueDrawn("1,286 tokens a second 17.7", "1286", true), false);
  assert.equal(isValueDrawn("1,286", "1286", false), false, "words are told by their letters");
  assert.equal(isValueDrawn("Paris", "Paris", false), true);
});

test("a line with other ends names all that no longer stands on it, and one press moves it there defect", () => {
  // Defect: the scene stopped at "Jump up5 reaches -3", then at the next thing, each with an id nobody sees. Fix: one line for all, and a button.
  const data = {...line.example.data, range: [0, 40]};
  assert.deepEqual(listImpossible("number_line", data), {range: "Not on the line from 0 to 40: point a at −3, the jump from −3 to 2, the shaded part from −1 to 4"});
  const remedy = findRemedy("number_line", data);
  assert.equal(remedy.label, "Move them onto the line");
  assert.deepEqual(remedy.values, {"points.0.at": 0, "jumps.0.from": 0, "intervals.0.from": 0, "intervals.0.to": 5});
  assert.deepEqual([listImpossible("number_line", line.example.data), findRemedy("number_line", line.example.data)], [{}, null]);
  assert.deepEqual(listImpossible("number_line", {...line.example.data, range: [5, 5]}), {range: "The line needs its smaller number first"});
});

test("a jump that lands outside is made to fit, a line of too many ticks gets a wider step", () => {
  const long = {range: [0, 4], jumps: [{id: "far", from: 1, by: 9}]};
  assert.deepEqual(findRemedy("number_line", long).values, {"jumps.0.from": 0, "jumps.0.by": 4});
  const landing = {range: [0, 10], jumps: [{id: "far", from: 8, to: 12}]};
  assert.deepEqual(findRemedy("number_line", landing).values, {"jumps.0.from": 6, "jumps.0.to": 10});
  const crowded = {range: [0, 200], step: 1};
  assert.deepEqual(listImpossible("number_line", crowded), {step: "This makes 200 ticks, and a line takes 60"});
  assert.deepEqual(findRemedy("number_line", crowded), {label: "Put a tick every 20", values: {step: 20}});
});

test("a new point, jump or shaded part stands on a free place of the line defect", () => {
  // Defect: Add put the new thing exactly on the old one, names over each other. Fix: the next free number, the place where the last jump ended.
  const add = (data, field) => addBeside(data, field, "label", line.dataSchema).data;
  const {data} = line.example;
  assert.equal(add(data, "points.1").points[2].at, 3);
  assert.equal(add({...data, points: [...data.points, {id: "c", at: 3}]}, "points.1").points[2].at, 1);
  assert.equal(add({...data, points: [{id: "a", at: 5}]}, "points.0").points[1].at, 4, "never past the end of the line");
  const {id, ...jump} = add(data, "jumps.0").jumps[1];
  assert.deepEqual(jump, {from: 2, by: -5}, "back again where the same way would leave the line, with its size as words");
  const {from, by} = add({...data, jumps: [{id: "one", from: 0, by: 2}]}, "jumps.0").jumps[1];
  assert.deepEqual([from, by], [2, 2]);
  const part = add({...data, intervals: [{id: "between", from: -4, to: -1, closed: [true, false]}]}, "intervals.0").intervals[1];
  assert.deepEqual([part.from, part.to, part.closed], [-1, 2, [true, false]]);
});

test("a point put on the bare line comes in with the points beside it", () => {
  const {data} = line.example;
  const scene = changeSceneContent(line, makeScene(line), {...data, points: [...data.points, {id: "c", at: 0, label: "c"}]});
  assert.ok(scene.animations.some(({events}) => events.some((event) => event.action === "mark" && event.targets.includes("c"))), JSON.stringify(scene.animations));
});

test("both ends of a shaded part are boxes with names, and it has no name to type defect", () => {
  // Defect: the form asked "Holds: Left end", "Ends that belong to it 1" and for a name to refer to it. Fix: two ends, two ticks that say which end.
  const partSchema = line.dataSchema.properties.intervals.items;
  assert.deepEqual(findOneOfKeys(partSchema), []);
  assert.deepEqual(partSchema.properties.closed.prefixItems.map(({title}) => title), ["Left end belongs to it", "Right end belongs to it"]);
  const choiceOf = (kind) => collectTargetChoices(line, line.example.data).find((choice) => choice.idKind === kind).label;
  assert.deepEqual([choiceOf("interval"), choiceOf("jump")], ["Shaded part 1", "Jump 1"]);
  assert.equal(sayPickedName(line.dataSchema, makeScene(line), "intervals.0", "", line.actions), "Shaded part 1");
});
