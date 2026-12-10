import {screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {afterEach, describe, expect, it} from "vitest";
import {PresenterTool} from "../../src/tools/PresenterTool.jsx";
import {pollSeam, waitWithSignal} from "../../src/video_job_poller.js";
import {installFakeFetch} from "./fake_fetch.js";
import {makeFile, renderInApp} from "./render.jsx";

afterEach(() => {
  pollSeam.wait = waitWithSignal;
});

async function fillForm(user) {
  await screen.findByRole("button", {name: "Model: SoulX-FlashHead-1.3B (FlashHead-Lite)"});
  await user.upload(document.getElementById("presenter-face"), makeFile("face.png", "image/png"));
  await user.upload(document.getElementById("presenter-audio"), makeFile("talk.wav", "audio/wav"));
}

describe("the Presenter clip tool", () => {
  it("keeps Run off until a face and a narration are given", async () => {
    installFakeFetch();
    renderInApp(<PresenterTool />);
    const user = userEvent.setup();
    const run = await screen.findByRole("button", {name: "Run"});
    await screen.findByRole("button", {name: "Model: SoulX-FlashHead-1.3B (FlashHead-Lite)"});
    await user.upload(document.getElementById("presenter-face"), makeFile("face.png", "image/png"));
    expect(run.disabled).toBe(true);
    await user.upload(document.getElementById("presenter-audio"), makeFile("talk.wav", "audio/wav"));
    expect(run.disabled).toBe(false);
  });

  it("starts the job with the face, the narration and the fixed prompt, asks until it is completed, fetches the clip once and shows it", async () => {
    const {callList} = installFakeFetch();
    pollSeam.wait = () => Promise.resolve();
    renderInApp(<PresenterTool />);
    const user = userEvent.setup();
    await fillForm(user);
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByLabelText("The presenter clip");
    const start = callList.find((call) => call.method === "POST" && call.path === "/videos");
    expect(start.bodyText).toContain("name=\"input_reference\"; filename=\"picture.png\"");
    expect(start.bodyText).toContain("name=\"audio\"; filename=\"talk.wav\"");
    expect(start.bodyText).toContain("The face speaks the audio, looking at the camera.");
    expect(callList.filter((call) => call.path === "/videos/video_1")).toHaveLength(2);
    expect(callList.filter((call) => call.path === "/videos/video_1/content")).toHaveLength(1);
    expect(screen.getByRole("link", {name: "Download .mp4"}).getAttribute("download")).toBe("presenter-clip.mp4");
  });

  it("says what the clip's maker is doing and for how long while it works, and offers Stop", async () => {
    installFakeFetch();
    let release;
    pollSeam.wait = () => new Promise((resolve) => { release = resolve; });
    renderInApp(<PresenterTool />);
    const user = userEvent.setup();
    await fillForm(user);
    await user.click(screen.getByRole("button", {name: "Run"}));
    expect((await screen.findByRole("status", {name: ""})).textContent).toMatch(/^Making the clip, \d+ s so far$/);
    expect(screen.getByRole("button", {name: "Stop"})).toBeTruthy();
    release();
    await screen.findByLabelText("The presenter clip");
  });

  it("shows the server's reason when the job failed, and no clip", async () => {
    installFakeFetch({failures: {"GET /v1/videos/video_1": {status: 200, body: JSON.stringify({id: "video_1", status: "failed", error: "no face found in the picture"})}}});
    pollSeam.wait = () => Promise.resolve();
    renderInApp(<PresenterTool />);
    const user = userEvent.setup();
    await fillForm(user);
    await user.click(screen.getByRole("button", {name: "Run"}));
    expect((await screen.findByRole("alert")).textContent).toBe("The model failed: no face found in the picture.");
    expect(screen.queryByLabelText("The presenter clip")).toBeNull();
  });

  it("says the clip was already fetched when the server answers 404 for the content", async () => {
    installFakeFetch({failures: {"GET /v1/videos/video_1/content": {status: 404, body: JSON.stringify({error: {type: "not_found", message: "gone"}})}}});
    pollSeam.wait = () => Promise.resolve();
    renderInApp(<PresenterTool />);
    const user = userEvent.setup();
    await fillForm(user);
    await user.click(screen.getByRole("button", {name: "Run"}));
    expect((await screen.findByRole("alert")).textContent).toContain("The clip was already fetched");
  });

  it("stops the request when Stop is pressed and says so", async () => {
    installFakeFetch();
    pollSeam.wait = (_ms, signal) => new Promise((_resolve, reject) => signal.addEventListener("abort", () => reject(new DOMException("x", "AbortError"))));
    renderInApp(<PresenterTool />);
    const user = userEvent.setup();
    await fillForm(user);
    await user.click(screen.getByRole("button", {name: "Run"}));
    await user.click(await screen.findByRole("button", {name: "Stop"}));
    await waitFor(() => expect(screen.getByRole("alert").textContent).toBe("The request was stopped."));
  });
});
