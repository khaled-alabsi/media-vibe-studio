// Features: the tools of one job are one tool with looks. The picker shows a family once, also in a search and under a use case's chip, with
// every look of it on the card; the form offers the looks of the scene's tool.
// Run: node --test studio/tests/tool_families.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readdirSync, readFileSync} from "node:fs";
import {isExampleContent} from "../web/src/experience_model.js";
import {addScene, sayToolName} from "../web/src/project_model.js";
import {findFamily, listCardEntries, listCards, listLooks, TOOL_FAMILIES} from "../web/src/tool_families.js";
import {rankToolMatch, searchWordsOf} from "../web/src/tool_search.js";

const TOOL_LIST = readdirSync(new URL("../../renderer_web/templates/", import.meta.url))
  .filter((name) => name.endsWith(".contract.json")).map((name) => name.replace(".contract.json", ""));
const entryOf = (name) => ({name});
const catalogue = TOOL_LIST.map(entryOf);

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, hint: contract.hint, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions};
}

test("a tool that draws two things is two cards, each with its own name, example and scene defect", () => {
  // Defect: the picker promised "1 in 3 people" and the scene was a room of four things; the bell curve hid behind the dots. Fix: a card for each.
  const chartList = listCardEntries(readEntry("unit_chart"));
  assert.deepEqual(chartList.map((card) => card.title), ["Room for things", "Counted dots", "Tossed coins"]);
  const project = {resolution: [1920, 1080], scenes: []};
  const {scenes: [scene]} = addScene(project, chartList[1].entry, -1).project;
  assert.deepEqual([scene.title, scene.data.total, scene.data.groups[0].count, scene.data.items], ["Counted dots", 3, 1, undefined]);
  assert.deepEqual(scene.animations.flatMap((animation) => animation.events.map((event) => event.action)), ["show", "caption", "fill"]);
  assert.equal(isExampleContent(scene, readEntry("unit_chart"), project.resolution), true, "it still holds the card's example");

  assert.deepEqual(listCardEntries(readEntry("function_plot")).map((card) => card.title), ["function plot", "Bell curve"]);
  assert.deepEqual(listCardEntries(readEntry("pie")), []);
});

test("a tool is found by the name on its card and by the name it had before", () => {
  const rank = (name, words) => rankToolMatch({name: sayToolName(name), description: "", words: searchWordsOf(name)}, words);
  for (const [name, words] of [["gantt", "schedule"], ["gantt", "gantt"], ["matrix", "four corners"], ["matrix", "matrix"], ["venn", "venn"], ["memory", "stack"], ["isometric", "isometric"],
                               ["board_mock", "task board"], ["transform_plane", "transform plane"], ["svg_drawing", "svg drawing"], ["pixel_fx", "pixel fx"], ["function_plot", "bell curve"],
                               ["unit_chart", "1 in 3"], ["unit_chart", "counted dots"], ["unit_chart", "room for things"],["unit_chart", "unit chart"]]) {
    assert.equal(rank(name, words), 2, `${name} by "${words}"`);
  }
});

test("a family holds at least two tools of the program, and a tool is in one family at most", () => {
  const toolList = TOOL_FAMILIES.flatMap((family) => family.tools);
  assert.deepEqual(toolList.filter((name) => !TOOL_LIST.includes(name)), []);
  assert.equal(new Set(toolList).size, toolList.length);
  assert.equal(new Set(TOOL_FAMILIES.map((family) => family.name)).size, TOOL_FAMILIES.length);
  assert.ok(TOOL_FAMILIES.every((family) => family.tools.length > 1));
});

test("the looks of a scene's tool are the tools of its family, and a tool that stands alone has none", () => {
  assert.equal(findFamily("mind_map").name, "Idea and its parts");
  assert.deepEqual(listLooks(catalogue, "mind_map").map((entry) => entry.name), ["tree", "mind_map", "breakdown"]);
  assert.deepEqual(listLooks(catalogue, "gantt"), []);
  assert.deepEqual(listLooks([entryOf("tree")], "tree"), [], "one look is no choice");
});

test("a search that finds one look shows its family once, with every look of it defect", () => {
  // Defect: a search listed the tools of one job one by one, so the same job stood there as five tools. Fix: the family is one card there too.
  const found = [{name: "", entries: ["lineup", "pie", "versus"].map(entryOf)}];
  const cards = listCards(found, "", catalogue, {isSearch: true})[0].cards;
  assert.deepEqual(cards.map((card) => card.family?.name ?? card.entry.name), ["Compare", "pie"]);
  assert.equal(cards[0].entry.name, "lineup", "the card's picture is the look that was found first");
  assert.deepEqual(cards[0].memberList.map((entry) => entry.name), ["versus", "face_off", "duel_rows", "lineup", "score_screen"]);
});

test("a search for a look's own name gives a card of that name defect", () => {
  // Defect: "score screen" gave a card "Compare", whose small button for the score screen was out of sight. Fix: the card takes the look's name.
  const titleOf = (names, search) => listCards([{name: "", entries: names.map(entryOf)}], "", catalogue, {isSearch: true, search})[0].cards[0].title;
  assert.equal(titleOf(["score_screen"], "score screen"), "score screen");
  assert.equal(titleOf(["versus", "score_screen"], "compare"), "Compare");
  assert.equal(titleOf(["versus"], ""), "Compare");
});

test("with no search the card shows the scene's own look, else the family's first", () => {
  const groups = [{name: "Ideas", entries: catalogue}];
  const pictureOf = (current) => listCards(groups, current, catalogue)[0].cards.find((card) => card.family?.name === "Compare").entry.name;
  assert.equal(pictureOf("duel_rows"), "duel_rows");
  assert.equal(listCards([{name: "Ideas", entries: ["lineup", "versus"].map(entryOf)}], "", catalogue)[0].cards[0].entry.name, "versus");
});
