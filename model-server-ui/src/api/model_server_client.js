// The client of the model server: one function for each thing the server offers. The page only calls "./api/v1/...";
// the container's nginx (or Vite's dev server) passes "/api" on to the model server, so the page never needs its address.
//
// Every function takes `{signal}` (an AbortSignal, so a Stop button can end the request) and throws a ModelServerError
// when the server answers with an error, does not answer, or the request was stopped.

const API_ROOT = "./api/v1";
const PICTURE_FILE_NAME = "picture.png";      // the server treats a multipart part as a file only when it has a file name
const AUDIO_FILE_NAME = "narration.wav";
const RECORDING_FILE_NAME = "recording.webm";
export const PRESENTER_PROMPT = "The face speaks the audio, looking at the camera.";

export class ModelServerError extends Error {
  constructor({status, type, message}) {
    super(message);
    this.name = "ModelServerError";
    this.status = status;   // the HTTP status, or 0 when nothing answered or the request was stopped
    this.type = type;       // the server's error type, or "unreachable", "stopped" or "bad_reply"
  }
}

// Give me the ModelServerError a failed answer stands for: the server's own JSON error when it sent one, else an error that
// says the model server did not answer (the proxy sends 502 or 504 with a web page, not JSON).
export async function readErrorReply(response) {
  const text = await response.text();
  let reply = null;
  try {
    reply = JSON.parse(text);
  } catch {
    reply = null;
  }
  if (reply && reply.error && typeof reply.error === "object") {
    return new ModelServerError({status: response.status, type: reply.error.type ?? "server_error", message: reply.error.message ?? ""});
  }
  return new ModelServerError({status: response.status, type: "unreachable", message: text.slice(0, 200)});
}

async function send(path, {method = "GET", json, form, signal} = {}) {
  const init = {method, signal};
  if (json !== undefined) {
    init.headers = {"Content-Type": "application/json"};
    init.body = JSON.stringify(json);
  } else if (form) {
    init.body = form;
  }
  let response;
  try {
    response = await fetch(`${API_ROOT}${path}`, init);
  } catch (error) {
    if (error && error.name === "AbortError") {
      throw new ModelServerError({status: 0, type: "stopped", message: "The request was stopped."});
    }
    throw new ModelServerError({status: 0, type: "unreachable", message: String(error && error.message ? error.message : error)});
  }
  if (!response.ok) {
    throw await readErrorReply(response);
  }
  return response;
}

async function readJson(response) {
  try {
    return await response.json();
  } catch {
    throw new ModelServerError({status: response.status, type: "unreachable", message: "The answer was not JSON."});
  }
}

// Give me a Blob for a PNG the server sent as base64 text.
export function decodeBase64Png(base64) {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  return new Blob([bytes], {type: "image/png"});
}

// Give me the form a picture goes in. A part without a file name is not a file to the server, so the name is always set.
export function buildPictureForm({image, fields = {}}) {
  const form = new FormData();
  form.append("image", image, PICTURE_FILE_NAME);
  for (const [name, value] of Object.entries(fields)) {
    if (value !== undefined && value !== null && value !== "") {
      form.append(name, String(value));
    }
  }
  return form;
}

function readPictureReply(reply) {
  const data = Array.isArray(reply.data) ? reply.data[0] : reply;
  const base64 = data && data.b64_json;
  if (!base64) {
    throw new ModelServerError({status: 200, type: "bad_reply", message: "The server sent no picture."});
  }
  return decodeBase64Png(base64);
}

// ---- models --------------------------------------------------------------------------------------------------------

// Give me every model the server lists. With `includeMissing`, models that are not installed come too, marked
// `installed: false`. An older server that lists only installed models and sends no `installed` field gives `installed: true`.
export async function listModels({includeMissing = false, signal} = {}) {
  const response = await send(includeMissing ? "/models?installed=all" : "/models", {signal});
  const reply = await readJson(response);
  return (reply.data ?? []).map((model) => ({installed: true, loaded: null, memory_control: null, ...model}));
}

export async function getModel(id, {signal} = {}) {
  const response = await send(`/models/${encodeURIComponent(id)}`, {signal});
  return readJson(response);
}

// Load a model into memory (`loaded: true`; `keepOthers: false` first frees the other models of its kind) or free it.
export async function setModelLoaded(id, {loaded, keepOthers = false, signal}) {
  const body = loaded ? {loaded: true, keep_others: keepOthers} : {loaded: false};
  const response = await send(`/models/${encodeURIComponent(id)}`, {method: "PATCH", json: body, signal});
  return readJson(response);
}

// ---- sound ---------------------------------------------------------------------------------------------------------

// Give me the WAV Blob of a spoken text. `body` holds model (the engine), voice, input, language and the optional settings.
export async function speak(body, {signal} = {}) {
  const response = await send("/audio/speech", {method: "POST", json: {...body, response_format: "wav"}, signal});
  return response.blob();
}

export async function listVoices({signal} = {}) {
  const response = await send("/voices", {signal});
  return (await readJson(response)).data ?? [];
}

// Save a voice under a name, from a recording or from a description. Gives `{id}` ("clone:<name>").
export async function saveVoice({name, file, description, signal}) {
  const form = new FormData();
  form.append("name", name);
  if (file) {
    form.append("file", file, file.name || AUDIO_FILE_NAME);
  }
  if (description) {
    form.append("description", description);
  }
  const response = await send("/voices", {method: "POST", form, signal});
  return readJson(response);
}

// Give me the text of a recording. With `withWordTimes` the answer also holds the start and end second of every word.
export async function transcribe({file, language = "", withWordTimes = false, signal}) {
  const form = new FormData();
  form.append("file", file, file.name || RECORDING_FILE_NAME);
  form.append("language", language);
  if (withWordTimes) {
    form.append("words", "1");
  }
  const response = await send("/audio/transcriptions", {method: "POST", form, signal});
  return readJson(response);
}

export async function makeMusic({model, input, seconds, signal}) {
  const response = await send("/audio/music", {method: "POST", json: {model, input, seconds}, signal});
  return response.blob();
}

// ---- pictures ------------------------------------------------------------------------------------------------------

// Give me the PNG Blob of a drawn picture. `size` is "1024x1024"; seed, steps and guidance are left out when empty.
export async function drawPicture({model, prompt, size, seed, steps, guidance, signal}) {
  const json = {model, prompt, n: 1, size};
  for (const [name, value] of Object.entries({seed, steps, guidance})) {
    if (value !== undefined && value !== null && value !== "") {
      json[name] = Number(value);
    }
  }
  const response = await send("/images/generations", {method: "POST", json, signal});
  return readPictureReply(await readJson(response));
}

// The most reference pictures one drawing takes (the server's MAX_REFERENCE_PICTURES).
export const MAX_REFERENCE_PICTURES = 4;

// Give me the PNG Blob of a picture drawn from words and reference pictures (OpenAI's edits shape: `image[]` parts), for a
// model whose details say `takes_reference_pictures`.
export async function drawFromPictures({model, prompt, size, seed, steps, guidance, pictureList, signal}) {
  const form = new FormData();
  for (const [name, value] of Object.entries({model, prompt, size, seed, steps, guidance})) {
    if (value !== undefined && value !== null && value !== "") {
      form.append(name, String(value));
    }
  }
  pictureList.forEach((picture, index) => form.append("image[]", picture, picture.name || `reference-${index + 1}.png`));
  const response = await send("/images/edits", {method: "POST", form, signal});
  return readPictureReply(await readJson(response));
}

// Give me the PNG Blob of a picture with its background made clear.
export async function removeBackground({image, model, signal}) {
  const response = await send("/images/background-removal", {method: "POST", form: buildPictureForm({image, fields: {model}}), signal});
  return readPictureReply(await readJson(response));
}

// Give me the places a sentence names in a picture: `{model, points: [{label, x, y}]}`, in the picture's own pixels.
export async function findPoints({image, prompt, model, signal}) {
  const response = await send("/images/points", {method: "POST", form: buildPictureForm({image, fields: {prompt, model}}), signal});
  const reply = await readJson(response);
  return {model: reply.model, points: reply.data ?? []};
}

// Give me the SVG text a picture is redrawn as: `{model, svg}`.
export async function drawSvg({image, model, signal}) {
  const response = await send("/images/svg", {method: "POST", form: buildPictureForm({image, fields: {model}}), signal});
  const reply = await readJson(response);
  const svg = reply.data && reply.data[0] && reply.data[0].svg;
  if (!svg) {
    throw new ModelServerError({status: 200, type: "bad_reply", message: "The server sent no drawing."});
  }
  return {model: reply.model, svg};
}

// ---- presenter clips -----------------------------------------------------------------------------------------------

export async function startPresenterClip({face, audio, signal}) {
  const form = new FormData();
  form.append("input_reference", face, PICTURE_FILE_NAME);
  form.append("audio", audio, audio.name || AUDIO_FILE_NAME);
  form.append("prompt", PRESENTER_PROMPT);
  const response = await send("/videos", {method: "POST", form, signal});
  return readJson(response);
}

export async function getVideoJob(id, {signal} = {}) {
  const response = await send(`/videos/${encodeURIComponent(id)}`, {signal});
  return readJson(response);
}

// The server hands a finished clip out once: a second fetch answers 404.
export async function fetchVideoClip(id, {signal} = {}) {
  const response = await send(`/videos/${encodeURIComponent(id)}/content`, {signal});
  return response.blob();
}
