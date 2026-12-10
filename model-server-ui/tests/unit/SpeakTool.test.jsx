import {screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {SpeakTool} from "../../src/tools/SpeakTool.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {renderInApp} from "./render.jsx";

const speechCalls = (callList) => callList.filter((call) => call.path === "/audio/speech");

describe("the Speak text tool", () => {
  it("keeps Run off until there is a voice and a text", async () => {
    installFakeFetch();
    renderInApp(<SpeakTool />);
    const user = userEvent.setup();
    const run = await screen.findByRole("button", {name: "Run"});
    await waitFor(() => expect(screen.getByRole("button", {name: "Voice engine: Kokoro-82M"})).toBeTruthy());
    expect(run.disabled).toBe(true);
    await user.type(screen.getByRole("textbox", {name: "Voice"}), "af_heart");
    expect(run.disabled).toBe(true);
    await user.type(screen.getByRole("textbox", {name: "Text"}), "Hello from the workbench.");
    expect(run.disabled).toBe(false);
    expect(screen.getByText("25 characters")).toBeTruthy();
  });

  it("asks for the line with the engine, voice, text and language, and shows the sound with its player and download", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<SpeakTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Voice engine: Kokoro-82M"});
    await user.type(screen.getByRole("textbox", {name: "Voice"}), "af_heart");
    await user.type(screen.getByRole("textbox", {name: "Text"}), "Hello from the workbench.");
    await user.click(screen.getByRole("button", {name: "Run"}));
    const result = await screen.findByRole("heading", {name: "Spoken text"});
    expect(result).toBeTruthy();
    expect(JSON.parse(speechCalls(callList)[0].bodyText)).toEqual({
      model: "kokoro", voice: "af_heart", input: "Hello from the workbench.", language: "en", speed: 1, response_format: "wav"});
    expect(screen.getByRole("button", {name: "Play"})).toBeTruthy();
    expect(screen.getByRole("slider", {name: "Playback position"})).toBeTruthy();
    expect(screen.getByRole("link", {name: "Download .wav"}).getAttribute("download")).toBe("kokoro-af_heart.wav");
    expect(screen.getByRole("button", {name: "Use as narration for a presenter clip"})).toBeTruthy();
  });

  it("offers the voices of the chosen engine as a list, the saved ones under their own heading", async () => {
    installFakeFetch();
    renderInApp(<SpeakTool />);
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", {name: /^Voice engine:/}));
    await user.click(await screen.findByRole("option", {name: /Chatterbox/}));
    await waitFor(() => expect(document.getElementById("speak-voice").getAttribute("aria-haspopup")).toBe("listbox"));
    await user.click(document.getElementById("speak-voice"));
    expect(await screen.findByText("Saved voices")).toBeTruthy();
    expect(screen.getByRole("option", {name: "owner-game"})).toBeTruthy();
  });

  it("sends the mood, the seed and the Chatterbox settings only when they are set, and the Chatterbox ones only for Chatterbox", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<SpeakTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Voice engine: Kokoro-82M"});
    await user.click(screen.getByRole("button", {name: "More settings"}));
    expect(screen.queryByRole("textbox", {name: "Exaggeration"})).toBeNull();
    await user.type(await screen.findByRole("textbox", {name: "Mood"}), "calm");
    await user.type(await screen.findByRole("textbox", {name: "Seed"}), "42");
    await user.type(screen.getByRole("textbox", {name: "Voice"}), "af_heart");
    await user.type(screen.getByRole("textbox", {name: "Text"}), "Hi");
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("heading", {name: "Spoken text"});
    expect(JSON.parse(speechCalls(callList)[0].bodyText)).toMatchObject({instructions: "calm", seed: 42});
    expect(JSON.parse(speechCalls(callList)[0].bodyText)).not.toHaveProperty("exaggeration");
  });

  it("shows the server's refusal under the form in plain words, marks the voice field, and shows no result", async () => {
    installFakeFetch({failures: {"POST /v1/audio/speech": {status: 400, body: JSON.stringify({error: {type: "invalid_request_error", message: "voice 'x' is not a voice of kokoro"}})}}});
    renderInApp(<SpeakTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Voice engine: Kokoro-82M"});
    await user.type(screen.getByRole("textbox", {name: "Voice"}), "x");
    await user.type(screen.getByRole("textbox", {name: "Text"}), "Hi");
    await user.click(screen.getByRole("button", {name: "Run"}));
    expect((await screen.findByRole("alert")).textContent).toContain("The server refused the request: voice 'x' is not a voice of kokoro.");
    expect(screen.getByRole("textbox", {name: "Voice"}).getAttribute("aria-invalid")).toBe("true");
    expect(screen.queryByRole("heading", {name: "Spoken text"})).toBeNull();
  });

  it("says nothing about errors while all works", async () => {
    installFakeFetch();
    renderInApp(<SpeakTool />);
    await screen.findByRole("button", {name: "Voice engine: Kokoro-82M"});
    expect(screen.queryByRole("alert")).toBeNull();
  });
});
