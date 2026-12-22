// The tool picker shows one card for tools that do the same job, with each of them as a style on that card.
// Run: node --test --test-timeout=900000 studio/tests/picker_one_card_per_job.e2e.test.mjs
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-families-"));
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

test("tools that do the same job share one card, and every one of them can still be picked there", async () => {
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Families", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === "pie"), "scene-1", "Pie")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  await page.getByRole("button", {name: "Change tool"}).click({timeout: SEEN_LIMIT_MS});
  const picker = page.getByRole("dialog");

  const styles = picker.getByRole("group", {name: "Styles of Idea and its parts"});
  await styles.waitFor({timeout: SEEN_LIMIT_MS});
  for (const name of ["tree", "mind_map", "breakdown"]) {
    assert.equal(await picker.locator(`button[aria-label="Tool ${name}"]`).count(), 1, name);
    assert.equal(await styles.locator(`button[aria-label="Tool ${name}"]`).count(), 1, name);
  }
  // one card: the family has one picture, not three
  const card = picker.getByRole("listitem").filter({has: page.getByRole("group", {name: "Styles of Idea and its parts"})});
  assert.equal(await card.count(), 1);
  assert.equal(await card.locator(".tool-thumb").count(), 1);
  // a search shows the family once too, with the picture of the look it found
  await picker.getByLabel("Search tools").fill("mind map");
  await picker.getByRole("button", {name: "Idea and its parts, drawn as mind map"}).waitFor({timeout: SEEN_LIMIT_MS});
  assert.equal(await card.count(), 1);
  await picker.getByLabel("Search tools").fill("");
  await styles.locator('button[aria-label="Tool mind_map"]').click();
  await picker.waitFor({state: "detached", timeout: SEEN_LIMIT_MS});
  const stage = page.frameLocator("iframe[title='Scene page']");
  await stage.getByText("A web page", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});

  // the form offers the same looks: a click draws the scene that way and keeps its content
  await page.getByLabel("Name of the middle", {exact: false}).or(page.locator('[data-field-path="centre.label"] input, [data-field-path="centre.label"] textarea')).first().fill("Our shop");
  await stage.getByText("Our shop", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
  await page.getByRole("radio", {name: "Drawn as tree"}).click();
  await stage.getByText("Our shop", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
  assert.equal(await page.getByRole("radio", {name: "Drawn as tree"}).getAttribute("aria-checked"), "true");
  assert.match(await page.locator(".undo-notice").innerText(), /^Drawn as tree\./);
});
