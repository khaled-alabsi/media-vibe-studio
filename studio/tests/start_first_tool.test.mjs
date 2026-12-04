// The first scene a new project opens on, when the start screen's choice names a tool: what the scene holds, with no browser.
// Run: node --test studio/tests/start_first_tool.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {canDrawBoard} from "../web/src/chalkboard_model.js";
import {buildFirstScene, startProject, startWithTool} from "../web/src/first_scene_model.js";

const TEMPLATE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

// Give me a tool as the page's catalogue holds it, read from the tool's own contract file.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATE_DIR, `${name}.contract.json`), "utf8"));
  return {name, hint: contract.hint, useFor: contract.use_for, dataSchema: contract.data_schema, example: contract.example};
}

// Give me a project as the server makes it: one title card holding the project's name, the avatar large in the kind's corner.
function buildNewProject(kind) {
  const isShort = kind === "short";
  return {folder: "my-lesson", name: "My lesson", kind, resolution: isShort ? [1080, 1920] : [1920, 1080], language: "en", style: "dark",
          scenes: [{id: "scene-1", title: "My lesson", template: "chapter", data: {label: "Introduction", title: "My lesson"},
                    animations: [{words: "", mood: "calm", events: [{action: "show", targets: []}]}],
                    avatar: {shape: "circle", corner: isShort ? "top-right" : "bottom-right", size: "large"}}]};
}

test("a project that starts with the chalkboard opens on an empty board, with one animation waiting for the first word", () => {
  // Defect: a new project could start only with a title card; the chalkboard took a tool change, a search, a pick and
  // "Remove the example". Fix: the start screen chooses the first scene's tool, and the chalkboard comes empty.
  const project = buildNewProject("short");
  const board = startWithTool(project, readEntry("chalkboard"));
  assert.equal(board.scenes.length, 1, "the title card is replaced, not kept beside the board");
  const [scene] = board.scenes;
  assert.equal(scene.template, "chalkboard");
  assert.equal(scene.id, "scene-1");
  assert.equal(scene.title, "Chalkboard");
  assert.equal(scene.titleIsDefault, true, "the video prints no headline until the person names the scene");
  assert.equal(canDrawBoard(scene.data), false, "no word, formula or diagram is on the board yet");
  assert.deepEqual(scene.data.cells || [], []);
  assert.deepEqual(scene.data.arrows || [], []);
  assert.deepEqual(scene.data.sentences || [], []);
  assert.deepEqual(scene.animations, [{words: "", mood: "calm", events: []}]);
});

test("the first scene keeps the presenter's circle in the project's own corner, small, so it does not cover the board", () => {
  assert.deepEqual(buildFirstScene(buildNewProject("short"), readEntry("chalkboard")).avatar, {shape: "circle", corner: "top-right", size: "small"});
  assert.deepEqual(buildFirstScene(buildNewProject("long"), readEntry("chalkboard")).avatar, {shape: "circle", corner: "bottom-right", size: "small"});
  const noFace = buildNewProject("short");
  noFace.scenes[0].avatar = {shape: "none", corner: "top-right", size: "small"};
  assert.equal(buildFirstScene(noFace, readEntry("chalkboard")).avatar.shape, "none");
});

test("any other tool starts with its own example, named by the tool, and a project never changes the one it was given", () => {
  const project = buildNewProject("long");
  const before = JSON.stringify(project);
  const started = startWithTool(project, readEntry("pie"));
  assert.equal(JSON.stringify(project), before, "the project it was given is left as it was");
  const [scene] = started.scenes;
  assert.equal(scene.template, "pie");
  assert.equal(scene.title, "Pie");
  assert.deepEqual(scene.data, readEntry("pie").example.data, "the tool's example, drawn at once");
  assert.ok(scene.animations.length >= 1);
});

test("the scenes after the first stay as they are", () => {
  const project = buildNewProject("short");
  project.scenes.push({id: "scene-2", title: "Second", template: "chapter", data: {title: "Second"}, animations: [], avatar: {shape: "none"}});
  const started = startWithTool(project, readEntry("chalkboard"));
  assert.equal(started.scenes.length, 2);
  assert.deepEqual(started.scenes[1], project.scenes[1]);
});

test("a project made with no presenter opens with no face on its first scene, whatever tool it starts with defect", () => {
  // Defect: every new project's opening card showed the default face, so a video without a presenter needed a trip to the
  // Avatar tab first. Fix: the New project card asks whether the video has a presenter, and with none no scene has a face.
  for (const entry of [null, readEntry("chalkboard"), readEntry("pie")]) {
    const started = startProject(buildNewProject("long"), entry, false);
    assert.deepEqual(started.scenes.map((scene) => scene.avatar.shape), ["none"], entry ? entry.name : "title card");
  }
  assert.equal(startProject(buildNewProject("long"), null, true).scenes[0].avatar.shape, "circle", "with a presenter the face stays");
});
