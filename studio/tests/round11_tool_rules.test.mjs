// Features: the form's rules of round 11 (pie, racing bars, request and response, sankey): the values of racing bars follow the things that race
// (a new thing, a removed one, a renamed one), a flow that closes a loop is not offered and is told, a box shown only for a ticked box, a renamed
// exchange follows into the cards a highlight names, a trace's order and its broken steps, the play range chosen from the periods, an optional
// JSON box that may be emptied, and a new item that starts with the example's words at every depth.
// Run: node --test studio/tests/round11_tool_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import * as rules from "../web/src/schema_rules.js";
import {findMissingTargets} from "../web/src/target_check.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates");

// Give me a tool as the studio's catalogue gives it, read from the tool's own contract file.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

const racing = readEntry("racing_bars");
const requestResponse = readEntry("request_response");
const sankey = readEntry("sankey");
const pie = readEntry("pie");

// A racing bars scene with three things and two periods, built the way the studio builds a new scene, then changed by `edit`.
function makeRacingScene(edit = (data) => data) {
  const scene = model.buildSceneFromTemplate(racing, "s1", "Race");
  const data = edit({
    items: [{id: "a", name: "Apples"}, {id: "b", name: "Bananas"}, {id: "c", name: "Cherries"}],
    periods: [{label: 2000, values: {a: 5, b: 3, c: 1}}, {label: 2020, values: {a: 4, b: 9, c: 2}}], unit: " t",
  });
  return {...scene, data, animations: [{words: "", mood: "calm", events: [{action: "show"}, {action: "play", targets: ["2000", "2020"]}, {action: "highlight", targets: ["b"]}]}]};
}

test("a new thing that races gets a 0 in every period, a removed one loses its values, and a renamed one keeps them defect", () => {
  // Defect: the values of a period were a typed list of ids, so a new thing had no value in any period and a thing renamed in the list lost all
  // its bars (they fell to 0). Fix: `keys_from` makes the values one number for each thing of the list, and the page follows the list.
  const scene = makeRacingScene();
  const added = model.changeSceneContent(racing, scene, {...scene.data, items: [...scene.data.items, {id: "d", name: "Dates"}]});
  assert.deepEqual(added.data.periods.map((period) => period.values), [{a: 5, b: 3, c: 1, d: 0}, {a: 4, b: 9, c: 2, d: 0}], "a new thing has a 0 in each period");
  const removed = model.changeSceneContent(racing, scene, {...scene.data, items: scene.data.items.filter((item) => item.id !== "b")});
  assert.deepEqual(removed.data.periods.map((period) => period.values), [{a: 5, c: 1}, {a: 4, c: 2}], "a removed thing's values go");
  const renamed = model.changeSceneContent(racing, scene, {...scene.data, items: scene.data.items.map((item) => (item.id === "a" ? {...item, id: "apple"} : item))});
  assert.deepEqual(renamed.data.periods.map((period) => period.values), [{apple: 5, b: 3, c: 1}, {apple: 4, b: 9, c: 2}], "a renamed thing keeps its numbers");
  assert.deepEqual(renamed.animations[0].events[2].targets, ["b"], "the actions that name another thing stay");
  const renamedLit = model.changeSceneContent(racing, {...scene, animations: [{words: "", mood: "calm", events: [{action: "highlight", targets: ["a"]}]}]},
                                              {...scene.data, items: scene.data.items.map((item) => (item.id === "a" ? {...item, id: "apple"} : item))});
  assert.deepEqual(renamedLit.animations[0].events[0].targets, ["apple"], "a renamed thing follows into the highlight too");
});

test("a new period starts with a 0 for every thing, and a period with no values at all is left as it is defect", () => {
  // Defect: a new period was added with an empty list of values, so every bar of it sat at 0 with no box to fill. Fix: the values of a new period hold
  // each thing's 0.
  const scene = makeRacingScene();
  const withPeriod = model.changeSceneContent(racing, scene, {...scene.data, periods: [...scene.data.periods, {label: "", values: {}}]});
  assert.deepEqual(withPeriod.data.periods[2].values, {a: 0, b: 0, c: 0});
  const noValues = model.changeSceneContent(racing, scene, {...scene.data, periods: [{label: 2000}, scene.data.periods[1]]});
  assert.equal(noValues.data.periods[0].values, undefined, "a missing `values` is not made up");
  const empty = model.changeSceneContent(racing, scene, {...scene.data, items: []});
  assert.deepEqual(empty.data.periods.map((period) => period.values), [{}, {}], "no thing, no number");
});

test("the values follow a list of plain names and a list inside a list, whatever the item looks like defect", () => {
  // Defect: the same as above for any tool whose map is keyed by another list; Fix: the path of `keys_from` is read like every id path.
  const schema = {type: "object", properties: {
    names: {type: "array", items: {type: "string"}},
    groups: {type: "array", items: {type: "object", properties: {rows: {type: "array", items: {type: "object", properties: {
      weights: {type: "object", additionalProperties: {type: "number"}, keys_from: "names[]"}}}}}}}}};
  const data = {names: ["x", "y"], groups: [{rows: [{weights: {x: 1}}, {weights: {}}]}, {rows: []}]};
  assert.deepEqual(model.fitMapKeys(schema, data).groups[0].rows.map((row) => row.weights), [{x: 1, y: 0}, {x: 0, y: 0}]);
  assert.deepEqual(model.fitMapKeys(schema, {...data, names: ["y"]}).groups[0].rows.map((row) => row.weights), [{y: 0}, {y: 0}], "a plain name that is gone");
  assert.deepEqual(model.fitMapKeys(schema, {...data, names: undefined}).groups[0].rows.map((row) => row.weights), [{x: 1}, {}], "no list to follow: left as it is");
  assert.deepEqual(model.fitMapKeys({type: "object", properties: {}}, {a: 1}), {a: 1}, "a schema with no such key changes nothing");
});

test("a flow that would close a loop is not the next one, and a flow that closes one is found and named defect", () => {
  // Defect: "+ Add" on the flows gave the reverse pair of the first flow, and the scene stopped with "circular link". Fix: `no_loops` makes a new
  // flow join two boxes without a way back, and a flow that closes a loop is told by its ends.
  const flowSchema = sankey.dataSchema.properties.links;
  const flowItem = flowSchema.items;
  const fresh = model.chooseNewItemIds({from: "", to: "", value: 1}, flowItem, sankey.dataSchema, sankey.example.data, sankey.example.data.links, flowSchema.no_loops);
  assert.deepEqual([fresh.from, fresh.to], ["rent", "food"], "the next pair that goes forward");
  const loopAt = (linkList) => rules.findLoopFlows(linkList, flowSchema.no_loops).map((loop) => loop.index);
  assert.deepEqual(loopAt(sankey.example.data.links), [], "the example has no loop");
  assert.deepEqual(loopAt([...sankey.example.data.links, {from: "rent", to: "pay", value: 1}]), [0, 3], "a way back closes a loop with the flow it reverses");
  assert.deepEqual(loopAt([{from: "pay", to: "rent", value: 1}, {from: "rent", to: "food", value: 1}, {from: "food", to: "pay", value: 1}]), [0, 1, 2], "three flows in a ring");
  assert.deepEqual(loopAt([{from: "pay", to: "pay", value: 1}]), [0], "a flow into its own box");
  assert.deepEqual(loopAt([]), [], "no flow");
  assert.deepEqual(loopAt([{from: "pay", to: "rent", value: 1}, {from: "pay", to: "rent", value: 2}]), [], "two flows between the same boxes are not a loop");
  assert.deepEqual(loopAt([{from: "pay", to: ""}, {from: "", to: "pay"}].map((link) => ({...link, value: 1}))), [0, 1], "a missing box is a box like another");
  assert.equal(rules.findLoopFlows([{from: "a", to: "b"}], undefined).length, 0, "no rule, no loop");
  const reverseOnly = model.chooseNewItemIds({from: "", to: "", value: 1}, flowItem, sankey.dataSchema, sankey.example.data,
                                             [{from: "rent", to: "pay", value: 1}], flowSchema.no_loops);
  assert.ok(!(reverseOnly.from === "pay" && reverseOnly.to === "rent"), `a first pick that closes a loop is not kept: ${JSON.stringify(reverseOnly)}`);
  const withoutRule = model.chooseNewItemIds({from: "", to: "", value: 1}, flowItem, sankey.dataSchema, sankey.example.data, sankey.example.data.links);
  assert.deepEqual([withoutRule.from, withoutRule.to], ["rent", "pay"], "a list with no rule still takes its first free pair (the other tools' arrows)");
});

test("a box shown only while a box is ticked is hidden for a missing, an unticked and a ticked value defect", () => {
  // Defect: the pie's figure in the centre stayed on the form with "Donut with a hole" unticked, though the picture shows none. Fix: `shown_for` on a
  // boolean box names the choices [true] or [false]; a box never set counts as its default, else as unticked.
  const parent = pie.dataSchema;
  const centre = parent.properties.centre;
  assert.deepEqual(centre.shown_for, {donut: [true]});
  assert.equal(rules.isShownForRecord(centre, parent, {donut: true}), true);
  assert.equal(rules.isShownForRecord(centre, parent, {donut: false}), false);
  assert.equal(rules.isShownForRecord(centre, parent, {}), false, "a missing flag is unticked");
  assert.equal(rules.isShownForRecord(centre, parent, undefined), false);
  const withDefault = {properties: {tick: {type: "boolean", default: true}}};
  assert.equal(rules.isShownForRecord({shown_for: {tick: [true]}}, withDefault, {}), true, "a flag's default is what the page draws");
  assert.equal(rules.isShownForRecord({shown_for: {tick: [false]}}, withDefault, {tick: false}), true);
  const choice = {properties: {kind: {enum: ["a", "b"]}}};
  assert.equal(rules.isShownForRecord({shown_for: {kind: ["a"]}}, choice, {}), true, "a choice never set is its first");
  assert.equal(rules.isShownForRecord({shown_for: {kind: ["b"]}}, choice, {kind: "a"}), false);
});

test("renaming an exchange follows into the cards a highlight names, and only those cards defect", () => {
  // Defect: after the exchange `order` became `buy`, send and reply followed but a highlight still named `order.request`, so the scene stopped.
  // Fix: a rename also changes the targets that are the id and a suffix the contract's id path gives (`.request`, `.response`).
  const scene = model.buildSceneFromTemplate(requestResponse, "s1", "Call");
  const withExchanges = {...scene, data: {...scene.data, exchanges: [scene.data.exchanges[0], {...scene.data.exchanges[0], id: "ordering"}]},
                         animations: [{words: "", mood: "calm", events: [{action: "send", targets: ["order"]}, {action: "highlight", targets: ["order.request", "ordering.response", "order.other"]}]}]};
  const renamed = model.changeSceneContent(requestResponse, withExchanges, {...withExchanges.data, exchanges: withExchanges.data.exchanges.map((exchange) => (exchange.id === "order" ? {...exchange, id: "buy"} : exchange))});
  assert.deepEqual(renamed.animations[0].events[0].targets, ["buy"]);
  assert.deepEqual(renamed.animations[0].events[1].targets, ["buy.request", "ordering.response", "order.other"], "a card of another exchange, or another suffix, stays");
  assert.deepEqual(findMissingTargets(requestResponse, renamed).map((missing) => missing.id), ["order.other"], "no card is left naming the old id");
  const flowchart = readEntry("sankey");
  const sankeyScene = model.buildSceneFromTemplate(flowchart, "s1", "Flow");
  const sankeyRenamed = model.changeSceneContent(flowchart, {...sankeyScene, animations: [{words: "", mood: "calm", events: [{action: "highlight", targets: ["pay"]}]}]},
                                                 {...sankeyScene.data, nodes: sankeyScene.data.nodes.map((node) => (node.id === "pay" ? {...node, id: "salary"} : node))});
  assert.deepEqual(sankeyRenamed.animations[0].events[0].targets, ["salary"], "a tool with no suffix ids renames as before");
  assert.deepEqual(sankeyRenamed.data.links.map((link) => link.from), ["salary", "salary", "salary"]);
});

test("the cards an action offers are the cards, and send and reply take one exchange defect", () => {
  // Defect: every action offered the exchanges and the cards as buttons, and a highlight started on an exchange id, so the scene stopped.
  // Fix: `target_ids` names the kind each action takes, `max_targets` the one exchange of send and reply.
  const data = requestResponse.example.data;
  assert.deepEqual(model.listActionTargetIds(requestResponse, "send", data), ["order"]);
  assert.deepEqual(model.listActionTargetIds(requestResponse, "reply", data), ["order"]);
  assert.deepEqual(model.listActionTargetIds(requestResponse, "highlight", data), ["order.request", "order.response"]);
  assert.deepEqual(["send", "reply", "highlight"].map((name) => model.describeTargetRule(requestResponse, name, data).maxTargets), [1, 1, undefined]);
  assert.deepEqual(model.buildNewAction("send", requestResponse.actions.send.targets, model.listActionTargetIds(requestResponse, "send", data)), {action: "send", targets: ["order"]});
  const scene = {...model.buildSceneFromTemplate(requestResponse, "s1", "Call"), animations: [{words: "", mood: "calm", events: [{action: "highlight", targets: ["order"]}, {action: "send", targets: ["order.request"]}]}]};
  assert.deepEqual(findMissingTargets(requestResponse, scene).map((missing) => missing.id), ["order", "order.request"], "an exchange for a card and a card for an exchange are told");
});

test("a trace's buttons are numbered in the order of the path, and a step with no flow is told defect", () => {
  // Defect: the buttons of a trace showed no order, and Food then Salary saved a path no band follows, so every band dimmed with no word. Fix:
  // `ordered_targets` numbers the buttons, `path_through` names the list whose flows each step must follow, `min_targets` says a path needs two.
  assert.deepEqual(["trace", "flow", "highlight"].map((name) => model.describeTargetRule(sankey, name, sankey.example.data).isOrdered), [true, true, false]);
  const data = sankey.example.data;
  assert.deepEqual(model.listBrokenPathSteps(sankey, "trace", data, ["pay", "rent"]), []);
  assert.deepEqual(model.listBrokenPathSteps(sankey, "trace", data, ["rent", "pay"]), [{fromId: "rent", toId: "pay", fromLabel: "Rent", toLabel: "Salary"}]);
  assert.deepEqual(model.listBrokenPathSteps(sankey, "trace", data, ["pay", "rent", "save"]).map((step) => step.toId), ["save"], "only the step with no flow");
  assert.deepEqual(model.listBrokenPathSteps(sankey, "trace", data, ["pay"]), [], "one box has no step");
  assert.deepEqual(model.listBrokenPathSteps(sankey, "trace", data, []), []);
  assert.deepEqual(model.listBrokenPathSteps(sankey, "flow", data, ["rent", "pay"]), [], "an action with no path rule has none to break");
  assert.deepEqual(model.listBrokenPathSteps(sankey, "trace", data, ["pay", "gone"]), [{fromId: "pay", toId: "gone", fromLabel: "Salary", toLabel: "gone"}], "a box the scene lacks is its id");
  assert.deepEqual(model.listBrokenPathSteps(sankey, "trace", data, undefined), []);
  assert.equal(model.describeTargetRule(sankey, "trace", data).minTargets, 2);
  assert.equal(model.describeTargetRule(sankey, "flow", data).minTargets, undefined);
});

test("the play range of racing bars is chosen from the periods, follows a renamed period and names a lost one defect", () => {
  // Defect: the play range was two period names typed from memory, so a wrong one stopped the scene and a renamed period left the action naming
  // the old one. Fix: each end is a choice of the periods (an id kind `period`), none means the current period or the last, a rename follows.
  const slotList = model.listTargetSlots(racing, "play");
  assert.deepEqual(slotList.map((slot) => [slot.title, slot.ids, slot.optional]), [["From period", "period", "Current period"], ["To period", "period", "Last period"]]);
  const scene = makeRacingScene();
  const choiceList = model.collectTargetChoices(racing, scene.data);
  assert.deepEqual(choiceList.filter((choice) => choice.idKind === "period").map((choice) => choice.id), ["2000", "2020"]);
  assert.deepEqual(model.arrangeEventTargets(racing, scene.data, {action: "play", targets: []}).targets, [], "a new play runs from the current period to the last");
  assert.deepEqual(model.completeEvent(racing, scene.data, {action: "play", targets: []}), {action: "play", targets: []});
  const context = {positionLists: [[], []]};
  assert.deepEqual(model.changeSlotTarget(slotList, choiceList, [], 0, "2000", context), ["2000"], "a start alone");
  assert.deepEqual(model.changeSlotTarget(slotList, choiceList, ["2000"], 1, "2020", context), ["2000", "2020"]);
  assert.deepEqual(model.changeSlotTarget(slotList, choiceList, ["2000", "2020"], 0, "", context), [], "no start: no end either");
  assert.deepEqual(model.changeSlotTarget(slotList, choiceList, ["2000", "2020"], 1, "", context), ["2000"], "no end: the last period");
  assert.deepEqual(findMissingTargets(racing, scene).map((missing) => missing.id), [], "periods written as numbers are periods");
  const lost = {...scene, animations: [{words: "", mood: "calm", events: [{action: "play", targets: ["2000", 2030]}]}]};
  assert.deepEqual(findMissingTargets(racing, lost).map((missing) => [missing.id, missing.slotTitle]), [["2030", "To period"]], "a period the content lacks is named by its place");
  const renamedScene = model.changeSceneContent(racing, {...scene, animations: [{words: "", mood: "calm", events: [{action: "play", targets: [2000, "2020"]}]}]},
                                                {...scene.data, periods: scene.data.periods.map((period) => (period.label === 2020 ? {...period, label: 2021} : period))});
  assert.deepEqual(renamedScene.animations[0].events[0].targets, [2000, 2021], "a renamed period follows, a number stays a number");
  const renamedText = model.changeSceneContent(racing, {...scene, animations: [{words: "", mood: "calm", events: [{action: "play", targets: ["2000"]}]}]},
                                               {...scene.data, periods: scene.data.periods.map((period) => (period.label === 2000 ? {...period, label: "Start"} : period))});
  assert.deepEqual(renamedText.animations[0].events[0].targets, ["Start"], "a number renamed to a word");
  assert.deepEqual(model.listBrokenPathSteps(racing, "play", scene.data, ["2020", "2000"]), [], "no path rule on the play range");
});

test("a label that another period already holds is no rename", () => {
  const scene = makeRacingScene();
  const twice = model.changeSceneContent(racing, {...scene, animations: [{words: "", mood: "calm", events: [{action: "play", targets: [2000]}]}]},
                                         {...scene.data, periods: scene.data.periods.map((period) => (period.label === 2000 ? {...period, label: 2020} : period))});
  assert.deepEqual(twice.animations[0].events[0].targets, [2000], "a label that another period holds is no rename");
});

test("the number of bars starts as the page draws it, and the contract says so defect", () => {
  // Defect: "Number of bars shown" was an empty box though empty meant 8, so a tenth of the things never raced and nothing said so.
  // Fix: `default` on the box, shown in it.
  assert.equal(racing.dataSchema.properties.top.default, 8);
  assert.equal(rules.readDefaultOf(racing.dataSchema.properties.top), "8");
  assert.equal(rules.readDefaultOf({type: "boolean", default: true}), "", "a flag's start is its tick, not a placeholder");
  assert.equal(rules.readDefaultOf({type: "string", default: "move"}), "move");
  assert.equal(rules.readDefaultOf({type: "integer"}), "", "no start");
  assert.equal(rules.readDefaultOf({type: "number", default: 0}), "0", "a start of 0 is a start");
});

test("an optional JSON box emptied leaves the field out, a required one says it is needed, and a wrong text says so defect", () => {
  // Defect: emptying "Data sent with it" showed "not valid JSON yet" and the card kept its old data, so a card could never lose its data.
  // Fix: an empty optional box leaves the field out.
  assert.deepEqual(rules.readJsonBoxText("", false), {isLeftOut: true});
  assert.deepEqual(rules.readJsonBoxText("  \n ", false), {isLeftOut: true});
  assert.deepEqual(rules.readJsonBoxText("", true), {problem: "needs a value"});
  assert.deepEqual(rules.readJsonBoxText('{"id": 1}', false), {value: {id: 1}});
  assert.deepEqual(rules.readJsonBoxText("{}", true), {value: {}});
  assert.deepEqual(rules.readJsonBoxText("null", false), {value: null});
  assert.deepEqual(rules.readJsonBoxText("{", false), {problem: "not valid JSON yet"});
  assert.deepEqual(rules.readJsonBoxText("{", true), {problem: "not valid JSON yet"});
});

test("a new exchange starts with the example's words at every depth, and the contract wants words in the four boxes defect", () => {
  // Defect: the client's and the server's names, a method and a path could be empty, and a new exchange started with all of them empty, so the card
  // drew blank. Fix: `minLength` 1 on the four texts, and a new item takes the example's words for the required texts and numbers inside it too.
  const schema = requestResponse.dataSchema;
  const properties = schema.properties;
  assert.equal(properties.client.properties.label.minLength, 1);
  assert.equal(properties.server.properties.label.minLength, 1);
  const requestSchema = properties.exchanges.items.properties.request.properties;
  assert.equal(requestSchema.method.minLength, 1);
  assert.equal(requestSchema.path.minLength, 1);
  const itemSchema = properties.exchanges.items;
  const emptyItem = {id: "", request: {method: "", path: ""}, response: {status: 0}};
  const filled = rules.fillRequiredText(emptyItem, itemSchema, requestResponse.example.data.exchanges[0], requestResponse.example.data.exchanges);
  assert.deepEqual(filled.request, {method: "POST", path: "/orders"}, "the texts inside the request");
  assert.equal(filled.response.status, 201, "and the number inside the response");
  assert.equal(filled.id, "", "an id is made by the list, not copied");
  assert.deepEqual(rules.fillRequiredText({request: {method: "", path: ""}}, itemSchema, undefined).request, {method: "", path: ""}, "no example: left empty");
  assert.deepEqual(rules.fillRequiredText({request: {method: "GET", path: ""}}, itemSchema, requestResponse.example.data.exchanges[0]).request,
                   {method: "GET", path: "/orders"}, "a text already written stays");
  assert.equal(rules.fillRequiredText("plain", itemSchema, {a: 1}), "plain", "a plain value is given back");
  assert.deepEqual(rules.fillRequiredText([1, 2], itemSchema, {a: 1}), [1, 2], "a pair is given back");
  assert.deepEqual(rules.fillRequiredText({request: undefined}, itemSchema, requestResponse.example.data.exchanges[0]), {request: undefined}, "a missing part is not made up");
  const nested = {type: "object", required: ["inner"], properties: {inner: {type: "object", required: ["deeper"], properties: {deeper: {type: "object", required: ["text"], properties: {text: {type: "string", minLength: 1}}}}}}};
  assert.deepEqual(rules.fillRequiredText({inner: {deeper: {text: ""}}}, nested, {inner: {deeper: {text: "words"}}}), {inner: {deeper: {text: "words"}}}, "three levels");
});
