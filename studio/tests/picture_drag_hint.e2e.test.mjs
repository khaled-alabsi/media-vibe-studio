// The picture shows what can be dragged and where it can be dropped: a grab hand over a thing that moves, and an
// outline around the thing it would be dropped on.
// Run: node --test --test-timeout=900000 studio/tests/picture_drag_hint.e2e.test.mjs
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-drag-hint-"));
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

test("a tree node shows a grab hand, and the node it would hang under is outlined while it is dragged", async () => {
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Drag hint", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === "tree"), "scene-1", "Tree")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  const readMiddle = async (field) => {
    const marked = page.frameLocator("iframe[title='Scene page']").locator(`[data-field='${field}']`).first();
    await marked.waitFor({timeout: SEEN_LIMIT_MS});
    const box = await marked.boundingBox();
    return {x: box.x + box.width / 2, y: box.y + box.height / 2};
  };
  const readCursor = (point) => page.evaluate(({x, y}) => getComputedStyle(document.elementFromPoint(x, y)).cursor, point);
  const outline = page.locator(".picture-drop-target");

  const node = await readMiddle("root.children.0");
  const other = await readMiddle("root.children.1");
  const root = await readMiddle("root");
  await page.mouse.move(root.x, root.y);          // the root does not move
  assert.notEqual(await readCursor(root), "grab");
  await page.mouse.move(node.x, node.y);
  assert.equal(await readCursor(node), "grab");
  await page.mouse.down();
  await page.mouse.move(other.x, other.y, {steps: 8});
  await outline.waitFor({timeout: SEEN_LIMIT_MS});
  const box = await outline.boundingBox();
  assert.ok(box.x < other.x && other.x < box.x + box.width && box.y < other.y && other.y < box.y + box.height,
            `the outline stands elsewhere: ${JSON.stringify(box)}`);
  await page.mouse.up();
  await outline.waitFor({state: "detached", timeout: SEEN_LIMIT_MS});
});
