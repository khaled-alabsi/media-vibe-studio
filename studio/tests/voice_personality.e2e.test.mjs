// The Voice tab's Personality menu and the mood buttons in a real browser, on a desktop and on a phone. Custom (the choice a new
// project starts with) shows mood buttons that put a tag into the words at the caret; a personality gives every line its mood, so the
// mood buttons are gone, each animation's mood menu starts with "by the personality", a mood picked by hand stays, and the project
// remembers its personality after a reload. No voice is spoken, so no model is needed. Screenshots at 320, 390, 768, 1100 and 1440
// px go to temp/voice-personalities/.
// Run: node --test --test-timeout=600000 studio/tests/voice_personality.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow, findLookFaults, openSection} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "voice-personalities");
const READY_LIMIT_MS = 180000;
const VIEW_READY_LIMIT_MS = 60000;
const PHONE = devices["iPhone 13"];
const SCREENS = [["desktop-1440", {viewport: {width: 1440, height: 900}}, false], ["laptop-1100", {viewport: {width: 1100, height: 800}}, false],
  ["tablet-768", {viewport: {width: 768, height: 1024}}, true], ["phone-390", PHONE, true],
  ["phone-320", {...PHONE, viewport: {width: 320, height: 640}}, true]];
const MOOD_NAMES = ["calm", "happy", "surprised", "sad", "angry", "warm", "excited", "serious", "curious", "unsure"];
const WORDS = "Twelve of twelve! Here is how.";

let browser;
let serverUrl;
const processList = [];
const folderList = [];

function startProcess(command, argumentList, readyPattern, environment = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, argumentList, {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"], env: {...process.env, ...environment}});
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
  const workDir = mkdtempSync(path.join(tmpdir(), "mvs-voice-personality-"));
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

async function showVoiceTab(page, isNarrow) {
  if (isNarrow) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
  }
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Voice"}).click();
}

// The save the page sends when the project changes: the next PUT whose body holds `text`.
function waitForSaveWith(page, text) {
  return page.waitForResponse((reply) => reply.request().method() === "PUT" && (reply.request().postData() || "").includes(text));
}

async function readCaret(textbox) {
  return textbox.evaluate((element) => element.selectionStart);
}

for (const [screenName, options, isNarrow] of SCREENS) {
  describe(`the Personality menu and the mood buttons on ${screenName}`, () => {
    let context;
    let page;
    const projectName = `Personality ${screenName}`;
    const consoleErrorList = [];

    before(async () => {
      context = await browser.newContext(options);
      page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      page.on("console", (message) => { if (message.type() === "error") consoleErrorList.push(message.text()); });
      await openVoiceTab(page, isNarrow, projectName);
      consoleErrorList.length = 0;     // the page's first call before anyone has logged in answers 401, which the console prints; the walk starts here
    });
    after(async () => context.close());

    test("a new project is Custom: the menu lists the five personalities and Custom, and the mood buttons are there", async () => {
      await openSection(page, "Language and narrator");
      const menu = page.getByLabel("Personality", {exact: true});
      assert.deepEqual(await menu.locator("option").allTextContents(), ["Iri", "Sunny", "Spark", "Anchor", "Wren", "Blitz", "Custom: I write the mood tags"]);
      assert.equal(await menu.inputValue(), "custom");
      assert.equal(await page.locator(".personality-summary").count(), 0, "Custom has no sentence about itself");
      const buttons = page.getByRole("group", {name: "Mood tags for animation 1"}).getByRole("button");
      assert.deepEqual(await buttons.allTextContents(), MOOD_NAMES, "one button for each mood, in the voice's order");
      const moodMenu = page.getByLabel("Mood of animation 1");
      assert.deepEqual(await moodMenu.locator("option").allTextContents(), ["neutral", ...MOOD_NAMES], "Custom: no mood, then the moods");
      await page.screenshot({path: path.join(SHOT_DIR, `1-custom-${screenName}.png`)});
    });

    test("a mood button puts its tag into the words at the caret place and leaves the caret right after it", async () => {
      const words = page.getByLabel("What the voice says in animation 1");
      await words.fill(WORDS);
      await words.evaluate((element) => { element.focus(); element.setSelectionRange(18, 18); });
      await page.getByRole("button", {name: "Insert mood tag excited in animation 1"}).click();
      assert.equal(await words.inputValue(), "Twelve of twelve! [excited]Here is how.");
      assert.equal(await readCaret(words), 27, "the caret stands right after the tag");
      assert.equal(await words.evaluate((element) => document.activeElement === element), true, "the words box has the focus again");
      await words.evaluate((element) => element.setSelectionRange(0, 0));
      await page.getByRole("button", {name: "Insert mood tag calm in animation 1"}).click();
      assert.equal(await words.inputValue(), "[calm]Twelve of twelve! [excited]Here is how.");
      await page.screenshot({path: path.join(SHOT_DIR, `2-tags-${screenName}.png`)});
    });

    test("choosing Sunny hides the mood buttons, says who she is, and starts each mood menu at 'by the personality'", async () => {
      const isKept = waitForSaveWith(page, '"personality":"sunny"');
      await page.getByLabel("Personality", {exact: true}).selectOption("sunny");
      await isKept;
      assert.ok((await page.locator(".personality-summary").innerText()).length > 20, "one sentence about the personality");
      assert.equal(await page.getByRole("group", {name: "Mood tags for animation 1"}).count(), 0, "no mood buttons: the personality gives the moods");
      const moodMenu = page.getByLabel("Mood of animation 1");
      assert.equal((await moodMenu.locator("option").allTextContents())[0], "Mood: by the personality");
      assert.equal(await moodMenu.inputValue(), "by-personality");
      await page.getByText("mood tags in the words are not spoken", {exact: false}).waitFor();
      await page.screenshot({path: path.join(SHOT_DIR, `3-sunny-${screenName}.png`)});
      await expectNoSidewaysOverflow(page, `${screenName} with Sunny`);
      assert.deepEqual(await findLookFaults(page), []);
    });

    test("a mood picked by hand is kept with the project, and 'by the personality' hands it back", async () => {
      const isKept = waitForSaveWith(page, '"moodByHand":true');
      await page.getByLabel("Mood of animation 1").selectOption("serious");
      await isKept;
      assert.equal(await page.getByLabel("Mood of animation 1").inputValue(), "serious");
      const isHandedBack = page.waitForResponse((reply) => reply.request().method() === "PUT"
        && !(reply.request().postData() || "").includes('"moodByHand":true') && (reply.request().postData() || "").includes('"personality":"sunny"'));
      await page.getByLabel("Mood of animation 1").selectOption("by-personality");
      await isHandedBack;
      assert.equal(await page.getByLabel("Mood of animation 1").inputValue(), "by-personality");
      const isKeptAgain = waitForSaveWith(page, '"moodByHand":true');
      await page.getByLabel("Mood of animation 1").selectOption("warm");
      await isKeptAgain;
    });

    test("the project remembers its personality and the mood set by hand after a reload", async () => {
      await page.reload();
      await showVoiceTab(page, isNarrow);
      await openSection(page, "Language and narrator");
      assert.equal(await page.getByLabel("Personality", {exact: true}).inputValue(), "sunny");
      assert.equal(await page.getByLabel("Mood of animation 1").inputValue(), "warm");
    });

    test("going back to Custom brings the mood buttons back and keeps the words as they were written", async () => {
      const isKept = waitForSaveWith(page, '"personality":"custom"');
      await page.getByLabel("Personality", {exact: true}).selectOption("custom");
      await isKept;
      assert.equal(await page.getByRole("group", {name: "Mood tags for animation 1"}).getByRole("button").count(), 10);
      assert.equal(await page.getByLabel("What the voice says in animation 1").inputValue(), "[calm]Twelve of twelve! [excited]Here is how.");
      assert.equal(await page.getByLabel("Mood of animation 1").inputValue(), "warm");
      await expectNoSidewaysOverflow(page, `${screenName} back at Custom`);
      assert.deepEqual(await findLookFaults(page), []);
      await page.screenshot({path: path.join(SHOT_DIR, `4-custom-again-${screenName}.png`)});
    });

    test("the browser's console shows no error from the whole walk", async () => {
      assert.deepEqual(consoleErrorList, []);
    });
  });
}
