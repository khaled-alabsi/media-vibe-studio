// The point a photo tool aims at so that faces stay whole (`renderer_web/kit/photo_camera_kit.js`, `aimAtFaces`): a photo wider or taller than its
// frame is cut, and the cut goes beside the heads, never through them. It never refuses a photo.
// Run: node --test studio/tests/photo_camera_kit.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";

const window = {};
vm.runInNewContext(readFileSync(new URL("../../renderer_web/kit/photo_camera_kit.js", import.meta.url), "utf8"), {window, Math});
const {aimAtFaces, holdFacesWhole} = window.PhotoCameraKit;

const MIDDLE = {x: 0.5, y: 0.5};
const THREE_HEADS = [{x: 0.16, y: 0.14, w: 0.13, h: 0.18}, {x: 0.42, y: 0.17, w: 0.12, h: 0.17}, {x: 0.72, y: 0.16, w: 0.14, h: 0.18}];

// Say whether the frame, `shown` large and with its middle at `aim` as far as the photo's edges allow, holds the face whole.
function isWhole(face, aim, shown) {
  const side = (from, size, middle, part) => {
    const start = Math.min(Math.max(middle - part / 2, 0), 1 - part);
    return from >= start - 1e-9 && from + size <= start + part + 1e-9;
  };
  return side(face.x, face.w, aim.x, shown.x) && side(face.y, face.h, aim.y, shown.y);
}

test("a wide frame over a square photo of three people shows all three heads defect", () => {
  // The defect: a brush photo with no mark showed the photo's middle, so three people had no heads.
  // The fix: the point aimed at moves up until every face stands whole in the frame.
  const shown = {x: 1, y: 0.56};
  assert.ok(!THREE_HEADS.every((face) => isWhole(face, MIDDLE, shown)), "the photo's middle cuts them");
  const aim = aimAtFaces({faceList: THREE_HEADS, aim: MIDDLE, shown});
  assert.ok(THREE_HEADS.every((face) => isWhole(face, aim, shown)), JSON.stringify(aim));
});

test("a frame too narrow for all keeps the face nearest the point the person chose whole", () => {
  const shown = {x: 0.3, y: 1};
  const aim = aimAtFaces({faceList: THREE_HEADS, aim: {x: 0.8, y: 0.5}, shown});
  assert.ok(isWhole(THREE_HEADS[2], aim, shown), JSON.stringify(aim));
});

test("a photo with no face keeps the point it is given", () => {
  assert.deepEqual({...aimAtFaces({faceList: [], aim: {x: 0.2, y: 0.9}, shown: {x: 0.5, y: 1}})}, {x: 0.2, y: 0.9});
});

test("a face larger than the frame stands in its middle, where a camera move over it is still refused", () => {
  const close = [{x: 0.1, y: 0.1, w: 0.7, h: 0.8}];
  const shown = {x: 0.5, y: 0.5};
  const aim = aimAtFaces({faceList: close, aim: MIDDLE, shown});
  assert.ok(Math.abs(aim.x - 0.45) < 1e-9 && Math.abs(aim.y - 0.5) < 1e-9, JSON.stringify(aim));
  assert.throws(() => holdFacesWhole({toolName: "tour_photos", photoName: "stop a", move: {from: MIDDLE, to: MIDDLE}, faceList: close, wideShown: shown, closeShown: shown}),
                /tour_photos: stop a: the face its camera is aimed at/);
});
