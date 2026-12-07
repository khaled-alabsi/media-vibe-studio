// Features: an animation can carry its own voice take (a whole number from 1 to 999), so a line can be spoken again in another take.
// Run: node --test studio/tests/animation_take.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";

const HERE = path.dirname(fileURLToPath(import.meta.url));

test("an animation has its own take only when it holds a whole number from 1 to 999", () => {
  for (const good of [1, 13, 999]) {
    assert.equal(model.hasOwnTake({words: "Hi.", take: good}), true, String(good));
  }
  for (const bad of [0, 1000, 5.5, "13", true, null, undefined, -2, NaN]) {
    assert.equal(model.hasOwnTake({words: "Hi.", take: bad}), false, String(bad));
  }
  assert.equal(model.hasOwnTake({words: "Hi."}), false);
});

test("the form sets a take, keeps the old one while the typing is not a take yet, and clears it with an empty box defect", () => {
  // Defect: the animation form had no box for a voice take, so a line could not be spoken again in another take from the page.
  // Fix: changeAnimationTake sets a whole number from 1 to 999, an empty box takes the take away, and half-typed text changes nothing.
  const animation = {words: "Here comes Sock Panic!", mood: "calm", events: []};
  const set = model.changeAnimationTake(animation, 13);
  assert.equal(set.take, 13);
  assert.equal(model.changeAnimationTake(set, "21").take, 21, "a number typed as text is read");
  assert.equal(model.changeAnimationTake(set, 1000), set, "a take over 999 changes nothing");
  assert.equal(model.changeAnimationTake(set, 5.5), set, "a take with decimals changes nothing");
  assert.equal(model.changeAnimationTake(set, "1x"), set, "text that is no number changes nothing");
  const cleared = model.changeAnimationTake(set, "");
  assert.ok(!("take" in cleared), "an empty box gives the usual take back");
  assert.deepEqual(cleared, animation);
  assert.equal(set.words, "Here comes Sock Panic!", "the other fields stay");
});

test("the page's copy of the take limits matches the build", () => {
  const build = readFileSync(path.resolve(HERE, "../../src/services/studio_project_service.py"), "utf8");
  for (const [name, value] of [["MIN_TAKE", model.MIN_TAKE], ["MAX_TAKE", model.MAX_TAKE]]) {
    assert.equal(Number(build.match(new RegExp(`${name} = ([0-9]+)`))[1]), value, name);
  }
});
