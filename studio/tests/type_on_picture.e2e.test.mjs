// A double-click on a text of the picture opens a box over it: what is typed there is the scene's own text.
// Run: node --test --test-timeout=900000 studio/tests/type_on_picture.e2e.test.mjs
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-type-on-picture-"));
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

test("a double-click on a text of the picture opens a box there, and what is typed is saved and drawn", async () => {
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Type on picture", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === "pie"), "scene-1", "Pie")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  const label = page.frameLocator("iframe[title='Scene page']").getByText("Search", {exact: true}).first();
  await label.waitFor({timeout: SEEN_LIMIT_MS});
  const box = await label.boundingBox();

  await page.mouse.dblclick(box.x + box.width / 2, box.y + box.height / 2);
  const typing = page.getByRole("textbox", {name: "Type on the picture"});
  await typing.waitFor({timeout: SEEN_LIMIT_MS});
  assert.equal(await typing.inputValue(), "Search");
  // words longer than the box go to a second line instead of running out of sight
  await page.keyboard.type("Wide search words here");
  assert.equal(await typing.evaluate((box) => box.scrollWidth <= box.clientWidth && box.scrollHeight <= box.clientHeight + 1), true);
  await typing.fill("");
  await page.keyboard.type("Google");
  await page.keyboard.press("Enter");

  await typing.waitFor({state: "hidden", timeout: SEEN_LIMIT_MS});
  await page.frameLocator("iframe[title='Scene page']").getByText("Google", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
  const saved = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  assert.equal(saved.scenes[0].data.slices[0].label, "Google");
  // a double-click on a slice's percentage types its size, not its name
  const share = page.frameLocator("iframe[title='Scene page']").getByText(/^\d+%$/).first();
  await share.waitFor({timeout: SEEN_LIMIT_MS});
  const spot = await share.boundingBox();
  await page.mouse.dblclick(spot.x + spot.width / 2, spot.y + spot.height / 2);
  await typing.waitFor({timeout: SEEN_LIMIT_MS});
  assert.equal(await typing.inputValue(), String(saved.scenes[0].data.slices[0].value));
});
