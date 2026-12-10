import {describe, expect, it} from "vitest";
import {calculatePeaks, calculateSeekRatio, decodeWaveform, formatClock} from "../../src/waveform.js";

describe("the picture of a sound", () => {
  it("takes the loudest sample of each stretch and scales the loudest bar to 1", () => {
    const peaks = calculatePeaks(Float32Array.from([0.1, -0.2, 0.05, 0.4, -0.8, 0.1, 0, 0.2]), 4);
    expect(peaks).toEqual([0.25, 0.5, 1, 0.25]);
  });

  it("gives flat bars for silence and for no samples, and refuses no bars", () => {
    expect(calculatePeaks(new Float32Array(8), 3)).toEqual([0, 0, 0]);
    expect(calculatePeaks(new Float32Array(0), 3)).toEqual([0, 0, 0]);
    expect(() => calculatePeaks(new Float32Array(4), 0)).toThrow(RangeError);
  });

  it("gives as many bars as asked when the sound has fewer samples than bars", () => {
    expect(calculatePeaks(Float32Array.from([1, 0.5]), 5)).toHaveLength(5);
  });

  it("turns a tap on the box into a place in the sound, kept between 0 and 1", () => {
    expect(calculateSeekRatio(150, 100, 200)).toBe(0.25);
    expect(calculateSeekRatio(50, 100, 200)).toBe(0);
    expect(calculateSeekRatio(900, 100, 200)).toBe(1);
    expect(calculateSeekRatio(150, 100, 0)).toBe(0);
  });

  it("decodes a sound with the browser's decoder and closes it", async () => {
    let closed = false;
    class FakeContext {
      async decodeAudioData() { return {duration: 2.5, getChannelData: () => Float32Array.from([0.5, 1, 0.25, 0.5]) }; }
      close() { closed = true; }
    }
    const blob = new Blob([new Uint8Array(4)]);
    blob.arrayBuffer ??= async () => new ArrayBuffer(4);
    const decoded = await decodeWaveform(blob, 2, FakeContext);
    expect(decoded).toEqual({peakList: [1, 0.5], duration: 2.5});
    expect(closed).toBe(true);
  });

  it("writes a time as minutes and seconds", () => {
    expect([formatClock(0), formatClock(7.9), formatClock(65), formatClock(undefined)]).toEqual(["0:00", "0:07", "1:05", "0:00"]);
  });
});
