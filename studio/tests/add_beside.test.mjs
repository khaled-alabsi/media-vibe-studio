import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";

import {addBeside, addUnder, clampToLimits} from "../web/src/field_pick.js";

test("Add on the picture puts a new thing beside the picked one, with none of the example's words defect", () => {
  // Defect: "Add" put a box with the example's words at the end of the list, joined to nothing. Fix: the new thing follows
  // the picked one, reads "New" and takes the picked one's number; a flowchart's new box is joined to the picked box.
  const chart = {nodes: [{id: "a", label: "Order"}, {id: "b", label: "Pay", shape: "decision"}], edges: [{from: "a", to: "b"}]};
  const made = addBeside(chart, "nodes.0", "label");
  assert.equal(made.field, "nodes.1");
  assert.deepEqual(made.data.nodes, [{id: "a", label: "Order"}, {id: "item", label: "New"}, {id: "b", label: "Pay", shape: "decision"}]);
  assert.deepEqual(made.data.edges, [{from: "a", to: "b"}, {from: "a", to: "item"}]);
  assert.equal(chart.nodes.length, 2, "the old content stays");

  const pie = addBeside({slices: [{id: "item", label: "Rent", value: 40}]}, "slices.0", "label");
  assert.deepEqual(pie.data.slices[1], {id: "item2", label: "New", value: 40});
  assert.equal(addBeside(chart, "title", "label"), null, "a text that is no item of a list takes no neighbour");
});

test("a new row starts with no copy of the picked row's numbers defect", () => {
  // Defect: a new duel row showed the same bars as the one above, as if they were its own.
  const schema = {properties: {rows: {items: {required: ["label"], properties: {label: {type: "string"}, left_value: {type: "number"}}}},
                               slices: {items: {required: ["label", "value"]}}}};
  const rows = addBeside({rows: [{label: "Tests", left_value: 13}]}, "rows.0", "label", schema);
  assert.deepEqual(rows.data.rows[1], {label: "New"});
  const pie = addBeside({slices: [{label: "Rent", value: 40}]}, "slices.0", "label", schema);
  assert.deepEqual(pie.data.slices[1], {label: "New", value: 40}, "a number the tool needs is still given");
});

test("a new funnel level keeps the picked level's number, so the pour still draws defect", () => {
  // Defect: Add on a funnel level made a level with no number and the picture went dim with "pour needs a funnel whose every level has a value".
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/funnel.contract.json", import.meta.url), "utf8")).data_schema;
  const data = {shape: "funnel", levels: [{id: "a", name: "Visited", value: 1000}, {id: "b", name: "Paid", value: 90}]};
  const made = addBeside(data, "levels.0", "name", schema);
  assert.equal(made.data.levels[1].name, "New");
  assert.equal(made.data.levels[1].value, 1000);
});

test("a new curve of a function plot is made like the picked curve, so the picture still draws defect", () => {
  // Defect: Add on a curve made a curve with no formula and the picture went dim with "Formula in x of curve item is empty".
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/function_plot.contract.json", import.meta.url), "utf8")).data_schema;
  const data = {x_range: [-2, 2], curves: [{id: "f", label: "f(x)", formula: "x^2"}]};
  const made = addBeside(data, "curves.0", "label", schema);
  assert.equal(made.data.curves[1].formula, "x^2 + 0.8", "the same curve, seen beside the old one");
  assert.equal(made.data.curves[1].label, "New");
});

test("a new part of a figure copies the picked part's own settings, so the picture still draws defect", () => {
  // Defect: Add on a geometry triangle made a polygon with no corner points and the picture went dim.
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/geometry.contract.json", import.meta.url), "utf8")).data_schema;
  const data = {points: [{id: "A", at: [0, 0]}, {id: "B", at: [8, 0]}, {id: "C", at: [4, 5]}], parts: [{id: "tri", kind: "polygon", points: ["A", "B", "C"]}]};
  const made = addBeside(data, "parts.0", "id", schema);
  assert.deepEqual(made.data.parts[1].points, ["A", "B", "C"]);
  assert.equal(made.data.parts[1].kind, "polygon");
  assert.notEqual(made.data.parts[1].id, "tri");
});

test("a new contender of a score screen gets a value in every row, and a new row one value for each contender defect", () => {
  // Defect: Add on a contender or a row left the rows short of values and the picture went dim ("row score has 2 values for 3 players").
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/score_screen.contract.json", import.meta.url), "utf8")).data_schema;
  const data = {players: [{id: "a", name: "A"}, {id: "b", name: "B"}],
                rows: [{id: "r", label: "Score", values: [{text: "14", fill: 1}, {text: "12", fill: 0.8}]}]};
  const player = addBeside(data, "players.0", "name", schema);
  assert.equal(player.data.players.length, 3);
  assert.equal(player.data.rows[0].values.length, 3, "one value more for the new contender");
  assert.deepEqual(player.data.rows[0].values[0], {text: "14", fill: 1}, "the values of the others keep their places");
  assert.deepEqual(player.data.rows[0].values[2], {text: "12", fill: 0.8});
  const row = addBeside(data, "rows.0", "label", schema);
  assert.equal(row.data.rows[1].values.length, 2, "the new row has one value for each contender");
  assert.ok(row.data.rows[1].values.every((value) => typeof value.text === "string" && value.text !== ""));
});

test("a new stat block comes with numbers to type, so the scene still draws defect", () => {
  // Defect: Add on a block made a block with no numbers, and the whole picture went dim with "The numbers is needed". It has the neighbour's units, each number 0.
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/stat_blocks.contract.json", import.meta.url), "utf8")).data_schema;
  const data = {blocks: [{id: "short", label: "1,000 tokens", numbers: [{value: 715, decimals: 1, unit: "tokens a second"}, {value: 3, unit: "x"}]}]};
  const made = addBeside(data, "blocks.0", "label", schema);
  assert.deepEqual(made.data.blocks[1], {id: "item", label: "New", numbers: [{value: 0, decimals: 1, unit: "tokens a second"}, {value: 0, unit: "x"}]});
});

test("a new table row has one cell for each column, its first cell New, so the scene still draws defect", () => {
  // Defect: Add on a row made {id, "0": "New"} with no cells, and the picture said "Cells, one per column is needed".
  const data = {columns: ["Model", "Works", "Broken"], rows: [{id: "haiku", cells: ["Claude Haiku", "13", "0"]}]};
  const made = addBeside(data, "rows.0", "cells.0");
  assert.deepEqual(made.data.rows[1], {id: "item", cells: ["New", "", ""]});
});

test("a new scatter dot is a pair of numbers between the picked dot and the next one defect", () => {
  // Defect: Add on a dot made {label: "New"}, and the picture said it is not of type array.
  const data = {groups: [{id: "a", points: [[10, 20], [30, 60], [90, 100]]}]};
  assert.deepEqual(addBeside(data, "groups.0.points.0", "label").data.groups[0].points[1], [20, 40]);
  assert.deepEqual(addBeside(data, "groups.0.points.2", "label").data.groups[0].points[3], [150, 140], "after the last one it goes on the way the line ran");
  assert.deepEqual(addBeside({groups: [{points: [[5, 5]]}]}, "groups.0.points.0", "label").data.groups[0].points[1], [5, 5]);
});

test("a new Venn circle is named by the circle's own words and a new thing is in the circles of the picked one defect", () => {
  // Defect: Add on a circle made {id, label: "New"}: no name, and the scene refused the unknown "label"; Add on a thing made
  // a thing in no circle, and the whole picture went dim.
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/venn.contract.json", import.meta.url), "utf8")).data_schema;
  const data = {sets: [{id: "a", name: "Cats"}, {id: "b", name: "Dogs"}], items: [{id: "purr", text: "Purr", in: ["a", "b"]}]};
  const circle = addBeside(data, "sets.0", "label", schema);
  assert.deepEqual(circle.data.sets[1], {id: "item", name: "New"});
  assert.equal(circle.textKey, "name", "the words typed next go into the circle's name");
  const thing = addBeside(data, "items.0", "text", schema);
  assert.deepEqual(thing.data.items[1], {id: "item", text: "New", in: ["a", "b"]});
  assert.notEqual(thing.data.items[1].in, data.items[0].in, "the circles are a copy of their own");
});

test("a new case, period or group gets the parts its tool needs, shaped like the picked one's, with zeros defect", () => {
  // Defect: Add on a bar chart's case, a racing bars period or a scatter group made an item with no numbers or no dots, and
  // the picture went dim ("'values' is a required property").
  const schemaOf = (tool) => JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${tool}.contract.json`, import.meta.url), "utf8")).data_schema;
  const bars = {series: [{id: "a", title: "A"}, {id: "b", title: "B"}], cases: [{id: "rent", title: "Rent", values: [900, 950]}]};
  assert.deepEqual(addBeside(bars, "cases.0", "title", schemaOf("bar_panels")).data.cases[1].values, [0, 0]);
  const race = {items: [{id: "x", name: "X"}, {id: "y", name: "Y"}], periods: [{label: "2000", values: {x: 5, y: 7}}]};
  assert.deepEqual(addBeside(race, "periods.0", "label", schemaOf("racing_bars")).data.periods[1].values, {x: 0, y: 0});
  const dots = {groups: [{id: "g", label: "G", points: [[1, 2], [3, 4]]}]};
  assert.deepEqual(addBeside(dots, "groups.0", "label", schemaOf("scatter")).data.groups[1].points, [[2, 3]], "one dot, in the middle of the picked group's, so the group is seen");
});

test("a new thing starts with values its boxes take, at a place no other thing holds defect", () => {
  // Defect: a new photo was named "New", which its box refuses, a new country was its neighbour's a second time, and a new face lay under the old one.
  // Fix: finishNewItem gives a small name where only those are taken, leaves a known name to choose, and finds a free place.
  const schemaOf = (tool) => JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${tool}.contract.json`, import.meta.url), "utf8")).data_schema;
  const stops = {stops: [{id: "first", src: "resource:a.jpg"}]};
  assert.match(addBeside(stops, "stops.0", "id", schemaOf("tour_photos")).data.stops[1].id, /^[a-z0-9_-]+$/);
  const shaded = {shades: [{country: "France", style: "primary"}]};
  assert.notEqual(addBeside(shaded, "shades.0", "country", schemaOf("map")).data.shades[1].country, "France");
  const faces = {photo: "resource:a.jpg", faces: [{id: "a", name: "A", x: 0.75, y: 0.3, w: 0.2, h: 0.2}]};
  const made = addBeside(faces, "faces.0", "name", schemaOf("face_tour")).data.faces[1];
  assert.ok(made.x !== 0.75 || made.y !== 0.3, JSON.stringify(made));
  assert.ok(made.x + made.w <= 1 && made.y + made.h <= 1, `the whole box is on the photo: ${JSON.stringify(made)}`);
});

test("the keys of a table after it grew take no new key of their own defect", () => {
  // Defect: "Add" on a key of the grown table made a key the first table lacks, and the scene was refused.
  // Fix: a list that copies another one (`copies_into`) gains its items with that one alone.
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/hash_table.contract.json", import.meta.url), "utf8")).data_schema;
  const data = {entries: [{key: "cat", bucket: 1}], resize: {buckets: 8, entries: [{key: "cat", bucket: 1}]}};
  assert.equal(addBeside(data, "resize.entries.0", "key", schema), null);
  assert.equal(addBeside(data, "entries.0", "key", schema).data.entries.length, 2);
});

test("a new jump or shaded interval has the size or the end its tool needs defect", () => {
  // Defect: Add on a number line's jump or interval made one with no size and no end; the picture went dim.
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/number_line.contract.json", import.meta.url), "utf8")).data_schema;
  const data = {jumps: [{id: "up5", from: -3, by: 5}], intervals: [{id: "between", from: -1, to: 4, closed: [true, false]}]};
  assert.equal(addBeside(data, "jumps.0", "label", schema).data.jumps[1].by, 5);
  assert.equal(addBeside(data, "intervals.0", "label", schema).data.intervals[1].from, -1);
});

test("a new map route is a copy with no words the route cannot hold defect", () => {
  // Defect: Add on a route made {from, to, label: "New"}, and the scene refused the unknown "label".
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/map.contract.json", import.meta.url), "utf8")).data_schema;
  const data = {places: [{id: "a", name: "A", lon: 1, lat: 2}, {id: "b", name: "B", lon: 3, lat: 4}], routes: [{id: "r", from: "a", to: "b"}]};
  const made = addBeside(data, "routes.0", "label", schema);
  assert.deepEqual(made.data.routes[1], {id: "item", from: "b", to: "a"}, "it joins two places no other route joins, so it is seen");
  assert.equal(made.textKey, null, "no box of the new route takes the words typed next");
});

test("a new plain number in a list is a number, so the scene still draws defect", () => {
  // Defect: Add on an atom's shell (a plain number) made {label: "New"}, which is no number.
  assert.deepEqual(addBeside({shells: [2, 8, 1]}, "shells.1", "label").data.shells, [2, 8, 8, 1]);
});

test("a new request and answer has a request and no stray words defect", () => {
  // Defect: Add on a request card wrote "path": "New" onto the exchange itself and gave it no request; the picture went dim for good.
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/request_response.contract.json", import.meta.url), "utf8")).data_schema;
  const exchange = (data) => addBeside(data, "exchanges.0", "path", schema).data.exchanges[1];
  const made = exchange({exchanges: [{request: {method: "POST", path: "/orders"}, response: {status: 201}}]});
  assert.equal(made.path, undefined, "no stray path on the exchange");
  assert.deepEqual(made.request, {method: "GET", path: "/new"}, "one of its own, no copy of the first");
});

test("a new hash table entry is a word and the picked entry's bucket defect", () => {
  // Defect: Add on an entry (a pair of a word and a number) made {label: "New"}, which is no pair; then the new key went to
  // bucket 0 instead of the bucket of the key it was added beside.
  assert.deepEqual(addBeside({entries: [["apple", 3], ["pear", 5]]}, "entries.0", "label").data.entries[1], ["New", 3]);
});

test("a new item whose words are New gets a name no other item has, so a typed name lands on the item clicked defect", () => {
  // Defect: three Adds gave three layers named "New"; a name typed over the fifth row went into the first "New".
  const data = {layers: [{id: "a", label: "Link"}, {id: "n1", label: "New"}, {id: "n2", label: "New 2"}]};
  assert.equal(addBeside(data, "layers.0", "label").data.layers[1].label, "New 3");
  assert.equal(addBeside({layers: [{id: "a", label: "Link"}]}, "layers.0", "label").data.layers[1].label, "New", "the first one is just New");
  assert.deepEqual(addBeside({names: ["a", "New"]}, "names.0", "label").data.names, ["a", "New 2", "New"]);
});

test("a thing dragged on its drawing keeps its place inside the limits of its boxes defect", () => {
  // Defect: dragging a device of an isometric scene with 8 devices wrote column 6 where the box takes 0 to 5, and the picture went dim.
  const schema = {properties: {tiles: {type: "array", items: {type: "object", properties: {
    column: {type: "number", minimum: 0, maximum: 5}, row: {type: "number", minimum: 0, maximum: 5}}}}}};
  assert.deepEqual(clampToLimits(schema, {"tiles.3.column": 6, "tiles.3.row": -2}), {"tiles.3.column": 5, "tiles.3.row": 0});
  assert.deepEqual(clampToLimits(schema, {"tiles.3.column": 4}), {"tiles.3.column": 4}, "a value inside the limits is kept");
  assert.deepEqual(clampToLimits(schema, {"animations.0.x": 99}), {"animations.0.x": 99}, "a path with no limits is kept");
});

test("a thing dragged to the frame's edge keeps its whole picture inside the frame defect", () => {
  // Defect: dragging a motion thing on a phone set its middle to 1080 where the box takes 150 to 930 for a 300 wide picture.
  const schema = {properties: {items: {type: "array", items: {type: "object", properties: {
    width: {type: "number"}, x: {type: "number", frame_range: {axis: "x", half_of: "width"}}}}}}};
  const data = {items: [{width: 300, x: 500}]};
  assert.deepEqual(clampToLimits(schema, {"items.0.x": 1080}, [1080, 1920], data), {"items.0.x": 930});
  assert.deepEqual(clampToLimits(schema, {"items.0.x": 20}, [1080, 1920], data), {"items.0.x": 150});
});

test("a new part of a kind that needs a size has its size, the way the kind's rule asks defect", () => {
  // Defect: Add on the x-ray's graphics card made a card with no memory size ("a card needs its size in gb") though the form showed 32.
  const schema = JSON.parse(readFileSync(new URL("../../renderer_web/templates/laptop_xray.contract.json", import.meta.url), "utf8")).data_schema;
  const data = {blocks: [{id: "gpu", title: "RTX A2000", kind: "card", gb: 4}]};
  const made = addBeside(data, "blocks.0", "title", schema).data.blocks[1];
  assert.equal(made.kind, "card");
  assert.equal(made.gb, 4);
});

test("Add under on the picture gives a tree's box a child of its own", () => {
  const tree = {root: {id: "site", label: "site", children: [{id: "src", label: "src"}]}};
  const underTop = addUnder(tree, "root", "label");
  assert.equal(underTop.field, "root.children.1");
  assert.deepEqual(underTop.data.root.children[1], {id: "item", label: "New"});
  const underLeaf = addUnder(tree, "root.children.0", "label");
  assert.equal(underLeaf.field, "root.children.0.children.0");
  assert.deepEqual(underLeaf.data.root.children[0].children, [{id: "item", label: "New"}]);
});
