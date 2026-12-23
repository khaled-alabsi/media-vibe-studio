// Amounts and bars changed on the picture (sankey, funnel, bar_panels, racing_bars) and the singer's bar (stage_bar): a thing keeps its colour, a new box
// has a flow, a number says whose it is, and the bar over the picture says what a pull does.
// Run: node --test studio/tests/amounts_and_bars.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, findListLimits, listPickedChoices, removeFieldItem, sayNothingMoved, sayPickedName, sayPull, sayPullHint} from "../web/src/field_pick.js";
import {changeSceneContent} from "../web/src/project_model.js";
import {isThereFromStart, listThingActions} from "../web/src/thing_actions.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const makeScene = (entry, data = entry.example.data) => ({id: "scene-1", title: "T", template: entry.name, data, animations: [{words: "", mood: "calm", events: [{action: "show"}]}]});
const [sankey, funnel, race, bars, stage, take] = ["sankey", "funnel", "racing_bars", "bar_panels", "stage_bar", "set_take"].map(readEntry);

test("a flow's box, a funnel's level and a racer keep their colour when another one goes or comes before them defect", () => {
  // Defect: the colours belonged to the places, so deleting Rent gave Food, Savings and every box after it another colour.
  // Fix: a thing whose place changed keeps the colour its place gave it, and a new one takes a colour nobody has.
  for (const [entry, listKey] of [[sankey, "nodes"], [funnel, "levels"], [race, "items"]]) {
    const {data} = entry.example;
    const three = {...data, [listKey]: [...data[listKey], {...data[listKey][1], id: "third", ...(entry === race ? {name: "Cherries"} : {name: "Third"})}].slice(0, 3)};
    const scene = makeScene(entry, three);
    const places = entry.dataSchema.properties[listKey].look_of_place.style;
    const without = changeSceneContent(entry, scene, removeFieldItem(three, `${listKey}.1`, entry.dataSchema), {isRemoval: true}).data[listKey];
    assert.equal(without[1].style, places[2], `${entry.name}: the third one keeps the third colour`);
    const added = changeSceneContent(entry, scene, addBeside(three, `${listKey}.0`, "name", entry.dataSchema).data).data[listKey];
    assert.deepEqual([added[2].style, added[3].style], [places[1], places[2]], `${entry.name}: the ones after the new one keep theirs`);
    assert.ok(!places.slice(0, 3).includes(added[1].style), `${entry.name}: the new one has a colour of its own`);
    assert.equal(listPickedChoices(entry.dataSchema, three, `${listKey}.0`)[0]?.isColour, true, `${entry.name}: the bar offers the colour`);
  }
});

test("a new box of a flow gets a flow like the box it was added beside defect", () => {
  // Defect: Add made a box with no flow, a sliver that said 0 EUR. Fix: it gets a flow from where its neighbour's comes, as large.
  const {data} = sankey.example;
  const added = (field) => changeSceneContent(sankey, makeScene(sankey), addBeside(data, field, "name", sankey.dataSchema).data).data;
  const beside = added("nodes.1");
  assert.deepEqual(beside.links.at(-1), {from: "pay", to: beside.nodes[2].id, value: 1200}, "beside Rent: also from Salary");
  const afterSource = added("nodes.0");
  assert.equal(afterSource.links.at(-1).from, "pay", "beside the box everything leaves: out of that box");
  const inForm = changeSceneContent(sankey, makeScene(sankey), {...data, nodes: [...data.nodes, {id: "new", name: "New"}]}).data;
  assert.deepEqual(inForm.links.at(-1), {from: "pay", to: "new", value: 300}, "added in the form: as the box before it");
  const kept = changeSceneContent(sankey, makeScene(sankey), {...data, links: [...data.links, {from: "rent", to: "save", value: 5}]}).data;
  assert.equal(kept.links.length, 4, "a flow added by itself brings no other");
});

test("a picked flow is called by its two ends, and a number of a bar by its measure and its row defect", () => {
  // Defect: the bar read "Size of the flow 1200", and a tapped bar on the phone showed only "167". Fix: both say whose number it is.
  assert.equal(sayPickedName(sankey.dataSchema, makeScene(sankey), "links.0", "links.0.value", sankey.actions), "Salary → Rent");
  assert.equal(sayPickedName(bars.dataSchema, makeScene(bars), "cases.0", "cases.0.values.0", bars.actions), "Reading, 3 pages");
  assert.equal(sayPull(bars.dataSchema, bars.example.data, bars.example.data, "cases.1", {"cases.1.values.1": 40}), "Writing, 11 pages set to 40");
  assert.equal(sayPull(race.dataSchema, race.example.data, race.example.data, "items.1", {"periods.1.values.b": 6}), "Bananas in 2020 set to 6");
});

test("the hint and the note say what a pull does here defect", () => {
  // Defect: "Pull it to move it" stood under a bar whose pull changes its number and under a box that moves nowhere. Fix: each list says its own.
  const hintOf = (entry, field) => sayPullHint(entry.dataSchema, entry.example.data, field, true);
  assert.equal(hintOf(race, "items.0"), "Pull it to the side to change its number.");
  assert.equal(hintOf(sankey, "nodes.0"), "Pull it onto another box to draw a flow there.");
  assert.match(hintOf(bars, "cases.0"), /number/);
  assert.match(sayNothingMoved(bars.dataSchema, bars.example.data, "cases.0", true), /^Nothing changed\. Pull a bar/);
  assert.match(findListLimits(race.dataSchema, race.example.data, "items.0").orderUnseen, /biggest/i, "a race has no order to change");
});

test("a thing that comes in with all the others has its turn, it does not come in later defect", () => {
  // Defect: a box on the picture since animation 1 read "Comes in animation 2". Fix: where `show` brings everything, the button speaks of its turn.
  assert.equal(isThereFromStart(sankey, "nodes.1"), true);
  assert.equal(isThereFromStart(race, "items.1"), true);
  assert.equal(isThereFromStart(bars, "cases.1"), false, "its rows come in one by one");
});

test("a new stage photo waits for its picture, with the camera in its middle defect", () => {
  // Defect: Add wrote "New" as the photo's file and four zeros, and the scene could not be drawn. Fix: no file yet, the points in the photo's middle.
  const {data, field} = addBeside(stage.example.data, "shots.0", "shots.0.src".split(".").pop(), stage.dataSchema);
  assert.deepEqual([field, data.shots[1]], ["shots.1", {src: "", from: {x: 0.5, y: 0.5}, to: {x: 0.5, y: 0.5}}]);
});

test("the song and the name are moved to another animation from the picture defect", () => {
  // Defect: the song and the name had no "In animation N". Fix: each is offered its own print.
  const scene = {...makeScene(stage), animations: [{words: "", mood: "calm", events: [{action: "print", targets: ["song"]}]}]};
  const wordsOf = (field) => listThingActions(stage, scene, 0, field).map(({action, target, isOn}) => [action, target, isOn]);
  assert.deepEqual([wordsOf("song"), wordsOf("name")], [[["print", "song", true]], [["print", "name", false]]]);
});

test("a new row of the clapperboard has no label of its neighbour's defect", () => {
  // Defect: Add wrote "Name" a second time. Fix: a row may have no label, and a new one starts without.
  const {data} = addBeside(take.example.data, "rows.1", "text", take.dataSchema);
  assert.deepEqual([data.rows[2].text, data.rows[2].label], ["New", undefined]);
});
