// The highway look's ride (`renderer_web/kit/highway/ride.mjs`): the built road ends at 870 metres, so a ride past as many billboards as the
// contract allows must end before that, wherever on the road it starts.
// Run: node --test studio/tests/highway_ride.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import * as ride from "../../renderer_web/kit/highway/ride.mjs";

const ROAD_END = 870;
const contract = JSON.parse(readFileSync(new URL("../../renderer_web/templates/highway_life.contract.json", import.meta.url), "utf8"));
const MOST = contract.data_schema.properties.frames.maxItems;

function planLife(count, startSeed) {
  const wordList = Array.from({length: count}, (_, number) => number * 4), duration = count * 4;
  const boardList = ride.planRests({wordList, duration, isRollingIn: true}).map((rest) => ({...rest}));
  ride.planRide({boardList, duration, light: ["morning", "noon"], isRollingIn: true, startSeed});
  return boardList;
}

test("the last billboard of the longest ride stands on the built road, wherever the ride starts", () => {
  for (let count = 1; count <= MOST; count += 1) {
    for (let seed = 0; seed < 12; seed += 1) {
      const last = planLife(count, seed).at(-1);
      assert.ok(last.z + ride.BOARD.stop < ROAD_END, `${count} billboards, start ${seed}: the last one stands at ${last.z}`);
    }
  }
});

test("a farewell's billboard is left when the other rider leaves", () => {
  const boardList = [{at: 0, until: 12}];
  ride.planRide({boardList, duration: 12, light: ["evening", "night"], isLeaving: true});
  assert.ok(boardList[0].until < 12, `it still counts as shown at ${boardList[0].until}`);
});
