// The English narrator voices the page offers, for the Voice tab's menu (SceneDetails.jsx) and for the agent's tools
// (webmcp_tools.js): each is [the value a project keeps in `voice`, the words the page shows]. "" keeps the face's own voice,
// or the usual narrator with no face.
//
// Pocket TTS offers Jean and the owner's own voice (copied from his recording, female-me), nothing else: the owner heard
// Pocket TTS's Alba and Marius and rejected them (docs/voice-models.md). Kokoro's voices stay in the list for the videos that
// already use them.
export const POCKET_VOICES = [["pocket-jean", "Jean (Pocket TTS)"],
  ["pocket-copy", "Your voice (female-me)"]];

// Chatterbox copying the owner's recording (female-me): the owner heard its sample at 1.25 with no effect and chose it for a
// video ("use it without this extra effect ... exactly how you send it the sample").
export const CHATTERBOX_COPY_VOICE = "chatterbox-copy";
export const CHATTERBOX_VOICES = [[CHATTERBOX_COPY_VOICE, "Your voice (Chatterbox, female-me)"]];

// How fast a Pocket TTS voice speaks, the pitch kept. A project keeps it inside its voice: `pocket-copy@1.3`. A voice with no
// `@` speaks at its own default: the owner asked for his voice faster than the model's pace, twice, so it starts at 1.25
// (the settings' `cloneSpeed`, src/config.py).
export const VOICE_SPEEDS = [[1, "Normal"], [1.15, "A bit faster (1.15)"], [1.25, "Faster (1.25)"]];
const DEFAULT_VOICE_SPEED = {"pocket-copy": 1.25, [CHATTERBOX_COPY_VOICE]: 1.25};

// The owner's own voice speaks through "broadcast": he rejected the nine character effects on it, asked for effects that make
// it more pleasant to hear, and chose this polish. Choosing the voice sets it; the Voice tab's effect menu can change it after.
export const OWN_VOICE = "pocket-copy";
export const OWN_VOICE_EFFECT = "broadcast";

// Does the voice take a speed of its own (a Pocket TTS voice, or the owner's voice copied by Chatterbox)?
export function hasVoiceSpeed(voice) {
  const base = String(voice || "").split("@")[0];
  return base.startsWith("pocket-") || base === CHATTERBOX_COPY_VOICE;
}

// Give me a project's voice as its menu choice and its speed: "pocket-copy@1.3" is {voice: "pocket-copy", speed: 1.3}.
export function splitVoiceSpeed(voice) {
  const [base, text] = String(voice || "").split("@");
  const speed = text === undefined ? (DEFAULT_VOICE_SPEED[base] || 1) : Number(text);
  return {voice: base, speed: Number.isFinite(speed) && speed > 0 ? speed : 1};
}

// Give me the voice a project keeps for a menu choice and a speed; the voice's own default speed is kept as no `@` at all.
export function joinVoiceSpeed(voice, speed) {
  return !hasVoiceSpeed(voice) || speed === (DEFAULT_VOICE_SPEED[voice] || 1) ? voice : `${voice}@${speed}`;
}

export const ENGLISH_VOICES = [["", "The face's own voice"], ["owner-nano", "Owner's own voice (Nano, slow to make)"],
  ...POCKET_VOICES, ...CHATTERBOX_VOICES,
  ["am_adam", "Adam, American man"], ["am_echo", "Echo, American man"], ["am_eric", "Eric, American man"],
  ["am_fenrir", "Fenrir, American man"], ["am_liam", "Liam, American man"], ["am_michael", "Michael, American man"],
  ["am_onyx", "Onyx, American man"], ["am_puck", "Puck, American man"],
  ["bm_daniel", "Daniel, British man"], ["bm_fable", "Fable, British man"], ["bm_george", "George, British man"],
  ["bm_lewis", "Lewis, British man"],
  ["af_alloy", "Alloy, American woman"], ["af_aoede", "Aoede, American woman"], ["af_bella", "Bella, American woman"],
  ["af_heart", "Heart, American woman"], ["af_jessica", "Jessica, American woman"], ["af_kore", "Kore, American woman"],
  ["af_nicole", "Nicole, American woman"], ["af_nova", "Nova, American woman"], ["af_river", "River, American woman"],
  ["af_sarah", "Sarah, American woman"], ["af_sky", "Sky, American woman"],
  ["bf_alice", "Alice, British woman"], ["bf_emma", "Emma, British woman"], ["bf_isabella", "Isabella, British woman"],
  ["bf_lily", "Lily, British woman"]];

// Give me the speeds the page offers for a project's voice, as {value, label}; a speed the project holds that the list lacks
// (an agent set 1.2) is added, so the menu shows what is set.
export function listVoiceSpeeds(voice) {
  const held = splitVoiceSpeed(voice).speed;
  const speeds = VOICE_SPEEDS.some(([speed]) => speed === held) ? VOICE_SPEEDS : [...VOICE_SPEEDS, [held, String(held)]];
  return speeds.map(([speed, label]) => ({value: String(speed), label}));
}

// The speech models beside Kokoro and Pocket TTS (the server's catalogue lists them as `speechModels`): a project names one in
// front of its voice, `zonos3:<voice>`, `velvet:<voice>`, `chatterbox:clone:<name>`. A voice with no model in front of it is
// spoken by the usual model of its kind (Kokoro, Pocket TTS, Chatterbox's copy of the owner's voice).
export const USUAL_MODEL = "";
const USUAL_MODEL_LABEL = "Kokoro and Pocket TTS (the usual voices)";
const OWN_CHATTERBOX_LABEL = "Chatterbox's own voice";   // `chatterbox:` with no voice after it: no sound is copied

// Give me the speech model a project's voice names (`zonos3` for `zonos3:default_...`), or "" for a voice of the usual models.
export function findVoiceModel(voice, speechModels) {
  const [model] = String(voice || "").split(":", 1);
  return String(voice || "").includes(":") && (speechModels || []).some((one) => one.engine === model) ? model : USUAL_MODEL;
}

// Give me the choices of the speech model menu, as {value, label}: the usual models first, then each model the server lists.
export function listSpeechModels(speechModels) {
  return [{value: USUAL_MODEL, label: USUAL_MODEL_LABEL}, ...(speechModels || []).map((model) => ({value: model.engine, label: model.label}))];
}

// Give me whether `model` can copy a voice from a sound.
export function canCopyVoices(model, speechModels) {
  return (speechModels || []).some((one) => one.engine === model && one.copiesVoices);
}

// Give me whether `model` can make a new voice from a sentence describing it (the server's `describesVoices`: VelvetVoice).
export function canDescribeVoices(model, speechModels) {
  return (speechModels || []).some((one) => one.engine === model && one.describesVoices);
}

// The voice the Fast preview speaks in: VelvetVoice's Jane (the default for English, the owner's choice: "Make the velvet jane
// default for drafting for any video") or Kokoro (the fast voice at the final voice's pace, and the only one for other languages).
// The value is the engine's name, which the server reads as `draftVoice`.
const VELVET_ENGINE = "velvet";
const KOKORO_ENGINE = "kokoro";
export const DEFAULT_DRAFT_VOICE = VELVET_ENGINE;
const ENGLISH = "en";

// Give me the draft voices the Fast preview offers, as {value, label}: Kokoro always, and VelvetVoice when the server lists it and the
// project is in English, which is the only language it speaks. One choice is no choice: the dialog shows the menu for two.
export function listDraftVoices(speechModels, language) {
  const kokoro = {value: KOKORO_ENGINE, label: "Kokoro"};
  const velvet = (speechModels || []).find((model) => model.engine === VELVET_ENGINE);
  return velvet && language === ENGLISH ? [{value: VELVET_ENGINE, label: velvet.label}, kokoro] : [kokoro];
}

// Give me the voices `model` offers, as {value, label}, each value written with the model in front: its own stock voices
// (`stockVoices` by model), then each saved sound the model can copy (`savedVoices`: {id, label, engines}), labelled "Copy of
// <name>". Chatterbox has no voices of its own: its own voice comes first, and sounds to copy after it.
export function listModelVoices(model, stockVoices, savedVoices) {
  const own = model === "chatterbox" ? [{value: `${model}:`, label: OWN_CHATTERBOX_LABEL}] : [];
  const stock = ((stockVoices || {})[model] || []).map((voice) => ({value: `${model}:${voice.id}`, label: voice.label}));
  const copies = (savedVoices || []).filter((voice) => voice.engines.includes(model))
    .map((voice) => ({value: `${model}:${voice.id}`, label: `Copy of ${voice.label}`}));
  return [...own, ...stock, ...copies];
}

// Give me the voice a project keeps when its speech model is changed to `model`: the model's first voice; for the usual
// models the face's own voice ("").
export function findFirstVoice(model, stockVoices, savedVoices) {
  return model === USUAL_MODEL ? "" : listModelVoices(model, stockVoices, savedVoices)[0]?.value ?? "";
}

// Give me the voices a project can choose as its narrator, as {value, label}: with no face in any scene the face's own voice
// is not one of them, the usual narrator's voice stands in its place.
export function listNarratorVoices(hasFace) {
  const [, ...others] = ENGLISH_VOICES;
  return [hasFace ? ENGLISH_VOICES[0] : ["", "The usual narrator's voice"], ...others].map(([value, label]) => ({value, label}));
}
