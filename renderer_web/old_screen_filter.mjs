// Lays the "Old screen" filter over a finished scene video: scanlines, a little colour bleed and glow, a fine RGB grille,
// darkened corners and a touch of noise, as an old tube television draws it. It works on the video file, so it
// treats a scene of any template alike (a web page or a Manim drawing). The picture comes out the size and speed it went in.
//
// Usage: node renderer_web/old_screen_filter.mjs --input <scene.mp4> --output <filtered.mp4> [--quality full|preview]
//   full     the full render's encode (slow, small loss); preview  the fast preview's encode (quick, lighter)

import {spawn, spawnSync} from "node:child_process";
import {mkdir, readdir, rm} from "node:fs/promises";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {parseArgs} from "node:util";

import {chromium} from "playwright";

const PAGE_PATH = path.join(path.dirname(fileURLToPath(import.meta.url)), "old_screen_filter.html");
const FRAME_JPEG_QUALITY = 95;                // each filtered frame's capture before the video encode
const FRAME_EXTRACT_QUALITY = "2";            // ffmpeg's -q:v for the frames taken out of the input: 2 is nearly lossless
const ENCODES = {
  full: ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p"],
  preview: ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "28", "-pix_fmt", "yuv420p"],
};

function parseArguments() {
  const {values} = parseArgs({options: {input: {type: "string"}, output: {type: "string"}, quality: {type: "string"}}});
  for (const name of ["input", "output"]) {
    if (!values[name]) {
      throw new Error(`--${name} is required`);
    }
  }
  const quality = values.quality || "full";
  if (!ENCODES[quality]) {
    throw new Error(`--quality is full or preview, not ${quality}`);
  }

  return {input: values.input, output: values.output, quality};
}

function readVideoShape(input) {
  const probe = spawnSync("ffprobe", ["-v", "error", "-select_streams", "v:0", "-show_entries",
                                      "stream=width,height,avg_frame_rate", "-of", "json", input], {encoding: "utf8"});
  if (probe.status !== 0) {
    throw new Error(`ffprobe could not read ${input}: ${probe.stderr}`);
  }
  const stream = JSON.parse(probe.stdout).streams[0];
  const [numerator, denominator] = stream.avg_frame_rate.split("/").map(Number);

  return {width: stream.width, height: stream.height, fps: numerator / (denominator || 1)};
}

function startEncoder(videoPath, fps, quality) {
  const encoder = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps),
                                   "-c:v", "mjpeg", "-i", "-", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2:in_range=full:out_range=tv",
                                   ...ENCODES[quality], "-r", String(fps), videoPath],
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

async function main() {
  const startedAt = Date.now();
  const {input, output, quality} = parseArguments();
  const {width, height, fps} = readVideoShape(input);
  const frameDir = `${output}.frames`;
  await rm(frameDir, {recursive: true, force: true});
  await mkdir(frameDir, {recursive: true});
  try {
    const extracted = spawnSync("ffmpeg", ["-y", "-loglevel", "error", "-i", input, "-q:v", FRAME_EXTRACT_QUALITY,
                                           path.join(frameDir, "f%06d.jpg")], {encoding: "utf8"});
    if (extracted.status !== 0) {
      throw new Error(`ffmpeg could not take the frames out of ${input}: ${extracted.stderr}`);
    }
    const frameNames = (await readdir(frameDir)).filter((name) => name.endsWith(".jpg")).sort();

    const browser = await chromium.launch({args: ["--allow-file-access-from-files", "--use-gl=angle", "--use-angle=swiftshader",
                                                  "--enable-unsafe-swiftshader"]});
    const page = await browser.newPage({viewport: {width, height}, deviceScaleFactor: 1});
    page.on("pageerror", (error) => { throw error; });
    await page.goto(pathToFileURL(PAGE_PATH).href);
    await page.evaluate(([frameWidth, frameHeight]) => window.startFilter(frameWidth, frameHeight), [width, height]);
    const {encoder, finished} = startEncoder(output, fps, quality);
    for (const [index, name] of frameNames.entries()) {
      await page.evaluate(([url, frameNumber]) => window.filterFrame(url, frameNumber),
                          [pathToFileURL(path.join(frameDir, name)).href, index]);
      await writeFrame(encoder, await page.screenshot({type: "jpeg", quality: FRAME_JPEG_QUALITY}));
    }
    encoder.stdin.end();
    await finished;
    await browser.close();
    console.log(`old screen filter: ${frameNames.length} frames in ${((Date.now() - startedAt) / 1000).toFixed(1)} s`);
  } finally {
    await rm(frameDir, {recursive: true, force: true});
  }
}

main().catch((error) => {
  console.error(error.stack || String(error));
  process.exit(1);
});
