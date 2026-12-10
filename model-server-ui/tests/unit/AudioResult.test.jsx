import {renderHook, screen} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {afterEach, describe, expect, it, vi} from "vitest";
import {AudioResult} from "../../src/components/AudioResult.jsx";
import {useAudioPlayer} from "../../src/use_media.js";
import {renderInApp} from "./render.jsx";

// An iPhone in silent mode mutes every sound of a page that made a live AudioContext, and plays a sound tag only when the
// page's audio session is "playback". The owner's phone showed a sound that did not play.
describe("a sound on an iPhone in silent mode", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("draws its waveform without a live AudioContext", () => {
    const liveContext = vi.fn();
    vi.stubGlobal("AudioContext", liveContext);
    renderInApp(<AudioResult blob={new Blob(["RIFF"], {type: "audio/wav"})} title="Spoken text" />);
    expect(liveContext).not.toHaveBeenCalled();
  });

  it("keeps one duration setter across renders, so the waveform is decoded once and does not flash", () => {
    const blob = new Blob(["RIFF"], {type: "audio/wav"});
    const {result, rerender} = renderHook(() => useAudioPlayer(blob));
    const first = result.current.setDuration;
    rerender();
    expect(result.current.setDuration).toBe(first);
  });

  it("asks for the playback audio session when Play is pressed", async () => {
    const audioSession = {type: "auto"};
    vi.stubGlobal("navigator", {...globalThis.navigator, audioSession});
    renderInApp(<AudioResult blob={new Blob(["RIFF"], {type: "audio/wav"})} title="Spoken text" />);
    await userEvent.setup().click(screen.getByRole("button", {name: "Play"}));
    expect(audioSession.type).toBe("playback");
  });
});
