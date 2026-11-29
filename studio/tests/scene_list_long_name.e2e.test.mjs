// A long scene name in the scene list, checked in a real browser at three widths: the whole name is shown on more lines,
// inside its card, never cut with an ellipsis.
// Run: node --test --test-timeout=900000 studio/tests/scene_list_long_name.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const READY_LIMIT_MS = 180000;
const ACT_LIMIT_MS = 12000;           // one action or one wait of a test: the page answers inside this or the test fails
const SIZE_LIST = [
  {name: "1440", options: {viewport: {width: 1440, height: 900}}},
  {name: "1100", options: {viewport: {width: 1100, height: 800}}},
  {name: "768", options: {viewport: {width: 768, height: 1024}}},
  {name: "phone", options: {...devices["iPhone 13"], viewport: {width: 390, height: 844}}},
];
const LONG_NAME = "Why a topic is split across many brokers and how each consumer group reads its own partitions";

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let folder;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-long-name-"));
  return new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    const limit = setTimeout(() => reject(new Error("the studio printed no ready line")), READY_LIMIT_MS);
    serverProcess.on("exit", (code) => reject(new Error(`the studio ended with ${code}`)));
    serverProcess.stdout.on("data", (chunk) => {
      const match = String(chunk).match(/Media Vibe Studio on (http:\/\/[^/]+)\//);
      if (match) {
        clearTimeout(limit);
        resolve(match[1]);
      }
    });
  });
}

async function logIn(page) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
}

before(async () => {
  const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
  assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  serverUrl = await startStudio();
  browser = await chromium.launch();
  const page = await browser.newPage();
  await logIn(page);
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Long name", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  const entry = catalogue.templates.find((one) => one.name === "chapter");
  const scene = model.buildSceneFromTemplate(entry, "scene-1", LONG_NAME, project.resolution);
  scene.animations = scene.animations.map((animation, index) => ({...animation, words: `Sentence ${index + 1} says one short thing.`}));
  project.scenes = [scene];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  folder = made.folder;
  await page.close();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  if (projectsDir) {
    rmSync(projectsDir, {recursive: true, force: true});
  }
});

for (const size of SIZE_LIST) {
  describe(`the scene list at ${size.name}`, () => {
    test(`a long scene name is shown whole on more lines inside its card (defect) ${size.name}`, async () => {
      // Defect: a long scene name was cut to one line with "...", so its end could not be read in the scene list.
      // Fix: the name wraps onto more lines inside its card.
      const context = await browser.newContext({...size.options, reducedMotion: "reduce"});
      const page = await context.newPage();
      page.setDefaultTimeout(ACT_LIMIT_MS);
      await logIn(page);
      await page.goto(`${serverUrl}/#/project/${folder}`);
      await page.reload();
      await page.getByRole("button", {name: "All projects"}).waitFor();
      // on a narrow screen the page shows one panel at a time, picked from its "Panels" tabs
      const panelTabs = page.getByRole("tablist", {name: "Panels"});
      if (await panelTabs.isVisible()) {
        await panelTabs.getByRole("tab", {name: "Scenes"}).click();
      }
      const name = page.locator(".scene-card .scene-text strong").first();
      await name.waitFor();
      const measure = await name.evaluate((element) => {
        const card = element.closest(".scene-card").getBoundingClientRect();
        const box = element.getBoundingClientRect();
        const lineHeight = parseFloat(getComputedStyle(element).lineHeight) || parseFloat(getComputedStyle(element).fontSize) * 1.3;
        return {text: element.textContent, isCut: element.scrollWidth > element.clientWidth + 1, lines: box.height / lineHeight,
                isInside: box.left >= card.left - 0.5 && box.right <= card.right + 0.5 && box.bottom <= card.bottom + 0.5};
      });
      assert.equal(measure.text, LONG_NAME, "the card holds the whole name");
      assert.equal(measure.isCut, false, "no part of the name runs past its box");
      assert.ok(measure.lines > 1.5, `the name takes more than one line (${measure.lines.toFixed(2)} lines)`);
      assert.ok(measure.isInside, "the name lies inside its card");
      await expectNoSidewaysOverflow(page);
      await page.screenshot({path: path.join(REPO_ROOT, "temp", "scene-editor-leftovers", `scene-list-${size.name}.png`)});
      await context.close();
    });
  });
}
