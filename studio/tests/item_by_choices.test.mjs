// An item with no words of its own (a sankey's flow, an arrow) is named in the form by the words of the items it names:
// "Salary → Rent", never "Flows between boxes 2".
import {test} from "node:test";
import assert from "node:assert/strict";
import {sayItemByChoices} from "../web/src/project_model.js";

const SCHEMA = {properties: {
  nodes: {type: "array", shown_text: "name", items: {properties: {id: {type: "string"}, name: {type: "string"}}}},
  links: {type: "array", items: {properties: {from: {type: "string", choose_from: "nodes[].id"}, to: {type: "string", choose_from: "nodes[].id"},
                                              value: {type: "number"}}}},
}};
const DATA = {nodes: [{id: "pay", name: "Salary"}, {id: "rent", name: "Rent"}], links: [{from: "pay", to: "rent", value: 1200}]};

test("a flow is named by the words of the two boxes it joins", () => {
  assert.equal(sayItemByChoices(DATA.links[0], SCHEMA.properties.links.items, SCHEMA, DATA), "Salary → Rent");
});

test("an end that names no box is said by its id, and an item that names nothing gets no name", () => {
  assert.equal(sayItemByChoices({from: "pay", to: "gone", value: 1}, SCHEMA.properties.links.items, SCHEMA, DATA), "Salary → gone");
  assert.equal(sayItemByChoices({from: "", to: "", value: 1}, SCHEMA.properties.links.items, SCHEMA, DATA), undefined);
  assert.equal(sayItemByChoices({id: "pay", name: "Salary"}, SCHEMA.properties.nodes.items, SCHEMA, DATA), undefined);
});
