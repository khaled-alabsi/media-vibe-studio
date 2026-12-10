import {act, renderHook, screen} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {describe, expect, it} from "vitest";
import {readSavedValue, useSavedState, writeSavedValue} from "../../src/saved_fields.js";
import {MusicTool} from "../../src/tools/MusicTool.jsx";
import {SpeakTool} from "../../src/tools/SpeakTool.jsx";
import {installFakeFetch} from "./fake_fetch.js";
import {renderInApp} from "./render.jsx";

// The owner: "Make all fields last values, save and load from cookies".
describe("the fields keep their last values in cookies", () => {
  it("shows the typed text and the voice again when Speak text opens again", async () => {
    installFakeFetch();
    const first = renderInApp(<SpeakTool />);
    const user = userEvent.setup();
    await screen.findByRole("button", {name: "Voice engine: Kokoro-82M"});
    await user.type(screen.getByRole("textbox", {name: "Voice"}), "af_heart");
    await user.type(screen.getByRole("textbox", {name: "Text"}), "Hello again.");
    expect(document.cookie).toContain("msui.form.speak");
    first.unmount();
    renderInApp(<SpeakTool />);
    expect((await screen.findByRole("textbox", {name: "Text"})).value).toBe("Hello again.");
    expect(screen.getByRole("textbox", {name: "Voice"}).value).toBe("af_heart");
  });

  it("opens Make music with the saved description and length", async () => {
    installFakeFetch();
    writeSavedValue("music.description", "calm piano");
    writeSavedValue("music.seconds", 12);
    renderInApp(<MusicTool />);
    expect((await screen.findByRole("textbox", {name: "Describe the music"})).value).toBe("calm piano");
    expect((await screen.findByRole("textbox", {name: "Length in seconds, up to 30"})).value).toBe("12");
  });

  it("shows a change at once in every part of the page that holds the same value", () => {
    const first = renderHook(() => useSavedState("memory.speech", "swap"));
    const second = renderHook(() => useSavedState("memory.speech", "swap"));
    act(() => first.result.current[1]("keep"));
    expect(second.result.current[0]).toBe("keep");
    expect(readSavedValue("memory.speech", "")).toBe("keep");
  });

  it("keeps the last value that fit when a value is too long for a cookie", () => {
    expect(writeSavedValue("long", "short")).toBe(true);
    expect(writeSavedValue("long", "x".repeat(5000))).toBe(false);
    expect(readSavedValue("long", "")).toBe("short");
  });
});
