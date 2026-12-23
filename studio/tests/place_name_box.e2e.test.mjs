// A place on earth is found by its name, in a real browser at 1280 px and on a 390 px phone: the box offers the places that start with what is typed, the
// chosen one sets the pin, and the list stands open only while its box is typed in. No model is called.
// Run: node --test --test-timeout=900000 studio/tests/place_name_box.e2e.test.mjs   (MVS_KEEP_BUILT_PAGE=1 runs on the page as it was last built)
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
const READY_LIMIT_MS = 180000;     // the server imports the program first
const SAVE_LIMIT_MS = 30000;
const SIZE_LIST = [
  {name: "desktop", options: {viewport: {width: 1280, height: 800}}},
  {name: "phone", options: {...devices["iPhone 13"], viewport: {width: 390, height: 844}}},
];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;

before(async () => {
  if (!process.env.MVS_KEEP_BUILT_PAGE && !process.env.MVS_PAGE_DIR) {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8", shell: process.platform === "win32"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-place-name-"));
  const pythonPath = process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python";
  serverUrl = await new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, pythonPath), ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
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
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  rmSync(projectsDir, {recursive: true, force: true, maxRetries: 10, retryDelay: 200});
});

// Make a project of one globe scene with the tool's example and open its form.
async function openGlobeScene(page, size) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: `Globe ${size.name}`, kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((tool) => tool.name === "globe"), "scene-1", "Two cities", project.resolution)];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  if (size.name === "phone") {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
  }
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Tool"}).click();
  return page.getByRole("combobox", {name: "Name of the place", exact: true});
}

describe("a place on earth", () => {
  for (const size of SIZE_LIST) {
    test(`is found by its name, and its list closes when the box is left (${size.name}) defect`, async () => {
      // The defect: the list of places stayed open over the boxes under it after the person had gone on to another box.
      // The fix: it stands open only while its own box is typed in.
      const context = await browser.newContext(size.options);
      const page = await context.newPage();
      const boxes = await openGlobeScene(page, size);
      const list = page.getByRole("option");
      await boxes.first().scrollIntoViewIfNeeded();
      await boxes.first().fill("Lond");
      await list.filter({hasText: "London, Canada"}).waitFor();
      await expectNoSidewaysOverflow(page);

      const [answer] = await Promise.all([
        page.waitForResponse((response) => response.request().method() === "PUT" && response.request().postData()?.includes("\"London\""), {timeout: SAVE_LIMIT_MS}),
        page.getByRole("option", {name: "London, United Kingdom"}).click(),
      ]);
      const place = JSON.parse(answer.request().postData()).scenes[0].data.places[0];
      assert.deepEqual([place.label, Math.round(place.lat * 10) / 10, Math.round(place.lon * 10) / 10], ["London", 51.5, -0.1]);
      assert.equal(await list.filter({visible: true}).count(), 0, "a choice closes the list");

      await boxes.first().fill("Rom");
      await list.filter({hasText: "Rome, Italy"}).waitFor();
      await boxes.nth(1).focus();
      await list.filter({hasText: "Rome, Italy"}).waitFor({state: "hidden"});
      assert.equal(await list.filter({visible: true}).count(), 0, "no list stands open once the box is left");

      await boxes.first().fill("Copenh");
      await list.filter({hasText: "Copenhagen, Denmark"}).waitFor();
      await boxes.first().fill("Copenhagen");
      await list.filter({hasText: "Copenhagen, Denmark"}).waitFor();
      await boxes.first().press("Enter");
      await list.filter({hasText: "Copenhagen, Denmark"}).waitFor({state: "hidden"});
      assert.equal(await boxes.first().inputValue(), "Copenhagen", "Enter keeps the name as it was typed");
      await context.close();
    });
  }
});
