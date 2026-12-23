// Feature: a place on earth is found by its name: typing "Cairo" puts the pin in Cairo, in the form and on the picture, also by its German, Turkish
// or Arabic name; a name nobody knows leaves the pin where it is.
// Run: node --test studio/tests/places_on_earth.test.mjs
import {beforeEach, test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import * as model from "../web/src/project_model.js";
import {findPlaceByName, findPlaces, keepPlaces} from "../web/src/place_names.js";
import {followRules, sayRuleChange} from "../web/src/tool_rules.js";
import {listImpossible} from "../web/src/impossible_values.js";

const readJson = (address) => JSON.parse(readFileSync(new URL(address, import.meta.url), "utf8"));
const ROWS = readJson("../../assets/geo/place-names.json");

function readEntry(name) {
  const contract = readJson(`../../renderer_web/templates/${name}.contract.json`);
  return {name: contract.template, useFor: contract.use_for, dataSchema: contract.data_schema, ids: contract.ids,
          actions: contract.actions, example: contract.example};
}

const makeExampleScene = (entry) => model.buildSceneFromTemplate(entry, "scene-1", "Example");
const change = (entry, scene, data) => followRules(entry, scene, model.changeSceneContent(entry, scene, {...scene.data, ...data}));

beforeEach(() => keepPlaces(ROWS));

test("a city is found by its name in several languages, with or without its accents, the largest one first", () => {
  for (const name of ["Cairo", "cairo", "Kairo", "Kahire", "القاهرة"]) {
    assert.equal(findPlaceByName(name)?.country, "Egypt", name);
  }
  assert.equal(findPlaceByName("Köln").name, findPlaceByName("Cologne").name);
  assert.equal(findPlaceByName("Zurich").country, "Switzerland");
  assert.equal(findPlaceByName("Cair"), null);
  assert.equal(findPlaceByName(""), null);
  assert.deepEqual(findPlaces("lisb", 3).map((place) => [place.name, place.country])[0], ["Lisbon", "Portugal"]);
  assert.ok(findPlaces("san", 6).length === 6);
  assert.deepEqual(findPlaces("", 6), []);
});

test("a place is offered under the name that was typed defect", () => {
  // Defect: "Copenhagen" was answered with "København, Denmark", and choosing it changed the name. Fix: the name that starts with the typed text is offered.
  const find = (text) => findPlaces(text, 1)[0]?.typedName;
  assert.deepEqual(["Copenh", "Københ", "Kairo"].map(find), ["Copenhagen", "København", "Kairo"]);
});

test("a new name on the globe and the map moves its pin defect", () => {
  // Defect: with the names typed on the picture, "Cairo" stood in Germany and "Lima" in Japan, and nothing said that a name moves nothing.
  // Fix: a name the list of places knows sets the pin.
  for (const tool of ["globe", "map"]) {
    const entry = readEntry(tool);
    const scene = makeExampleScene(entry);
    const places = scene.data.places.map((place, at) => ({...place, label: ["Cairo", "Lima"][at]}));
    const changed = change(entry, scene, {places});
    assert.deepEqual(changed.data.places.map((place) => [Math.round(place.lat), Math.round(place.lon)]), [[30, 31], [-12, -77]], tool);
    const own = change(entry, scene, {places: scene.data.places.map((place, at) => (at === 0 ? {...place, label: "Our office"} : place))});
    assert.deepEqual([own.data.places[0].lat, own.data.places[0].lon], [scene.data.places[0].lat, scene.data.places[0].lon]);
    const pulled = change(entry, changed, {places: changed.data.places.map((place, at) => (at === 0 ? {...place, lat: 29} : place))});
    assert.equal(pulled.data.places[0].lat, 29, "a pin pulled by hand stays");
  }
});

const listActions = (scene) => scene.animations.map((animation) => (animation.events || []).map((event) => [event.action, ...(event.targets || [])].join(" ")));

test("a place dive onto another place leaves the example's pictures behind and says so defect", () => {
  // Defect: with Lisbon's name typed the fall still ended on the Greek island, and the last of its pictures could not be removed.
  // Fix: the example's pictures go with their zooms when the place moves, and the fall ends on the map round the new place.
  const entry = readEntry("place_dive");
  const scene = makeExampleScene(entry);
  assert.deepEqual(listImpossible(entry.name, scene.data, []), {});
  const changed = change(entry, scene, {name: "Lisbon"});
  assert.deepEqual([changed.data.country, Math.round(changed.data.lat), Math.round(changed.data.lon)], ["Portugal", 39, -9]);
  assert.deepEqual(changed.data.pictures, []);
  assert.deepEqual(listActions(changed), [["country"], ["map"], ["name"]]);
  assert.deepEqual(listImpossible(entry.name, changed.data, []), {});
  assert.match(sayRuleChange(scene, changed), /pictures of Santorini are gone/);
  assert.equal(sayRuleChange(changed, change(entry, changed, {name: "Cairo"})), "", "nothing more goes");
});

test("a person's own pictures stay when the place of a dive moves, and a name nobody knows keeps the example's and says so", () => {
  const entry = readEntry("place_dive");
  const scene = makeExampleScene(entry);
  const own = {...scene, data: {...scene.data, pictures: scene.data.pictures.map((picture, at) => (at === 0 ? {...picture, src: "resource:mine.jpg"} : picture))}};
  assert.deepEqual(change(entry, own, {name: "Lisbon"}).data.pictures.map((picture) => picture.src), ["resource:mine.jpg"], "only the example's goes");
  const unknown = change(entry, scene, {name: "Our village"});
  assert.equal(unknown.data.pictures.length, 2);
  assert.deepEqual(listImpossible(entry.name, unknown.data, []), {"pictures.0.src": "The pictures from space still show Santorini: put in pictures of Our village"});
});

test("the photo at the end and the nearest city of a dive bring their own step and take it along defect", () => {
  // Defect: a photo put in never showed, since no step brought it up and nothing said so. Fix: it comes with its step.
  const entry = readEntry("place_dive");
  const scene = makeExampleScene(entry);
  const withPhoto = change(entry, scene, {photo: {src: "resource:harbour.jpg"}});
  assert.deepEqual(listActions(withPhoto), [...listActions(scene), ["photo"]]);
  assert.deepEqual(listActions(change(entry, withPhoto, {photo: {src: "resource:beach.jpg"}})), listActions(withPhoto), "another photo keeps the one step");
  assert.deepEqual(listActions(change(entry, withPhoto, {photo: undefined})), listActions(scene));
  assert.deepEqual(listActions(change(entry, scene, {photo: {src: ""}})), listActions(scene), "an empty box brings nothing");
  const withCity = change(entry, scene, {city: {name: "Athens", lat: 37.98, lon: 23.73}});
  assert.deepEqual(listActions(withCity), [["country"], ["city"], ...listActions(scene).slice(1)]);
  assert.deepEqual(listActions(change(entry, withCity, {city: undefined})), listActions(scene));
});

test("a new action of a dive is its next step that is not there yet defect", () => {
  // Defect: "+ Action" on the last animation turned the camera back to the globe. Fix: a step done once is offered once, and the rise only alone.
  const entry = readEntry("place_dive");
  const scene = makeExampleScene(entry);
  const next = (animations, data = scene.data) => model.findNextAction(entry, data, animations);
  assert.equal(next(scene.animations), null, "every step is there");
  assert.deepEqual(next(scene.animations.map((animation, at) => (at === 2 ? {...animation, events: []} : animation))), {action: "zoom", target: "island"});
  assert.deepEqual(next([{events: []}]), {action: "country"});
  assert.deepEqual(next([{events: [{action: "rise", targets: []}]}]), null, "a rise is alone");
});

test("before the list has come a name moves nothing", () => {
  keepPlaces([]);
  const globe = readEntry("globe");
  const scene = makeExampleScene(globe);
  const changed = change(globe, scene, {places: scene.data.places.map((place) => ({...place, label: "Cairo"}))});
  assert.deepEqual(changed.data.places.map((place) => place.lat), scene.data.places.map((place) => place.lat));
});
