// Features: VelvetVoice in the Voice tab's speech model menu (its 27 voices, the sounds saved to copy, the box that makes a voice
// from a sentence) and the Fast preview's "Draft voice" choice (voice_choices.js, api_client.js).
// Run: node --test studio/tests/velvet_voice.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {canCopyVoices, canDescribeVoices, DEFAULT_DRAFT_VOICE, findFirstVoice, findVoiceModel, listDraftVoices, listModelVoices,
  listSpeechModels} from "../web/src/voice_choices.js";
import * as api from "../web/src/api_client.js";

const SPEECH_MODELS = [
  {engine: "chatterbox", label: "Chatterbox", copiesVoices: true, describesVoices: false},
  {engine: "qwen3-tts", label: "Qwen3-TTS", copiesVoices: false, describesVoices: false},
  {engine: "velvet", label: "VelvetVoice", copiesVoices: true, describesVoices: true},
  {engine: "zonos3", label: "ZONOS3-Mini", copiesVoices: true, describesVoices: false},
];
const STOCK_VOICES = {velvet: [{id: "alba", label: "Alba (English)", language: "en"}, {id: "anna", label: "Anna (English)", language: "en"}],
  zonos3: [{id: "default_a", label: "Anna", language: "en"}]};
const SAVED_VOICES = [{id: "clone:calm man", label: "calm man", engines: ["chatterbox", "velvet", "zonos3"]},
  {id: "clone:mum", label: "mum", engines: ["chatterbox", "zonos3"]}];

test("the speech model menu offers VelvetVoice between Qwen3-TTS and ZONOS3-Mini, in the order the server lists them", () => {
  assert.deepEqual(listSpeechModels(SPEECH_MODELS).map((choice) => choice.label),
    ["Kokoro and Pocket TTS (the usual voices)", "Chatterbox", "Qwen3-TTS", "VelvetVoice", "ZONOS3-Mini"]);
});

test("a project whose voice is velvet:alba is on VelvetVoice, and choosing VelvetVoice starts with its first voice", () => {
  assert.equal(findVoiceModel("velvet:alba", SPEECH_MODELS), "velvet");
  assert.equal(findVoiceModel("velvet:clone:calm man", SPEECH_MODELS), "velvet");
  assert.equal(findFirstVoice("velvet", STOCK_VOICES, SAVED_VOICES), "velvet:alba");
});

test("VelvetVoice lists its own voices, then each saved sound it can copy, and no sound it cannot", () => {
  assert.deepEqual(listModelVoices("velvet", STOCK_VOICES, SAVED_VOICES), [
    {value: "velvet:alba", label: "Alba (English)"}, {value: "velvet:anna", label: "Anna (English)"},
    {value: "velvet:clone:calm man", label: "Copy of calm man"}]);
});

test("only VelvetVoice offers the box that makes a voice from a sentence, and it copies sounds as well", () => {
  assert.deepEqual(SPEECH_MODELS.filter((model) => canDescribeVoices(model.engine, SPEECH_MODELS)).map((model) => model.engine), ["velvet"]);
  assert.equal(canDescribeVoices("", SPEECH_MODELS), false, "the usual voices make none");
  assert.equal(canDescribeVoices("velvet", undefined), false, "a server that lists no models offers none");
  assert.equal(canCopyVoices("velvet", SPEECH_MODELS), true);
});

test("the draft voice choice is Kokoro, the default, and VelvetVoice when the server offers it and the project speaks English", () => {
  assert.equal(DEFAULT_DRAFT_VOICE, "kokoro");
  assert.deepEqual(listDraftVoices(SPEECH_MODELS, "en"), [{value: "kokoro", label: "Kokoro"}, {value: "velvet", label: "VelvetVoice"}]);
  assert.deepEqual(listDraftVoices(SPEECH_MODELS, "de"), [{value: "kokoro", label: "Kokoro"}], "VelvetVoice speaks English only");
  assert.deepEqual(listDraftVoices(SPEECH_MODELS.filter((model) => model.engine !== "velvet"), "en"), [{value: "kokoro", label: "Kokoro"}],
    "a server without VelvetVoice offers Kokoro alone");
  assert.deepEqual(listDraftVoices(undefined, "en"), [{value: "kokoro", label: "Kokoro"}]);
});

// api_client.js calls `fetch` with a relative address; the test answers it and keeps what it was asked.
async function askApi(call, answer = {}) {
  const asked = [];
  const savedFetch = globalThis.fetch;
  globalThis.fetch = async (address, options) => {
    asked.push({address, method: options.method, body: options.body === undefined ? undefined : JSON.parse(options.body)});
    return {ok: true, status: 200, json: async () => answer};
  };
  try {
    await call();
  } finally {
    globalThis.fetch = savedFetch;
  }
  return asked;
}

test("a voice is described to the studio with the project it is spoken in, its name and its sentence", async () => {
  const asked = await askApi(() => api.describeVoice("my-video", "calm man", "A calm older man, slow and warm."));

  assert.deepEqual(asked, [{address: "api/voices/describe", method: "POST",
    body: {folder: "my-video", name: "calm man", description: "A calm older man, slow and warm."}}]);
});

test("the fast preview is started with the draft voice, Kokoro unless another is chosen, and with the scene when one is named", async () => {
  const kokoro = await askApi(() => api.startPreview("my-video"));
  const velvet = await askApi(() => api.startPreview("my-video", "", "velvet"));
  const oneScene = await askApi(() => api.startPreview("my-video", "scene-2", "velvet"));

  assert.deepEqual(kokoro.map((call) => call.body), [{draftVoice: "kokoro"}]);
  assert.deepEqual(velvet.map((call) => call.body), [{draftVoice: "velvet"}]);
  assert.deepEqual(oneScene.map((call) => call.body), [{sceneId: "scene-2", draftVoice: "velvet"}]);
  assert.equal(kokoro[0].address, "api/projects/my-video/preview-video");
});
