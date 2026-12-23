// A new photo in a tool starts whole: the places the example set on its own photo go or move to a face of the new one, and what the person set stays.
// Run: node --test studio/tests/new_photo.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addBeside, sayDrop, sayTyped} from "../web/src/field_pick.js";
import {buildListItem} from "../web/src/new_item.js";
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

test("the names a person typed go to the faces of the next photo, from left to right defect", () => {
  // Defect: a second photo of one's own kept the face places of the first, so a card named a lamp. Fix: the cards go to the new photo's faces with their names.
  const own = [{id: "b", name: "Ben", role: "drums", x: 0.7, y: 0.1, w: 0.1, h: 0.2}, {id: "a", name: "Ada", x: 0.1, y: 0.1, w: 0.1, h: 0.2}, {id: "c", name: "Cem", x: 0.8, y: 0.5, w: 0.1, h: 0.2}];
  const change = (faceList) => movePlacesToNewPhoto({schema: readEntry("face_tour").dataSchema, exampleData: readEntry("face_tour").example.data,
                                                     before: {src: "resource:one.jpg", faces: own}, after: {src: "resource:two.jpg", faces: own}, findFaces: () => faceList}).faces;
  const sorted = [FACE, OTHER_FACE].sort((one, other) => one.x - other.x);
  assert.deepEqual(change([FACE, OTHER_FACE]).map(({name, role, x}) => [name, role, x]), [["Ben", "drums", sorted[1].x], ["Ada", undefined, sorted[0].x]], "a third name has no face");
  assert.deepEqual(change([]), own, "with no face found the cards stay for the person to pull");
});

test("a new card stands on the next face without one, and is called New defect", () => {
  // Defect: "+ Add" wrote a name of the example and framed no face. Fix: the card takes the next face found that has none.
  const {dataSchema, example} = readEntry("face_tour");
  const listSchema = dataSchema.properties.faces;
  const own = [{id: "a", name: "Ada", x: FACE.x, y: FACE.y, w: FACE.w, h: FACE.h}];
  const data = {src: "resource:own.jpg", faces: own};
  const made = buildListItem({listSchema, itemList: own, exampleList: example.data.faces, idWord: "face", record: data, dataSchema, data, faceList: [FACE, OTHER_FACE]});
  assert.deepEqual([made.name, made.x, made.w], ["New", OTHER_FACE.x, OTHER_FACE.w]);
  const beside = addBeside(data, "faces.0", "name", dataSchema, [FACE, OTHER_FACE]);
  assert.deepEqual([beside.data.faces[1].x, beside.data.faces[1].name], [OTHER_FACE.x, "New"]);
});

test("the note of a new photo speaks of the old photo, and says which cards moved defect", () => {
  // Defect: the note spoke of "the example's photo" after a photo of one's own was changed. Fix: it names the old photo, or the cards that went to the new faces.
  const project = (scene) => ({scenes: [scene]});
  const change = (name, before, after) => sayLostActions(project({id: "s", template: name, data: before, animations: []}), project({id: "s", template: name, data: after, animations: []}), [readEntry(name)]);
  const spots = [{id: "a", x: 0.1, y: 0.1, w: 0.1, h: 0.1}];
  assert.match(change("spotlight_photo", {src: "resource:one.jpg", spots}, {src: "resource:two.jpg", spots: []}), /places marked on the old photo are gone/);
  const [ada, ben] = [{id: "a", name: "Ada", x: 0.1, y: 0.1, w: 0.1, h: 0.1}, {id: "b", name: "Ben", x: 0.3, y: 0.1, w: 0.1, h: 0.1}];
  assert.match(change("face_tour", {src: "resource:one.jpg", faces: [ada, ben]}, {src: "resource:two.jpg", faces: [{...ada, x: 0.5}]}), /The cards went to the faces of the new photo; no face was found for Ben/);
});

test("the note of a new photo says that the frame round the face moved, not that it is gone defect", () => {
  // Defect: the face frame went to the face of the new photo while the note said "The places marked on the example's photo are gone".
  // Fix: a face frame that is still there is said to have moved; places that went are still said to be gone.
  const say = (name, options) => {
    const {before, moved} = move(name, (data) => { data.src = "resource:own.jpg"; }, options);
    const wrap = (data) => ({scenes: [{id: "s", template: name, data, animations: []}]});
    return sayLostActions(wrap(before), wrap(moved), [readEntry(name)]);
  };
  for (const name of ["depth_photo", "memorial_fade", "set_take"]) {
    assert.equal(say(name, {findFaces: () => [FACE]}), "The frame round the face moved to the new photo", name);
  }
  assert.match(say("spotlight_photo", {findFaces: () => [FACE]}), /^The places marked on the example's photo are gone/);
});

test("a quote's card has no face frame on a photo where no face was found, and one on every face found defect", () => {
  // Defect: on a photo without a face the frame stood in the photo's middle, so a long quotation had no room under it and stopped the scene.
  // Fix: the frame may be left out; it goes with such a photo, comes with a photo that has a face, and the note says which.
  const {dataSchema, example} = readEntry("transcript_quote");
  const change = (before, faceList) => {
    const after = {...before, src: "resource:own.jpg"};
    const moved = movePlacesToNewPhoto({schema: dataSchema, exampleData: example.data, before, after, findFaces: () => faceList});
    const wrap = (data) => ({scenes: [{id: "s", template: "transcript_quote", data, animations: []}]});
    return {face: moved.face, note: sayLostActions(wrap(before), wrap(moved), [readEntry("transcript_quote")])};
  };
  assert.deepEqual(change(example.data, []), {face: undefined, note: "No face was found on the new photo, so no room is kept clear for one"});
  assert.deepEqual(change(example.data, [FACE]), {face: FACE, note: "The frame round the face moved to the new photo"});
  const {face, ...without} = example.data;
  assert.deepEqual(change(without, [FACE]).face, FACE, "a photo with a face brings the frame back");
  assert.equal(change(without, []).face, undefined);
});

test("a photo pulled on the picture is named by its box, never by its file defect", () => {
  // Defect: the note after a pull said "Moved sample:example-photo.jpg". Fix: a picture is named by the title of its box.
  const {dataSchema, example} = readEntry("depth_photo");
  assert.equal(sayDrop(dataSchema, example.data, {...example.data, face: FACE}, "src"), "Moved the photo");
});

test("words typed under a phone's picture are named by their box, not by the old words defect", () => {
  // Defect: the note read "Words of I never wanted to be famous. I wanted to be great. changed". Fix: a box that stands alone is named by its title.
  const {dataSchema} = readEntry("transcript_quote");
  assert.equal(sayTyped(dataSchema, {field: "words", textField: "words"}, "I never wanted to be famous.", false), "The person's words changed");
  assert.equal(sayTyped(readEntry("face_tour").dataSchema, {field: "faces.0", textField: "faces.0.name"}, "Ada", false), "Words of Ada changed");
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
