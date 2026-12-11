// On a phone a scene is added from the Scenes tab: the component bar, which adds one on a wide screen, is not there.
// Run: node --test --test-timeout=900000 studio/tests/phone_add_scene.e2e.test.mjs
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-phone-add-"));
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

test("on a phone the Scenes tab adds a scene", async () => {
  const context = await browser.newContext({...devices["iPhone 13"]});
  const page = await context.newPage();
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Phone add", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === "pie"), "scene-1", "Pie")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  await page.getByTestId("frame").waitFor({timeout: SEEN_LIMIT_MS});
  await page.getByRole("tab", {name: "Scenes"}).click();
  if (process.env.MVS_SHOT_DIR) {      // a picture of the tab, to look at the button
    await page.screenshot({path: path.join(process.env.MVS_SHOT_DIR, "phone-add-scene.png")});
  }
  await page.getByRole("button", {name: "Add scene", exact: true}).click({timeout: SEEN_LIMIT_MS});
  const picker = page.getByRole("dialog", {name: "Add a scene with this tool"});
  // the kinds of tool are one row to swipe, so the tools themselves are in sight when the list opens
  const kinds = await picker.getByRole("group", {name: "Kinds of tool"}).boundingBox();
  assert.ok(kinds.height < 60, `the kinds take ${kinds.height} px`);
  if (process.env.MVS_SHOT_DIR) {
    await page.screenshot({path: path.join(process.env.MVS_SHOT_DIR, "phone-picker.png")});
  }
  await picker.getByLabel("Search tools").fill("chapter");
  await picker.getByRole("button", {name: "Tool chapter", exact: true}).click({timeout: SEEN_LIMIT_MS});
  await picker.waitFor({state: "hidden", timeout: SEEN_LIMIT_MS});
  // the new scene is shown first, not its settings
  await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View", selected: true}).waitFor({timeout: SEEN_LIMIT_MS});
  await page.getByRole("tab", {name: "Scenes"}).click();
  assert.equal(await page.locator(".panel-scenes .scene-card").count(), 2);
  // a part (words, a picture, the avatar, a tool) is added from the View tab, beside Play
  await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).click();
  await page.getByRole("button", {name: "Add a part or a scene"}).click({timeout: SEEN_LIMIT_MS});
  const bar = page.getByRole("toolbar", {name: "Components"});
  await bar.getByRole("button", {name: "Add Avatar"}).waitFor({timeout: SEEN_LIMIT_MS});
  // the sheet stands over the tab bar: its last button can be tapped, nothing lies on it
  // while the sheet slides in its buttons cannot be hit yet: wait until each can, and name the ones that never can
  const listCovered = () => bar.getByRole("button").evaluateAll((list) => list.filter((element) => {
    const box = element.getBoundingClientRect();
    const hit = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
    return !element.contains(hit);
  }).map((element) => element.getAttribute("aria-label") || element.textContent));
  let covered = await listCovered();
  for (const started = Date.now(); covered.length > 0 && Date.now() - started < SEEN_LIMIT_MS; covered = await listCovered()) {
    await page.evaluate(() => new Promise(requestAnimationFrame));
  }
  assert.deepEqual(covered, [], "every button of the sheet can be tapped");
  if (process.env.MVS_SHOT_DIR) {
    await page.screenshot({path: path.join(process.env.MVS_SHOT_DIR, "phone-add-part.png")});
  }
  await page.keyboard.press("Escape");
  await bar.waitFor({state: "hidden", timeout: SEEN_LIMIT_MS});
  if (process.env.MVS_SHOT_DIR) {
    await page.screenshot({path: path.join(process.env.MVS_SHOT_DIR, "phone-view-tab.png")});
  }
  await context.close();
});
