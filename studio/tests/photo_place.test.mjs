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

test("a pulled face frame never becomes a strip no face fits in defect", () => {
  // Defect: one corner pulled sideways made the frame of a face 14 px wide and as high as before.
  // Fix: a face frame is at least half as wide as it is high, and half as high as it is wide, on the photo as it is seen.
  const face = {id: "face", x: 0.4, y: 0.2, w: 0.2, h: 0.4};
  const photoShape = 0.5;      // a photo half as wide as it is high
  const seenShape = (frame) => (frame.w * photoShape) / frame.h;
  const thin = place.resizePlace(SPOT, face, KEYS, "nw", 0.17, 0, photoShape);
  assert.ok(seenShape(thin) >= 0.499, `not a strip: ${JSON.stringify(thin)}`);
  assert.equal(Number((thin.x + thin.w).toFixed(3)), 0.6, "the right edge stays");
  assert.equal(Number((thin.y + thin.h).toFixed(3)), 0.6, "the lower edge stays");
  const flat = place.resizePlace(SPOT, face, KEYS, "se", 0.3, -0.35, photoShape);
  assert.ok(seenShape(flat) <= 2.001, `not a flat strip: ${JSON.stringify(flat)}`);
  assert.deepEqual([flat.x, flat.y], [0.4, 0.2]);
});

test("a height or a point in percent is a place too, and is written back in whole percent", () => {
  const can = readContract("film_cans").data_schema.properties.cans.items;
  const wall = readContract("lobby_wall").data_schema.properties.frames.items;
  const canKeys = place.findPlaceKeys(can);
  const wallKeys = place.findPlaceKeys(wall);
  assert.deepEqual(canKeys, {y: "focus", scale: 100});
  assert.deepEqual(wallKeys, {x: "focus_x", y: "focus_y", scale: 100});
  assert.deepEqual(place.readPlace(can, {}, canKeys), {x: 0.5, y: 0.3, width: 0, height: 0}, "a can's photo starts at 30 percent");
  assert.deepEqual(place.readPlace(wall, {}, wallKeys), {x: 0.5, y: 0.5, width: 0, height: 0});
  assert.deepEqual(place.movePlace(can, {src: "resource:a.jpg"}, canKeys, 0.4, 0.123), {src: "resource:a.jpg", focus: 42}, "a height has no place across");
  assert.deepEqual(place.movePlace(wall, {focus_x: 90, focus_y: 10}, wallKeys, 0.5, -0.5), {focus_x: 100, focus_y: 0});
});

test("a place on a cropped recording stands inside the part that is shown, the crop itself on the whole recording", () => {
  const crop = {x: 0.5, y: 0.2, width: 0.4, height: 0.6};
  const data = {src: "resource:talk.mp4", crop, marks: [{id: "a", x: 0.1, y: 0.1, width: 0.2, height: 0.2}]};
  assert.deepEqual(place.findPlaceArea(data, "marks.0"), crop);
  assert.deepEqual(place.findPlaceArea(data, "crop"), {x: 0, y: 0, width: 1, height: 1});
  assert.deepEqual(place.findPlaceArea({src: "resource:talk.mp4"}, "marks.0"), {x: 0, y: 0, width: 1, height: 1});
});

test("a mark of the arcade cabinet stands on the recording it names, else on the cabinet's", () => {
  const data = {name: "Snake", desktop: {src: "resource:big.mp4"}, phone: {src: "resource:small.mp4"}, marks: [{id: "a", on: "phone"}, {id: "b"}]};
  assert.equal(place.findPlacePhoto(data, "marks.0"), "resource:small.mp4");
  assert.equal(place.findPlacePhoto(data, "marks.1"), "resource:big.mp4");
});

test("a film can's height stands on the can's own photo, never on the actor's photo above it", () => {
  const can = readContract("film_archive").data_schema.properties.cans.items;
  const data = {photo: "resource:actor.jpg", cans: [{id: "a", photo: "resource:role.jpg"}, {id: "b"}]};
  assert.equal(place.findPlacePhoto(data, "cans.0", [], can), "resource:role.jpg");
  assert.equal(place.findPlacePhoto(data, "cans.1", [], can), "", "no photo chosen for this can yet");
});

test("the year ruler's part to come closer to is a frame, though its least size is only named as more than 0", () => {
  const focus = readContract("year_ruler").data_schema.properties.frames.items.properties.focus;
  const keys = place.findPlaceKeys(focus);
  assert.deepEqual(keys, {x: "x", y: "y", width: "w", height: "h"});
  const small = place.resizePlace(focus, {x: 0.4, y: 0.4, w: 0.2, h: 0.2}, keys, "se", -1, -1);
  assert.deepEqual(small, {x: 0.4, y: 0.4, w: 0.01, h: 0.01}, "it keeps a size that can be seen and pulled");
});

test("the other places of the list on the same photo are its neighbours", () => {
  const several = {photos: [{src: "resource:1.jpg", from_animation: 1}, {src: "resource:2.jpg", from_animation: 2}],
                   spots: [{id: "face", x: 0.1, y: 0.1, w: 0.2, h: 0.2}, {id: "hat", x: 0.5, y: 0.1, w: 0.2, h: 0.2}, {id: "dog", x: 0.4, y: 0.6, w: 0.2, h: 0.2}]};
  const animations = [{events: [{targets: ["face", "hat"]}]}, {events: [{targets: ["dog"]}]}];
  assert.deepEqual(place.listNeighbourPlaces(SPOT, several, "spots.0", animations), [{x: 0.5, y: 0.1, width: 0.2, height: 0.2}]);
  assert.deepEqual(place.listNeighbourPlaces(SPOT, several, "spots.2", animations), []);
  assert.deepEqual(place.listNeighbourPlaces(SPOT, {src: "resource:1.jpg", face: {x: 0, y: 0, w: 1, h: 1}}, "face"), [], "one place alone has none");
});

test("a frame or a point is put on a face of the photo, and on a place that was clicked", () => {
  const face = {x: 0.4, y: 0.1, w: 0.2, h: 0.3};
  const spot = {id: "face", x: 0, y: 0, w: 0.5, h: 0.5};
  assert.deepEqual(place.putPlaceOnFace(SPOT, spot, KEYS, face), {...spot, ...face, person: true}, "and the box that says it is a face is ticked");
  const wall = readContract("lobby_wall").data_schema.properties.frames.items;
  assert.deepEqual(place.putPlaceOnFace(wall, {id: "a"}, place.findPlaceKeys(wall), face), {id: "a", focus_x: 50, focus_y: 25}, "a point stands in the face's middle");
  assert.deepEqual(place.centrePlace(SPOT, spot, KEYS, 0.5, 0.5), {...spot, x: 0.25, y: 0.25});
  assert.deepEqual(place.centrePlace(SPOT, spot, KEYS, 0.99, 0.01), {...spot, x: 0.5, y: 0}, "it stays inside the photo");
});

test("a point with no numbers yet stands where the tool starts it", () => {
  const photo = readContract("footage_mix").data_schema.properties.footage.items;
  assert.deepEqual(place.readPlace(photo, {}, {x: "x", y: "y"}), {x: 0.5, y: 0.5, width: 0, height: 0});
});
