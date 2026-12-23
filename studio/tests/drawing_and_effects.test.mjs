// Game effects and a drawing whose parts move (pixel_fx, svg_drawing): the bar names the effect and changes its kind, a new one stands on a free place, each
// kind has words of its own beside its boxes, and a part is chosen among the drawing's own pieces.
// Run: node --test studio/tests/drawing_and_effects.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, listPickedChoices, readBoxSchema, sayItemName, sayPullHint} from "../web/src/field_pick.js";
import {buildListItem} from "../web/src/new_item.js";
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
  for (const effect of ["countdown", "combo", "coin_collect"]) {
    assert.doesNotMatch(`${readBox(effect, "number").title} ${readBox(effect, "number").hint}`, new RegExp(effect === "coin_collect" ? "countdown|combo" : "coins", "i"));
  }
  assert.equal(readBoxSchema(effects.dataSchema, makeData({effect: "coin_collect"}), "effects.0.number").title, readBox("coin_collect", "number").title, "the box over the picture says the same");
  assert.equal(readBox("achievement", "text").maxLength, 12, "the box keeps its limits");
});

test("the line under the picture says that an effect is pulled", () => {
  assert.match(sayPullHint(effects.dataSchema, makeData({effect: "combo"}), "effects.0", true), /place/);
});
