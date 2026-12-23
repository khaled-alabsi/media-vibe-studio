// Words of a thing that an action writes on the picture (`writes: "note"` on the action): the hand-written word beside a mark, the card beside a part of
// a photo. Words and action belong together: neither stands alone without the other.
// Run: node --test studio/tests/written_words.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {findUnderButton, isSmallLine, removeSmallLine, sayPickedName} from "../web/src/field_pick.js";
import {findPlaceKeys, putPlaceOnFace} from "../web/src/photo_place.js";
import {buildSceneFromTemplate, changeSceneContent} from "../web/src/project_model.js";
import {toggleThingAction} from "../web/src/thing_actions.js";
import {followRules} from "../web/src/tool_rules.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, dataSchema: contract.data_schema, ids: contract.ids, actions: contract.actions, example: contract.example};
}

const buildScene = (entry) => buildSceneFromTemplate(entry, "scene-1", "New", [1920, 1080]);
const sayEvents = (scene) => scene.animations.map((animation) => animation.events.map((event) => `${event.action} ${(event.targets || []).join()}`.trim()).join("; "));
const writeNote = (scene, place, note) => ({...scene, data: {...scene.data, spots: scene.data.spots.map((spot, at) => {
  const {note: _, ...others} = spot;
  return at !== place ? spot : note === undefined ? others : {...others, note};
})}});

test("words typed for a part of a photo stand on the picture defect", () => {
  // Defect: words typed for a part of the photo showed nowhere, until an action was switched on in a menu. Fix: the words bring the action that writes them.
  const entry = readEntry("spotlight_photo");
  const scene = buildScene(entry);
  assert.equal(sayEvents(scene).join().includes("label title"), false, "the example's second part has words and no card");
  const typed = followRules(entry, scene, writeNote(scene, 1, "Hamburg, 1940"));
  assert.equal(sayEvents(typed)[2], "focus title; label title");
  const typedOn = followRules(entry, typed, writeNote(typed, 1, "Hamburg, 1941"));
  assert.deepEqual(sayEvents(typedOn), sayEvents(typed), "the next letter brings no second card");
});

test("a part without an action of its own gets its words in the last animation", () => {
  const entry = readEntry("spotlight_photo");
  const scene = buildScene(entry);
  const alone = {...scene, animations: scene.animations.map((animation) => ({...animation, events: animation.events.filter((event) => event.targets?.[0] !== "title")}))};
  const typed = followRules(entry, alone, writeNote(alone, 1, "Rome"));
  assert.match(sayEvents(typed).at(-1), /label title$/);
});

test("a word written beside a mark that has none starts as New defect", () => {
  // Defect: "Write a word beside" for a mark without a word stopped the whole scene. Fix: the mark gets the word "New", to type over.
  const entry = readEntry("brush_photo");
  const scene = writeNote(buildScene(entry), 1, undefined);
  const place = scene.animations.findIndex((animation) => animation.events.some((event) => event.targets?.[0] === "title"));
  const toggled = followRules(entry, scene, toggleThingAction(entry, scene, place, "spots.1", "scribble_note"));
  assert.equal(toggled.data.spots[1].note, "New");
  assert.match(sayEvents(toggled)[place], /scribble_note title/);
});

test("words emptied while typing keep their action, and give no New", () => {
  const entry = readEntry("brush_photo");
  const scene = buildScene(entry);
  const emptied = followRules(entry, scene, writeNote(scene, 0, undefined));
  assert.equal(emptied.data.spots[0].note, undefined);
  assert.deepEqual(sayEvents(emptied), sayEvents(scene));
});

test("the bin of the word leaves the mark, and the bar offers a word again", () => {
  const entry = readEntry("brush_photo");
  const {data} = buildScene(entry);
  assert.equal(isSmallLine(entry.dataSchema, data, "spots.0", "spots.0.note"), true, "the word alone, though the mark is called by it");
  assert.equal(isSmallLine(entry.dataSchema, data, "spots.0", "spots.0"), false, "the ring is the mark itself");
  const scene = buildScene(entry);
  assert.equal(sayPickedName(entry.dataSchema, scene, "spots.0", "spots.0.note"), "age 38");
  assert.equal(sayPickedName(entry.dataSchema, writeNote(scene, 0, undefined), "spots.0", "spots.0"), "Mark 1");
  assert.equal(findUnderButton(entry.dataSchema, removeSmallLine(data, "spots.0.note"), "spots.0").words, "Write a word");
});

test("a mark put on a face rings it defect", () => {
  // Defect: a mark put on a face with "Use this face" stayed a line across the neck. Fix: the face box is ticked, and the line becomes a ring.
  const entry = readEntry("brush_photo");
  const scene = buildScene(entry);
  const itemSchema = entry.dataSchema.properties.spots.items;
  const onFace = putPlaceOnFace(itemSchema, scene.data.spots[1], findPlaceKeys(itemSchema), {x: 0.4, y: 0.2, w: 0.1, h: 0.2});
  assert.equal(onFace.person, true);
  const changed = followRules(entry, scene, {...scene, data: {...scene.data, spots: [scene.data.spots[0], onFace]}});
  assert.match(sayEvents(changed).join(), /circle title/);
  assert.doesNotMatch(sayEvents(changed).join(), /underline title/);
});

test("parts and marks moved in their list play in the new order defect", () => {
  // Defect: "Move earlier" and "Move later" changed the list and nothing in the video. Fix: a part takes all its actions to its new turn.
  const spotlight = readEntry("spotlight_photo");
  const scene = buildScene(spotlight);
  const [face, title] = scene.data.spots;
  assert.deepEqual(sayEvents(changeSceneContent(spotlight, scene, {...scene.data, spots: [title, face]})).slice(1, 3), ["focus title", "focus face; label face"]);
  const brush = readEntry("brush_photo");
  const marked = buildScene(brush);
  const moved = sayEvents(changeSceneContent(brush, marked, {...marked.data, spots: [...marked.data.spots].reverse()}));
  assert.ok(moved.join().indexOf("underline title") < moved.join().indexOf("circle face"), moved.join(" / "));
  assert.doesNotMatch(moved.join(), /circle title/, "the line stays a line");
});

test("a mark drawn on the photo has its ring and no second mark in an animation of its own defect", () => {
  // Defect: a mark that came with its ring got one more animation with a line. Fix: a new thing an action already names gets no other.
  const entry = readEntry("brush_photo");
  const scene = buildScene(entry);
  const ringed = {...scene, animations: scene.animations.map((animation, at) => (at === 1 ? {...animation, events: [...animation.events, {action: "circle", targets: ["mark-1"]}]} : animation))};
  const added = changeSceneContent(entry, ringed, {...scene.data, spots: [...scene.data.spots, {id: "mark-1", x: 0.2, y: 0.5, w: 0.3, h: 0.1}]});
  assert.deepEqual(sayEvents(added), sayEvents(ringed));
});

test("a new part comes before the view of the whole photo that ends the scene defect", () => {
  // Defect: on a photo of one's own the first new part came after "back to the whole photo". Fix: it comes before that closing view.
  const entry = readEntry("spotlight_photo");
  const scene = buildScene(entry);
  const bare = {...scene, data: {...scene.data, spots: []}, animations: scene.animations.filter((animation) => animation.events.every((event) => event.targets.length === 0))};
  const added = changeSceneContent(entry, bare, {...bare.data, spots: [{id: "part-1", x: 0.3, y: 0.3, w: 0.2, h: 0.2}]});
  assert.deepEqual(sayEvents(added), ["light_up", "focus part-1", "wide"]);
});

test("the bin of the written word takes its action along defect", () => {
  // Defect: the bin took the written word and left the action, which stopped the scene (brush) or left a stray line (spotlight). Fix: both go.
  const brush = readEntry("brush_photo");
  const scene = buildScene(brush);
  assert.match(sayEvents(scene).join(), /scribble_note face/);
  const withoutWord = writeNote(scene, 0, undefined).data;
  const binned = changeSceneContent(brush, scene, withoutWord, {isRemoval: true});
  assert.doesNotMatch(sayEvents(binned).join(), /scribble_note face/);
  assert.match(sayEvents(binned).join(), /circle face/, "the ring stays");
  assert.match(sayEvents(changeSceneContent(brush, scene, withoutWord)).join(), /scribble_note face/, "words emptied to type others keep it");
});
