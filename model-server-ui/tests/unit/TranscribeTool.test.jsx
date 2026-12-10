import {fireEvent, screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {findCurrentWordIndex, TranscribeTool} from "../../src/tools/TranscribeTool.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {makeFile, renderInApp} from "./render.jsx";

describe("the Write down a recording tool", () => {
  it("keeps Run off until a recording is given, then sends it with its language and the word times", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<TranscribeTool />);
    const user = userEvent.setup();
    const run = await screen.findByRole("button", {name: "Run"});
    expect(run.disabled).toBe(true);
    await user.upload(document.getElementById("transcribe-file"), makeFile("hello.wav", "audio/wav"));
    expect(run.disabled).toBe(false);
    await user.click(run);
    expect((await screen.findByTestId("transcript")).textContent).toBe("Hello from the Workbench.");
    const body = callList.find((call) => call.path === "/audio/transcriptions").bodyText;
    expect(body).toContain("name=\"file\"; filename=\"hello.wav\"");
    expect(body).toContain("name=\"language\"\n");
    expect(body).toContain("name=\"words\"\n1");
  });

  it("shows the time of every word, and a tap on a word jumps the recording there", async () => {
    installFakeFetch();
    renderInApp(<TranscribeTool />);
    const user = userEvent.setup();
    await user.upload(document.getElementById("transcribe-file"), makeFile("hello.wav", "audio/wav"));
    await user.click(screen.getByRole("button", {name: "Run"}));
    const word = await screen.findByRole("button", {name: "Workbench., at 0.64 seconds"});
    await user.click(word);
    expect(document.querySelector("audio").currentTime).toBe(0.64);
  });

  // The defect: the page crashed on the first time update of a playing recording, because the update read the audio element
  // after React had cleared it. The fix reads the time before the state update.
  it("marks the word being said while the recording plays defect", async () => {
    installFakeFetch();
    renderInApp(<TranscribeTool />);
    const user = userEvent.setup();
    await user.upload(document.getElementById("transcribe-file"), makeFile("hello.wav", "audio/wav"));
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("button", {name: "from, at 0.32 seconds"});
    const audio = document.querySelector("audio");
    audio.currentTime = 0.4;
    fireEvent.timeUpdate(audio);
    await waitFor(() => expect(screen.getByRole("button", {name: "from, at 0.32 seconds"}).hasAttribute("data-current")).toBe(true));
    expect(screen.getByRole("button", {name: "Hello, at 0.00 seconds"}).hasAttribute("data-current")).toBe(false);
  });

  it("shows only the text when the word times switch is off", async () => {
    installFakeFetch();
    renderInApp(<TranscribeTool />);
    const user = userEvent.setup();
    await user.upload(document.getElementById("transcribe-file"), makeFile("hello.wav", "audio/wav"));
    await user.click(screen.getByRole("switch", {name: "Word times"}));
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByTestId("transcript");
    expect(screen.queryByLabelText("Words with their start time")).toBeNull();
  });

  it("finds the word at a second, and none outside the words", () => {
    const words = [{word: "a", start: 0, end: 0.5}, {word: "b", start: 0.5, end: 1}];
    expect([findCurrentWordIndex(words, 0), findCurrentWordIndex(words, 0.5), findCurrentWordIndex(words, 1.2)]).toEqual([0, 1, -1]);
  });
});
