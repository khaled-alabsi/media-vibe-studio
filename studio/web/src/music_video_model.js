// What the music video place does to its data, as plain functions with no page: how long a second reads, which file is the newest of
// its kind, the drawn loudness of a song, the sentences that say a song's beats and drops, and every change of the scenes' spec the
// editor makes (a scene's kind, start and singer, a drop's second and effect, a singer clip's glass colour). A change returns a new
// spec and leaves the old one as it was, so the editor can compare the two and put the saved one back.

export const KIND_SONG = "song";
export const KIND_PICTURE = "picture";
export const KIND_VOICE = "voice";
export const KIND_SINGING = "singing-clip";
export const KIND_LISTENING = "listening-clip";
export const KIND_CLOSED = "closed-clip";
export const KIND_MASK = "mask";
export const KIND_SHOT = "shot";
export const KIND_JOINED = "joined-clip";
export const KIND_BEATS = "beats";
export const KIND_SPEC = "spec";
export const KIND_CLIP = "clip";
export const KIND_STILL = "still";

const SECONDS_PER_MINUTE = 60;
const LOUDNESS_BUCKET_COUNT = 600;   // the drawn curve has at most this many points: a 3-minute song has 1800 loudness values
const SOUND_ENDINGS = [".wav", ".mp3", ".flac", ".m4a", ".ogg"];

// Give me a second of a song the way a player shows it: 192.3 is "3:12", 4.5 is "0:04.5".
export function sayClock(seconds) {
  const rounded = Math.round(seconds * 10) / 10;
  const minutes = Math.floor(rounded / SECONDS_PER_MINUTE);
  const rest = rounded - minutes * SECONDS_PER_MINUTE;
  const whole = Math.floor(rest);
  const tenth = Math.round((rest - whole) * 10);
  return `${minutes}:${String(whole).padStart(2, "0")}${tenth ? `.${tenth}` : ""}`;
}

// Give me a time of work the way a person says it: "45 s", "3 min 12 s", "1 h 5 min" (60 minutes and more are hours and minutes).
export function sayDuration(seconds) {
  const whole = Math.round(seconds);
  if (whole >= 3600) {
    return `${Math.floor(whole / 3600)} h ${Math.floor((whole % 3600) / SECONDS_PER_MINUTE)} min`;
  }
  const minutes = Math.floor(whole / SECONDS_PER_MINUTE);
  if (minutes === 0) {
    return `${whole} s`;
  }
  return whole % SECONDS_PER_MINUTE === 0 ? `${minutes} min` : `${minutes} min ${whole % SECONDS_PER_MINUTE} s`;
}

// Give me `text` as a sentence: a capital letter first and a full stop last (a line the program printed is neither).
export function makeSentence(text) {
  const trimmed = text.trim();
  if (trimmed === "") {
    return "";
  }
  const capital = trimmed.charAt(0).toUpperCase() + trimmed.slice(1);
  return /[.!?]$/.test(capital) ? capital : `${capital}.`;
}

// Give me the music video's files of the kinds named, in the order they were made.
export function listFiles(fileList, ...kindList) {
  return fileList.filter((entry) => kindList.includes(entry.kind));
}

// Give me the name of the newest file of the kinds named, or "" when there is none.
export function findNewestName(fileList, ...kindList) {
  const found = listFiles(fileList, ...kindList);
  return found.length ? found[found.length - 1].name : "";
}

// Give me the file a choice stands at: `picked` while the music video still has it, else the newest file of the kinds, else "".
export function chooseName(fileList, kindList, picked) {
  const nameList = listFiles(fileList, ...kindList).map((entry) => entry.name);
  return nameList.includes(picked) ? picked : (nameList.length ? nameList[nameList.length - 1] : "");
}

// Give me the beats files made from the song, in the order they were made.
export function listBeatsOfSong(fileList, songName) {
  return listFiles(fileList, KIND_BEATS).filter((entry) => entry.uses && entry.uses.song === songName);
}

// Give me the file's name in the words the page shows: its name as it is, with the picture or song it was made from after it.
export function sayFile(entry) {
  const uses = entry.uses || {};
  const source = uses.picture || uses.song || uses.singing || "";
  return source ? `${entry.name} (from ${source})` : entry.name;
}

export function isSoundName(name) {
  return SOUND_ENDINGS.some((ending) => name.toLowerCase().endsWith(ending));
}

// Give me the loudness values with at most `bucketCount` points, each the loudest value of the stretch it stands for, so a short loud
// moment stays in the drawing.
export function shrinkLoudness(loudnessList, bucketCount = LOUDNESS_BUCKET_COUNT) {
  if (loudnessList.length <= bucketCount) {
    return loudnessList;
  }
  const stretch = loudnessList.length / bucketCount;
  const shrunk = [];
  for (let bucket = 0; bucket < bucketCount; bucket += 1) {
    const stretchValues = loudnessList.slice(Math.floor(bucket * stretch), Math.max(Math.floor((bucket + 1) * stretch), Math.floor(bucket * stretch) + 1));
    shrunk.push(Math.max(...stretchValues));
  }
  return shrunk;
}

// Give me the outline of the loudness as a filled shape of an SVG that is `width` by `height`: quiet at the bottom, the loudest moment at the top.
export function buildLoudnessPath(loudnessList, width, height) {
  if (loudnessList.length === 0) {
    return "";
  }
  const shrunk = shrinkLoudness(loudnessList);
  const lastIndex = Math.max(shrunk.length - 1, 1);
  const points = shrunk.map((value, index) => `${((index / lastIndex) * width).toFixed(1)},${(height - value * height).toFixed(1)}`);
  return `M0,${height} L${points.join(" L")} L${width},${height} Z`;
}

// Give me the share (0 to 100) of the song's length a second stands at.
export function findSharePercent(second, songSeconds) {
  return Math.min(100, Math.max(0, (second / songSeconds) * 100));
}

// Give me the sentence that says what a beats file holds.
export function describeBeats(beats) {
  return `The song lasts ${sayClock(beats.seconds)} and has ${beats.beats.length} beats at ${Math.round(beats.tempo)} beats a minute, `
    + `${beats.strong_beats.length} of them strong.`;
}

// Give me the sentence for one drop: the second it is at, its effect and what the effect looks like.
export function describeDrop(drop, effectDict) {
  const seconds = drop.seconds ? `, burning for ${drop.seconds} s` : "";
  return `At ${sayClock(drop.at)}: ${drop.effect}${seconds}. ${effectDict[drop.effect] || ""}`.trim();
}

// Give me the beat nearest to `second` among `beatList` (all of them are seconds), or `second` itself when the list is empty.
export function findNearestBeat(second, beatList) {
  if (beatList.length === 0) {
    return second;
  }
  return beatList.reduce((nearest, beat) => (Math.abs(beat - second) < Math.abs(nearest - second) ? beat : nearest));
}

// Give me the spec's scenes in time order, each with the second it ends at (the next scene's start, the last one the clip's end).
export function calculateSceneEnds(spec) {
  return spec.scenes.map((scene, index) => ({...scene, end: index + 1 < spec.scenes.length ? spec.scenes[index + 1].start : spec.duration}));
}

function sortScenes(sceneList) {
  return [...sceneList].sort((one, other) => one.start - other.start);
}

// Give me the spec with the scene at `index` changed (`kind`, `start`, `face` or `bottle`); the scenes stay in time order, and a scene
// whose bottle is "" has none of its own.
export function changeScene(spec, index, change) {
  const changed = {...spec.scenes[index], ...change};
  if (changed.bottle === "") {
    delete changed.bottle;
  }
  return {...spec, scenes: sortScenes(spec.scenes.map((scene, position) => (position === index ? changed : scene)))};
}

// Give me the strong beat after the last scene's start that no scene starts at, or null when the song has none left.
export function findNextFreeStart(spec, strongBeatList) {
  const lastStart = Math.max(...spec.scenes.map((scene) => scene.start));
  const free = strongBeatList.find((beat) => beat > lastStart && beat < spec.duration);
  return free === undefined ? null : free;
}

// Give me the spec with a new scene of `kind` starting at `start`, for the first singer clip.
export function addScene(spec, kind, start) {
  return {...spec, scenes: sortScenes([...spec.scenes, {kind, start, face: 0}])};
}

// Give me the spec without the scene at `index`; a spec keeps at least one scene.
export function removeScene(spec, index) {
  if (spec.scenes.length <= 1) {
    return spec;
  }
  return {...spec, scenes: spec.scenes.filter((_, position) => position !== index)};
}

// Give me the spec with the drop at `index` changed (`at`, `effect` or `seconds`); only a fire burns for `seconds`.
export function changeDrop(spec, index, change) {
  const changed = {...(spec.drops || [])[index], ...change};
  if (changed.effect !== "fire" || !changed.seconds) {
    delete changed.seconds;
  }
  const drops = (spec.drops || []).map((drop, position) => (position === index ? changed : drop));
  return {...spec, drops: [...drops].sort((one, other) => one.at - other.at)};
}

export function addDrop(spec, effect, at) {
  return {...spec, drops: [...(spec.drops || []), {at, effect}].sort((one, other) => one.at - other.at)};
}

export function removeDrop(spec, index) {
  return {...spec, drops: (spec.drops || []).filter((_, position) => position !== index)};
}

// Give me the spec with the singer clip at `index` changed (`tint` or `bottle`).
export function changeFace(spec, index, change) {
  return {...spec, faces: spec.faces.map((face, position) => (position === index ? {...face, ...change} : face))};
}

// Give me the scene kinds the spec uses twice: the style never uses one scene idea twice in a clip (`ghost` is the old name of `space`).
export function listRepeatedKinds(spec) {
  const kindList = spec.scenes.map((scene) => (scene.kind === "ghost" ? "space" : scene.kind));
  return [...new Set(kindList.filter((kind) => kindList.filter((other) => other === kind).length > 1))].sort();
}

// Give me the seconds of frames a spec makes (its length times its frames a second), for the time a render takes.
export function countFrames(spec) {
  return Math.round(spec.duration * spec.fps);
}

// Give me the second of the song a picture of a clip was written at, from its name (`clip-1-t0012.png` is second 12).
export function readStillSecond(name) {
  const match = name.match(/-t(\d+)\.png$/);
  return match ? Number(match[1]) : 0;
}

// Give me the sentence that says how long drawing the frames takes: a frame takes 0.12 to 0.2 s at 1080 x 1920 (measured on the owner's Mac, in
// the program's `music_clip_render_service.py`).
export function sayRenderTime(frameCount) {
  return `The clip has ${frameCount} frames. A frame takes 0.12 to 0.2 seconds to draw, so the drawing takes about `
    + `${sayDuration(frameCount * 0.12)} to ${sayDuration(frameCount * 0.2)}.`;
}

// Give me how many seconds a job has been going as the share of what is expected, for a bar; at most 95 until the job ends.
export function findJobPercent(job) {
  if (job.total > 0) {
    return Math.round((job.done / job.total) * 100);
  }
  if (job.expectedSeconds && job.elapsedSeconds !== undefined) {
    return Math.min(95, Math.round((job.elapsedSeconds / job.expectedSeconds) * 100));
  }
  return null;
}

// Give me the address of a file of the music video, each part of its name written for an address.
export function buildFileAddress(folder, name) {
  return `api/music-videos/${encodeURIComponent(folder)}/files/${name.split("/").map(encodeURIComponent).join("/")}`;
}

