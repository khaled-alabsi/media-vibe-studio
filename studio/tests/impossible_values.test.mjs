// Feature: numbers that belong together fit each other by themselves (the parts of a file, the zones of a dial, an axis round its dots), and what
// cannot be (a part larger than its memory, a box that gives more than it gets) is said at its own box, never only drawn.
// Run: node --test studio/tests/impossible_values.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync, readdirSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import {findRemedy, listImpossible} from "../web/src/impossible_values.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

const makeExampleScene = (entry) => model.buildSceneFromTemplate({...entry, example: {...entry.example, starts_with: undefined}}, "scene-1", "Example");
const change = (entry, scene, data) => model.changeSceneContent(entry, scene, {...scene.data, ...data});
const sayOf = (entry, scene) => listImpossible(entry.name, scene.data, scene.animations);

test("no example shows anything impossible", () => {
  for (const file of readdirSync(TEMPLATES_DIR).filter((name) => name.endsWith(".contract.json"))) {
    const entry = readEntry(file.replace(".contract.json", ""));
    assert.deepEqual(sayOf(entry, makeExampleScene(entry)), {}, entry.name);
  }
});

test("a file's parts add up to the file, and a part larger than its memory is said defect", () => {
  // Defect: a file of 5.2 GB was split into 2.6 GB on the card and 9.1 GB in main memory, and a part of 30 GB filled a card of 12 GB with no word.
  // Fix: the main memory takes what the card does not, and a block that holds too much says so.
  const laptop = readEntry("laptop_xray");
  const scene = makeExampleScene(laptop);
  const readShares = (one) => one.data.parts.map((part) => part.place[0].gb);
  const typeSize = (start, text) => [...text].reduce((typed, _, end) => change(laptop, typed, {model: {...typed.data.model, gb: Number(text.slice(0, end + 1))}}), start);
  assert.deepEqual(readShares(typeSize(scene, "5.2")), [2.6, 2.6]);
  assert.deepEqual(readShares(typeSize(scene, "15")), [2.6, 12.4]);
  const parts = scene.data.parts.map((part, at) => (at === 0 ? {...part, place: [{...part.place[0], gb: 3.5}]} : part));
  assert.deepEqual(readShares(change(laptop, scene, {parts})), [3.5, 8.2]);
  const pc = readEntry("pc_build");
  const full = makeExampleScene(pc);
  full.data.parts[0].place[0].gb = 30;
  assert.deepEqual(sayOf(pc, full), {"parts.0.place.0.gb": "RTX 5060 Ti holds 16 GB, and this makes 30 GB"});
  const stack = readEntry("hardware_stack");
  const used = makeExampleScene(stack);
  used.data.parts[1].place[0].gb = 9;
  assert.deepEqual(sayOf(stack, used), {"parts.0.place.0.gb":"Graphics card holds 15.9 GB, and this makes 19.9 GB"});
});

test("a box that gives more than it gets says both numbers defect", () => {
  // Defect: 90 litres left the shower, which gets 50; it said "Shower 90 litres" and its bands crossed, with no word.
  const sankey = readEntry("sankey");
  const data = {unit: "litres", nodes: [{id: "tap", name: "Tap"}, {id: "shower", name: "Shower"}, {id: "drain", name: "Drain"}],
                links: [{from: "tap", to: "shower", value: 50}, {from: "shower", to: "drain", value: 90}]};
  assert.deepEqual(listImpossible(sankey.name, data, []), {"nodes.1.name": "Shower gives 90 litres and gets only 50"});
});

test("the zones of a dial end where the dial ends defect", () => {
  // Defect: with the highest value at 50 the zones still ended at 60, 85 and 100, and the dial became a full circle.
  const gauge = readEntry("gauge");
  const scene = makeExampleScene(gauge);
  const changed = change(gauge, change(gauge, scene, {max: 5}), {max: 50});
  assert.deepEqual(changed.data.zones.map((zone) => zone.to), [30, 42.5, 50]);
  assert.deepEqual(sayOf(gauge, changed), {max: "The needle is sent to 92 in animation 2, past the highest value, 50"});
  const own = change(gauge, change(gauge, scene, {zones: [{to: 60, style: "success"}, {to: 70, style: "danger"}]}), {max: 65});
  assert.deepEqual(own.data.zones.map((zone) => zone.to), [60, 70]);
  assert.equal(sayOf(gauge, own)["zones.1.to"], "Zone 2 ends at 70, past the end of the dial at 65");
});

test("a needle sent past the dial is put right with one press defect", () => {
  // Defect: 500 typed on a dial to 100 sent the needle off the dial, and the red line named no box and no way out.
  // Fix: the line says which end it passes, and a button beside it moves that end to the furthest value.
  const gauge = readEntry("gauge");
  const scene = makeExampleScene(gauge);
  const sendTo = (value) => ({...scene, animations: scene.animations.map((animation, at) => (at === 1 ? {...animation, events: [{action: "set", targets: [value]}]} : animation))});
  assert.equal(findRemedy("gauge", scene.data, scene.animations), null);
  const high = sendTo(500);
  assert.deepEqual(findRemedy("gauge", high.data, high.animations), {label: "Raise the highest value to 500", values: {max: 500}});
  const low = sendTo(-20);
  assert.deepEqual(sayOf(gauge, low), {min: "The needle is sent to -20 in animation 2, below the lowest value, 0"});
  assert.deepEqual(findRemedy("gauge", low.data, low.animations).values, {min: -20});
});

test("a funnel's level that is larger than the one above it is said", () => {
  const funnel = readEntry("funnel");
  const scene = makeExampleScene(funnel);
  scene.data.levels[2].value = 400;
  assert.deepEqual(sayOf(funnel, scene), {"levels.2.value": "Paid is more than Added to cart above it (300), so the funnel gets wider there"});
  assert.deepEqual(listImpossible("funnel", {...scene.data, shape: "pyramid"}, []), {});
});

test("an axis grows round a dot that lies outside, and one set too short says what is missing defect", () => {
  // Defect: three of six days were not on the picture until the axis was set to 200, and an axis from 10 to 5 was taken; nothing was said.
  const scatter = readEntry("scatter");
  const scene = makeExampleScene(scatter);
  const points = [...scene.data.groups[0].points, [110, 102]];
  const grown = change(scatter, scene, {groups: [{...scene.data.groups[0], points}]});
  assert.deepEqual([grown.data.x_range, grown.data.y_range], [[0, 120], [0, 120]]);
  const below = change(scatter, scene, {groups: [{...scene.data.groups[0], points: [[-3, 5]]}]});
  assert.deepEqual(below.data.x_range, [-3, 100]);
  const short = change(scatter, scene, {x_range: [0, 60]});
  assert.deepEqual(short.data.x_range, [0, 60], "an axis the person sets stays");
  assert.deepEqual(sayOf(scatter, short), {x_range: "2 points lie outside the horizontal axis: 70, 90"});
  assert.deepEqual(sayOf(scatter, change(scatter, scene, {y_range: [100, 0]})), {y_range: "The vertical axis needs its smaller number first"});
});

test("bars of one unit are drawn on one scale defect", () => {
  // Defect: 35 thrown-away meals drew a longer bar than 240 cooked ones, since each measure had a scale of its own.
  // Fix: two measures that get the same unit share a scale, the example's two speeds from the start; with another unit each has its own.
  const bars = readEntry("bar_panels");
  const scene = makeExampleScene(bars);
  assert.equal(new Set(bars.example.data.series.map((measure) => measure.scale)).size, 1);
  assert.notEqual(bars.example.data.series[0].scale, undefined);
  const setUnits = (one, unitList) => change(bars, one, {series: one.data.series.map((measure, at) => ({...measure, unit: unitList[at]}))});
  const scalesOf = (one) => one.data.series.map((measure) => measure.scale);
  const half = setUnits(scene, ["meals", "tokens a second"]);
  assert.deepEqual(scalesOf(half), [undefined, undefined]);
  const both = setUnits(half, ["meals", "meals"]);
  assert.deepEqual(scalesOf(both), ["meals", "meals"]);
  assert.deepEqual(scalesOf(setUnits(both, ["meals", "euros"])), [undefined, undefined]);
  const own = change(bars, both, {series: both.data.series.map(({scale, ...measure}) => measure)});
  assert.deepEqual(scalesOf(change(bars, own, {note: "One week"})), [undefined, undefined], "scales set apart stay apart");
});

test("a new formula is seen whole: the example's own range goes with its curve defect", () => {
  // Defect: the example's vertical range, -4 to 4, stayed when the formula was changed, so the new curve was cut off at 4.
  const plot = readEntry("function_plot");
  const scene = makeExampleScene(plot);
  const curves = [{...scene.data.curves[0], formula: "x^2 + 3"}, scene.data.curves[1]];
  assert.equal("y_range" in change(plot, scene, {curves}).data, false);
  assert.deepEqual(change(plot, change(plot, scene, {y_range: [0, 5]}), {curves}).data.y_range, [0, 5], "a range the person set stays");
  assert.deepEqual(change(plot, scene, {x_label: "time"}).data.y_range, [-4, 4]);
});
