// Features: an animation with no words can be given its own length in seconds, so a scene holds a silent stretch of a chosen length.
// Run: node --test studio/tests/silent_animation.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import {buildTimeline} from "../web/src/timeline_model.js";
import {listUnfinishedScenes} from "../web/src/experience_model.js";

const HERE = path.dirname(fileURLToPath(import.meta.url));

function sceneOf(animationList) {
  return {id: "scene-1", title: "Arcade", template: "text_card", data: {}, animations: animationList};
}

test("a silent animation with its own seconds lasts that long in the timeline and the estimate defect", () => {
  // Defect: an animation with no words always lasted 2 s, so a scene could not hold a 4 s game film between two spoken lines.
  // Fix: an animation with no words and a `seconds` holds that long; with words the voice decides; with neither it stays 2 s.
  const scene = sceneOf([{words: "Press start."}, {words: "", seconds: 4}, {words: ""}]);
  const timeline = buildTimeline({scenes: [scene]}, [null]);
  const secondsList = timeline.sceneList[0].animationList.map((animation) => animation.seconds);
  assert.ok(Math.abs(secondsList[0] - (2 / model.WORDS_PER_SECOND + model.ANIMATION_GAP_SECONDS)) < 1e-9);
  assert.ok(Math.abs(secondsList[1] - (4 + model.ANIMATION_GAP_SECONDS)) < 1e-9, `the own length: ${secondsList[1]}`);
  assert.ok(Math.abs(secondsList[2] - (model.EMPTY_ANIMATION_SECONDS + model.ANIMATION_GAP_SECONDS)) < 1e-9, `the default: ${secondsList[2]}`);
  assert.ok(Math.abs(model.estimateSceneSeconds(scene) - timeline.sceneList[0].seconds) < 1e-9);
});

test("seconds on an animation with words, or with only a mood tag, is read as the voice decides", () => {
  assert.ok(Math.abs(model.estimateAnimationSeconds({words: "one two three", seconds: 9}) - 3 / model.WORDS_PER_SECOND) < 1e-9);
  assert.equal(model.estimateAnimationSeconds({words: "[excited]", seconds: 6}), 6);
});

test("the own length of a silent animation stays between half a second and fifteen seconds", () => {
  assert.equal(model.estimateAnimationSeconds({words: "", seconds: 0.5}), 0.5);
  assert.equal(model.estimateAnimationSeconds({words: "", seconds: 15}), 15);
  assert.equal(model.estimateAnimationSeconds({words: "", seconds: 0.1}), model.MIN_SILENT_SECONDS);
  assert.equal(model.estimateAnimationSeconds({words: "", seconds: 99}), model.MAX_SILENT_SECONDS);
  assert.equal(model.estimateAnimationSeconds({words: "", seconds: "x"}), model.EMPTY_ANIMATION_SECONDS);
});

test("an animation with no words lasts until its actions have ended defect", () => {
  // Defect: each wordless animation held 2 s, so a memorial ended before the name came and a belt before its first item.
  // Fix: the tool's contract says what an action needs (`silent_seconds`), and the animation holds that long, 2 s at least and 15 s at most.
  model.keepToolActions([{name: "belt", actions: {start: {silent_seconds: {rest: 4.6, sum_of: "stations[].seconds"}}, glow: {}}},
                         {name: "ring", actions: {show: {event_fields: {seconds: {default: 0.35}}, silent_seconds: {rest: 0.5, each: 0.35, each_of: "stages"}}}}]);
  const lastingOf = (template, data, event, own = {}) => model.estimateAnimationSeconds({words: "", events: [event], ...own}, {template, data});
  const near = (value, wanted) => assert.ok(Math.abs(value - wanted) < 1e-9, `${value}, wanted ${wanted}`);
  const belt = {stations: [{seconds: 0.6}, {seconds: 1.8}]};
  near(lastingOf("belt", belt, {action: "start"}), 7);
  near(lastingOf("belt", belt, {action: "glow"}), 2);
  near(lastingOf("belt", belt, {action: "start"}, {seconds: 3}), 3);
  near(lastingOf("belt", {stations: [{seconds: 30}]}, {action: "start"}), 15);
  const ring = {stages: Array.from({length: 8}, () => ({}))};
  near(lastingOf("ring", ring, {action: "show"}), 3.65);
  near(lastingOf("ring", ring, {action: "show", targets: ["a"], seconds: 2}), 2.85);
  near(lastingOf("unknown", {}, {action: "show"}), 2);
  model.keepToolActions([]);
});

test("the unfinished list leaves out a silent animation that has its own seconds defect", () => {
  // Defect: check_project's note listed every animation with no words as unfinished, also one given its own length on purpose.
  // Fix: only a wordless animation with no `seconds` of its own is listed and counted.
  const project = {resolution: [1920, 1080], scenes: [sceneOf([{words: "Hello there."}, {words: "", seconds: 4}]),
                                                      sceneOf([{words: "", seconds: 3}, {words: ""}])]};
  const lineList = listUnfinishedScenes(project, []).filter((line) => line.kind === "words");
  assert.equal(lineList.length, 1);
  assert.equal(lineList[0].index, 1);
  assert.match(lineList[0].text, /has 1 of its 2 animations with no words/);
});

test("the page's copy of the silent length limits matches the server", () => {
  const server = readFileSync(path.resolve(HERE, "../server/animation_timing_service.py"), "utf8");
  for (const [name, value] of [["MIN_SILENT_SECONDS", model.MIN_SILENT_SECONDS], ["MAX_SILENT_SECONDS", model.MAX_SILENT_SECONDS]]) {
    assert.equal(Number(server.match(new RegExp(`${name} = ([0-9.]+)`))[1]), value, name);
  }
});
