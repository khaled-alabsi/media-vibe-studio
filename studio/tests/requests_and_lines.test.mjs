// Requests with their answers, the messages between parties, and the lines of a terminal: what is added, moved and typed plays in the order it stands.
// Run: node --test studio/tests/requests_and_lines.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {changeSceneContent, collectTargetChoices} from "../web/src/project_model.js";
import {addBeside, addUnder, findUnderButton, joinFieldItems, listPickedChoices, moveFieldItem, readDataBoxText, sayDataBox, sayItemName, sayPickedName} from "../web/src/field_pick.js";
import {chooseTypingBox} from "../web/src/picture_typing.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const REQUEST = readEntry("request_response");
const TERMINAL = readEntry("terminal");
const makeScene = (entry, data, eventLists) => ({id: "scene-1", title: "T", template: entry.name, data, animations: eventLists.map((events) => ({words: "", mood: "calm", events}))});
const makeExample = (entry) => makeScene(entry, entry.example.data, [1, 2].map((animation) => entry.example.events.filter((event) => event.animation === animation).map(({action, targets}) => ({action, targets}))));
const listTurns = (scene) => scene.animations.map(({events}) => events.map(({action, targets}) => `${action} ${targets.join(" ")}`).join(", "));

const PARTIES = [{id: "app", label: "App"}, {id: "api", label: "API"}, {id: "db", label: "Data"}];
const MESSAGES = {parties: PARTIES, messages: [
  {id: "ask", from: "app", to: "api", request: {method: "GET", path: "/users"}, response: {status: 200, text: "OK"}},
  {id: "read", from: "api", to: "db", request: {method: "SQL", path: "SELECT"}}]};

test("a second request is sent after the first one was answered, with a request of its own defect", () => {
  // Defect: the new pair was sent between the first request and its answer, and was a copy of the first one, data and all.
  // Fix: it comes after the last action of the pair it was added beside, and starts with a plain request.
  const scene = makeExample(REQUEST);
  const made = addBeside(scene.data, "exchanges.0", "path", REQUEST.dataSchema);
  const added = made.data.exchanges[1];
  assert.deepEqual(added.request, {method: "GET", path: "/new"});
  assert.deepEqual(added.response, {status: 200, text: "OK"});
  assert.equal(made.textField, "exchanges.1.request.path", "the cursor goes into the path, which tells it apart");
  const changed = changeSceneContent(REQUEST, scene, made.data);
  assert.deepEqual(listTurns(changed), ["send order", "reply order", `send ${added.id}`, `reply ${added.id}`]);
});

test("a request and its cards are named by what they say defect", () => {
  // Defect: the buttons of an action said "order", "item" and "order.request". Fix: "POST /orders", and an answer with the request it belongs to.
  const {data} = REQUEST.example;
  assert.equal(sayItemName(REQUEST.dataSchema, data, "exchanges.0"), "POST /orders");
  const labelOf = Object.fromEntries(collectTargetChoices(REQUEST, data).map(({id, label}) => [id, label]));
  assert.equal(labelOf.order, "POST /orders");
  assert.equal(labelOf["order.request"], "POST /orders");
  assert.equal(labelOf["order.response"], "201 Created (POST /orders)");
  assert.equal(sayItemName(REQUEST.dataSchema, {messages: [{id: "m", request: {path: "Hello"}}]}, "messages.0"), "Hello", "a message with no method");
});

test("a picked card is called by its request, whichever word was clicked defect", () => {
  // Defect: the bar said "POST" after a click on the method and "/orders" after one on the path. Fix: the words of a part name the whole thing.
  const scene = makeExample(REQUEST);
  for (const box of ["request.method", "request.path", "request.body", "response.status", "response.text"]) {
    assert.equal(sayPickedName(REQUEST.dataSchema, scene, "exchanges.0", `exchanges.0.${box}`), "POST /orders", box);
  }
});

test("a message pulled higher is sent earlier, with its answer defect", () => {
  // Defect: the rows changed places and the messages were still sent in the old order. Fix: the actions follow the order of the rows.
  const scene = makeScene(REQUEST, MESSAGES, [[{action: "send", targets: ["ask"]}], [{action: "reply", targets: ["ask"]}], [{action: "send", targets: ["read"]}]]);
  const moved = moveFieldItem(scene.data, "messages.1", "messages.0", REQUEST.dataSchema);
  assert.deepEqual(listTurns(changeSceneContent(REQUEST, scene, moved)), ["send read", "send ask", "reply ask"], "and no animation is left with nothing");
  const together = makeScene(REQUEST, MESSAGES, [[{action: "send", targets: ["ask"]}, {action: "reply", targets: ["ask"]}], [{action: "send", targets: ["read"]}]]);
  assert.deepEqual(listTurns(changeSceneContent(REQUEST, together, moved)), ["send read", "send ask, reply ask"], "a message and its answer stay together");
});

test("a party is added from the client or the server, and the requests stay defect", () => {
  // Defect: with two parties the bar had no button for a third; the content's kind had to be changed in the form first.
  const scene = makeExample(REQUEST);
  assert.deepEqual(findUnderButton(REQUEST.dataSchema, scene.data, "client"), {words: "Add a party", isFull: false});
  const made = addUnder(scene.data, "server", "label", REQUEST.dataSchema);
  assert.deepEqual(made.data.parties.map(({label}) => label), ["Browser", "Shop API", "New"]);
  assert.equal(made.textField, "parties.2.label");
  assert.equal(made.data.client, undefined);
  assert.equal(made.data.exchanges, undefined);
  assert.equal(made.data.messages[0].request.path, "/orders");
  assert.deepEqual(listTurns(changeSceneContent(REQUEST, scene, made.data)), ["send order", "reply order"]);
});

test("a drawn message needs one line of words, not a method defect", () => {
  // Defect: the arrow read "New New", since a message had to be a web request. Fix: the method may stay empty.
  const joined = joinFieldItems(MESSAGES, "parties.0", "parties.2", REQUEST.dataSchema);
  assert.deepEqual(joined.messages.at(-1), {from: "app", to: "db", request: {path: "New"}, id: "app-db"});
});

test("a drawn message is sent after the row above it, the answer included defect", () => {
  // Defect: it was sent between the last message and that one's answer, though it stands under both.
  const data = {parties: PARTIES, messages: [MESSAGES.messages[0]]};
  const scene = makeScene(REQUEST, data, [[{action: "send", targets: ["ask"]}], [{action: "reply", targets: ["ask"]}]]);
  const joined = joinFieldItems(data, "parties.1", "parties.2", REQUEST.dataSchema);
  assert.deepEqual(listTurns(changeSceneContent(REQUEST, scene, joined)), ["send ask", "reply ask", "send api-db"]);
});

test("a line added between two lines is typed between them defect", () => {
  // Defect: it stood second on the screen and was typed last. Fix: it takes its place among the lines the action names.
  const scene = makeExample(TERMINAL);
  const made = addBeside(scene.data, "lines.0", "text", TERMINAL.dataSchema);
  const id = made.data.lines[1].id;
  assert.deepEqual(listTurns(changeSceneContent(TERMINAL, scene, made.data)), [`type c1 ${id} o1`, "highlight o1"]);
});

test("a line added where the lines are typed one by one is typed with the line before it defect", () => {
  // Defect: with the lines in several actions no action took the new one, so it never showed.
  const lines = [{id: "a", kind: "command", text: "ls"}, {id: "b", kind: "output", text: "x"}, {id: "c", kind: "command", text: "pwd"}];
  const scene = makeScene(TERMINAL, {lines}, [[{action: "type", targets: ["a", "b"]}], [{action: "type", targets: ["c"]}]]);
  const made = addBeside(scene.data, "lines.1", "text", TERMINAL.dataSchema);
  assert.deepEqual(listTurns(changeSceneContent(TERMINAL, scene, made.data)), [`type a b ${made.data.lines[2].id}`, "type c"]);
});

test("a line pulled above another is typed before it defect", () => {
  // Defect: the lines changed places and were typed in the old order.
  const scene = makeExample(TERMINAL);
  const [command, output] = scene.data.lines;
  assert.deepEqual(listTurns(changeSceneContent(TERMINAL, scene, {...scene.data, lines: [output, command]})), ["type o1 c1", "highlight o1"]);
});

test("a line is made an error from the bar over the picture defect", () => {
  // Defect: command, output or error stood in the form alone.
  const [choice] = listPickedChoices(TERMINAL.dataSchema, TERMINAL.example.data, "lines.0");
  assert.deepEqual([choice.path, choice.value, choice.optionList.map(({value}) => value)], ["lines.0.kind", "command", ["command", "output", "error"]]);
});

test("the data of a card is typed on the picture and under a phone's defect", () => {
  // Defect: a double-click on the data said "cannot be typed here", and the phone offered the path alone.
  const {dataSchema, example} = REQUEST;
  const box = {value: "{\n \"item\": \"mug\"\n}", type: "textarea", classList: {contains: (name) => name === "json-input"}};
  assert.equal(chooseTypingBox({fieldBox: box, textList: ["{ \"item\": \"mug\" }"], isDataPart: true}).box, box, "the part marked as the data opens its box");
  assert.equal(chooseTypingBox({fieldBox: box, textList: ["mug"]}).box, null, "no other word does");
  assert.equal(sayDataBox(dataSchema, example.data, "exchanges.0.request.body"), "{\"item\":\"mug\"}");
  assert.equal(sayDataBox(dataSchema, example.data, "exchanges.0.request.path"), undefined, "words are no data");
  assert.deepEqual(readDataBoxText("{\"item\":\"cup\"}"), {value: {item: "cup"}});
  assert.match(readDataBoxText("{\"item\":").problem, /\{"item": "mug"\}/, "half typed: it says how data is written");
  assert.match(readDataBoxText("[1, 2]").problem, /\{"item": "mug"\}/, "a list is no data with names");
  assert.deepEqual(readDataBoxText(""), {isLeftOut: true});
});
