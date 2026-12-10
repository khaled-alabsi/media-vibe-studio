// The picture of a sound: how loud it is at each of a fixed number of places along its length.

// Give me `barCount` heights between 0 and 1, the loudest sample in each stretch of `samples`, scaled so the loudest bar is 1.
export function calculatePeaks(samples, barCount) {
  if (barCount <= 0) {
    throw new RangeError("barCount must be above 0");
  }
  const peakList = new Array(barCount).fill(0);
  if (!samples || samples.length === 0) {
    return peakList;
  }
  const stretch = samples.length / barCount;
  for (let bar = 0; bar < barCount; bar += 1) {
    const start = Math.floor(bar * stretch);
    const end = Math.max(start + 1, Math.floor((bar + 1) * stretch));
    let peak = 0;
    for (let index = start; index < end && index < samples.length; index += 1) {
      peak = Math.max(peak, Math.abs(samples[index]));
    }
    peakList[bar] = peak;
  }
  const loudest = Math.max(...peakList);
  return loudest > 0 ? peakList.map((peak) => peak / loudest) : peakList;
}

// Give me the place in the sound (0 to 1) a click at `clickX` on a box that starts at `boxLeft` and is `boxWidth` wide stands for.
export function calculateSeekRatio(clickX, boxLeft, boxWidth) {
  if (boxWidth <= 0) {
    return 0;
  }
  return Math.min(1, Math.max(0, (clickX - boxLeft) / boxWidth));
}

// The decoder the waveform uses: an offline one, which plays nothing. A live AudioContext makes an iPhone mute every sound of
// the page while its silent switch is on, the play button's included.
export const OFFLINE_CONTEXT_CLASS = globalThis.OfflineAudioContext ?? globalThis.webkitOfflineAudioContext;
const OFFLINE_SAMPLE_RATE = 44100;

// Give me a sound's bars: the browser decodes the file and the first channel is measured. `AudioContextClass` is a seam for tests.
export async function decodeWaveform(blob, barCount, AudioContextClass = OFFLINE_CONTEXT_CLASS) {
  const context = new AudioContextClass(1, 1, OFFLINE_SAMPLE_RATE);
  try {
    const decoded = await context.decodeAudioData(await blob.arrayBuffer());
    return {peakList: calculatePeaks(decoded.getChannelData(0), barCount), duration: decoded.duration};
  } finally {
    context.close?.();
  }
}

// Give me a time as "0:07" or "1:05".
export function formatClock(seconds) {
  const whole = Math.max(0, Math.floor(seconds || 0));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}
