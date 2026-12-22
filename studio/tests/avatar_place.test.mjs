// Features: the face over the live view stands where the finished video lays it, by the places the server hands over.
import assert from "node:assert/strict";
import {test} from "node:test";
import {placeAvatar} from "../web/src/avatar_place.js";

const PLACES = {small: {"top-right": [800, 150, 220], "bottom-left": [60, 1100, 220]}, large: {"top-right": [480, 376, 540], "bottom-left": [60, 780, 540]}};
const TALL_KIND = {resolution: [1080, 1920], avatar: {corner: "top-right"}, avatarPlaces: PLACES};

test("a large face stands in its own corner, where the video lays it, not at the bottom middle defect", () => {
  // Defect: the page worked the face's place out by itself: a large face stood at the bottom middle, over the title card, while the
  // video laid it in the top right corner. Fix: the page reads the places the video's build uses.
  assert.deepEqual(placeAvatar({shape: "circle", corner: "top-right", size: "large"}, TALL_KIND, [1080, 1920]), {left: 480, top: 376, size: 540});
  assert.deepEqual(placeAvatar({shape: "circle", corner: "bottom-left", size: "large"}, TALL_KIND, [1080, 1920]), {left: 60, top: 780, size: 540});
});

test("a small face has the video's own size and place", () => {
  assert.deepEqual(placeAvatar({shape: "circle", corner: "bottom-left", size: "small"}, TALL_KIND, [1080, 1920]), {left: 60, top: 1100, size: 220});
});

test("a face with no corner or size of its own is small, in the corner of its kind of video", () => {
  assert.deepEqual(placeAvatar({shape: "circle"}, TALL_KIND, [1080, 1920]), {left: 800, top: 150, size: 220});
});

test("a project of another size gets the same place at its own scale", () => {
  assert.deepEqual(placeAvatar({shape: "circle", corner: "top-right", size: "small"}, TALL_KIND, [540, 960]), {left: 400, top: 75, size: 110});
});

test("a scene with no face has no place", () => {
  assert.equal(placeAvatar({shape: "none", corner: "top-right", size: "small"}, TALL_KIND, [1080, 1920]), null);
  assert.equal(placeAvatar(undefined, TALL_KIND, [1080, 1920]), null);
});
