// A new photo in a tool starts whole: the places the example set on its own photo go or move to a face of the new one, and what the person set stays.
// Run: node --test studio/tests/new_photo.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {movePlacesToNewPhoto} from "../web/src/new_photo.js";
import {buildSceneFromTemplate, changeSceneContent, sayLostActions} from "../web/src/project_model.js";

const FACE = {x: 0.6, y: 0.1, w: 0.1, h: 0.2};
const OTHER_FACE = {x: 0.2, y: 0.15, w: 0.12, h: 0.22};

// Give me the tool as the server's catalogue hands it to the page, as far as a change of the content reads it.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, dataSchema: contract.data_schema, ids: contract.ids, actions: contract.actions, example: contract.example, hint: contract.hint};
}

const move = (name, change, options = {}) => {
  const {dataSchema, example} = readEntry(name);
  const before = structuredClone(example.data);
  const after = structuredClone(example.data);
  change(after);
  return {before, after, moved: movePlacesToNewPhoto({schema: dataSchema, exampleData: example.data, before, after, ...options})};
};

test("the example's lit parts and its text to keep go when a photo of the person's own is chosen", () => {
  assert.deepEqual(move("spotlight_photo", (data) => { data.src = "resource:own.jpg"; }).moved.spots, []);
  const brush = move("brush_photo", (data) => { data.src = "resource:own.jpg"; }).moved;
  assert.deepEqual([brush.spots, brush.keep ?? []], [[], []]);
});

test("the note after a new photo says the example's places went, and says nothing of them when none did defect", () => {
  // The defect: the note said only "Picture chosen" while the lit parts vanished from the picture.
  // The fix: the note names it, and stays quiet for the person's own places, for a photo that stays and for a photo added.
  const say = (name, change) => {
    const {before, moved} = move(name, change);
    const wrap = (data) => ({scenes: [{id: "s", template: name, data, animations: []}]});
    return sayLostActions(wrap(before), wrap(moved), [readEntry(name)]);
  };
  assert.match(say("spotlight_photo", (data) => { data.src = "resource:own.jpg"; }), /^The places marked on the example's photo are gone/);
  assert.match(say("lobby_wall", (data) => { data.frames[0].src = "resource:own.jpg"; }), /^The places marked/);
  assert.equal(say("spotlight_photo", (data) => { data.spots = []; }), "");
  assert.equal(say("role_run", (data) => { data.frames[0].src = "resource:own.jpg"; }), "");
  assert.equal(say("lobby_wall", (data) => { data.frames.pop(); }), "");
});

test("a place the person moved stays, and nothing goes when the photo stays", () => {
  const own = move("spotlight_photo", (data) => { data.src = "resource:own.jpg"; data.spots[0].x = 0.111; }).moved;
  assert.deepEqual(own.spots.map((spot) => spot.x), [0.111]);
  const same = move("spotlight_photo", (data) => { data.spots[0].note = "38"; });
  assert.deepEqual(same.moved, same.after);
});

test("a frame that changes its place in the list keeps the place on its photo defect", () => {
  // Defect: a frame of the lobby wall moved to another place lost its crop, since another photo now stood at its number in the list.
  // Fix: a thing is known by its name, or by all it holds, before it is known by its number.
  const wall = move("lobby_wall", (data) => { data.frames.push(data.frames.shift()); });
  assert.deepEqual(wall.moved, wall.after);
  const swapped = move("lobby_wall", (data) => { data.frames[0].src = "resource:own.jpg"; data.frames.reverse(); }).moved.frames;
  assert.deepEqual(swapped.map((frame) => frame.focus_x), [45, 45, 45, undefined], "only the frame with the new photo starts whole");
});

test("a face the tool needs moves to the largest face found on the new photo, else to the middle of the photo", () => {
  const found = move("set_take", (data) => { data.src = "resource:own.jpg"; }, {findFaces: () => [FACE, OTHER_FACE]}).moved;
  assert.deepEqual(found.face, FACE);
  const none = move("set_take", (data) => { data.src = "resource:own.jpg"; }).moved;
  assert.notDeepEqual(none.face, move("set_take", () => {}).before.face);
});

test("the face follows every new photo, also one that stood on a photo of the person's own defect", () => {
  // Defect: only the example's face moved, so a second photo of the person's own kept the face frame of the first one.
  // Fix: where the face stands belongs to the photo, so it is found again with each one.
  const {dataSchema, example} = readEntry("memorial_fade");
  const before = {...structuredClone(example.data), src: "resource:first.jpg", face: OTHER_FACE};
  const settings = {schema: dataSchema, exampleData: example.data, before, findFaces: () => [FACE]};
  assert.deepEqual(movePlacesToNewPhoto({...settings, after: {...before, src: "resource:second.jpg"}}).face, FACE);
  assert.deepEqual(movePlacesToNewPhoto({...settings, after: {...before, name: "Ann"}}).face, OTHER_FACE, "the same photo keeps it");
});

test("a cut-out made from the old photo goes with it, and stays when the photo stays or the cut-out was changed with it defect", () => {
  // The defect: after a new photo the old photo's cut-out stayed, so another person stood in the picture or nobody came forward.
  // The fix: a picture whose contract says `made_from` goes when the photo it was made from changes; the program then cuts out the new one.
  const {dataSchema, example} = readEntry("depth_photo");
  const before = {...example.data, src: "resource:old.jpg", cutout: {src: "resource:old-cut.png"}};
  const change = (after) => movePlacesToNewPhoto({schema: dataSchema, exampleData: example.data, before, after}).cutout;
  assert.equal(change({...before, src: "resource:own.jpg"}), undefined);
  assert.deepEqual(change({...before, face: FACE}), before.cutout);
  assert.deepEqual(change({...before, src: "resource:own.jpg", cutout: {src: "resource:own-cut.png"}}), {src: "resource:own-cut.png"});
});

test("a tour of faces has one stop for each face found, from left to right, and none keeps the name of the example's person", () => {
  const tour = move("face_tour", (data) => { data.src = "resource:own.jpg"; }, {findFaces: () => [FACE, OTHER_FACE]});
  assert.deepEqual(tour.moved.faces.map(({x, w}) => [x, w]), [[0.2, 0.12], [0.6, 0.1]]);
  assert.deepEqual(tour.moved.faces.map((face) => face.id), tour.before.faces.slice(0, 2).map((face) => face.id), "the actions still name them");
  const exampleNames = tour.before.faces.map((face) => face.name);
  assert.ok(tour.moved.faces.every((face) => face.name !== "" && !exampleNames.includes(face.name)));
});

test("an item with a photo of its own loses the example's point when its photo changes, and the items beside it keep theirs", () => {
  const {before, moved} = move("lobby_wall", (data) => { data.frames[0].src = "resource:own.jpg"; });
  assert.equal(moved.frames[0].focus_x, undefined);
  assert.equal(moved.frames[0].focus_y, undefined);
  assert.deepEqual(moved.frames.slice(1), before.frames.slice(1));
});

test("the scene still has something to show in every animation after a new photo", () => {
  for (const name of ["spotlight_photo", "brush_photo", "face_tour", "screen_recording"]) {
    const entry = readEntry(name);
    const scene = buildSceneFromTemplate(entry, "scene-1", name, [1080, 1920]);
    const own = name === "screen_recording" ? "resource:own.mp4" : "resource:own.jpg";
    const changed = changeSceneContent(entry, scene, {...scene.data, src: own});
    assert.ok(changed.animations.length > 0 && changed.animations.every((animation) => (animation.events || []).length > 0),
              `${name}: ${JSON.stringify(changed.animations.map((animation) => animation.events))}`);
  }
});
