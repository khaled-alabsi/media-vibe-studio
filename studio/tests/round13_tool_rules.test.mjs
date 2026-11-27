// Features: the form's rules of round 13 (tree, unit chart, venn): a schema whose parts refer to a definition (`$ref`, the tree's nodes below nodes) is
// laid out as boxes at any depth, a number that must fit inside a total shared by a list, a list of choices that may not repeat offers only what is left,
// a walk follows the branches, the typed and the numbered places of an action are checked, the fix text says what the user sees, and a box that exists
// only for one kind of the content takes its actions with it.
// Run: node --test studio/tests/round13_tool_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import * as rules from "../web/src/schema_rules.js";
import {findMissingTargets, sayMissingTarget} from "../web/src/target_check.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates");

// Give me a tool as the studio's catalogue gives it, read from the tool's own contract file.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

// The page lays every tool's schema out through expandSchemaRefs (App.jsx), so a tool is built here the same way.
function readExpandedEntry(name) {
  const entry = readEntry(name);
  return {...entry, dataSchema: rules.expandSchemaRefs(entry.dataSchema)};
}

const tree = readExpandedEntry("tree");
const unit = readExpandedEntry("unit_chart");
const venn = readExpandedEntry("venn");

const TREE_DATA = tree.example.data;

test("a schema whose node refers to itself is laid out as boxes at every depth a tree can be drawn defect", () => {
  // Defect: the tree's top node was a plain text box (its schema was only a `$ref`), so typing there broke the scene and no node below it had a box.
  // Fix: every `$ref` is replaced by the definition it names when the catalogue is read, a node below a node as deep as a tree can be drawn.
  const root = tree.dataSchema.properties.root;
  assert.equal(root.title, "Top of the tree", "the title written beside the ref stays");
  assert.equal(root.type, "object");
  assert.deepEqual(Object.keys(root.properties), ["id", "label", "note", "style", "children"]);
  let node = root;
  let levels = 1;
  while (node.properties && node.properties.children && node.properties.children.items.properties) {
    node = node.properties.children.items;
    levels += 1;
  }
  assert.ok(levels >= 6, `a node has boxes ${levels} levels down`);
  const cut = node.properties.children.items;
  assert.equal(cut.type, "object", "below the last level a node is typed as JSON");
  assert.equal(cut.properties, undefined);
  const text = JSON.stringify(tree.dataSchema);
  assert.equal(text.includes("$ref") || text.includes("$defs"), false, "no ref and no definitions are left");
  assert.deepEqual(root.properties.children.items.required, ["id", "label"], "a child holds what the node holds");
});

test("expanding the refs leaves a schema with none as it is and follows a ref in a list, a pair and beside a title", () => {
  const plain = {type: "object", properties: {name: {type: "string"}, tags: {type: "array", items: {type: "string"}}}};
  assert.deepEqual(rules.expandSchemaRefs(plain), plain, "a plain schema");
  const withDefinition = {
    type: "object",
    properties: {
      first: {title: "First", $ref: "#/$defs/point"},
      list: {type: "array", items: {$ref: "#/$defs/point"}},
      pair: {type: "array", prefixItems: [{$ref: "#/$defs/point"}, {type: "string"}]},
      missing: {title: "Gone", $ref: "#/$defs/nowhere"},
    },
    $defs: {point: {type: "object", properties: {x: {type: "number"}}}},
  };
  const expanded = rules.expandSchemaRefs(withDefinition);
  assert.deepEqual(expanded.properties.first, {title: "First", type: "object", properties: {x: {type: "number"}}}, "an object item");
  assert.deepEqual(expanded.properties.list.items, {type: "object", properties: {x: {type: "number"}}}, "the items of a list");
  assert.deepEqual(expanded.properties.pair.prefixItems[0], {type: "object", properties: {x: {type: "number"}}}, "a place of a pair");
  assert.deepEqual(expanded.properties.missing, {title: "Gone"}, "a ref to nothing keeps what stands beside it");
  assert.equal("$defs" in expanded, false);
  assert.equal(rules.expandSchemaRefs(undefined), undefined, "a missing schema");
  assert.deepEqual(rules.expandSchemaRefs({type: "string"}), {type: "string"}, "a plain value");
});

test("a new child of any node gets an id and the boxes of a node, and a node's button shows its words defect", () => {
  // Defect: the tree's buttons under an action said "site", "src", "app" while the picture says "my-site/", "src/", "app.js".
  // Fix: the children list names the field its buttons show (`shown_text: "label"`), which the form finds through the expanded nodes.
  const labelList = model.collectTargetChoices(tree, TREE_DATA).map((choice) => choice.label);
  assert.deepEqual(labelList, ["my-site/", "src/", "app.js", "public/", "index.html"], "every node, from the top down, by its words");
  const choice = model.collectTargetChoices(tree, TREE_DATA)[0];
  assert.equal(choice.id, "site", "the id stays what is saved");
  assert.equal(choice.title, "site", "and shows in the tooltip");
  const wordOfList = model.listIdWordByList(tree);
  assert.equal(wordOfList.children, "node", "a new child's id starts from the word the contract uses for a node");
});

test("a walk is a path that goes from a node to one of its children, and show and walk are played in the order named defect", () => {
  // Defect: the buttons of a tree's show and walk showed no order, and a walk could jump from a node to one that is not below it.
  // Fix: both actions are ordered, and the walk's steps are checked against the branches: each next node must be a child of the one before.
  assert.equal(model.describeTargetRule(tree, "show", TREE_DATA).isOrdered, true);
  assert.equal(model.describeTargetRule(tree, "walk", TREE_DATA).isOrdered, true);
  assert.equal(model.describeTargetRule(tree, "highlight", TREE_DATA).isOrdered, false, "highlight lights them all at once");
  const broken = (targets) => model.listBrokenPathSteps(tree, "walk", TREE_DATA, targets).map((step) => [step.fromId, step.toId]);
  assert.deepEqual(broken(["site", "public", "index"]), [], "down the branches");
  assert.deepEqual(broken(["site", "src", "public"]), [["src", "public"]], "to a node that is not below the one before");
  assert.deepEqual(broken(["index", "public"]), [["index", "public"]], "up the branch is no walk down");
  assert.deepEqual(broken(["site", "ghost"]), [["site", "ghost"]], "a node the tree lacks");
  assert.deepEqual(broken(["site"]), [], "one node is no step");
  assert.deepEqual(broken([]), [], "no node");
  assert.deepEqual(model.listBrokenPathSteps(tree, "walk", TREE_DATA, undefined), [], "no targets at all");
  assert.deepEqual(model.listBrokenPathSteps(tree, "show", TREE_DATA, ["site", "app"]), [], "an action with no path to follow");
  const step = model.listBrokenPathSteps(tree, "walk", TREE_DATA, ["index", "app"])[0];
  assert.deepEqual([step.fromLabel, step.toLabel], ["index.html", "app.js"], "the steps are told by the nodes' words");
  const sankey = readEntry("sankey");
  assert.deepEqual(model.listBrokenPathSteps(sankey, "trace", sankey.example.data, ["no-such", "other"]).map((entry) => entry.toId), ["other"],
                   "the flows' own path rule still works");
});

test("a number that must fit inside a total names the sum of a list, the number alone, or a number beside it defect", () => {
  // Defect: groups that count more icons than the total, or a thing that takes more places than the room has, were found only when the page failed.
  // Fix: `fits_in` also names the sum of a list's numbers (`sum_of`) or the number alone, and the box is red while it runs past the total.
  const count = unit.dataSchema.properties.groups.items.properties.count;
  const places = unit.dataSchema.properties.items.items.properties.places;
  const data = {total: 4, icon: "dot", groups: [{id: "a", count: 3}, {id: "b", count: 2}]};
  assert.equal(rules.isOverFit(count, 3, data.groups[0], data), true, "3 and 2 together are more than 4");
  assert.equal(rules.isOverFit(count, 2, data.groups[1], data), true, "every group's box is red while the sum is over");
  const fitting = {...data, groups: [{id: "a", count: 3}, {id: "b", count: 1}]};
  assert.equal(rules.isOverFit(count, 3, fitting.groups[0], fitting), false, "exactly the total fits");
  assert.equal(rules.isOverFit(count, 1, fitting.groups[1], fitting), false);
  assert.equal(rules.isOverFit(count, 9, {id: "a", count: 9}, {total: 4, groups: [{id: "a", count: 9}]}), true, "one group of 9 in a total of 4");
  assert.equal(rules.isOverFit(count, undefined, {}, data), false, "an empty box is not red");
  assert.equal(rules.isOverFit(count, 3, {}, {groups: [{count: 3}]}), false, "a total the content lacks");
  assert.equal(rules.isOverFit(count, 3, {}, {total: 4}), false, "a list the content lacks");
  assert.equal(rules.isOverFit(places, 5, {id: "w"}, {total: 4}), true, "a thing that takes 5 of 4 places");
  assert.equal(rules.isOverFit(places, 4, {id: "w"}, {total: 4}), false, "all of the places");
  assert.equal(rules.isOverFit({type: "integer"}, 99, {}, {total: 4}), false, "a box with no rule");
  const gantt = readEntry("gantt").dataSchema.properties.tasks.items.properties.length;
  assert.equal(rules.isOverFit(gantt, 5, {start: 8}, {span: 10}), true, "a number beside it still works");
  assert.equal(rules.isOverFit(gantt, 2, {start: 8}, {span: 10}), false);
});

test("a list of choices that may not repeat offers what is left, whatever the choices are made of defect", () => {
  // Defect: a venn thing could name the same circle twice, which stops the scene.
  // Fix: a list with `uniqueItems` whose items are a choice (words, or the ids of another list) offers only the choices it does not hold yet.
  const circleList = ["cats", "dogs", "birds"];
  assert.deepEqual(rules.listFreeChoices({uniqueItems: true, items: {type: "string", choose_from: "sets[].id"}}, ["cats"], circleList), ["dogs", "birds"], "ids of another list");
  assert.deepEqual(rules.listFreeChoices({uniqueItems: true, items: {enum: ["a", "b"]}}, ["a"], []), ["b"], "words");
  assert.deepEqual(rules.listFreeChoices({uniqueItems: true, items: {enum: ["a", "b"]}}, [], []), ["a", "b"], "a list with no item yet");
  assert.deepEqual(rules.listFreeChoices({uniqueItems: true, items: {type: "string", choose_from: "sets[].id"}}, circleList, circleList), [], "every choice taken");
  assert.equal(rules.listFreeChoices({items: {type: "string", choose_from: "sets[].id"}}, ["cats"], circleList), undefined, "a list that may repeat");
  assert.equal(rules.listFreeChoices({uniqueItems: true, items: {type: "object", properties: {}}}, [], []), undefined, "a list of objects");
  assert.equal(rules.listFreeChoices({uniqueItems: true, items: {type: "array", prefixItems: [{type: "string"}]}}, [], []), undefined, "a list of pairs");
  assert.equal(rules.listFreeChoices({uniqueItems: true, items: {type: "string"}}, [], []), undefined, "a list of free texts");
  const circles = venn.dataSchema.properties.items.items.properties.in;
  assert.equal(circles.uniqueItems, true, "a thing's circles may not repeat");
});

test("the actions a room needs are offered only while the icon is a square, and the caption only once the chart has one defect", () => {
  // Defect: put, grow and take_out stayed offered while the icon was a dot (which stops the scene), and `caption` while the chart had none.
  // Fix: those actions name the data they need (`needs_data`), and the things in the room exist only while the icon is a square (`only_while_shown`).
  const square = unit.example.data;
  assert.deepEqual(model.listOfferedActions(unit, square), ["show", "fill", "highlight", "caption", "put", "grow", "take_out"]);
  assert.deepEqual(model.listOfferedActions(unit, {...square, icon: "dot"}), ["show", "fill", "highlight", "caption"], "a dot has no room");
  const {caption, ...withoutCaption} = square;
  assert.deepEqual(model.listOfferedActions(unit, withoutCaption), ["show", "fill", "highlight", "put", "grow", "take_out"], "no caption to show");
  const items = unit.dataSchema.properties.items;
  assert.deepEqual(items.shown_for, {icon: ["square"]});
  assert.equal(items.only_while_shown, true);
  const buildEmpty = () => [];
  const asDot = rules.followShownBoxes(unit.dataSchema, {...square, icon: "dot"}, "icon", buildEmpty);
  assert.equal(Object.hasOwn(asDot, "items"), false, "a dot takes the things out");
  const asSquare = rules.followShownBoxes(unit.dataSchema, {total: 4, icon: "square", groups: []}, "icon", buildEmpty);
  assert.deepEqual(asSquare.items, [], "a square starts a room with no thing");
  const scene = model.buildSceneFromTemplate(unit, "s1", "Room");
  const dotScene = model.changeSceneContent(unit, scene, asDot);
  const played = dotScene.animations.flatMap((animation) => animation.events.map((event) => event.action));
  assert.deepEqual(played, ["show", "caption"], "the actions of the room go with it");
});

test("a grow names a thing from a list and a number of places, and a typed name the room lacks is found defect", () => {
  // Defect: a grow took "wory, 2" typed and never said the name was wrong.
  // Fix: the action has two places, a choice of the room's things and a number, so the name is checked like any other id.
  assert.deepEqual(model.listTargetSlots(unit, "grow").map((slot) => slot.title), ["Thing", "Places it takes"]);
  const scene = (events) => ({...model.buildSceneFromTemplate(unit, "s1", "Room"), animations: [{words: "", mood: "calm", events}]});
  const missing = (targets) => findMissingTargets(unit, scene([{action: "grow", targets}])).map((target) => [target.id, target.slotTitle]);
  assert.deepEqual(missing(["worry", 2]), [], "a thing the room holds");
  assert.deepEqual(missing(["wory", 2]), [["wory", "Thing"]], "a name the room lacks");
  assert.deepEqual(missing(["worry", 13]), [["13", "Places it takes"]], "a number past the room");
  assert.deepEqual(missing(["worry"]), [["", "Places it takes"]], "a missing number");
  const arranged = model.arrangeEventTargets(unit, unit.example.data, {action: "grow", targets: []});
  assert.equal(arranged.targets[0], "umbrella", "a new grow starts on the room's first thing");
  assert.equal(typeof arranged.targets[1], "number", "and with a number of places");
});

test("a fix that names a button says so only when the action has buttons, and otherwise names the typed box defect", () => {
  // Defect: the fix said to tap "worry (missing)" for an action with no things to choose from, where no such button is drawn.
  // Fix: the fix tells what the user sees: a button when the action has buttons, else the box "Targets, typed".
  const scene = (items, targets) => ({...model.buildSceneFromTemplate(unit, "s1", "Room"), data: {...unit.example.data, items},
                                      animations: [{words: "", mood: "calm", events: [{action: "put", targets}]}]});
  const noThings = findMissingTargets(unit, scene([], ["worry"]));
  assert.equal(noThings.length, 1);
  assert.equal(noThings[0].hasButtons, false);
  assert.match(sayMissingTarget(noThings[0]).fix, /Targets, typed/);
  assert.doesNotMatch(sayMissingTarget(noThings[0]).fix, /tap|\(missing\)/);
  const someThings = findMissingTargets(unit, scene(unit.example.data.items.slice(0, 2), ["worry"]));
  assert.equal(someThings[0].hasButtons, true);
  assert.match(sayMissingTarget(someThings[0]).fix, /tap worry \(missing\)/);
  assert.match(sayMissingTarget(someThings[0]).headline, /names worry/);
  const slotMissing = findMissingTargets(unit, {...scene(unit.example.data.items, []), animations: [{words: "", mood: "calm", events: [{action: "grow", targets: ["wory", 2]}]}]});
  assert.match(sayMissingTarget(slotMissing[0]).fix, /Change it in the Tool part/, "a place of an action keeps its own fix");
});

test("every tool's contract still reads under the expanded schema, and tools with no ref are unchanged", () => {
  for (const name of ["agenda", "chalkboard", "flowchart", "scene_3d", "tree", "unit_chart", "venn"]) {
    const entry = readEntry(name);
    const expanded = rules.expandSchemaRefs(entry.dataSchema);
    const text = JSON.stringify(expanded);
    assert.equal(text.includes("$ref"), false, `${name} has no ref left`);
    if (!JSON.stringify(entry.dataSchema).includes("$ref")) {
      assert.deepEqual(expanded, entry.dataSchema, `${name} has no ref, so it stays as it is`);
    }
  }
});
