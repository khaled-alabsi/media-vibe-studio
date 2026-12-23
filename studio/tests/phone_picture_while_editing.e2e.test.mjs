// On a phone the picture stays on top of the Details tab, so what you type shows on it while you type.
// Run: node --test --test-timeout=900000 studio/tests/phone_picture_while_editing.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built (to see the test fail on older code).
import {after, before, test} from "node:test";
import "./no_local_settings.mjs";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const IS_WINDOWS = process.platform === "win32";
const PYTHON = path.join(REPO_ROOT, ".venv", IS_WINDOWS ? "Scripts/python.exe" : "bin/python");
const READY_LIMIT_MS = 180000;          // the server imports d2v first
const SEEN_LIMIT_MS = 15000;

let browser;
let serverProcess;
let serverUrl;
let projectsDir;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-phone-picture-"));
  return new Promise((resolve, reject) => {
    serverProcess = spawn(PYTHON, ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"], env: {...process.env, PYTHONUTF8: "1", PYTHONUNBUFFERED: "1"}});
    const limit = setTimeout(() => reject(new Error("the studio printed no ready line")), READY_LIMIT_MS);
    let errorText = "";
    serverProcess.stderr.on("data", (chunk) => { errorText += chunk; });
    serverProcess.on("exit", (code) => reject(new Error(`the studio ended with ${code}: ${errorText}`)));
    serverProcess.stdout.on("data", (chunk) => {
      const match = String(chunk).match(/Media Vibe Studio on (http:\/\/[^/]+)\//);
      if (match) {
        clearTimeout(limit);
        resolve(match[1]);
      }
    });
  });
}

before(async () => {
  if (!process.env.MVS_KEEP_BUILT_PAGE) {
    const build = spawnSync("npm run build:studio", {cwd: REPO_ROOT, encoding: "utf8", shell: true});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  serverUrl = await startStudio();
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  if (projectsDir) {
    rmSync(projectsDir, {recursive: true, force: true, maxRetries: 5});
  }
});

test("on a phone the picture stays above the details while you type", async () => {
  const context = await browser.newContext({...devices["iPhone 13"]});
  const page = await context.newPage();
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Phone picture", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === "pie"), "scene-1", "Pie")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  const picture = page.getByTestId("frame");
  await picture.waitFor({timeout: SEEN_LIMIT_MS});
  await page.getByRole("tab", {name: "Details"}).click();
  await picture.waitFor({state: "visible", timeout: SEEN_LIMIT_MS});
  const stage = await page.getByTestId("drop-area").boundingBox();
  const details = await page.locator(".panel-details").boundingBox();
  assert.ok(stage.height >= 150 && stage.y + stage.height <= details.y + 1,
            `the picture does not stand above the details: ${JSON.stringify({stage, details})}`);
  assert.ok(details.height >= 300, `the details keep too little room: ${details.height}`);
  assert.equal(await page.getByRole("button", {name: "Play", exact: true}).isVisible(), false);
  const box = page.locator(".panel-details input[value='Search']");
  await box.fill("Newsletters", {timeout: SEEN_LIMIT_MS});
  await page.frameLocator("iframe[title='Scene page']").getByText("Newsletters", {exact: true}).first()
    .waitFor({state: "visible", timeout: SEEN_LIMIT_MS});

  // Defect: the second of two quick taps on the words of the picture pressed a button of the form the first one had opened.
  // Fix: a form that has just opened takes no tap for a moment.
  await page.getByRole("tab", {name: "View"}).click();
  const title = page.frameLocator("iframe[title='Scene page']").locator(".d2v-header");
  await title.waitFor({state: "visible", timeout: SEEN_LIMIT_MS});
  const watched = page.evaluate(() => new Promise((resolve) => {
    const editor = document.querySelector(".editor");
    const details = document.querySelector(".panel-details");
    const isTapTaken = () => {
      const {left, top, width, height} = details.getBoundingClientRect();
      return details.contains(document.elementFromPoint(left + width / 2, top + height / 2));
    };
    new MutationObserver((_, observer) => {
      if (editor.dataset.tab === "details") {
        observer.disconnect();
        const quickTap = {isOpen: details.getBoundingClientRect().height > 0, isTaken: isTapTaken()};
        setTimeout(() => resolve([quickTap, isTapTaken()]), 700);
      }
    }).observe(editor, {attributes: true, attributeFilter: ["data-tab"]});
  }));
  const spot = await title.boundingBox();
  await page.touchscreen.tap(spot.x + spot.width / 2, spot.y + spot.height / 2);
  const [quick, later] = await watched;
  assert.deepEqual(quick, {isOpen: true, isTaken: false}, "a second quick tap presses nothing in the form");
  assert.equal(later, true, "a moment later the form takes taps");
  await context.close();
});
