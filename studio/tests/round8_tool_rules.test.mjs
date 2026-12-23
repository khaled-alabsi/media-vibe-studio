// Features: the form's rules of round 8 (hash table, heat map, hosts, isometric): a pair's places, a number's limits from the content or
// the scene's animations, the places no two items share, the grid of numbers that follows its rows and columns, an action's cells, its
// settings besides targets, the names of links and of a new tile, and the actions a table's content offers.
// Run: node --test studio/tests/round8_tool_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import * as rules from "../web/src/schema_rules.js";
import {buildListItem, isEveryPairJoined} from "../web/src/new_item.js";
import * as problem from "../web/src/form_problem.js";
import {findMissingTargets} from "../web/src/target_check.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates");

// Give me a tool as the studio's catalogue gives it, read from the tool's own contract file.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

const PAIR = {type: "array", prefixItems: [{title: "Key", type: ["string", "number"]}, {title: "Bucket", type: "integer", minimum: 0, less_than: "buckets"}],
              minItems: 2, maxItems: 2};

test("a short list whose places have their own kinds is a pair, and a plain list or a list of another length is not", () => {
  assert.equal(rules.isPairSchema(PAIR), true);
  assert.equal(rules.isPairSchema({type: "array", items: {type: "string"}}), false);
  assert.equal(rules.isPairSchema({...PAIR, maxItems: 3}), false, "a list that may be longer than its places");
  assert.equal(rules.isPairSchema({...PAIR, prefixItems: [PAIR.prefixItems[0]]}), false, "one place is no pair");
});

test("a number's greatest value comes from the content's number it stays below or from the scene's animations, and the smaller limit wins", () => {
  const bucket = PAIR.prefixItems[1];
  assert.equal(rules.resolveNumberLimits(bucket, {buckets: 4}, 3).maximum, 3, "below 4 buckets is 3");
  assert.equal(rules.resolveNumberLimits(bucket, {resize: {buckets: 8}}, 3), bucket, "a table with no such number leaves the box as it is");
  assert.equal(rules.resolveNumberLimits({...bucket, less_than: "resize.buckets"}, {resize: {buckets: 8}}, 3).maximum, 7, "a number inside an object");
  const animation = {type: "integer", minimum: 1, animation_number: true};
  assert.equal(rules.resolveNumberLimits(animation, {}, 3).maximum, 3);
  assert.equal(rules.resolveNumberLimits(animation, {}, undefined), animation, "no animations given: no limit");
  assert.equal(rules.resolveNumberLimits({...animation, maximum: 2}, {}, 3).maximum, 2, "the schema's own smaller maximum stays");
  assert.equal(rules.isNumberOutside(rules.resolveNumberLimits(bucket, {buckets: 4}, 3), 9), true);
  assert.equal(rules.describeNumberRange(rules.resolveNumberLimits(animation, {}, 3)), "1 to 3");
});

test("the number a content holds is read by its path, and a missing part or a text gives nothing", () => {
  assert.equal(rules.readDataNumber({a: {b: 5}}, "a.b"), 5);
  assert.equal(rules.readDataNumber({a: 5}, "a.b"), undefined, "a number has no part");
  assert.equal(rules.readDataNumber({a: "5"}, "a"), undefined, "a text is no number");
  assert.equal(rules.readDataNumber(undefined, "a"), undefined, "no content");
});

test("a pair's bucket that is not in the table is told by the place's own title, and a list holding one value twice is told", () => {
  const entry = readEntry("hash_table");
  const data = {...entry.example.data, entries: [["cat", -1]]};
  const bucketFault = {code: "SPEC_SCHEMA", detail: "hash_table: entries/0/1: -1 is less than the minimum of 0"};
  assert.equal(problem.sayFormProblem(entry, data, bucketFault), "Bucket (Keys already in the table 1) must be 0 or more, not -1", "a place of a pair is told by its title");
  const heat = readEntry("heat_map");
  const emptyRow = problem.sayFormProblem(heat, {...heat.example.data, rows: ["North", ""]},
                                          {code: "SPEC_SCHEMA", detail: "heat_map: rows/1: '' should be non-empty"});
  assert.equal(emptyRow, "Names of the rows 2 is empty", "a row's name is told by its list's title and its number");
  const hosts = readEntry("hosts");
  const twice = problem.sayFormProblem(hosts, {...hosts.example.data, cast: ["ada", "ada"]},
                                       {code: "SPEC_SCHEMA", detail: "hosts: cast: ['ada', 'ada'] has non-unique elements"});
  assert.equal(twice, "Hosts in the studio holds the same value twice");
});

test("a new key is a free word, a new bucket stays a number, and a pair whose place holds a value keeps it", () => {
  assert.deepEqual(model.fillNewPairText(["", 0], PAIR, [["cat", 3]]), ["key", 0]);
  assert.deepEqual(model.fillNewPairText(["", 0], PAIR, [["key", 3]]), ["key2", 0], "a free word when `key` is held");
  assert.deepEqual(model.fillNewPairText(["owl", 0], PAIR, []), ["owl", 0], "a typed key stays");
  assert.deepEqual(model.fillNewPairText(["", 0], {...PAIR, prefixItems: [{type: "string"}, PAIR.prefixItems[1]]}, []), ["", 0], "no title: nothing to name it by");
  assert.deepEqual(model.fillNewPairText({id: "x"}, PAIR, []), {id: "x"}, "an object item is left as it is");
  assert.equal(model.fillNewPairText(undefined, PAIR, []), undefined, "a missing value is left as it is");
});

test("a table's highlight offers the buckets before and after a resize, and put and get offer none defect", () => {
  // Defect: a hash table's highlight asked for a typed number with no range.
  // Fix: `count_of` counts the buckets of the table and, when it grows, of the table after it, taking the larger.
  const entry = readEntry("hash_table");
  assert.deepEqual(model.listTargetNumbers(entry, "highlight", entry.example.data), [0, 1, 2, 3, 4, 5, 6, 7]);
  const withoutResize = {...entry.example.data};
  delete withoutResize.resize;
  assert.deepEqual(model.listTargetNumbers(entry, "highlight", withoutResize), [0, 1, 2, 3]);
  assert.deepEqual(model.listTargetNumbers(entry, "highlight", {}), [], "a table with no buckets offers none");
  assert.deepEqual(model.listTargetNumbers(entry, "put", entry.example.data), [], "put names a key, then a bucket, typed");
  assert.match(model.describeTargetRule(entry, "put", {}).hint, /from 0 to one less than the number of buckets/);
});

test("an action that needs a part of the content is offered only while the content holds it defect", () => {
  // Defect: a table that had no resize still offered the resize action.
  // Fix: `needs_data` hides the action while the content lacks that part; an unknown content offers every action.
  const entry = readEntry("hash_table");
  const noResize = {...entry.example.data};
  delete noResize.resize;
  assert.ok(model.listOfferedActions(entry, entry.example.data).includes("resize"));
  assert.equal(model.listOfferedActions(entry, noResize).includes("resize"), false);
  assert.ok(model.listOfferedActions(entry, undefined).includes("resize"), "no content yet: every action");
  const scene = {data: noResize, animations: [{events: [{action: "put", targets: ["a", 0]}, {action: "resize"}]}]};
  assert.deepEqual(model.dropUnofferedEvents(entry, scene).animations[0].events.map((event) => event.action), ["put"], "the action goes with its part");
});

test("a hologram offers its nine shows and one is chosen, and a host is no show defect", () => {
  // Defect: the hologram's buttons were the two hosts.
  // Fix: `fixed_targets` lists the nine shows and `max_targets` is 1.
  const entry = readEntry("hosts");
  const ids = model.listActionTargetIds(entry, "hologram", entry.example.data);
  assert.equal(ids.length, 9);
  assert.ok(ids.includes("rocket_launch") && !ids.includes("ada"));
  assert.equal(model.describeTargetRule(entry, "hologram", {}).maxTargets, 1);
  assert.deepEqual(findMissingTargets(entry, {data: entry.example.data, animations: [{events: [{action: "hologram", targets: ["ada"]}]}]}).map((target) => target.id),
                   ["ada"], "a host named as a show is missing");
  assert.deepEqual(findMissingTargets(entry, {data: entry.example.data, animations: [{events: [{action: "hologram", targets: ["trip"]}]}]}), []);
});

test("an action's own settings are read from the contract, and a new action starts every required one defect", () => {
  // Defect: a new hologram had no host that raises it, so d2v stopped on it.
  // Fix: `event_fields` gives each setting a box; a required one starts as its default, else the first host of the cast, else the first choice.
  const entry = readEntry("hosts");
  assert.deepEqual(model.listEventFields(entry, "hologram").map((field) => field.key), ["from", "text", "seconds"]);
  assert.deepEqual(model.listEventFields(entry, "show").map((field) => field.key), ["seconds"], "an action with only its length");
  const data = entry.example.data;
  assert.deepEqual(model.completeEvent(entry, data, {action: "hologram", targets: ["trip"]}), {action: "hologram", targets: ["trip"], from: "ada"});
  assert.deepEqual(model.completeEvent(entry, data, {action: "hologram", targets: ["trip"], from: "milo"}).from, "milo", "a value that is there stays");
  assert.equal(model.completeEvent(entry, {...data, cast: []}, {action: "hologram", targets: []}).from, "", "an empty cast gives an empty text, never a missing value");
  assert.deepEqual(model.completeEvent(entry, data, {action: "hologram_move", from: "ada", text: "x"}, "hologram"), {action: "hologram_move", to: "middle"},
                   "a change of action takes the old action's settings away and starts the new one's");
  assert.deepEqual(model.completeEvent(entry, data, {action: "show"}), {action: "show"});
});

test("a link is told by its two tiles with its id in the title, and an id that is no link is told as it is defect", () => {
  // Defect: the link buttons read "laptop->server".
  // Fix: a link whose ends are choices from a list of the content is said by the texts those items show.
  const entry = readEntry("isometric");
  const choices = model.collectTargetChoices(entry, entry.example.data);
  const link = choices.find((choice) => choice.idKind === "link");
  assert.equal(link.label, "Your laptop → Web server");
  assert.equal(link.title, "laptop->server");
  assert.equal(choices.find((choice) => choice.id === "laptop").label, "Your laptop");
  const stale = model.collectTargetChoices(entry, {...entry.example.data, links: [{from: "laptop", to: "gone"}]}).find((choice) => choice.idKind === "link");
  assert.equal(stale.label, "laptop->gone", "a link to a tile that is gone is said as it is");
  assert.equal(stale.title, undefined);
  const machine = readEntry("state_machine");
  assert.equal(model.collectTargetChoices(machine, machine.example.data).find((choice) => choice.id === "new->paid").label, "New → Paid",
                "every tool whose link joins two chosen parts is told the same way");
});

test("a new device stands on no link, and a new link joins two devices that none joins defect", () => {
  // Defect: "Add" put the new device on the line between two others, and "+ Add" drew a second link over the first one.
  // Fix: the places a link runs over count as taken, and a link drawn back is the same link; with every two joined there is no more to add.
  const entry = readEntry("isometric");
  const {tiles: tileSchema, links: linkSchema} = entry.dataSchema.properties;
  const place = (id, column, row) => ({id, label: id, object: "laptop", column, row});
  const data = {tiles: [place("a", 0, 0), place("b", 3, 0), place("c", 0, 1)], links: [{from: "a", to: "b"}, {from: "c", to: "a"}]};
  const build = (listSchema, itemList) => buildListItem({listSchema, itemList, idWord: "item", record: data, dataSchema: entry.dataSchema, data});
  const {column, row} = build(tileSchema, data.tiles);
  assert.deepEqual([column, row], [4, 0]);
  assert.deepEqual(build(linkSchema, data.links), {from: "b", to: "c"});
  assert.equal(isEveryPairJoined(linkSchema, data.links, entry.dataSchema, data), false);
  assert.equal(isEveryPairJoined(linkSchema, [...data.links, {from: "c", to: "b"}], entry.dataSchema, data), true);
});

test("the buttons of an action are in sections by kind when the contract titles them, in the contract's order", () => {
  const entry = readEntry("isometric");
  assert.deepEqual(model.listTargetGroups(entry, "show", entry.example.data), [{title: "Tiles", idList: ["laptop", "server"]}, {title: "Links", idList: ["laptop->server"]}]);
  assert.deepEqual(model.listTargetGroups(entry, "show", {...entry.example.data, links: []}), [{title: "Tiles", idList: ["laptop", "server"]}], "a kind with no id is left out");
  assert.equal(model.listTargetGroups(entry, "nothing", entry.example.data), undefined);
  assert.equal(model.describeTargetRule(entry, "send", {}).isOrdered, true);
  assert.equal(model.describeTargetRule(entry, "show", {}).isOrdered, true);
  assert.equal(model.describeTargetRule(readEntry("pie"), "highlight", {}).isOrdered, false);
});

test("a new tile is named for its kind and no two tiles in a line or a grid share a place defect", () => {
  // Defect: "+ Add" gave a laptop called "Web server" (the example's second tile), and two tiles on one place hid each other.
  // Fix: a new item keeps no text another item shows, takes the first free place and says "Same place as" for a shared one.
  const entry = readEntry("isometric");
  const listSchema = entry.dataSchema.properties.tiles;
  const itemSchema = listSchema.items;
  const sibling = entry.example.data.tiles;
  const copy = {id: "server", label: "Web server", object: "server"};
  assert.equal(model.chooseNewShownText(copy, listSchema, itemSchema, copy, sibling).label, "Server", "a text another tile shows becomes the kind's word");
  assert.equal(model.chooseNewShownText({id: "x", label: "Laptop", object: "laptop"}, listSchema, itemSchema, copy, sibling).label, "Laptop", "another kind than the example's: its word");
  assert.equal(model.chooseNewShownText({id: "x", label: "Server", object: "server"}, listSchema, itemSchema, copy, [{label: "Server"}]).label, "Server 2", "a number when held");
  assert.deepEqual(model.chooseNewShownText({id: "x"}, listSchema, itemSchema, copy, sibling), {id: "x"}, "an item with no text is left as it is");
  assert.equal(model.chooseNewShownText("x", listSchema, itemSchema, copy, sibling), "x", "a plain value is left as it is");
  assert.equal(model.chooseNewShownText(undefined, listSchema, itemSchema, copy, sibling), undefined, "a missing value is left as it is");

  const distinct = {keys: ["column", "row"], unset: ["index", 0]};
  assert.deepEqual(rules.findSharedPlaces([{column: 0, row: 0}, {column: 1, row: 0}, {column: 0, row: 0}], distinct), [{index: 2, otherIndex: 0}]);
  assert.deepEqual(rules.findSharedPlaces([{id: "a"}, {id: "b"}], distinct), [], "tiles on the line have no place to share");
  assert.deepEqual(rules.findSharedPlaces([{column: 1}, {id: "b"}], distinct), [], "the second tile stands at column 1 of the line only when placed");
  assert.deepEqual(rules.findSharedPlaces([{id: "a"}, {column: 1}], distinct), [], "an unplaced tile has no place of its own");
  assert.deepEqual(rules.findSharedPlaces([{column: 1, row: 0}, {column: 1}], distinct), [{index: 1, otherIndex: 0}], "a missing row is row 0");
  assert.deepEqual(rules.findSharedPlaces([], distinct), []);
  const placedItem = {properties: {column: {minimum: 0, maximum: 3}, row: {minimum: 0, maximum: 3}}};
  assert.deepEqual(rules.findFreePlace([{id: "a"}, {id: "b"}], placedItem, distinct), {}, "no tile is placed: the new one stands on the line too");
  assert.deepEqual(rules.findFreePlace([{column: 0, row: 0}, {column: 1, row: 0}], placedItem, distinct), {column: 2, row: 0});
  assert.deepEqual(rules.findFreePlace([{column: 0, row: 0}, {column: 1, row: 0}, {column: 2, row: 0}, {column: 3, row: 0}], placedItem, distinct), {column: 0, row: 1}, "the first key runs first");
  assert.deepEqual(rules.findFreePlace([{column: 0, row: 0}], {properties: {column: {minimum: 0, maximum: 0}, row: {minimum: 0, maximum: 0}}}, distinct), {}, "no place left");
  assert.deepEqual(rules.findFreePlace([], placedItem, distinct), {}, "a list with no items");
});

test("a grid follows each change of its rows' and its columns' names: a new one is zeros, a removed or moved one takes its numbers along defect", () => {
  // Defect: a new row stopped the scene ("values must be 3 rows of 2 numbers") and a moved row name left its numbers behind.
  // Fix: `followGridEdit` changes the numbers the way the names changed.
  const grid = [[1, 2], [3, 4]];
  assert.deepEqual(rules.followGridEdit(grid, "row", {kind: "add"}, 2), [[1, 2], [3, 4], [0, 0]]);
  assert.deepEqual(rules.followGridEdit(grid, "column", {kind: "add"}, 3), [[1, 2, 0], [3, 4, 0]]);
  assert.deepEqual(rules.followGridEdit(grid, "row", {kind: "remove", index: 0}, 2), [[3, 4]]);
  assert.deepEqual(rules.followGridEdit(grid, "column", {kind: "remove", index: 0}, 1), [[2], [4]]);
  assert.deepEqual(rules.followGridEdit(grid, "row", {kind: "move", index: 0, direction: 1}, 2), [[3, 4], [1, 2]]);
  assert.deepEqual(rules.followGridEdit(grid, "column", {kind: "move", index: 1, direction: -1}, 2), [[2, 1], [4, 3]]);
  assert.deepEqual(rules.followGridEdit(grid, "row", {kind: "move", index: 1, direction: 1}, 2), grid, "a move past the end changes nothing");
  assert.deepEqual(rules.followGridEdit(undefined, "row", {kind: "add"}, 2), [[0, 0]], "a grid that is missing starts with the new row");
  assert.deepEqual(rules.followGridEdit(undefined, "column", {kind: "add"}, 1), [], "a missing grid has no row to widen");
  assert.deepEqual(rules.followGridEdit([[1, 2], "x"], "column", {kind: "add"}, 3), [[1, 2, 0], "x"], "a row that is no list stays");
});

test("a heat map names its rows and columns as ids and its cells by the row and the column joined, and a rename follows into them defect", () => {
  // Defect: a cell to frame was typed ("South|Jul") and a renamed row left a stale name that framed a whole column.
  // Fix: `target_cells` chooses a row and a column from the content, and a renamed row or column follows into the cells.
  const entry = readEntry("heat_map");
  const data = entry.example.data;
  const cells = model.listTargetCells(entry, "highlight", data);
  assert.deepEqual(cells.rowList.map((row) => row.id), ["North", "South"]);
  assert.deepEqual(cells.columnList.map((column) => column.id), ["Jan", "Jul"]);
  assert.equal(cells.join, "|");
  assert.deepEqual(model.readCellTarget(cells, "South|Jul"), {rowId: "South", columnId: "Jul"});
  assert.equal(model.readCellTarget(cells, "Gone|Jul"), null, "a cell of a row that is gone");
  assert.equal(model.readCellTarget(cells, "South"), null, "a row alone is no cell");
  assert.equal(model.readCellTarget(cells, "South|Jul|x"), null, "three parts are no cell");
  assert.equal(model.listTargetCells(entry, "show", data), null, "an action with no cells");
  assert.equal(model.findTargetCells(entry, "show"), null);
  assert.deepEqual(model.findTargetCells({actions: {x: {target_cells: {rows: "r[]", columns: "", join: "|"}}}}, "x"), null, "a half-written rule is none");

  const scene = {data, animations: [{events: [{action: "show"}]}, {events: [{action: "highlight", targets: ["South|Jul", "North", "Jan", "Gone|Jul"]}]}]};
  const renamed = model.changeSceneContent(entry, scene, {...data, rows: ["North", "Mid"]});
  assert.deepEqual(renamed.animations[1].events[0].targets, ["Mid|Jul", "North", "Jan", "Gone|Jul"], "the renamed row follows into its cell and its own button");
  const renamedColumn = model.changeSceneContent(entry, scene, {...data, columns: ["Jan", "July"]});
  assert.deepEqual(renamedColumn.animations[1].events[0].targets, ["South|July", "North", "Jan", "Gone|July"], "every cell with the column in it follows, a stale one too");
  const missing = findMissingTargets(entry, {data, animations: scene.animations});
  assert.deepEqual(missing.map((target) => target.id), ["Gone|Jul"], "a cell that names a row the content lacks is missing; a row, a column and a held cell are not");
  const stale = findMissingTargets(entry, {data, animations: [{events: [{action: "highlight", targets: ["South|Nov"]}]}]});
  assert.deepEqual(stale.map((target) => target.id), ["South|Nov"], "a held row with a column that is gone");
});

test("a new row or column name is its title and a number when held, and a text that may be empty or a value that is there stays defect", () => {
  // Defect: a new row of a heat map was an empty name, which the checker refuses ("should be non-empty"), so the scene stopped.
  // Fix: a plain text that must not be empty starts as the item's title, numbered until no other item holds it.
  const row = {type: "string", title: "Row", minLength: 1};
  assert.equal(model.fillNewPlainText("", row, ["North", "South"]), "Row");
  assert.equal(model.fillNewPlainText("", row, ["Row"]), "Row 2");
  assert.equal(model.fillNewPlainText("", row, ["Row", "Row 2"]), "Row 3");
  assert.equal(model.fillNewPlainText("", {...row, minLength: undefined}, []), "", "a text that may be empty stays empty");
  assert.equal(model.fillNewPlainText("", {type: "string", minLength: 1}, []), "", "no title to name it by");
  assert.equal(model.fillNewPlainText("East", row, []), "East", "a value that is there stays");
  assert.deepEqual(model.fillNewPlainText({id: "x"}, row, []), {id: "x"}, "an object item is left as it is");
  assert.equal(model.fillNewPlainText(undefined, row, []), undefined, "a missing value is left as it is");
});

test("the hosts' cast may not repeat a host, and the checker's sentence about it is said in the form's words", () => {
  const entry = readEntry("hosts");
  assert.equal(entry.dataSchema.properties.cast.uniqueItems, true);
  assert.deepEqual(entry.dataSchema.properties.cast.items.enum, ["ada", "milo", "bit", "byte", "vex", "nova", "pixel"], "the hosts the studio has");
});
