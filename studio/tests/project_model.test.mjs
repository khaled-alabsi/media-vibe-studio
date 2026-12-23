// Features: the scene list's buttons, animation timing, the tool change and the targets an action can name.
// Run: node --test studio/tests/project_model.test.mjs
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

const PIE = {
  name: "pie", useFor: "shares", ids: {slice: "slices[].id"}, actions: {show: {}, highlight: {}},
  example: {data: {slices: [{id: "a", label: "A", value: 1}, {id: "b", label: "B", value: 2}]},
            events: [{animation: 1, action: "show"}, {animation: 2, action: "highlight", targets: ["a"]}]},
};
const CARD = {name: "chapter", useFor: "a card", ids: {}, actions: {show: {}},
              example: {data: {label: "L", title: "T"}, events: [{animation: 1, action: "show"}]}};

function buildProject() {
  return {name: "P", scenes: [model.buildSceneFromTemplate(CARD, "scene-1", "One")]};
}

// Defect: removing a gauge's bar left "set 35" with no bar, and removing a gantt task left "progress 0.4" and "delay 1" with no
// task, so the scene could not be drawn. Fix: an action whose box for the removed name is needed goes with it.
test("removing an item takes away the actions that cannot do without its name defect", () => {
  const gauge = readEntry("gauge");
  const bars = [{id: "disk", label: "Disk"}, {id: "net", label: "Net"}];
  const gaugeScene = {id: "s", template: "gauge", data: {kind: "bars", min: 0, max: 100, bars},
                      animations: [{words: "", events: [{action: "show"}, {action: "set", targets: ["disk", 35]},
                                                        {action: "set", targets: ["net", 60]}]}]};
  const withoutBar = model.changeSceneContent(gauge, gaugeScene, {...gaugeScene.data, bars: [bars[1]]});
  assert.deepEqual(withoutBar.animations[0].events, [{action: "show"}, {action: "set", targets: ["net", 60]}]);

  const gantt = readEntry("gantt");
  const events = [{action: "progress", targets: ["build", 0.4]}, {action: "delay", targets: ["build", 1]}, {action: "today", targets: [4]}];
  const ganttScene = {id: "s", template: "gantt", data: gantt.example.data, animations: [{words: "", events}]};
  const tasks = gantt.example.data.tasks.filter((task) => task.id !== "build");
  const withoutTask = model.changeSceneContent(gantt, ganttScene, {...gantt.example.data, tasks});
  assert.deepEqual(withoutTask.animations[0].events, [{action: "today", targets: [4]}]);
});

// Defect: a smaller branch added under a branch that had none, and every one added after it, was in the form and never in the
// video. Fix: it joins the animation that shows the other smaller branches, or else the one that shows its branch.
test("a mind map's first smaller branch under a branch is shown by an animation defect", () => {
  const mind = readEntry("mind_map");
  const data = mind.example.data;
  const scene = {id: "s", template: "mind_map", data, animations: [
    {words: "", events: [{action: "show", targets: ["web", "html", "css", "js"]}]},
    {words: "", events: [{action: "show", targets: ["tags", "layout", "clicks"]}]}]};
  const bare = {id: "db", label: "Databases"};
  const withBranch = model.changeSceneContent(mind, scene, {centre: {...data.centre, children: [...data.centre.children, bare]}});
  const branches = withBranch.data.centre.children;
  const withChild = model.changeSceneContent(mind, withBranch,
    {centre: {...data.centre, children: [...branches.slice(0, 3), {...bare, children: [{id: "sql", label: "SQL"}]}]}});
  assert.deepEqual(withChild.animations[1].events[0].targets, ["tags", "layout", "clicks", "sql"]);

  const alone = {id: "s", template: "mind_map", data: {centre: {id: "c", label: "C", children: [{id: "a", label: "A"}, {id: "b", label: "B"}]}},
                 animations: [{words: "", events: [{action: "show", targets: ["c", "a", "b"]}]}]};
  const grown = model.changeSceneContent(mind, alone,
    {centre: {id: "c", label: "C", children: [{id: "a", label: "A", children: [{id: "a1", label: "A1"}]}, {id: "b", label: "B"}]}});
  assert.deepEqual(grown.animations[0].events[0].targets, ["c", "a", "b", "a1"]);
});

test("a model's draft of words goes into the animations that are still there and adds no animation defect", () => {
  // Defect: an animation removed after the model wrote its draft made "Use these words" add a last animation with no mood and no
  // actions. Fix: a draft sentence whose animation is gone is left out.
  const scene = {animations: [{words: "", mood: "calm", events: [{action: "show"}]}, {words: "", mood: "happy", events: []}]};
  const filled = model.applyDraftWords(scene, ["One.", "Two.", "Three."]);
  assert.equal(filled.animations.length, 2);
  assert.deepEqual(filled.animations.map((animation) => [animation.words, animation.mood]), [["One.", "calm"], ["Two.", "happy"]]);
  assert.deepEqual(filled.animations[0].events, [{action: "show"}]);
  assert.equal(model.applyDraftWords(scene, ["Only one."]).animations[1].words, "");
});

test("a new scene goes after the chosen one, filled with the tool's example, with a fresh id", () => {
  const {project, index} = model.addScene(buildProject(), PIE, 0);
  assert.equal(index, 1);
  assert.deepEqual(project.scenes.map((scene) => scene.id), ["scene-1", "scene-2"]);
  assert.equal(project.scenes[1].template, "pie");
  assert.deepEqual(project.scenes[1].animations.map((animation) => animation.events.map((event) => event.action)), [["show"], ["highlight"]]);
});

test("a copied scene is a separate scene: changing the copy leaves the original", () => {
  const {project, index} = model.duplicateScene(buildProject(), 0);
  project.scenes[index].data.title = "Changed";
  assert.equal(project.scenes[0].data.title, "T");
  assert.equal(project.scenes[index].id, "scene-2");
});

test("moving and deleting scenes keep the selection on the moved scene and never remove the last one", () => {
  let {project} = model.addScene(buildProject(), PIE, 0);
  ({project} = model.addScene(project, PIE, 1));
  const moved = model.moveScene(project, 2, -1);
  assert.deepEqual(moved.project.scenes.map((scene) => scene.id), ["scene-1", "scene-3", "scene-2"]);
  assert.equal(moved.index, 1);
  assert.equal(model.moveScene(project, 0, -1).index, 0);
  const deleted = model.deleteScene(moved.project, 2);
  assert.deepEqual(deleted.project.scenes.map((scene) => scene.id), ["scene-1", "scene-3"]);
  assert.equal(deleted.index, 1);
  const single = buildProject();
  assert.equal(model.deleteScene(single, 0).project.scenes.length, 1);
});

test("an animation lasts its words at the voice's pace, and the video's total adds every scene", () => {
  const scene = {animations: [{words: "one two three four five six"}, {words: ""}]};
  const expected = 6 / model.WORDS_PER_SECOND + model.ANIMATION_GAP_SECONDS + model.EMPTY_ANIMATION_SECONDS + model.ANIMATION_GAP_SECONDS;
  assert.ok(Math.abs(model.estimateSceneSeconds(scene) - expected) < 1e-9);
  assert.ok(Math.abs(model.estimateProjectSeconds({scenes: [scene, scene]}) - 2 * expected) < 1e-9);
  assert.equal(model.formatSeconds(65.4), "1:05");
});

test("changing the tool takes the new tool's data and actions and keeps the words and moods", () => {
  const scene = {...model.buildSceneFromTemplate(CARD, "scene-1", "One")};
  scene.animations[0] = {...scene.animations[0], words: "Hello there.", mood: "happy"};
  const changed = model.changeSceneTemplate(scene, PIE);
  assert.equal(changed.template, "pie");
  assert.deepEqual(changed.data, PIE.example.data);
  assert.deepEqual(changed.animations.map((animation) => [animation.words, animation.mood]), [["Hello there.", "happy"], ["", "calm"]]);
  assert.deepEqual(changed.animations[1].events, [{action: "highlight", targets: ["a"]}]);
});

test("changing to a tool with fewer animations drops the old tool's empty animations and keeps every animation with words defect", () => {
  // Defect: a chalkboard scene changed to a chapter card kept the board's 3 animations, 2 with no words, so the card ran silent.
  // Fix: animations past the new tool's count are kept only up to the last one that holds words.
  const empty = model.changeSceneTemplate(model.buildSceneFromTemplate(PIE, "scene-1", "One"), CARD);
  assert.deepEqual(empty.animations.map((animation) => animation.words), [""]);
  const spoken = model.buildSceneFromTemplate(PIE, "scene-2", "Two");
  spoken.animations[1] = {...spoken.animations[1], words: "Still said."};
  const kept = model.changeSceneTemplate(spoken, CARD);
  assert.deepEqual(kept.animations.map((animation) => [animation.words, animation.events]), [["", [{action: "show"}]], ["Still said.", []]]);
});

test("changing the tool of a scene with a large face makes the face a small circle in its corner defect", () => {
  // Defect (round 21's B2): "Change tool" on the opening scene kept its large face, which covered the chalkboard's words
  // in the video. Fix: the new tool's scene gets the same face as a small circle in the same corner; a small one stays.
  const opening = {...model.buildSceneFromTemplate(CARD, "scene-1", "One"),
                   avatar: {shape: "circle", corner: "top-left", size: "large", face: "old-man"}};
  assert.deepEqual(model.changeSceneTemplate(opening, PIE).avatar, {shape: "circle", corner: "top-left", size: "small", face: "old-man"});
  const small = {...opening, avatar: {shape: "circle", corner: "top-right", size: "small"}};
  assert.deepEqual(model.changeSceneTemplate(small, PIE).avatar, small.avatar);
});

test("the targets an action can name are read from the scene's own data", () => {
  assert.deepEqual(model.collectSceneTargets(PIE, PIE.example.data), [{id: "a", kind: "slice"}, {id: "b", kind: "slice"}]);
  assert.deepEqual(model.collectIds({rows: [{cells: [{id: "x"}, {id: "y"}]}]}, "rows[].cells[].id"), ["x", "y"]);
  assert.deepEqual(model.collectSceneTargets(CARD, CARD.example.data), []);
});

// Defect: a tool's action that takes a cell number, a count, a word or null (`swap 0, 3`, `point mid, 4`, `point mid,
// null`) could not be added in the studio: the targets were only buttons for ids. Fix: the targets can also be typed as
// a line, where a number stays a number and null stays null.
test("a typed list of targets keeps numbers, null and words as they were typed defect", () => {
  assert.deepEqual(model.parseTargetText("0, 3"), [0, 3]);
  assert.deepEqual(model.parseTargetText("mid, 4"), ["mid", 4]);
  assert.deepEqual(model.parseTargetText("mid, null"), ["mid", null]);
  assert.deepEqual(model.parseTargetText("right, 1, 0.5"), ["right", 1, 0.5]);
  assert.deepEqual(model.parseTargetText("looks, 3, "), ["looks", 3]);
  assert.equal(model.formatTargetText(["mid", null, 4]), "mid, null, 4");
  assert.equal(model.formatTargetText(undefined), "");
});

test("animations are added and removed, and the last animation stays", () => {
  const scene = model.buildSceneFromTemplate(CARD, "scene-1", "One");
  const longer = model.addAnimation(scene);
  assert.equal(longer.animations.length, 2);
  assert.equal(model.removeAnimation(longer, 0).animations.length, 1);
  assert.equal(model.removeAnimation(scene, 0).animations.length, 1);
});

test("a tool's help text is cut at its first semicolon or its first 120 characters, without backticks", () => {
  const semicolon = model.splitShortText("a teacher writing on a `chalkboard`; every piece in a chalk colour");
  assert.deepEqual(semicolon, {short: "a teacher writing on a chalkboard", rest: "every piece in a chalk colour"});
  assert.deepEqual(model.splitShortText("a short one"), {short: "a short one", rest: ""});
  const long = model.splitShortText(`${"word ".repeat(40)}end`);
  assert.ok(long.short.length <= 120 && long.short.endsWith("word"), `the cut is at a word: ${long.short.length}`);
  assert.ok(long.rest.endsWith("end") && long.rest.length > 0);
  assert.equal(model.splitShortText("x".repeat(300)).short.length, 120, "a text with no space is cut at 120");
  assert.equal(model.removeBackticks("size and `point`"), "size and point");
});

test("a face's file name is said in words with a capital first letter", () => {
  assert.equal(model.sayFileName("young-man-kenji"), "Young man kenji");
  assert.equal(model.sayFileName("donkey"), "Donkey");
});

test("the undo steps keep the newest ones, the newest last", () => {
  let stepList = [];
  for (let number = 1; number <= model.MAX_UNDO_STEPS + 5; number += 1) {
    stepList = model.addUndoStep(stepList, {label: `step ${number}`});
  }
  assert.equal(stepList.length, model.MAX_UNDO_STEPS);
  assert.equal(stepList[stepList.length - 1].label, `step ${model.MAX_UNDO_STEPS + 5}`);
  assert.equal(stepList[0].label, "step 6");
});

test("a change that leaves the project as it was is told apart from one that changes it", () => {
  const project = buildProject();
  assert.equal(model.isSameProject(project, model.replaceScene(project, 0, project.scenes[0])), true);
  assert.equal(model.isSameProject(project, model.replaceScene(project, 0, model.addAnimation(project.scenes[0]))), false);
});

test("Ctrl+Z is left to a box where the typing is taken back, and is the page's anywhere else", () => {
  assert.equal(model.isTypingIn({tagName: "INPUT", type: "text"}), true);
  assert.equal(model.isTypingIn({tagName: "INPUT", type: "number"}), true);
  assert.equal(model.isTypingIn({tagName: "TEXTAREA"}), true);
  assert.equal(model.isTypingIn({tagName: "SELECT"}), true);
  assert.equal(model.isTypingIn({tagName: "DIV", isContentEditable: true}), true);
  assert.equal(model.isTypingIn({tagName: "INPUT", type: "checkbox"}), false);
  assert.equal(model.isTypingIn({tagName: "BUTTON"}), false);
  assert.equal(model.isTypingIn({tagName: "BODY"}), false);
  assert.equal(model.isTypingIn(null), false);
});

test("a text card offers only the actions of its kind, and a change of kind drops the events of the old kind defect", () => {
  // Defect: choosing "quote" on a new text card left the myth card's actions `stamp` and `fact` in its animations and offered
  // the actions of all four kinds, so the card stayed empty until each animation was repaired by hand.
  // Fix: the actions offered are the ones whose contract text names the card's kind (or no kind); a change of the
  // content drops the events whose action the new kind lacks.
  const card = readEntry("text_card");
  assert.deepEqual(model.listOfferedActions(card, {kind: "quote"}), ["show", "author"]);
  assert.deepEqual(model.listOfferedActions(card, {kind: "definition"}), ["show", "meaning", "example"]);
  assert.deepEqual(model.listOfferedActions(card, {kind: "myth_fact"}), ["show", "stamp", "fact"]);
  assert.deepEqual(model.listOfferedActions(card, {kind: "quiz"}), ["show", "think", "reveal"]);
  const kindList = card.dataSchema.properties.kind.enum;
  for (const [name, action] of Object.entries(card.actions)) {      // the page reads the kind from the contract's own words
    const named = /^(\w+):/.exec(action.does);
    assert.ok(!named || kindList.includes(named[1]), `${name} names a kind the card does not have: ${action.does}`);
  }
  const scene = model.buildSceneFromTemplate(card, "scene-1", "Card");
  const actionNames = (changed) => changed.animations.map((animation) => animation.events.map((event) => event.action));
  assert.deepEqual(actionNames(scene), [["show"], ["stamp"], ["fact"]]);
  // since the new kind brings its own actions (`card_kinds.test.mjs`), none of the old kind's stays
  assert.deepEqual(actionNames(model.changeSceneContent(card, scene, {kind: "quote", text: "T", author: "A"})), [["show"], ["author"]]);
  assert.deepEqual(actionNames(model.changeSceneContent(card, scene, {kind: "quiz", question: "Q"})), [["show"], ["think"], ["reveal"]]);
  assert.deepEqual(actionNames(model.changeSceneContent(card, scene, {...scene.data, claim: "Another claim"})), [["show"], ["stamp"], ["fact"]],
                   "a change inside the same kind keeps every event");
  for (const name of ["pie", "bits"]) {                             // a tool with no kind in its action texts offers every action
    const entry = readEntry(name);
    assert.deepEqual(model.listOfferedActions(entry, entry.example.data), Object.keys(entry.actions));
  }
});

test("the fields of the chosen kind are marked required, and the fields only another kind needs are hidden", () => {
  const schema = readEntry("text_card").dataSchema;
  const quote = rules.pickFieldsForValue(schema, {kind: "quote"});
  assert.deepEqual([...quote.requiredKeySet].sort(), ["author", "text"]);
  assert.deepEqual([...quote.hiddenKeySet].sort(), ["answer", "choices", "claim", "fact", "meaning", "question", "term"]);
  const quiz = rules.pickFieldsForValue(schema, {kind: "quiz"});
  assert.deepEqual([...quiz.requiredKeySet].sort(), ["answer", "choices", "question"]);
  assert.deepEqual([...quiz.hiddenKeySet].sort(), ["author", "claim", "fact", "meaning", "term", "text"]);
  for (const key of ["word_kind", "example", "myth_word", "fact_word", "kind"]) {      // no `then` names them: they stay shown
    assert.ok(!quote.hiddenKeySet.has(key) && !quiz.hiddenKeySet.has(key), `${key} stays shown`);
  }
  assert.deepEqual([...rules.pickFieldsForValue(schema, {}).requiredKeySet].sort(), ["author", "text"], "no kind chosen yet is the first kind");
  assert.deepEqual([...rules.pickFieldsForValue(schema, {kind: "none of them"}).hiddenKeySet], []);
  for (const name of ["chapter", "data_structure", "layer_stack", "pie"]) {   // an `allOf` that sets no required fields hides nothing
    const other = rules.pickFieldsForValue(readEntry(name).dataSchema, readEntry(name).example.data);
    assert.equal(other.hiddenKeySet.size + other.requiredKeySet.size, 0, name);
  }
});

test("renaming a list item's id renames it in every animation's action, and a move or a taken name does not defect", () => {
  // Defect: typing "intro" over the id "p1" of a kinetic text phrase left the animation's action naming p1, so the picture went
  // empty ("`say` names p1") and the animation showed a red "p1 (missing)".
  // Fix: when exactly one item's id changes, every action naming the old id names the new one.
  const kinetic = readEntry("kinetic_text");
  const scene = model.buildSceneFromTemplate(kinetic, "scene-1", "Words");
  const [first, second] = scene.data.phrases;
  const targetsOf = (changed) => changed.animations.map((animation) => animation.events.map((event) => event.targets));
  assert.deepEqual(targetsOf(scene), [[["p1"]], [["p2"]]]);
  assert.deepEqual(targetsOf(model.changeSceneContent(kinetic, scene, {phrases: [{...first, id: "intro"}, second]})), [[["intro"]], [["p2"]]]);
  let typing = scene;                                                // each keystroke of a new id is a rename
  for (const typed of ["", "i", "in", "int", "intr", "intro"]) {
    typing = model.changeSceneContent(kinetic, typing, {phrases: [{...first, id: typed}, second]});
  }
  assert.deepEqual(targetsOf(typing), [[["intro"]], [["p2"]]]);
  assert.deepEqual(targetsOf(model.changeSceneContent(kinetic, scene, {phrases: [second, first]})), [[["p2"]], [["p1"]]], "a move renames nothing: the phrases are said in the list's new order");
  assert.deepEqual(targetsOf(model.changeSceneContent(kinetic, scene, {phrases: [{...first, id: "p2"}, second]})), [[["p1"]], [["p2"]]],
                   "a name another item holds is not followed");
  assert.deepEqual(targetsOf(model.changeSceneContent(kinetic, scene, {phrases: [{...first, id: "a"}, {...second, id: "b"}]})),
                   [[["p1"]], [["p2"]]], "two ids changed at once are not renames");
  assert.deepEqual(targetsOf(model.changeSceneContent(kinetic, scene, {phrases: [first, second, {id: "p3", text: "x"}]})),
                   [[["p1"]], [["p2"]], [["p3"]]], "a new item renames nothing; it gets an animation of its own after the last phrase");
  const pie = readEntry("pie");
  const pieScene = model.buildSceneFromTemplate(pie, "scene-2", "Pie");
  const [search, ...others] = pieScene.data.slices;
  assert.deepEqual(targetsOf(model.changeSceneContent(pie, pieScene, {...pieScene.data, slices: [{...search, id: "web"}, ...others]})),
                   [[undefined], [["web"]]], "another tool's list follows too");
});

test("adding a clip to a screen recording puts it into no line of the words that plays a clip defect", () => {
  // Adding a clip turned a line's "next [fixed]" into "next [fixed, later]", so the line that said "five cities" played the new clip too.
  // A Next line shows its clips one after another, each replacing the one before, so a new clip is added to no line.
  const recording = readEntry("screen_recording");
  const scene = {...model.buildSceneFromTemplate(recording, "scene-1", "Montage"),
    data: {src: "sample:screen-recording.mp4", clips: [{id: "fixed", src: "sample:screen-recording.mp4"}]},
    animations: [{words: "Five cities.", events: [{action: "next", targets: ["fixed"]}]}]};
  const clip = {id: "later", src: "sample:screen-recording.mp4"};
  const changed = model.changeSceneContent(recording, scene, {...scene.data, clips: [...scene.data.clips, clip]});
  assert.deepEqual(changed.animations[0].events, [{action: "next", targets: ["fixed"]}]);
  const two = {...scene, data: {...scene.data, clips: [{id: "cities", src: "sample:screen-recording.mp4"}, {id: "city", src: "sample:screen-recording.mp4"}]},
    animations: [{words: "Five cities.", events: [{action: "next", targets: ["cities"]}]}, {words: "One city.", events: [{action: "next", targets: ["city"]}]}]};
  const twoChanged = model.changeSceneContent(recording, two, {...two.data, clips: [...two.data.clips, clip]});
  assert.deepEqual(twoChanged.animations.map((animation) => animation.events), [[{action: "next", targets: ["cities"]}], [{action: "next", targets: ["city"]}]]);
});

test("a new list item gets an id no item has, in the contract's word for what the list holds", () => {
  assert.equal(model.makeFreeId(["phrase"], "phrase"), "phrase2");
  assert.equal(model.makeFreeId([], "phrase"), "phrase");
  assert.deepEqual(model.listIdWordByList(readEntry("kinetic_text")), {phrases: "phrase"});
  assert.deepEqual(model.listIdWordByList(readEntry("chapter")), {});
  assert.deepEqual(model.listIdWordByList(readEntry("chalkboard")), {cells: "cell", sentences: "sentence", drawings: "drawing"});
});

test("an action's targets text tells whether it needs a target, takes none, or takes typed values", () => {
  const need = (name, action) => model.describeTargetNeed(readEntry(name).actions[action].targets);
  assert.equal(need("kinetic_text", "say"), "required");
  assert.equal(need("chalkboard", "write"), "required");       // the board writes nothing for an event that names nothing
  assert.equal(need("chalkboard", "go"), "required");
  assert.equal(need("chapter", "show"), "optional");
  assert.equal(need("pie", "show"), "optional");
  assert.equal(need("gauge", "show"), "optional");
  assert.equal(need("text_card", "show"), "none");
  assert.equal(need("data_structure", "pop"), "none");
  assert.equal(model.describeTargetNeed("[count] (1 when none)"), "values");
  assert.equal(model.describeTargetNeed("[from period label, to period label], or none for the current period"), "values");
  const modeSet = new Set();
  for (const name of ["chapter", "text_card", "kinetic_text", "chalkboard", "pie", "gauge", "data_structure", "cycle", "racing_bars"]) {
    for (const action of Object.values(readEntry(name).actions)) {
      modeSet.add(model.describeTargetNeed(action.targets));
    }
  }
  assert.deepEqual([...modeSet].sort(), ["none", "optional", "required", "values"]);
});

test("a new action that needs a target starts with the first target the tool offers defect", () => {
  // Defect: "+ Action" on a kinetic text animation added `say` with no phrase, the page said "none chosen: all" under it and the
  // picture showed "event names phrase undefined".
  // Fix: an action that needs a target starts with the first offered one; one that takes none or means all starts with none.
  assert.deepEqual(model.buildNewAction("say", "one phrase id", ["p1", "p2"]), {action: "say", targets: ["p1"]});
  assert.deepEqual(model.buildNewAction("say", "one phrase id", []), {action: "say", targets: []});
  assert.deepEqual(model.buildNewAction("show", "anything", ["card"]), {action: "show", targets: []});
  assert.deepEqual(model.buildNewAction("show", "none", ["a"]), {action: "show", targets: []});
  assert.deepEqual(model.buildNewAction("set", "[value] on a dial", ["a"]), {action: "set", targets: []});
});

test("changing an action keeps the targets the new action offers and drops the others", () => {
  const chosen = {action: "write", targets: ["du", "plural"], size: 2};
  assert.deepEqual(model.changeEventAction(chosen, "go", "one part id: a name listed in parts", ["plural"]),
                   {action: "go", targets: ["plural"], size: 2});
  assert.deepEqual(model.changeEventAction(chosen, "go", "one part id", ["rules"]).targets, []);
  assert.deepEqual(model.changeEventAction(chosen, "show", "none", ["du"]).targets, [], "an action that takes none holds none");
  assert.deepEqual(model.changeEventAction({action: "swap", targets: [0, 3]}, "point", "[mid, i]", ["a"]).targets, [0, 3], "typed values stay");
  assert.deepEqual(model.changeEventAction(chosen, "write", "typed words", []).targets, ["du", "plural"], "no buttons: the typed targets stay");
});

test("a contract names the targets an action always offers, and a tool without them offers none", () => {
  assert.deepEqual(model.listFixedTargets(readEntry("chapter"), "show"), ["card", "subtitle"]);
  assert.deepEqual(model.listFixedTargets(readEntry("pie"), "show"), []);
  assert.deepEqual(model.listFixedTargets(readEntry("chapter"), "not an action"), []);
});

test("a field's description becomes one short hint line in words", () => {
  const kinetic = readEntry("kinetic_text").dataSchema.properties.phrases.items.properties.text.description;
  assert.equal(model.makeHintLine(kinetic), "**word** is strong (large, accent), *word* is soft (small, muted)");
  const stage = readEntry("chalkboard").dataSchema.properties.cells.items.properties.stage.description;
  assert.equal(model.makeHintLine(stage), "The step of the board it stands in, counted inside its part: stage 1 first (top of a tall board, left of a wide one)");
  assert.equal(model.makeHintLine("Counts from `0`. The first one is 0."), "Counts from 0");
  assert.equal(model.makeHintLine(""), "");
  assert.equal(model.makeHintLine(undefined), "");
  const long = model.makeHintLine(`${"word ".repeat(40)}end`);
  assert.ok(long.length <= model.HINT_CHARS + 1 && long.endsWith("…"), `a long text is cut at a word: ${long.length}`);
  assert.equal(model.makeHintLine(readEntry("bits").dataSchema.properties.bits.hint), "Only 0 and 1, up to 12 of them");
});

test("a contract's target_numbers give the numbers an action takes, counted from the content", () => {
  const agenda = readEntry("agenda");
  assert.deepEqual(model.listTargetNumbers(agenda, "light", agenda.example.data), [1, 2, 3], "one number for each stop, from 1");
  const atom = readEntry("atom");
  assert.deepEqual(model.listTargetNumbers(atom, "highlight", atom.example.data), [1, 2, 3], "one number for each shell, from 1");
  const bits = readEntry("bits");
  assert.deepEqual(model.listTargetNumbers(bits, "flip", bits.example.data), [7, 6, 5, 4, 3, 2, 1, 0], "one for each character of the bits, the highest first as the picture has it");
  assert.deepEqual(model.listTargetNumbers(bits, "flip", {bits: "101"}), [2, 1, 0]);
  assert.deepEqual(model.listTargetNumbers(bits, "set", bits.example.data), [], "a pair of position and value has no number buttons");
  assert.deepEqual(model.listTargetNumbers(agenda, "show", agenda.example.data), []);
  assert.deepEqual(model.listActionTargetIds(agenda, "light", agenda.example.data), [1, 2, 3], "the numbers stay numbers, so a click saves a number");
});

test("an action's target rule says what it needs, how many it takes and what its typed box holds", () => {
  const agenda = readEntry("agenda");
  assert.deepEqual(model.describeTargetRule(agenda, "light"),
                   {need: "values", hint: "[stop number]", maxTargets: 1, isOrdered: false, isAnything: false, isOfIds: false, isRequired: true});
  const show = model.describeTargetRule(agenda, "show");
  assert.deepEqual([show.need, show.isAnything, show.isRequired, show.maxTargets], ["optional", true, false, undefined]);
  const bits = readEntry("bits");
  assert.deepEqual(model.describeTargetRule(bits, "flip"),
                   {need: "required", hint: "bit positions", maxTargets: undefined, isOrdered: false, isAnything: false, isOfIds: false, isRequired: true});
  const set = model.describeTargetRule(bits, "set");
  assert.deepEqual([set.need, set.hint, set.isRequired], ["values", "[position, 0 or 1]", false], "a pair names no list of numbers to pick from");
  assert.equal(model.describeTargetRule(readEntry("app_screen"), "click").maxTargets, 1);
  assert.equal(model.describeTargetRule(bits, "not an action").need, "required");
});

// Defect: the transform plane's show and hide offered only the picture's parts (grid, axes, matrix ...), so a teacher could
// not tap the fan or the letter F the scene holds and had to type its id. Fix: an action with fixed names and ids of a kind
// offers the names first and then the ids.
test("show of the transform plane offers its parts and then the shapes of the scene defect", () => {
  const plane = readEntry("transform_plane");
  const data = {...plane.example.data, shapes: [{id: "fan", kind: "fan", count: 15, radius: 1}, {id: "f", kind: "polygon", preset: "f"}]};
  const shown = model.listActionTargetIds(plane, "show", data);
  assert.deepEqual(shown.slice(0, 3), ["grid", "faint_grid", "axes"]);
  assert.deepEqual(shown.slice(-2), ["fan", "f"]);
  assert.deepEqual(model.listActionTargetIds(plane, "hide", data).slice(-2), ["fan", "f"]);
  assert.deepEqual(model.listActionTargetIds(plane, "eigen", data), [], "an action with no list of its own offers no id");
});

test("the app screen offers click its buttons and type its inputs, each by its text and kind with its id in the tooltip", () => {
  const app = readEntry("app_screen");
  const data = app.example.data;
  assert.deepEqual(model.listActionTargetIds(app, "click", data), ["go"]);
  assert.deepEqual(model.listActionTargetIds(app, "type", data), ["email"]);
  assert.deepEqual(model.listActionTargetIds(app, "show", data), ["h", "email", "go", "ok"]);
  const choiceList = model.collectTargetChoices(app, data);
  assert.deepEqual(choiceList.map((choice) => choice.label), ["Welcome back (heading)", "sam@example.com (input)", "Sign in (button)", "Signed in (notice)"]);
  assert.deepEqual(choiceList.map((choice) => choice.title), ["h", "email", "go", "ok"], "the tooltip holds the id the action names");
  const longText = "A very long text of a button that would fill the whole line of the panel";
  const [longChoice] = model.collectTargetChoices(app, {device: "phone", elements: [{id: "b", kind: "button", text: longText}]});
  assert.ok(longChoice.label.length <= model.TARGET_LABEL_CHARS + " (button)".length + 1 && longChoice.label.includes("…"), longChoice.label);
  assert.equal(longChoice.title, `${longText} (b)`, "a cut button's tooltip holds its whole text, then its id");
  const physicsBodies = readEntry("physics");
  const bodyList = physicsBodies.example.data.bodies;
  const sayBodies = (bodies) => model.collectTargetChoices(physicsBodies, {...physicsBodies.example.data, bodies}).map((choice) => choice.label);
  assert.deepEqual(sayBodies(bodyList.map(({label, ...body}) => body)), ["Ball 1", "Box 2", "Ball 3"], "a body with no word on it is called by what it is");
  assert.deepEqual(sayBodies(bodyList.map((body, index) => ({...body, label: index < 2 ? "1 kg" : "2 kg"}))), ["1 kg (ball)", "1 kg (box)", "2 kg"],
                   "two bodies with the same word on them are told apart");
});

test("a new action that needs a number starts with the first one", () => {
  assert.deepEqual(model.buildNewAction("light", "[stop number]", [1, 2, 3], true), {action: "light", targets: [1]});
  assert.deepEqual(model.buildNewAction("light", "[stop number]", [1, 2, 3]), {action: "light", targets: []});
  assert.deepEqual(model.buildNewAction("light", "[stop number]", [], true), {action: "light", targets: []});
});

test("a new element is named for its kind and a new list item for the contract's word, each free of the ones in use", () => {
  assert.equal(model.makeFreeId(["h", "button"], "button"), "button2");
  assert.equal(model.chooseNewItemIdBase({kind: "button", id: ""}, "element"), "button");
  assert.equal(model.chooseNewItemIdBase({id: ""}, "phrase"), "phrase");
  assert.equal(model.chooseNewItemIdBase({kind: 3}, "phrase"), "phrase");
});

// Defect: an array, a stack and a queue all offered the same 13 actions, and the array's compare and point stayed on a stack
// scene. Fix: an action's own `for_kinds` list limits it to those kinds, and a change of kind drops the old kind's events.
test("a data structure offers each kind its own actions, and a change of kind drops the old kind's events defect", () => {
  const structure = readEntry("data_structure");
  const offered = (kind) => model.listOfferedActions(structure, {...structure.example.data, kind});
  assert.deepEqual(offered("array"), ["show", "highlight", "done", "cross_out", "compare", "swap", "set", "point", "count"]);
  assert.deepEqual(offered("stack"), ["show", "highlight", "done", "cross_out", "count", "push", "pop"]);
  assert.deepEqual(offered("queue"), ["show", "highlight", "done", "cross_out", "count", "enqueue", "dequeue"]);
  assert.equal(model.listOfferedActions(structure, undefined).length, 13, "no content yet: every action");
  assert.equal(model.listOfferedActions(structure, {kind: "heap"}).length, 13, "a kind the contract does not know: every action");
  assert.deepEqual(model.listOfferedActions(readEntry("clock"), {mode: "clock"}), ["show", "run", "mark", "highlight"], "a tool with no for_kinds offers all");
  // a scene with every action of the example, as a person who added them has it: a new scene starts with "show" only
  const everyAction = {...structure, example: {...structure.example, starts_with: undefined}};
  const scene = model.buildSceneFromTemplate(everyAction, "scene-1", "Search");
  const asStack = model.changeSceneContent(structure, scene, {...scene.data, kind: "stack"});
  const actionList = asStack.animations.flatMap((animation) => animation.events.map((event) => event.action));
  assert.deepEqual(actionList, ["show", "count", "cross_out", "count", "done"], "compare and point are gone, the rest stays");
  const backToArray = model.changeSceneContent(structure, asStack, {...asStack.data, kind: "array"});
  assert.deepEqual(backToArray.animations.flatMap((animation) => animation.events.map((event) => event.action)), actionList, "nothing else is dropped");
});

// Defect: highlight, done and cross_out of a data structure showed one button, the counter, and no box for the cells; compare,
// count and the others offered the counter beside their typed values, and a typed number showed as "2 (missing)". Fix: the
// contract counts the cells for the three, and `target_kinds: []` takes the counter buttons off the typed-value actions.
test("a data structure's cell actions offer one button for each cell of an array and its typed actions offer none defect", () => {
  const structure = readEntry("data_structure");
  const data = structure.example.data;
  for (const action of ["highlight", "done", "cross_out"]) {
    assert.deepEqual(model.listActionTargetIds(structure, action, data), [0, 1, 2, 3, 4, 5], `${action}: one number for each cell`);
    assert.deepEqual(model.listActionTargetIds(structure, action, {...data, values: [7]}), [0], `${action}: follows the cells`);
    assert.deepEqual(model.listActionTargetIds(structure, action, {...data, values: []}), [], `${action}: no cell, no button, not the counter`);
    const stack = {...data, kind: "stack", values: [7, 8]};
    assert.deepEqual(model.listActionTargetIds(structure, action, stack), [0, 1], `${action}: a stack's cells are counted too`);
    assert.deepEqual(model.listActionTargetIds(structure, action, stack, [{action: "push", targets: [9]}]), [0, 1, 2], `${action}: with the ones pushed before it`);
    assert.deepEqual(model.listActionTargetIds(structure, action, {...stack, kind: "queue"}, [{action: "dequeue"}]), [0], `${action}: a queue's without the one that left`);
    assert.deepEqual(model.listActionTargetIds(structure, action, undefined), [], `${action}: no content`);
  }
  for (const action of ["compare", "swap", "set", "point", "count", "push", "enqueue"]) {
    assert.deepEqual(model.listActionTargetIds(structure, action, data), [], `${action} takes typed values: no counter button`);
  }
  assert.deepEqual(model.findTargetNumberRule(structure, "highlight", {kind: "array"}).from, 0);
  assert.equal(model.findTargetNumberRule(structure, "highlight", undefined) !== null, true, "no kind yet is the first choice, an array");
  assert.equal(model.describeTargetRule(structure, "highlight", data).isRequired, true);
  assert.equal(model.describeTargetRule(structure, "highlight", {...data, kind: "stack"}).isRequired, true, "cell positions are needed whatever the kind: the box says so");
  assert.equal(model.describeTargetRule(structure, "compare", data).need, "values");
  const agenda = readEntry("agenda");
  assert.equal(model.findTargetNumberRule(agenda, "light", agenda.example.data).from, 1, "a rule with no shown_for holds for every content");
  const stackScene = {data: {...data, kind: "stack", values: [1, 2]}, animations: [{events: [{action: "highlight", targets: [5]}]}]};
  assert.deepEqual(findMissingTargets(structure, stackScene).map(({id}) => id), ["5"], "a cell the stack lacks is said before the scene is drawn");
  const arrayScene = {data, animations: [{events: [{action: "highlight", targets: [9]}, {action: "compare", targets: [2, 9]}]}]};
  assert.deepEqual(findMissingTargets(structure, arrayScene), [{animationIndex: 0, eventIndex: 0, action: "highlight", id: "9", hasButtons: true},
                                                               {animationIndex: 0, eventIndex: 1, action: "compare", id: "9", slotTitle: "Other cell"}],
                   "an array's cell it lacks is missing, a compare's second cell too (named by its box)");
});

// Defect: a new cycle scene showed the stage buttons under advance and spin, with a red "3 (missing)" for the number the
// example typed. Fix: advance and spin take typed numbers (no stage buttons), start takes one stage.
test("a cycle's advance and spin take typed numbers and its start takes one stage defect", () => {
  const cycle = readEntry("cycle");
  const data = cycle.example.data;
  assert.deepEqual(model.listActionTargetIds(cycle, "advance", data), []);
  assert.deepEqual(model.listActionTargetIds(cycle, "spin", data), []);
  assert.deepEqual(model.listActionTargetIds(cycle, "start", data), ["plan", "do", "check", "act"]);
  assert.deepEqual(model.listActionTargetIds(cycle, "highlight", data), ["plan", "do", "check", "act"]);
  assert.equal(model.describeTargetRule(cycle, "start").maxTargets, 1);
  assert.equal(model.describeTargetRule(cycle, "advance").need, "values");
  assert.deepEqual(model.listActionTargetIds(cycle, "advance", {stages: []}), []);
  assert.deepEqual(model.listActionTargetIds(cycle, "advance", undefined), []);
});

// Defect: a flowchart's `send` offered the 4 boxes beside the 4 arrows (a box broke the scene), and a dialogue's `say` offered
// people and lines and took two targets. Fix: an action's `target_ids` names the kind of id it takes, and `max_targets` how many.
test("an action offers only the kind of id its contract names, and a tool with none named offers every id defect", () => {
  const flowchart = readEntry("flowchart");
  const flow = flowchart.example.data;
  assert.deepEqual(model.listActionTargetIds(flowchart, "send", flow), ["start->check", "check->session", "check->retry", "retry->start"]);
  assert.equal(model.listActionTargetIds(flowchart, "show", flow).length, 8, "show names boxes and arrows");
  assert.deepEqual(model.listActionTargetIds(flowchart, "send", {nodes: [], edges: []}), [], "no arrow, no button");
  assert.deepEqual(model.listActionTargetIds(flowchart, "send", undefined), []);
  assert.deepEqual(model.collectTargetChoices(flowchart, flow).map((choice) => choice.idKind), ["node", "node", "node", "node", "edge", "edge", "edge", "edge"]);
  const dialogue = readEntry("dialogue");
  const talk = dialogue.example.data;
  for (const action of ["enter", "wave", "point", "nod"]) {
    assert.deepEqual(model.listActionTargetIds(dialogue, action, talk), ["mia", "sam"], `${action}: people only`);
  }
  assert.deepEqual(model.listActionTargetIds(dialogue, "say", talk), ["q", "a"], "say: lines only");
  assert.deepEqual(["say", "wave", "point", "nod"].map((action) => model.describeTargetRule(dialogue, action).maxTargets), [1, 1, 1, 1]);
  assert.equal(model.describeTargetRule(dialogue, "enter").maxTargets, undefined, "enter takes both people");
  const funnel = readEntry("funnel");
  assert.deepEqual(model.listActionTargetIds(funnel, "highlight", funnel.example.data), ["visit", "cart", "paid"], "a tool with no target_ids offers all");
  const idsByAction = Object.entries(dialogue.actions).filter(([, action]) => action.target_ids).map(([name]) => name);
  assert.deepEqual(idsByAction, ["enter", "say", "wave", "point", "nod"]);
});

// Defect: a funnel's `show` offered visit, cart and paid, a flowchart's boxes start, check and session. Fix: the contract names the
// field that holds a list's shown text (`shown_text`); the id stays in the tooltip; the kind shows in brackets only for an item with one.
test("a target button shows the text the contract names for its list and keeps the id in the tooltip defect", () => {
  const labelsOf = (name, data) => model.collectTargetChoices(readEntry(name), data).map((choice) => [choice.label, choice.title]);
  const funnel = readEntry("funnel");
  assert.deepEqual(labelsOf("funnel", funnel.example.data), [["Visited", "visit"], ["Added to cart", "cart"], ["Paid", "paid"]]);
  const flowchart = readEntry("flowchart");
  assert.deepEqual(labelsOf("flowchart", flowchart.example.data).slice(0, 4),
                   [["User submits form", "start"], ["Password correct?", "check"], ["Create session", "session"], ["Show error", "retry"]]);
  assert.deepEqual(labelsOf("gantt", readEntry("gantt").example.data), [["Plan", "plan"], ["Build", "build"], ["Ship", "ship"]]);
  assert.deepEqual(labelsOf("results_table", {columns: ["Page", "What"], rows: [{id: "board", cells: ["Board", "Drag"]}, {id: "form", cells: ["", "x"]}]}),
                   [["Board", "board"], ["form", undefined]], "a table's row is named by its first cell, an empty one by its id");
  const dialogue = readEntry("dialogue");
  assert.deepEqual(labelsOf("dialogue", dialogue.example.data), [["Mia", "mia"], ["Sam", "sam"], ["Why is the site slow on…", "Why is the site slow on Mondays? (q)"],
                                                                 ["Everyone logs in at…", "Everyone logs in at nine. (a)"]]);
  const emptyName = labelsOf("funnel", {shape: "funnel", levels: [{id: "a", name: ""}, {id: "b"}, {id: "c", name: "C"}]});
  assert.deepEqual(emptyName, [["a", undefined], ["b", undefined], ["C", "c"]], "an item with no text keeps its id, one with a text a tooltip");
  assert.deepEqual(labelsOf("funnel", {shape: "funnel", levels: [null, "x", {id: 3, name: "Three"}]}), [["Three", "3"]], "an item that is no record is skipped");
  const app = readEntry("app_screen");
  const appWithoutShownText = {...app, dataSchema: {...app.dataSchema, properties: {...app.dataSchema.properties,
    elements: {...app.dataSchema.properties.elements, shown_text: undefined}}}};
  assert.deepEqual(model.collectTargetChoices(appWithoutShownText, app.example.data).map((choice) => choice.label),
                   ["Welcome back (heading)", "Email (input)", "Sign in (button)", "Signed in (notice)"], "a tool with no shown_text keeps its text and kind");
  assert.deepEqual(model.collectTargetChoices(app, app.example.data).map((choice) => choice.label),
                   ["Welcome back (heading)", "sam@example.com (input)", "Sign in (button)", "Signed in (notice)"], "the app screen names a thing by its text");
  const withKind = {...funnel, dataSchema: {...funnel.dataSchema, properties: {...funnel.dataSchema.properties,
    levels: {...funnel.dataSchema.properties.levels, shown_text: "name"}}}};
  assert.equal(model.collectTargetChoices(withKind, {levels: [{id: "a", name: "Top", kind: "big"}]})[0].label, "Top (big)", "the kind in brackets only for an item with one");
});

// Defect: renaming the box "check" to "decide" changed the actions but not the arrows ("Referenced shape does not exist: check");
// the same for a person's lines and a task's waits. Fix: every field that is a choice from the renamed list follows, and so does an
// arrow's own name in the actions.
test("a renamed box, person or task follows into every field that is a choice from its list and into the arrows' names defect", () => {
  const flowchart = readEntry("flowchart");
  const scene = model.buildSceneFromTemplate(flowchart, "scene-1", "Login");
  const renamed = model.changeSceneContent(flowchart, scene, {...scene.data, nodes: scene.data.nodes.map((node) => (node.id === "check" ? {...node, id: "decide"} : node))});
  assert.deepEqual(renamed.data.edges.map((edge) => `${edge.from}->${edge.to}`), ["start->decide", "decide->session", "decide->retry", "retry->start"]);
  assert.deepEqual(renamed.data.edges.map((edge) => edge.label), [undefined, "yes", "no", undefined], "an arrow's word stays");
  assert.deepEqual(renamed.animations.map((animation) => animation.events.map((event) => event.targets)),
                   [[["start", "start->decide", "decide"]], [["decide->session", "session", "decide->retry", "retry", "retry->start"]], [["start->decide", "decide->session"]]]);
  assert.deepEqual(findMissingTargets(flowchart, renamed), [], "no action names a box that is gone");
  const moved = model.changeSceneContent(flowchart, scene, {...scene.data, nodes: [scene.data.nodes[1], scene.data.nodes[0], ...scene.data.nodes.slice(2)]});
  assert.deepEqual(moved.data.edges, scene.data.edges, "moving a box is no rename: nothing else changes");
  assert.deepEqual(moved.animations, scene.animations);
  const dialogue = readEntry("dialogue");
  const talk = model.buildSceneFromTemplate(dialogue, "scene-1", "Talk");
  const maria = model.changeSceneContent(dialogue, talk, {...talk.data, characters: [{...talk.data.characters[0], id: "maria"}, talk.data.characters[1]]});
  assert.deepEqual(maria.data.lines.map((line) => line.by), ["maria", "sam"]);
  assert.deepEqual(maria.animations[0].events[0].targets, ["maria", "sam"]);
  assert.deepEqual(maria.animations[1].events[0].targets, ["q"], "a line's name is not a person's: it stays");
  const gantt = readEntry("gantt");
  const plan = model.buildSceneFromTemplate(gantt, "scene-1", "Plan");
  const make = model.changeSceneContent(gantt, plan, {...plan.data, tasks: plan.data.tasks.map((task) => (task.id === "build" ? {...task, id: "make"} : task))});
  assert.deepEqual(make.data.tasks.map((task) => task.after), [undefined, ["plan"], ["make"]], "a plain text in a list of waits follows; a task with none gets none");
  assert.deepEqual(make.animations[1].events.map((event) => event.targets), [[4], ["make", 0.4]], "a typed pair's task follows, its number stays");
  const twoWaits = {...plan.data, tasks: [plan.data.tasks[0], plan.data.tasks[1], {...plan.data.tasks[2], after: ["build", "plan", "build"]}]};
  const again = model.changeSceneContent(gantt, {...plan, data: twoWaits}, {...twoWaits, tasks: twoWaits.tasks.map((task) => (task.id === "plan" ? {...task, id: "design"} : task))});
  assert.deepEqual(again.data.tasks[2].after, ["build", "design", "build"], "each entry that names it follows, the others stay");
  const pie = readEntry("pie");
  const pieScene = model.buildSceneFromTemplate(pie, "scene-1", "Pie");
  const pieData = {...pieScene.data, slices: pieScene.data.slices.map((slice, place) => (place === 0 ? {...slice, id: "found"} : slice))};
  assert.equal(model.changeSceneContent(pie, pieScene, pieData).data.slices[0].id, "found", "a tool with no choice fields renames as before");
});

// Defect: with "Funnel or pyramid" set to pyramid, animation 2 kept `pour` and the picture failed; the action select still offered it.
// Fix: the funnel's choice is named by `kind_field`, and `pour` is for a funnel only.
test("a funnel offers pour only as a funnel and a change to a pyramid drops it defect", () => {
  const funnel = readEntry("funnel");
  assert.deepEqual(model.listOfferedActions(funnel, {shape: "funnel"}), ["show", "highlight", "pour"]);
  assert.deepEqual(model.listOfferedActions(funnel, {shape: "pyramid"}), ["show", "highlight"]);
  assert.deepEqual(model.listOfferedActions(funnel, undefined), ["show", "highlight", "pour"], "no content yet: every action");
  assert.deepEqual(model.listOfferedActions(funnel, {shape: "cone"}), ["show", "highlight", "pour"], "a shape the contract does not know: every action");
  const scene = model.buildSceneFromTemplate(funnel, "scene-1", "Shop");
  const pyramid = model.changeSceneContent(funnel, scene, {...scene.data, shape: "pyramid"});
  assert.deepEqual(pyramid.animations.flatMap((animation) => animation.events.map((event) => event.action)), ["show", "highlight"]);
  const clock = readEntry("clock");
  assert.deepEqual(model.listOfferedActions(clock, {mode: "clock"}), ["show", "run", "mark", "highlight"], "a tool with no kind_field still reads `kind`");
});

// Defect: the gantt's progress showed "[task id, share from 0 to 1]" beside task buttons. Fix: the contract's `target_hint` says it in
// words, and `target_kinds: []` takes the buttons off the typed pairs.
test("a typed pair of the gantt says in words what to type and offers no task button defect", () => {
  const gantt = readEntry("gantt");
  const data = gantt.example.data;
  for (const action of ["today", "progress", "delay"]) {
    assert.deepEqual(model.listActionTargetIds(gantt, action, data), [], `${action}: no task button`);
    assert.equal(model.describeTargetRule(gantt, action).need, "values");
  }
  assert.equal(model.describeTargetRule(gantt, "progress").hint, "A task, then the share done from 0 to 1");
  assert.equal(model.describeTargetRule(gantt, "delay").hint, "A task, then the days it runs longer");
  assert.equal(model.describeTargetRule(gantt, "today").hint, "The day to put the line on");
  assert.deepEqual(model.listActionTargetIds(gantt, "grow", data), ["plan", "build", "ship"], "an action that takes tasks still offers them");
  assert.equal(model.describeTargetRule(readEntry("bits"), "set").hint, "[position, 0 or 1]", "no target_hint: the contract's own words");
});

// A box that must name another item: the choices a list holds, and a new item's start.
test("the choices of a box that names another item are the list's ids with their text, and a new item starts with ids that exist", () => {
  const flowchart = readEntry("flowchart");
  const data = flowchart.example.data;
  const nodeChoice = model.listChoicesFrom(flowchart.dataSchema, data, "nodes[].id");
  assert.deepEqual(nodeChoice.map((choice) => [choice.id, choice.label]),
                   [["start", "User submits form"], ["check", "Password correct?"], ["session", "Create session"], ["retry", "Show error"]]);
  const twin = model.listChoicesFrom(flowchart.dataSchema, {nodes: [{id: "a", label: "Same"}, {id: "b", label: "Same"}, {id: "c"}]}, "nodes[].id");
  assert.deepEqual(twin.map((choice) => choice.label), ["Same (a)", "Same (b)", "c"], "two boxes with one text are told apart by their ids");
  assert.deepEqual(model.listChoicesFrom(flowchart.dataSchema, undefined, "nodes[].id"), []);
  assert.deepEqual(model.listChoicesFrom(flowchart.dataSchema, data, "no_such[].id"), []);
  assert.deepEqual(model.listChoicesFrom(flowchart.dataSchema, data, "free text"), [], "a path that names no list gives no choice");
  const edgeSchema = flowchart.dataSchema.properties.edges.items;
  assert.deepEqual(model.chooseNewItemIds({from: "", to: ""}, edgeSchema, flowchart.dataSchema, data, []), {from: "start", to: "check"}, "two different ends");
  assert.deepEqual(model.chooseNewItemIds({from: "", to: ""}, edgeSchema, flowchart.dataSchema, {nodes: [{id: "only", label: "One"}]}, []),
                   {from: "only", to: "only"}, "one box is all there is");
  assert.deepEqual(model.chooseNewItemIds({from: "x", to: ""}, edgeSchema, flowchart.dataSchema, data, []), {from: "x", to: "start"}, "an end already set stays");
  assert.deepEqual(model.chooseNewItemIds({from: "", to: ""}, edgeSchema, flowchart.dataSchema, data, data.edges), {from: "start", to: "session"},
                   "an arrow no other arrow is: start to check is taken");
  assert.deepEqual(model.chooseNewItemIds({from: "", to: ""}, edgeSchema, flowchart.dataSchema, {nodes: [{id: "a", label: "A"}, {id: "b", label: "B"}]},
                                          [{from: "a", to: "b"}]), {from: "b", to: "a"}, "a to b is taken, b to a is another arrow");
  assert.deepEqual(model.chooseNewItemIds({from: "", to: ""}, edgeSchema, flowchart.dataSchema, {nodes: [{id: "a", label: "A"}, {id: "b", label: "B"}]},
                                          [{from: "a", to: "b"}, {from: "b", to: "a"}]), {from: "a", to: "b"}, "every pair taken: the first one");
  assert.deepEqual(model.chooseNewItemIds({from: "", to: ""}, edgeSchema, flowchart.dataSchema, data, [null, "x", {from: "start"}]), {from: "start", to: "check"},
                   "items that are not arrows hold no pair");
  const lineSchema = readEntry("dialogue").dataSchema.properties.lines.items;
  const talk = readEntry("dialogue").example.data;
  assert.equal(model.chooseNewItemIds({id: "x", by: "", text: ""}, lineSchema, readEntry("dialogue").dataSchema, talk, talk.lines).by, "mia", "a speaker may repeat");
  assert.deepEqual(model.chooseNewItemIds({from: "", to: ""}, edgeSchema, flowchart.dataSchema, {nodes: []}, []), {from: "", to: ""}, "no box to choose");
  const gantt = readEntry("gantt");
  const waitSchema = gantt.dataSchema.properties.tasks.items.properties.after.items;
  assert.equal(model.chooseNewItemIds("", waitSchema, gantt.dataSchema, gantt.example.data, ["plan"]), "build", "a plain text takes the first id not taken");
  assert.equal(model.chooseNewItemIds("", waitSchema, gantt.dataSchema, gantt.example.data, ["plan", "build", "ship"]), "plan", "every id taken: the first");
  assert.deepEqual(model.chooseNewItemIds({id: "a", name: "A"}, flowchart.dataSchema.properties.nodes.items, flowchart.dataSchema, data, []),
                   {id: "a", name: "A"}, "an item with no choice box is given back as it is");
  assert.deepEqual(model.chooseNewItemIds(5, {type: "number"}, flowchart.dataSchema, data, []), 5, "a number is given back");
  assert.deepEqual(model.chooseNewItemIds([1, 2], {type: "array", items: {type: "number"}}, flowchart.dataSchema, data, []), [1, 2], "a pair is given back");
});

// Defect: a new git commit had an empty branch ("the git history has no branch ") and its parents were typed names, because a box
// could only choose from a list of objects (`nodes[].id`), and the branches are a list of plain texts. Fix: a path ending in `[]`
// (`branches[]`) names a list of plain values: each value is an id and its own text.
test("the choices of a box can come from a list of plain values, and a new commit starts on a branch that exists defect", () => {
  const history = readEntry("git_history");
  const data = history.example.data;
  assert.deepEqual(model.listChoicesFrom(history.dataSchema, data, "branches[]"),
                   [{id: "main", label: "main"}, {id: "search", label: "search"}, {id: "tidy-up", label: "tidy-up"}]);
  assert.deepEqual(model.listChoicesFrom(history.dataSchema, {branches: ["a", 2, null, {id: "x"}, ["p", "q"], ""]}, "branches[]"),
                   [{id: "a", label: "a"}, {id: "2", label: "2"}, {id: "", label: ""}], "a text and a number are values; a missing value, an object and a pair are not");
  assert.deepEqual(model.listChoicesFrom(history.dataSchema, {}, "branches[]"), [], "no list yet");
  assert.deepEqual(model.listChoicesFrom(history.dataSchema, undefined, "branches[]"), []);
  assert.deepEqual(model.listChoicesFrom(history.dataSchema, {branches: "main"}, "branches[]"), [], "a text where a list stands");
  const commitSchema = history.dataSchema.properties.commits.items;
  assert.deepEqual(model.chooseNewItemIds({id: "", branch: "", message: "keep"}, commitSchema, history.dataSchema, data, data.commits),
                   {id: "", branch: "main", message: "keep"}, "a new commit is on the first branch");
  assert.equal(model.chooseNewItemIds({id: "", branch: "search", message: "keep"}, commitSchema, history.dataSchema, data, data.commits).branch, "search", "a branch already chosen stays");
  assert.equal(model.chooseNewItemIds({id: "", branch: "", message: "keep"}, commitSchema, history.dataSchema, {branches: []}, []).branch, "", "no branch to choose");
  const parentSchema = commitSchema.properties.parents.items;
  assert.equal(model.chooseNewItemIds("", parentSchema, history.dataSchema, data, []), "c1", "a new parent is the first commit");
  assert.equal(model.chooseNewItemIds("", parentSchema, history.dataSchema, data, ["c1", "c2"]), "c3", "and not one the commit already follows");
  assert.equal(model.chooseNewItemIds("", parentSchema, history.dataSchema, {commits: []}, []), "", "no commit to choose");
  const walk = readEntry("graph_walk");
  const edgeSchema = walk.dataSchema.properties.edges.items;
  assert.deepEqual(model.chooseNewItemIds({from: "", to: ""}, edgeSchema, walk.dataSchema, walk.example.data, walk.example.data.edges), {from: "b", to: "a"},
                   "a new line joins two nodes no other line joins");
  const globe = readEntry("globe");
  const arcSchema = globe.dataSchema.properties.arcs.items;
  assert.deepEqual(model.chooseNewItemIds({id: "", from: "", to: ""}, arcSchema, globe.dataSchema, globe.example.data, globe.example.data.arcs),
                   {id: "", from: "tyo", to: "fra"}, "a new arc joins two places no other arc joins");
});

// Defect: renaming the branch "search" to "feature" left commits 2, 4 and 5 on "search", marked the action "search" as "(missing)" and
// failed the scene. Fix: a rename of a plain value that a box chooses from follows into those boxes and into the actions' targets.
test("a renamed branch follows into the commits on it and the actions that name it, and a list nothing chooses from is left alone defect", () => {
  const history = readEntry("git_history");
  const scene = model.buildSceneFromTemplate(history, "scene-1", "History");
  const renamed = model.changeSceneContent(history, scene, {...scene.data, branches: ["main", "feature", "tidy-up"]});
  assert.deepEqual(renamed.data.commits.map((commit) => commit.branch), ["main", "feature", "tidy-up", "feature", "feature"]);
  assert.deepEqual(renamed.animations.map((animation) => animation.events.map((event) => event.targets)),
                   [[["c1"], ["main", "c1"], ["feature", "c1"], ["c1"]], [["c2"], ["main", "c2"]], [["c3", "c4"], ["c4", "c3"]], [["c5"], ["c5"]]]);
  assert.deepEqual(findMissingTargets(history, renamed), [], "no action names a branch that is gone");
  const moved = model.changeSceneContent(history, scene, {...scene.data, branches: ["search", "main", "tidy-up"]});
  assert.deepEqual(moved.data.commits, scene.data.commits, "moving a branch is no rename");
  assert.deepEqual(moved.animations, scene.animations);
  const taken = model.changeSceneContent(history, scene, {...scene.data, branches: ["main", "main", "tidy-up"]});
  assert.deepEqual(taken.data.commits, scene.data.commits, "a name another branch holds is no rename");
  const shorter = model.changeSceneContent(history, scene, {...scene.data, branches: ["main", "search"]});
  assert.deepEqual(shorter.data.commits.map((commit) => commit.id), ["c1", "c2", "c4", "c5"], "a removed branch is no rename: the commit on it goes, the others stay");
  const typed = model.changeSceneContent(history, scene, {...scene.data, branches: ["main", 7, "tidy-up"]});
  assert.deepEqual(typed.data.commits, scene.data.commits, "a value that is no text is no rename");
  const withoutList = model.changeSceneContent(history, {...scene, data: {commits: scene.data.commits}}, {commits: scene.data.commits, branches: ["a"]});
  assert.deepEqual(withoutList.data.commits, scene.data.commits, "no earlier list: nothing to rename");
  // a list of plain values no box names: a changed value renames nothing (the hosts' cast without the boxes that name a host)
  const {dataSchema, ...rest} = readEntry("hosts");
  const hosts = {...rest, dataSchema: {...dataSchema, properties: {cast: dataSchema.properties.cast}}};
  const studio = {id: "scene-1", template: "hosts", data: {cast: ["ada"]}, animations: [{words: "", mood: "calm", events: [{action: "show", targets: ["ada"]}]}]};
  const swapped = model.changeSceneContent(hosts, studio, {cast: ["milo"]});
  assert.deepEqual(swapped.animations[0].events[0].targets, ["ada"]);
});

// Defect: a `branch` action showed one row of buttons, the commit and the branch, saved in the order they were clicked, so a click on the
// wrong one saved [c1, main] and the scene failed. Fix: the contract names each place of the pair (`target_slots`), and the pair is kept in
// that order.
test("a contract names the places of a pair of ids, and the pair is arranged in that order whatever order it came in defect", () => {
  const history = readEntry("git_history");
  const data = history.example.data;
  const slots = model.listTargetSlots(history, "branch");
  assert.deepEqual(slots, [{title: "Branch", ids: "branch"}, {title: "Starts on", ids: "commit"}]);
  assert.deepEqual(model.listTargetSlots(history, "fast_forward").map((slot) => slot.title), ["Branch", "Moves to"]);
  assert.deepEqual(model.listTargetSlots(history, "conflict").map((slot) => [slot.title, slot.ids]), [["Merged into", "commit"], ["Merged", "commit"]]);
  assert.deepEqual(model.listTargetSlots(history, "show"), [], "an action with no places");
  assert.deepEqual(model.listTargetSlots(history, "no_such_action"), []);
  assert.deepEqual(model.listTargetSlots({}, "branch"), [], "a tool with no actions");
  assert.deepEqual(model.listTargetSlots({actions: {x: {target_slots: "pair"}}}, "x"), [], "a key that is no list");
  assert.deepEqual(model.listTargetSlots({actions: {x: {target_slots: [{title: "A"}, "b", null]}}}, "x"), [], "a place with no kind of id");
  const choices = model.collectTargetChoices(history, data);
  assert.deepEqual(model.arrangeTargetsInSlots(slots, choices, ["c1", "main"]), ["main", "c1"], "the wrong order is put right");
  assert.deepEqual(model.arrangeTargetsInSlots(slots, choices, ["search", "c4"]), ["search", "c4"], "a right pair stays");
  assert.deepEqual(model.arrangeTargetsInSlots(slots, choices, []), ["main", "c1"], "no target: the first of each kind");
  assert.deepEqual(model.arrangeTargetsInSlots(slots, choices, undefined), ["main", "c1"]);
  assert.deepEqual(model.arrangeTargetsInSlots(slots, choices, null), ["main", "c1"]);
  assert.deepEqual(model.arrangeTargetsInSlots(slots, choices, ["c3"]), ["main", "c3"], "a commit alone gives the commit's place and the first branch");
  assert.deepEqual(model.arrangeTargetsInSlots(slots, choices, [7, 9]), ["main", "c1"], "numbers are no ids: the first of each kind");
  const conflict = model.listTargetSlots(history, "conflict");
  assert.deepEqual(model.arrangeTargetsInSlots(conflict, choices, ["c4", "c3"]), ["c4", "c3"], "two places of one kind keep their order");
  assert.deepEqual(model.arrangeTargetsInSlots(conflict, choices, ["c3"]), ["c3", "c1"], "the second place takes the first commit it has not used");
  assert.deepEqual(model.arrangeTargetsInSlots(slots, model.collectTargetChoices(history, {branches: [], commits: data.commits}), ["main", "c2"]), [],
                   "no branch to choose: nothing to arrange");
  assert.deepEqual(model.changeSlotTarget(slots, choices, ["main", "c1"], 1, "c2"), ["main", "c2"], "one place changed, the other kept");
  assert.deepEqual(model.changeSlotTarget(slots, choices, ["c1", "main"], 0, "search"), ["search", "main"], "a wrong id in the other place stays until it is chosen again");
  assert.deepEqual(model.changeSlotTarget(slots, choices, undefined, 1, "c4"), ["main", "c4"], "no pair yet: the first of the other place");
  assert.deepEqual(model.changeSlotTarget(slots, choices, ["search"], 1, "c4"), ["search", "c4"], "a pair with one missing place");
  // a new action and a change of action
  const fresh = model.buildNewAction("branch", history.actions.branch.targets, [], false);
  assert.deepEqual(fresh, {action: "branch", targets: []}, "the plain builder knows no places");
  assert.deepEqual(model.changeEventAction({action: "head", targets: ["c3"]}, "branch", history.actions.branch.targets, []), {action: "branch", targets: ["c3"]});
});

// Defect: the graph walk's `visit` offered five buttons (nodes and lines) and a typed box saying "[node id]", `explore` the nodes, the
// history's `head` the branch names beside the commits, the globe's `turn` took two places and offered the arcs, and a gauge's `highlight`
// was offered on a dial. Fix: each action names its kind of id (`target_ids`) and how many (`max_targets`), in words, not brackets.
test("the four tools' actions offer only the kind of id they take, one where the page reads one, and need no typed box defect", () => {
  const walk = readEntry("graph_walk");
  const graph = walk.example.data;
  assert.deepEqual(model.listActionTargetIds(walk, "visit", graph), ["a", "b", "c"]);
  assert.deepEqual(model.listActionTargetIds(walk, "frontier", graph), ["a", "b", "c"]);
  assert.deepEqual(model.listActionTargetIds(walk, "done", graph), ["a", "b", "c"]);
  assert.deepEqual(model.listActionTargetIds(walk, "explore", graph), ["a->b", "a->c"]);
  assert.deepEqual(model.listActionTargetIds(walk, "show", graph), ["a", "b", "c", "a->b", "a->c"], "show names both");
  assert.deepEqual(["visit", "explore", "frontier", "done", "show"].map((action) => model.describeTargetRule(walk, action, graph).maxTargets), [1, 1, undefined, undefined, undefined]);
  assert.deepEqual(["visit", "explore"].map((action) => model.describeTargetRule(walk, action, graph).need), ["required", "required"], "words, not a typed list");
  const history = readEntry("git_history");
  const commits = history.example.data;
  for (const action of ["show", "head", "highlight", "done"]) {
    assert.deepEqual(model.listActionTargetIds(history, action, commits), ["c1", "c2", "c3", "c4", "c5"], `${action}: commits only`);
  }
  assert.equal(model.describeTargetRule(history, "head", commits).maxTargets, 1);
  assert.equal(model.describeTargetRule(history, "head", commits).need, "required");
  const globe = readEntry("globe");
  const earth = globe.example.data;
  assert.deepEqual(["turn", "mark"].map((action) => model.listActionTargetIds(globe, action, earth)), [["fra", "tyo"], ["fra", "tyo"]]);
  assert.deepEqual(model.listActionTargetIds(globe, "arc", earth), ["flight"]);
  assert.deepEqual(["turn", "mark", "arc"].map((action) => model.describeTargetRule(globe, action, earth).maxTargets), [1, undefined, 1]);
  const gauge = readEntry("gauge");
  const bars = {kind: "bars", bars: [{id: "disk", label: "Disk"}, {id: "net", label: "Network"}]};
  assert.deepEqual(model.listActionTargetIds(gauge, "show", bars), ["disk", "net"]);
  assert.deepEqual(model.listActionTargetIds(gauge, "highlight", bars), ["disk", "net"]);
  assert.deepEqual(model.listActionTargetIds(gauge, "set", bars), [], "set takes a typed pair: no bar button");
  assert.equal(model.describeTargetRule(gauge, "set", bars).need, "values");
  assert.equal(model.describeTargetRule(gauge, "set", bars).hint, "A number for a dial, or a bar and then a number for bars");
  assert.deepEqual(model.listActionTargetIds(gauge, "show", gauge.example.data), [], "a dial holds no bar");
  assert.deepEqual(model.collectTargetChoices(gauge, bars).map((choice) => [choice.label, choice.title]), [["Disk", "disk"], ["Network", "net"]], "the bars' names");
  assert.deepEqual(model.collectTargetChoices(gauge, {kind: "bars", bars: [null, "x", {id: "n"}]}).map((choice) => choice.label), ["n"], "an item that is no record is skipped");
  // an action that names a kind of id never needs a typed box; the rule says so
  assert.equal(model.describeTargetRule(history, "head", commits).isOfIds, true);
  assert.equal(model.describeTargetRule(history, "branch", commits).isOfIds, true, "a pair of places names kinds too");
  assert.equal(model.describeTargetRule(gauge, "set", bars).isOfIds, true, "a set is a bar and a number, each in a box of its own kind");
  assert.equal(model.describeTargetRule(readEntry("pie"), "show", {}).isOfIds, false, "a tool that names none");
});

// Defect: a gauge set to "bars" kept `highlight` for a dial, and a dial offered it ("the dial has no action highlight"). Fix: `for_kinds`
// on highlight.
test("a gauge offers highlight only as bars and a change to a dial drops it defect", () => {
  const gauge = readEntry("gauge");
  assert.deepEqual(model.listOfferedActions(gauge, {kind: "dial"}), ["show", "set"]);
  assert.deepEqual(model.listOfferedActions(gauge, {kind: "bars"}), ["show", "set", "highlight"]);
  assert.deepEqual(model.listOfferedActions(gauge, undefined), ["show", "set", "highlight"], "no content yet: every action");
  const scene = {id: "scene-1", template: "gauge", data: {kind: "bars", bars: [{id: "disk", label: "Disk"}]},
                 animations: [{words: "", mood: "calm", events: [{action: "show"}, {action: "highlight", targets: ["disk"]}]}]};
  const dial = model.changeSceneContent(gauge, scene, {kind: "dial"});
  assert.deepEqual(dial.animations[0].events.map((event) => event.action), ["show"]);
});

// Defect (found in the round 7 sweep of the tools not yet reviewed): the isometric, state machine, sankey and map had the ends of a
// link, move, flow and route as typed texts, so a new one was empty and the picture failed; the venn's "circles it belongs to" and the
// physics pendulum's body were typed too. Fix: each is a choice from the scene's own parts (`choose_from`).
test("the ends of a link, move, flow and route, a venn item's circles and a pendulum's body are choices from the scene's parts defect", () => {
  const joined = [["isometric", "links", {from: "", to: ""}], ["state_machine", "transitions", {from: "", to: "", event: "go"}],
                  ["sankey", "links", {from: "", to: "", value: 5}], ["map", "routes", {id: "", from: "", to: ""}]];
  for (const [name, listKey, empty] of joined) {
    const entry = readEntry(name);
    const data = entry.example.data;
    const partKey = {isometric: "tiles", state_machine: "states", sankey: "nodes", map: "places"}[name];
    const partIds = data[partKey].map((part) => part.id);
    const fresh = model.chooseNewItemIds(empty, entry.dataSchema.properties[listKey].items, entry.dataSchema, data, data[listKey]);
    assert.ok(partIds.includes(fresh.from) && partIds.includes(fresh.to), `${name}: a new end is a part that exists: ${JSON.stringify(fresh)}`);
    assert.notEqual(fresh.from, fresh.to, `${name}: the two ends differ`);
    assert.ok(!data[listKey].some((other) => other.from === fresh.from && other.to === fresh.to), `${name}: no other one joins the same two parts`);
    assert.deepEqual(model.listChoicesFrom(entry.dataSchema, data, `${partKey}[].id`).map((choice) => choice.id), partIds);
  }
  const venn = readEntry("venn");
  const inSchema = venn.dataSchema.properties.items.items.properties.in.items;
  assert.equal(model.chooseNewItemIds("", inSchema, venn.dataSchema, venn.example.data, ["cats"]), "dogs", "a new circle is one the item is not in yet");
  assert.equal(model.chooseNewItemIds("", inSchema, venn.dataSchema, {sets: []}, []), "", "no circle to choose");
  const vennScene = model.buildSceneFromTemplate(venn, "scene-1", "Sets");
  const renamed = model.changeSceneContent(venn, vennScene, {...vennScene.data, sets: vennScene.data.sets.map((set) => (set.id === "cats" ? {...set, id: "felines"} : set))});
  assert.deepEqual(renamed.data.items.map((item) => item.in), [["felines"], ["dogs"], ["felines", "dogs"]], "a renamed circle follows into the items");
  const physics = readEntry("physics");
  const pendulum = physics.dataSchema.properties.pendulums.items;
  assert.equal(model.chooseNewItemIds({id: "", pivot: [1, 2], body: ""}, pendulum, physics.dataSchema, physics.example.data, []).body, "ball", "a new pendulum swings the first body");
  assert.equal(model.chooseNewItemIds({id: "", pivot: [1, 2], body: "box"}, pendulum, physics.dataSchema, physics.example.data, []).body, "box", "a chosen body stays");
});

// The sweep's actions that take one kind of id name it, and the ones that take typed values offer no id button.
test("the actions of the tools not yet reviewed offer the ids of their own kind and the typed ones none defect", () => {
  const venn = readEntry("venn");
  assert.deepEqual(model.listActionTargetIds(venn, "show", venn.example.data), ["cats", "dogs"], "circles only, not the things in them");
  assert.deepEqual(model.listActionTargetIds(venn, "place", venn.example.data), ["purr", "bark", "pets"], "things only");
  const iso = readEntry("isometric");
  assert.deepEqual(model.listActionTargetIds(iso, "send", iso.example.data), ["laptop->server"], "links only");
  assert.deepEqual(model.listActionTargetIds(iso, "alert", iso.example.data), ["laptop", "server"], "tiles only");
  const machine = readEntry("state_machine");
  assert.deepEqual(model.listActionTargetIds(machine, "enter", machine.example.data), ["new", "paid", "shipped"]);
  assert.deepEqual(model.listActionTargetIds(machine, "transition", machine.example.data), ["new->paid", "paid->shipped"]);
  assert.deepEqual(["enter", "transition"].map((action) => model.describeTargetRule(machine, action, {}).maxTargets), [1, 1]);
  const scatter = readEntry("scatter");
  assert.deepEqual(model.listActionTargetIds(scatter, "note", scatter.example.data), [], "a note's point is typed, not a group");
  assert.equal(model.describeTargetRule(scatter, "note", {}).hint, "Across, up, then the words of the note");
  const racing = readEntry("racing_bars");
  assert.deepEqual(model.listActionTargetIds(racing, "play", racing.example.data), [], "periods are chosen in two places of their own (round 11), so no bar's id is offered as a button");
  const chart = readEntry("unit_chart");
  assert.deepEqual(model.listActionTargetIds(chart, "grow", chart.example.data), [], "a thing and its places are typed");
  assert.deepEqual(model.listActionTargetIds(chart, "fill", chart.example.data), chart.example.data.groups.map((group) => group.id), "groups only");
  assert.deepEqual(model.collectTargetChoices(readEntry("pie"), readEntry("pie").example.data).map((choice) => choice.label),
                   readEntry("pie").example.data.slices.map((slice) => slice.label), "a slice's button shows its name");
});
