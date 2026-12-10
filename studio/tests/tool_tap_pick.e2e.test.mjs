// A tap on a thing a tool drew in the live view opens that thing's item in the form: a tap on a flowchart's box tints the
// box's item and puts the cursor in its text, by the place the page marked on it (`data-field`), not by matching its words.
// Run: node --test --test-timeout=900000 studio/tests/tool_tap_pick.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built (to see the test fail on older code).
import {after, before, describe, test} from "node:test";
import "./no_local_settings.mjs";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium} from "playwright";
import * as model from "../web/src/project_model.js";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "tool-tap-pick");
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const DRAWN_LIMIT_MS = 90000;           // d2v builds the scene's timeline, then the tool's page draws it
const SEEN_LIMIT_MS = 15000;            // a part that is already on the page shows within this

let browser;
let serverProcess;
let serverUrl;
let projectsDir;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-tool-tap-"));
  return new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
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
}

before(async () => {
  if (!process.env.MVS_KEEP_BUILT_PAGE) {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  mkdirSync(SHOT_DIR, {recursive: true});
  serverUrl = await startStudio();
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  if (projectsDir) {
    rmSync(projectsDir, {recursive: true, force: true});
  }
});

// Log in, make a project of one scene drawn with `toolName` and filled with the tool's example, and open it.
async function openToolProject(page, name, toolName) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name, kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  const scene = model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === toolName), "scene-1", name);
  project.scenes = [scene];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  return scene;
}

// Give me the point of the page (CSS pixels) at the middle of the first element the tool's page marked with `field`.
async function findMarkedPoint(page, field) {
  const view = page.frameLocator('iframe[title="Scene page"]:not(.loading)');
  await view.locator(`[data-field="${field}"]`).first().waitFor({state: "visible", timeout: DRAWN_LIMIT_MS});
  const frame = page.locator('iframe[title="Scene page"]:not(.loading)');
  const frameBox = await frame.boundingBox();
  const inner = await frame.evaluate((element, wanted) => {
    const marked = [...element.contentDocument.querySelectorAll(`[data-field="${wanted}"]`)].find((candidate) => candidate.tagName === "DIV");
    const box = marked.getBoundingClientRect();
    return {width: element.contentWindow.innerWidth, x: box.x + box.width / 2, y: box.y + box.height / 2};
  }, field);
  const scale = frameBox.width / inner.width;
  return {x: frameBox.x + inner.x * scale, y: frameBox.y + inner.y * scale};
}

describe("a tap on a tool's drawing picks its item in the form", () => {
  test("a tap on a flowchart's box tints that box's item and puts the cursor in its text", async () => {
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    const scene = await openToolProject(page, "Tap a box", "flowchart");
    const wanted = scene.data.nodes[2];
    // played to its end, so every box is drawn
    await page.keyboard.press("End");
    const point = await findMarkedPoint(page, "nodes.2");
    const details = page.locator(".panel-details");
    assert.equal(await details.locator(".list-item.is-picked-item").count(), 0, "no item is tinted before the tap");
    await page.mouse.click(point.x, point.y);
    const tinted = details.locator(".list-item.is-picked-item");
    await tinted.waitFor({timeout: SEEN_LIMIT_MS});
    assert.equal(await tinted.getAttribute("data-field-path"), "nodes.2", "the tapped box's item is the one tinted");
    const focused = await page.evaluate(() => ({value: document.activeElement.value,
                                                 selected: document.activeElement.selectionEnd - document.activeElement.selectionStart}));
    assert.equal(focused.value, wanted.label, "the cursor is in the box's text");
    assert.equal(focused.selected, wanted.label.length, "the box's words are selected, so typing replaces them");
    await page.screenshot({path: path.join(SHOT_DIR, "flowchart-box-picked.png")});
    await page.close();
  });

  test("on a phone a tap on a box keeps the drawing in sight and puts the box's words under it", async () => {
    const context = await browser.newContext({viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true});
    const page = await context.newPage();
    const scene = await openToolProject(page, "Tap on a phone", "flowchart");
    const wanted = scene.data.nodes[2];
    await page.keyboard.press("End");
    const point = await findMarkedPoint(page, "nodes.2");
    await page.touchscreen.tap(point.x, point.y);
    const strip = page.getByRole("group", {name: `${wanted.label} picked`});
    await strip.waitFor({timeout: SEEN_LIMIT_MS});
    assert.ok(await page.locator('iframe[title="Scene page"]').first().isVisible(), "the drawing is still on the screen");
    const wordsBox = strip.getByLabel("Write the picked thing");
    assert.equal(await wordsBox.inputValue(), wanted.label, "the box under the drawing holds the box's words");
    await wordsBox.fill("Make a session");
    await page.getByRole("group", {name: "Make a session picked"}).waitFor({timeout: SEEN_LIMIT_MS});
    await page.screenshot({path: path.join(SHOT_DIR, "phone-box-picked.png")});
    await page.getByRole("button", {name: "Remove Make a session", exact: true}).click();
    await page.getByRole("group", {name: "Under the board"}).waitFor({timeout: SEEN_LIMIT_MS});
    await context.close();
  });

  test("a map's pin dragged to the right on the live view moves its place east", async () => {
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    const scene = await openToolProject(page, "Drag a pin", "map");
    await page.keyboard.press("End");
    const point = await findMarkedPoint(page, "places.0");
    const lonBox = page.locator('.panel-details [data-field-path="places.0.lon"] input').first();
    await lonBox.waitFor({state: "attached", timeout: SEEN_LIMIT_MS});
    assert.equal(Number(await lonBox.inputValue()), scene.data.places[0].lon);
    await page.mouse.move(point.x, point.y);
    await page.mouse.down();
    await page.mouse.move(point.x + 30, point.y, {steps: 5});
    await page.mouse.move(point.x + 60, point.y, {steps: 5});
    await page.mouse.up();
    await page.waitForFunction((before) => {
      const box = document.querySelector('.panel-details [data-field-path="places.0.lon"] input');
      return box && Number(box.value) > before;
    }, scene.data.places[0].lon, {timeout: SEEN_LIMIT_MS});
    await page.screenshot({path: path.join(SHOT_DIR, "map-pin-dragged.png")});
    await page.close();
  });

  test("a click a few pixels beside a thin arrow still picks the arrow", async () => {
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    await openToolProject(page, "Tap an arrow", "flowchart");
    await page.keyboard.press("End");
    const view = page.frameLocator('iframe[title="Scene page"]:not(.loading)');
    await view.locator('[data-field="edges.0"]').first().waitFor({state: "attached", timeout: DRAWN_LIMIT_MS});
    const frame = page.locator('iframe[title="Scene page"]:not(.loading)');
    const frameBox = await frame.boundingBox();
    const inner = await frame.evaluate((element) => {
      const marked = element.contentDocument.querySelector('[data-field="edges.0"]');
      const line = marked.tagName.toLowerCase() === "path" ? marked : marked.querySelector("path");
      const middle = line.getPointAtLength(line.getTotalLength() / 4).matrixTransform(line.getScreenCTM());   // clear of the arrow's label at its middle
      return {width: element.contentWindow.innerWidth, x: middle.x + 5, y: middle.y};   // 5 page pixels beside the line
    });
    const scale = frameBox.width / inner.width;
    await page.mouse.click(frameBox.x + inner.x * scale, frameBox.y + inner.y * scale);
    const tinted = page.locator(".panel-details .list-item.is-picked-item");
    await tinted.waitFor({timeout: SEEN_LIMIT_MS});
    assert.equal(await tinted.getAttribute("data-field-path"), "edges.0", "the arrow beside the click is picked");
    await page.close();
  });
});
