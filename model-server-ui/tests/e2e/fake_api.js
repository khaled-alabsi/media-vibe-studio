// The answers of a stand-in model server, with no browser and no network in it: `handle({method, path, search, bodyText})` gives
// `{status, contentType, body}`. The browser tests (fake_model_server.js) and the stub server for developing the page by hand
// (stub_server.mjs) both use it. The answers are saved from the live server (models.json, model_facts.json, voices.json, speech.wav,
// transcription.json) or made by hand (svg_drawing.svg, the points, the video job).
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";

const FIXTURE_DIR = path.join(path.dirname(fileURLToPath(import.meta.url)), "fixtures");
const readFixture = (name) => fs.readFileSync(path.join(FIXTURE_DIR, name));
const readJsonFixture = (name) => JSON.parse(readFixture(name).toString("utf8"));

export const FIXTURE_PATH_DICT = {
  picture: path.join(FIXTURE_DIR, "picture.png"),
  speech: path.join(FIXTURE_DIR, "speech.wav"),
  clip: path.join(FIXTURE_DIR, "clip.mp4"),
};

// The live server has no picture model and only one music model installed, and lists no model that is installed but cannot run
// here. So the stand-in makes two models ready to run (the picture tool and a second music model then have something to pick) and
// one model installed that cannot run (it keeps the reason the live server gives for it).
export const DEFAULT_READY_ID_LIST = ["zimage", "stable-audio-3-small-music"];
export const DEFAULT_CANNOT_RUN_ID_LIST = ["heartmula-3b"];
const NOT_INSTALLED_REASON = "not installed: run `mvs setup-model-server` on the machine that runs the server.";

// Give me the model list as the server answers it (models.json is its real answer to GET /v1/models?installed=all). Changes for the
// tests: `kokoro` starts in memory; the ids in `readyIdList` are installed and can run; the ids in `cannotRunIdList` are installed and
// cannot run; the ids in `missingIdList` and every model of the kinds in `skipKindList` are not installed (this wins over the rest).
export function buildModelList({readyIdList = DEFAULT_READY_ID_LIST, cannotRunIdList = DEFAULT_CANNOT_RUN_ID_LIST, missingIdList = [], skipKindList = []} = {}) {
  return readJsonFixture("models.json").data.map((entry) => {
    const isMissing = missingIdList.includes(entry.id) || skipKindList.includes(entry.kind);
    if (isMissing) {
      return {...entry, installed: false, available: false, unavailable_reason: NOT_INSTALLED_REASON, loaded: null};
    }
    if (cannotRunIdList.includes(entry.id)) {
      return {...entry, installed: true, available: false};
    }
    if (readyIdList.includes(entry.id)) {
      return {...entry, installed: true, available: true, unavailable_reason: null};
    }
    return {...entry, loaded: entry.id === "kokoro" ? true : entry.loaded};
  });
}

// What GET /v1/models/{id} answers: the list entry plus the facts (model_facts.json is the server's real answer for each id).
function buildRecord(entry) {
  return {...entry, ...readJsonFixture("model_facts.json")[entry.id]};
}

const POINTS = {created: 1, model: "molmo3", data: [{label: "left wheel", x: 220, y: 760}, {label: "right wheel", x: 740, y: 770}, {label: "handle", x: 500, y: 180}]};

const json = (body, status = 200) => ({status, contentType: "application/json", body: JSON.stringify(body)});
const bytes = (name, contentType) => ({status: 200, contentType, body: readFixture(name)});
const refuse = (status, type, message) => json({error: {type, message}}, status);

// `failures` maps "METHOD /v1/path" to {status, body, contentType?, repeat?}: that request fails with it (once, unless `repeat`).
export function createFakeApi({failures = {}, modelOptions = {}} = {}) {
  const state = {callList: [], modelList: buildModelList(modelOptions), videoPolls: 0, clipFetched: false};
  const pending = {...failures};

  function patchModel(entry, bodyText) {
    const body = JSON.parse(bodyText || "{}");
    if (typeof body.loaded !== "boolean") {
      return refuse(400, "invalid_request_error", "the body needs a boolean `loaded`");
    }
    if (!entry.installed) {
      return refuse(503, "model_not_installed", `${entry.id} is not installed; run mvs setup-model-server`);
    }
    if (entry.available === false) {
      return refuse(409, "conflict", `${entry.id} cannot run on this machine: ${entry.unavailable_reason}`);
    }
    if (entry.memory_control !== "server") {
      return refuse(409, "conflict", `the server cannot control ${entry.id}`);
    }
    const unloaded = [];
    if (body.loaded && !body.keep_others) {
      for (const other of state.modelList) {
        if (other.kind === entry.kind && other.id !== entry.id && other.loaded) {
          other.loaded = false;
          unloaded.push(other.id);
        }
      }
    }
    entry.loaded = body.loaded;
    return json({...buildRecord(entry), unloaded});
  }

  function answer({method, path: apiPath, search, bodyText}) {
    if (method === "GET" && apiPath === "/models") {
      const wantsAll = new URLSearchParams(search).get("installed") === "all";
      return json({object: "list", data: state.modelList.filter((entry) => wantsAll || entry.installed)});
    }
    const modelMatch = apiPath.match(/^\/models\/([^/]+)$/);
    if (modelMatch) {
      const entry = state.modelList.find((candidate) => candidate.id === decodeURIComponent(modelMatch[1]));
      if (!entry) {
        return refuse(404, "model_not_found", `no model named ${modelMatch[1]}`);
      }
      if (method === "GET") {
        return json(buildRecord(entry));
      }
      if (method === "PATCH") {
        return patchModel(entry, bodyText);
      }
    }
    if (method === "GET" && apiPath === "/voices") {
      return json(readJsonFixture("voices.json"));
    }
    if (method === "POST" && apiPath === "/voices") {
      return json({id: "clone:new-voice"});
    }
    if (method === "POST" && (apiPath === "/audio/speech" || apiPath === "/audio/music")) {
      return bytes("speech.wav", "audio/wav");
    }
    if (method === "POST" && apiPath === "/audio/transcriptions") {
      const reply = readJsonFixture("transcription.json");
      return json(bodyText.includes("name=\"words\"") ? reply : {text: reply.text});
    }
    if (method === "POST" && ["/images/generations", "/images/edits", "/images/background-removal"].includes(apiPath)) {
      return json({created: 1, data: [{b64_json: readFixture("picture.png").toString("base64")}]});
    }
    if (method === "POST" && apiPath === "/images/points") {
      return json(POINTS);
    }
    if (method === "POST" && apiPath === "/images/svg") {
      return json({created: 1, model: "unlimited-svg", data: [{svg: readFixture("svg_drawing.svg").toString("utf8")}]});
    }
    if (method === "POST" && apiPath === "/videos") {
      state.videoPolls = 0;
      state.clipFetched = false;
      return json({id: "video_1", object: "video", model: "flashhead", status: "in_progress"});
    }
    if (method === "GET" && apiPath === "/videos/video_1") {
      state.videoPolls += 1;
      return json({id: "video_1", object: "video", model: "flashhead", status: state.videoPolls >= 2 ? "completed" : "in_progress"});
    }
    if (method === "GET" && apiPath === "/videos/video_1/content") {
      if (state.clipFetched) {
        return refuse(404, "not_found", "the clip was already fetched");
      }
      state.clipFetched = true;
      return bytes("clip.mp4", "video/mp4");
    }
    return refuse(404, "not_found", `no route for ${method} ${apiPath}`);
  }

  function handle({method, path: apiPath, search = "", bodyText = ""}) {
    const key = `${method} /v1${apiPath}`;
    state.callList.push({key, search, bodyText});
    const failure = pending[key];
    if (failure) {
      if (!failure.repeat) {
        delete pending[key];
      }
      return {status: failure.status, contentType: failure.contentType ?? "application/json", body: failure.body ?? ""};
    }
    return answer({method, path: apiPath, search, bodyText});
  }

  return {state, handle};
}
