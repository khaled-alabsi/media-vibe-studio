// The general form names a list's items by their words, puts an item's words before its hidden name, gives a new item the
// cursor with its words selected, makes each move its own Undo step, and lets a typed number replace the old one.
// Run: node --test --test-timeout=900000 studio/tests/form_items.e2e.test.mjs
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "form-items");
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const SEEN_LIMIT_MS = 15000;            // a part that is already on the page shows within this

let browser;
let serverProcess;
let serverUrl;
let projectsDir;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-form-items-"));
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

describe("the form's list items", () => {
  test("items are headed by their words, their words come before their hidden name, and a new one takes the cursor", async () => {
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    const scene = await openToolProject(page, "Form items", "flowchart");
    const details = page.locator(".panel-details");
    const firstItem = details.locator('.list-item[data-field-path="nodes.0"]');
    await firstItem.waitFor({timeout: SEEN_LIMIT_MS});
    assert.match(await firstItem.locator("legend").first().innerText(), new RegExp(scene.data.nodes[0].label),
                 "the item's heading names it by its words");
    const boxLabelList = await firstItem.locator("label").allTextContents();     // the text of a box behind a closed More too
    const wordsPlace = boxLabelList.findIndex((text) => text.startsWith("Text in the box"));
    const namePlace = boxLabelList.findIndex((text) => text.startsWith("Name to refer to it"));
    assert.ok(wordsPlace >= 0 && namePlace > wordsPlace, `the words come before the hidden name: ${boxLabelList.join(" | ")}`);
    assert.equal(await firstItem.getByLabel(/^Name to refer to it/).first().isVisible(), false, "the hidden name waits behind a closed More");
    await firstItem.locator("details.field-more > summary").first().click();
    assert.equal(await firstItem.getByLabel(/^Name to refer to it/).first().isVisible(), true, "More opens it");
    await details.getByRole("button", {name: "Add Boxes of the chart", exact: true}).click();
    const newPath = `nodes.${scene.data.nodes.length}`;
    await details.locator(`.list-item[data-field-path="${newPath}"]`).waitFor({timeout: SEEN_LIMIT_MS});
    await page.waitForFunction(() => document.activeElement && document.activeElement.closest(".list-item"), null, {timeout: SEEN_LIMIT_MS});
    const focused = await page.evaluate(() => ({path: document.activeElement.closest(".list-item").getAttribute("data-field-path"),
                                                 selected: document.activeElement.selectionEnd - document.activeElement.selectionStart,
                                                 length: document.activeElement.value.length}));
    assert.equal(focused.path, newPath, "the cursor is in the new item");
    assert.ok(focused.length > 0 && focused.selected === focused.length, "the new item's words are selected, so typing replaces them");
    await page.keyboard.type("Water");
    await page.screenshot({path: path.join(SHOT_DIR, "new-item-typed.png")});
    await page.close();
  });

  test("a move is its own Undo step, and typing into a number box replaces its number", async () => {
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    const scene = await openToolProject(page, "Form moves", "flowchart");
    const details = page.locator(".panel-details");
    await details.locator('.list-item[data-field-path="nodes.1"]').waitFor({timeout: SEEN_LIMIT_MS});
    await details.getByRole("button", {name: "Move Boxes of the chart 2 up", exact: true}).click();
    await page.getByRole("button", {name: "Undo", exact: true}).first().click();
    await page.getByText(/Undone: Moved/).first().waitFor({timeout: SEEN_LIMIT_MS});
    const firstWords = await details.locator('.list-item[data-field-path="nodes.0"]').getByLabel(/^Text in the box/).first().inputValue();
    assert.equal(firstWords, scene.data.nodes[0].label, "Undo puts the moved box back");
    const numberBox = details.locator('input[type="number"]').first();
    await numberBox.scrollIntoViewIfNeeded();
    const before = await numberBox.inputValue();
    await numberBox.click();
    await page.keyboard.type("7");
    assert.equal(await numberBox.inputValue(), "7", `typing replaced "${before}"`);
    await page.close();
  });

  test("a choice of how a thing is placed is named by its title, an optional list's numbers carry no star, and a removal names its item", async () => {
    // geometry's point: "Where is it?" (not "holds"); its optional "Visible part of the plane" numbers are no must-fill boxes
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    await openToolProject(page, "Form titles", "geometry");
    const details = page.locator(".panel-details");
    const firstPoint = details.locator('.list-item[data-field-path="points.0"]');
    await firstPoint.waitFor({timeout: SEEN_LIMIT_MS});
    assert.equal(await firstPoint.getByText("Where is it?", {exact: true}).count() > 0, true, "the choice is titled by the contract's words");
    const starredList = await details.locator('[data-field-path^="view"] label').allTextContents();
    assert.ok(starredList.every((text) => !text.trim().endsWith("*")), `no star on the view's numbers: ${starredList.join(" | ")}`);
    const pointName = await firstPoint.locator("legend").first().innerText();
    await firstPoint.locator("button[aria-label^='Remove ']").first().click();
    await page.locator(".undo-notice", {hasText: `Removed ${pointName.split(": ").pop()}`}).waitFor({timeout: SEEN_LIMIT_MS});
    await page.close();
  });

  test("words typed into a box are one Undo step of their own", async () => {
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    const scene = await openToolProject(page, "Form typing", "flowchart");
    const details = page.locator(".panel-details");
    const wordsBox = details.locator('.list-item[data-field-path="nodes.0"]').getByLabel(/^Text in the box/).first();
    await wordsBox.waitFor({timeout: SEEN_LIMIT_MS});
    await details.getByRole("button", {name: "Move Boxes of the chart 2 up", exact: true}).click();
    const movedWords = await wordsBox.inputValue();
    await wordsBox.click();
    await page.keyboard.press("End");
    await page.keyboard.type(" now");
    assert.equal(await wordsBox.inputValue(), `${movedWords} now`, "the typing reached the box");
    await page.getByRole("button", {name: "Undo", exact: true}).first().click();
    const undoneNotice = page.locator(".undo-notice", {hasText: "Undone:"});
    await undoneNotice.waitFor({timeout: SEEN_LIMIT_MS});
    assert.match(await undoneNotice.innerText(), /Undone: .*changed/, "the Undo took back the typing, named by its box");
    assert.equal(await wordsBox.inputValue(), movedWords, "Undo took back the typing and kept the move before it");
    assert.notEqual(movedWords, scene.data.nodes[0].label, "the move is still there");
    await page.close();
  });

  test("a full list keeps its Add in sight, greyed, with its limit", async () => {
    // Defect: the Add of a full list vanished, and nothing said that two people is the most a dialogue holds.
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    await openToolProject(page, "Form full list", "dialogue");
    const fullAdd = page.locator(".panel-details").getByRole("button", {name: "People in the talk: no more can be added", exact: true});
    await fullAdd.waitFor({timeout: SEEN_LIMIT_MS});
    assert.equal(await fullAdd.isDisabled(), true);
    assert.equal((await fullAdd.innerText()).trim(), "+ Add (2 at most)");
    await page.close();
  });

  test("a number with a decimal point can be typed into a pair of numbers", async () => {
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    await openToolProject(page, "Form pairs", "scatter");
    const pairBox = page.locator('.panel-details .field-tuple input[type="number"]').first();
    await pairBox.waitFor({timeout: SEEN_LIMIT_MS});
    await pairBox.scrollIntoViewIfNeeded();
    await pairBox.click();
    await page.keyboard.type("5.5");
    assert.equal(await pairBox.inputValue(), "5.5", "the half-typed \"5.\" did not refill the box");
    await page.close();
  });
});
