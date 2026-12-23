// Game effects and a drawing whose parts move (pixel_fx, svg_drawing): the bar names the effect and changes its kind, a new one stands on a free place, each
// kind has words of its own beside its boxes, and a part is chosen among the drawing's own pieces.
// Run: node --test studio/tests/drawing_and_effects.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, listPickedChoices, readBoxSchema, sayItemName, sayPullHint} from "../web/src/field_pick.js";
import {offerDrawnNames} from "../web/src/drawn_names.js";
import {buildListItem} from "../web/src/new_item.js";
import {listActionChoices} from "../web/src/thing_actions.js";
import {applyMatchingRules, findSharedPlaces} from "../web/src/schema_rules.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const effects = readEntry("pixel_fx");
const effectList = effects.dataSchema.properties.effects;
const makeData = (...list) => ({effects: list.map((effect, place) => ({id: `e${place}`, ...effect}))});
const awayOf = (one, other) => [Math.abs((one.x ?? 0.5) - (other.x ?? 0.5)), Math.abs((one.y ?? 0.5) - (other.y ?? 0.5))];

test("the bar names the effect and changes its kind defect", () => {
  // Defect: the bar said "The big words" or "New", never which effect was picked, and its kind was changed in the form only.
  const data = makeData({effect: "countdown", text: "START"}, {effect: "coin_collect"}, {effect: "coin_collect"});
  assert.equal(sayItemName(effects.dataSchema, data, "effects.0"), "Countdown");
  assert.equal(sayItemName(effects.dataSchema, data, "effects.1"), "Coins 1");
  assert.equal(sayItemName(effects.dataSchema, data, "effects.2"), "Coins 2");
  const [kind] = listPickedChoices(effects.dataSchema, data, "effects.0");
  assert.equal(kind.path, "effects.0.effect");
  assert.equal(kind.optionList.length, 8);
});

test("a new effect stands on a free place, with the words the tool draws defect", () => {
  // Defect: Add put the new effect right on the picked one, with the word "New" in it.
  for (const first of [{effect: "countdown", text: "START"}, {effect: "level_up", x: 0.5, y: 0.62}, {effect: "achievement", x: 0.5, y: 0.14, text: "WIN"}]) {
    const added = addBeside(makeData(first), "effects.0", "text", effects.dataSchema).data.effects;
    const [across, down] = awayOf(added[0], added[1]);
    assert.ok(across >= 0.3 || down >= 0.25, `${JSON.stringify(added)}`);
    assert.ok(added[1].y >= 0.1 && added[1].y <= 0.9, `whole in the frame: ${added[1].y}`);
    assert.equal(added[1].text, undefined);
  }
  const data = makeData({effect: "countdown"}, {effect: "combo", y: 0.8});
  const made = buildListItem({listSchema: effectList, itemList: data.effects, exampleList: effects.example.data.effects, idWord: "effect", record: data, dataSchema: effects.dataSchema, data});
  assert.ok(data.effects.every((other) => { const [across, down] = awayOf(other, made); return across >= 0.3 || down >= 0.18; }), JSON.stringify(made));
});

test("a change of the whole screen gets no place", () => {
  const added = addBeside(makeData({effect: "glitch_wipe", part: "both"}), "effects.0", null, effects.dataSchema).data.effects[1];
  assert.equal(added.x, undefined);
  assert.equal(added.y, undefined);
});

test("two effects may stand on one place, each in its own animation", () => {
  assert.deepEqual(findSharedPlaces(makeData({effect: "countdown"}, {effect: "combo"}).effects, effectList.distinct), []);
});

test("each kind of effect has its own words beside its boxes defect", () => {
  // Defect: the number of coins stood under the help of a countdown.
  const readBox = (effect, key) => applyMatchingRules(effectList.items, {id: "a", effect}).properties[key];
  assert.match(readBox("coin_collect", "number").title, /coins/i);
  assert.match(readBox("countdown", "number").title, /start/i);
  assert.match(readBox("countdown", "text").title, /after 1/i);
  assert.match(readBox("combo", "number").title, /count/i);
  assert.deepEqual(["countdown", "combo", "coin_collect"].map((effect) => readBox(effect, "number").maximum), [3, 99, 12], "the numbers the effect can draw");
  for (const effect of ["countdown", "combo", "coin_collect"]) {
    assert.doesNotMatch(`${readBox(effect, "number").title} ${readBox(effect, "number").hint}`, new RegExp(effect === "coin_collect" ? "countdown|combo" : "coins", "i"));
  }
  assert.equal(readBoxSchema(effects.dataSchema, makeData({effect: "coin_collect"}), "effects.0.number").title, readBox("coin_collect", "number").title, "the box over the picture says the same");
  assert.equal(readBox("achievement", "text").maxLength, 12, "the box keeps its limits");
});

const drawing = readEntry("svg_drawing");
const PIECES = {part_order: ["far-foreleg", "curled-tail", "near-foreleg", "eye"]};
const offerPieces = (...nameList) => {
  const data = {src: "object:t-rex", parts: nameList.map((name, place) => ({id: `p${place}`, name}))};
  return {data, entry: offerDrawnNames(drawing, data, PIECES)};
};
const readNameBox = (entry) => entry.dataSchema.properties.parts.items.properties.name;

test("the pieces of the drawing are the choices of a part's box defect", () => {
  // Defect: the name of a part was typed without a word on what the drawing calls it, and one that matches nothing was taken.
  const {entry} = offerPieces("tail");
  assert.deepEqual(readNameBox(entry).enum, ["far foreleg", "tail", "near foreleg", "eye"], "a piece named by one of its words keeps that word");
  assert.equal(readNameBox(entry).enum_titles.tail, "Curled tail");
  assert.deepEqual(readNameBox(entry).without_piece, []);
  const lost = readNameBox(offerPieces("zzz", "leg").entry);
  assert.deepEqual(lost.without_piece, ["zzz", "leg"], "a word no piece holds, and one two pieces hold");
  assert.match(lost.enum_titles.zzz, /no such piece/);
  assert.equal(offerDrawnNames(drawing, {parts: []}, undefined), drawing, "not drawn yet");
  assert.equal(offerDrawnNames(effects, {effects: []}, PIECES), effects, "a tool that draws no names");
});

test("a new part is a piece that is not in the list yet defect", () => {
  // Defect: Add made a part called "New", which points at nothing.
  const {data, entry} = offerPieces("far foreleg", "tail");
  const listSchema = entry.dataSchema.properties.parts;
  const made = buildListItem({listSchema, itemList: data.parts, exampleList: drawing.example.data.parts, idWord: "part", record: data, dataSchema: entry.dataSchema, data});
  assert.equal(made.name, "near foreleg");
  assert.match(made.id, /^[a-z0-9_-]+$/);
  assert.equal(addBeside(data, "parts.1", "name", entry.dataSchema).data.parts[2].name, "near foreleg");
});

test("the bar changes how a part moves defect", () => {
  // Defect: rocking, lifting, growing and opening were chosen in the form of the animation only.
  const scene = {template: "svg_drawing", data: {src: "object:t-rex", parts: [{id: "tail", name: "tail"}, {id: "eye", name: "eye"}]},
                 animations: [{events: [{action: "build"}]}, {events: [{action: "hide", targets: ["eye"]}, {action: "move", targets: ["tail"], motion: "bounce"}]}]};
  const [choice, ...others] = listActionChoices(drawing, scene, 1, "parts.0");
  assert.deepEqual(others, []);
  assert.equal(choice.path, "animations.1.events.1.motion");
  assert.equal(choice.value, "bounce");
  assert.deepEqual(choice.optionList.map(({label}) => label), ["Rocks", "Lifts", "Grows", "Opens like a mouth"]);
  assert.deepEqual(listActionChoices(drawing, scene, 1, "parts.1"), [], "a part that does not move there");
  assert.deepEqual(listActionChoices(drawing, scene, 0, "parts.0"), []);
});

test("the picture to redraw is chosen as a picture, never typed as a code defect", () => {
  // Defect: the box took plain words, which stopped the scene, and had no button to choose a picture.
  const box = drawing.dataSchema.properties.src;
  assert.deepEqual(box.prefix_choices.map(({value}) => value), ["object:", "make:", "resource:"]);
  assert.equal(box.prefix_choices[0].names_from.list, "drawings");
  assert.equal(sayItemName(drawing.dataSchema, {src: "object:t-rex"}, "src"), "t-rex", "the bar never shows the code of the picture");
  assert.equal(sayItemName(drawing.dataSchema, {src: "resource:a-1.png"}, "src"), "");
  assert.ok(drawing.dataSchema.properties.parts.order_unseen);
});

test("the line under the picture says that an effect is pulled", () => {
  assert.match(sayPullHint(effects.dataSchema, makeData({effect: "combo"}), "effects.0", true), /place/);
});
