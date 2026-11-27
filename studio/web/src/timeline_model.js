// The timeline's numbers: every scene of the project laid end to end, each with its beats, all in seconds. A scene the live
// view has built uses d2v's beat timing; one not built yet uses the page's own estimate of the voice's pace.
import {BEAT_GAP_SECONDS, EMPTY_BEAT_SECONDS, estimateBeatSeconds} from "./project_model.js";

// What a dragged scene card or timeline title carries. It is no "text/plain" on purpose: a drop of plain text on a box
// would write the scene's number into the box.
export const SCENE_DRAG_TYPE = "application/x-mvs-scene";

// Give me one scene's beats as [{index, start, seconds}], each beat's seconds including the pause after it.
export function listSceneBeats(scene, timing) {
  if (scene.beats.length === 0) {
    return [{index: 0, start: 0, seconds: EMPTY_BEAT_SECONDS}];
  }
  const beatList = [];
  let start = 0;
  scene.beats.forEach((beat, index) => {
    const timed = timing && timing.beats[index];
    const length = timed ? timed.end - timed.start : estimateBeatSeconds(beat);
    beatList.push({index, start, seconds: length + BEAT_GAP_SECONDS});
    start += length + BEAT_GAP_SECONDS;
  });
  return beatList;
}

// Give me the whole timeline: {total, sceneList: [{index, start, seconds, beatList}]}. `timingList` holds each scene's d2v timing or null.
export function buildTimeline(project, timingList) {
  let start = 0;
  const sceneList = project.scenes.map((scene, index) => {
    const beatList = listSceneBeats(scene, timingList[index]);
    const seconds = beatList.reduce((sum, beat) => sum + beat.seconds, 0);
    const placed = {index, start, seconds, beatList};
    start += seconds;
    return placed;
  });
  return {total: start, sceneList};
}

// Give me the "0:07 / 0:21" a transport shows.
export function sayPlayTime(second, total) {
  const say = (seconds) => `${Math.floor(Math.max(0, seconds) / 60)}:${String(Math.floor(Math.max(0, seconds) % 60)).padStart(2, "0")}`;
  return `${say(second)} / ${say(total)}`;
}

// Give me the beat after (+1) or before (-1) a place in the whole timeline, as {sceneIndex, beatIndex}, or null past either end.
export function stepBeat(timeline, sceneIndex, beatIndex, direction) {
  const flatList = timeline.sceneList.flatMap((scene) => scene.beatList.map((beat) => ({sceneIndex: scene.index, beatIndex: beat.index})));
  const at = flatList.findIndex((place) => place.sceneIndex === sceneIndex && place.beatIndex === beatIndex);
  return flatList[at + direction] || null;
}
