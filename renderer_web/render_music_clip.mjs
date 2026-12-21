// Renders a music clip: opens the music clip page (music_clip/music_clip.html) in headless Chromium with a clip's spec, seeks
// every frame, pipes each screenshot into FFmpeg and lays the song under it, unchanged, into one MP4. The spec names the song,
// the scenes, the singer's face clips with their tints, the pictures, the song's beats and loudness and the drops with their
// effects (see music_clip.contract.json); every path in it is relative to the spec's own folder.
//
// Usage: node renderer_web/render_music_clip.mjs --spec <spec.json> --output <clip.mp4> [--work-dir <folder>]
//                                                [--gl metal|swiftshader|default] [--stills 2,6]
// The page reaches the repository's three.js through an importmap written into a copy of it in the work folder (a page set from
// text has no file origin and cannot import files). The face clips are turned to WebM, since Playwright's Chromium plays no
// H.264, and kept in a shared folder (MVS_MUSIC_CLIP_WEBM_CACHE, or ~/.cache/media-vibe-studio/music-clip-webm) for later
// renders of the same clips. Under a song cut from its middle, or shorter than the song, the sound fades in and out and the picture fades out;
// under the whole song the sound is left as it is and only the picture fades out at the end.

import {spawn} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdir, readFile, rename, stat, writeFile} from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {parseArgs} from "node:util";

import {chromium} from "playwright";

const RENDERER_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPOSITORY_DIR = path.dirname(RENDERER_DIR);
const PAGE_PATH = path.join(RENDERER_DIR, "music_clip", "music_clip.html");
const FRAME_JPEG_QUALITY = 95;
const WEBM_CACHE_ENV = "MVS_MUSIC_CLIP_WEBM_CACHE";                // music_clip_render_service.WEBM_CACHE_ENV names the same
const DEFAULT_WEBM_CACHE_DIR = path.join(os.homedir(), ".cache", "media-vibe-studio", "music-clip-webm");
const FADE_IN_SECONDS = 0.5;       // the picture, and a cut or loud-starting song's sound, fade in over this long
const FADE_OUT_SECONDS = 3.0;      // the picture (and a cut song's sound) fade out over the clip's last this many seconds:
                                   // the constitution's rule 36 holds the last picture about 3 s while it fades
const FADE_LENGTH_SHARE = 0.2;     // a short clip fades over at most this share of its length at each end
const WINDOW_SOUND_FADE_SECONDS = 0.05;  // a check render's windows each fade their sound in and out this fast, so a join does not click
const GL_FLAG_DICT = {swiftshader: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
                      metal: ["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"],
                      default: []};

function parseArguments() {
  const {values} = parseArgs({options: {"spec": {type: "string"}, "output": {type: "string"}, "work-dir": {type: "string"},
                                        "gl": {type: "string", default: "default"}, "stills": {type: "string", default: ""}}});
  for (const name of ["spec", "output"]) {
    if (!values[name]) {
      throw new Error(`--${name} is required`);
    }
  }
  if (!(values.gl in GL_FLAG_DICT)) {
    throw new Error(`--gl must be one of ${Object.keys(GL_FLAG_DICT).join(", ")}`);
  }

  return values;
}

function runCommand(program, argumentList) {
  return new Promise((resolve, reject) => {
    const child = spawn(program, argumentList, {stdio: ["ignore", "inherit", "inherit"]});
    child.on("close", (code) => (code === 0 ? resolve() : reject(new Error(`${program} exited with ${code}`))));
  });
}

function startEncoder(videoPath, fps) {
  const encoder = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps),
                                   "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                                   "-pix_fmt", "yuv420p", "-r", String(fps), videoPath],
                        {stdio: ["pipe", "inherit", "inherit"]});
  const finished = new Promise((resolve, reject) => {
    encoder.on("close", (code) => (code === 0 ? resolve() : reject(new Error(`ffmpeg exited with ${code}`))));
  });

  return {encoder, finished};
}

function writeFrame(encoder, frameBytes) {
  return new Promise((resolve) => {
    if (encoder.stdin.write(frameBytes)) {
      resolve();
    } else {
      encoder.stdin.once("drain", resolve);
    }
  });
}

async function writePage(workDir) {
  const threeUrl = pathToFileURL(path.join(REPOSITORY_DIR, "node_modules", "three")).href;
  const head = `<script type="importmap">${JSON.stringify(
    {imports: {"three": `${threeUrl}/build/three.module.js`, "three/addons/": `${threeUrl}/examples/jsm/`}})}</script>`;
  const pagePath = path.join(workDir, "music_clip.built.html");
  await writeFile(pagePath, (await readFile(PAGE_PATH, "utf8")).replace("<!--HEAD-->", head));

  return pagePath;
}

async function makeWebmFace(cacheDir, facePath, countDict) {
  // the page plays WebM only; a face clip already WebM is used where it is. Turning a whole song's clip into WebM takes
  // minutes, so the copy is kept in a shared folder, named by the clip's path, size and change time, and every later
  // render of the same clip reuses it: made again for each work folder, a 6 s check render ran past its time limit
  if (facePath.endsWith(".webm")) {
    return facePath;
  }
  const facts = await stat(facePath);
  const key = createHash("sha256").update(`${facePath}|${facts.size}|${facts.mtimeMs}`).digest("hex").slice(0, 16);
  const webmPath = path.join(cacheDir, `${path.basename(facePath, path.extname(facePath))}-${key}.webm`);
  if (await isFile(webmPath)) {
    countDict.reused += 1;
    return webmPath;
  }
  // written under a passing name first, so a render stopped halfway leaves no broken copy to reuse
  const partPath = `${webmPath}.part-${process.pid}.webm`;
  await runCommand("ffmpeg", ["-y", "-loglevel", "error", "-i", facePath, "-an", "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "24",
                              "-pix_fmt", "yuv420p", partPath]);
  await rename(partPath, webmPath);
  countDict.made += 1;

  return webmPath;
}

async function isFile(filePath) {
  try {
    return (await stat(filePath)).isFile();
  } catch (error) {
    if (error.code === "ENOENT") {     // no copy yet: it is made
      return false;
    }
    throw error;
  }
}

async function readSpec(specPath, countDict) {
  const specDir = path.dirname(specPath);
  const spec = JSON.parse(await readFile(specPath, "utf8"));
  spec.start = spec.start ?? 0;      // the page counts the beats and the drops from the second the clip starts at
  spec.beats = spec.beats ?? JSON.parse(await readFile(path.resolve(specDir, spec.beats_file), "utf8"));
  const cacheDir = path.resolve(process.env[WEBM_CACHE_ENV] || DEFAULT_WEBM_CACHE_DIR);
  await mkdir(cacheDir, {recursive: true});
  for (const face of spec.faces) {
    face.video = pathToFileURL(await makeWebmFace(cacheDir, path.resolve(specDir, face.video), countDict)).href;
    // a mask clip that follows her (`mvs music-video mask --clip`) plays beside her clip; a still mask stays a picture
    if (face.mask && /\.(mp4|webm|mov)$/i.test(face.mask)) {
      face.mask = pathToFileURL(await makeWebmFace(cacheDir, path.resolve(specDir, face.mask), countDict)).href;
      face.maskIsClip = true;
    }
  }
  for (const name of Object.keys(spec.pictures ?? {})) {
    spec.pictures[name] = pathToFileURL(path.resolve(specDir, spec.pictures[name])).href;
  }
  spec.songPath = path.resolve(specDir, spec.song);

  return spec;
}

async function main() {
  const options = parseArguments();
  const videoPath = path.resolve(options.output);
  const stem = path.basename(videoPath, ".mp4");
  const workDir = path.resolve(options["work-dir"] ?? path.join(path.dirname(videoPath), `${stem}-work`));
  await mkdir(workDir, {recursive: true});
  const faceClipCountDict = {made: 0, reused: 0};
  const spec = await readSpec(path.resolve(options.spec), faceClipCountDict);
  const [width, height] = spec.resolution;
  await mkdir(path.dirname(videoPath), {recursive: true});

  // 1. Open the page and build the scenes.
  const loadStartedAt = Date.now();
  const browser = await chromium.launch({args: ["--allow-file-access-from-files", ...GL_FLAG_DICT[options.gl]]});
  const page = await browser.newPage({viewport: {width, height}, deviceScaleFactor: 1});
  const errorList = [];
  page.on("pageerror", (error) => errorList.push(String(error)));
  page.on("console", (message) => { if (message.type() === "error") { errorList.push(message.text()); } });
  await page.goto(pathToFileURL(await writePage(workDir)).href);
  try {
    await page.waitForFunction(() => window.D2V_READY === true, null, {timeout: 20000});
  } catch (error) {
    throw new Error(`the page never became ready: ${errorList.join("\n") || error.message}`);
  }
  await page.evaluate(async (sceneSpec) => window.D2V.loadScene(sceneSpec), spec);
  if (errorList.length) {
    throw new Error(errorList.join("\n"));
  }
  const loadSeconds = (Date.now() - loadStartedAt) / 1000;

  // 2. Stills to look at first.
  for (const stillTime of options.stills.split(",").filter(Boolean).map(Number)) {
    await page.evaluate((time) => window.D2V.seek(time), stillTime);
    await page.screenshot({path: path.join(workDir, `${stem}-t${String(stillTime).padStart(4, "0")}.png`)});
  }

  // 3. Every frame into FFmpeg: the whole clip, or a check render's windows one after another (`mvs music-video check`).
  const windowList = spec.windows ?? [{at: 0, seconds: spec.duration}];
  const frameTimeList = windowList.flatMap((window) => Array.from({length: Math.round(window.seconds * spec.fps)},
                                                                   (_, index) => window.at + index / spec.fps));
  const frameCount = frameTimeList.length;
  const videoSeconds = frameCount / spec.fps;
  const silentPath = path.join(workDir, `${stem}-silent.mp4`);
  const {encoder, finished} = startEncoder(silentPath, spec.fps);
  const framesStartedAt = Date.now();
  for (const frameTime of frameTimeList) {
    await page.evaluate((time) => window.D2V.seek(time), frameTime);
    await writeFrame(encoder, await page.screenshot({type: "jpeg", quality: FRAME_JPEG_QUALITY}));
  }
  encoder.stdin.end();
  await finished;
  const frameSeconds = (Date.now() - framesStartedAt) / 1000;
  await browser.close();

  // 4. The song's same seconds under the picture: unchanged under the whole song, faded under a cut of it (the program's
  //    constitution forbids a hard cut of a sound, rule 36).
  //    The picture fades in from black too: a clip that opened on a full bright frame started hard.
  const fadeInSeconds = Math.min(FADE_IN_SECONDS, videoSeconds * FADE_LENGTH_SHARE);
  const fadeOutSeconds = Math.min(FADE_OUT_SECONDS, videoSeconds * FADE_LENGTH_SHARE);
  const fadeOutStart = Math.max(0, videoSeconds - fadeOutSeconds);
  const videoFilter = `fade=t=in:d=${fadeInSeconds},fade=t=out:st=${fadeOutStart}:d=${fadeOutSeconds}`;
  if (spec.windows) {
    // each window's own seconds of the song, each faded in and out briefly so the joins do not click
    const partList = spec.windows.map((window, index) => {
      const seconds = Math.round(window.seconds * spec.fps) / spec.fps;
      const edge = Math.min(WINDOW_SOUND_FADE_SECONDS, seconds / 4);
      return `[1:a]atrim=start=${spec.start + window.at}:duration=${seconds},asetpts=PTS-STARTPTS,`
             + `afade=t=in:d=${edge},afade=t=out:st=${seconds - edge}:d=${edge}[a${index}]`;
    });
    const joinInputs = spec.windows.map((_, index) => `[a${index}]`).join("");
    const filter = `${partList.join(";")};${joinInputs}concat=n=${spec.windows.length}:v=0:a=1[sound];[0:v]${videoFilter}[picture]`;
    await runCommand("ffmpeg", ["-y", "-loglevel", "error", "-i", silentPath, "-i", spec.songPath, "-filter_complex", filter,
                                "-map", "[picture]", "-map", "[sound]", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-b:a", "192k", "-shortest", videoPath]);
  } else {
    const audioFilter = spec.audio_fades
      ? `afade=t=in:d=${fadeInSeconds},afade=t=out:st=${fadeOutStart}:d=${fadeOutSeconds}` : null;
    await runCommand("ffmpeg", ["-y", "-loglevel", "error", "-i", silentPath, "-ss", String(spec.start ?? 0),
                                "-t", String(spec.duration), "-i", spec.songPath, "-map", "0:v", "-map", "1:a",
                                "-vf", videoFilter, ...(audioFilter ? ["-af", audioFilter] : []),
                                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                                "-shortest", videoPath]);
  }

  const record = {clip: path.basename(videoPath), gl: options.gl, frames: frameCount, fps: spec.fps,
                  seconds_of_video: Number(videoSeconds.toFixed(3)), load_seconds: Number(loadSeconds.toFixed(2)),
                  frame_seconds: Number(frameSeconds.toFixed(1)),
                  seconds_per_frame: Number((frameSeconds / frameCount).toFixed(3)),
                  face_clips_made: faceClipCountDict.made, face_clips_reused: faceClipCountDict.reused,
                  made_at: new Date().toISOString()};
  await writeFile(path.join(workDir, `${stem}-record.json`), JSON.stringify(record, null, 1));
  console.log(`rendered ${frameCount} frames in ${record.frame_seconds} s (${record.seconds_per_frame} s a frame, `
              + `${options.gl}); loaded in ${record.load_seconds} s -> ${videoPath}`);
}

main().catch((error) => {
  console.error(error.stack || String(error));
  process.exit(1);
});
