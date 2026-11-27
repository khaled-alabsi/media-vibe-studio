// Renders one scene's web template to a small, low-frame-rate silent clip for the fast preview: the template's page is
// laid out at the video's real size and screenshotted at a fraction of it (Chromium's device scale factor), so the
// layout is the one the full render draws, in a quarter of the pixels at half the frames.
//
// Usage: node studio/server/preview_clip.mjs --timeline <timeline.json> --style-file <style.json> --output <clip.mp4>
//                                            --templates-dir <the program's renderer_web/templates> [--scale 0.5] [--fps 15]

import {spawn} from "node:child_process";
import {readFile} from "node:fs/promises";
import path from "node:path";
import {pathToFileURL} from "node:url";
import {parseArgs} from "node:util";

import {chromium} from "playwright";

const FRAME_JPEG_QUALITY = 80;                // the preview is looked at once, so the capture is lighter than the full render's
const DEFAULT_SCALE = 0.5;                    // half the width and half the height: a quarter of the pixels
const DEFAULT_FPS = 15;                       // half the full render's 30 frames a second

function startEncoder(videoPath, fps) {
  const encoder = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(fps),
                                   "-c:v", "mjpeg", "-i", "-", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2:in_range=full:out_range=tv,format=yuv420p",
                                   "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28", "-r", String(fps),
                                   videoPath], {stdio: ["pipe", "inherit", "inherit"]});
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
  const {values: options} = parseArgs({options: {timeline: {type: "string"}, "style-file": {type: "string"},
                                                 output: {type: "string"}, "templates-dir": {type: "string"},
                                                 scale: {type: "string"},
                                                 fps: {type: "string"}}});
  const scale = Number(options["scale"] || DEFAULT_SCALE);
  const fps = Number(options["fps"] || DEFAULT_FPS);
  const timeline = JSON.parse(await readFile(options["timeline"], "utf8"));
  const style = JSON.parse(await readFile(options["style-file"], "utf8"));
  const [width, height] = timeline.resolution;

  const browser = await chromium.launch({args: ["--allow-file-access-from-files"]});
  const page = await browser.newPage({viewport: {width, height}, deviceScaleFactor: scale});
  page.on("pageerror", (error) => { throw error; });
  await page.goto(pathToFileURL(path.resolve(options["templates-dir"], `${timeline.template}.html`)).href);
  await page.evaluate(async ([sceneTimeline, sceneStyle]) => window.D2V.loadScene(sceneTimeline, sceneStyle),
                      [{...timeline, layoutMode: ""}, style]);

  const frameCount = Math.max(1, Math.round(timeline.duration * fps));
  const {encoder, finished} = startEncoder(options["output"], fps);
  for (let frameIndex = 0; frameIndex < frameCount; frameIndex += 1) {
    await page.evaluate((time) => window.D2V.seek(time), frameIndex / fps);
    await writeFrame(encoder, await page.screenshot({type: "jpeg", quality: FRAME_JPEG_QUALITY}));
  }
  encoder.stdin.end();
  await finished;
  await browser.close();
  console.log(`previewed ${timeline.scene}: ${frameCount} frames in ${((Date.now() - startedAt) / 1000).toFixed(1)} s`);
}

main().catch((error) => {
  console.error(error.stack || String(error));
  process.exit(1);
});
