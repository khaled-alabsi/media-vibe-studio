// Opens web template pages in headless Chromium, builds each scene from a timeline, seeks to a second and reads what
// the page drew. The tests of a template's settings use it, so a setting is checked on the drawn page and not on the
// contract's words.
//
// Usage: node web_page_probe.mjs --jobs <jobs.json> --output <results.json>
//   jobs.json: [{"templatesDir": "<folder of the template pages>", "timeline": {...}, "style": {...}, "seek": 3.9,
//                "expression": "() => <anything the page can answer>"}]
//   results.json: one {"value": <the expression's answer>} or {"error": "<the page's error>"} for each job, in order.
//   The expression `"snapshot"` is the facts of every element of the stage that do not depend on a font's width:
//   tag, class, own text, colours, strokes, font size, corners and an svg shape's numbers. A page that draws the same
//   facts draws the same picture, so the tests compare it with what the page drew before a setting was added.

import {readFile, writeFile} from "node:fs/promises";
import path from "node:path";
import {pathToFileURL} from "node:url";
import {parseArgs} from "node:util";

import {chromium} from "playwright";

import {listBrowserFlags} from "../../renderer_web/browser_flags.mjs";

// Everything a viewer sees of a stage that no font changes: shown as a list, one entry per element.
const SNAPSHOT_SOURCE = `() => {
  const colourNames = ["color", "backgroundColor", "fill", "stroke", "strokeWidth", "strokeOpacity", "fontSize",
                       "borderRadius", "borderTopWidth", "borderTopColor", "boxShadow", "opacity"];
  const shapeNames = ["d", "points", "r", "cx", "cy", "x1", "y1", "x2", "y2", "rx"];
  const facts = [];
  for (const element of document.getElementById("stage").querySelectorAll("*")) {
    const style = getComputedStyle(element);
    const fact = {tag: element.tagName.toLowerCase(), className: String(element.getAttribute("class") || "")};
    fact.text = [...element.childNodes].filter((node) => node.nodeType === 3).map((node) => node.textContent).join("");
    for (const name of colourNames) {
      fact[name] = style[name];
    }
    for (const name of shapeNames) {
      if (element.hasAttribute(name)) {
        fact["attr:" + name] = element.getAttribute(name);
      }
    }
    facts.push(fact);
  }
  return facts;
}`;

function parseArguments() {
  const {values} = parseArgs({options: {"jobs": {type: "string"}, "output": {type: "string"}}});
  for (const name of ["jobs", "output"]) {
    if (!values[name]) {
      throw new Error(`--${name} is required`);
    }
  }

  return values;
}

async function runJob(browser, job) {
  const [width, height] = job.timeline.resolution;
  const page = await browser.newPage({viewport: {width, height}, deviceScaleFactor: 1});
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  try {
    const pagePath = path.join(job.templatesDir, `${job.timeline.template}.html`);
    await page.goto(pathToFileURL(pagePath).href);
    await page.evaluate(async ([timeline, style]) => window.D2V.loadScene(timeline, style), [job.timeline, job.style]);
    await page.evaluate((time) => window.D2V.seek(time), job.seek);
    if (job.screenshot) {                    // a picture of the scene at that second, to look at by eye
      await page.screenshot({path: job.screenshot});
    }
    const source = job.expression === "snapshot" ? SNAPSHOT_SOURCE : job.expression;
    const value = await page.evaluate(`(${source})()`);

    return errors.length > 0 ? {error: errors.join("; ")} : {value};
  } catch (error) {
    return {error: errors.length > 0 ? errors.join("; ") : String(error.message || error)};
  } finally {
    await page.close();
  }
}

async function main() {
  const options = parseArguments();
  const jobList = JSON.parse(await readFile(options["jobs"], "utf8"));
  const templateList = [...new Set(jobList.map((job) => job.timeline.template))];
  const browser = await chromium.launch({args: await listBrowserFlags(jobList[0].templatesDir, templateList)});
  const resultList = [];
  try {
    for (const job of jobList) {
      resultList.push(await runJob(browser, job));
    }
  } finally {
    await browser.close();
  }
  await writeFile(options["output"], JSON.stringify(resultList));
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
