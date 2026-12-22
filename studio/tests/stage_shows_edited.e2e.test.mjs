// While a person edits the content, the thing being edited is on the picture, and the picture moves only when it is not.
// Run: node --test --test-timeout=900000 studio/tests/stage_shows_edited.e2e.test.mjs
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-stage-shows-"));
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

test("the picture stays when the edited thing is on it, and goes to the first animation that shows it when it is not (defect)", async () => {
  // Defect: the cursor in any content box moved the picture to the last animation, so the next click met another picture.
  // Fix: the page is asked whether it shows the thing the box belongs to, and the picture moves only when it does not.
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Stage shows", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  const scene = model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === "versus"), "scene-1", "Versus");   // names from animation 1 on, results from 2, the winner in 3
  project.scenes = [scene];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  const count = scene.animations.length;
  assert.equal(count, 3, "the example holds an animation after the one that brings the results");
  await page.getByText(`Animation 1 of ${count}`).first().waitFor({timeout: SEEN_LIMIT_MS});
  await page.locator('[data-page-state="drawn"]').waitFor({timeout: SEEN_LIMIT_MS});
  const boxOf = (place) => page.locator(`.panel-details [data-field-path="${place}"] input`).first();

  // the result is not on the picture yet: the first animation that shows it, never the last one
  await boxOf("sides.0.result").click();
  await page.getByText(`Animation 2 of ${count}`).first().waitFor({timeout: SEEN_LIMIT_MS});

  // the name is on the picture in every animation: typing it leaves the picture where it is, also once the new build is drawn
  await page.getByRole("button", {name: "Scene 1, animation 1"}).first().click();
  await page.getByText(`Animation 1 of ${count}`).first().waitFor({timeout: SEEN_LIMIT_MS});
  await boxOf("sides.0.name").fill("Bread");
  await page.frameLocator(".frame iframe").last().getByText("Bread", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
  assert.equal(await page.getByText(`Animation 1 of ${count}`).count() > 0, true, "the picture stays at animation 1");
});
