// Feature: a place on earth is found by its name: typing "Cairo" puts the pin in Cairo, in the form and on the picture, also by its German, Turkish
// or Arabic name; a name nobody knows leaves the pin where it is.
// Run: node --test studio/tests/places_on_earth.test.mjs
import {beforeEach, test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import * as model from "../web/src/project_model.js";
import {findPlaceByName, findPlaces, keepPlaces} from "../web/src/place_names.js";
import {followRules} from "../web/src/tool_rules.js";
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

test("a place dive takes the country along and says whose pictures it still shows defect", () => {
  // Defect: with Lisbon's name typed the last picture was still the Greek island, and nothing said so.
  // Fix: the name sets the point and the country, and the example's pictures are named as the example's.
  const entry = readEntry("place_dive");
  const scene = makeExampleScene(entry);
  assert.deepEqual(listImpossible(entry.name, scene.data, []), {});
  const changed = change(entry, scene, {name: "Lisbon"});
  assert.deepEqual([changed.data.country, Math.round(changed.data.lat), Math.round(changed.data.lon)], ["Portugal", 39, -9]);
  assert.deepEqual(listImpossible(entry.name, changed.data, []), {pictures: "The pictures from space still show Santorini: put in pictures of Lisbon"});
});

test("before the list has come a name moves nothing", () => {
  keepPlaces([]);
  const globe = readEntry("globe");
  const scene = makeExampleScene(globe);
  const changed = change(globe, scene, {places: scene.data.places.map((place) => ({...place, label: "Cairo"}))});
  assert.deepEqual(changed.data.places.map((place) => place.lat), scene.data.places.map((place) => place.lat));
});
