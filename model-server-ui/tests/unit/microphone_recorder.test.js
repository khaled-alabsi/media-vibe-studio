import {describe, expect, it} from "vitest";
import {createMicrophoneRecorder, describeMicrophoneError} from "../../src/microphone_recorder.js";

function makeFakes() {
  const track = {stopped: false, stop() { this.stopped = true; }};
  const stream = {getTracks: () => [track]};
  class FakeRecorder {
    constructor(given) { this.stream = given; this.state = "inactive"; this.mimeType = "audio/webm"; }
    start() { this.state = "recording"; this.ondataavailable({data: new Blob(["abc"])}); this.ondataavailable({data: new Blob([])}); }
    stop() { this.state = "inactive"; this.onstop(); }
  }
  return {track, stream, FakeRecorder, mediaDevices: {getUserMedia: async () => stream}};
}

describe("recording from the microphone", () => {
  it("records until stopped, gives the recording as a Blob, and lets the microphone go", async () => {
    const {track, FakeRecorder, mediaDevices} = makeFakes();
    const recorder = createMicrophoneRecorder({mediaDevices, MediaRecorderClass: FakeRecorder});
    expect(recorder.isRecording()).toBe(false);
    await recorder.start();
    expect(recorder.isRecording()).toBe(true);
    const blob = await recorder.stop();
    expect(blob.size).toBe(3);
    expect(blob.type).toBe("audio/webm");
    expect(track.stopped).toBe(true);
    expect(recorder.isRecording()).toBe(false);
  });

  it("refuses with a not-supported error where the browser has no microphone", async () => {
    const recorder = createMicrophoneRecorder({mediaDevices: undefined, MediaRecorderClass: undefined});
    await expect(recorder.start()).rejects.toMatchObject({name: "NotSupportedError"});
  });

  it("lets a refused microphone permission through as the browser's own error", async () => {
    const denied = Object.assign(new Error("denied"), {name: "NotAllowedError"});
    const recorder = createMicrophoneRecorder({mediaDevices: {getUserMedia: async () => { throw denied; }}, MediaRecorderClass: class {}});
    await expect(recorder.start()).rejects.toBe(denied);
  });

  it("says in plain words what went wrong with the microphone", () => {
    expect(describeMicrophoneError({name: "NotAllowedError"})).toContain("did not allow the microphone");
    expect(describeMicrophoneError({name: "NotFoundError"})).toContain("No microphone");
    expect(describeMicrophoneError({name: "NotSupportedError"})).toContain("secure address");
    expect(describeMicrophoneError(new Error("boom"))).toBe("The microphone did not start: boom.");
  });
});
