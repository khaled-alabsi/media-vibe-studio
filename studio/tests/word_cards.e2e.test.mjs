// A quiz is added from the tool list as a quiz: its own boxes, its own actions, its own name.
// Run: node --test --test-timeout=900000 studio/tests/word_cards.e2e.test.mjs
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
import {listKindEntries} from "../web/src/tool_families.js";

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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-word-cards-"));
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

// Wait for the quiz's second answer, Mercury, to have faded in, since a thing the person cannot see yet is not picked, and give its box.
async function waitForMercury(page) {
  await page.waitForFunction(() => {
    const pageDocument = document.querySelector("iframe[title='Scene page']")?.contentDocument;
    let node = pageDocument?.querySelector('[data-field="choices.1"]');
    let opacity = node ? 1 : 0;
    for (; node; node = node.parentElement) {
      opacity *= Number(pageDocument.defaultView.getComputedStyle(node).opacity);
    }
    return opacity > 0.9;
  }, undefined, {timeout: 60000});      // the tool list just opened has its small pictures drawn first
  return page.frameLocator("iframe[title='Scene page']").getByText("Mercury").boundingBox();
}

test("on a phone the box under the picture stops at the answer's limit defect", async () => {
  // Defect: it took any length, and the picture then stopped with "longer than 30 characters".
  const context = await browser.newContext({...devices["iPhone 13"]});
  const page = await context.newPage();
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Phone words", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  const entry = catalogue.templates.find((one) => one.name === "text_card");
  project.scenes = [model.buildSceneFromTemplate(listKindEntries(entry)[0].entry, "scene-1", "Quiz")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  const spot = await waitForMercury(page);
  await page.touchscreen.tap(spot.x + spot.width / 2, spot.y + spot.height / 2);
  const box = page.getByRole("textbox", {name: "Write the picked thing"});
  await box.waitFor({timeout: SEEN_LIMIT_MS});
  assert.equal(await box.inputValue(), "Mercury");
  assert.equal(await box.getAttribute("maxlength"), "30");
  // a paste that does not fit says how much was left out
  await box.evaluate((input) => {
    input.setSelectionRange(input.value.length, input.value.length);
    const clipboard = new DataTransfer();
    clipboard.setData("text", "x".repeat(40));
    input.dispatchEvent(new ClipboardEvent("paste", {clipboardData: clipboard, bubbles: true}));
  });
  await page.getByText("17 characters of what you pasted did not fit").waitFor({timeout: SEEN_LIMIT_MS});
  // the second of three can move both ways
  assert.equal(await page.getByRole("toolbar", {name: "Mercury picked"}).getByRole("button", {name: "Move earlier"}).isDisabled(), false);
  // and the answer is moved and another added from under the picture, with no trip to the form
  const bar = page.getByRole("toolbar", {name: "Mercury picked"});
  if (process.env.MVS_SHOT_DIR) {
    await page.screenshot({path: path.join(process.env.MVS_SHOT_DIR, "phone-picked-answer.png")});
  }
  await bar.getByRole("button", {name: "Move earlier"}).click();
  const stage = page.frameLocator("iframe[title='Scene page']");
  await stage.locator('[data-field="choices.0"]').filter({hasText: "Mercury"}).waitFor({state: "attached", timeout: SEEN_LIMIT_MS});
  // the form's mark follows the moved answer to its new place
  await page.locator('.list-item.is-picked-item[data-field-path="choices.0"]').waitFor({state: "attached", timeout: SEEN_LIMIT_MS});
  await bar.getByRole("button", {name: "Add", exact: true}).click();
  await stage.locator('[data-field="choices.3"]').waitFor({state: "attached", timeout: SEEN_LIMIT_MS});
  // the added answer is picked now: it is made the right one on the spot, with no number to type in the form
  const added = page.getByRole("toolbar", {name: / picked$/});
  await added.getByRole("button", {name: "Mark as the right answer"}).click();
  await added.getByRole("button", {name: "This is the right answer"}).waitFor({timeout: SEEN_LIMIT_MS});
  // four answers fill a quiz: Add is off, as is Move later on the last one, rather than doing nothing
  await added.getByRole("button", {name: "Move later"}).click();
  await added.getByRole("button", {name: "Move later"}).click();
  await added.getByRole("button", {name: "Add (list full)", exact: true, disabled: true}).waitFor({timeout: SEEN_LIMIT_MS});
  await added.getByRole("button", {name: "Move later", disabled: true}).waitFor({timeout: SEEN_LIMIT_MS});
  await context.close();
});

test("a double-click on the FACT word types that word, not the statement beside it defect", async () => {
  const context = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await context.newPage();
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Fact word", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  const entry = catalogue.templates.find((one) => one.name === "text_card");
  project.scenes = [model.buildSceneFromTemplate(listKindEntries(entry).find((kind) => kind.title === "Myth and fact").entry, "scene-1", "Myth")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  await page.getByTitle(/^Animation 3/).click();
  const label = page.frameLocator("iframe[title='Scene page']").getByText("FACT", {exact: true});
  await label.waitFor({timeout: SEEN_LIMIT_MS});
  const spot = await label.boundingBox();
  await page.mouse.dblclick(spot.x + spot.width / 2, spot.y + spot.height / 2);
  const typing = page.getByRole("textbox", {name: "Type on the picture"});
  await typing.waitFor({timeout: SEEN_LIMIT_MS});
  await page.keyboard.type("TRUTH");
  await page.keyboard.press("Enter");
  await page.frameLocator("iframe[title='Scene page']").locator(".fact-label").filter({hasText: /^TRUTH$/}).waitFor({timeout: SEEN_LIMIT_MS});
  await context.close();
});

test("a quote's face is uploaded from the box that asks for it defect", async () => {
  // Defect: the box took a file name typed by hand, and a file could only be added on the Picture tab.
  const context = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await context.newPage();
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Face", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  const entry = catalogue.templates.find((one) => one.name === "text_card");
  project.scenes = [model.buildSceneFromTemplate(listKindEntries(entry).find((kind) => kind.title === "Quote").entry, "scene-1", "Quote")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Tool"}).click();
  await page.getByRole("checkbox", {name: "Face of who said it"}).or(page.getByRole("switch", {name: "Face of who said it"})).click();
  const picture = {name: "face.png", mimeType: "image/png",
                   buffer: Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==", "base64")};
  const chosen = page.waitForEvent("filechooser", {timeout: SEEN_LIMIT_MS});
  await page.getByRole("button", {name: /^Upload a picture for/}).click();
  await (await chosen).setFiles(picture);
  await page.frameLocator("iframe[title='Scene page']").locator("img.quote-face[src*='face']").waitFor({state: "attached", timeout: SEEN_LIMIT_MS});
  // the box shows the file small with its name, and the project's files as small pictures: a menu of names sprang back to the example defect
  const box = page.locator(".picture-field").first();
  await box.getByText("face.png", {exact: true}).waitFor({timeout: SEEN_LIMIT_MS});
  assert.ok(await box.locator("img.picture-small").evaluate((image) => image.decode().then(() => image.naturalWidth > 0)), "the small picture is drawn");
  await box.getByRole("button", {name: /^Choose a picture of this project for/}).click();
  const card = page.getByRole("dialog", {name: "Choose a picture"}).getByRole("button", {name: "face.png"});
  assert.equal(await card.getAttribute("aria-pressed"), "true", "the picture in the box is marked");
  await card.click();
  await card.waitFor({state: "hidden", timeout: SEEN_LIMIT_MS});
  await context.close();
});

test("a quiz is added from the Word cards as a quiz", async () => {
  const context = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await context.newPage();
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Words", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((one) => one.name === "pie"), "scene-1", "Pie")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  await page.getByTestId("frame").waitFor({timeout: SEEN_LIMIT_MS});
  await page.getByRole("button", {name: "All tools…"}).click();
  const picker = page.getByRole("dialog", {name: "Add a scene with this tool"});
  await picker.getByLabel("Search tools").fill("quiz");
  const quiz = picker.getByRole("button", {name: "Tool text_card Quiz", exact: true});
  await quiz.waitFor({timeout: SEEN_LIMIT_MS});
  if (process.env.MVS_SHOT_DIR) {
    await page.waitForTimeout(2500);       // the card's small picture is drawn
    await page.screenshot({path: path.join(process.env.MVS_SHOT_DIR, "word-cards.png")});
  }
  await quiz.click();
  await picker.waitFor({state: "hidden", timeout: SEEN_LIMIT_MS});
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Tool"}).click();
  await page.getByRole("textbox", {name: "The question"}).waitFor({timeout: SEEN_LIMIT_MS});
  assert.equal(await page.getByRole("textbox", {name: "The myth"}).count(), 0, "no box of another kind");
  assert.equal(await page.getByRole("textbox", {name: "Scene title"}).inputValue(), "Quiz");
  // a picked answer is outlined on the picture, and the pick ends once the work moves elsewhere in the form
  const spot = await waitForMercury(page);
  await page.mouse.click(spot.x + spot.width / 2, spot.y + spot.height / 2);
  await page.getByTestId("picked-outline").waitFor({timeout: SEEN_LIMIT_MS});
  await page.getByRole("textbox", {name: "The question"}).click();
  await page.getByTestId("picked-outline").waitFor({state: "hidden", timeout: SEEN_LIMIT_MS});
  assert.equal(await page.getByRole("toolbar", {name: "Mercury picked"}).count(), 0);
  // an answer dragged onto another takes its place, and stays the right one
  const stage = page.frameLocator("iframe[title='Scene page']");
  const from = await stage.getByText("Mercury").boundingBox();
  const to = await stage.getByText("Venus").boundingBox();
  await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
  await page.mouse.down();
  await page.mouse.move(to.x + to.width / 2, to.y + to.height / 2, {steps: 8});
  await page.mouse.up();
  await stage.locator('[data-field="choices.0"]').filter({hasText: "Mercury"}).waitFor({state: "attached", timeout: SEEN_LIMIT_MS});
  await stage.locator('[data-field="choices.1"]').filter({hasText: "Venus"}).waitFor({state: "attached", timeout: SEEN_LIMIT_MS});
  if (process.env.MVS_SHOT_DIR) {
    await page.waitForTimeout(3000);
    await page.screenshot({path: path.join(process.env.MVS_SHOT_DIR, "word-cards-quiz.png")});
  }
  await context.close();
});
