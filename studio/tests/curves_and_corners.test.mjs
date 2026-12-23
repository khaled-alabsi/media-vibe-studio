// A plot of curves and the four corners of a table (function_plot, matrix): the written formula says what the curve is, a new curve is seen beside
// the old one, a bell curve has a middle and a width, a picked curve offers its tangent, and a corner is lit on the picture.
// Run: node --test studio/tests/curves_and_corners.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, sayNothingMoved, sayPullHint} from "../web/src/field_pick.js";
import {buildListItem} from "../web/src/new_item.js";
import {removeStep, sayStep} from "../web/src/picked_step.js";
import {changeSceneContent} from "../web/src/project_model.js";
import {listThingActions, toggleThingAction} from "../web/src/thing_actions.js";
import {followRules, sayRuleChange} from "../web/src/tool_rules.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, hint: contract.hint, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const plot = readEntry("function_plot");
const makeScene = (entry, {data, events} = entry.example) => {
  const count = Math.max(...events.map((event) => event.animation));
  return {id: "scene-1", title: "T", template: entry.name, data, animations: Array.from({length: count}, (_, place) => (
    {words: "", mood: "calm", events: events.filter((event) => event.animation === place + 1).map(({animation, ...event}) => event)}))};
};
const bellCard = plot.example.other_cards[0];
const writeCurve = (data, at, values) => ({...data, curves: data.curves.map((curve, place) => (place === at ? {...curve, ...values} : curve))});
const change = (before, data) => followRules(plot, before, changeSceneContent(plot, before, data));

test("the written formula goes when the curve gets another one defect", () => {
  // Defect: "2 sin x" stayed written beside a curve of 10x, so the video said something false. Fix: words written for the old formula go with it.
  const before = makeScene(plot);
  const after = change(before, writeCurve(before.data, 1, {formula: "10x"}));
  assert.equal(after.data.curves[1].formula_text, undefined);
  assert.equal(sayRuleChange(before, after), "The written formula follows the new one.");
  const worded = change(before, writeCurve(before.data, 1, {formula: "10x", formula_text: "ten x"}));
  assert.equal(worded.data.curves[1].formula_text, "ten x", "words given together with the formula stay");
  const renamed = change(before, writeCurve(before.data, 1, {label: "s(x)"}));
  assert.equal(renamed.data.curves[1].formula_text, "2 sin x");
});

test("the card of the bell curve holds a middle and a width, and the shading follows them defect", () => {
  // Defect: the middle stood in the formula and in the written words, and the shading stayed where it was. Fix: three numbers, and the shading
  // keeps its distance from the middle in widths.
  assert.deepEqual(bellCard.data.curves[0].bell, {middle: 50, width: 15, total: 100});
  const before = makeScene(plot, bellCard);
  const moved = change(before, writeCurve(before.data, 0, {bell: {middle: 60, width: 10, total: 100}}));
  assert.deepEqual(moved.animations[1].events[0].targets, ["bell", 50, 70]);
  assert.equal(moved.data.y_range, undefined, "the example's height no longer fits a narrower bell");
});

test("a new curve is seen beside the one it was added from defect", () => {
  // Defect: Add put the same curve exactly on the old one. Fix: it is the old one moved up, or a bell moved by one width, in a colour of its own.
  const made = addBeside(plot.example.data, "curves.1", "label", plot.dataSchema).data.curves[2];
  assert.equal(made.formula, "2*sin(x) + 2");
  assert.equal(made.formula_text, undefined);
  assert.equal(made.style, undefined);
  const twice = addBeside({...plot.example.data, curves: [{id: "f", label: "f", formula: "x^2 + 2", style: "danger"}]}, "curves.0", "label", plot.dataSchema).data.curves[1];
  assert.equal(twice.formula, "x^2 + 4");
  assert.equal(twice.style, undefined, "it takes a colour nobody has");
  const bell = addBeside(bellCard.data, "curves.0", "label", plot.dataSchema).data.curves[1];
  assert.deepEqual(bell.bell, {middle: 65, width: 15, total: 100});
});

test("a removed curve leaves the others their colours, and the order says nothing defect", () => {
  // Defect: "Move earlier" on a curve only swapped the colours, and a deleted curve recoloured the others. Fix: each keeps its colour.
  const {curves} = plot.dataSchema.properties;
  assert.deepEqual(Object.keys(curves.look_of_place), ["style"]);
  assert.equal(curves.picked_choice, "style");
  assert.ok(curves.order_unseen);
  const before = makeScene(plot);
  const after = changeSceneContent(plot, before, {...before.data, curves: before.data.curves.slice(1)}, {isRemoval: true});
  assert.equal(after.data.curves[0].style, "secondary");
});

test("a picked curve offers a point, its tangent and its area defect", () => {
  // Defect: the bar's menu of a curve lacked every action that needs a place on the axis. Fix: they come with places inside the plot.
  const scene = makeScene(plot);
  const actionList = listThingActions(plot, scene, 1, "curves.1");
  for (const action of ["trace", "tangent", "slide", "area"]) {
    assert.ok(actionList.some((each) => each.action === action && !each.isOn), action);
  }
  assert.ok(listThingActions(plot, scene, 4, "curves.0").find((each) => each.action === "tangent").isOn, "animation 5 shows the tangent of f");
  assert.equal(listThingActions(plot, scene, 4, "curves.1").find((each) => each.action === "tangent").isOn, false, "and none of g");
  const event = toggleThingAction(plot, scene, 1, "curves.1", "area").animations[1].events.at(-1);
  assert.equal(event.action, "area");
  const [id, from, to] = event.targets;
  assert.ok(id === "g" && from > -2.6 && to < 2.6 && from < to, JSON.stringify(event));
  assert.equal(toggleThingAction(plot, scene, 4, "curves.0", "tangent").animations[4].events.some((each) => each.action === "tangent"), false);
});

test("what an action draws on a curve has a name and a bin defect", () => {
  // Defect: the bar over the shading under a curve said "This item" and could not take it away.
  const scene = makeScene(plot, bellCard);
  assert.equal(sayStep(plot.dataSchema, scene, "animations.1.events.0", plot.actions), "Shading under people");
  assert.equal(removeStep(scene, "animations.1.events.0", plot.actions).animations.flatMap((animation) => animation.events).some((event) => event.action === "area"), false);
});

const corners = readEntry("matrix");

test("all four corners have a name box that stands open, and any of them is lit from its bar defect", () => {
  // Defect: the two lower corners had no name, their boxes were folded away, and the bar of a corner could not light it.
  const fieldDict = corners.dataSchema.properties.quadrants.properties;
  assert.deepEqual(Object.keys(corners.example.data.quadrants).sort(), Object.keys(fieldDict).sort());
  assert.ok(Object.values(fieldDict).every((field) => field.stands_open === true));
  const scene = makeScene(corners);
  for (const corner of ["top_right", "bottom_left", "bottom_right"]) {
    const light = listThingActions(corners, scene, 2, `quadrants.${corner}`).find((each) => each.action === "highlight");
    assert.equal(light?.isOn, false, corner);
    assert.ok(toggleThingAction(corners, scene, 2, `quadrants.${corner}`, "highlight").animations[2].events.some((event) => event.targets?.includes(corner)), corner);
  }
  assert.equal(listThingActions(corners, scene, 2, "quadrants.top_left").find((each) => each.action === "highlight").isOn, true);
});

test("a new item is called New by the form as by the bar defect", () => {
  // Defect: the form's Add brought the example's "Add a cache" back into a table the person had made their own.
  const {items: listSchema} = corners.dataSchema.properties;
  const add = (itemList) => buildListItem({listSchema, itemList, exampleList: corners.example.data.items, idWord: "item", record: {items: itemList},
                                           dataSchema: corners.dataSchema, data: {...corners.example.data, items: itemList}});
  const own = {id: "cache", text: "Call the bank", x: 0.2, y: 0.8};
  assert.equal(add([own]).text, "New");
  assert.equal(add([]).text, "New");
  assert.equal(add([own, {id: "item", text: "New", x: 0.5, y: 0.5}]).text, "New 2");
  assert.equal(addBeside({...corners.example.data, items: [own]}, "items.0", "text", corners.dataSchema).data.items[1].text, "New");
});

test("a thing with nothing to type is not said to be typed defect", () => {
  // Defect: a pull that moved nothing said "double-click it to type another" of a curve, whose line holds no words.
  const data = bellCard.data;
  assert.doesNotMatch(sayNothingMoved(plot.dataSchema, data, "animations.1.events.0", false, false), /double-click/);
  assert.match(sayNothingMoved(plot.dataSchema, data, "animations.1.events.0", false, true), /double-click/);
  assert.match(sayPullHint(plot.dataSchema, data, "curves.0", true), /middle/);
});
