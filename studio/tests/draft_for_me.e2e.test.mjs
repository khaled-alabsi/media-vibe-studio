// "Draft for me", checked in a real browser at 1440, 1100 and 768 px with the mouse and on a 375 px phone with touch: the start screen creates a project and opens
// the dialog; the idea, the context and a scene count are sent to the model (a stand-in host answers); the draft is changed and built after the
// chosen scene, and one Undo takes the scenes away; the Type menu shows the chosen kind of video's types and its choice is drafted with;
// the microphone button is held, a real recording (Chromium's fake microphone plays
// studio/tests/fixtures/speech-heart-chambers.wav) is written down by the real Whisper small on this machine, and the words are added to the box;
// a refused microphone and a page that is not secure are told in plain words. Screenshots go to temp/draft-for-me/.
// Run: node --test --test-timeout=900000 studio/tests/draft_for_me.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, or MVS_PAGE_DIR=<folder of another build> to serve that build.
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {mkdirSync, mkdtempSync, readdirSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {buildStudioPage, REPO_PYTHON} from "./local_programs.mjs";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "draft-for-me");
const ACTOR_TYPES_DIR = path.join(REPO_ROOT, "agent-context", "types", "who-is-actor");
const SPEECH_FILE = path.join(REPO_ROOT, "studio", "tests", "fixtures", "speech-heart-chambers.wav");
const READY_LIMIT_MS = 180000;
const SEEN_LIMIT_MS = 15000;
const WRITTEN_LIMIT_MS = 120000;     // the first recording loads Whisper
const SPOKEN_MS = 2400;              // how long the fake microphone must have been loud before the button is let go: the whole sentence
const SIZE_LIST = [
  {name: "desktop", width: 1440, options: {viewport: {width: 1440, height: 900}}},
  {name: "laptop", width: 1100, options: {viewport: {width: 1100, height: 800}}},
  {name: "tablet", width: 768, options: {viewport: {width: 768, height: 1024}}},
  {name: "phone", width: 375, options: {...devices["iPhone 13"], viewport: {width: 375, height: 800}}},
];

let browser;
let fakeUrl;
let serverUrl;
let catalogue;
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
  buildStudioPage();
  mkdirSync(SHOT_DIR, {recursive: true});
  const python = REPO_PYTHON;
  fakeUrl = await startProcess(python, ["studio/tests/fake_model_host.py"], /fake model host on (http:\/\/\S+)/);
  const projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-draft-"));
  folderList.push(projectsDir);
  serverUrl = await startProcess(python, ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                                 /Media Vibe Studio on (http:\/\/[^/]+)\//,
                                 {MVS_LM_URL: fakeUrl, MVS_LM_MODEL: "fake-language-model", MVS_PICTURE_URL: fakeUrl});
  // Chromium's fake microphone plays the speech file instead of a real microphone, and allows it without asking
  browser = await chromium.launch({args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
                                          `--use-file-for-fake-audio-capture=${SPEECH_FILE}`]});
});

after(async () => {
  await browser?.close();
  processList.forEach((child) => child.kill());
  folderList.forEach((folder) => rmSync(folder, {recursive: true, force: true, maxRetries: 5, retryDelay: 200}));
});

// The page measures how long the microphone's sound has been loud (window.__loudMs), so the test lets go of the button when the sentence
// has been spoken and never after a fixed wait.
const MEASURE_SOUND = () => {
  const real = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
  window.__loudMs = 0;
  let counting = null;
  navigator.mediaDevices.getUserMedia = async (constraints) => {
    const stream = await real(constraints);
    const audio = new AudioContext();
    await audio.resume();
    const analyser = audio.createAnalyser();
    audio.createMediaStreamSource(stream).connect(analyser);
    const numbers = new Float32Array(analyser.fftSize);
    window.__loudMs = 0;                  // each hold of the button opens a new stream and counts from zero
    clearInterval(counting);
    counting = setInterval(() => {
      analyser.getFloatTimeDomainData(numbers);
      const level = Math.sqrt(numbers.reduce((sum, one) => sum + one * one, 0) / numbers.length);
      if (level > 0.01) {
        window.__loudMs += 50;
      }
    }, 50);
    return stream;
  };
};

async function logIn(page) {
  await page.goto(serverUrl);
  const userName = page.getByLabel("User name");
  const start = page.getByRole("button", {name: "Create project"});
  await userName.or(start).waitFor();     // a context that logged in before is already past the login form
  if (await userName.isVisible()) {
    await userName.fill("admin");
    await page.getByLabel("Password").fill("admin");
    await page.getByRole("button", {name: "Log in"}).click();
  }
  await start.waitFor();
}

// Make a project of `kind` through the API and give me its folder; `edit` changes the project before it is saved.
async function makeProject(page, name, kind, edit) {
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name, kind}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  edit(project);
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  return made.folder;
}

async function openProject(page, folder) {
  await page.goto(`${serverUrl}/#/project/${folder}`);
  await page.reload();
  await page.getByRole("button", {name: "All projects"}).waitFor();
}

function makeScene(project, title, id) {
  return model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === "text_card"), id, title, project.resolution);
}

describe("Draft for me", () => {
  before(async () => {
    const page = await browser.newPage();
    await logIn(page);
    catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
    await page.close();
  });

  for (const size of SIZE_LIST) {
    const isPhone = size.name === "phone";
    describe(`at ${size.width} px`, () => {
      let context;
      let page;
      const showPanel = async (panelName) => {
        if (size.width <= 820) {         // the page shows one panel at a time up to 820 px
          const tab = page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: panelName});
          await (isPhone ? tab.tap() : tab.click());
        }
      };
      const sceneList = () => page.getByRole("navigation", {name: "Scenes"});
      const readTitles = async () => {
        await showPanel("Scenes");
        return sceneList().locator(".scene-text strong").allTextContents();
      };
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});
      const undoButton = () => page.getByRole("button", {name: "Undo", exact: true});
      const dialog = () => page.getByRole("dialog", {name: "Draft for me"});

      before(async () => {
        context = await browser.newContext(size.options);
      });
      after(async () => context.close());
      const freshPage = async (initScript) => {
        await page?.close();
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        if (initScript) {
          await page.addInitScript(initScript);
        }
      };
      // Hold the microphone button of `boxName` until the fake microphone has been loud for SPOKEN_MS, then let go: the mouse on the desktop,
      // a finger on the phone.
      const holdToSpeak = async (boxName) => {
        const button = page.getByRole("button", {name: `Hold to speak into ${boxName}`});
        await button.scrollIntoViewIfNeeded();
        const box = await button.boundingBox();
        const x = box.x + box.width / 2;
        const y = box.y + box.height / 2;
        const touch = isPhone ? await context.newCDPSession(page) : null;
        if (touch) {
          await touch.send("Input.dispatchTouchEvent", {type: "touchStart", touchPoints: [{x, y}]});
        } else {
          await page.mouse.move(x, y);
          await page.mouse.down();
        }
        await page.getByText("Listening. Let go of the button when you are done.").waitFor({timeout: SEEN_LIMIT_MS});
        await page.waitForFunction((wanted) => window.__loudMs >= wanted, SPOKEN_MS, {timeout: SEEN_LIMIT_MS, polling: 100});
        if (touch) {
          await touch.send("Input.dispatchTouchEvent", {type: "touchEnd", touchPoints: []});
        } else {
          await page.mouse.up();
        }
      };

      test("the start screen creates the project and opens Draft for me; the idea, the context and the count are drafted, changed and built", async () => {
        await freshPage();
        await logIn(page);
        await page.getByLabel("Project name").fill(`Drafted ${size.name}`);
        await page.getByLabel("What the video is about").fill("Why the heart has four chambers");
        await shot("start-screen");
        await page.getByRole("button", {name: "Draft for me"}).click();
        await dialog().waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await page.getByLabel("What the video is about").inputValue(), "Why the heart has four chambers", "the start screen's topic is the idea");
        assert.equal(await page.getByRole("list", {name: "The planned scenes"}).count(), 0, "nothing is drafted until the person asks");
        await page.getByLabel("Context for the draft").fill("For first-year nursing students");
        const asked = page.waitForRequest((request) => request.url().endsWith("/api/make/plan"));
        await page.getByRole("button", {name: "Draft the scenes"}).click();
        const request = (await asked).postDataJSON();
        assert.deepEqual([request.topic, request.context, request.sceneCount, request.afterIndex],
                         ["Why the heart has four chambers", "For first-year nursing students", 0, 0]);
        const rows = page.getByRole("list", {name: "The planned scenes"}).locator(".plan-row");
        await rows.first().waitFor({timeout: SEEN_LIMIT_MS});
        const rowCount = await rows.count();
        assert.ok(rowCount >= 4, `the whole video drafts ${rowCount} scenes`);
        assert.equal(await page.getByLabel("Tool of planned scene 2").inputValue(), "text_card");
        await page.getByText("The model also wrote this card's own content.").first().waitFor({timeout: SEEN_LIMIT_MS});
        await shot("draft");
        await expectNoSidewaysOverflow(page, "the Draft for me dialog with a draft");
        await page.getByLabel("Title of planned scene 1").fill("The four chambers");
        await page.getByRole("button", {name: `Take out planned scene ${rowCount}`}).click();
        const saved = page.waitForRequest((one) => one.method() === "PUT" && one.url().includes("/api/projects/"));
        await page.getByRole("button", {name: `Build ${rowCount - 1} scenes`}).click();
        await dialog().waitFor({state: "detached"});
        const titles = await readTitles();
        assert.equal(titles.length, rowCount, "the opening scene and the scenes kept");
        assert.equal(titles[1], "The four chambers");
        const scenes = (await saved).postDataJSON().scenes;
        const card = scenes[2];
        assert.equal(card.template, "text_card");
        assert.equal(card.data.kind, "quote", "the card plays the content the model wrote, not the example");
        assert.match(card.data.text, /^A quote for /);
        assert.deepEqual(card.animations.map((animation) => animation.events.map((event) => event.action)), [["show"], ["author"]]);
        await undoButton().click();
        assert.equal((await readTitles()).length, 1, "one Undo takes every drafted scene away");
      });

      test("inside a project the scenes come after the chosen scene, the scenes are counted, and one Undo takes them away", async () => {
        await freshPage();
        await logIn(page);
        const folder = await makeProject(page, `Inside ${size.name}`, "long", (project) => {
          project.scenes = ["One", "Two", "Three"].map((title, place) => makeScene(project, title, `s${place + 1}`));
        });
        await openProject(page, folder);
        await showPanel("Scenes");
        await sceneList().locator("[aria-label='Scene 2: Two']").click();
        await showPanel("Scenes");
        await page.getByRole("button", {name: "Draft for me"}).click();
        await dialog().waitFor({timeout: SEEN_LIMIT_MS});
        await page.getByText(/The new scenes come after scene 2 \(Two\)/).waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await page.getByLabel("How many scenes to draft").inputValue(), "1", "a project with scenes drafts one scene unless told otherwise");
        await page.getByLabel("What the video is about").fill("The valves");
        await page.getByLabel("How many scenes to draft").selectOption("2");
        const asked = page.waitForRequest((request) => request.url().endsWith("/api/make/plan"));
        await page.getByRole("button", {name: "Draft the scenes"}).click();
        const request = (await asked).postDataJSON();
        assert.deepEqual([request.sceneCount, request.afterIndex, request.sceneTitles], [2, 1, ["One", "Two", "Three"]]);
        await page.getByRole("list", {name: "The planned scenes"}).locator(".plan-row").nth(1).waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await page.getByRole("list", {name: "The planned scenes"}).locator(".plan-row").count(), 2, "two scenes were asked for, two are drafted");
        await shot("inside-project");
        await page.getByRole("button", {name: "Build 2 scenes"}).click();
        await dialog().waitFor({state: "detached"});
        const titles = await readTitles();
        assert.equal(titles.length, 5);
        assert.deepEqual([titles[0], titles[1], titles[4]], ["One", "Two", "Three"], "the scenes around the new ones keep their places");
        assert.match(titles[2], /part 1$/);
        await undoButton().click();
        assert.deepEqual(await readTitles(), ["One", "Two", "Three"], "one Undo takes both scenes away");
      });

      test("the Type menu shows the types of a kind of video that has them, its choice is drafted with, and a kind without types shows none", async () => {
        await freshPage();
        await logIn(page);
        const folder = await makeProject(page, `Typed ${size.name}`, "long", () => {});
        await openProject(page, folder);
        await showPanel("Scenes");
        await page.getByRole("button", {name: "Draft for me"}).click();
        await dialog().waitFor({timeout: SEEN_LIMIT_MS});
        const typeMenu = page.getByLabel("Type of the kind of video");
        assert.equal(await typeMenu.count(), 0, "with no kind of video chosen there is no Type menu");
        await page.getByLabel("Kind of video to draft").selectOption("large-language-model");
        await typeMenu.waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await typeMenu.locator("option").allTextContents(), ["The style as it is", "Cyber retro", "Dual retro"]);
        assert.equal(await typeMenu.inputValue(), "", "the style as it is is chosen first");
        await typeMenu.selectOption("dual-retro");
        await page.getByText(/^Changes the colours, the opening scene and the setup scene/).waitFor({timeout: SEEN_LIMIT_MS});
        await typeMenu.scrollIntoViewIfNeeded();
        const box = await typeMenu.boundingBox();
        assert.ok(box.x >= 0 && box.x + box.width <= size.width, `the Type menu lies inside the ${size.width} px screen (${box.x} to ${box.x + box.width})`);
        await expectNoSidewaysOverflow(page, "the Draft for me dialog with the Type menu");
        await shot("type-menu");
        await page.getByLabel("What the video is about").fill("Two models build a game");
        const asked = page.waitForRequest((request) => request.url().endsWith("/api/make/plan"));
        await page.getByRole("button", {name: "Draft the scenes"}).click();
        const request = (await asked).postDataJSON();
        assert.deepEqual([request.style, request.videoType], ["large-language-model", "dual-retro"]);
        await page.getByRole("list", {name: "The planned scenes"}).locator(".plan-row").first().waitFor({timeout: SEEN_LIMIT_MS});
        await page.getByLabel("Kind of video to draft").selectOption("news");
        await typeMenu.waitFor({state: "detached", timeout: SEEN_LIMIT_MS});
        await shot("no-type-menu");
        await page.getByLabel("Kind of video to draft").selectOption("who-is-actor");
        await typeMenu.waitFor({timeout: SEEN_LIMIT_MS});
        const actorTypeList = readdirSync(ACTOR_TYPES_DIR).filter((name) => name.endsWith(".md")).map((name) => name.slice(0, -3)).sort();
        assert.deepEqual(await typeMenu.locator("option").evaluateAll((list) => list.map((option) => option.value)), ["", ...actorTypeList]);
        assert.equal(await typeMenu.locator('option[value="film-set"]').textContent(), "Film set (the default)");
        assert.equal(await typeMenu.inputValue(), "film-set", "the actor kind of video starts on its default type");
        await page.getByText(/^Changes the look and the tools of five scenes/).waitFor({timeout: SEEN_LIMIT_MS});
        await typeMenu.scrollIntoViewIfNeeded();
        await expectNoSidewaysOverflow(page, "the Draft for me dialog with the actor's default type");
        await shot("default-type");
      });

      test("holding the microphone button writes the spoken words into the idea and into the context", async () => {
        await freshPage(MEASURE_SOUND);
        await logIn(page);
        const folder = await makeProject(page, `Speaking ${size.name}`, "long", () => {});
        await openProject(page, folder);
        await showPanel("Scenes");
        await page.getByRole("button", {name: "Draft for me"}).click();
        await dialog().waitFor({timeout: SEEN_LIMIT_MS});
        await page.getByLabel("What the video is about").fill("Typed first.");
        const answered = page.waitForResponse((response) => response.url().includes("/api/transcribe/"), {timeout: WRITTEN_LIMIT_MS});
        await holdToSpeak("the idea");
        const answer = await answered;
        const answerText = await answer.text();
        assert.equal(answer.status(), 200, `the studio answered the recording with ${answerText}`);
        assert.match(answerText, /heart/i, `the recording was written down as ${answerText}`);
        await page.waitForFunction(() => !document.querySelector("button[aria-label='Hold to speak into the idea']").disabled, null, {timeout: WRITTEN_LIMIT_MS});
        await page.waitForFunction(() => /heart/i.test(document.querySelector("textarea[aria-label='What the video is about']").value), null, {timeout: WRITTEN_LIMIT_MS});
        const idea = await page.getByLabel("What the video is about").inputValue();
        assert.match(idea, /^Typed first\. .*heart.*chambers/i, `the spoken words are added after the typed ones (${idea})`);
        assert.equal(await page.getByLabel("Context for the draft").inputValue(), "", "the context box is untouched");
        await page.waitForFunction(() => !document.querySelector("button[aria-label='Hold to speak into the idea']").hasAttribute("data-loading"), null, {timeout: SEEN_LIMIT_MS});
        await shot("spoken-idea");
        await holdToSpeak("the context");
        await page.waitForFunction(() => /heart/i.test(document.querySelector("textarea[aria-label='Context for the draft']").value), null, {timeout: WRITTEN_LIMIT_MS});
        assert.match(await page.getByLabel("Context for the draft").inputValue(), /heart.*chambers/i);
        await expectNoSidewaysOverflow(page, "the Draft for me dialog after speaking");
      });

      test("a refused microphone and a page that is not secure are told in plain words", async () => {
        await freshPage(() => {
          navigator.mediaDevices.getUserMedia = () => Promise.reject(Object.assign(new Error("denied"), {name: "NotAllowedError"}));
        });
        await logIn(page);
        const folder = await makeProject(page, `Refused ${size.name}`, "long", () => {});
        await openProject(page, folder);
        await showPanel("Scenes");
        await page.getByRole("button", {name: "Draft for me"}).click();
        await dialog().waitFor({timeout: SEEN_LIMIT_MS});
        const hold = async () => {
          const box = await page.getByRole("button", {name: "Hold to speak into the idea"}).boundingBox();
          await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
          await page.mouse.down();
          await page.mouse.up();
        };
        await hold();
        await page.getByText(/The browser did not allow the microphone\. Allow the microphone for this page in the browser's address bar/).waitFor({timeout: SEEN_LIMIT_MS});
        await shot("microphone-refused");
        await expectNoSidewaysOverflow(page, "the refused microphone's message");

        await freshPage(() => Object.defineProperty(window, "isSecureContext", {value: false}));
        await logIn(page);
        await openProject(page, folder);
        await showPanel("Scenes");
        await page.getByRole("button", {name: "Draft for me"}).click();
        await dialog().waitFor({timeout: SEEN_LIMIT_MS});
        await hold();
        await page.getByText(/only on a secure page \(https, or localhost\)/).waitFor({timeout: SEEN_LIMIT_MS});
        await shot("page-not-secure");
      });
    });
  }
});
