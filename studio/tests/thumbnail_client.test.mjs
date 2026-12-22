// Features: the small pictures of scenes are asked for in groups of six, one group at a time, and every one of them is answered.
// Run: node --test studio/tests/thumbnail_client.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {requestThumbnail, setThumbnailsAvailable} from "../web/src/thumbnail_client.js";

const buildItem = (number) => ({scene: {id: `scene-${number}`}, resolution: [1920, 1080], style: "dark", colours: {}});

test("the small pictures hold one connection at a time, so a scene's own picture and a save never wait behind them defect", async () => {
  // Defect: the tool list asked for all its pictures at once; the waiting calls held all six connections of the browser, and a new
  // scene's picture came about 25 s later. Fix: the next group is asked for once the one before it is answered.
  const openCallList = [];
  let mostOpen = 0;
  const callSizeList = [];
  globalThis.fetch = (address, {body}) => new Promise((resolve) => {
    const {items} = JSON.parse(body);
    callSizeList.push(items.length);
    openCallList.push(() => resolve({ok: true, json: async () => ({pictures: items.map((item) => ({key: item.scene.id}))})}));
    mostOpen = Math.max(mostOpen, openCallList.length);
    setImmediate(() => openCallList.shift()());
  });
  setThumbnailsAvailable(true);
  const addressList = await Promise.all(Array.from({length: 20}, (_, number) => requestThumbnail(buildItem(number))));
  assert.equal(mostOpen, 1);
  assert.deepEqual(callSizeList, [6, 6, 6, 2]);
  assert.equal(addressList[19], "api/thumbnails/scene-19.jpg");
  // a picture asked for after all were answered is asked for again
  assert.equal(await requestThumbnail(buildItem(20)), "api/thumbnails/scene-20.jpg");
});
