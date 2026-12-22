// The rules of a place on a photo (`photo_place.js`): which objects of a tool's content are one, the photo it stands on, and how it is pulled.
// Run: node --test studio/tests/photo_place.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import * as place from "../web/src/photo_place.js";

const readContract = (name) => JSON.parse(readFileSync(new URL(`../../renderer_web/templates/${name}.contract.json`, import.meta.url), "utf8"));
const SPOT = readContract("spotlight_photo").data_schema.properties.spots.items;
const KEYS = place.findPlaceKeys(SPOT);

test("a frame, a crop and a point are places; a size in pixels is none", () => {
  assert.deepEqual(KEYS, {x: "x", y: "y", width: "w", height: "h"});
  assert.deepEqual(place.findPlaceKeys(readContract("screen_recording").data_schema.properties.crop), {x: "x", y: "y", width: "width", height: "height"});
  assert.deepEqual(place.findPlaceKeys(readContract("tour_photos").data_schema.properties.stops.items.properties.from), {x: "x", y: "y"});
  assert.equal(place.findPlaceKeys(readContract("motion").data_schema.properties.objects.items), null);
  assert.equal(place.findPlaceKeys({type: "object"}), null);
});

test("a place stands on the nearest photo above it, and a spot beside several photos on the one shown when it is named", () => {
  const stops = {stops: [{id: "a", src: "resource:1.jpg", from: {x: 0, y: 0}}, {id: "b", src: "resource:2.jpg", from: {x: 0, y: 0}}]};
  assert.equal(place.findPlacePhoto(stops, "stops.1.from"), "resource:2.jpg");
  assert.equal(place.findPlacePhoto({src: "resource:one.jpg", spots: [{id: "face"}]}, "spots.0"), "resource:one.jpg");
  const several = {photos: [{src: "resource:1.jpg", from_animation: 1}, {src: "resource:2.jpg", from_animation: 3}], spots: [{id: "face"}, {id: "hat"}, {id: "new"}]};
  const animations = [{events: [{targets: ["face"]}]}, {events: []}, {events: [{targets: ["hat"]}]}];
  assert.equal(place.findPlacePhoto(several, "spots.0", animations), "resource:1.jpg");
  assert.equal(place.findPlacePhoto(several, "spots.1", animations), "resource:2.jpg");
  assert.equal(place.findPlacePhoto(several, "spots.2", animations), "resource:1.jpg", "a spot no action names yet: the first photo");
  assert.equal(place.findPlacePhoto({items: [{id: "a", x: 0.2, y: 0.8}]}, "items.0"), "", "a matrix has no photo");
});

test("a pulled frame moves and stays inside the photo", () => {
  const spot = {id: "face", x: 0.4, y: 0.2, w: 0.2, h: 0.3, note: "38"};
  assert.deepEqual(place.movePlace(SPOT, spot, KEYS, 0.1, 0.05), {...spot, x: 0.5, y: 0.25});
  assert.deepEqual(place.movePlace(SPOT, spot, KEYS, 2, -2), {...spot, x: 0.8, y: 0});
});

test("a frame with no size yet moves as large as it is drawn, so it stays inside the photo", () => {
  const drawn = place.readPlace(SPOT, {id: "face"}, KEYS);
  const moved = place.movePlace(SPOT, {id: "face"}, KEYS, 2, 2);
  assert.equal(Number((moved.x + drawn.width).toFixed(3)), 1);
  assert.equal(Number((moved.y + drawn.height).toFixed(3)), 1);
});

test("a pulled corner leaves the opposite one where it is, and the frame keeps its least size", () => {
  const spot = {id: "face", x: 0.4, y: 0.2, w: 0.2, h: 0.3};
  assert.deepEqual(place.resizePlace(SPOT, spot, KEYS, "se", 0.1, 0.1), {...spot, w: 0.3, h: 0.4});
  assert.deepEqual(place.resizePlace(SPOT, spot, KEYS, "nw", -0.1, -0.1), {...spot, x: 0.3, y: 0.1, w: 0.3, h: 0.4});
  const small = place.resizePlace(SPOT, spot, KEYS, "nw", 1, 1);
  assert.equal(small.w, SPOT.properties.w.minimum);
  assert.equal(Number((small.x + small.w).toFixed(3)), 0.6, "the right edge stays");
  assert.deepEqual(place.resizePlace(SPOT, spot, KEYS, "se", 5, 5), {...spot, w: 0.6, h: 0.8}, "it ends at the photo's edge");
});

test("a point with no numbers yet stands where the tool starts it", () => {
  const photo = readContract("footage_mix").data_schema.properties.footage.items;
  assert.deepEqual(place.readPlace(photo, {}, {x: "x", y: "y"}), {x: 0.5, y: 0.5, width: 0, height: 0});
});
