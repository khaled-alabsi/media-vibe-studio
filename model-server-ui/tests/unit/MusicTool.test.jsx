import {screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {writeSavedValue} from "../../src/saved_fields.js";
import {MusicTool} from "../../src/tools/MusicTool.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {renderInApp} from "./render.jsx";

describe("the Make music tool", () => {
  it("reads the longest piece from the facts of the chosen model, for the length field and the slider", async () => {
    installFakeFetch();
    renderInApp(<MusicTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: ACE-Step 1.5 (2B turbo)"});
    await waitFor(() => expect(screen.getByRole("slider", {name: "Length in seconds"}).getAttribute("aria-valuemax")).toBe("30"));
    expect(screen.getByRole("textbox", {name: "Length in seconds, up to 30"})).toBeTruthy();
    await user.click(screen.getByRole("button", {name: "Model: ACE-Step 1.5 (2B turbo)"}));
    await user.click(await screen.findByRole("option", {name: /Stable Audio 3 small-music/}));
    await waitFor(() => expect(screen.getByRole("slider", {name: "Length in seconds"}).getAttribute("aria-valuemax")).toBe("120"));
  });

  it("brings a length above the new model's longest piece down to it when the model is switched", async () => {
    installFakeFetch();
    writeSavedValue("model.music", "stable-audio-3-small-music");
    renderInApp(<MusicTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: Stable Audio 3 small-music"});
    const field = await screen.findByRole("textbox", {name: "Length in seconds, up to 120"});
    await user.clear(field);
    await user.type(field, "100");
    await user.click(screen.getByRole("button", {name: "Model: Stable Audio 3 small-music"}));
    await user.click(await screen.findByRole("option", {name: /ACE-Step 1.5/}));
    await waitFor(() => expect(screen.getByRole("textbox", {name: "Length in seconds, up to 30"}).value).toBe("30"));
  });

  it("keeps Run off for a length longer than the model's, and sends model, description and seconds", async () => {
    const {callList} = installFakeFetch();
    renderInApp(<MusicTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Model: ACE-Step 1.5 (2B turbo)"});
    await user.type(screen.getByRole("textbox", {name: "Describe the music"}), "calm piano");
    const length = await screen.findByRole("textbox", {name: "Length in seconds, up to 30"});
    await user.clear(length);
    await user.type(length, "500");
    expect(screen.getByRole("button", {name: "Run"}).disabled).toBe(true);
    await user.clear(length);
    await user.type(length, "12");
    await user.click(screen.getByRole("button", {name: "Run"}));
    await screen.findByRole("heading", {name: "Music"});
    expect(JSON.parse(callList.find((call) => call.path === "/audio/music").bodyText)).toEqual({model: "ace-step-1.5", input: "calm piano", seconds: 12});
  });

  it("opens with the model the browser remembers, and that model's own longest piece", async () => {
    installFakeFetch();
    writeSavedValue("model.music", "stable-audio-3-small-music");
    renderInApp(<MusicTool />);
    await screen.findByRole("button", {name: "Model: Stable Audio 3 small-music"});
    await waitFor(() => expect(screen.getByRole("slider", {name: "Length in seconds"}).getAttribute("aria-valuemax")).toBe("120"));
  });
});
