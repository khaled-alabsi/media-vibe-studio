// A tree and a mind map in the Studio: what may hang under a thing, its colour in the bar, and the words of the example that are still there.
// Run: node --test studio/tests/branches.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {listExampleWordsLeft} from "../web/src/experience_model.js";
import {findUnderButton, listPickedChoices, writeFieldValue} from "../web/src/field_pick.js";
import {buildSceneFromTemplate, changeSceneContent} from "../web/src/project_model.js";
import {expandSchemaRefs} from "../web/src/schema_rules.js";

const TEMPLATE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATE_DIR, `${name}.contract.json`), "utf8"));
  return {name, dataSchema: expandSchemaRefs(contract.data_schema), ids: contract.ids, actions: contract.actions, example: contract.example};
}

const [map, tree] = [readEntry("mind_map"), readEntry("tree")];

test("nothing is offered under the last ideas of a mind map defect", () => {
  // Defect: "Add under" on a smaller branch wrote a list the tool does not take, and the scene stopped. Fix: the button stands only where a list may hang.
  const {data} = map.example;
  assert.deepEqual(findUnderButton(map.dataSchema, data, "centre"), {words: "Add a branch", isFull: false});
  assert.deepEqual(findUnderButton(map.dataSchema, data, "centre.children.0"), {words: "Add a branch", isFull: false});
  assert.equal(findUnderButton(map.dataSchema, data, "centre.children.0.children.0"), null);
  assert.deepEqual(findUnderButton(tree.dataSchema, tree.example.data, "root.children.0.children.0"), {words: "Add under", isFull: false});
  const full = {root: {id: "a", label: "A", children: Array.from({length: 5}, (_, at) => ({id: `b${at}`, label: "B"}))}};
  assert.equal(findUnderButton(tree.dataSchema, full, "root").isFull, true);
});

test("the colour of a branch and of a box is chosen in the bar defect", () => {
  // Defect: a mind map had no colour box, and a tree's was deep in the form. Fix: the list names it, so the bar offers it.
  const [choice] = listPickedChoices(map.dataSchema, map.example.data, "centre.children.1");
  assert.equal(choice.path, "centre.children.1.colour");
  assert.equal(choice.value, "");
  assert.equal(choice.optionList.some((option) => option.value === "warning"), true);
  assert.deepEqual(listPickedChoices(map.dataSchema, map.example.data, "centre.children.1.children.0"), [], "a smaller branch takes its branch's colour");
  assert.equal(listPickedChoices(tree.dataSchema, tree.example.data, "root.children.0.children.0")[0].path, "root.children.0.children.0.style");
  const cleared = writeFieldValue({root: {id: "a", style: "danger"}}, "root.style", undefined);
  assert.deepEqual(cleared, {root: {id: "a"}}, "back to the tool's own colour, the box is empty");
});

test("a branch keeps its colour when another is removed or moved defect", () => {
  // Defect: the branches took their colours by place, so removing one gave others new colours. Fix: a branch that changes place gets the colour it was drawn in.
  const scene = buildSceneFromTemplate(map, "scene-1", "Map");
  const {centre} = scene.data;
  const [html, css, js] = centre.children;
  const colourOf = (children) => changeSceneContent(map, scene, {centre: {...centre, children}}).data.centre.children.map((child) => [child.id, child.colour]);
  assert.deepEqual(colourOf([css, js]), [["css", "secondary"], ["js", "success"]]);
  assert.deepEqual(colourOf([css, html, js]), [["css", "secondary"], ["html", "primary"], ["js", "success"]]);
  assert.deepEqual(colourOf([html, {...css, label: "Style"}, js]).map(([, colour]) => colour), [undefined, undefined, undefined], "nothing is written while everyone stays in place");
});

test("the words of the example that are still in the content are named defect", () => {
  // Defect: after the first change the line about the example was gone, while words of it came up in a later animation. Fix: the line names what is left.
  const scene = buildSceneFromTemplate(map, "scene-1", "Map");
  assert.deepEqual(listExampleWordsLeft(scene, map), ["A web page", "HTML", "tags", "CSS", "layout", "JavaScript", "clicks"]);
  const {centre} = scene.data;
  const own = {...scene, data: {centre: {...centre, label: "Better sleep", children: [{...centre.children[0], label: "Light"}]}}};
  assert.deepEqual(listExampleWordsLeft(own, map), ["tags"]);
  assert.deepEqual(listExampleWordsLeft({...own, data: {centre: {id: "x", label: "Mine", children: []}}}, map), []);
});
