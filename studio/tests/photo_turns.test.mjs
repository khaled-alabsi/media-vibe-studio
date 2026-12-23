// The tools that show one photo after another: a photo moved in the list has its turn at its new place with all that belongs to it, and a photo is
// called by its year and place or by its number, never by the name the program gave it.
// Run: node --test studio/tests/photo_turns.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {addUnder, findUnderButton, isNamedByItsWords, sayItemName, sayPullHint} from "../web/src/field_pick.js";
import {buildEmptyValue} from "../web/src/new_item.js";
import {findPlacePhoto, isWaitingForPhoto} from "../web/src/photo_place.js";
import {buildSceneFromTemplate, changeSceneContent, collectTargetChoices, sayLostActions} from "../web/src/project_model.js";
import {readHintOf} from "../web/src/schema_rules.js";
import {findMovedTurn, moveThingAction, toggleThingAction} from "../web/src/thing_actions.js";

function readEntry(name) {
  const contract = JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
  return {name, dataSchema: contract.data_schema, ids: contract.ids, actions: contract.actions, example: contract.example};
}

const buildScene = (entry, change = {}) => ({...buildSceneFromTemplate(entry, "scene-1", "New", [1920, 1080]), ...change});
const sayEvents = (scene) => scene.animations.map((animation) => animation.events.map((event) => `${event.action} ${(event.targets || []).join()}`.trim()).join("; "));

test("a photo moved in the list plays at its new turn with its caption defect", () => {
  // Defect: a frame of the film reel moved to another place of the list still rolled in when it did before. Fix: it takes its roll and its caption to its new turn.
  const reel = readEntry("film_reel");
  const scene = buildScene(reel);
  const [young, star] = scene.data.frames;
  assert.deepEqual(sayEvents(scene), ["roll young; caption young", "roll star; caption star"]);
  assert.deepEqual(sayEvents(changeSceneContent(reel, scene, {...scene.data, frames: [star, young]})), ["roll star; caption star", "roll young; caption young"]);
  const ownOrder = {...scene, animations: [...scene.animations].reverse()};
  assert.deepEqual(sayEvents(changeSceneContent(reel, ownOrder, {...scene.data, frames: [star, young]})), sayEvents(ownOrder), "an order of the person's own stays");
});

test("the picture goes along to the new turn of a moved photo defect", () => {
  // Defect: a frame moved earlier in the bar left the picture on the old animation, which then showed another photo. Fix: the Studio goes to the photo's new turn.
  const reel = readEntry("film_reel");
  const scene = buildScene(reel);
  const [young, star] = scene.data.frames;
  const moved = changeSceneContent(reel, scene, {...scene.data, frames: [star, young]});
  assert.equal(findMovedTurn(reel, scene, moved, "frames.1", "frames.0"), 0);
  assert.equal(findMovedTurn(reel, moved, scene, "frames.0", "frames.1"), 1);
  const run = readEntry("role_run");
  const runScene = buildScene(run);
  const [first, second, third] = runScene.data.frames;
  assert.equal(findMovedTurn(run, runScene, changeSceneContent(run, runScene, {frames: [first, third, second]}), "frames.2", "frames.1"), null, "one animation shows them all");
});

test("an event moved to the first place leaves the old first one in the video defect", () => {
  // Defect: the first event had no action that shows it, so a move to a later place took it out of the video. Fix: it gets one with its new turn.
  const ruler = readEntry("year_ruler");
  const scene = buildScene(ruler);
  const old = {...scene, animations: scene.animations.map((animation, at) => (at > 0 ? animation : {...animation, events: [{action: "caption", targets: ["start"]}]}))};
  const [start, second, later] = scene.data.frames;
  assert.deepEqual(sayEvents(changeSceneContent(ruler, old, {frames: [second, start, later]})), ["show break", "caption start; show start", "show later; caption later"]);
  assert.deepEqual(sayEvents(changeSceneContent(ruler, scene, {frames: [start, later, second]})), [sayEvents(scene)[0], "show later; caption later", "show break"]);
});

test("words over the footage go with the item they came in on defect", () => {
  // Defect: a photo moved to another animation, or earlier in the list, left its words behind on another item. Fix: the words go along.
  const mix = readEntry("footage_mix");
  const scene = buildScene(mix);
  const [first, region, second] = scene.data.footage;
  assert.deepEqual(sayEvents(scene), ["show first-clip", "show region; text where", "show second-clip"]);
  assert.deepEqual(sayEvents(changeSceneContent(mix, scene, {...scene.data, footage: [region, first, second]})), ["show region; text where", "show first-clip", "show second-clip"]);
  assert.deepEqual(sayEvents(moveThingAction(mix, scene, "footage.1", "show", 1, 2)), ["show first-clip", "show second-clip", "show region; text where"]);
});

test("a photo is called by its year and place, or by its number defect", () => {
  // Defect: the bar, the notes and the form called a photo "start", "third" or "new", and asked for that name in a box. Fix: `item_name` says what names it.
  const ruler = readEntry("year_ruler");
  const {data} = ruler.example;
  const say = (entry, content, path) => sayItemName(entry.dataSchema, content, path);
  assert.equal(say(ruler, data, "frames.0"), "1958, Lisbon");
  assert.equal(say(ruler, data, "frames.1"), "1967");
  const run = readEntry("role_run");
  assert.equal(say(run, run.example.data, "frames.2"), "Picture 3");
  assert.equal(isNamedByItsWords(run.dataSchema, run.example.data, "frames.2"), true, "no box asks for its name");
  const strip = readEntry("sketch_strip");
  assert.deepEqual(collectTargetChoices(strip, strip.example.data).map(({label}) => label), ["Sketch 1", "Sketch 2", "Sketch 3", "Sketch 4"]);
  const tour = readEntry("tour_photos");
  assert.equal(say(tour, {stops: [{id: "new", src: ""}]}, "stops.0"), "Photo 1");
});

test("the bar adds the year and the place a photo has not yet defect", () => {
  // Defect: a new photo of a tour had no pass, and the picture offered no way to give it one; the reel's "Add a year" wrote "New".
  // Fix: `adds_line` names each line a thing can have, with what the line starts as.
  const tour = readEntry("tour_photos");
  const data = {genre: "rock", stops: [{id: "new", src: "resource:a.jpg", from: {x: 0.5, y: 0.5}, to: {x: 0.5, y: 0.5}}]};
  assert.equal(findUnderButton(tour.dataSchema, data, "stops.0").words, "Add a year");
  const withYear = addUnder(data, "stops.0", "id", tour.dataSchema);
  assert.equal(typeof withYear.data.stops[0].year, "number");
  assert.equal(withYear.textField, "stops.0.year");
  assert.equal(findUnderButton(tour.dataSchema, withYear.data, "stops.0").words, "Add a place");
  assert.equal(addUnder(withYear.data, "stops.0", "id", tour.dataSchema).data.stops[0].place, "New");
  const reel = readEntry("film_reel");
  assert.equal(addUnder({frames: [{id: "a", src: "resource:a.jpg"}]}, "frames.0", "caption", reel.dataSchema).data.frames[0].year, "2000");
  assert.equal(findUnderButton(readEntry("year_ruler").dataSchema, {frames: [{id: "a", src: "", year: 1958}]}, "frames.0").words, "Add a place");
});

test("a new photo starts on its middle, and its place waits for the photo defect", () => {
  // Defect: the camera of an added photo stood on its top left corner, and four boxes "x" and "y" asked for a place before there was a photo.
  const tour = readEntry("tour_photos");
  const stop = buildEmptyValue(tour.dataSchema.properties.stops.items);
  assert.deepEqual([stop.from, stop.to], [{x: 0.5, y: 0.5}, {x: 0.5, y: 0.5}]);
  const shot = buildEmptyValue(readEntry("stage_bar").dataSchema.properties.shots.items);
  assert.deepEqual([shot.from, shot.to], [{x: 0.5, y: 0.5}, {x: 0.5, y: 0.5}], "a stage photo of the window too");
  const pointSchema = tour.dataSchema.properties.stops.items.properties.from;
  assert.equal(isWaitingForPhoto({stops: [stop]}, "stops.0.from", pointSchema), true);
  assert.equal(isWaitingForPhoto({stops: [{...stop, src: "resource:a.jpg"}]}, "stops.0.from", pointSchema), false);
  assert.equal(findPlacePhoto({stops: [stop]}, "stops.0.from", [], pointSchema), "");
  const matrix = readEntry("matrix");
  assert.equal(isWaitingForPhoto(matrix.example.data, "items.0", matrix.dataSchema.properties.items.items), false, "a place on a drawing needs no photo");
});

test("photos seen one at a time are not said to be pulled onto each other defect", () => {
  // Defect: the line under the picture said "Pull it onto another one" where one photo is seen at a time.
  for (const [name, list] of [["tour_photos", "stops"], ["film_reel", "frames"], ["year_ruler", "frames"], ["role_run", "frames"], ["footage_mix", "footage"]]) {
    const {dataSchema, example} = readEntry(name);
    assert.equal(sayPullHint(dataSchema, example.data, `${list}.0`, false), "", name);
  }
});

test("a new scene holds nothing of the example that its actions never show defect", () => {
  // Defect: a new film reel kept the example's theatre sign, "Sir Michael Caine", in its content, and no animation showed it. Fix: a part whose action the scene does not start with goes.
  const reel = readEntry("film_reel");
  assert.equal(buildScene(reel).data.marquee, undefined);
  assert.notEqual(buildScene({...reel, example: {...reel.example, starts_with: undefined}}).data.marquee, undefined, "the whole example keeps it");
});

test("a quotation switched on in the bar comes with words to type over defect", () => {
  // Defect: "Show the quotation" added an action with no words, so the picture did not change and nothing asked for them.
  const reel = readEntry("film_reel");
  const scene = toggleThingAction(reel, buildScene(reel), 1, "frames.1", "quote");
  assert.deepEqual(scene.animations[1].events.at(-1), {action: "quote", targets: ["star"], text: "New"});
});

test("the note names where the strip stops once its sketch is removed defect", () => {
  // Defect: with the sketch removed that the strip stops on, it stopped on another one and the note did not say so.
  const strip = readEntry("sketch_strip");
  const scene = buildScene(strip);
  const changed = changeSceneContent(strip, scene, {sketches: scene.data.sketches.filter((sketch) => sketch.id !== "three")}, {isRemoval: true});
  assert.match(sayLostActions({scenes: [scene]}, {scenes: [changed]}, [strip]), /"Stop the strip here" is now on Sketch 3 in animation 1/);
});

test("the help under a box never shows the program's own text defect", () => {
  // Defect: the help under a photo read "Resource:<file>: one of the request's pictures", and under a choice "Top_left (the default)".
  assert.equal(readHintOf({description: "`resource:<file>`: one of the request's pictures"}), undefined);
  assert.equal(readHintOf({description: "how the cells are drawn; leave it out unless the lesson needs it: `one_colour` so a viewer sees"}), "how the cells are drawn");
  assert.equal(readHintOf({description: "the year of the event"}), "the year of the event");
  assert.equal(readHintOf({description: "`resource:<file>`: a picture", hint: "A photo of the person"}), "A photo of the person");
  for (const name of ["tour_photos", "sketch_strip", "role_run", "year_ruler", "stage_bar", "footage_mix"]) {
    const listSchema = Object.values(readEntry(name).dataSchema.properties).find((field) => field.items?.properties?.src);
    assert.ok(readHintOf(listSchema.items.properties.src), `${name}: its photo box says what it takes`);
  }
});
