// The timeline's numbers: every scene of the project laid end to end, each with its animations, all in seconds. A scene the live
// view has built uses d2v's animation timing; one not built yet uses the page's own estimate of the voice's pace.
import {ANIMATION_GAP_SECONDS, EMPTY_ANIMATION_SECONDS, estimateAnimationSeconds} from "./project_model.js";

// What a dragged scene card or timeline title carries. It is no "text/plain" on purpose: a drop of plain text on a box
// would write the scene's number into the box.
export const SCENE_DRAG_TYPE = "application/x-mvs-scene";

// Give me one scene's animations as [{index, start, seconds}], each animation's seconds including the pause after it.
export function listSceneAnimations(scene, timing) {
  if (scene.animations.length === 0) {
    return [{index: 0, start: 0, seconds: EMPTY_ANIMATION_SECONDS}];
  }
  const animationList = [];
  let start = 0;
  scene.animations.forEach((animation, index) => {
    const timed = timing && timing.animations[index];
    const length = timed ? timed.end - timed.start : estimateAnimationSeconds(animation, scene);
    animationList.push({index, start, seconds: length + ANIMATION_GAP_SECONDS});
    start += length + ANIMATION_GAP_SECONDS;
  });
  return animationList;
}

// Give me the whole timeline: {total, sceneList: [{index, start, seconds, animationList}]}. `timingList` holds each scene's d2v timing or null.
export function buildTimeline(project, timingList) {
  let start = 0;
  const sceneList = project.scenes.map((scene, index) => {
    const animationList = listSceneAnimations(scene, timingList[index]);
    const seconds = animationList.reduce((sum, animation) => sum + animation.seconds, 0);
    const placed = {index, start, seconds, animationList};
    start += seconds;
    return placed;
  });
  return {total: start, sceneList};
}

// Give me one second as the "0:07" a clock shows.
export function sayClock(second) {
  return `${Math.floor(Math.max(0, second) / 60)}:${String(Math.floor(Math.max(0, second) % 60)).padStart(2, "0")}`;
}

// Give me the "0:07 / 0:21" a transport shows.
export function sayPlayTime(second, total) {
  return `${sayClock(second)} / ${sayClock(total)}`;
}

const RULER_STEP_LIST = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800, 3600];   // seconds between two marks of the time ruler
const RULER_MARK_MIN_PIXELS = 44;                                                  // two marks are at least this far apart, so their clock texts do not touch

// Give me the time ruler's marks as [{second, label}]: one mark every few seconds, the step chosen so that two marks are at least
// 44 pixels apart when each second takes `pixelsPerSecond`.
export function listRulerMarks(total, pixelsPerSecond) {
  const step = RULER_STEP_LIST.find((one) => one * pixelsPerSecond >= RULER_MARK_MIN_PIXELS) || RULER_STEP_LIST[RULER_STEP_LIST.length - 1];
  const markList = [];
  for (let second = 0; second < total; second += step) {
    markList.push({second, label: sayClock(second)});
  }
  return markList;
}

// Give me the place a second of the whole video falls on, as {sceneIndex, animationIndex}: the animation that is playing at that second. A
// second before the start is the first animation and one past the end is the last animation.
export function findPlaceAtSecond(timeline, second) {
  const lastScene = timeline.sceneList[timeline.sceneList.length - 1];
  const scene = timeline.sceneList.find((one) => second < one.start + one.seconds) || lastScene;
  const secondInScene = second - scene.start;
  const animation = scene.animationList.find((one) => secondInScene < one.start + one.seconds) || scene.animationList[scene.animationList.length - 1];
  return {sceneIndex: scene.index, animationIndex: animation.index};
}

// Give me the place a dragged scene lands at, as the index it ends up with: `dropAt` is {index, isAfter}, the scene the pointer is
// over and whether it is in that scene's right half. A drop next to its own place gives `dragFrom` back.
export function findDropTarget(dragFrom, dropAt) {
  const slot = dropAt.index + (dropAt.isAfter ? 1 : 0);   // the gap it lands in, counted before it leaves its old place
  return slot > dragFrom ? slot - 1 : slot;
}

// Give me how far along the scene strip (0 to 1) the line that shows where a dragged scene would land stands: at the left edge of the scene
// the pointer is over, or at its right edge when the pointer is in its right half (`isAfter`).
export function findDropLineFraction(timeline, dropAt) {
  const scene = timeline.sceneList[dropAt.index];
  return (scene.start + (dropAt.isAfter ? scene.seconds : 0)) / timeline.total;
}

// Give me the animation after (+1) or before (-1) a place in the whole timeline, as {sceneIndex, animationIndex}, or null past either end.
export function stepAnimation(timeline, sceneIndex, animationIndex, direction) {
  const flatList = timeline.sceneList.flatMap((scene) => scene.animationList.map((animation) => ({sceneIndex: scene.index, animationIndex: animation.index})));
  const at = flatList.findIndex((place) => place.sceneIndex === sceneIndex && place.animationIndex === animationIndex);
  return flatList[at + direction] || null;
}
