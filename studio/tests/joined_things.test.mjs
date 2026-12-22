// Two devices, or two parties, are joined by pulling one onto the other on the picture.
// Run: node --test studio/tests/joined_things.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {changeSceneContent} from "../web/src/project_model.js";
import {joinFieldItems, sayDrop} from "../web/src/field_pick.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const makeScene = (template, data, eventLists) => ({id: "scene-1", title: "T", template, data, animations: eventLists.map((events) => ({words: "", mood: "calm", events}))});

test("a device pulled onto a device gets a link that is drawn defect", () => {
  // Defect: the two devices changed places, and a link was made only in the form.
  // Fix: the drop adds the link, and the action that brings in the later device draws it, also when it is the scene's first link.
  const entry = readEntry("isometric");
  const data = {tiles: [{id: "a", label: "Phone", object: "phone"}, {id: "b", label: "Server", object: "server"}]};
  const joined = joinFieldItems(data, "tiles.0", "tiles.1", entry.dataSchema);
  assert.deepEqual(joined.links, [{from: "a", to: "b"}]);
  assert.equal(sayDrop(entry.dataSchema, data, joined, "tiles.0"), "Link from Phone to Server added");
  const scene = makeScene("isometric", data, [[{action: "show", targets: ["a"]}], [{action: "show", targets: ["b"]}], [{action: "highlight", targets: ["a"]}]]);
  const changed = changeSceneContent(entry, scene, joined);
  assert.deepEqual(changed.animations.map(({events}) => events[0].targets), [["a"], ["b", "a->b"], ["a"]]);
  assert.equal(joinFieldItems(joined, "tiles.0", "tiles.1", entry.dataSchema), joined, "a link already there is not made twice");
  assert.equal(joinFieldItems(joined, "tiles.1", "tiles.0", entry.dataSchema), joined, "nor back, where it would look the same");
});

test("a party pulled onto a party sends it a message, as often as it is pulled defect", () => {
  // Defect: the parties changed places, and a message was made only in the form, where its name, its method and its path are three boxes.
  // Fix: the drop adds the message with words to type over and a name of its own, and an animation that sends it.
  const entry = readEntry("request_response");
  const data = {parties: [{id: "app", label: "App"}, {id: "api", label: "API"}, {id: "db", label: "Data"}],
                messages: [{id: "ask", from: "app", to: "api", request: {method: "GET", path: "/users"}}]};
  const once = joinFieldItems(data, "parties.1", "parties.2", entry.dataSchema);
  assert.deepEqual(once.messages[1], {from: "api", to: "db", request: {method: "New", path: "New"}, id: "api-db"});
  const twice = joinFieldItems(once, "parties.1", "parties.2", entry.dataSchema);
  assert.equal(twice.messages[2].id, "api-db-2");
  const changed = changeSceneContent(entry, makeScene("request_response", data, [[{action: "send", targets: ["ask"]}]]), once);
  assert.deepEqual(changed.animations.flatMap(({events}) => events), [{action: "send", targets: ["ask"]}, {action: "send", targets: ["api-db"]}]);
  const withParty = changeSceneContent(entry, makeScene("request_response", data, [[{action: "send", targets: ["ask"]}]]),
                                       {...data, parties: [...data.parties, {id: "log", label: "Log"}]});
  assert.deepEqual(withParty.data.messages, data.messages, "a new party starts without a message");
});
