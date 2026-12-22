// A packet that passes through a stack of layers in several animations: its words, and where it stops when a layer goes.
// Run: node --test studio/tests/packet_words.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {followRules} from "../web/src/tool_rules.js";
import {changeSceneContent} from "../web/src/project_model.js";

const contract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/layer_stack.contract.json", import.meta.url), "utf8"));
const entry = {name: "layer_stack", example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};

function buildScene(...targetLists) {
  return {template: "layer_stack", data: structuredClone(contract.example.data),
          animations: [{text: "", events: [{action: "show"}]}, ...targetLists.map((targets) => ({text: "", events: [{action: "down", targets}]}))]};
}

const listTargets = (scene) => scene.animations.slice(1).map((animation) => animation.events[0]?.targets);

function changeWords(scene, place, words) {
  const changed = structuredClone(scene);
  changed.animations[place].events[0].targets[0] = words;
  return followRules(entry, scene, changed);
}

test("new words of a packet reach every later animation it goes on in defect", () => {
  // Defect: the packet's words stood in three actions, and new words in one started another packet at the top. Fix: the later ones follow.
  const scene = buildScene(["GET /home", "transport"], ["GET /home", "internet"], ["GET /home"]);
  assert.deepEqual(listTargets(changeWords(scene, 1, "POST /order")), [["POST /order", "transport"], ["POST /order", "internet"], ["POST /order"]]);
});

test("words changed in a later animation leave the packet before it as it is", () => {
  const scene = buildScene(["GET /home", "transport"], ["GET /home", "internet"], ["GET /home"]);
  assert.deepEqual(listTargets(changeWords(scene, 2, "Reply")), [["GET /home", "transport"], ["Reply", "internet"], ["Reply"]]);
  const twoPackets = buildScene(["A"], ["B"], ["A"]);
  assert.deepEqual(listTargets(changeWords(twoPackets, 1, "C")), [["C"], ["B"], ["A"]], "a packet after another one is not the same packet");
});

test("a packet stops at the layer beside the one taken away defect", () => {
  // Defect: with the layer it stopped at removed, the packet ran to the bottom without a word. Fix: it stops at the next layer.
  const scene = buildScene(["GET /home", "transport"], ["GET /home"]);
  const without = (id) => ({...scene.data, layers: scene.data.layers.filter((layer) => layer.id !== id)});
  assert.deepEqual(listTargets(changeSceneContent(entry, scene, without("transport"))), [["GET /home", "internet"], ["GET /home"]]);
  assert.deepEqual(listTargets(changeSceneContent(entry, buildScene(["GET /home", "link"]), without("link"))), [["GET /home", "internet"]], "the last layer has only the one before it");
});

test("a layer keeps its colour when another one is taken away, and can be given one defect", () => {
  // Defect: the colours belonged to the places, so taking away or adding a layer coloured every layer below it anew.
  const scene = buildScene(["GET /home"]);
  const changed = changeSceneContent(entry, scene, {...scene.data, layers: scene.data.layers.slice(1)});
  assert.deepEqual(changed.data.layers.map((layer) => layer.style), ["success", "warning", "accent"]);
  assert.equal(contract.data_schema.properties.layers.picked_choice, "style");
});
