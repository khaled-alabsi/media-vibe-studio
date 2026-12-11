import {describe, expect, it} from "vitest";
import * as client from "../../src/api/model_server_client.js";
import {installFakeFetch} from "./fake_fetch.js";
import {makeFile} from "./render.jsx";

describe("the model server client", () => {
  it("lists the installed models, and every model with includeMissing", async () => {
    const {callList} = installFakeFetch();
    const installed = await client.listModels();
    const everything = await client.listModels({includeMissing: true});
    expect(callList.map((call) => call.path)).toEqual(["/models", "/models"]);
    expect(everything.length).toBeGreaterThan(installed.length);
    expect(installed.every((model) => model.installed === true)).toBe(true);
    expect(everything.filter((model) => model.installed === false).map((model) => model.id)).toEqual(["iris", "klein", "sdxs", "ideogram", "magenta-realtime-2-small", "stable-audio-3-medium"]);
  });

  it("gives installed true and loaded null for a model of an older server that sends neither", async () => {
    globalThis.fetch = async () => new Response(JSON.stringify({object: "list", data: [{id: "kokoro", kind: "speech"}]}), {status: 200});
    const [model] = await client.listModels();
    expect(model).toMatchObject({id: "kokoro", installed: true, loaded: null, memory_control: null});
  });

  it("sends a load with keep_others and a free without it", async () => {
    const {callList} = installFakeFetch();
    await client.setModelLoaded("zimage", {loaded: true, keepOthers: true});
    await client.setModelLoaded("zimage", {loaded: false});
    expect(callList.map((call) => [call.method, call.path, call.bodyText])).toEqual([
      ["PATCH", "/models/zimage", JSON.stringify({loaded: true, keep_others: true})],
      ["PATCH", "/models/zimage", JSON.stringify({loaded: false})],
    ]);
  });

  it("speaks with wav as the response format and gives a Blob", async () => {
    const {callList} = installFakeFetch();
    const blob = await client.speak({model: "kokoro", voice: "af_heart", input: "Hello", language: "en"});
    expect(JSON.parse(callList[0].bodyText)).toEqual({model: "kokoro", voice: "af_heart", input: "Hello", language: "en", response_format: "wav"});
    expect(blob.size).toBeGreaterThan(1000);
  });

  it("sends a picture with a file name, because the server takes a part without one for text", async () => {
    const {callList} = installFakeFetch();
    await client.findPoints({image: new Blob(["x"]), prompt: "the wheels", model: "molmo3"});
    await client.removeBackground({image: new Blob(["x"]), model: "ben3"});
    await client.drawSvg({image: new Blob(["x"]), model: "unlimited-svg"});
    for (const call of callList) {
      expect(call.bodyText).toContain("name=\"image\"; filename=\"picture.png\"");
    }
    expect(callList[0].bodyText).toContain("the wheels");
  });

  it("leaves empty optional fields out of a picture request", async () => {
    const {callList} = installFakeFetch();
    await client.drawPicture({model: "zimage", prompt: "a cup", size: "512x512", seed: "", steps: "", guidance: ""});
    await client.drawPicture({model: "zimage", prompt: "a cup", size: "512x512", seed: "7", steps: 4, guidance: "1.5"});
    expect(JSON.parse(callList[0].bodyText)).toEqual({model: "zimage", prompt: "a cup", n: 1, size: "512x512"});
    expect(JSON.parse(callList[1].bodyText)).toEqual({model: "zimage", prompt: "a cup", n: 1, size: "512x512", seed: 7, steps: 4, guidance: 1.5});
  });

  it("decodes a base64 picture into a PNG Blob", async () => {
    installFakeFetch();
    const blob = await client.drawPicture({model: "zimage", prompt: "a cup", size: "512x512"});
    expect(blob.type).toBe("image/png");
    expect(blob.size).toBeGreaterThan(1000);
    expect(client.decodeBase64Png(btoa("abc")).size).toBe(3);
  });

  it("asks for word times only on request", async () => {
    const {callList} = installFakeFetch();
    const withTimes = await client.transcribe({file: makeFile("a.wav", "audio/wav"), language: "en", withWordTimes: true});
    const plain = await client.transcribe({file: makeFile("a.wav", "audio/wav")});
    expect(callList[0].bodyText).toContain("name=\"words\"\n1");
    expect(callList[1].bodyText).not.toContain("words");
    expect(withTimes.words.length).toBe(4);
    expect(plain.words).toBeUndefined();
  });

  it("saves a voice from a description and from a file", async () => {
    const {callList} = installFakeFetch();
    await client.saveVoice({name: "calm", description: "a calm voice"});
    await client.saveVoice({name: "mine", file: makeFile("me.wav", "audio/wav")});
    expect(callList[0].bodyText).toContain("name=\"description\"\na calm voice");
    expect(callList[1].bodyText).toContain("name=\"file\"; filename=\"me.wav\"");
  });

  it("starts a presenter clip with the fixed prompt and file names, and reads its job and content", async () => {
    const {callList} = installFakeFetch();
    const job = await client.startPresenterClip({face: new Blob(["f"]), audio: new Blob(["a"])});
    expect(job.id).toBe("video_1");
    expect(callList[0].bodyText).toContain("name=\"input_reference\"; filename=\"picture.png\"");
    expect(callList[0].bodyText).toContain("name=\"audio\"; filename=\"narration.wav\"");
    expect(callList[0].bodyText).toContain(client.PRESENTER_PROMPT);
    expect((await client.getVideoJob("video_1")).status).toBe("in_progress");
    expect((await client.fetchVideoClip("video_1")).size).toBeGreaterThan(100);
  });

  it("throws a ModelServerError with the server's status, type and message", async () => {
    installFakeFetch({failures: {"POST /v1/audio/music": {status: 400, body: JSON.stringify({error: {type: "invalid_request_error", message: "seconds must be at most 30"}})}}});
    const error = await client.makeMusic({model: "ace-step", input: "calm", seconds: 999}).catch((caught) => caught);
    expect(error).toBeInstanceOf(client.ModelServerError);
    expect([error.status, error.type, error.message]).toEqual([400, "invalid_request_error", "seconds must be at most 30"]);
  });

  it("calls an answer that is a web page from the proxy 'unreachable'", async () => {
    installFakeFetch({failures: {"GET /v1/voices": {status: 502, contentType: "text/html", body: "<html>Bad Gateway</html>"}}});
    const error = await client.listVoices().catch((caught) => caught);
    expect([error.status, error.type]).toEqual([502, "unreachable"]);
  });

  it("calls a request that was stopped 'stopped', and one that never got an answer 'unreachable'", async () => {
    globalThis.fetch = async () => { throw new DOMException("aborted", "AbortError"); };
    expect((await client.listVoices().catch((caught) => caught)).type).toBe("stopped");
    globalThis.fetch = async () => { throw new TypeError("Failed to fetch"); };
    const error = await client.listVoices().catch((caught) => caught);
    expect([error.status, error.type]).toEqual([0, "unreachable"]);
  });
});
