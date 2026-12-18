// Renders a three.js clip of the music video POC: the techno dancer (taste 4, dancer_page.html) or the bottles (taste 1,
// bottles_page.html), the page named by the spec's `page`. Opens it in headless Chromium, seeks every frame (a page's
// seek may return a promise, which is awaited), pipes each screenshot into FFmpeg, lays the song's same seconds under
// it, and writes how long it all took beside the clip.
//
// Usage:
//   node render_dancer.mjs --repo ~/projects/media-vibe-studio --spec input/dancer-spec.json \
//        --output output/dancer/dancer.mp4 [--gl metal|swiftshader] [--stills 2,6]
// --repo is the media-vibe-studio checkout whose node_modules hold three.js and Playwright; paths in the spec are
// relative to this POC folder.

import {spawn} from "node:child_process";
import {mkdir, readFile, writeFile} from "node:fs/promises";
import {createRequire} from "node:module";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {parseArgs} from "node:util";

const POC_DIR = path.dirname(fileURLToPath(import.meta.url));
const FRAME_JPEG_QUALITY = 95;
const BUILT_PAGE_SUFFIX = ".built.html";   // the page's copy with its importmap filled in, made on every run
const DEFAULT_PAGE_NAME = "dancer_page.html";   // the page a spec without `page` renders
const START_FADE_SECONDS = 0.5;   // the song's sound fades in over this long, since the clip starts inside the song
const END_FADE_SECONDS = 1.5;     // sound and picture fade out together over the clip's last this many seconds
const GL_FLAG_DICT = {swiftshader: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
                      metal: ["--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"]};

function parseArguments() {
  const {values} = parseArgs({options: {"repo": {type: "string"}, "spec": {type: "string"}, "output": {type: "string"},
                                        "gl": {type: "string", default: "metal"},
                                        "stills": {type: "string", default: ""}}});
  for (const name of ["repo", "spec", "output"]) {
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

async function writeBuiltPage(repo, pageName) {
  // The page reaches the repository's three.js through an importmap written into a copy of it beside it (a page set
  // from text has no file origin and cannot import files); the copy is made again on every run and ignored by git.
  const threeUrl = pathToFileURL(path.join(repo, "node_modules", "three")).href;
  const head = `<script type="importmap">${JSON.stringify(
    {imports: {"three": `${threeUrl}/build/three.module.js`, "three/addons/": `${threeUrl}/examples/jsm/`}})}</script>`;
  const builtPath = path.join(POC_DIR, pageName.replace(/\.html$/, BUILT_PAGE_SUFFIX));
  await writeFile(builtPath, (await readFile(path.join(POC_DIR, pageName), "utf8")).replace("<!--HEAD-->", head));
  return builtPath;
}

async function launchBrowser(chromium, repo, gl) {
  // Playwright keeps its browser in a cache folder outside the repository; when that folder was cleared (to free the
  // disk) or Playwright was updated to a new browser build, launching fails. Then download the build Playwright asks
  // for, once, and launch again, so a render never stops for it.
  const launchOptions = {args: ["--allow-file-access-from-files", ...GL_FLAG_DICT[gl]]};
  try {
    return await chromium.launch(launchOptions);
  } catch (error) {
    if (!String(error.message).includes("Executable doesn't exist")) {
      throw error;
    }
    console.log("Playwright's browser is missing; downloading it (npx playwright install chromium)");
    await new Promise((resolve, reject) => {
      const child = spawn("npx", ["playwright", "install", "chromium"], {cwd: repo, stdio: ["ignore", "inherit", "inherit"]});
      child.on("close", (code) => (code === 0 ? resolve() : reject(new Error(`playwright install exited with ${code}`))));
    });
    return chromium.launch(launchOptions);
  }
}

async function main() {
  const options = parseArguments();
  const repo = path.resolve(options.repo.replace(/^~/, process.env.HOME));
  const {chromium} = createRequire(path.join(repo, "package.json"))("playwright");
  const spec = JSON.parse(await readFile(path.join(POC_DIR, options.spec), "utf8"));
  spec.beats = JSON.parse(await readFile(path.join(POC_DIR, spec.beats_file), "utf8"));
  const videoPath = path.resolve(POC_DIR, options.output);
  const outputDir = path.dirname(videoPath);
  const stem = path.basename(videoPath, ".mp4");
  const [width, height] = spec.resolution;
  await mkdir(outputDir, {recursive: true});

  // 1. Open the page and build the scene.
  const loadStartedAt = Date.now();
  const browser = await launchBrowser(chromium, repo, options.gl);
  const page = await browser.newPage({viewport: {width, height}, deviceScaleFactor: 1});
  const errorList = [];
  page.on("pageerror", (error) => errorList.push(String(error)));
  page.on("console", (message) => { if (message.type() === "error") { errorList.push(message.text()); } });
  await page.goto(pathToFileURL(await writeBuiltPage(repo, spec.page || DEFAULT_PAGE_NAME)).href);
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
    await page.screenshot({path: path.join(outputDir, `${stem}-t${String(stillTime).padStart(4, "0")}.png`)});
  }

  // 3. Every frame into FFmpeg.
  const frameCount = Math.round(spec.duration * spec.fps);
  const silentPath = path.join(outputDir, `${stem}-silent.mp4`);
  const {encoder, finished} = startEncoder(silentPath, spec.fps);
  const framesStartedAt = Date.now();
  for (let frameIndex = 0; frameIndex < frameCount; frameIndex += 1) {
    await page.evaluate((time) => window.D2V.seek(time), frameIndex / spec.fps);
    await writeFrame(encoder, await page.screenshot({type: "jpeg", quality: FRAME_JPEG_QUALITY}));
  }
  encoder.stdin.end();
  await finished;
  const frameSeconds = (Date.now() - framesStartedAt) / 1000;
  await browser.close();

  // 4. The song's same seconds under the picture. The clip is cut out of a longer song, so its sound fades in, and
  //    its sound and picture fade out together at the end: the program's constitution forbids a hard cut (rule 36).
  const fadeOutStart = Math.max(0, spec.duration - END_FADE_SECONDS);
  await runCommand("ffmpeg", ["-y", "-loglevel", "error", "-i", silentPath, "-ss", String(spec.start),
                              "-t", String(spec.duration), "-i", path.resolve(POC_DIR, spec.song),
                              "-map", "0:v", "-map", "1:a",
                              "-vf", `fade=t=out:st=${fadeOutStart}:d=${END_FADE_SECONDS}`,
                              "-af", `afade=t=in:d=${START_FADE_SECONDS},afade=t=out:st=${fadeOutStart}:d=${END_FADE_SECONDS}`,
                              "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                              "-shortest", videoPath]);

  const record = {clip: path.basename(videoPath), gl: options.gl, frames: frameCount, fps: spec.fps,
                  seconds_of_video: spec.duration, load_seconds: Number(loadSeconds.toFixed(2)),
                  frame_seconds: Number(frameSeconds.toFixed(1)),
                  seconds_per_frame: Number((frameSeconds / frameCount).toFixed(3)),
                  made_at: new Date().toISOString()};
  await writeFile(path.join(outputDir, `${stem}-record.json`), JSON.stringify(record, null, 1));
  console.log(`rendered ${frameCount} frames in ${record.frame_seconds} s (${record.seconds_per_frame} s a frame, `
              + `${options.gl}); loaded in ${record.load_seconds} s -> ${videoPath}`);
}

main().catch((error) => {
  console.error(error.stack || String(error));
  process.exit(1);
});
