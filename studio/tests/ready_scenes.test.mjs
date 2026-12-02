// Features: a ready-made scene is added right after the chosen scene with the pictures and recordings it keeps; a file the
// project holds already is not listed twice.
// Run: node --test studio/tests/ready_scenes.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {addReadyScene} from "../web/src/project_model.js";

const scene = (id) => ({id, title: id, template: "versus", avatar: {shape: "circle", corner: "top-right", size: "small"}});
const made = {...scene("scene-9"), pictures: ["recording-a.mp4"]};
const pictures = [{file: "recording-a.mp4", prompt: "board"}];

test("the scene comes in after the chosen one, and its recordings are listed in the project", () => {
  const project = {scenes: [scene("scene-1"), scene("scene-2")], pictures: []};
  const added = addReadyScene(project, made, pictures, 0);
  assert.deepEqual(added.project.scenes.map((item) => item.id), ["scene-1", "scene-9", "scene-2"]);
  assert.equal(added.index, 1);
  assert.deepEqual(added.project.pictures, pictures);
});

test("a recording the project holds already is not listed twice, and a project with no list gets one", () => {
  const holding = {scenes: [scene("scene-1")], pictures: pictures};
  assert.equal(addReadyScene(holding, made, pictures, 0).project.pictures.length, 1);
  assert.equal(addReadyScene({scenes: [scene("scene-1")]}, made, pictures, 0).project.pictures.length, 1);
});
