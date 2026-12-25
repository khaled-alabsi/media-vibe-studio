// Renders one scene with a web template: opens the template's page in headless Chromium, seeks its timeline to every
// frame, pipes each screenshot into FFmpeg, and writes video.mp4, layout-report.json and one keyframe per animation, the
// same three outputs the Manim renderer writes.
//
// Usage: node renderer_web/render_web_clip.mjs --timeline <scene>/timeline.json --style-file <style.json>
//                                                  --output-dir <scene folder>

import {spawn} from "node:child_process";
import {mkdir, readFile, writeFile} from "node:fs/promises";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {parseArgs} from "node:util";

import {chromium} from "playwright";

const TEMPLATES_DIR = path.join(path.dirname(fileURLToPath(import.meta.url)), "templates");
const SETTLE_BEFORE_ANIMATION_END_SECONDS = 0.1;   // an animation's snapshot is taken when its events' motion has settled
const SETTLE_BEFORE_NEXT_EVENT_SECONDS = 0.1; // an event's snapshot is taken just before the next event starts
const WHOLE_LAYOUT_MIN_ZOOM = 0.85;           // a picture laid out on the whole area keeps it when the fit leaves it this large
const CROSSING_STEP = 5;                     // frames between two crossing checks: 6 a second at 30 fps
const FRAME_JPEG_QUALITY = 95;                // each frame's capture before the video encode

// A tool whose contract says `graphics.needs_graphics_card` is drawn on this machine's graphics card: headless Chromium draws 3D in software
// otherwise, many times slower. A machine without one still draws it, slowly.
const GRAPHICS_CARD_FLAGS = {win32: ["--use-angle=d3d11"], darwin: ["--use-angle=metal"], linux: ["--use-angle=vulkan", "--enable-features=Vulkan"]};

async function listBrowserFlags(template) {
  const contract = JSON.parse(await readFile(path.join(TEMPLATES_DIR, `${template}.contract.json`), "utf8"));
  const cardFlags = contract.graphics?.needs_graphics_card
    ? [...(GRAPHICS_CARD_FLAGS[process.platform] || []), "--enable-gpu", "--ignore-gpu-blocklist", "--force_high_performance_gpu", "--enable-unsafe-swiftshader"] : [];

  return ["--allow-file-access-from-files", ...cardFlags];
}

function parseArguments() {
  const {values} = parseArgs({options: {"timeline": {type: "string"},
                                        "style-file": {type: "string"},
                                        "output-dir": {type: "string"}}});
  for (const name of ["timeline", "style-file", "output-dir"]) {
    if (!values[name]) {
      throw new Error(`--${name} is required`);
    }
  }

  return values;
}

function startEncoder(videoPath, fps) {
  const encoder = spawn("ffmpeg", ["-y", "-loglevel", "error",
                                   "-f", "image2pipe", "-framerate", String(fps), "-c:v", "mjpeg", "-i", "-",
                                   // JPEG frames are full range; FFmpeg 9 kept that range under `-pix_fmt yuv420p`, so
                                   // every web clip was yuvj420p and a video of web scenes only failed VIDEO_FORMAT
                                   "-vf", "scale=out_range=tv",
                                   "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                                   "-r", String(fps), videoPath],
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

function calculateSnapshotTimes(timeline) {
  return timeline.animations.map((animation) => ({animation: animation.index,
                                        time: Math.max(animation.start, animation.end - SETTLE_BEFORE_ANIMATION_END_SECONDS)}));
}

// Inside each animation, the moment just before each later event starts: the picture the earlier events left, held the
// longest. Two texts drawn over each other there passed every check, which read only the animation's end; the animation's last
// picture is its animation-end snapshot.
function calculateEventSnapshotTimes(timeline) {
  const timeList = [];
  for (const animation of timeline.animations) {
    const animationStarts = timeline.events.filter((event) => event.animation === animation.index).map((event) => event.start);
    const startList = [...new Set(animationStarts)].sort((first, second) => first - second);
    startList.slice(1).forEach((nextStart, position) => {
      timeList.push({animation: animation.index,
                     time: Math.max(startList[position], nextStart - SETTLE_BEFORE_NEXT_EVENT_SECONDS)});
    });
  }

  return timeList;
}

// What a viewer can read, as it changes: at each sample the ids of the texts on the screen, kept only when that set differs
// from the sample before, so a whole scene is a few entries. The words of an id are the last ones it showed.
function noteShownTexts(shownLog, time, shownTextList) {
  const idList = shownTextList.map((shown) => shown.id).sort();
  for (const shown of shownTextList) {
    shownLog.words[shown.id] = shown.text;
  }
  const idKey = idList.join("\n");
  if (idKey !== shownLog.lastIdKey) {
    shownLog.lastIdKey = idKey;
    shownLog.changes.push({time: Number(time.toFixed(3)), ids: idList});
  }
}

async function main() {
  const startedAt = Date.now();
  const options = parseArguments();
  const timeline = JSON.parse(await readFile(options["timeline"], "utf8"));
  const style = JSON.parse(await readFile(options["style-file"], "utf8"));
  const outputDir = options["output-dir"];
  const pagePath = path.join(TEMPLATES_DIR, `${timeline.template}.html`);
  const [width, height] = timeline.resolution;
  await mkdir(path.join(outputDir, "keyframes"), {recursive: true});

  // 1. Open the template's page at the frame's size and build the scene from the timeline.
  // a page reads its data files (map shapes) from disk next to it, which Chromium refuses for file pages by default
  const browser = await chromium.launch({args: await listBrowserFlags(timeline.template)});
  const page = await browser.newPage({viewport: {width, height}, deviceScaleFactor: 1});
  // the caller's limit on the whole render is the only one: the browser's own 30 s refused a scene on a loaded Mac, where
  // one screenshot took longer than that
  page.setDefaultTimeout(0);
  page.on("pageerror", (error) => { throw error; });
  // what the page itself logs goes into the render log, where a layout question is answered from its own numbers
  page.on("console", (message) => console.log(`page: ${message.text()}`));
  const openScene = async (layoutMode) => {
    await page.goto(pathToFileURL(pagePath).href);
    await page.evaluate(async ([sceneTimeline, sceneStyle]) => window.D2V.loadScene(sceneTimeline, sceneStyle),
                        [{...timeline, layoutMode}, style]);
  };
  // A tall scene beside a presenter is first laid out on the whole content area and fitted clear of her circle, so a
  // picture whose lower left is clear reaches down beside her. When the fit could not do that, or left the picture
  // under WHOLE_LAYOUT_MIN_ZOOM of its laid-out size (its words with it), the page is loaded again and lays the
  // picture out in the part she leaves free, at its own full size.
  const isTallWithPresenter = timeline.presenterBox && width < height;
  await openScene(isTallWithPresenter ? "whole" : "");
  if (isTallWithPresenter) {
    const fit = await page.evaluate(() => window.D2V.readLastFit());
    if (fit.usedWholeArea && !(fit.isBesideCircle && fit.zoom >= WHOLE_LAYOUT_MIN_ZOOM)) {
      console.log(`layout: the whole area did not reach down beside her at zoom ${WHOLE_LAYOUT_MIN_ZOOM} or more `
                  + `(fit zoom ${fit.zoom}), laying it out in the free part`);
      await openScene("free");
    }
  }
  // A timeline with `openOnly` asks one thing: does the page take this scene? The page names what it refuses (a photo too
  // small, a clip shown past its end) while it builds the scene, so the build asks for every scene before it draws one.
  if (timeline.openOnly === true) {
    await browser.close();
    console.log(`opened ${timeline.scene}`);
    return;
  }

  // 2. Measure the layout at each animation's settled moment, and keep that frame as the animation's keyframe; then inside each
  //    animation, just before each of its later events starts.
  const snapshotList = [];
  for (const snapshotTime of calculateSnapshotTimes(timeline)) {
    snapshotTime.time = await page.evaluate(({animation, time}) => window.D2V.findMeasureMoment(animation, time), snapshotTime);
    await page.evaluate((time) => window.D2V.seek(time), snapshotTime.time);
    const layout = await page.evaluate(() => window.D2V.measureLayout());
    snapshotList.push({animation: snapshotTime.animation, time: Number(snapshotTime.time.toFixed(3)), ...layout});
    const keyframeName = `t${snapshotTime.time.toFixed(2).padStart(7, "0")}.png`;
    await page.screenshot({path: path.join(outputDir, "keyframes", keyframeName)});
  }
  const eventSnapshotList = [];
  for (const snapshotTime of calculateEventSnapshotTimes(timeline)) {
    await page.evaluate((time) => window.D2V.seek(time), snapshotTime.time);
    const layout = await page.evaluate(() => window.D2V.measureLayout());
    eventSnapshotList.push({animation: snapshotTime.animation, time: Number(snapshotTime.time.toFixed(3)), ...layout});
  }
  //    And at each moment the page names where its things stand still inside an animation (motion: before and after a move).
  const measuredTimes = new Set(eventSnapshotList.map((snapshot) => snapshot.time));
  const momentList = await page.evaluate(() => window.D2V.listLayoutMoments());
  for (const moment of momentList.sort((first, second) => first.time - second.time)) {
    const time = Number(moment.time.toFixed(3));
    if (measuredTimes.has(time)) {
      continue;
    }
    measuredTimes.add(time);
    await page.evaluate((seekTime) => window.D2V.seek(seekTime), time);
    const layout = await page.evaluate(() => window.D2V.measureLayout());
    eventSnapshotList.push({animation: moment.animation, time, ...layout});
  }
  // 3. Seek to every frame, screenshot it and pipe it into FFmpeg. Every CROSSING_STEP frames, note each moving
  //    object that covers a text, once per object and text, at the first moment it does.
  //    A timeline with `layoutOnly` (the layout tests, which read the report and the keyframes) makes no video and
  //    seeks only the frames the crossing check samples: the same report, about five times sooner.
  const isLayoutOnly = timeline.layoutOnly === true;
  const frameCount = Math.round(timeline.duration * timeline.fps);
  const {encoder, finished} = isLayoutOnly ? {} : startEncoder(path.join(outputDir, "video.mp4"), timeline.fps);
  const crossingList = [];
  const seenCrossings = new Map();
  const lastSeenFrame = new Map();              // each crossing pair -> the frame of the last sample that saw it
  const shownLog = {words: {}, changes: [], lastIdKey: null};   // the texts on the screen at each sample, for the reading time
  for (let frameIndex = 0; frameIndex < frameCount; frameIndex += isLayoutOnly ? CROSSING_STEP : 1) {
    const time = frameIndex / timeline.fps;
    await page.evaluate((seekTime) => window.D2V.seek(seekTime), time);
    if (frameIndex % CROSSING_STEP === 0) {
      noteShownTexts(shownLog, time, await page.evaluate(() => window.D2V.listShownTexts()));
      // each pair once, with the first and the last moment it was seen and how long it lasted in all: a picture that
      // passes over a name for a moment hides nothing a viewer needs, one that sits on it does
      for (const crossing of await page.evaluate(() => window.D2V.findCrossings())) {
        const key = `${crossing.mover}|${crossing.text}`;
        if (!seenCrossings.has(key)) {
          seenCrossings.set(key, {time: Number(time.toFixed(2)), until: Number(time.toFixed(2)), seconds: 0, ...crossing});
          crossingList.push(seenCrossings.get(key));
          lastSeenFrame.set(key, frameIndex);
          continue;
        }
        const seen = seenCrossings.get(key);
        // time is counted between two samples in a row that both saw it: counting a step per sample made three
        // samples from 0.67 s to 1 s half a second, and a hop past a name was refused
        if (frameIndex - lastSeenFrame.get(key) === CROSSING_STEP) {
          seen.seconds = Number((seen.seconds + CROSSING_STEP / timeline.fps).toFixed(2));
        }
        lastSeenFrame.set(key, frameIndex);
        seen.until = Number(time.toFixed(2));
      }
    }
    if (isLayoutOnly) {
      continue;
    }
    // JPEG at a quality the H.264 encode after it cannot tell apart: a PNG of a full-frame photo took about 0.4 s a
    // frame, so a 24 s scene on a photo ran past the 300 s render limit
    const frameBytes = await page.screenshot({type: "jpeg", quality: FRAME_JPEG_QUALITY});
    await writeFrame(encoder, frameBytes);
  }
  if (!isLayoutOnly) {
    encoder.stdin.end();
    await finished;
  }
  await writeFile(path.join(outputDir, "layout-report.json"),
                  JSON.stringify({snapshots: snapshotList, eventSnapshots: eventSnapshotList, crossings: crossingList,
                                  // the texts on the screen, sampled every `stepSeconds`: `changes` lists the moments the set
                                  // of shown ids changed, `words` what each id said last; the reading-time check reads them
                                  shownTexts: {stepSeconds: Number((CROSSING_STEP / timeline.fps).toFixed(4)),
                                               endSeconds: Number((frameCount / timeline.fps).toFixed(3)),
                                               words: shownLog.words, changes: shownLog.changes},
                                  // each pen stroke written live, for the sound laid under the scene (chalkboard)
                                  penStrokes: await page.evaluate(() => window.D2V.listPenStrokes()),
                                  // each brush stroke a brush_photo scene draws, for the brush's sound laid under the scene
                                  brushStrokes: await page.evaluate(() => window.D2V.listBrushStrokes()),
                                  // every piece a chalkboard scene draws, live or already on the board, with its box
                                  drawnPieces: await page.evaluate(() => window.D2V.listDrawnPieces())},
                                 null, 1));
  await browser.close();

  const seconds = ((Date.now() - startedAt) / 1000).toFixed(1);
  console.log(`rendered ${timeline.scene}: ${frameCount} frames in ${seconds} s`);
}

main().catch((error) => {
  console.error(error.stack || String(error));
  process.exit(1);
});
