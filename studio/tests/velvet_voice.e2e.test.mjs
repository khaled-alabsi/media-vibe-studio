// VelvetVoice in the studio, checked in a real browser at 1440, 1100, 768, 390 (an iPhone 13 with a finger) and 320 px: the Voice tab offers
// VelvetVoice beside the other speech models with its voices and a box that makes a voice from a sentence (it shows a waiting text, then
// plays the new voice once and keeps it in the voice list), and the Fast preview offers the draft voice, VelvetVoice first. The voice server is
// a fake one (studio/tests/fake_model_host.py): no model is loaded, and no voice is made from a description by a real model.
// Screenshots go to temp/velvet-studio/.
// Run: node --test --test-timeout=900000 studio/tests/velvet_voice.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built.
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "velvet-studio");
const READY_LIMIT_MS = 180000;
const VIEW_READY_LIMIT_MS = 60000;
const SEEN_LIMIT_MS = 15000;
const WAIT_TEXT = "Making the voice. This takes about 2 minutes.";
const SIZE_LIST = [
  {name: "desktop", width: 1440, options: {viewport: {width: 1440, height: 900}}},
  {name: "laptop", width: 1100, options: {viewport: {width: 1100, height: 800}}},
  {name: "tablet", width: 768, options: {viewport: {width: 768, height: 1024}}, hasTabs: true},   // up to 820 px the page is tabbed, as on a phone
  {name: "phone", width: 390, options: {...devices["iPhone 13"]}, isPhone: true, hasTabs: true},
  {name: "narrow-phone", width: 320, options: {...devices["iPhone 13"], viewport: {width: 320, height: 700}}, isPhone: true, hasTabs: true},
];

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
  if (!process.env.MVS_KEEP_BUILT_PAGE) {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  mkdirSync(SHOT_DIR, {recursive: true});
  const python = path.join(REPO_ROOT, ".venv/bin/python");
  const fakeUrl = await startProcess(python, ["studio/tests/fake_model_host.py"], /fake model host on (http:\/\/\S+)/);
  const projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-velvet-"));
  folderList.push(projectsDir);
  // the fake host is the voice server (so the studio starts none of its own) and the language host
  serverUrl = await startProcess(python, ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                                 /Media Vibe Studio on (http:\/\/[^/]+)\//,
                                 {MVS_LM_URL: fakeUrl, MVS_LM_MODEL: "fake-language-model", MVS_PICTURE_URL: fakeUrl,
                                  PB_PROVIDERS__SPEECH__URL: fakeUrl});
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  processList.forEach((child) => child.kill());
  folderList.forEach((folder) => rmSync(folder, {recursive: true, force: true, maxRetries: 5, retryDelay: 200}));
});

async function openNewProject(page, name) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: /^Short/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  await page.frameLocator("iframe[title='Scene page']").locator(".d2v-header").waitFor({timeout: VIEW_READY_LIMIT_MS});
}

// The Voice tab with its "Language and narrator" section open; a tabbed page (a phone, 768 px) shows the Details panel first.
async function openNarratorSection(page, size) {
  if (size.hasTabs) {
    const detailsTab = page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"});
    await (size.isPhone ? detailsTab.tap() : detailsTab.click());
  }
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Voice"}).click();
  await openSection(page, "Language and narrator");
}

// A box lies inside the screen's width, and the page does not scroll sideways.
async function expectInsideScreen(locator, width, where) {
  await locator.scrollIntoViewIfNeeded();
  const box = await locator.boundingBox();
  assert.ok(box && box.x >= 0 && box.x + box.width <= width + 1, `${where}: the box ${JSON.stringify(box)} is not inside ${width} px`);
}

for (const size of SIZE_LIST) {
  describe(`VelvetVoice in the studio at ${size.width} px (${size.name})`, () => {
    let context;
    let page;
    const press = (locator) => (size.isPhone ? locator.tap() : locator.click());
    const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});

    before(async () => {
      context = await browser.newContext(size.options);
      page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      await openNewProject(page, `Velvet ${size.name}`);
    });
    after(async () => context.close());

    test("the speech model menu offers VelvetVoice with its 27 voices, and the box that describes a voice is under the upload", async () => {
      await openNarratorSection(page, size);
      const modelMenu = page.getByRole("combobox", {name: "Speech model", exact: true});
      await modelMenu.waitFor({timeout: SEEN_LIMIT_MS});
      assert.deepEqual(await modelMenu.locator("option").allTextContents(),
        ["Kokoro and Pocket TTS (the usual voices)", "Chatterbox", "VelvetVoice", "ZONOS3-Mini"]);
      assert.equal(await page.getByRole("group", {name: "Describe a voice"}).count(), 0, "the box shows only with VelvetVoice chosen");
      await modelMenu.selectOption({label: "VelvetVoice"});

      const voiceMenu = page.getByRole("combobox", {name: "Narrator voice", exact: true});
      assert.equal(await voiceMenu.inputValue(), "velvet:alba");
      // the sounds other widths' projects saved on the shared fake voice server come after the 27 voices, as "Copy of <name>"
      assert.equal(await voiceMenu.locator("option:not([value*='clone:'])").count(), 27);
      assert.equal(await voiceMenu.locator("option").first().textContent(), "Alba (English)");
      const upload = page.getByRole("button", {name: "Upload a sound to copy its voice"});
      const box = page.getByRole("group", {name: "Describe a voice"});
      await box.waitFor({timeout: SEEN_LIMIT_MS});
      const [uploadBox, describeBox] = [await upload.boundingBox(), await box.boundingBox()];
      assert.ok(describeBox.y > uploadBox.y + uploadBox.height - 1, "the box is under the upload button");
      await expectInsideScreen(box, size.width, "the describe box");
      await expectInsideScreen(box.getByRole("button", {name: "Make this voice"}), size.width, "the Make this voice button");
      assert.equal(await box.getByRole("button", {name: "Make this voice"}).isDisabled(), true, "no sentence and no name, no voice");
      await expectNoSidewaysOverflow(page, "the Voice tab with VelvetVoice");
      assert.deepEqual(await findLookFaults(page), []);
      await shot("voice-tab");
    });

    test("the Fast preview offers the draft voice with VelvetVoice first, and sends the one that is chosen", async () => {
      const requestList = [];
      await page.route("**/api/projects/*/preview-video", (route) => {
        if (route.request().method() === "POST") {
          requestList.push(JSON.parse(route.request().postData()));
          return route.fulfill({contentType: "application/json", body: JSON.stringify({status: "failed", message: "stopped for the test"})});
        }
        return route.fulfill({contentType: "application/json", body: JSON.stringify({status: "idle", phase: "", done: 0, total: 0, message: ""})});
      });
      const openPreview = async () => {
        await press(page.getByRole("button", {name: "Make the video"}));
        await press(page.getByRole("menuitem", {name: "Fast preview"}));
        const dialog = page.getByRole("dialog", {name: "Fast preview"});
        await dialog.getByRole("button", {name: "Make the preview"}).waitFor({timeout: SEEN_LIMIT_MS});
        return dialog;
      };
      let dialog = await openPreview();
      const draftMenu = dialog.getByRole("combobox", {name: "Draft voice", exact: true});
      assert.deepEqual(await draftMenu.locator("option").allTextContents(), ["VelvetVoice", "Kokoro"]);
      assert.equal(await draftMenu.inputValue(), "velvet", "VelvetVoice is the default for an English video");
      // Defect: the summary line read "English voice: Velvet:alba" for a VelvetVoice voice. Fix: it names the voice, "Alba".
      assert.match(await page.getByTestId("make-summary-line").innerText(), /English voice: Alba/);
      await expectInsideScreen(draftMenu, size.width, "the draft voice menu");
      await expectInsideScreen(dialog.getByRole("button", {name: "Make the preview"}), size.width, "the Make the preview button");
      const helpButton = dialog.getByRole("button", {name: "About: Draft voice"});
      await press(helpButton);
      await page.getByText(/Kokoro is the fast voice/).waitFor({timeout: SEEN_LIMIT_MS});
      await shot("fast-preview-help");
      await press(helpButton);
      await page.getByText(/Kokoro is the fast voice/).waitFor({state: "detached", timeout: SEEN_LIMIT_MS});
      await expectNoSidewaysOverflow(page, "the Fast preview dialog");
      await shot("fast-preview");

      await press(dialog.getByRole("button", {name: "Make the preview"}));
      await dialog.getByTestId("preview-failed").waitFor({timeout: SEEN_LIMIT_MS});
      await page.keyboard.press("Escape");
      dialog = await openPreview();
      await dialog.getByRole("combobox", {name: "Draft voice", exact: true}).selectOption({label: "Kokoro"});
      await press(dialog.getByRole("button", {name: "Make the preview"}));
      await dialog.getByTestId("preview-failed").waitFor({timeout: SEEN_LIMIT_MS});
      await page.keyboard.press("Escape");

      assert.deepEqual(requestList, [{draftVoice: "velvet"}, {draftVoice: "kokoro"}]);
      await page.unroute("**/api/projects/*/preview-video");
    });

    test("a voice described in words shows its waiting text, is played once, and is kept in the voice list", async () => {
      await openNarratorSection(page, size);
      const box = page.getByRole("group", {name: "Describe a voice"});
      const make = box.getByRole("button", {name: "Make this voice"});
      let release;
      const gate = new Promise((resolve) => { release = resolve; });
      await page.route("**/api/voices/describe", async (route) => {      // the server's answer waits here until the test lets it come
        await gate;
        await route.continue();
      });
      const voiceName = `calm man ${size.name}`;
      await box.getByRole("textbox", {name: "Description of the voice", exact: true}).fill("A calm older man, slow and warm.");
      assert.equal(await make.isDisabled(), true, "a sentence with no name makes no voice");
      await box.getByRole("textbox", {name: "Name of the new voice", exact: true}).fill(voiceName);
      assert.equal(await make.isDisabled(), false);

      await press(make);
      const waiting = box.getByRole("status");
      await waiting.waitFor({timeout: SEEN_LIMIT_MS});
      assert.equal(await waiting.textContent(), WAIT_TEXT);
      assert.equal(await make.isDisabled(), true, "the button waits while the voice is made");
      await expectInsideScreen(waiting, size.width, "the waiting text");
      await expectNoSidewaysOverflow(page, "the describe box while it waits");
      await shot("describe-waiting");
      release();

      const player = box.getByLabel(`Sample of the voice ${voiceName}`, {exact: true});
      await player.waitFor({timeout: SEEN_LIMIT_MS * 4});
      assert.match(await player.getAttribute("src"), /^api\/projects\/[a-z0-9-]+\/media\/voice-[0-9a-f]{16}\.wav$/);
      await waiting.waitFor({state: "detached"});
      const voiceMenu = page.getByRole("combobox", {name: "Narrator voice", exact: true});
      assert.equal(await voiceMenu.inputValue(), `velvet:clone:${voiceName}`, "the new voice is the project's voice");
      assert.equal(await voiceMenu.locator("option:checked").textContent(), `Copy of ${voiceName}`);
      assert.equal(await box.getByRole("textbox", {name: "Description of the voice", exact: true}).inputValue(), "", "the box is ready for the next voice");
      await expectInsideScreen(player, size.width, "the sample's player");
      await expectNoSidewaysOverflow(page, "the describe box after the voice was made");
      await shot("describe-made");
      await page.unroute("**/api/voices/describe");

      // the voice stays in the list after the page is loaded again
      await page.reload();
      await page.frameLocator("iframe[title='Scene page']").locator(".d2v-header").waitFor({timeout: VIEW_READY_LIMIT_MS});
      await openNarratorSection(page, size);
      const keptOption = page.getByRole("combobox", {name: "Narrator voice", exact: true}).locator(`option[value="velvet:clone:${voiceName}"]`);
      await keptOption.waitFor({state: "attached", timeout: SEEN_LIMIT_MS});   // the saved voices come from the server after the page loads
      assert.equal(await keptOption.count(), 1);
    });

    test("a refusal from the voice server is told in plain words beside the button, and the box keeps what was written", async () => {
      await openNarratorSection(page, size);
      await page.route("**/api/voices/describe", (route) => route.fulfill({
        status: 503, contentType: "application/json",
        body: JSON.stringify({error: "VelvetVoice is not installed on the voice server, so it cannot make a voice. Ask whoever runs the voice server to install it."})}));
      const box = page.getByRole("group", {name: "Describe a voice"});
      await box.getByRole("textbox", {name: "Description of the voice", exact: true}).fill("A bright young woman.");
      await box.getByRole("textbox", {name: "Name of the new voice", exact: true}).fill("bright woman");
      await press(box.getByRole("button", {name: "Make this voice"}));
      const refusal = box.getByRole("alert");
      await refusal.waitFor({timeout: SEEN_LIMIT_MS});
      assert.match(await refusal.textContent(), /^VelvetVoice is not installed on the voice server/);
      assert.equal(await box.getByRole("textbox", {name: "Name of the new voice", exact: true}).inputValue(), "bright woman");
      await expectInsideScreen(refusal, size.width, "the refusal");
      await shot("describe-refused");
      await page.unroute("**/api/voices/describe");
    });

    test("a project in German is offered Kokoro alone as its draft voice", async () => {
      await openNarratorSection(page, size);
      await page.getByRole("combobox", {name: "Language", exact: true}).selectOption("de");
      await press(page.getByRole("button", {name: "Make the video"}));
      await press(page.getByRole("menuitem", {name: "Fast preview"}));
      const dialog = page.getByRole("dialog", {name: "Fast preview"});
      await dialog.getByRole("button", {name: "Make the preview"}).waitFor({timeout: SEEN_LIMIT_MS});
      assert.equal(await dialog.getByRole("combobox", {name: "Draft voice", exact: true}).count(), 0, "VelvetVoice speaks English only");
      await shot("fast-preview-german");
      await page.keyboard.press("Escape");
    });
  });
}
