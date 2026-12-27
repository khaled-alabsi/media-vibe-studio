// Renders the four start intros of a series (intros.html), each with its own short sound.
//
// node scripts/series-intros/render_intros.mjs --name "STAR TREK" --out <folder> [--stills]
//   --stills writes only three pictures of each intro (start, middle, end) as intro-<n>-a.png, -b, -c, with no number on them;
//   without it: intro-<n>.mp4 for each, and all-intros.mp4, the four one after the other with their numbers.
//   --only <n> writes that one intro's clip with no number on it, the one a video opens on.

import {execFileSync, spawn} from "node:child_process";
import {mkdir, writeFile} from "node:fs/promises";
import {createRequire} from "node:module";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {parseArgs} from "node:util";

const FOLDER = path.dirname(fileURLToPath(import.meta.url));
const {chromium} = createRequire(path.join(FOLDER, "../../package.json"))("playwright");
const FPS = 30;
const SECONDS = 3.0;                     // the owner: "two or three second max" (INTRO_SECONDS in intros.html)
const SAMPLE_RATE = 48000;
const STILL_SECONDS = {a: 0.3, b: 1.1, c: 2.35};

// ---------- the sounds, made here so that no recording of anybody's is used ----------
const makeNoise = (seed) => () => {
  seed = (seed * 16807) % 2147483647;
  return seed / 1073741824 - 1;
};
const fadeAt = (time, from, attack, decay) => (time < from ? 0 : Math.min(1, (time - from) / attack) * Math.exp(-(time - from) / decay));
const SOUND_LIST = [
  // pages: a soft flap for each page, then a low warm note under the name
  (time, noise, state) => {
    state.low += 0.35 * (noise() - state.low);
    const flaps = [0, 1, 2, 3, 4].reduce((sum, page) => sum + fadeAt(time, page * 0.24 + 0.05, 0.02, 0.05), 0);
    return state.low * flaps * 0.8 + (Math.sin(2 * Math.PI * 196 * time) + 0.6 * Math.sin(2 * Math.PI * 294 * time)) * fadeAt(time, 1.3, 0.15, 0.9) * 0.16;
  },
  // charcoal: a rough scrape while the stick moves
  (time, noise, state) => {
    const white = noise();
    state.low += 0.2 * (white - state.low);
    const moving = time < 0.8 ? 1 : time < 1.2 ? 0.8 : time < 2.0 ? 0.6 + 0.4 * Math.abs(Math.sin(time * 26)) : 0;
    return (white - state.low) * moving * (0.11 + 0.06 * Math.sin(time * 71)) + Math.sin(2 * Math.PI * 147 * time) * fadeAt(time, 2.0, 0.1, 0.6) * 0.18;
  },
  // stars: a rising rush, then a chime as the name stands
  (time, noise, state) => {
    state.low += (0.02 + 0.3 * Math.min(1, time / 1.0) ** 2) * (noise() - state.low);
    const rush = Math.min(1, time / 0.9) * (time < 1.0 ? 1 : Math.exp(-(time - 1.0) / 0.25));
    const chime = [523, 784, 1047].reduce((sum, pitch) => sum + Math.sin(2 * Math.PI * pitch * time), 0) * fadeAt(time, 1.75, 0.02, 0.9);
    const passing = Math.sin(2 * Math.PI * (90 + 70 * time) * time) * Math.max(0, 1 - Math.abs(time - 1.15) / 0.45);   // the ship, or the door
    return state.low * rush * 0.9 + chime * 0.09 + passing * 0.22;
  },
  // projector: the switch, the gate's clicking and the motor's hum
  (time, noise) => {
    const click = fadeAt(time, 0.45, 0.002, 0.03) * noise() * 0.8;
    const running = time < 0.5 ? 0 : Math.min(1, (time - 0.5) / 0.4);
    const gate = Math.exp(-((time * 18) % 1) * 9) * noise() * 0.22;
    return click + running * (gate + Math.sin(2 * Math.PI * 100 * time) * 0.07 + Math.sin(2 * Math.PI * 261.6 * time) * 0.05 * fadeAt(time, 1.1, 0.4, 2));
  },
];

function makeWave(number) {
  const count = Math.round(SECONDS * SAMPLE_RATE);
  const noise = makeNoise(1234 + number);
  const state = {low: 0};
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
  for (let index = 0; index < count; index += 1) {
    const time = index / SAMPLE_RATE;
    const value = SOUND_LIST[number - 1](time, noise, state) * Math.min(1, (SECONDS - time) / 0.3);
    samples.writeInt16LE(Math.round(Math.max(-1, Math.min(1, value)) * 32000), index * 2);
  }

  return Buffer.concat([header, samples]);
}

async function renderClip(page, number, name, folder, hasNumber) {
  const wave = path.join(folder, `intro-${number}.wav`);
  await writeFile(wave, makeWave(number));
  const video = path.join(folder, `intro-${number}.mp4`);
  const encoder = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-", "-i", wave,
                                   "-vf", "scale=out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                                   "-c:a", "aac", "-ar", String(SAMPLE_RATE), "-shortest", video], {stdio: ["pipe", "inherit", "inherit"]});
  const finished = new Promise((resolve, reject) => encoder.on("close", (code) => (code === 0 ? resolve() : reject(new Error(`ffmpeg exited with ${code}`)))));
  for (let frame = 0; frame < Math.round(SECONDS * FPS); frame += 1) {
    const url = await page.evaluate(([kind, seconds, words, isNumbered]) => window.drawIntro(kind, seconds, words, isNumbered),
                                    [number, frame / FPS, name, hasNumber]);
    if (!encoder.stdin.write(Buffer.from(url.split(",")[1], "base64"))) await new Promise((resolve) => encoder.stdin.once("drain", resolve));
  }
  encoder.stdin.end();
  await finished;

  return video;
}

const {values: options} = parseArgs({options: {name: {type: "string"}, out: {type: "string"}, stills: {type: "boolean", default: false},
                                               only: {type: "string"}}});
if (!options.name || !options.out) throw new Error("--name and --out are required");
const folder = path.resolve(options.out);
await mkdir(folder, {recursive: true});
const browser = await chromium.launch({args: ["--allow-file-access-from-files"]});
const page = await browser.newPage({viewport: {width: 1080, height: 1920}});
page.on("pageerror", (error) => console.error(`page: ${error.message}`));
await page.goto(pathToFileURL(path.join(FOLDER, "intros.html")).href);
await page.evaluate(() => document.fonts.load("700 100px Inter"));
const videoList = [];
const numberList = options.only ? [Number(options.only)] : [1, 2, 3, 4];
for (const number of numberList) {
  if (options.stills) {
    for (const [letter, seconds] of Object.entries(STILL_SECONDS)) {
      const url = await page.evaluate(([kind, time, words]) => window.drawIntro(kind, time, words, false), [number, seconds, options.name]);
      execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", "-", "-frames:v", "1", path.join(folder, `intro-${number}-${letter}.png`)],
                   {input: Buffer.from(url.split(",")[1], "base64")});
    }
  } else {
    videoList.push(await renderClip(page, number, options.name, folder, !options.only));     // the clip a video opens on has no number
    await page.reload();
    await page.evaluate(() => document.fonts.load("700 100px Inter"));
  }
}
await browser.close();
if (!options.stills && !options.only) {
  const inputs = videoList.flatMap((video) => ["-i", video]);
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", ...inputs, "-filter_complex", "[0:v][0:a][1:v][1:a][2:v][2:a][3:v][3:a]concat=n=4:v=1:a=1[v][a]",
                          "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", path.join(folder, "all-intros.mp4")]);
}
console.log(`written to ${folder}`);
