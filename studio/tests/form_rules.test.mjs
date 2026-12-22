// What the content form reads from a tool's schema: which boxes a kind or a device shows, when a box is red, the start text
// of a new list item, and the form's words for a problem the checker found. Run: node --test studio/tests/form_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as rules from "../web/src/schema_rules.js";
import * as problem from "../web/src/form_problem.js";

const TEMPLATES_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)),
                                   "../../renderer_web/templates");

// Give me a tool as the studio's catalogue gives it, read from the tool's own contract file.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

// Defect: every element of an app screen showed all seven boxes; a heading's Side and Tone and a phone's Address changed
// nothing in the picture. Fix: a box the contract says is `shown_for` some choices is shown only for them.
test("the app screen shows a box only for the kinds and the device its contract names defect", () => {
  const elementSchema = readEntry("app_screen").dataSchema.properties.elements.items;
  const isShown = (key, record) => rules.isShownForRecord(elementSchema.properties[key], elementSchema, record);
  const shownKeys = (record) => Object.keys(elementSchema.properties).filter((key) => isShown(key, record));
  assert.deepEqual(shownKeys({kind: "heading"}), ["id", "kind", "text"]);
  assert.deepEqual(shownKeys({kind: "input"}), ["id", "kind", "text", "placeholder", "secret"]);
  assert.deepEqual(shownKeys({kind: "message"}), ["id", "kind", "text", "side"]);
  assert.deepEqual(shownKeys({kind: "notice"}), ["id", "kind", "text", "tone"]);
  assert.deepEqual(shownKeys({}), ["id", "kind", "text"], "a record with no kind yet is the first choice, a heading");
  const screenSchema = readEntry("app_screen").dataSchema;
  const isUrlShown = (record) => rules.isShownForRecord(screenSchema.properties.url, screenSchema, record);
  assert.equal(isUrlShown({device: "browser"}), true);
  assert.equal(isUrlShown({device: "phone"}), false);
  assert.equal(isUrlShown({}), true, "a record with no device yet is the first choice, a browser");
});

test("a pair whose two boxes are both emptied is left out, and a zero that was typed is kept defect", () => {
  // Defect: a function plot's vertical axis, emptied to be "fitted to the curves" as its help says, was kept as 0 to 0, and the scene could not be drawn.
  // Fix: a pair with every box emptied is no pair; one box emptied still holds its empty value, and a typed zero is no emptied box.
  const change = (held, emptiedList, index, next) => rules.changePairPlace({held, emptiedList, index, next, emptyValueList: [0, 0]});
  const once = change([-4, 4], [], 0, undefined);
  assert.deepEqual(once, {value: [0, 4], emptiedList: [0]});
  assert.deepEqual(change(once.value, once.emptiedList, 1, undefined), {value: undefined, emptiedList: [0, 1]});
  assert.deepEqual(change([-4, 0], [], 1, undefined), {value: [-4, 0], emptiedList: [1]});
  assert.deepEqual(change([0, 4], [], 1, undefined), {value: [0, 0], emptiedList: [1]}, "the 0 of the first box was typed: the pair stays");
  assert.deepEqual(change(undefined, [0, 1], 0, 2), {value: [2, 0], emptiedList: [1]}, "a pair left out, then one box typed");
  assert.deepEqual(change([-4, 4], [0, 1], 0, undefined), {value: [0, 4], emptiedList: [0]}, "after an undo the second box holds 4 again");
});

test("a JSON box shows a change made elsewhere, and keeps a text that is half typed defect", () => {
  // Defect: after a place of a screen recording was dragged on the picture, its JSON box still showed the old place.
  assert.equal(rules.isJsonTextOutdated('{"y": 0.18}', {y: 0.032}), true);
  assert.equal(rules.isJsonTextOutdated('{\n "y": 0.18\n}', {y: 0.18}), false, "the same part in other spacing is not outdated");
  assert.equal(rules.isJsonTextOutdated('{"y": 0.', {y: 0.032}), false, "a text half typed is kept");
  assert.equal(rules.isJsonTextOutdated("", undefined), false);
  assert.equal(rules.isJsonTextOutdated("", {y: 1}), true, "a part appeared in an empty box");
});

test("a typed start of a decimal is held back while the box's least number would refuse it", () => {
  const least = {minimum: 0.05};
  assert.equal(rules.isTypedDecimalStart("0", least), true, "0 may become 0.6");
  assert.equal(rules.isTypedDecimalStart("0.", least), true);
  assert.equal(rules.isTypedDecimalStart("0.0", least), true);
  assert.equal(rules.isTypedDecimalStart("0.6", least), false, "a number the box accepts is committed");
  assert.equal(rules.isTypedDecimalStart("0.01", least), false, "0.01 cannot grow into a number the box accepts");
  assert.equal(rules.isTypedDecimalStart("0", {minimum: 0}), false, "0 is accepted here");
  assert.equal(rules.isTypedDecimalStart("0", {exclusiveMinimum: 0}), true, "0 is not more than 0, 0.5 is");
  assert.equal(rules.isTypedDecimalStart("0", {}), false, "a box with no limits commits at once");
  assert.equal(rules.isTypedDecimalStart("7", least), false);
});

test("a number boxsays its range in words and a number outside it is found", () => {
  assert.equal(rules.describeNumberRange({minimum: 1, maximum: 36}), "1 to 36");
  assert.equal(rules.describeNumberRange({minimum: 2}), "2 or more");
  assert.equal(rules.describeNumberRange({maximum: 50}), "up to 50");
  assert.equal(rules.describeNumberRange({}), "");
  const protons = readEntry("atom").dataSchema.properties.protons;
  assert.equal(rules.describeNumberRange(protons), "1 to 36");
  assert.equal(rules.isNumberOutside(protons, 99), true);
  assert.equal(rules.isNumberOutside(protons, 0), true);
  assert.equal(rules.isNumberOutside(protons, 36), false);
  assert.equal(rules.isNumberOutside(protons, 1), false);
  assert.equal(rules.isNumberOutside(protons, undefined), false, "an empty box is not red");
  assert.equal(rules.isNumberOutside({}, 99), false, "a box with no limits is never red");
});

test("a text that breaks its pattern or its least length is found, and an empty optional text is not", () => {
  const bits = readEntry("bits").dataSchema.properties.bits;
  assert.equal(rules.isTextOutsideSchema(bits, "10201", true), true);
  assert.equal(rules.isTextOutsideSchema(bits, "0101", true), false);
  assert.equal(rules.isTextOutsideSchema(bits, "1".repeat(13), true), true, "13 bits is past the pattern's 12");
  assert.equal(rules.isTextOutsideSchema(bits, "", true), true, "an empty required text does not match 1 to 12 bits");
  assert.equal(rules.isTextOutsideSchema(bits, "", false), false);
  assert.equal(rules.isTextOutsideSchema(bits, undefined, false), false);
  const label = readEntry("agenda").dataSchema.properties.stops.items.properties.label;
  assert.equal(rules.isTextOutsideSchema(label, "", true), true);
  assert.equal(rules.isTextOutsideSchema(label, "Why", true), false);
  assert.equal(rules.isTextOutsideSchema({type: "string"}, "", true), false, "a text with no rule is never red");
  assert.equal(rules.isTextOutsideSchema({pattern: "("}, "x", true), false, "a pattern the page cannot read is no reason to turn a box red");
});

test("a new list item starts with the example's text where the schema needs a text", () => {
  const stopSchema = readEntry("agenda").dataSchema.properties.stops.items;
  assert.deepEqual(rules.fillRequiredText({label: ""}, stopSchema, {label: "Where it fails"}), {label: "Where it fails"});
  assert.deepEqual(rules.fillRequiredText({label: ""}, stopSchema, undefined), {label: ""}, "no example: left as it was");
  assert.deepEqual(rules.fillRequiredText({label: "Mine"}, stopSchema, {label: "Where it fails"}), {label: "Mine"});
  const elementSchema = readEntry("app_screen").dataSchema.properties.elements.items;
  assert.deepEqual(rules.fillRequiredText({id: "", kind: "heading", text: ""}, elementSchema, {text: "Welcome back"}),
                   {id: "", kind: "heading", text: ""}, "a text no rule needs is left empty");
});

// Defect: "+ Add" on a list of plain values (a data structure's cells, an atom's shells) added `{}`, and the picture went dim
// with "values/6: {} is not of type 'string', 'number'". Fix: a new item that is not a record (a text, a number, a pair of
// numbers) is given back as it is, whatever its example item is, and only a record is filled from the example.
test("a new list item that is a plain value or a pair is left as it is, a record is filled, whatever the example holds defect", () => {
  const cellSchema = readEntry("data_structure").dataSchema.properties.values.items;
  const shellSchema = readEntry("atom").dataSchema.properties.shells.items;
  const pairSchema = {type: "array", items: {type: "number"}, minItems: 2, maxItems: 2};
  for (const exampleItem of [undefined, null, 5, "x", [1, 2], {label: "Where"}]) {
    assert.equal(rules.fillRequiredText("", cellSchema, exampleItem), "", `a new text cell stays empty, example ${JSON.stringify(exampleItem)}`);
    assert.equal(rules.fillRequiredText(0, shellSchema, exampleItem), 0, `a new shell stays 0, example ${JSON.stringify(exampleItem)}`);
    assert.deepEqual(rules.fillRequiredText([0, 0], pairSchema, exampleItem), [0, 0], `a new pair stays a pair, example ${JSON.stringify(exampleItem)}`);
  }
  assert.equal(rules.fillRequiredText(undefined, cellSchema, 5), undefined, "a missing item stays missing");
  assert.equal(rules.fillRequiredText(null, cellSchema, 5), null);
  const stopSchema = readEntry("agenda").dataSchema.properties.stops.items;
  assert.deepEqual(rules.fillRequiredText({label: ""}, stopSchema, 5), {label: ""}, "a record whose example is not a record is left as it is");
});

test("a new station, stage or number the schema needs starts from the example's text and number", () => {
  const stationSchema = readEntry("conveyor").dataSchema.properties.stations.items;
  const exampleStation = readEntry("conveyor").example.data.stations[1];
  assert.deepEqual(rules.fillRequiredText({id: "", label: "", seconds: 0.1}, stationSchema, exampleStation),
                   {id: "", label: "Test", seconds: 1.8}, "the name and the time of the example's station, the id left for the form to number");
  assert.deepEqual(rules.fillRequiredText({id: "", label: "", seconds: 0.1}, stationSchema, undefined), {id: "", label: "", seconds: 0.1},
                   "no example: left as it was");
  assert.deepEqual(rules.fillRequiredText({id: "", label: "", seconds: 0.1}, stationSchema, {label: 5, seconds: "x"}),
                   {id: "", label: "", seconds: 0.1}, "an example of other kinds is not copied");
  const stageSchema = readEntry("cycle").dataSchema.properties.stages.items;
  assert.deepEqual(rules.fillRequiredText({id: "", name: ""}, stageSchema, readEntry("cycle").example.data.stages[3]), {id: "", name: "Act"});
  assert.equal(rules.isTextOutsideSchema(stageSchema.properties.name, "", true), true, "an emptied stage name is red");
  assert.equal(rules.isTextOutsideSchema(stationSchema.properties.label, "", true), true, "an emptied station name is red");
});

// Defect: a stack's cells showed "at most 20" while the checker took 10, and the clock's start took a word or a number
// whatever its kind. Fix: the `allOf` pair the record matches is laid over the fields before they are drawn.
test("the schema a record's own choices make: a stack's cells stop at 10, a clock's start takes its kind's value defect", () => {
  const data = readEntry("data_structure").dataSchema;
  assert.equal(rules.applyMatchingRules(data, {kind: "stack"}).properties.values.maxItems, 10);
  assert.equal(rules.applyMatchingRules(data, {kind: "stack"}).properties.values.title, "Values in the cells", "the field keeps what the pair does not change");
  assert.equal(rules.applyMatchingRules(data, {kind: "array"}).properties.values.maxItems, 20);
  assert.equal(rules.applyMatchingRules(data, {kind: "queue"}).properties.values.maxItems, 20);
  assert.equal(rules.applyMatchingRules(data, {}).properties.values.maxItems, 20, "no kind yet is the first choice, an array");
  assert.equal(rules.applyMatchingRules(data, undefined).properties.values.maxItems, 20);
  assert.equal(rules.applyMatchingRules(data, null).properties.values.maxItems, 20);
  assert.equal(rules.applyMatchingRules(data, "stack").properties.values.maxItems, 20, "a value that is no record has no choice to read");
  assert.equal(data.properties.values.maxItems, 20, "the contract's own schema is not changed");
  const clock = readEntry("clock").dataSchema;
  const startOf = (mode) => rules.applyMatchingRules(clock, {mode}).properties.start;
  assert.equal(startOf("clock").type, "string");
  assert.equal(startOf("clock").pattern, "^\\d{1,2}:\\d{2}$");
  assert.equal(startOf("countdown").type, "number");
  assert.equal(startOf("stopwatch").type, "number");
  assert.equal(startOf("clock").title, "Time it starts at");
  assert.deepEqual(startOf("sundial").type, ["string", "number"], "a kind no pair names leaves the field as the contract wrote it");
  assert.equal(rules.applyMatchingRules(clock, {}).properties.start.type, "string", "no kind yet is the first choice, a clock");
  const plain = readEntry("pie").dataSchema;
  assert.equal(rules.applyMatchingRules(plain, {}), plain, "a schema with no pairs is given back as it is");
  assert.equal(rules.applyMatchingRules({}, {}).properties, undefined, "a schema with no fields stays without");
  const card = readEntry("text_card").dataSchema;
  assert.equal(rules.applyMatchingRules(card, {kind: "quote"}), card, "a pair that names only required fields changes no field");
});

test("a number or a word in one box is read as a number only when it is one, a decimal only where the field takes numbers defect", () => {
  // Defect: a cell showed a choice "is a name / a number" above its box, and 2.5 was kept as text. Fix: one box, a typed
  // number stays a number (a decimal too for a field that takes numbers), anything else stays as typed.
  const cell = readEntry("data_structure").dataSchema.properties.values.items;
  const whole = {type: ["integer", "string"]};
  const clockStart = readEntry("clock").dataSchema.properties.start;
  assert.equal(rules.isNumberOrTextSchema(cell), true);
  assert.equal(rules.isNumberOrTextSchema(whole), true);
  assert.equal(rules.isNumberOrTextSchema(clockStart), true);
  assert.equal(rules.isNumberOrTextSchema({type: "string"}), false);
  assert.equal(rules.isNumberOrTextSchema({type: ["string", "null"]}), false);
  assert.equal(rules.isNumberOrTextSchema({type: ["number", "boolean"]}), false);
  assert.equal(rules.isNumberOrTextSchema({}), false);
  assert.equal(rules.readNumberOrText("2", true), 2);
  assert.equal(rules.readNumberOrText("-3", true), -3);
  assert.equal(rules.readNumberOrText("2.5", true), 2.5);
  assert.equal(rules.readNumberOrText("2.5", false), "2.5", "a field that takes whole numbers keeps 2.5 as text");
  assert.equal(rules.readNumberOrText(" 7 ", true), 7);
  for (const text of ["", "x", "09:00", "2.", "-", ".5", "1e3", "2,5"]) {
    assert.equal(rules.readNumberOrText(text, true), text, `"${text}" stays as typed`);
  }
});

test("a checker's sentence about the data is said with the form's labels", () => {
  const agenda = readEntry("agenda");
  const agendaData = {look: "metro", stops: [{label: "a"}, {label: "b"}, {label: "c"}, {label: ""}]};
  const say = (entry, data, detail) => problem.sayFormProblem(entry, data, {code: "SPEC_SCHEMA", detail});
  assert.equal(say(agenda, agendaData, "agenda: stops/3/label: '' should be non-empty"),
               "Name of the stop (Stops of the route 4) is empty");
  assert.equal(say(agenda, {look: "metro", stops: [{label: "a"}, {label: "b"}, {}]}, "agenda: stops/2: 'label' is a required property"),
               "Name of the stop (Stops of the route 3) is needed");
  assert.equal(say(agenda, {look: "metro", stops: [{label: "a"}]}, "agenda: stops: [{'label': 'a'}] is too short"),
               "Stops of the route needs at least 2 items");
  const atom = readEntry("atom");
  assert.equal(say(atom, {...atom.example.data, protons: 99}, "atom: protons: 99 is greater than the maximum of 36"),
               "Number of protons must be 1 to 36, not 99");
  assert.equal(say(atom, {...atom.example.data, shells: [2, 25]}, "atom: shells/1: 25 is greater than the maximum of 18"),
               "Electrons on each shell 2 must be 0 to 18, not 25");
  const bits = readEntry("bits");
  assert.equal(say(bits, {bits: "10201"}, "bits: bits: '10201' does not match '^[01]{1,12}$'"),
               "The bits is not allowed: Only 0 and 1, up to 12 of them");
  const app = readEntry("app_screen");
  assert.equal(say(app, {elements: app.example.data.elements}, "app_screen: the data: 'device' is a required property"),
               "Browser or phone is needed");
});

// Defect: a negative number in a bar chart said "bar_panels: cases/0/values/0: -5 is not valid under any of the given
// schemas". Fix: the form's words, from the kind the value is, named by its measure.
test("a wrong number of a field of several kinds is said in the form's words, by its measure's name", () => {
  const bars = readEntry("bar_panels");
  const data = {series: [{id: "r", title: "Reading"}, {id: "w", title: "Writing"}],
                cases: [{id: "a", title: "Mistral", values: [-5, 137]}, {id: "b", title: "Llama", values: [3, [-1, 9]]}]};
  const say = (detail) => problem.sayFormProblem(bars, data, {code: "SPEC_SCHEMA", detail});
  assert.equal(say("bar_panels: cases/0/values/0: -5 is not valid under any of the given schemas"),
               "Reading (The cases, one bar each in every panel: Mistral) must be 0 or more, not -5");
  assert.equal(say("bar_panels: cases/1/values/1: [-1, 9] is not valid under any of the given schemas"),
               "Smallest (The cases, one bar each in every panel: Llama, Writing) must be 0 or more, not -1");
});

// Defect: the live view said "Cannot show this scene yet: data_structure: values/6: {} is not of type 'string', 'number'", and
// for a stack of 11 cells the checker's own "11 items, at most 10 allowed". Fix: the form's words, from the schema the record's
// own kind makes.
test("a wrong kind of value, a stack's 11th cell and a clock's start are said in the form's words defect", () => {
  const say = (entry, data, detail) => problem.sayFormProblem(entry, data, {code: "SPEC_SCHEMA", detail});
  const structure = readEntry("data_structure");
  const cells = (list, kind = "array") => ({...structure.example.data, kind, values: list});
  assert.equal(say(structure, cells([1, 2, 3, 4, 5, 6, {}]), "data_structure: values/6: {} is not of type 'string', 'number'"),
               "Values in the cells 7 is not a value");
  assert.equal(say(structure, cells([1, 2, 3, 4, 5, 6, ["a"]]), "data_structure: values/6: ['a'] is not of type 'string', 'number'"), "",
               "a list in a cell is no case the form has words for, so the live view shows the checker's sentence");
  assert.equal(say(structure, cells(new Array(11).fill(1), "stack"), "data_structure: values: 11 items, at most 10 allowed"),
               "Values in the cells holds at most 10 items");
  assert.equal(say(structure, cells(new Array(11).fill(1), "array"), "data_structure: values: 11 items, at most 20 allowed"), "",
               "11 cells of an array are right, so the form has no words for a finding about them");
  const clock = readEntry("clock");
  assert.equal(say(clock, {mode: "clock", start: 30}, "clock: start: 30 is not of type 'string'"),
               "Time it starts at needs a text: A time of day such as 09:00");
  assert.equal(say(clock, {mode: "clock", start: "30"}, "clock: start: '30' does not match '^\\\\d{1,2}:\\\\d{2}$'"),
               "Time it starts at is not allowed: A time of day such as 09:00");
  assert.equal(say(clock, {mode: "countdown", start: "09:00"}, "clock: start: '09:00' is not of type 'number'"),
               "Time it starts at needs a number: Seconds to count down from, such as 30");
  assert.equal(say(clock, {mode: "stopwatch", start: {}}, "clock: start: {} is not of type 'number'"), "Time it starts at is not a value");
  assert.equal(say(clock, {mode: "countdown", start: 30}, "clock: start: 30 is not of type 'string'"), "",
               "a finding about a start the form takes as right has no words");
});

test("a sentence the form cannot place gets no words of its own, so the live view points at the Problems list", () => {
  const agenda = readEntry("agenda");
  const data = agenda.example.data;
  assert.equal(problem.sayFormProblem(agenda, data, {code: "EVENT_TARGET_UNKNOWN", detail: "agenda: animation 1: `light` names 9"}), "");
  assert.equal(problem.sayFormProblem(agenda, data, {code: "SPEC_SCHEMA", detail: "atom: protons: 99 is greater"}), "", "another tool's sentence");
  assert.equal(problem.sayFormProblem(agenda, data, {code: "SPEC_SCHEMA", detail: "agenda: nothing/here: 1 is wrong"}), "", "a path the schema lacks");
  assert.equal(problem.sayFormProblem(agenda, data, {code: "STUDIO", detail: "the server did not answer"}), "");
});

// Defect: "more than 0" was not read as a limit: 0 in "How long it takes" stayed normal with no range beside the label, and the
// live view said "tasks/3/length: 0 is less than or equal to the minimum of 0". Fix: `exclusiveMinimum` is read wherever `minimum` is.
test("a number that must be more than a least is told in words, found red and said in the form's labels defect", () => {
  const length = readEntry("gantt").dataSchema.properties.tasks.items.properties.length;
  assert.equal(rules.describeNumberRange(length), "more than 0");
  assert.equal(rules.describeNumberRange({exclusiveMinimum: 0, maximum: 10}), "more than 0, up to 10");
  assert.equal(rules.describeNumberRange({exclusiveMinimum: 2.5}), "more than 2.5");
  assert.equal(rules.describeNumberRange({minimum: 0}), "0 or more", "a plain least is unchanged");
  assert.equal(rules.isNumberOutside(length, 0), true, "0 is not more than 0");
  assert.equal(rules.isNumberOutside(length, -3), true);
  assert.equal(rules.isNumberOutside(length, 0.5), false);
  assert.equal(rules.isNumberOutside(length, undefined), false, "an empty box is not red");
  assert.equal(rules.isNumberOutside({exclusiveMinimum: 0, maximum: 10}, 11), true);
  const gantt = readEntry("gantt");
  const tasks = [...gantt.example.data.tasks, {id: "x", name: "X", start: 0, length: 0}];
  assert.equal(problem.sayFormProblem(gantt, {...gantt.example.data, tasks}, {code: "SPEC_SCHEMA", detail: "gantt: tasks/3/length: 0 is less than or equal to the minimum of 0"}),
               "How long it takes (Tasks of the plan: X) must be more than 0, not 0");   // a named task is named, not numbered
});

// Defect: a task that starts at 8 and lasts 5 in a timeline of 10 days was told only after the picture failed. Fix: a number
// box's contract can say it must fit (`fits_in`: its number plus a box beside it stays inside a number of the content).
test("a number that must fit inside another is red past it, and a missing part is no reason to be red defect", () => {
  const length = readEntry("gantt").dataSchema.properties.tasks.items.properties.length;
  const data = {span: 10};
  assert.equal(rules.isOverFit(length, 5, {start: 8}, data), true, "8 and 5 run past 10");
  assert.equal(rules.isOverFit(length, 2, {start: 8}, data), false, "8 and 2 end on 10");
  assert.equal(rules.isOverFit(length, 5, {start: 8}, {span: 13}), false);
  assert.equal(rules.isOverFit(length, undefined, {start: 8}, data), false, "an empty box is not red");
  assert.equal(rules.isOverFit(length, 5, {}, data), false, "no start yet");
  assert.equal(rules.isOverFit(length, 5, {start: "8"}, data), false, "a start that is no number");
  assert.equal(rules.isOverFit(length, 5, {start: 8}, {}), false, "no timeline length yet");
  assert.equal(rules.isOverFit(length, 5, undefined, undefined), false);
  assert.equal(rules.isOverFit({type: "number"}, 5, {start: 8}, data), false, "a box with no fits_in is never red");
  const gantt = readEntry("gantt");
  for (const task of gantt.example.data.tasks) {
    assert.equal(rules.isOverFit(length, task.length, task, gantt.example.data), false, `${task.id} of the example fits`);
  }
});

// Defect: a new funnel level had no number, and the whole picture went blank ("pour needs a funnel whose every level has a value").
// Fix: a new item holds the example's number for a key every item beside it holds.
test("a new item copies the example's number for an optional number every item beside it holds defect", () => {
  const levelSchema = readEntry("funnel").dataSchema.properties.levels.items;
  const example = {id: "paid", name: "Paid", value: 90};
  const siblings = [{id: "visit", name: "Visited", value: 1000}, {id: "cart", name: "Added", value: 300}];
  assert.deepEqual(rules.fillRequiredText({id: "level", name: ""}, levelSchema, example, siblings), {id: "level", name: "Paid", value: 90});
  assert.deepEqual(rules.fillRequiredText({id: "level", name: ""}, levelSchema, example, [{id: "a", name: "A", value: 5}, {id: "b", name: "B"}]),
                   {id: "level", name: "Paid"}, "one item without a number: the levels carry none by rule");
  assert.deepEqual(rules.fillRequiredText({id: "level", name: ""}, levelSchema, example, []), {id: "level", name: "Paid"}, "no item beside it");
  assert.deepEqual(rules.fillRequiredText({id: "level", name: ""}, levelSchema, example), {id: "level", name: "Paid"}, "no list given");
  assert.deepEqual(rules.fillRequiredText({id: "level", name: ""}, levelSchema, {id: "paid", name: "Paid"}, siblings), {id: "level", name: "Paid"},
                   "an example with no number gives none");
  assert.deepEqual(rules.fillRequiredText({id: "level", name: ""}, levelSchema, {...example, value: "lots"}, siblings), {id: "level", name: "Paid"},
                   "an example number of another kind is not copied");
  assert.deepEqual(rules.fillRequiredText({id: "level", name: ""}, levelSchema, example, [{id: "a", value: "x"}]), {id: "level", name: "Paid"},
                   "items whose value is no number do not make it a number");
  assert.equal(rules.fillRequiredText("", {type: "string"}, "x", ["a", "b"]), "", "a plain value is left as it is");
  assert.deepEqual(rules.fillRequiredText([0, 0], {type: "array"}, [1, 2], [[1, 2]]), [0, 0], "a pair is left as it is");
  assert.equal(rules.fillRequiredText({id: "a", name: "A"}, levelSchema, example, siblings).value, 90, "an item that has no number yet gets it");
  assert.equal(rules.fillRequiredText({id: "a", name: "A", value: 7}, levelSchema, example, siblings).value, 7, "an item that has one keeps it");
});

// Defect: with a person removed, the live view said the checker's "dialogue: `enter` names sam". Fix: it says which action of which
// animation names a person or a box the content no longer holds, in the words of the form's own boxes.
test("a checker's sentence about an action that names what is gone is said by the action and the animation defect", () => {
  const dialogue = readEntry("dialogue");
  const animations = [{words: "", mood: "calm", events: [{action: "enter", targets: ["mia", "sam"]}]},
                 {words: "", mood: "calm", events: [{action: "say", targets: ["q"]}, {action: "say", targets: ["a"]}]}];
  const lines = dialogue.example.data.lines;
  const alone = {characters: [dialogue.example.data.characters[0]], lines};
  const finding = {code: "EVENT_TARGET_UNKNOWN", detail: "dialogue: `enter` names sam"};
  assert.equal(problem.sayFormProblem(dialogue, alone, finding, animations), "Action 1 of animation 1 names sam, which the content no longer holds");
  assert.equal(problem.sayFormProblem(dialogue, alone, finding, []), "", "no animations given: the checker's own sentence");
  assert.equal(problem.sayFormProblem(dialogue, alone, finding), "", "no animations given at all");
  assert.equal(problem.sayFormProblem(dialogue, dialogue.example.data, finding, animations), "", "nothing is missing: the sentence is not this one");
  assert.equal(problem.sayFormProblem(dialogue, alone, {...finding, detail: "flowchart: `show` names sam"}, animations), "", "another tool's sentence");
  const second = [animations[0], {words: "", mood: "calm", events: [{action: "say", targets: ["q"]}, {action: "wave", targets: ["sam"]}]}];
  assert.equal(problem.sayFormProblem(dialogue, alone, finding, [{words: "", mood: "calm", events: []}, second[1]]),
               "Action 2 of animation 2 names sam, which the content no longer holds", "the first one gone is named");
  const agenda = readEntry("agenda");
  assert.equal(problem.sayFormProblem(agenda, agenda.example.data, {code: "EVENT_TARGET_UNKNOWN", detail: "agenda: animation 1: `light` names 9"},
                                      [{words: "", mood: "calm", events: [{action: "light", targets: [9]}]}]),
               "Action 1 of animation 1 names 9, which the content no longer holds", "a number the content does not count");
});

// Defect: the live view printed the tool's page's own words. Fix: "This scene cannot be drawn: <first words>", the page's text kept
// whole to show under More.
test("a page's error is said as the first words under a plain sentence and its text is kept whole defect", () => {
  const short = problem.sayPageProblem("task build runs from 8 to 13, outside 0 to 10");
  assert.deepEqual(short, {detail: "This scene cannot be drawn: task build runs from 8 to 13, outside 0 to 10",
                           raw: "task build runs from 8 to 13, outside 0 to 10"});
  const long = "org.eclipse.elk.graph.json.JsonImportException: Referenced shape does not exist: no_such_box_with_a_long_name_that_goes_on";
  const said = problem.sayPageProblem(long);
  assert.ok(said.detail.startsWith("This scene cannot be drawn: org.eclipse.elk.graph.json.JsonImportException: Referenced shape"), said.detail);
  assert.ok(said.detail.endsWith("…") && said.detail.length <= "This scene cannot be drawn: ".length + problem.PAGE_PROBLEM_CHARS + 1, said.detail);
  assert.equal(said.raw, long);
  assert.equal(problem.sayPageProblem("one\ntwo `three`").detail, "This scene cannot be drawn: one", "the first line, without backticks");
  assert.equal(problem.sayPageProblem("a `b` c").raw, "a b c", "backticks go from the raw text too");
  assert.equal(problem.sayPageProblem("").detail, "This scene cannot be drawn");
  assert.equal(problem.sayPageProblem(undefined).raw, "");
  assert.equal(problem.sayPageProblem("x".repeat(200)).detail.length, "This scene cannot be drawn: ".length + problem.PAGE_PROBLEM_CHARS + 1,
               "a word with no space is cut where the limit is");
});

// Defect: the gantt's error ends with what to do ("Make the timeline longer."), and the cut at 80 letters left "Make the
// timeline…". Fix: a written sentence, one that ends with a full stop, is kept whole up to 160 letters.
test("a page's error that is a written sentence keeps its words on what to do defect", () => {
  const advice = "Build runs from day 8 to 13 but the timeline ends at day 10. Make the timeline longer.";
  assert.equal(problem.sayPageProblem(advice).detail, `This scene cannot be drawn: ${advice}`);
  const endless = `${"word ".repeat(40)}end.`;
  assert.ok(problem.sayPageProblem(endless).detail.endsWith("…"), "a sentence over 160 letters is still cut");
});

// Defect: a gauge set to "bars" with no bar dimmed the picture and said "Cannot read properties of undefined (reading 'length')"; the
// form's own sentence was empty because only the schema's always-required keys were told as missing. Fix: a key the content's kind
// requires (the `allOf` pair for "bars") is told as needed too, and the bars list may not be emptied.
test("a gauge of bars with no bars is said in the form's words, and a dial needs none defect", () => {
  const gauge = readEntry("gauge");
  const say = (data, detail) => problem.sayFormProblem(gauge, data, {code: "SPEC_SCHEMA", detail});
  assert.equal(say({kind: "bars"}, "gauge: the data: 'bars' is a required property"), "Bars that fill up is needed");
  assert.equal(say({kind: "bars", bars: []}, "gauge: bars: [] should be non-empty"), "Bars that fill up is empty", "an emptied list");
  // Defect: an emptied list read "needs at least 1 items". Fix: an empty list "is empty"; one short of one item says "item".
  assert.equal(say({kind: "bars", bars: [{}]}, "gauge: bars: [{}] is too short"), "", "a list with an item is not told empty");
  assert.equal(say({kind: "dial"}, "gauge: the data: 'bars' is a required property"), "", "a dial lacks no bars");
  assert.equal(say({}, "gauge: the data: 'kind' is a required property"), "Dial or bars is needed", "a key every content needs is still told");
  const barsRule = rules.applyMatchingRules(gauge.dataSchema, {kind: "bars"});
  assert.equal(barsRule.properties.bars.minItems, 1, "the bars kind wants one bar");
  assert.equal(rules.applyMatchingRules(gauge.dataSchema, {kind: "dial"}).properties.bars.minItems, undefined, "the dial wants none");
  assert.deepEqual([...rules.pickFieldsForValue(gauge.dataSchema, {kind: "bars"}).requiredKeySet], ["bars"]);
  assert.deepEqual([...rules.pickFieldsForValue(gauge.dataSchema, {kind: "dial"}).requiredKeySet], [], "no pair for a dial: nothing more is needed");
  const zones = gauge.dataSchema.properties.zones;
  const barList = gauge.dataSchema.properties.bars;
  assert.deepEqual([rules.isShownForRecord(zones, gauge.dataSchema, {kind: "dial"}), rules.isShownForRecord(zones, gauge.dataSchema, {kind: "bars"})], [true, false]);
  assert.deepEqual([rules.isShownForRecord(barList, gauge.dataSchema, {kind: "dial"}), rules.isShownForRecord(barList, gauge.dataSchema, {kind: "bars"})], [false, true]);
  assert.equal(rules.isShownForRecord(zones, gauge.dataSchema, {}), true, "no kind yet: the first choice, a dial");
});

test("a name the content keeps that its tool no longer has is found, in an object that allows no other names (defect)", () => {
  // Defect: after a tool renamed a field, a scene that kept the old name was refused, and the form showed nothing to take it out.
  const schema = {type: "object", additionalProperties: false, properties: {name: {type: "string"}, result: {type: "string"}}};
  assert.deepEqual(rules.findStrayKeys(schema, {name: "A", verdict: "old", verdict_kind: "good", result: "new"}), ["verdict", "verdict_kind"]);
  assert.deepEqual(rules.findStrayKeys(schema, {name: "A"}), []);
});

test("an object that allows other names, or that is not an object, has no stray names", () => {
  assert.deepEqual(rules.findStrayKeys({type: "object", properties: {a: {}}}, {a: 1, b: 2}), []);
  assert.deepEqual(rules.findStrayKeys({type: "object", additionalProperties: {type: "string"}}, {b: "x"}), []);
  assert.deepEqual(rules.findStrayKeys({type: "object", additionalProperties: false, properties: {a: {}}}, "text"), []);
});
