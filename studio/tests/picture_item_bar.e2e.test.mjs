// On a desktop, a click on an item of the picture shows a bar on the picture: move it, add another, remove it.
// Run: node --test --test-timeout=900000 studio/tests/picture_item_bar.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built (to see the test fail on older code).
import {after, before, test} from "node:test";
import "./no_local_settings.mjs";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium} from "playwright";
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-item-bar-"));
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

test("a slice clicked on the picture is moved, added to and removed from the bar on the picture", async () => {
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Item bar", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === "pie"), "scene-1", "Pie")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  const readNames = async () => (await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json())
    .scenes[0].data.slices.map((slice) => slice.label);
  // do `action` and give back once the save it causes has been answered
  const saveAfter = async (action) => {
    const saved = page.waitForResponse((response) => response.request().method() === "PUT" && response.url().endsWith(`/api/projects/${made.folder}`),
                                       {timeout: SEEN_LIMIT_MS});
    await action();
    await saved;
  };
  const clickText = async (text) => {
    const label = page.frameLocator("iframe[title='Scene page']").getByText(text, {exact: true}).first();
    await label.waitFor({timeout: SEEN_LIMIT_MS});
    const box = await label.boundingBox();
    await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  };

  await clickText("Social");
  const bar = page.getByRole("toolbar", {name: "Social picked"});
  await saveAfter(() => bar.getByRole("button", {name: "Move earlier"}).click({timeout: SEEN_LIMIT_MS}));
  assert.deepEqual(await readNames(), ["Social", "Search", "Direct"]);
  await saveAfter(() => bar.getByRole("button", {name: "Remove Social"}).click());
  assert.deepEqual(await readNames(), ["Search", "Direct"]);
  await clickText("Direct");
  await saveAfter(() => page.getByRole("toolbar", {name: "Direct picked"}).getByRole("button", {name: "Add"}).click({timeout: SEEN_LIMIT_MS}));
  assert.deepEqual(await readNames(), ["Search", "Direct", "New"], "the new slice stands after the picked one, with none of the example's words");
  await page.getByRole("toolbar", {name: "New picked"}).waitFor({timeout: SEEN_LIMIT_MS});
  await saveAfter(() => page.keyboard.type("Gym", {delay: 30}));
  await page.waitForTimeout(1500);
  assert.deepEqual(await readNames(), ["Search", "Direct", "Gym"], "typing named the new slice");
});
