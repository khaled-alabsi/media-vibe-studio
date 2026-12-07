// The Voice tab's "Voice take" box of an animation in a real browser, on a desktop and on a phone: it starts empty, a typed take is kept
// with the project and still there after a reload, a take over 999 is not taken, an empty box gives the usual take back, and its (i)
// help opens on a click. No voice is spoken, so no model is needed. Screenshots at 320, 390, 768, 1100 and 1440 px go to
// temp/animation-take/.
// Run: node --test --test-timeout=600000 studio/tests/animation_take.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow, findLookFaults} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "animation-take");
const READY_LIMIT_MS = 180000;
const VIEW_READY_LIMIT_MS = 60000;
const PHONE = devices["iPhone 13"];
const SCREENS = [["desktop-1440", {viewport: {width: 1440, height: 900}}, false], ["laptop-1100", {viewport: {width: 1100, height: 800}}, false],
  ["tablet-768", {viewport: {width: 768, height: 1024}}, true], ["phone-390", PHONE, true],
  ["phone-320", {...PHONE, viewport: {width: 320, height: 640}}, true]];
const HINT = "Another number speaks the line again in another way; leave empty for the usual one.";

let browser;
let serverUrl;
const processList = [];
const folderList = [];

function startProcess(command, argumentList, readyPattern) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, argumentList, {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    processList.push(child);
    const limit = setTimeout(() => reject(new Error(`${argumentList[0]} printed no ready line`)), READY_LIMIT_MS);
    let errorText = "";
    child.stderr.on("data", (chunk) => { errorText += chunk; });
    child.on("exit", (code) => reject(new Error(`${argumentList[0]} ended with ${code}: ${errorText}`)));
    child.stdout.on("data", (chunk) => {
      const match = String(chunk).match(readyPattern);
      if (match) {
        clearTimeout(limit);
        resolve(match[1]);
      }
    });
  });
}

before(async () => {
  const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
  assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  mkdirSync(SHOT_DIR, {recursive: true});
  const workDir = mkdtempSync(path.join(tmpdir(), "mvs-animation-take-"));
  folderList.push(workDir);
  serverUrl = await startProcess(path.join(REPO_ROOT, ".venv/bin/python"),
                                 ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", path.join(workDir, "projects")],
                                 /Media Vibe Studio on (http:\/\/[^/]+)\//);
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  processList.forEach((child) => child.kill());
  folderList.forEach((folder) => rmSync(folder, {recursive: true, force: true}));
});

async function showVoiceTab(page, isNarrow) {
  if (isNarrow) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
  }
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Voice"}).click();
}

async function openVoiceTab(page, isNarrow, name) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: /^Short/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  await page.frameLocator("iframe[title='Scene page']").locator(".d2v-header").waitFor({timeout: VIEW_READY_LIMIT_MS});
  await showVoiceTab(page, isNarrow);
}

// The save the page sends when the project changes: the next PUT whose body holds `text`.
function waitForSaveWith(page, text) {
  return page.waitForResponse((reply) => reply.request().method() === "PUT" && (reply.request().postData() || "").includes(text));
}

for (const [screenName, options, isNarrow] of SCREENS) {
  describe(`the voice take box on ${screenName}`, () => {
    let context;
    let page;
    const consoleErrorList = [];

    before(async () => {
      context = await browser.newContext(options);
      page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      page.on("console", (message) => { if (message.type() === "error") consoleErrorList.push(message.text()); });
      await openVoiceTab(page, isNarrow, `Take ${screenName}`);
      consoleErrorList.length = 0;     // the page's first call before anyone has logged in answers 401, which the console prints; the walk starts here
    });
    after(async () => context.close());

    test("a new animation shows an empty take box under its words, and no take is saved", async () => {
      const box = page.getByLabel("Voice take of animation 1");
      await box.waitFor();
      assert.equal(await box.inputValue(), "");
      assert.equal(await box.getAttribute("placeholder"), "The usual one");
      await page.screenshot({path: path.join(SHOT_DIR, `1-empty-${screenName}.png`)});
      await expectNoSidewaysOverflow(page, `${screenName} with the empty take box`);
      assert.deepEqual(await findLookFaults(page), []);
    });

    test("the (i) help of the box opens on a click and says what a take does", async () => {
      await page.getByRole("button", {name: "About: Voice take"}).first().click();
      await page.getByText(HINT, {exact: true}).waitFor();
      await page.waitForFunction((hint) => {     // the help fades in: it is looked at once it is fully shown
        const dropdown = [...document.querySelectorAll(".mantine-Popover-dropdown")].find((element) => element.textContent === hint);
        return dropdown !== undefined && getComputedStyle(dropdown).opacity === "1";
      }, HINT);
      await page.screenshot({path: path.join(SHOT_DIR, `2-help-${screenName}.png`)});
      await page.keyboard.press("Escape");
      await page.getByText(HINT, {exact: true}).waitFor({state: "hidden"});
    });

    test("a typed take is kept with the project, and is still there after a reload", async () => {
      const isKept = waitForSaveWith(page, '"take":13');
      await page.getByLabel("Voice take of animation 1").fill("13");
      await isKept;
      assert.equal(await page.getByLabel("Voice take of animation 1").inputValue(), "13");
      await page.reload();
      await showVoiceTab(page, isNarrow);
      assert.equal(await page.getByLabel("Voice take of animation 1").inputValue(), "13");
      await page.screenshot({path: path.join(SHOT_DIR, `3-take-${screenName}.png`)});
      await expectNoSidewaysOverflow(page, `${screenName} with a take`);
      assert.deepEqual(await findLookFaults(page), []);
    });

    test("a take over 999 is not taken: the box keeps the last good one", async () => {
      const box = page.getByLabel("Voice take of animation 1");
      await box.fill("1000");
      assert.notEqual(await box.inputValue(), "1000");
      await box.fill("999");
      assert.equal(await box.inputValue(), "999");
    });

    test("an empty box gives the usual take back and the project holds none", async () => {
      const isHandedBack = page.waitForResponse((reply) => reply.request().method() === "PUT"
        && !(reply.request().postData() || "").includes('"take"'));
      await page.getByLabel("Voice take of animation 1").fill("");
      await isHandedBack;
      assert.equal(await page.getByLabel("Voice take of animation 1").inputValue(), "");
    });

    test("the browser's console shows no error from the whole walk", async () => {
      assert.deepEqual(consoleErrorList, []);
    });
  });
}
