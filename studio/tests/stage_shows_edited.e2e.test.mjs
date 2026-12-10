// While a person edits the content, the picture shows the finished scene, so the thing being edited is on it.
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

test("the picture moves to the finished scene when the cursor goes into a content box", async () => {
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Stage shows", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  const scene = model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === "matrix"), "scene-1", "Matrix");
  project.scenes = [scene];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  const count = scene.animations.length;
  assert.ok(count > 1, "the example holds more than one animation");
  await page.getByText(`Animation 1 of ${count}`).first().waitFor({timeout: SEEN_LIMIT_MS});

  await page.locator(".panel-details .list-item input").first().click();

  await page.getByText(`Animation ${count} of ${count}`).first().waitFor({timeout: SEEN_LIMIT_MS});
});
