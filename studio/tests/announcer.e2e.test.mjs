// A scene's Announcer style menu and its lines' Kind of line, Name to shout and spelling boxes in a real browser, on a desktop and on a
// phone. A new scene has no announcer (the menu says None and the mood and speaker menus are there); choosing the style gives each
// animation a kind of line, takes the mood and speaker menus away, shows a red problem when the name is not in the words, and the
// project remembers all of it after a reload; None gives the scene its narrator back. No voice is spoken, so no model is needed.
// Screenshots at 320, 390, 768, 1100 and 1440 px go to temp/announcer/.
// Run: node --test --test-timeout=600000 studio/tests/announcer.e2e.test.mjs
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "announcer");
const READY_LIMIT_MS = 180000;
const VIEW_READY_LIMIT_MS = 60000;
const PHONE = devices["iPhone 13"];
const SCREENS = [["desktop-1440", {viewport: {width: 1440, height: 900}}, false], ["laptop-1100", {viewport: {width: 1100, height: 800}}, false],
  ["tablet-768", {viewport: {width: 768, height: 1024}}, true], ["phone-390", PHONE, true],
  ["phone-320", {...PHONE, viewport: {width: 320, height: 640}}, true]];
const STYLE_ID = "arena-model-showdown";
const WORDS = "In this corner, Claude Haiku!";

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
  const workDir = mkdtempSync(path.join(tmpdir(), "mvs-announcer-"));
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

for (const [screenName, options, isNarrow] of SCREENS) {
  describe(`the Announcer style menu on ${screenName}`, () => {
    let context;
    let page;
    const consoleErrorList = [];

    before(async () => {
      context = await browser.newContext(options);
      page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      page.on("console", (message) => { if (message.type() === "error") consoleErrorList.push(message.text()); });
      await openVoiceTab(page, isNarrow, `Announcer ${screenName}`);
      consoleErrorList.length = 0;     // the page's first call before anyone has logged in answers 401, which the console prints; the walk starts here
    });
    after(async () => context.close());

    test("a new scene has no announcer: the menu is folded, says None, and the animation has its speaker and mood menus", async () => {
      assert.equal(await page.getByLabel("Mood of animation 1").count(), 1);
      assert.equal(await page.getByLabel("Kind of line of animation 1").count(), 0);
      await openSection(page, "Announcer style");
      const menu = page.getByLabel("Announcer style for this scene", {exact: true});
      assert.deepEqual(await menu.locator("option").allTextContents(), ["None: the narrator speaks", "Arena: a title fight announcer"]);
      assert.equal(await menu.inputValue(), "");
      await page.screenshot({path: path.join(SHOT_DIR, `1-none-${screenName}.png`)});
    });

    test("choosing the style gives the animation a kind of line and takes the speaker and mood menus away", async () => {
      await page.getByLabel("What the voice says in animation 1").fill(WORDS);
      const isKept = waitForSaveWith(page, `"announcer":"${STYLE_ID}"`);
      await page.getByLabel("Announcer style for this scene", {exact: true}).selectOption(STYLE_ID);
      await isKept;
      assert.ok((await page.locator(".personality-summary").innerText()).length > 20, "one sentence about the style");
      const kindMenu = page.getByLabel("Kind of line of animation 1");
      assert.deepEqual(await kindMenu.locator("option").allTextContents(), ["Choose a kind of line", "Hushed start", "Rising line", "Louder line", "Call into the corner", "The name, shouted"]);
      assert.equal(await kindMenu.inputValue(), "hush", "the first animation takes the style's first kind");
      assert.equal(await page.getByLabel("Mood of animation 1").count(), 0);
      assert.equal(await page.getByLabel("Who speaks animation 1").count(), 0);
      assert.equal(await page.getByRole("group", {name: "Mood tags for animation 1"}).count(), 0);
      await page.screenshot({path: path.join(SHOT_DIR, `2-style-${screenName}.png`)});
      await expectNoSidewaysOverflow(page, `${screenName} with the style`);
      assert.deepEqual(await findLookFaults(page), []);
    });

    test("a name that is not in the words shows a red problem, and writing it into the words takes the problem away", async () => {
      const kept = waitForSaveWith(page, '"announcerKind":"name"');
      await page.getByLabel("Kind of line of animation 1").selectOption("name");
      await kept;
      await page.getByLabel("Name to shout in animation 1").fill("Qwen");
      await page.getByText('the name "Qwen" is not in the words').waitFor();
      assert.equal(await page.getByLabel("How the voice should spell the name in animation 1").count(), 1, "a name has a spelling box");
      await page.screenshot({path: path.join(SHOT_DIR, `3-problem-${screenName}.png`)});
      await page.getByLabel("Name to shout in animation 1").fill("Claude Haiku");
      await page.getByLabel("How the voice should spell the name in animation 1").fill("Cloud Haiku");
      assert.equal(await page.getByText("is not in the words").count(), 0);
      const isKept = waitForSaveWith(page, '"announcerSpelling":"Cloud Haiku"');
      await page.getByLabel("What the voice says in animation 1").click();
      await isKept;
      await expectNoSidewaysOverflow(page, `${screenName} with a name`);
      assert.deepEqual(await findLookFaults(page), []);
    });

    test("the project remembers the style, the kind, the name and its spelling after a reload", async () => {
      await page.reload();
      await showVoiceTab(page, isNarrow);
      assert.equal(await page.getByLabel("Announcer style for this scene", {exact: true}).inputValue(), STYLE_ID, "the menu starts open for a scene that has a style");
      assert.equal(await page.getByLabel("Kind of line of animation 1").inputValue(), "name");
      assert.equal(await page.getByLabel("Name to shout in animation 1").inputValue(), "Claude Haiku");
      assert.equal(await page.getByLabel("How the voice should spell the name in animation 1").inputValue(), "Cloud Haiku");
    });

    test("choosing None gives the animation its speaker and mood menus back and keeps its words", async () => {
      const isKept = waitForSaveWith(page, '"template"');
      await page.getByLabel("Announcer style for this scene", {exact: true}).selectOption("");
      await isKept;
      assert.equal(await page.getByLabel("Kind of line of animation 1").count(), 0);
      assert.equal(await page.getByLabel("Mood of animation 1").count(), 1);
      assert.equal(await page.getByLabel("What the voice says in animation 1").inputValue(), WORDS);
      await expectNoSidewaysOverflow(page, `${screenName} back at None`);
      await page.screenshot({path: path.join(SHOT_DIR, `4-none-again-${screenName}.png`)});
    });

    test("the browser's console shows no error from the whole walk", async () => {
      assert.deepEqual(consoleErrorList, []);
    });
  });
}
