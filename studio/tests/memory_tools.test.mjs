// The tools that show what a machine's memory holds: hardware_stack and pc_build.
// Run: node --test studio/tests/memory_tools.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, findListLimits, listPickedChoices, sayPickedName, sayPull, sayPullHint} from "../web/src/field_pick.js";
import {fitNumbers} from "../web/src/fit_numbers.js";
import {listImpossible} from "../web/src/impossible_values.js";
import {changeSceneContent, listActionTargetIds} from "../web/src/project_model.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, example: contract.example, dataSchema: contract.data_schema, actions: contract.actions, ids: contract.ids};
}

const hardware = readEntry("hardware_stack");
const computer = readEntry("pc_build");
const makeScene = (entry, data = entry.example.data) => ({id: "scene-1", title: "T", template: entry.name, data, animations: [{words: "", mood: "calm", events: [{action: "show"}]}]});

test("a new part of a memory has a kind, and so a colour, that no other part has defect", () => {
  // Defect: a part added beside the model was a second "The model" in the same red. Fix: it takes the next kind nobody has (`takes_free`).
  const added = addBeside(hardware.example.data, "parts.1", "title", hardware.dataSchema).data.parts;
  assert.deepEqual(added.map((part) => part.kind), ["model", "context", "other"]);
  const inComputer = addBeside(computer.example.data, "parts.0", "title", computer.dataSchema).data.parts;
  assert.deepEqual(inComputer.map((part) => part.kind), ["model", "context"]);
  assert.deepEqual(hardware.example.data.parts.map((part) => part.kind), ["model", "context"], "the parts there before are not touched");
});

test("a block keeps its colour when it goes to another place, and its colour can be chosen defect", () => {
  // Defect: the colour belonged to the place, so a block pulled to the top changed its colour and the others' too.
  const {data} = hardware.example;
  const [first, second, third] = data.blocks;
  const moved = changeSceneContent(hardware, makeScene(hardware), {...data, blocks: [second, first, third]});
  assert.deepEqual(moved.data.blocks.map(({id, style}) => [id, style]), [["ram", "primary"], ["gpu", "success"], ["ssd", "warning"]]);
  assert.equal(listPickedChoices(hardware.dataSchema, data, "blocks.0")[0].isColour, true);
});

test("the model's size follows its shares while it was their sum defect", () => {
  // Defect: "36.2 GB" stood under a model whose shares added up to something else, and stayed when a share changed.
  const {data} = computer.example;
  const withShare = (gb, note = data.model.note) => ({...data, model: {...data.model, note}, parts: [{...data.parts[0], place: [{block: "gpu1", gb}, data.parts[0].place[1]]}]});
  const noteAfter = (oldData, newData) => fitNumbers(computer, makeScene(computer, oldData), makeScene(computer, newData)).data.model.note;
  assert.equal(noteAfter(data, withShare(5)), "24.1 GB");
  assert.equal(noteAfter(withShare(11, "Q4, 30.1 GB file"), withShare(5, "Q4, 30.1 GB file")), "Q4, 24.1 GB file");
  assert.equal(noteAfter(withShare(11, "36.2 GB"), withShare(5, "36.2 GB")), "36.2 GB", "a size of the person's own stays");
  assert.equal(noteAfter(data, withShare(5, "35 GB")), "35 GB", "a size typed in the same change stays");
});

test("a share is named by its part and its memory, in the bar and in the note of a pull defect", () => {
  // Defect: the bar said "Gigabytes taken 13.2" and the note "Moved Where it sits, number 1.". Fix: its list says which box holds the memory (`named_in`).
  const {data} = hardware.example;
  const scene = makeScene(hardware);
  const noteOf = (path, box, gb) => sayPull(hardware.dataSchema, data, data, path, {[box]: gb});
  assert.equal(sayPickedName(hardware.dataSchema, scene, "parts.0.place.0", "parts.0.place.0.gb", hardware.actions), "Model in Graphics card");
  assert.equal(noteOf("parts.0.place.0", "parts.0.place.0.gb", 13.2), "Model in Graphics card set to 13.2");
  assert.equal(noteOf("blocks.1", "blocks.1.used_gb", 8), "Main memory: “Already used, in gigabytes” set to 8");
  assert.match(sayPullHint(hardware.dataSchema, data, "parts.0.place.0", true), /right for more/);
  assert.notEqual(findListLimits(hardware.dataSchema, data, "parts.0.place.0").orderUnseen, "");
});

test("a note the tool writes itself is called by its box, and names blocks only defect", () => {
  // Defect: the bar called the note "This item", and the form offered the parts, which a note cannot stand at.
  const scene = {...makeScene(hardware), animations: [{words: "", mood: "calm", events: [{action: "callout", targets: ["gpu"]}]}]};
  assert.equal(sayPickedName(hardware.dataSchema, scene, "animations.0.events.0", "animations.0.events.0.text", hardware.actions), "Words on the label");
  const idsOf = (entry, action) => listActionTargetIds(entry, action, entry.example.data);
  assert.deepEqual(idsOf(hardware, "callout"), ["gpu", "ram", "ssd"]);
  assert.deepEqual(idsOf(hardware, "highlight"), ["gpu", "ram", "ssd"]);
  assert.deepEqual(idsOf(computer, "label"), ["gpu1", "ram"]);
  assert.deepEqual(idsOf(computer, "mark"), ["qwen", "gpu1", "ram"]);
});

test("a new share sits in a memory the part is not in yet defect", () => {
  const added = addBeside(computer.example.data, "parts.0.place.0", "gb", {...computer.dataSchema});
  assert.deepEqual(new Set(added.data.parts[0].place.map(({block}) => block)).size, 2, "both memories are taken, so the third share goes where the first is");
  const {data} = hardware.example;
  const context = addBeside(data, "parts.1.place.0", "gb", hardware.dataSchema).data.parts[1].place;
  assert.deepEqual(context.map(({block}) => block).sort(), ["gpu", "ram", "ssd"]);
});

test("a memory that is too full points at the share that takes the most defect", () => {
  // Defect: the red line stood at the last part of the memory, also when an earlier one had been made too large.
  const data = structuredClone(hardware.example.data);
  data.parts[0].place[0].gb = 900;
  assert.deepEqual(Object.keys(listImpossible("hardware_stack", data)), ["parts.0.place.0.gb"]);
});
