// The owner's voice copied by Chatterbox is a narrator choice with its own speed, 1.25 by default, like the Pocket copy.
import assert from "node:assert/strict";
import test from "node:test";

import {hasVoiceSpeed, joinVoiceSpeed, listNarratorVoices, splitVoiceSpeed} from "../web/src/voice_choices.js";

test("the Chatterbox copy of the owner's voice is offered and takes a speed that starts at 1.25", () => {
  const values = listNarratorVoices(false).map((choice) => choice.value);
  assert.ok(values.includes("chatterbox-copy"));
  assert.ok(hasVoiceSpeed("chatterbox-copy") && hasVoiceSpeed("chatterbox-copy@1.15") && !hasVoiceSpeed("am_puck"));
  assert.deepEqual(splitVoiceSpeed("chatterbox-copy"), {voice: "chatterbox-copy", speed: 1.25});
  assert.equal(joinVoiceSpeed("chatterbox-copy", 1.25), "chatterbox-copy");
  assert.equal(joinVoiceSpeed("chatterbox-copy", 1.15), "chatterbox-copy@1.15");
});
