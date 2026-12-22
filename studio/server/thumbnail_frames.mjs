// Draws one small still of each scene in a list, for the scene list, the tool picker and the start screen: each scene's
// template page is laid out at the video's real size, moved to the second asked for, and screenshotted at a fraction of
// its size (Chromium's device scale factor). One browser draws them all; a scene that cannot be drawn is reported by its
// own line and never stops the others.
//
// Usage: node studio/server/thumbnail_frames.mjs --jobs <jobs.json> --templates-dir <the program's renderer_web/templates>
//                                                [--max-side 320]
// A job is {"timeline": ..., "style": ..., "second": 1.5, "output": "<picture.jpg>"}. Every job prints one JSON line:
// {"output": ..., "ok": true} or {"output": ..., "ok": false, "error": "..."}.

import {readFile} from "node:fs/promises";
import path from "node:path";
import {pathToFileURL} from "node:url";
import {parseArgs} from "node:util";

import {chromium} from "playwright";

const JPEG_QUALITY = 72;
const DEFAULT_MAX_SIDE = 320;                 // the longer side of the still, in pixels
const PAGE_LIMIT_MS = 20000;                  // a template page that has not drawn its scene by then is reported

async function drawStill(browser, job, templatesDir, maxSide) {
  const [width, height] = job.timeline.resolution;
  const page = await browser.newPage({viewport: {width, height}, deviceScaleFactor: maxSide / Math.max(width, height)});
  try {
    page.setDefaultTimeout(PAGE_LIMIT_MS);
    let pageError = null;
    page.on("pageerror", (error) => { pageError = error; });
    await page.goto(pathToFileURL(path.resolve(templatesDir, `${job.timeline.template}.html`)).href);
    await page.evaluate(async ([timeline, style]) => window.D2V.loadScene(timeline, style),
                        [{...job.timeline, layoutMode: ""}, job.style]);
    // the job's second is the end of the scene's first animation; the page may name an earlier one, where more of it is there
    await page.evaluate((second) => window.D2V.seek(window.D2V.findAnimationMoment(1, second)), job.second);
    if (pageError) {
      throw pageError;
    }
    await page.screenshot({type: "jpeg", quality: JPEG_QUALITY, path: job.output});
  } finally {
    await page.close();
  }
}

async function main() {
  const {values: options} = parseArgs({options: {jobs: {type: "string"}, "templates-dir": {type: "string"},
                                                 "max-side": {type: "string"}}});
  const jobList = JSON.parse(await readFile(options["jobs"], "utf8"));
  const maxSide = Number(options["max-side"] || DEFAULT_MAX_SIDE);
  const browser = await chromium.launch({args: ["--allow-file-access-from-files"]});
  try {
    for (const job of jobList) {
      try {
        await drawStill(browser, job, options["templates-dir"], maxSide);
        console.log(JSON.stringify({output: job.output, ok: true}));
      } catch (error) {
        console.log(JSON.stringify({output: job.output, ok: false, error: String(error.message || error).slice(0, 300)}));
      }
    }
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  console.error(error.stack || String(error));
  process.exit(1);
});
