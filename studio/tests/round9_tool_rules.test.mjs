// Features: the form's rules of round 9 (layer stack, linked list, map, matrix): the places of an action's targets that are texts, words,
// numbers or the positions of a list at that moment, the actions a content offers, a list that follows a box a rule reads, the places a
// new item starts at, the names a box knows, and the form's words for a target the content lost.
// Run: node --test studio/tests/round9_tool_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import * as rules from "../web/src/schema_rules.js";
import * as problem from "../web/src/form_problem.js";
import {findMissingTargets, sayMissingTarget} from "../web/src/target_check.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates");

// Give me a tool as the studio's catalogue gives it, read from the tool's own contract file.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

const layerStack = readEntry("layer_stack");
const linkedList = readEntry("linked_list");
const map = readEntry("map");
const matrix = readEntry("matrix");

test("a place of an action's targets is an id, fixed words, a text, a value, a number or a position, and a place with none of these is no place defect", () => {
  // Defect: the layer stack's packet text and layer were one typed list, so the layer button wrote an id into the text; no place could be a text,
  // a number or a node. Fix: `target_slots` places hold one kind each, and a half-written place shows nothing.
  assert.deepEqual(["ids", "names", "text", "value", "number", "positions", null],
                   [{ids: "layer"}, {names: ["a", "b"]}, {text: 12}, {value: true}, {number: {minimum: 0, maximum: 1}}, {positions: {list: "values"}}, {title: "x"}]
                     .map((slot) => model.readSlotKind(slot)));
  assert.equal(model.readSlotKind({text: 0}), null, "a text of no characters");
  assert.equal(model.readSlotKind({positions: {from: 0}}), null, "positions of no list");
  assert.deepEqual(model.listTargetSlots(layerStack, "down").map((slot) => [slot.title, model.readSlotKind(slot)]), [["Packet text", "text"], ["Stops at layer", "ids"]]);
  assert.deepEqual(model.listTargetSlots(matrix, "move").map((slot) => model.readSlotKind(slot)), ["ids", "number", "number"]);
  assert.deepEqual(model.listTargetSlots({actions: {x: {target_slots: [{title: "A", text: 3}, {title: "B"}]}}}, "x"), [], "one place with no kind drops the whole key");
  assert.deepEqual(model.listTargetSlots(layerStack, "show"), [], "an action with no places");
});

test("a packet keeps a comma in its text, a layer may be left out, and a new packet starts with the example's words defect", () => {
  // Defect: a comma in a packet's text split it in two targets and the scene stopped; the layer button wrote the layer's id as the text.
  // Fix: each place is its own value, the text starts as its `default`, the last place of ids may be left out.
  const slotList = model.listTargetSlots(layerStack, "down");
  const choiceList = model.collectTargetChoices(layerStack, layerStack.example.data);
  assert.deepEqual(model.arrangeTargetsInSlots(slotList, choiceList, []), ["Message"], "no target: the default text and no layer");
  assert.deepEqual(model.arrangeTargetsInSlots(slotList, choiceList, undefined), ["Message"], "targets missing");
  assert.deepEqual(model.changeSlotTarget(slotList, choiceList, ["Message"], 0, "GET /a, b"), ["GET /a, b"], "the comma stays in the text");
  assert.deepEqual(model.changeSlotTarget(slotList, choiceList, ["GET /a, b"], 1, "internet"), ["GET /a, b", "internet"]);
  assert.deepEqual(model.changeSlotTarget(slotList, choiceList, ["GET /a, b", "internet"], 1, ""), ["GET /a, b"], "an emptied layer is left out");
  const previous = model.listTargetSlots(layerStack, "up");
  assert.deepEqual(model.arrangeTargetsInSlots(slotList, choiceList, ["Hi", "link"], {previousSlotList: previous}), ["Hi", "link"], "the same places carry over to the other action");
  assert.deepEqual(model.arrangeTargetsInSlots(slotList, choiceList, ["Hi", "gone"], {previousSlotList: previous}), ["Hi"], "a layer the content lacks is dropped");
  assert.deepEqual(model.arrangeEventTargets(layerStack, layerStack.example.data, {action: "up", targets: ["GET /home", "transport"]}, [], "down").targets,
                   ["GET /home", "transport"], "a change from down to up keeps the text and the layer");
});

test("a value is held by its kind: an id the content has, a fixed word, a text, a number in its range, a position the list has defect", () => {
  // Defect: only ids could be checked, so a text, a number and a node were never marked. Fix: `isSlotValueHeld` checks each kind.
  const choiceList = model.collectTargetChoices(layerStack, layerStack.example.data);
  const [text, layer] = model.listTargetSlots(layerStack, "down");
  assert.equal(model.isSlotValueHeld(layer, "transport", choiceList), true);
  assert.equal(model.isSlotValueHeld(layer, "there", choiceList), false, "a layer the content lacks");
  assert.equal(model.isSlotValueHeld(text, "GET /a, b", choiceList), true);
  assert.equal(model.isSlotValueHeld(text, "", choiceList), false, "an empty text");
  assert.equal(model.isSlotValueHeld(text, undefined, choiceList), false, "a missing value");
  const [, x] = model.listTargetSlots(matrix, "move");
  assert.equal(model.isSlotValueHeld(x, 0.5, []), true);
  assert.equal(model.isSlotValueHeld(x, 2, []), false, "past the range");
  assert.equal(model.isSlotValueHeld(x, Number.NaN, []), false);
  assert.equal(model.isSlotValueHeld(x, "0.5", []), false, "a text where a number is wanted");
  const [arrow, node] = model.listTargetSlots(linkedList, "point");
  assert.equal(model.isSlotValueHeld(arrow, "head", []), true);
  assert.equal(model.isSlotValueHeld(arrow, "tail", []), false);
  assert.equal(model.isSlotValueHeld(node, 2, [], [0, 1, 2]), true);
  assert.equal(model.isSlotValueHeld(node, 3, [], [0, 1, 2]), false, "a position past the end");
  assert.equal(model.isSlotValueHeld(node, null, [], [0, 1, 2]), true, "no node is held where the place may be none");
  assert.equal(model.isSlotValueHeld(model.listTargetSlots(linkedList, "remove")[0], null, [], [0]), false, "a remove names a node");
});

test("a linked list's positions are counted at the moment the action plays, after the earlier inserts and removes defect", () => {
  // Defect: `remove` and `point` took typed positions with no range, and `highlight` offered no node, so a position past the end stopped the scene.
  // Fix: the positions are the list's length after the events before it (`changed_by`), one more after the last for an insert.
  const data = linkedList.example.data;       // 4 nodes
  assert.deepEqual(model.listSlotPositionLists(linkedList, "remove", data), [[0, 1, 2, 3]]);
  assert.deepEqual(model.listSlotPositionLists(linkedList, "insert", data), [[0, 1, 2, 3, 4], []], "a new place may be past the last node");
  assert.deepEqual(model.listSlotPositionLists(linkedList, "remove", data, [{action: "insert"}]), [[0, 1, 2, 3, 4]], "after an insert");
  assert.deepEqual(model.listSlotPositionLists(linkedList, "remove", data, [{action: "remove"}, {action: "remove"}, {action: "remove"}, {action: "remove"}, {action: "remove"}]),
                   [[]], "never below none");
  assert.deepEqual(model.listTargetNumbers(linkedList, "highlight", data, [{action: "insert"}, {action: "remove"}, {action: "remove"}]), [0, 1, 2]);
  assert.deepEqual(model.listTargetNumbers(linkedList, "done", data), [0, 1, 2, 3], "no earlier action: the list as written");
  assert.deepEqual(model.listTargetNumbers(linkedList, "highlight", {values: []}), [], "an empty list");
  assert.deepEqual(model.listTargetNumbers(linkedList, "highlight", undefined), [], "no content");
  assert.deepEqual(model.listSlotPositionLists(linkedList, "remove", {values: [1]}, [{action: "show"}]), [[0]], "an action that changes nothing counts for nothing");
  const slotList = model.listTargetSlots(linkedList, "insert");
  assert.deepEqual(model.arrangeTargetsInSlots(slotList, [], [], {positionLists: [[0, 1, 2, 3, 4], []]}), [4, "new"], "a new insert starts after the last node");
  assert.deepEqual(model.changeSlotTarget(slotList, [], [4, "new"], 1, 9, {positionLists: [[0, 1, 2, 3, 4], []]}), [4, 9], "a number stays a number");
  const pointList = model.listTargetSlots(linkedList, "point");
  assert.deepEqual(model.changeSlotTarget(pointList, [], ["head", 2], 1, null, {positionLists: [[], [0, 1]]}), ["head", null], "none is saved as null");
  assert.deepEqual(model.arrangeTargetsInSlots(pointList, [], [], {positionLists: [[], []]}), ["head", null], "an empty list: none");
});

test("a target that names what the content lost is told by its action, its animation and the place's title defect", () => {
  // Defect: a layer removed that an action stopped at left the page with an error that named no animation; a typed position past the end was never
  // marked in the form. Fix: each place is checked by its kind, and the words say the action, the animation and the place.
  const lost = {data: layerStack.example.data, animations: [{events: [{action: "down", targets: ["a, b", "nowhere"]}, {action: "down", targets: []}, {action: "up", targets: ["x"]}]}]};
  assert.deepEqual(findMissingTargets(layerStack, lost), [
    {animationIndex: 0, eventIndex: 0, action: "down", id: "nowhere", slotTitle: "Stops at layer"},
    {animationIndex: 0, eventIndex: 1, action: "down", id: "", slotTitle: "Packet text"},
  ], "a lost layer and an empty text, and nothing for a layer left out");
  assert.deepEqual(sayMissingTarget({animationIndex: 1, eventIndex: 0, action: "down", id: "nowhere", slotTitle: "Stops at layer"}).headline,
                   'Action 1 of animation 2: Stops at layer is "nowhere", which the content does not hold');
  assert.equal(sayMissingTarget({animationIndex: 0, eventIndex: 1, action: "down", id: "", slotTitle: "Packet text"}).headline, "Action 2 of animation 1 needs a value for Packet text");
  assert.equal(sayMissingTarget({animationIndex: 0, eventIndex: 1, action: "mark", id: "sam"}).headline, "Action 2 of animation 1 names sam, which the content no longer holds",
               "a target with no place is told as before");
  const list = {data: linkedList.example.data, animations: [{events: [{action: "insert", targets: [4, 9]}]}, {events: [{action: "remove", targets: [5]}, {action: "point", targets: ["head", null]}]}]};
  assert.deepEqual(findMissingTargets(linkedList, list), [{animationIndex: 1, eventIndex: 0, action: "remove", id: "5", slotTitle: "Node"}],
                   "node 5 does not exist after one insert; an insert after the last node and none for an arrow are held");
  assert.deepEqual(findMissingTargets(linkedList, {data: linkedList.example.data, animations: [{events: [{action: "highlight", targets: [4]}]}]}),
                   [{animationIndex: 0, eventIndex: 0, action: "highlight", id: "4", hasButtons: true}], "a highlight past the last node");
  assert.deepEqual(findMissingTargets(matrix, {data: matrix.example.data, animations: [{events: [{action: "move", targets: ["cache", 2, 0.5]}, {action: "move", targets: ["gone", 0.5, 0.5]}]}]}),
                   [{animationIndex: 0, eventIndex: 0, action: "move", id: "2", slotTitle: "Place from left to right"},
                    {animationIndex: 0, eventIndex: 1, action: "move", id: "gone", slotTitle: "Item"}]);
  assert.deepEqual(findMissingTargets(layerStack, {data: layerStack.example.data, animations: [{events: [{action: "show"}, {action: "highlight", targets: ["app"]}]}]}), [],
                   "an action with ids only is checked as before");
  const finding = {code: "EVENT_TARGET_UNKNOWN", detail: "layer_stack: `down` names nowhere"};
  assert.equal(problem.sayFormProblem(layerStack, lost.data, finding, lost.animations), 'Action 1 of animation 1: Stops at layer is "nowhere", which the content does not hold');
});

test("an action that needs a part of the content is offered only while the content holds it, a value of it too defect", () => {
  // Defect: `send` was offered with one stack and the scene stopped. Fix: `needs_data` may name a key and the value it must hold.
  assert.equal(model.listOfferedActions(layerStack, layerStack.example.data).includes("send"), false, "one stack");
  assert.equal(model.listOfferedActions(layerStack, {...layerStack.example.data, pair: false}).includes("send"), false, "a pair turned off");
  assert.equal(model.listOfferedActions(layerStack, {...layerStack.example.data, pair: true}).includes("send"), true, "a pair");
  assert.equal(model.listOfferedActions(layerStack, undefined).includes("send"), true, "no content yet: every action");
  const hash = {actions: {put: {}, resize: {needs_data: "resize"}}};
  assert.deepEqual(model.listOfferedActions(hash, {}), ["put"], "a part of the content, as before");
  assert.deepEqual(model.listOfferedActions(hash, {resize: {buckets: 8}}), ["put", "resize"]);
});

test("a rule that reads a box makes the lists it sizes follow it: two stacks need two names defect", () => {
  // Defect: ticking "Two stacks side by side" left one name above the stacks and the scene stopped. Fix: the rule's `else` is applied when the
  // `if` does not match, and the lists a changed box's rule sizes are padded or cut to fit.
  const schema = layerStack.dataSchema;
  assert.equal(rules.applyMatchingRules(schema, {pair: true}).properties.labels.minItems, 2);
  assert.equal(rules.applyMatchingRules(schema, {pair: true}).properties.labels.maxItems, 2);
  assert.equal(rules.applyMatchingRules(schema, {pair: false}).properties.labels.maxItems, 1, "the else of the rule");
  assert.equal(rules.applyMatchingRules(schema, {}).properties.labels.maxItems, 1, "no pair at all");
  assert.equal(rules.applyMatchingRules(schema, undefined).properties.labels.maxItems, 1, "no record");
  const padded = rules.fitListsToRules(schema, {layers: [], pair: true, labels: ["Phone"]}, "pair", () => "");
  assert.deepEqual(padded, {record: {layers: [], pair: true, labels: ["Phone", ""]}, hasCut: false}, "the second name is made and the layers are left alone");
  const cut = rules.fitListsToRules(schema, {layers: [], pair: false, labels: ["A", "B"]}, "pair", () => "");
  assert.deepEqual(cut, {record: {layers: [], pair: false, labels: ["A"]}, hasCut: true}, "the second name goes with the pair");
  const other = {layers: [1], pair: true, labels: ["Phone"]};
  assert.equal(rules.fitListsToRules(schema, other, "layers", () => "").record, other, "a box no rule reads changes no list");
  assert.deepEqual(rules.fitListsToRules(schema, {pair: true}, "pair", () => "").record, {pair: true}, "a list the record lacks stays missing");
  assert.deepEqual(rules.fitListsToRules({type: "object", properties: {}}, {a: 1}, "a", () => "").record, {a: 1}, "a schema with no rules");
});

test("a list a rule sizes is padded with the kind of item it holds: a plain value, an object item, a pair, and a missing list is left alone defect", () => {
  // Defect: the pad was only tried on a list of texts. Fix: the new item is whatever the list's own item schema makes.
  const sized = (itemSchema) => ({type: "object", properties: {on: {type: "boolean"}, list: {type: "array", items: itemSchema}},
                                  allOf: [{if: {required: ["on"], properties: {on: {const: true}}}, then: {properties: {list: {minItems: 2}}}}]});
  const make = (schema) => (schema.type === "object" ? {id: ""} : schema.prefixItems ? [0, 0] : "");
  const pair = {type: "array", prefixItems: [{type: "number"}, {type: "number"}], minItems: 2, maxItems: 2};
  assert.deepEqual(rules.fitListsToRules(sized({type: "string"}), {on: true, list: ["a"]}, "on", make).record.list, ["a", ""], "a plain value");
  assert.deepEqual(rules.fitListsToRules(sized({type: "object"}), {on: true, list: [{id: "a"}]}, "on", make).record.list, [{id: "a"}, {id: ""}], "an object item");
  assert.deepEqual(rules.fitListsToRules(sized(pair), {on: true, list: [[1, 2]]}, "on", make).record.list, [[1, 2], [0, 0]], "a pair");
  assert.deepEqual(rules.fitListsToRules(sized(pair), {on: true}, "on", make).record, {on: true}, "a missing list");
  assert.deepEqual(rules.fitListsToRules(sized({type: "string"}), {on: true, list: "not a list"}, "on", make).record.list, "not a list", "a value that is no list");
});

test("a new item of a list of numbers starts a step from the last one and never on a place another item holds defect", () => {
  // Defect: a new matrix item and a new map place started on top of the last one. Fix: `distinct` with `step` takes the free place nearest
  // to the last item, in steps per key.
  const itemSchema = matrix.dataSchema.properties.items.items;
  const distinct = matrix.dataSchema.properties.items.distinct;
  assert.deepEqual(rules.findFreePlace([], itemSchema, distinct), {}, "no item yet: no place chosen");
  assert.deepEqual(rules.findFreePlace([{x: 0.2, y: 0.8}], itemSchema, distinct), {x: 0.2, y: 0.6}, "below it: a name is wide and not high, so beside it the two names touch in a tall video");
  const taken = [{x: 0.2, y: 0.8}, {x: 0.2, y: 0.6}];
  const third = rules.findFreePlace(taken, itemSchema, distinct);
  assert.ok(![...taken].some((item) => item.x === third.x && item.y === third.y), "not a place that is held");
  assert.ok(Math.abs(third.x - 0.2) <= 0.3 + 1e-9 && Math.abs(third.y - 0.6) <= 0.2 + 1e-9, "a step from the last");
  assert.deepEqual(rules.findFreePlace([{x: 0.95, y: 0.92}], itemSchema, distinct), {x: 0.95, y: 0.72}, "the corner: a step back inside");
  const mapPlaces = map.dataSchema.properties.places;
  assert.deepEqual(rules.findFreePlace(map.example.data.places, mapPlaces.items, mapPlaces.distinct), {lon: -64, lat: 40.71});
  assert.deepEqual(rules.findSharedPlaces([{x: 0.2, y: 0.8}, {x: 0.2, y: 0.8}], distinct), [{index: 1, otherIndex: 0}], "two items on one place are told");
  assert.deepEqual(rules.findSharedPlaces([{x: 0.2, y: 0.8}, {x: 0.2, y: 0.9}], distinct), []);
  assert.deepEqual(rules.findSharedPlaces([{x: 0.2}, {x: 0.2}], distinct), [], "an item with a missing number holds no place");
  const tiles = {keys: ["column", "row"], unset: ["index", 0]};
  assert.deepEqual(rules.findFreePlace([{column: 0, row: 0}], {properties: {column: {minimum: 0, maximum: 2}, row: {minimum: 0, maximum: 2}}}, tiles), {column: 1, row: 0},
                   "a place of whole numbers is found as before");
});

test("a bend of a route starts half way between the route's two places, and nothing is made up when a place is missing defect", () => {
  // Defect: a new bend started at 0, 0, a point in the sea off Africa. Fix: `start_between` names the route's two boxes and the list they
  // choose from.
  const rule = map.dataSchema.properties.routes.items.properties.via.start_between;
  const data = map.example.data;
  assert.deepEqual(model.findStartBetween(rule, data.routes[0], data), [-32.66, 45.41]);
  assert.equal(model.findStartBetween(rule, {from: "fra", to: "gone"}, data), undefined, "a place the list lacks");
  assert.equal(model.findStartBetween(rule, {from: "fra"}, data), undefined, "a route with one end");
  assert.equal(model.findStartBetween(rule, data.routes[0], {}), undefined, "no places");
  assert.equal(model.findStartBetween(rule, undefined, data), undefined, "no route");
  assert.equal(model.findStartBetween(undefined, data.routes[0], data), undefined, "no rule");
  assert.equal(model.findStartBetween(rule, data.routes[0], {places: [{id: "fra", lon: "x", lat: 1}, {id: "nyc", lon: 1, lat: 1}]}), undefined, "a place with no number");
});

test("the names a box knows are matched with their case only where the list keeps it, and a box with no list knows none defect", () => {
  // Defect: a country and a river were typed from memory and nothing told a wrong name until the tool's page failed. Fix: the server's lists
  // are the box's suggestions and its check.
  const known = {countries: {names: ["France", "Germany"], isCaseSensitive: true}, rivers: {names: ["Saale", "Rhine"], isCaseSensitive: false}};
  const countries = rules.readKnownNames(known, {list: "countries"});
  assert.deepEqual(countries.names, ["France", "Germany"]);
  assert.equal(countries.hasName("Germany"), true);
  assert.equal(countries.hasName("germany"), false, "the map matches a country by case");
  assert.equal(countries.hasName("Germnay"), false);
  assert.equal(rules.readKnownNames(known, {list: "rivers"}).hasName("saale"), true, "a river is matched without case");
  assert.equal(rules.readKnownNames(known, {list: "objects"}), undefined, "a list the server did not give");
  assert.equal(rules.readKnownNames({countries: {names: []}}, {list: "countries"}), undefined, "a list with no names");
  assert.equal(rules.readKnownNames(undefined, {list: "countries"}), undefined, "no lists at all");
  assert.equal(rules.readKnownNames(known, undefined), undefined, "a box with no rule");
});

test("the quadrants of a matrix read by the name the content gives them and the corner, and the move offers the items defect", () => {
  // Defect: the quadrant buttons read top_left. Fix: a button reads "Quick wins (top left corner)": its text, then its corner's title.
  const choiceList = model.collectTargetChoices(matrix, matrix.example.data);
  assert.deepEqual(choiceList.filter((choice) => choice.idKind === "quadrant").map((choice) => choice.label), 
                   ["Quick wins (top left corner)", "Big bets (top right corner)", "Fill-ins (bottom left corner)", "Money pits (bottom right corner)"]);
  assert.deepEqual(model.collectTargetChoices(matrix, {...matrix.example.data, quadrants: {top_left: ""}}).filter((choice) => choice.idKind === "quadrant").map((choice) => choice.label),
                   ["Top left corner"], "a corner with no name reads by its corner alone");
  assert.deepEqual(model.collectTargetChoices(matrix, {...matrix.example.data, quadrants: undefined}).filter((choice) => choice.idKind === "quadrant"), [], "no quadrants");
  assert.deepEqual(model.listTargetGroups(matrix, "highlight", matrix.example.data).map((group) => group.title), ["Quadrants", "Items"]);
  const slotList = model.listTargetSlots(matrix, "move");
  assert.deepEqual(model.arrangeTargetsInSlots(slotList, choiceList, []), ["cache", 0.5, 0.5], "a new move starts with an item and the middle");
  assert.deepEqual(model.arrangeTargetsInSlots(slotList, model.collectTargetChoices(matrix, {...matrix.example.data, items: []}), []), [], "no item: nothing to move");
});
