// The Voice tab's speech model menu in a real browser, on a desktop and on a phone: the models the voice server lists, each model's
// own voices, a sound uploaded to copy a voice from (kept by the voice server, so it is listed again after a reload), and no
// upload for a model that copies no voice. The voice server is a fake one (studio/tests/fake_model_host.py), so no model is
// loaded. Screenshots at 320, 390, 768 and 1440 px go to temp/voice-models/.
// Run: node --test --test-timeout=600000 studio/tests/voice_models.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow, findLookFaults, openSection} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "voice-models");
const READY_LIMIT_MS = 180000;
const VIEW_READY_LIMIT_MS = 60000;
const PHONE = devices["iPhone 13"];
const SCREENS = [["desktop-1440", {viewport: {width: 1440, height: 900}}, false], ["tablet-768", {viewport: {width: 768, height: 1024}}, true],
  ["phone-390", PHONE, true], ["phone-320", {...PHONE, viewport: {width: 320, height: 640}}, true]];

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
  const fakeUrl = await startProcess(path.join(REPO_ROOT, ".venv/bin/python"), ["studio/tests/fake_model_host.py"],
                                     /fake model host on (http:\/\/\S+)/);
  const workDir = mkdtempSync(path.join(tmpdir(), "mvs-voice-models-"));
  folderList.push(workDir);
  const settingsFile = path.join(workDir, "playbook.local.json");
  writeFileSync(settingsFile, JSON.stringify({providers: {speech: {url: fakeUrl}}}));
  serverUrl = await startProcess(path.join(REPO_ROOT, ".venv/bin/python"),
                                 ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", path.join(workDir, "projects")],
                                 /Media Vibe Studio on (http:\/\/[^/]+)\//, {MVS_LOCAL_SETTINGS_FILE: settingsFile});
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  processList.forEach((child) => child.kill());
  folderList.forEach((folder) => rmSync(folder, {recursive: true, force: true}));
});

async function openVoiceSettings(page, isNarrow, name) {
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
  await openSection(page, "Language and narrator");
}

for (const [screenName, options, isNarrow] of SCREENS) {
  describe(`the speech model menu on ${screenName}`, () => {
    let context;
    let page;
    const projectName = `Models ${screenName}`;
    const soundName = `mum-${screenName}`;                 // the voice server keeps sounds for every screen: each saves its own

    before(async () => {
      context = await browser.newContext(options);
      page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      await openVoiceSettings(page, isNarrow, projectName);
    });
    after(async () => context.close());

    test("the menu lists the usual voices first and then each model the voice server lists", async () => {
      const menu = page.getByLabel("Speech model", {exact: true});
      assert.deepEqual(await menu.locator("option").allTextContents(),
                       ["Kokoro and Pocket TTS (the usual voices)", "Chatterbox", "Qwen3-TTS", "VelvetVoice", "ZONOS3-Mini"]);
      assert.equal(await menu.inputValue(), "", "a new project uses the usual voices");
      assert.ok(await page.getByLabel("Narrator voice").locator("option").count() > 20, "the usual voices are listed");
      await page.screenshot({path: path.join(SHOT_DIR, `1-usual-${screenName}.png`)});
    });

    test("Qwen3-TTS lists its nine speakers and offers no upload, since it copies no voice", async () => {
      await page.getByLabel("Speech model", {exact: true}).selectOption("qwen3-tts");
      const voices = page.getByLabel("Narrator voice");
      const labels = await voices.locator("option").allTextContents();
      assert.equal(labels.length, 9);
      assert.equal(await voices.inputValue(), "qwen3-tts:Ryan", "the model's first voice is chosen with it");
      assert.equal(await page.getByRole("button", {name: "Upload a sound to copy its voice"}).count(), 0);
      await page.screenshot({path: path.join(SHOT_DIR, `2-qwen3-${screenName}.png`)});
    });

    test("ZONOS3-Mini lists its 27 voices and takes a sound to copy, which is listed again after a reload", async () => {
      await page.getByLabel("Speech model", {exact: true}).selectOption("zonos3");
      const voices = page.getByLabel("Narrator voice");
      const values = await voices.locator("option").evaluateAll((list) => list.map((one) => one.value));
      assert.equal(values.filter((value) => value.startsWith("zonos3:default_")).length, 27, "ZONOS3-Mini's 27 stock voices");
      assert.match(await voices.inputValue(), /^zonos3:default_/);
      await page.getByLabel("Name of the sound").fill(soundName);
      const isKept = page.waitForResponse((reply) => reply.request().method() === "PUT"
        && (reply.request().postData() || "").includes(`"voice":"zonos3:clone:${soundName}"`));
      await page.locator("input[type=file]").setInputFiles({name: "mum.wav", mimeType: "audio/wav", buffer: Buffer.alloc(30000, 1)});
      await voices.locator("option", {hasText: `Copy of ${soundName}`}).waitFor({state: "attached"});
      assert.equal(await voices.inputValue(), `zonos3:clone:${soundName}`, "the uploaded sound is chosen as the voice");
      await isKept;
      await page.screenshot({path: path.join(SHOT_DIR, `3-zonos3-uploaded-${screenName}.png`)});
      await expectNoSidewaysOverflow(page, `${screenName} with the upload`);
      assert.deepEqual(await findLookFaults(page), []);

      await page.reload();
      await showVoiceTab(page, isNarrow);
      assert.equal(await page.getByLabel("Speech model", {exact: true}).inputValue(), "zonos3", "the project remembers its model");
      await page.getByLabel("Narrator voice").locator("option", {hasText: `Copy of ${soundName}`}).waitFor({state: "attached"});
      assert.equal(await page.getByLabel("Narrator voice").inputValue(), `zonos3:clone:${soundName}`);
    });

    test("Chatterbox offers its own voice and the saved sound, and going back to the usual voices clears the choice", async () => {
      await page.getByLabel("Speech model", {exact: true}).selectOption("chatterbox");
      const values = await page.getByLabel("Narrator voice").locator("option").evaluateAll((list) => list.map((one) => one.value));
      assert.equal(values[0], "chatterbox:", "Chatterbox's own voice comes first");
      assert.ok(values.includes(`chatterbox:clone:${soundName}`), "the saved sound can be copied by Chatterbox too");
      await page.getByLabel("Speech model", {exact: true}).selectOption("");
      assert.equal(await page.getByLabel("Narrator voice").inputValue(), "", "the usual voices start at the face's own voice");
      await page.screenshot({path: path.join(SHOT_DIR, `4-chatterbox-${screenName}.png`)});
    });

    test("the help button beside the menu opens and closes", async () => {
      await page.getByRole("button", {name: "About: The speech model"}).click();
      await page.getByText("Chatterbox, VelvetVoice and ZONOS3-Mini can copy a voice").waitFor();
      await page.keyboard.press("Escape");
      await page.getByText("Chatterbox, VelvetVoice and ZONOS3-Mini can copy a voice").waitFor({state: "detached"});
    });
  });
}
