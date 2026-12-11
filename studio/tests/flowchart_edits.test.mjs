// A flowchart edited in the form stays drawable: a box added under the list is joined after the last one, and a new
// "show" action with nothing chosen shows everything.
// Run: node --test studio/tests/flowchart_edits.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {buildNewAction, changeSceneContent, sayEmptiedAnimations} from "../web/src/project_model.js";
import {joinFieldItems} from "../web/src/field_pick.js";

const contract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/flowchart.contract.json", import.meta.url), "utf8"));
const entry = {name: "flowchart", example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
const data = {nodes: [{id: "a", label: "Order"}, {id: "b", label: "Pay"}], edges: [{from: "a", to: "b"}]};
const scene = {id: "scene-1", title: "T", template: "flowchart", data, animations: [{words: "", mood: "calm", events: []}]};

test("a box added in the form is joined after the last one defect", () => {
  // Defect: ten allowed boxes, six of them joined to nothing, made a chart too large to draw.
  const added = changeSceneContent(entry, scene, {...data, nodes: [...data.nodes, {id: "c", label: "Ship"}]});
  assert.deepEqual(added.data.edges, [{from: "a", to: "b"}, {from: "b", to: "c"}]);
  const alreadyJoined = {nodes: [...data.nodes, {id: "c", label: "Ship"}], edges: [{from: "a", to: "b"}, {from: "a", to: "c"}]};
  assert.deepEqual(changeSceneContent(entry, scene, alreadyJoined).data.edges, alreadyJoined.edges, "a joined box gets no second arrow");
});

test("a new show action starts with nothing chosen, which shows everything defect", () => {
  // Defect: "+ Action" chose the first box alone, and a chart with nothing chosen was a black picture.
  assert.match(contract.actions.show.targets, /or none for all$/);
  assert.deepEqual(buildNewAction("show", contract.actions.show.targets, ["a", "b"]), {action: "show", targets: []});
});

test("a box dropped on a box draws an arrow between them and moves neither defect", () => {
  // Defect: the drop reordered the list, which rearranged the whole chart, and nothing on the picture joined two boxes.
  const three = {nodes: [...data.nodes, {id: "c", label: "Ship"}], edges: [{from: "a", to: "b"}]};
  assert.deepEqual(joinFieldItems(three, "nodes.1", "nodes.2", contract.data_schema), {...three, edges: [{from: "a", to: "b"}, {from: "b", to: "c"}]});
  assert.equal(joinFieldItems(three, "nodes.0", "nodes.1", contract.data_schema), three, "an arrow already there is not drawn twice");
  assert.equal(joinFieldItems({slices: [{}, {}]}, "slices.0", "slices.1", {properties: {slices: {}}}), null, "a list nothing joins is reordered instead");
});

test("an arrow drawn from a decision starts as its yes, the next as its no defect", () => {
  // Defect: both ways out of a decision were bare grey arrows, so the chart did not say which was which.
  const chart = {nodes: [{id: "q", label: "Paid?", shape: "decision"}, {id: "a", label: "Ship"}, {id: "b", label: "Remind"}], edges: []};
  const yes = joinFieldItems(chart, "nodes.0", "nodes.1", contract.data_schema);
  assert.deepEqual(yes.edges, [{from: "q", to: "a", label: "yes", colour: "success"}]);
  const both = joinFieldItems(yes, "nodes.0", "nodes.2", contract.data_schema);
  assert.deepEqual(both.edges[1], {from: "q", to: "b", label: "no", colour: "danger", dashed: true});
});

test("a removal that leaves an animation with nothing to do is said defect", () => {
  const before = {...scene, animations: [{words: "", events: [{action: "show", targets: ["a"]}]}, {words: "", events: [{action: "show", targets: ["b"]}]}]};
  const after = {...before, animations: [before.animations[0], {words: "", events: []}]};
  assert.equal(sayEmptiedAnimations({scenes: [before]}, {scenes: [after]}), "Animation 2 now does nothing");
  assert.equal(sayEmptiedAnimations({scenes: [before]}, {scenes: [before]}), "");
});
