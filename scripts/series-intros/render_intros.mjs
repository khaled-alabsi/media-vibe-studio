// Renders the start intro of a series (intros.html): 3 seconds with its own sound.
//
// node scripts/series-intros/render_intros.mjs --name "STAR TREK" --out <folder> [--stills]
//   without --stills: <folder>/series-intro.mp4, the clip a video opens on.
//   --stills: only three full size pictures of it, still-a.png, still-b.png and still-c.png, to look at before the clip.
// The 3D parts (parts.py for Star Trek, desert.py for Stargate, both Blender with Cycles) are rendered into <folder>/parts
// once, and again after their script changed. Stargate's three textures are downloaded there the first time.
//
// The rule of every intro: the series' name stands whole and bright for at least 0.6 s, after it has arrived and before
// the fade out begins. Count the frames on the finished clip.

import {execFileSync, spawn} from "node:child_process";
import {existsSync, statSync} from "node:fs";
import {mkdir, readFile, writeFile} from "node:fs/promises";
import {createRequire} from "node:module";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {parseArgs} from "node:util";

const FOLDER = path.dirname(fileURLToPath(import.meta.url));
const {chromium} = createRequire(path.join(FOLDER, "../../package.json"))("playwright");
const PARTS_SCRIPT = path.join(FOLDER, "parts.py");
const SHIP_SCRIPT = path.join(FOLDER, "ship_photo.py");      // Star Trek's ship: the real filming model, cut out of a photo
const DESERT_SCRIPT = path.join(FOLDER, "desert.py");
// the sand and the rock are CC0 (Poly Haven), the sky that lights the stones CC BY 4.0 (ESO/S. Brunier)
const TEXTURE_DICT = {
  "coast_sand_01_diff_2k.jpg": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/coast_sand_01/coast_sand_01_diff_2k.jpg",
  "rock_face_03_diff_2k.jpg": "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/rock_face_03/rock_face_03_diff_2k.jpg",
  "eso-milky-way.jpg": "https://cdn.eso.org/images/publicationjpg/eso0932a.jpg",
};
const FPS = 30;
const SECONDS = 3.0;                     // the owner: "two or three second max" (INTRO_SECONDS in intros.html)
const SAMPLE_RATE = 48000;
const STILL_SECONDS = {a: 0.75, b: 1.35, c: 2.35};
const SHIP_FROM_FRAME = 33;              // the ship jumps in from 1.08 s, after the planet stands (FROM_SECONDS in ship_photo.py)

// ---------- the sound, made here so that no recording of anybody's is used ----------
const makeNoise = (seed) => () => {
  seed = (seed * 16807) % 2147483647;
  return seed / 1073741824 - 1;
};
const fadeAt = (time, from, attack, decay) => (time < from ? 0 : Math.min(1, (time - from) / attack) * Math.exp(-(time - from) / decay));
const swell = (time, middle, half) => Math.max(0, 1 - Math.abs(time - middle) / half);
// Star Trek: a rising rush, the ship passing and a chime as the name stands
const soundAt = (time, noise, state) => {
  state.low += (0.02 + 0.3 * Math.min(1, time / 1.0) ** 2) * (noise() - state.low);
  const rush = Math.min(1, time / 0.9) * (time < 1.0 ? 1 : Math.exp(-(time - 1.0) / 0.25));
  const chime = [523, 784, 1047].reduce((sum, pitch) => sum + Math.sin(2 * Math.PI * pitch * time), 0) * fadeAt(time, 1.9, 0.02, 0.9);
  const passing = Math.sin(2 * Math.PI * (90 + 70 * time) * time) * swell(time, 1.3, 0.3);
  const jumpEnd = [0.70, 1.16].reduce((sum, at) => sum + Math.sin(2 * Math.PI * 52 * (time - at)) * fadeAt(time, at, 0.012, 0.25), 0);     // a deep thud as each jump ends
  return state.low * rush * 0.9 + chime * 0.09 + passing * 0.22 + jumpEnd * 0.45;
};

// Stargate's ring: stone grinds while it turns, knocks on stone at each of the three stops with one deep tone, then the
// light swells and a soft chord stands with the name. The turns are those of TURN_LIST in desert.py.
const TURN_LIST = [[0.10, 0.60], [0.80, 1.30], [1.50, 2.00]];
const dialSoundAt = (time, noise, state) => {
  const white = noise();
  state.low += 0.06 * (white - state.low);                                  // the body of the grinding
  state.mid += 0.30 * (white - state.mid);                                  // the grit and the knock's face
  state.grain += 0.004 * (noise() - state.grain);                           // slow catches of stone on stone
  const turning = TURN_LIST.reduce((most, [from, to]) => Math.max(most, Math.max(0, Math.min(1, (time - from) / 0.08, (to - time) / 0.06))), 0);
  const catches = 0.65 + Math.min(1, Math.abs(state.grain) * 14);
  const grinding = turning * catches * (state.low * 1.5 + (state.mid - state.low) * 0.35 + Math.sin(2 * Math.PI * 47 * time) * 0.14);
  const knock = TURN_LIST.reduce((sum, [, stop]) => sum
    + (state.mid * 1.6 + Math.sin(2 * Math.PI * 138 * (time - stop)) * 0.4) * fadeAt(time, stop, 0.003, 0.05)
    + Math.sin(2 * Math.PI * 62 * (time - stop)) * 0.75 * fadeAt(time, stop, 0.01, 0.28), 0);
  const light = (state.low * 0.8 + Math.sin(2 * Math.PI * 98 * time) * 0.2 + Math.sin(2 * Math.PI * 147 * time) * 0.12) * swell(time, 2.55, 0.55);
  const chord = [196, 294, 392].reduce((sum, pitch) => sum + Math.sin(2 * Math.PI * pitch * time), 0) * fadeAt(time, 2.3, 0.15, 0.9);

  return grinding * 0.55 + knock * 0.62 + light * 0.52 + chord * 0.05;
};
const SKIPPED_SECONDS = 0.4;             // the picture leaves out this much of the drawing's start (intros.html)
const STARGATE_PEAK = 10 ** (-1.5 / 20); // the loudest sample, -1.5 dB, so it sits beside a narrator of about -20 LUFS

function makeWave(name) {
  const count = Math.round(SECONDS * SAMPLE_RATE);
  const noise = makeNoise(1237);
  const state = {low: 0, mid: 0, grain: 0};
  const header = Buffer.alloc(44);
  header.write("RIFF", 0);
  header.writeUInt32LE(36 + count * 2, 4);
  header.write("WAVEfmt ", 8);
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(1, 20);
  header.writeUInt16LE(1, 22);
  header.writeUInt32LE(SAMPLE_RATE, 24);
  header.writeUInt32LE(SAMPLE_RATE * 2, 28);
  header.writeUInt16LE(2, 32);
  header.writeUInt16LE(16, 34);
  header.write("data", 36);
  header.writeUInt32LE(count * 2, 40);
  const samples = Buffer.alloc(count * 2);
  const isStargate = name === "STARGATE";
  const valueList = Array.from({length: count}, (_, index) => {
    const time = index / SAMPLE_RATE;
    const heard = isStargate ? dialSoundAt(time + SKIPPED_SECONDS, noise, state) * Math.min(1, time / 0.03)
      : soundAt(time, noise, state);
    return heard * Math.min(1, (SECONDS - time) / 0.3);
  });
  const loudest = valueList.reduce((most, value) => Math.max(most, Math.abs(value)), 0);
  const gain = isStargate ? STARGATE_PEAK * 32767 / 32000 / loudest : 1;
  valueList.forEach((value, index) => samples.writeInt16LE(Math.round(Math.max(-1, Math.min(1, value * gain)) * 32000), index * 2));

  return Buffer.concat([header, samples]);
}

// ---------- the 3D parts ----------
const isFresh = (file, script) => existsSync(file) && statSync(file).mtimeMs > statSync(script).mtimeMs;
const numbered = (stem, frame) => `${stem}-${String(frame).padStart(3, "0")}`;

function renderPart(script, ...argumentList) {
  execFileSync("blender", ["-b", "--python-exit-code", "1", "-P", script, "--", ...argumentList],
               {stdio: ["ignore", "ignore", "inherit"]});
}

async function fetchTextures(folder) {
  await mkdir(folder, {recursive: true});
  for (const [file, address] of Object.entries(TEXTURE_DICT)) {
    if (existsSync(path.join(folder, file))) continue;
    const response = await fetch(address, {headers: {"User-Agent": "media-research/1.0 (personal video project)"}});
    if (!response.ok) throw new Error(`${address} answered ${response.status}`);
    await writeFile(path.join(folder, file), Buffer.from(await response.arrayBuffer()));
  }
}

// makes the parts that are missing and answers what the page loads
async function makeParts(name, folder, frameList) {
  const asset = (file) => pathToFileURL(path.join(FOLDER, "assets", file)).href;
  const part = (file) => pathToFileURL(path.join(folder, file)).href;
  const imageDict = {sky: asset("sky.jpg")};
  const glows = {};
  if (name === "STAR TREK") {
    if (!isFresh(path.join(folder, "name.png"), PARTS_SCRIPT)) renderPart(PARTS_SCRIPT, "name", name, path.join(folder, "name.png"));
    imageDict.name = part("name.png");
    const shipList = frameList.filter((frame) => frame >= SHIP_FROM_FRAME);
    const missing = shipList.filter((frame) => !isFresh(path.join(folder, `${numbered("ship", frame)}.png`), SHIP_SCRIPT));
    if (missing.length) {
      execFileSync(path.join(FOLDER, "../../.venv/bin/python"),
                   [SHIP_SCRIPT, "fly", path.join(FOLDER, "assets", "enterprise-model.png"), folder, missing.join(",")],
                   {stdio: "inherit"});
    }
    for (const frame of shipList) {
      imageDict[`ship${frame}`] = part(`${numbered("ship", frame)}.png`);
      glows[frame] = JSON.parse(await readFile(path.join(folder, `${numbered("ship", frame)}.json`), "utf-8"));
    }
    imageDict.saturn = asset("saturn.jpg");
  } else {
    const textures = path.join(folder, "textures");
    await fetchTextures(textures);
    const missing = frameList.filter((frame) => !isFresh(path.join(folder, `${numbered("desert", frame)}.png`), DESERT_SCRIPT));
    if (missing.length) renderPart(DESERT_SCRIPT, textures, folder, missing.join(","));
    for (const frame of frameList) imageDict[`desert${frame}`] = part(`${numbered("desert", frame)}.png`);
  }

  return {imageDict, glows};
}

const {values: options} = parseArgs({options: {name: {type: "string"}, out: {type: "string"}, stills: {type: "boolean", default: false}}});
if (!options.name || !options.out) throw new Error("--name and --out are required");
const folder = path.resolve(options.out);
const partsFolder = path.join(folder, "parts");
await mkdir(partsFolder, {recursive: true});
const timeList = options.stills ? Object.values(STILL_SECONDS) : Array.from({length: Math.round(SECONDS * FPS)}, (_, frame) => frame / FPS);
const parts = await makeParts(options.name, partsFolder, timeList.map((time) => Math.floor(time * FPS + 0.001)));
const browser = await chromium.launch({args: ["--allow-file-access-from-files"]});
const page = await browser.newPage({viewport: {width: 1080, height: 1920}});
page.on("pageerror", (error) => console.error(`page: ${error.message}`));
await page.goto(pathToFileURL(path.join(FOLDER, "intros.html")).href);
await page.evaluate((loaded) => window.loadParts(loaded), parts);
const drawFrame = async (seconds) => {
  const url = await page.evaluate(([time, words]) => window.drawIntro(time, words), [seconds, options.name]);

  return Buffer.from(url.split(",")[1], "base64");
};

if (options.stills) {
  for (const [letter, seconds] of Object.entries(STILL_SECONDS)) {
    execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", "-", "-frames:v", "1", path.join(folder, `still-${letter}.png`)],
                 {input: await drawFrame(seconds)});
  }
} else {
  const wave = path.join(folder, "series-intro.wav");
  await writeFile(wave, makeWave(options.name));
  const encoder = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-", "-i", wave,
                                   "-vf", "scale=out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                                   "-c:a", "aac", "-ar", String(SAMPLE_RATE), "-shortest", path.join(folder, "series-intro.mp4")],
                        {stdio: ["pipe", "inherit", "inherit"]});
  const finished = new Promise((resolve, reject) => encoder.on("close", (code) => (code === 0 ? resolve() : reject(new Error(`ffmpeg exited with ${code}`)))));
  for (const seconds of timeList) {
    if (!encoder.stdin.write(await drawFrame(seconds))) await new Promise((resolve) => encoder.stdin.once("drain", resolve));
  }
  encoder.stdin.end();
  await finished;
}
await browser.close();
console.log(`written to ${folder}`);
