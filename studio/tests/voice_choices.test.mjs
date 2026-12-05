// The owner's voice copied by Chatterbox is a narrator choice with its own speed, 1.25 by default, like the Pocket copy.
import assert from "node:assert/strict";
import test from "node:test";

import {canCopyVoices, findFirstVoice, findVoiceModel, hasVoiceSpeed, joinVoiceSpeed, listModelVoices, listNarratorVoices,
  listSpeechModels, splitVoiceSpeed} from "../web/src/voice_choices.js";

// what the server's catalogue lists (`speechModels`, `stockVoices`) and what it keeps of uploaded sounds (`saved`)
const MODELS = [{engine: "chatterbox", label: "Chatterbox", copiesVoices: true},
  {engine: "qwen3-tts", label: "Qwen3-TTS", copiesVoices: false}, {engine: "zonos3", label: "ZONOS3-Mini", copiesVoices: true}];
const STOCK = {"qwen3-tts": [{id: "Ryan", label: "Ryan, English man"}], zonos3: [{id: "default_1", label: "Wyatt, American man"}]};
const SAVED = [{id: "clone:mum", label: "mum", engines: ["chatterbox", "zonos3"]}];

test("the Chatterbox copy of the owner's voice is offered and takes a speed that starts at 1.25", () => {
  const values = listNarratorVoices(false).map((choice) => choice.value);
  assert.ok(values.includes("chatterbox-copy"));
  assert.ok(hasVoiceSpeed("chatterbox-copy") && hasVoiceSpeed("chatterbox-copy@1.15") && !hasVoiceSpeed("am_puck"));
  assert.deepEqual(splitVoiceSpeed("chatterbox-copy"), {voice: "chatterbox-copy", speed: 1.25});
  assert.equal(joinVoiceSpeed("chatterbox-copy", 1.25), "chatterbox-copy");
  assert.equal(joinVoiceSpeed("chatterbox-copy", 1.15), "chatterbox-copy@1.15");
});

test("the speech model a voice names is read from its front, and the usual voices name none", () => {
  assert.equal(findVoiceModel("zonos3:default_1", MODELS), "zonos3");
  assert.equal(findVoiceModel("zonos3:clone:mum", MODELS), "zonos3");
  assert.equal(findVoiceModel("chatterbox:", MODELS), "chatterbox");
  assert.equal(findVoiceModel("bf_emma", MODELS), "");
  assert.equal(findVoiceModel("pocket-copy@1.3", MODELS), "");
  assert.equal(findVoiceModel("nonsense:voice", MODELS), "");
  assert.deepEqual(listSpeechModels(MODELS).map((choice) => choice.value), ["", "chatterbox", "qwen3-tts", "zonos3"]);
});

test("a model offers its own voices, and the saved sounds only when it can copy a voice", () => {
  assert.deepEqual(listModelVoices("qwen3-tts", STOCK, SAVED), [{value: "qwen3-tts:Ryan", label: "Ryan, English man"}]);
  assert.deepEqual(listModelVoices("zonos3", STOCK, SAVED).map((choice) => choice.value), ["zonos3:default_1", "zonos3:clone:mum"]);
  assert.equal(listModelVoices("zonos3", STOCK, SAVED)[1].label, "Copy of mum");
  assert.deepEqual(listModelVoices("chatterbox", STOCK, SAVED).map((choice) => choice.value), ["chatterbox:", "chatterbox:clone:mum"]);
  assert.deepEqual(listModelVoices("chatterbox", STOCK, []).map((choice) => choice.value), ["chatterbox:"], "no sound saved yet");
  assert.ok(canCopyVoices("zonos3", MODELS) && canCopyVoices("chatterbox", MODELS) && !canCopyVoices("qwen3-tts", MODELS));
});

test("changing the speech model gives the project the first voice of the new model", () => {
  assert.equal(findFirstVoice("zonos3", STOCK, SAVED), "zonos3:default_1");
  assert.equal(findFirstVoice("chatterbox", STOCK, []), "chatterbox:");
  assert.equal(findFirstVoice("", STOCK, SAVED), "", "back to the usual models: the face's own voice");
});
