// Shares as a pie and as counted dots (pie, unit_chart): a group and a slice keep their colour, a new group fits into the chart, a chart with too many
// says how many fit, and the size of a slice is typed beside its name.
// Run: node --test studio/tests/share_and_dots.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {placeBar} from "../web/src/bar_place.js";
import {addBeside, findNumberBeside, listPickedChoices, removeFieldItem, sayPickedName, sayPullHint} from "../web/src/field_pick.js";
import {findRemedy, listImpossible} from "../web/src/impossible_values.js";
import {changeSceneContent, saySceneTool} from "../web/src/project_model.js";
import {describeNumberRange, resolveNumberLimits} from "../web/src/schema_rules.js";
import {listCardEntries} from "../web/src/tool_families.js";
import {saySizedWords} from "../web/src/word_sizes.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, hint: contract.hint, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const [pie, chart, funnel] = ["pie", "unit_chart", "funnel"].map(readEntry);
const makeScene = (entry, data) => ({id: "scene-1", title: "T", template: entry.name, data, animations: [{words: "", mood: "calm", events: [{action: "show"}]}]});
const COMMUTERS = {total: 10, icon: "dot", caption: "**6 of 10** commuters cycle", groups: [{id: "cycle", count: 6, label: "Cycle"}]};
const THREE_GROUPS = {...COMMUTERS, groups: [{id: "cycle", count: 3, label: "Cycle"}, {id: "train", count: 3, label: "Train"}, {id: "walk", count: 2, label: "Walk"}]};
const countSchema = chart.dataSchema.properties.groups.items.properties.count;

test("a slice and a group of dots keep their colour when another one goes or comes before them defect", () => {
  // Defect: every new group had the first one's blue, and removing a slice gave all the slices after it another colour.
  // Fix: each place has a colour of its own, a thing keeps the one it was drawn in, and the bar offers the colours.
  for (const [entry, listKey, three] of [[pie, "slices", pie.example.data], [chart, "groups", THREE_GROUPS]]) {
    const places = entry.dataSchema.properties[listKey].look_of_place?.style ?? [];
    assert.ok(places.length >= 3 && new Set(places).size === places.length, `${entry.name}: each place has its own colour`);
    const without = changeSceneContent(entry, makeScene(entry, three), removeFieldItem(three, `${listKey}.1`, entry.dataSchema), {isRemoval: true}).data[listKey];
    assert.equal(without[1].style, places[2], `${entry.name}: the third one keeps the third colour`);
    assert.equal(listPickedChoices(entry.dataSchema, three, `${listKey}.0`)[0]?.isColour, true, `${entry.name}: the bar offers the colour`);
  }
  const moved = changeSceneContent(pie, makeScene(pie, pie.example.data), {...pie.example.data, slices: [pie.example.data.slices[1], pie.example.data.slices[0], pie.example.data.slices[2]]}).data.slices;
  assert.deepEqual(moved.map((slice) => slice.style), ["secondary", "primary", "success"], "a moved slice takes its colour along");
});

test("the name and the colour of a group stand open in the form defect", () => {
  // Defect: a new group's name and colour were folded away under "More settings". Fix: both boxes are shown at once.
  const boxDict = chart.dataSchema.properties.groups.items.properties;
  assert.deepEqual([boxDict.label.stands_open, boxDict.style.stands_open], [true, true]);
});

test("an added group fits into the chart, and a full chart gets room for it defect", () => {
  // Defect: Add beside "6 of 10" made a second group of 6, which the chart could not draw. Fix: it takes what is left, and the total grows when nothing is.
  const add = (data) => changeSceneContent(chart, makeScene(chart, data), addBeside(data, "groups.0", "label", chart.dataSchema).data).data;
  const sumOf = (data) => data.groups.reduce((sum, group) => sum + group.count, 0);
  const beside = add(COMMUTERS);
  assert.equal(beside.groups.length, 2);
  assert.ok(beside.groups[1].count >= 1 && sumOf(beside) <= 10 && beside.total === 10, JSON.stringify(beside));
  const full = add({...COMMUTERS, groups: [{id: "cycle", count: 10, label: "Cycle"}]});
  assert.deepEqual([full.total, full.groups[1].count], [11, 1]);
  const typed = changeSceneContent(chart, makeScene(chart, COMMUTERS), {...COMMUTERS, groups: [{...COMMUTERS.groups[0], count: 12}]}).data;
  assert.equal(typed.total, 10, "a number typed too high changes nothing else");
});

test("a group larger than the chart says how many fit, and one press makes room defect", () => {
  // Defect: 12 typed for a group of 10 dots stopped the scene, and the box said "1 or more". Fix: the box says "1 to 10", the line names both numbers.
  const tooMany = {...COMMUTERS, groups: [{...COMMUTERS.groups[0], count: 12}]};
  assert.deepEqual(listImpossible("unit_chart", tooMany), {"groups.0.count": "The groups count 12, and there are only 10 in all"});
  assert.deepEqual(findRemedy("unit_chart", tooMany), {label: "Raise the number in all to 12", values: {total: 12}});
  assert.deepEqual([listImpossible("unit_chart", COMMUTERS), findRemedy("unit_chart", COMMUTERS)], [{}, null]);
  const two = {...COMMUTERS, groups: [{id: "a", count: 6}, {id: "b", count: 7}]};
  assert.deepEqual(Object.keys(listImpossible("unit_chart", two)), ["groups.1.count"], "the box of the group that no longer fits");
  assert.equal(findRemedy("unit_chart", {...COMMUTERS, groups: [{id: "a", count: 250}]}), null, "200 is the most a chart draws");

  const rangeOf = (data, place) => describeNumberRange(resolveNumberLimits(countSchema, data, 2, undefined, data.groups[place]));
  assert.equal(rangeOf(COMMUTERS, 0), "1 to 10");
  assert.equal(rangeOf(THREE_GROUPS, 2), "1 to 4");
  assert.equal(rangeOf({...COMMUTERS, groups: [{id: "a", count: 10}, {id: "b", count: 1}]}, 1), "1 to 1", "never less than its least");
});

test("the card, the form and the scene list call counted dots by one name defect", () => {
  // Defect: the card said "1 in 3", the form "counted things", and a scene of 6 in 10 was still called "1 in 3". Fix: one name for each of the tool's two pictures.
  const cardList = listCardEntries(chart);
  assert.deepEqual(cardList.map((card) => card.title), ["Room for things", "Counted dots", "Tossed coins"]);
  assert.deepEqual(cardList.map((card) => saySceneTool({template: "unit_chart", data: card.entry.example.data}).toLowerCase()), cardList.map((card) => card.title.toLowerCase()));
  assert.equal(saySceneTool({template: "gantt", data: {}}), "schedule");
});

test("the buttons for a word's size say what they do defect", () => {
  // Defect: under a caption stood “1” Large Normal, with nothing that said what they are. Fix: the row says whose size it sets.
  assert.equal(saySizedWords("1"), "Size of “1”");
  assert.equal(saySizedWords("a very long name of a thing"), "Size of “a very long name o…”");
  assert.equal(saySizedWords(""), "Put the cursor in a word to change its size");
});

test("on the phone the size of a picked slice is typed beside its name defect", () => {
  // Defect: a tapped slice offered its name only, and its size stood three taps away in the form. Fix: `typed_beside` names the number that goes with the name.
  assert.equal(findNumberBeside(pie.dataSchema, pie.example.data, "slices.1", "slices.1.label"), "slices.1.value");
  assert.equal(findNumberBeside(pie.dataSchema, pie.example.data, "slices.1", "slices.1.value"), "", "its share was tapped: the number has the box already");
  assert.equal(findNumberBeside(chart.dataSchema, COMMUTERS, "groups.0", "groups.0.label"), "groups.0.count");
  assert.equal(findNumberBeside(funnel.dataSchema, funnel.example.data, "levels.0", "levels.0.name"), "levels.0.value");
  assert.equal(findNumberBeside(pie.dataSchema, pie.example.data, "centre", "centre.value"), "");
});

test("the hint under a picked slice says what a pull does", () => {
  assert.match(sayPullHint(pie.dataSchema, pie.example.data, "slices.0", true), /out of the pie/);
  assert.equal(sayPickedName(chart.dataSchema, makeScene(chart, COMMUTERS), "total", "total", chart.actions), "All the dots");
});

test("at the picture's foot the bar uses the free strip under the picture defect", () => {
  // Defect: over a pie of six slices the bar lay on three labels at the top, while the strip under the picture was nearly high enough for it.
  // Fix: at the foot it moves down into that strip as far as there is room, so it covers the picture's last pixels only.
  const frame = {titleBottom: 0, barHeight: 160, frameHeight: 1080, itemTop: 600, itemBottom: 925, roomBelow: 140};
  const labelList = [{top: 100, bottom: 190}, {top: 120, bottom: 200}, {top: 880, bottom: 980}];
  assert.deepEqual(placeBar({...frame, drawnList: labelList}), {top: 1060});
  assert.deepEqual(placeBar({...frame, drawnList: []}), {top: 0}, "with nothing to cover it stays at the top");
});
