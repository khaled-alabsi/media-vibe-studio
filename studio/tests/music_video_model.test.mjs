// What the music video place does to its data, with no page: how a time reads, which file a choice stands at, the loudness drawn for a song,
// the sentences about its beats and drops, and each change of the scenes' spec the editor makes.
// Run: node --test studio/tests/music_video_model.test.mjs
import {describe, test} from "node:test";
import assert from "node:assert/strict";
import {
  addDrop, addScene, buildFileAddress, buildLoudnessPath, calculateSceneEnds, changeDrop, changeFace, changeScene, chooseName, countFrames,
  describeBeats, describeDrop, findJobPercent, findNearestBeat, findNextFreeStart, findSharePercent, listBeatsOfSong, listRepeatedKinds, makeSentence,
  readStillSecond, removeDrop, removeScene, sayClock, sayDuration, sayFile, sayRenderTime, shrinkLoudness,
} from "../web/src/music_video_model.js";

const SPEC = {
  duration: 12, fps: 25,
  faces: [{video: "/work/singing-1.mp4", tint: "#ff2d95"}],
  scenes: [{kind: "show", start: 0, face: 0}, {kind: "space", start: 4, face: 0}],
  drops: [{at: 4, effect: "lightning"}, {at: 8, effect: "fire", seconds: 3}],
};

describe("the words for a time", () => {
  test("a second of a song reads like a player shows it", () => {
    assert.equal(sayClock(0), "0:00");
    assert.equal(sayClock(4.5), "0:04.5");
    assert.equal(sayClock(192.3), "3:12.3");
    assert.equal(sayClock(60), "1:00");
  });

  test("a time of work reads in seconds, minutes, then hours and minutes", () => {
    assert.equal(sayDuration(45), "45 s");
    assert.equal(sayDuration(180), "3 min");
    assert.equal(sayDuration(192), "3 min 12 s");
    assert.equal(sayDuration(3900), "1 h 5 min");
  });

  test("a line the program printed becomes a sentence with a capital letter and a full stop", () => {
    assert.equal(makeSentence("a spec of 2 scenes"), "A spec of 2 scenes.");
    assert.equal(makeSentence("  Done. "), "Done.");
    assert.equal(makeSentence(""), "");
  });

  test("the time a render takes is said from its frames at the measured 0.12 to 0.2 seconds a frame", () => {
    assert.equal(sayRenderTime(300), "The clip has 300 frames. A frame takes 0.12 to 0.2 seconds to draw, so the drawing takes about 36 s to 1 min.");
  });
});

describe("choosing a file", () => {
  const fileList = [{name: "a.wav", kind: "song"}, {name: "b.wav", kind: "song"}, {name: "beats-1.json", kind: "beats", uses: {song: "a.wav"}},
                    {name: "beats-2.json", kind: "beats", uses: {song: "b.wav"}}];

  test("the picked file stays while the music video has it, otherwise the newest of its kind is chosen", () => {
    assert.equal(chooseName(fileList, ["song"], "a.wav"), "a.wav");
    assert.equal(chooseName(fileList, ["song"], "gone.wav"), "b.wav");
    assert.equal(chooseName(fileList, ["picture"], "a.wav"), "");
  });

  test("the beats of a song are only the beats files made from that song", () => {
    assert.deepEqual(listBeatsOfSong(fileList, "a.wav").map((entry) => entry.name), ["beats-1.json"]);
  });

  test("a file is said with the song or picture it was made from", () => {
    assert.equal(sayFile({name: "mask-1.png", uses: {picture: "her.png"}}), "mask-1.png (from her.png)");
    assert.equal(sayFile({name: "her.png"}), "her.png");
  });
});

describe("the song drawn along its time", () => {
  test("a long loudness list shrinks to the bucket count and keeps its loudest moment", () => {
    const loudness = Array.from({length: 1800}, (_, step) => (step === 901 ? 1 : 0.1));
    const shrunk = shrinkLoudness(loudness);
    assert.equal(shrunk.length, 600);
    assert.equal(Math.max(...shrunk), 1);
  });

  test("the outline starts and ends at the bottom and its loudest moment is at the top", () => {
    const path = buildLoudnessPath([0, 1, 0], 1000, 100);
    assert.equal(path, "M0,100 L0.0,100.0 L500.0,0.0 L1000.0,100.0 L1000,100 Z");
    assert.equal(buildLoudnessPath([], 1000, 100), "");
  });

  test("a second maps to a share of the song, kept inside the song", () => {
    assert.equal(findSharePercent(3, 12), 25);
    assert.equal(findSharePercent(-1, 12), 0);
    assert.equal(findSharePercent(20, 12), 100);
  });

  test("the sentences say the beats and each drop", () => {
    assert.equal(describeBeats({seconds: 12, tempo: 120, beats: new Array(24), strong_beats: new Array(6)}),
                 "The song lasts 0:12 and has 24 beats at 120 beats a minute, 6 of them strong.");
    assert.equal(describeDrop({at: 8, effect: "fire", seconds: 3}, {fire: "A fire burns."}), "At 0:08: fire, burning for 3 s. A fire burns.");
  });

  test("the nearest beat is found, and the second itself when the song has none", () => {
    assert.equal(findNearestBeat(5.2, [0, 2, 4, 6]), 6);
    assert.equal(findNearestBeat(5.2, []), 5.2);
  });
});

describe("changing the scenes", () => {
  test("each scene ends where the next starts and the last one at the clip's end", () => {
    assert.deepEqual(calculateSceneEnds(SPEC).map((scene) => scene.end), [4, 12]);
  });

  test("a change returns a new spec and leaves the first as it was", () => {
    const before = JSON.stringify(SPEC);
    const changed = changeScene(SPEC, 1, {kind: "show", start: 6});
    assert.equal(JSON.stringify(SPEC), before);
    assert.deepEqual(changed.scenes[1], {kind: "show", start: 6, face: 0});
  });

  test("scenes stay in time order after a start moves", () => {
    const changed = changeScene(SPEC, 0, {start: 6});
    assert.deepEqual(changed.scenes.map((scene) => scene.kind), ["space", "show"]);
  });

  test("a scene whose glass is emptied has none of its own", () => {
    const changed = changeScene(changeScene(SPEC, 0, {bottle: "flask"}), 0, {bottle: ""});
    assert.equal("bottle" in changed.scenes[0], false);
  });

  test("a new scene starts on the first singer clip and a spec keeps its last scene", () => {
    assert.deepEqual(addScene(SPEC, "crack", 8).scenes[2], {kind: "crack", start: 8, face: 0});
    const single = {...SPEC, scenes: [SPEC.scenes[0]]};
    assert.equal(removeScene(single, 0), single);
    assert.equal(removeScene(SPEC, 0).scenes.length, 1);
  });

  test("the next free start is the first strong beat after the last scene", () => {
    assert.equal(findNextFreeStart(SPEC, [0, 2, 4, 6, 8]), 6);
    assert.equal(findNextFreeStart(SPEC, [0, 2, 4]), null);
  });

  test("only a fire keeps its seconds and drops stay in time order", () => {
    const changed = changeDrop(SPEC, 1, {effect: "crack"});
    assert.equal("seconds" in changed.drops[1], false);
    assert.deepEqual(changeDrop(SPEC, 1, {at: 1}).drops.map((drop) => drop.effect), ["fire", "lightning"]);
    assert.equal(addDrop(SPEC, "crack", 6).drops.length, 3);
    assert.equal(removeDrop(SPEC, 0).drops.length, 1);
  });

  test("a singer clip's glass colour changes without touching the scenes", () => {
    const changed = changeFace(SPEC, 0, {tint: "#00e5ff"});
    assert.equal(changed.faces[0].tint, "#00e5ff");
    assert.equal(changed.scenes, SPEC.scenes);
  });

  test("a scene idea used twice is named, and the old name ghost counts as space", () => {
    assert.deepEqual(listRepeatedKinds({scenes: [{kind: "show"}, {kind: "show"}, {kind: "space"}, {kind: "ghost"}]}), ["show", "space"]);
    assert.deepEqual(listRepeatedKinds(SPEC), []);
  });
});

describe("what a clip and a job give the page", () => {
  test("the frames of a clip are its length times its frames a second", () => {
    assert.equal(countFrames(SPEC), 300);
  });

  test("a picture of a clip says which second it was drawn at in its name", () => {
    assert.equal(readStillSecond("clip-1-t0012.png"), 12);
    assert.equal(readStillSecond("other.png"), 0);
  });

  test("a job's bar counts its steps, or the time it was expected to take but never reaches the end before it ends", () => {
    assert.equal(findJobPercent({done: 2, total: 5}), 40);
    assert.equal(findJobPercent({expectedSeconds: 100, elapsedSeconds: 50}), 50);
    assert.equal(findJobPercent({expectedSeconds: 100, elapsedSeconds: 400}), 95);
    assert.equal(findJobPercent({}), null);
  });

  test("a file's address writes each part of its name for an address", () => {
    assert.equal(buildFileAddress("my video", "plan-1/clip spec.json"), "api/music-videos/my%20video/files/plan-1/clip%20spec.json");
  });
});
