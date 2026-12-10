// Switching a scene to another look of the same job keeps the names and numbers the person wrote.
// Run: node --test studio/tests/look_content.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {changeSceneTemplate} from "../web/src/project_model.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema};
}

const sceneOf = (template, data) => ({id: "scene-1", title: "Mine", template, data,
                                     animations: [{words: "one", mood: "calm", events: []}], avatar: {shape: "none"}});
const change = (template, data, to) => changeSceneTemplate(sceneOf(template, data), readEntry(to), "1920x1080", null, {keepsContent: true});
const eventTargets = (scene) => scene.animations.flatMap((animation) => animation.events)
  .flatMap((event) => event.targets || []);

test("a pie turned into a funnel keeps its names and numbers defect", () => {
  // Defect: another look showed its own example, so the person typed everything again.
  const funnel = change("pie", {slices: [{id: "a", label: "Seen", value: 900}, {id: "b", label: "Bought", value: 40},
                                         {id: "c", label: "Back", value: 7}, {id: "d", label: "Told", value: 2}]}, "funnel");
  assert.deepEqual(funnel.data.levels.map((level) => [level.name, level.value]),
                   [["Seen", 900], ["Bought", 40], ["Back", 7], ["Told", 2]]);
  assert.equal(new Set(funnel.data.levels.map((level) => level.id)).size, 4);
  assert.equal(funnel.animations[0].words, "one");
});

test("steps keep their words, and no action names a step that is gone", () => {
  const path = change("flowchart", {nodes: [{id: "x", label: "Mix"}, {id: "y", label: "Bake"}, {id: "z", label: "Eat"}], edges: []},
                      "process_path");
  assert.deepEqual(path.data.steps.map((step) => step.title), ["Mix", "Bake", "Eat"]);
  const idList = [...path.data.steps, ...(path.data.branches || [])].map((one) => one.id);
  assert.deepEqual(eventTargets(path).filter((target) => !idList.includes(target)), []);
  const chart = change("process_path", path.data, "flowchart");
  assert.deepEqual(chart.data.nodes.map((node) => node.label), ["Mix", "Bake", "Eat"]);
  assert.equal(chart.data.edges.length, 2);
  const nodeList = chart.data.nodes.map((node) => node.id);
  const edgeList = chart.data.edges.map((edge) => `${edge.from}->${edge.to}`);
  assert.deepEqual(eventTargets(chart).filter((target) => !nodeList.includes(target) && !edgeList.includes(target)), []);
});

test("a tree and a mind map share their branches, and a section card its three lines", () => {
  const map = change("tree", {root: {id: "r", label: "Shop", children: [{id: "a", label: "Front", children: [{id: "a1", label: "Till"}]},
                                                                      {id: "b", label: "Store"}]}}, "mind_map");
  assert.equal(map.data.centre.label, "Shop");
  assert.deepEqual(map.data.centre.children.map((child) => child.label), ["Front", "Store"]);
  assert.equal(map.data.centre.children[0].children[0].label, "Till");
  const split = change("chapter", {label: "Part 3", title: "Bread", subtitle: "and butter"}, "split_title");
  assert.deepEqual([split.data.part, split.data.title, split.data.line], ["Part 3", "Bread", "and butter"]);
});

test("a talk keeps its speakers and what each one says", () => {
  const talk = {characters: [{id: "lea", name: "Lea", side: "left"}, {id: "tom", name: "Tom", side: "right"}],
                lines: [{id: "l1", by: "lea", text: "Is it done?"}, {id: "l2", by: "tom", text: "Almost."},
                        {id: "l3", by: "lea", text: "Good."}]};
  const retro = change("dialogue", talk, "retro_dialogue");
  assert.deepEqual(retro.data.characters.map((one) => one.name), ["Lea", "Tom"]);
  assert.deepEqual(retro.data.lines.map((line) => [line.by, line.text]),
                   [["lea", "Is it done?"], ["tom", "Almost."], ["lea", "Good."]]);
  assert.deepEqual(eventTargets(retro), ["lea", "tom", "l1", "l2", "l3"]);
  assert.equal(retro.animations.length, 4);
  const back = change("retro_dialogue", retro.data, "dialogue");
  assert.deepEqual(back.data.characters.map((one) => [one.name, one.side]), [["Lea", "left"], ["Tom", "right"]]);
});

test("two sides stay two, and a tool of another job shows its example", () => {
  const side = (id, name) => ({id, name, note: `${name} note`});
  const versus = change("lineup", {sides: [side("a", "Ann"), side("b", "Ben"), side("c", "Cem")]}, "versus");
  assert.deepEqual(versus.data.sides.map((one) => [one.name, one.note]), [["Ann", "Ann note"], ["Ben", "Ben note"]]);
  const other = change("pie", {slices: [{id: "a", label: "Seen", value: 9}]}, "versus");
  assert.deepEqual(other.data, readEntry("versus").example.data);
});

test("a duel and a face off pass their names and first row to each other defect", () => {
  // Defect: the face off showed its own example, so both names and numbers had to be typed again.
  const duel = {left: {name: "Tea"}, right: {name: "Coffee"},
                rows: [{id: "tests", label: "Tests passed", left_value: 13, right_value: 6, left_text: "13 of 14", right_text: "6 of 14"}]};
  const faceOff = change("duel_rows", duel, "face_off");
  assert.equal(faceOff.data.stake, "Tests passed");
  assert.deepEqual(faceOff.data.sides.map((side) => [side.name, side.score, side.score_of, side.note]),
                   [["Tea", 13, 14, "13 of 14"], ["Coffee", 6, 14, "6 of 14"]]);
  const sideIds = faceOff.data.sides.map((side) => side.id);
  assert.deepEqual(eventTargets(faceOff).filter((target) => !sideIds.includes(target)), []);

  const back = change("face_off", faceOff.data, "duel_rows");
  assert.deepEqual([back.data.left.name, back.data.right.name], ["Tea", "Coffee"]);
  assert.deepEqual(back.data.rows.map((row) => [row.label, row.left_value, row.left_text, row.right_text]),
                   [["Tests passed", 13, "13 of 14", "6 of 14"]]);
});

test("a number past a score stays in the side's note, and long words never pass a row's limit", () => {
  const duel = {left: {name: "Tea"}, right: {name: "Coffee"},
                rows: [{id: "mg", label: "Caffeine", left_value: 40, right_value: 100, left_text: "40 mg", right_text: "100 mg"}]};
  const lineup = change("duel_rows", duel, "lineup");
  assert.deepEqual(lineup.data.sides.map((side) => [side.name, side.score, side.note]),
                   [["Tea", undefined, "40 mg"], ["Coffee", undefined, "100 mg"]]);
  const rows = change("versus", {stake: "Build a purchase-request app",
                                 sides: [{id: "a", name: "Ann", note: "Submit does nothing"}, {id: "b", name: "Ben", note: "Works"}]}, "duel_rows");
  assert.deepEqual(rows.data.rows.map((row) => [row.label, row.left_text, row.right_text]), [["Score", undefined, "Works"]]);
});

test("a duel and a score screen pass their contenders and rows to each other defect", () => {
  const duel = {left: {name: "Tea"}, right: {name: "Coffee"},
                rows: [{id: "mg", label: "Caffeine", left_value: 40, right_value: 100, left_text: "40 mg", right_text: "100 mg"},
                       {id: "cups", label: "Cups a day", left_value: 4, right_value: 2}]};
  const screen = change("duel_rows", duel, "score_screen");
  assert.deepEqual(screen.data.players.map((player) => player.name), ["Tea", "Coffee"]);
  assert.deepEqual(screen.data.rows.map((row) => [row.label, row.values.map((value) => [value.text, value.fill])]),
                   [["Caffeine", [["40 mg", 0.4], ["100 mg", 1]]], ["Cups a day", [["4", 1], ["2", 0.5]]]]);
  assert.equal(screen.data.banner, undefined, "no line of the example stays");
  const screenIds = [...screen.data.players, ...screen.data.rows].map((one) => one.id);
  assert.deepEqual(eventTargets(screen).filter((target) => !screenIds.includes(target)), []);

  const back = change("score_screen", screen.data, "duel_rows");
  assert.deepEqual([back.data.left.name, back.data.right.name], ["Tea", "Coffee"]);
  assert.deepEqual(back.data.rows.map((row) => [row.label, row.left_text, row.left_value, row.right_value]),
                   [["Caffeine", "40 mg", 40, 100], ["Cups a day", "4", 4, 2]]);
  const rowIds = back.data.rows.map((row) => row.id);
  assert.deepEqual(eventTargets(back), rowIds, "one action grows every row's bars");
});
