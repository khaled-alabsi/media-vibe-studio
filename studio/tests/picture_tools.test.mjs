// The Picture part's three buttons on a kept picture: the scene a picture becomes as a drawing, and the places kept as marks of
// the scene's picture. Run: node --test studio/tests/picture_tools.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import {addDrawingScene, addPictureMark, listPictureMarks, makeMarkId, MAX_PICTURE_MARKS, removePictureMark, sayPointsOnStage} from "../web/src/picture_tools.js";

const DRAWING_ENTRY = {name: "svg_drawing", dataSchema: {type: "object"}, example: {data: {src: "object:t-rex", parts: [{id: "tail", name: "tail"}]},
                                                                                 events: [{animation: 1, action: "build"}, {animation: 2, action: "move", targets: ["tail"]}]}};
const PROJECT = {folder: "heart", resolution: [1080, 1920], pictures: [{file: "picture-1111111111111111.png", prompt: "engines.png"}],
                 scenes: [{id: "s1", title: "One", template: "text_card", data: {}, animations: [{words: "", mood: "calm", events: []}]},
                          {id: "s2", title: "Two", template: "text_card", data: {}, animations: [{words: "", mood: "calm", events: []}]}]};

test("a picture becomes a drawing scene right after the chosen scene, drawn from that picture alone", () => {
  const {project, index} = addDrawingScene(PROJECT, DRAWING_ENTRY, 0, "picture-1111111111111111.png");

  assert.equal(index, 1);
  assert.deepEqual(project.scenes.map((scene) => scene.id).slice(0, 1), ["s1"]);
  assert.equal(project.scenes[2].id, "s2", "the scene after it stays after it");
  const scene = project.scenes[1];
  assert.equal(scene.template, "svg_drawing");
  assert.deepEqual(scene.data, {src: "resource:picture-1111111111111111.png"}, "no part of the example is kept: the drawing names its own parts");
  assert.deepEqual(scene.animations.map((animation) => animation.events), [[{action: "build"}]], "the drawing is built part by part");
});

test("a place is kept as a mark of the scene's picture, with an id the contract accepts", () => {
  const scene = addPictureMark(PROJECT.scenes[0], "picture-1111111111111111.png", {find: "the left engine", shape: "circle", label: ""});
  const second = addPictureMark(scene, "picture-1111111111111111.png", {find: "the left engine", shape: "arrow", label: "Engine"});

  assert.equal(scene.picture.file, "picture-1111111111111111.png");
  assert.deepEqual(listPictureMarks(second).map((mark) => mark.id), ["the-left-engine", "the-left-engine-2"]);
  assert.ok(listPictureMarks(second).every((mark) => /^[a-z0-9_-]{1,24}$/.test(mark.id)));
  assert.deepEqual(listPictureMarks(second)[1], {id: "the-left-engine-2", find: "the left engine", shape: "arrow", label: "Engine"});
});

test("a mark's id is cut to 24 characters, and a place with no letters in its words still gets one", () => {
  assert.equal(makeMarkId([], "the engine on the far left side of the wing").length <= 24, true);
  assert.equal(makeMarkId([], "???"), "mark");
});

test("a scene keeps four marks at most, and marks of another picture are replaced when a place of a new picture is kept", () => {
  let scene = PROJECT.scenes[0];
  for (let number = 1; number <= MAX_PICTURE_MARKS + 2; number += 1) {
    scene = addPictureMark(scene, "picture-1111111111111111.png", {find: `engine ${number}`, shape: "circle", label: ""});
  }
  assert.equal(listPictureMarks(scene).length, MAX_PICTURE_MARKS);

  const other = addPictureMark(scene, "picture-2222222222222222.png", {find: "the tail", shape: "circle", label: ""});
  assert.deepEqual(listPictureMarks(other).map((mark) => mark.find), ["the tail"]);
  assert.equal(other.picture.file, "picture-2222222222222222.png");
});

test("a mark is removed by its id, and a scene with no marks left holds no picture", () => {
  const scene = addPictureMark(PROJECT.scenes[0], "picture-1111111111111111.png", {find: "the tail", shape: "circle", label: ""});

  const emptied = removePictureMark(scene, "the-tail");

  assert.equal("picture" in emptied, false);
  assert.deepEqual(listPictureMarks(emptied), []);
});

test("the cut-out and the points are asked of the studio's make route with the picture's file, the cut-out with its title", async () => {
  const sent = [];
  globalThis.fetch = async (url, options) => {
    sent.push({url, body: JSON.parse(options.body)});
    return {ok: true, status: 200, json: async () => ({})};
  };
  const api = await import("../web/src/api_client.js");

  await api.cutOutPicture("heart", "picture-1111111111111111.png", "cargo-plane.png");
  await api.findPicturePoints("heart", "picture-1111111111111111.png", "each engine");

  assert.deepEqual(sent, [{url: "api/make/cut-out", body: {folder: "heart", file: "picture-1111111111111111.png", title: "cargo-plane.png"}},
                          {url: "api/make/points", body: {folder: "heart", file: "picture-1111111111111111.png", words: "each engine"}}]);
});

test("the stage line says how many places were found for the words", () => {
  assert.equal(sayPointsOnStage("each engine", 1), "1 place found for \"each engine\".");
  assert.equal(sayPointsOnStage("each engine", 3), "3 places found for \"each engine\".");
});
