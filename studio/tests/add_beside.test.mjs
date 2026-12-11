import {test} from "node:test";
import assert from "node:assert/strict";

import {addBeside, addUnder} from "../web/src/field_pick.js";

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

test("Add under on the picture gives a tree's box a child of its own", () => {
  const tree = {root: {id: "site", label: "site", children: [{id: "src", label: "src"}]}};
  const underTop = addUnder(tree, "root", "label");
  assert.equal(underTop.field, "root.children.1");
  assert.deepEqual(underTop.data.root.children[1], {id: "item", label: "New"});
  const underLeaf = addUnder(tree, "root.children.0", "label");
  assert.equal(underLeaf.field, "root.children.0.children.0");
  assert.deepEqual(underLeaf.data.root.children[0].children, [{id: "item", label: "New"}]);
});
