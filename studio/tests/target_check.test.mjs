// An action that names an id the content no longer holds is found. Run: node --test studio/tests/target_check.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {findMissingTargets} from "../web/src/target_check.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates");

const ENTRY = {ids: {cell: "cells[].id", sentence: "sentences[].id"}};
const animation = (events) => ({words: "", mood: "calm", events});

test("a target the content holds is not missing, one it no longer holds is, with its animation and action defect", () => {
  // Seen: after the content was replaced, an animation still named `wir`, and nothing on the page showed it.
  const scene = {data: {cells: [{id: "a"}, {id: "b"}], sentences: [{id: "rule"}]},
                 animations: [animation([{action: "write", targets: ["wir"]}, {action: "write", targets: ["a", "rule"]}]),
                         animation([{action: "mark", targets: ["b", "sum"]}, {action: "show", targets: []}])]};

  assert.deepEqual(findMissingTargets(ENTRY, scene), [{animationIndex: 0, eventIndex: 0, action: "write", id: "wir", hasButtons: true},
                                                      {animationIndex: 1, eventIndex: 0, action: "mark", id: "sum", hasButtons: true}]);
});

// Defect: a scene with an edge (`laptop->router`), a card (`order.request`), a stop number or a packet text was listed
// under Problems as "names X, which the content no longer holds", though d2v accepts every one of them. Fix: the ids
// of the contracts' edge, card, step and nested forms are read from the data, and an action whose targets the contract
// writes as a typed list, or a tool with an id kind only words describe, is not checked.
test("an edge, a card, a nested id and a typed action target are not missing defect", () => {
  const edgeEntry = {ids: {node: "nodes[].id", edge: "edges[].from->to"}, actions: {show: {targets: "node or edge ids"}}};
  const edgeScene = {data: {nodes: [{id: "a"}, {id: "b"}], edges: [{from: "a", to: "b"}]},
                     animations: [animation([{action: "show", targets: ["a", "a->b", "b->a"]}])]};
  assert.deepEqual(findMissingTargets(edgeEntry, edgeScene).map((missing) => missing.id), ["b->a"]);

  const cardEntry = {ids: {exchange: "exchanges[].id", card: "exchanges[].id.request|response"},
                     actions: {highlight: {targets: "<exchange id>.request or <exchange id>.response"}}};
  const cardScene = {data: {exchanges: [{id: "order"}]}, animations: [animation([{action: "highlight", targets: ["order.request", "order.cart"]}])]};
  assert.deepEqual(findMissingTargets(cardEntry, cardScene).map((missing) => missing.id), ["order.cart"]);

  const stepEntry = {ids: {cell: "cells[].id", step: "cells[].id:chart|plot"}, actions: {write: {targets: "cell ids"}}};
  const stepScene = {data: {cells: [{id: "a"}]}, animations: [animation([{action: "write", targets: ["a", "a:2", "b:2"]}])]};
  assert.deepEqual(findMissingTargets(stepEntry, stepScene).map((missing) => missing.id), ["b:2"]);

  const treeEntry = {ids: {node: "root..id"}, actions: {show: {targets: "node ids"}}};
  const treeScene = {data: {root: {id: "r", children: [{id: "c1", children: [{id: "c2"}]}]}}, animations: [animation([{action: "show", targets: ["r", "c2", "zz"]}])]};
  assert.deepEqual(findMissingTargets(treeEntry, treeScene).map((missing) => missing.id), ["zz"]);

  const slotEntry = {ids: {frame: "frames[].id"}, actions: {highlight: {targets: "frame, slot or object ids"}}};
  const slotScene = {data: {frames: [{id: "main", slots: [{id: "who"}]}]}, animations: [animation([{action: "highlight", targets: ["main", "who", "nobody"]}])]};
  assert.deepEqual(findMissingTargets(slotEntry, slotScene).map((missing) => missing.id), ["nobody"]);

  const typedEntry ={ids: {layer: "layers[].id"}, actions: {down: {targets: "[packet text], or [packet text, layer id]"}}};
  const typedScene = {data: {layers: [{id: "app"}]}, animations: [animation([{action: "down", targets: ["GET /home", "app"]}])]};
  assert.deepEqual(findMissingTargets(typedEntry, typedScene), []);

  const numberEntry = {ids: {stop: "stop numbers, 1 to the number of stops"}, actions: {light: {targets: "stop number"}}};
  const numberScene = {data: {stops: [{label: "x"}]}, animations: [animation([{action: "light", targets: [1]}])]};
  assert.deepEqual(findMissingTargets(numberEntry, numberScene), []);
});

test("a tool that names no kind of id has no target to miss, and content emptied of ids misses every target", () => {
  const scene = {data: {}, animations: [animation([{action: "show", targets: ["anything"]}])]};

  assert.deepEqual(findMissingTargets({ids: {}}, scene), []);
  assert.deepEqual(findMissingTargets(ENTRY, scene), [{animationIndex: 0, eventIndex: 0, action: "show", id: "anything", hasButtons: false}]);   // no id to choose from: only the typed box
});

// Defect: a scene whose `show` named a shape (fan) beside a part (grid) was listed under Problems as naming a target the content no
// longer holds, since the action's fixed names (the parts) were checked alone. Fix: the ids of the kind `target_ids` names count too.
test("an action with fixed names and ids of a kind takes both, and misses an id of neither defect", () => {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, "transform_plane.contract.json"), "utf8"));
  const plane = {name: "transform_plane", ids: contract.ids, actions: contract.actions, example: contract.example};
  const data = {...contract.example.data, shapes: [{id: "fan", kind: "fan", count: 15, radius: 1}]};
  const scene = {data, animations: [animation([{action: "show", targets: ["grid", "fan"]}, {action: "show", targets: ["nothing"]}, {action: "hide", targets: ["fan", "eigen"]}])]};

  assert.deepEqual(findMissingTargets(plane, scene), [{animationIndex: 0, eventIndex: 1, action: "show", id: "nothing", hasButtons: true}]);
});

// Defect: an agenda action lighting stop 9 of 4, an atom action naming shell 4 of 3 and a bits action flipping bit 8 of 8
// were listed nowhere (these tools name their ids in words), and the picture went empty. Fix: an action whose contract has
// `target_numbers` is checked against the numbers the content gives.
test("a number an action names that the content lacks is missing, for tools that name their ids in words defect", () => {
  const read = (name) => {
    const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
    return {name, ids: contract.ids, actions: contract.actions, example: contract.example};
  };
  const agenda = read("agenda");
  const agendaScene = {data: agenda.example.data, animations: [animation([{action: "light", targets: [2]}]), animation([{action: "light", targets: [9]}])]};
  assert.deepEqual(findMissingTargets(agenda, agendaScene), [{animationIndex: 1, eventIndex: 0, action: "light", id: "9", hasButtons: true}]);
  const atom = read("atom");
  const atomScene = {data: atom.example.data, animations: [animation([{action: "highlight", targets: [1, 4]}, {action: "add", targets: [3]}])]};
  assert.deepEqual(findMissingTargets(atom, atomScene), [{animationIndex: 0, eventIndex: 0, action: "highlight", id: "4", hasButtons: true}]);
  const bits = read("bits");
  const bitsScene = {data: bits.example.data, animations: [animation([{action: "flip", targets: [0, 7]}, {action: "flip", targets: [8]},
                                                            {action: "set", targets: [9, 1]}, {action: "shift", targets: ["left", 1]}])]};
  assert.deepEqual(findMissingTargets(bits, bitsScene), [{animationIndex: 0, eventIndex: 1, action: "flip", id: "8", hasButtons: true},
                                                          {animationIndex: 0, eventIndex: 2, action: "set", id: "9", slotTitle: "Bit"}],
                   "a set's place is a choice of the bits, so a bit the content lacks is missing, named by its box; its value is not checked");
});
