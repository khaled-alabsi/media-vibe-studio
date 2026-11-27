// Features: the timeline's two strips. The play strip (a time ruler with the play line and its grab head) needs to know which animation a second of
// the video falls on and where its marks stand; the scene strip needs to know where a dragged scene lands and where its landing line stands.
// Run: node --test studio/tests/timeline_two_strips.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {buildTimeline, findDropLineFraction, findDropTarget, findPlaceAtSecond, listRulerMarks, sayClock} from "../web/src/timeline_model.js";

const sceneOf = (name, wordsList) => ({id: `s-${name}`, template: "pie", title: name, animations: wordsList.map((words) => ({words}))});

// Two scenes: the first has two animations, the second one.
const makeTimeline = () => buildTimeline({scenes: [sceneOf("one", ["a b c", "d e f g h i j k l"]), sceneOf("two", ["m n o p q r s"])]}, [null, null]);

test("a second of the video falls on the animation that plays then, and the ends fall on the first and the last animation (defect)", () => {
  // Defect: the play line could not be dragged; nothing turned a place on the line into an animation to jump to, so the line only moved when a
  // animation was clicked. Fix: findPlaceAtSecond gives the scene and the animation under the line.
  const timeline = makeTimeline();
  const [one, two] = timeline.sceneList;
  assert.deepEqual(findPlaceAtSecond(timeline, 0), {sceneIndex: 0, animationIndex: 0});
  assert.deepEqual(findPlaceAtSecond(timeline, one.animationList[0].seconds - 0.01), {sceneIndex: 0, animationIndex: 0});
  assert.deepEqual(findPlaceAtSecond(timeline, one.animationList[0].seconds + 0.01), {sceneIndex: 0, animationIndex: 1});
  assert.deepEqual(findPlaceAtSecond(timeline, two.start + 0.01), {sceneIndex: 1, animationIndex: 0});
  assert.deepEqual(findPlaceAtSecond(timeline, timeline.total), {sceneIndex: 1, animationIndex: 0}, "the very end is the last animation");
  assert.deepEqual(findPlaceAtSecond(timeline, timeline.total + 50), {sceneIndex: 1, animationIndex: 0});
  assert.deepEqual(findPlaceAtSecond(timeline, -5), {sceneIndex: 0, animationIndex: 0});
});

test("the ruler's marks are far enough apart to read and start at 0:00 (defect)", () => {
  // Defect: the timeline had no time ruler, so the play line had no strip of its own to be dragged on. Fix: a ruler with a clock mark every
  // few seconds, at least 44 pixels apart.
  const markList = listRulerMarks(95, 18);
  assert.equal(markList[0].label, "0:00");
  const step = markList[1].second - markList[0].second;
  assert.ok(step * 18 >= 44, `marks ${step} s apart are ${step * 18} px apart`);
  assert.ok(markList.every((mark) => mark.second < 95), "no mark at or past the end");
  assert.ok(markList.every((mark, at) => at === 0 || mark.second - markList[at - 1].second === step), "the marks are evenly spaced");
  assert.equal(listRulerMarks(95, 100)[1].second, 1, "a wide ruler marks every second");
  assert.equal(sayClock(75.9), "1:15");
});

test("a dragged scene lands before or after the scene the pointer is over, counted without its old place (defect)", () => {
  // Defect: the line that showed where a dragged scene would land was a shadow on the scene box, hidden behind the animations, and it showed a
  // landing next to the scene's own place that moved nothing. Fix: one function gives the landing place; the line is drawn only when it differs
  // from the old place.
  assert.equal(findDropTarget(0, {index: 2, isAfter: true}), 2, "the first scene after the third goes to the end of three");
  assert.equal(findDropTarget(0, {index: 2, isAfter: false}), 1);
  assert.equal(findDropTarget(2, {index: 0, isAfter: false}), 0);
  assert.equal(findDropTarget(2, {index: 0, isAfter: true}), 1);
  assert.equal(findDropTarget(1, {index: 1, isAfter: true}), 1, "next to its own place it stays");
  assert.equal(findDropTarget(1, {index: 0, isAfter: true}), 1, "the right half of the scene before it stays too");
  assert.equal(findDropTarget(1, {index: 2, isAfter: false}), 1, "the left half of the scene after it stays too");
});

test("the landing line stands on the edge of the scene the pointer is over (defect)", () => {
  // Defect: see the test above. Fix: the line's place along the strip comes from the scene's start and length.
  const timeline = makeTimeline();
  const [one, two] = timeline.sceneList;
  assert.equal(findDropLineFraction(timeline, {index: 0, isAfter: false}), 0);
  assert.ok(Math.abs(findDropLineFraction(timeline, {index: 0, isAfter: true}) - one.seconds / timeline.total) < 1e-9);
  assert.ok(Math.abs(findDropLineFraction(timeline, {index: 1, isAfter: false}) - two.start / timeline.total) < 1e-9);
  assert.ok(Math.abs(findDropLineFraction(timeline, {index: 1, isAfter: true}) - 1) < 1e-9);
});
