// Features: the page's rules of round 16 (the experience of making a video): a new scene is named by its tool and the video prints no
// headline for it until the person renames it, a scene that still holds the tool's example is known, the list of what looks unfinished
// before the video is made, a scene dragged to a place, one face for every scene, and the scenes a plan from a topic builds.
// Run: node --test studio/tests/round16_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import * as model from "../web/src/project_model.js";
import * as experience from "../web/src/experience_model.js";

const PIE = {
  name: "pie_chart", useFor: "shares", ids: {slice: "slices[].id"}, actions: {show: {}, highlight: {}},
  dataSchema: {type: "object", properties: {slices: {type: "array", items: {type: "object", properties: {id: {type: "string"}, label: {type: "string"}, value: {type: "number"}}}}}},
  example: {data: {slices: [{id: "a", label: "A", value: 1}, {id: "b", label: "B", value: 2}]},
            events: [{animation: 1, action: "show"}, {animation: 2, action: "highlight", targets: ["a"]}, {animation: 3, action: "highlight", targets: ["b"]}]},
};
const CARD = {name: "text_card", useFor: "a card", ids: {}, actions: {show: {}}, dataSchema: {type: "object", properties: {title: {type: "string"}}},
              example: {data: {title: "T"}, events: [{animation: 1, action: "show"}]}};
const RESOLUTION = [1080, 1920];

function buildProject() {
  const opening = model.buildSceneFromTemplate(CARD, "scene-1", "Intro", RESOLUTION);
  return {name: "P", resolution: RESOLUTION, scenes: [{...opening, data: {title: "Intro"}, avatar: {shape: "circle", corner: "top-right", size: "large"}}]};
}

test("a new scene is named by its tool, numbered when the name is taken, and marked as not yet the person's title defect", () => {
  // Defect: every new scene was called "New scene", five scenes of five tools read the same in the list and in the video.
  // Fix: the scene starts with its tool's name ("Pie chart", "Pie chart 2") and the mark titleIsDefault.
  let {project} = model.addScene(buildProject(), PIE, 0);
  ({project} = model.addScene(project, PIE, 1));
  ({project} = model.addScene(project, CARD, 2));
  assert.deepEqual(project.scenes.map((scene) => scene.title), ["Intro", "Pie chart", "Pie chart 2", "Word card"]);
  assert.deepEqual(project.scenes.map((scene) => scene.titleIsDefault === true), [false, true, true, true]);
});

test("a scene still named by its tool takes the name of the tool it is changed to, one the person named keeps its name", () => {
  const {project} = model.addScene(buildProject(), PIE, 0);
  const changed = model.changeSceneTemplate(project.scenes[1], CARD, RESOLUTION, project);
  assert.equal(changed.title, "Word card");
  assert.equal(changed.titleIsDefault, true);
  const named = experience.renameScene(project.scenes[1], "Visits by city");
  assert.equal(named.titleIsDefault, undefined);
  assert.equal(model.changeSceneTemplate(named, CARD, RESOLUTION, project).title, "Visits by city");
});

test("renaming a scene makes the title the person's", () => {
  const {project} = model.addScene(buildProject(), PIE, 0);
  const renamed = experience.renameScene(project.scenes[1], "Visits");
  assert.equal(renamed.title, "Visits");
  assert.equal("titleIsDefault" in renamed, false);
});

test("a scene added after a scene with a small circle takes the circle, and the opening's large face is not carried", () => {
  const first = model.addScene(buildProject(), PIE, 0);
  assert.deepEqual(first.project.scenes[1].avatar, {shape: "none", corner: "top-right", size: "small"});
  const withCircle = {...first.project, scenes: first.project.scenes.map((scene, place) => (place === 1 ? {...scene, avatar: {shape: "circle", corner: "bottom-left", size: "small", face: "man"}} : scene))};
  const second = model.addScene(withCircle, CARD, 1);
  assert.deepEqual(second.project.scenes[2].avatar, {shape: "circle", corner: "bottom-left", size: "small"}, "the circle without the face of its own: it takes the project's face");
});

test("a scene holds the tool's example until a field changes", () => {
  const {project} = model.addScene(buildProject(), PIE, 0);
  const scene = project.scenes[1];
  assert.equal(experience.isExampleContent(scene, PIE, RESOLUTION), true);
  assert.equal(experience.isExampleContent({...scene, data: {slices: [{id: "a", label: "Mine", value: 1}, {id: "b", label: "B", value: 2}]}}, PIE, RESOLUTION), false);
  assert.equal(experience.isExampleContent(project.scenes[0], CARD, RESOLUTION), false, "the opening card holds its own title");
});

test("the check before the video lists a default title, an example and silent animations, each with its scene", () => {
  let {project} = model.addScene(buildProject(), PIE, 0);
  const mine = {...project.scenes[1], data: {slices: [{id: "a", label: "Mine", value: 1}]}, animations: [{words: "One.", mood: "calm", events: []}, {words: "", mood: "calm", events: []}]};
  project = {...project, scenes: [{...project.scenes[0], animations: [{words: "Hello there.", mood: "calm", events: []}], data: {title: "Mine"}}, experience.renameScene(mine, "Mine")]};
  assert.deepEqual(experience.listUnfinishedScenes(project, [PIE, CARD]).map((line) => [line.index, line.kind]), [[1, "words"]]);
  const added = model.addScene(project, CARD, 1).project;
  const lines = experience.listUnfinishedScenes(added, [PIE, CARD]);
  assert.deepEqual(lines.map((line) => [line.index, line.kind]), [[1, "words"], [2, "title"], [2, "example"], [2, "words"]]);
  assert.match(lines[1].text, /^Scene 3 \(Word card\) still has the name the studio gave it/);
  assert.match(lines[3].text, /has 1 of its 1 animations with no words/);
  assert.deepEqual(experience.listUnfinishedScenes({...added, scenes: added.scenes.slice(0, 1)}, [PIE, CARD]), []);
});

test("a scene dragged to a place makes room, and a place outside the list changes nothing", () => {
  let {project} = model.addScene(buildProject(), PIE, 0);
  ({project} = model.addScene(project, PIE, 1));
  ({project} = model.addScene(project, CARD, 2));
  const moved = experience.moveSceneTo(project, 3, 1);
  assert.deepEqual(moved.project.scenes.map((scene) => scene.id), ["scene-1", "scene-4", "scene-2", "scene-3"]);
  assert.equal(moved.index, 1);
  assert.equal(experience.moveSceneTo(project, 0, 9).project, project);
  assert.equal(experience.moveSceneTo(project, 2, 2).index, 2);
  const down = experience.moveSceneTo(project, 0, 3);
  assert.deepEqual(down.project.scenes.map((scene) => scene.id), ["scene-2", "scene-3", "scene-4", "scene-1"]);
});

test("one face for every scene sets the project's face and takes the face of each scene's own away", () => {
  let {project} = model.addScene(buildProject(), PIE, 0);
  project = {...project, face: "young-woman", scenes: project.scenes.map((scene, place) => (place === 1 ? {...scene, avatar: {shape: "circle", size: "small", corner: "top-left", face: "man"}} : scene))};
  const all = experience.useFaceInEveryScene(project, "man");
  assert.equal(all.face, "man");
  assert.deepEqual(all.scenes[1].avatar, {shape: "circle", size: "small", corner: "top-left"});
  assert.equal(all.scenes[0], project.scenes[0], "a scene with no face of its own is untouched");
});

test("an action moved up or down changes places with its neighbour, and a move past either end changes nothing", () => {
  // Defect: the actions of one animation start in their written order, and a pause added after a play could not be put before it.
  const animation = {words: "x", mood: "calm", events: [{action: "play"}, {action: "zoom"}, {action: "pause"}]};
  assert.deepEqual(model.moveEvent(animation, 2, -1).events.map((event) => event.action), ["play", "pause", "zoom"]);
  assert.deepEqual(model.moveEvent(animation, 0, 1).events.map((event) => event.action), ["zoom", "play", "pause"]);
  assert.equal(model.moveEvent(animation, 0, -1), animation);
  assert.equal(model.moveEvent(animation, 2, 1), animation);
});

test("an action with no target chosen says what it then does, in the contract's words", () => {
  // Defect: a zoom with no place read "none chosen: all", where it goes back to the whole recording.
  assert.equal(model.sayNoneMeaning("one mark id, or none (back to the whole recording)"), "back to the whole recording");
  assert.equal(model.sayNoneMeaning("task ids, or none for the critical path"), "the critical path");
  assert.equal(model.sayNoneMeaning("slice ids, or none for all"), "all");
  assert.equal(model.sayNoneMeaning("anything"), "all");
  // Defect: the face-off's result action ("side ids; none for both") asked for a side in red in the untouched example.
  assert.equal(model.describeTargetNeed("side ids; none for both"), "optional");
  assert.equal(model.sayNoneMeaning("side ids; none for both"), "both");
  // Defect: the PC build's show action ("block ids and the model's id, none for all") asked for a part in red in the untouched example.
  assert.equal(model.describeTargetNeed("block ids and the model's id, none for all"), "optional");
  assert.equal(model.sayNoneMeaning("block ids and the model's id, none for all"), "all");
});

test("no face in any scene takes the face off every scene, and a scene added after it comes without a face", () => {
  // Defect: a video with no presenter had to be made by choosing None on the Avatar tab of each scene, one by one.
  let {project} = model.addScene(buildProject(), PIE, 0);
  project = {...project, scenes: project.scenes.map((scene, place) => (place === 1 ? {...scene, avatar: {shape: "circle", size: "small", corner: "top-left"}} : scene))};
  const none = experience.takeFaceOffEveryScene(project);
  assert.deepEqual(none.scenes.map((scene) => scene.avatar.shape), ["none", "none"]);
  assert.equal(none.scenes[1].avatar.corner, "top-left", "the corner is kept for a face put back later");
  const added = model.addScene(none, CARD, 1).project;
  assert.equal(added.scenes[2].avatar.shape, "none");
});

test("the narrator menu names the usual narrator, not a face, when no scene shows a face defect", () => {
  // Defect: with "No face in any scene" pressed, the narrator menu's first choice still read "The face's own voice".
  // The fix asks whether any scene shows a face, and the menu names the narrator's usual voice when none does.
  let {project} = model.addScene(buildProject(), PIE, 0);
  project = {...project, scenes: project.scenes.map((scene, place) => (place === 1 ? {...scene, avatar: {shape: "circle", size: "small", corner: "top-left"}} : scene))};
  assert.equal(experience.isFaceInAnyScene(project), true);
  assert.equal(experience.isFaceInAnyScene(experience.takeFaceOffEveryScene(project)), false);
});

test("a plan builds scenes of the tools it names with its titles and words, and drops a tool the catalogue lacks", () => {
  const project = buildProject();
  const plan = [{tool: "pie_chart", title: "Where visits come from", words: ["First.", "Second."]},
                {tool: "no_such_tool", title: "Gone", words: ["x"]},
                {tool: "text_card", title: "", words: ["A card sentence.", "Another.", "A third."]}];
  const built = experience.addPlannedScenes(project, [PIE, CARD], plan);
  assert.equal(built.count, 2);
  assert.equal(built.index, 1);
  assert.deepEqual(built.project.scenes.map((scene) => scene.id), ["scene-1", "scene-2", "scene-3"]);
  const [pie, card] = built.project.scenes.slice(1);
  assert.equal(pie.title, "Where visits come from");
  assert.equal(pie.titleIsDefault, undefined, "a planned title is the person's own");
  assert.deepEqual(pie.animations.map((animation) => [animation.words, animation.events.map((event) => event.action)]), [["First.", ["show"]], ["Second.", ["highlight"]], ["", ["highlight"]]],
                   "the animations the example's actions need stay, the words fill them in order");
  assert.equal(card.title, "Word card");
  assert.equal(card.titleIsDefault, true, "a plan without a title gives the tool's name, not printed");
  assert.deepEqual(card.animations.map((animation) => animation.words), ["A card sentence.", "Another.", "A third."]);
  assert.deepEqual(pie.data, JSON.parse(JSON.stringify(PIE.example.data)), "the example content, to be replaced");
});
