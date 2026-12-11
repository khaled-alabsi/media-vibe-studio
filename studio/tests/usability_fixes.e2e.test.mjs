// The usability critic's round 2 fixes, each checked in a real browser at 1280 px and on a 375 px phone with touch:
// Fast preview and Full video wait for their own button, the tool picker says whether it adds a scene or changes the
// tool, the Export dialog's Fast preview link opens it, a page problem is listed under Problems, a tool's text is short
// and in words, the animation words box grows, the typed target and settings boxes are labelled and not doubled, faces are
// named in words with a picture, the dialogs name no machine or folder, and kept pictures say what to do with them.
// Screenshots go to temp/usability-fixes/.
// Run: node --test --test-timeout=900000 studio/tests/usability_fixes.e2e.test.mjs
import {after, before, beforeEach, describe, test} from "node:test";
import "./no_local_settings.mjs";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {withFullExample} from "./full_example.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "usability-fixes");
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const VIEW_READY_LIMIT_MS = 90000;      // d2v builds a scene's timeline, then the tool page draws it
const SEEN_LIMIT_MS = 15000;            // a part that is already on the page shows within this
const SIZE_LIST = [
  {name: "desktop", width: 1280, options: {viewport: {width: 1280, height: 800}}},
  {name: "phone", width: 375, options: {...devices["iPhone 13"], viewport: {width: 375, height: 800}}},
];
const PHONE_WORDS = "A hash table sends every key through a rule to one bucket, and keys that land in the same bucket wait in a chain.";

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let catalogue;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-usability-"));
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
  if (!process.env.MVS_KEEP_BUILT_PAGE) {   // set it to run the tests on the page as it was last built, to see them fail on older code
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

async function logIn(page) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
}

// Make a Long project through the API and give me its folder; `edit` changes the project before it is saved.
async function makeProject(page, name, edit) {
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name, kind: "long"}})).json();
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

function findTool(name) {
  return catalogue.templates.find((entry) => entry.name === name);
}

describe("the usability fixes", () => {
  before(async () => {
    const page = await browser.newPage();
    await logIn(page);
    catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
    await page.close();
  });

  for (const size of SIZE_LIST) {
    describe(`at ${size.width} px`, () => {
      let context;
      let page;
      let mainFolder;

      const showPanel = async (tabName) => {
        if (size.name === "phone") {
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: tabName}).click();
        }
      };
      const showPart = async (partName) => {
        await showPanel("Details");
        await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: partName}).click();
      };
      const selectScene = async (number) => {
        await showPanel("Scenes");
        await page.getByRole("navigation", {name: "Scenes"}).getByRole("button", {name: new RegExp(`^Scene ${number}:`)}).click();
      };
      const section = (title) => page.locator(".panel-details .section")
        .filter({has: page.locator(".disclosure-header", {hasText: new RegExp(`^${title}$`)})});
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        await logIn(page);
        mainFolder = await makeProject(page, `Usability ${size.name}`, (project) => {
          project.scenes[0].avatar = {shape: "circle", corner: "top-right", size: "small"};
          project.scenes.push(model.buildSceneFromTemplate(findTool("chalkboard"), "scene-2", "Board"));
          project.pictures = [{file: "picture-0123456789abcdef.png", prompt: "A red heart on a table"}];
          project.scenes[0].pictures = ["picture-0123456789abcdef.png"];
        });
        await openProject(page, mainFolder);
        await page.frameLocator("iframe[title='Scene page']").locator(".d2v-header").waitFor({timeout: VIEW_READY_LIMIT_MS});
      });

      after(async () => context?.close());

      // a test that failed with a dialog or a menu open leaves nothing in the way of the next one
      beforeEach(async () => {
        await page.keyboard.press("Escape");
      });

      test("the tool picker says whether a pick adds a scene or changes this scene's tool (defect)", async () => {
        // Defect: both pickers were titled "Choose a tool", though one adds a scene after this one and the other
        // throws away this scene's content. Fix: each picker's title and one line under it name what a pick does.
        await selectScene(2);
        if (size.name === "phone") {
          await showPanel("Scenes");
          await page.getByRole("button", {name: "Add scene", exact: true}).click();   // a phone has no component bar
        } else {
          await showPanel("View");
          await page.getByRole("button", {name: "All tools…"}).click();
        }
        const adding = page.getByRole("dialog", {name: "Add a scene with this tool"});
        await adding.waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await adding.innerText(), /It comes after scene 2; this scene stays as it is\./);
        await page.keyboard.press("Escape");
        await adding.waitFor({state: "hidden"});
        if (size.name === "phone") {
          await page.keyboard.press("Escape");   // the sheet the picker was opened from
          await page.getByRole("button", {name: "All tools…"}).waitFor({state: "hidden"});
        }
        await showPart("Tool");
        await page.getByRole("button", {name: "Change tool"}).click();
        const changing = page.getByRole("dialog", {name: "Change this scene's tool"});
        await changing.waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await changing.innerText(), /Names and numbers go over to a tool of the same job; any other shows its example\. The words stay\./);
        await shot("picker-change");
        // the rows hold no code quotes and no whole contract
        const rowTextList = await changing.locator(".tool-row small").allInnerTexts();
        assert.ok(rowTextList.length > 10, "the picker lists the tools");
        assert.deepEqual(rowTextList.filter((text) => text.includes("`")), [], "no row shows a backtick");
        assert.deepEqual(rowTextList.filter((text) => text.length > 130), [], "no row shows more than its first part");
        await page.keyboard.press("Escape");
        await changing.waitFor({state: "hidden"});
      });

      test("the Tool tab says what the tool is for in one everyday sentence, with no code quotes (defect)", async () => {
        // Defect: the Tool tab printed the first part of the tool's 700-character contract with code words in it.
        // Fix: the contract's own short sentence in everyday words, and no More button for the models' long text.
        await selectScene(2);
        await showPart("Tool");
        const tool = section("Tool");
        const body = tool.locator(".short-text-body");
        const shortText = await body.innerText();
        assert.equal(shortText, findTool("chalkboard").hint, "the tool's line is the contract's sentence for the page");
        assert.ok(shortText.length <= 130, `the tool's line has ${shortText.length} characters`);
        assert.ok(!shortText.includes("`"));
        assert.equal(await tool.getByRole("button", {name: "More"}).count(), 0, "no button for the models' long text");
        const actions = section("Actions on each animation");
        const helpList = await actions.locator(".short-text-body").allInnerTexts();
        assert.ok(helpList.length > 0, "the actions show their help");
        assert.deepEqual(helpList.filter((text) => text.includes("`") || text.length > 130), [], "every action help is short and quote-free");
        await shot("tool-tab");
      });

      test("the typed targets box shows only when there are no target buttons, and the settings box is labelled (defect)", async () => {
        // Defect: under every action two boxes without a visible label sat: one repeated the chosen targets, one held
        // {"trace":"circle"}, the value of the laser's way of marking above. Fix: the targets box shows only for an
        // action with no buttons, both boxes have a visible label, and the settings box leaves out the laser's way.
        await selectScene(2);
        await showPart("Tool");
        const actions = section("Actions on each animation");
        const first = actions.locator(".event").first();
        assert.ok(await first.getByRole("button", {name: "ich"}).count() > 0, "the write action offers its target buttons");
        assert.equal(await first.getByRole("textbox", {name: /^Targets/}).count(), 0, "a box typed beside the buttons is gone");
        await first.getByLabel("Action 1 of animation 1", {exact: true}).selectOption("go");
        const typed = first.getByRole("textbox", {name: "Targets, typed"});
        await typed.waitFor({timeout: SEEN_LIMIT_MS});
        assert.ok(await first.locator("label", {hasText: "Targets, typed"}).isVisible(), "the label is on the page");
        await first.getByLabel("Action 1 of animation 1", {exact: true}).selectOption("point");
        await first.getByLabel("Laser of action 1 of animation 1", {exact: true}).selectOption("circle");
        await first.locator(".disclosure-header", {hasText: "More settings"}).click();   // the settings box is folded until it is opened
        await first.locator("label", {hasText: "Other settings"}).waitFor({state: "visible", timeout: SEEN_LIMIT_MS});   // the section opens with a transition
        assert.ok(await first.locator("label", {hasText: "Other settings"}).isVisible(), "the settings box has a visible label");
        assert.equal(await first.getByRole("textbox", {name: "Other settings"}).inputValue(), "", "the laser's way is not repeated");
        await shot("actions");
      });

      test("the words of an animation show whole, the box growing with them (defect)", async () => {
        // Defect: the words box was two lines high with no way to see the rest of a sentence of 100 characters.
        // Fix: the box grows with its text, up to six lines.
        await selectScene(2);
        await showPart("Voice");
        const box = page.getByLabel("What the voice says in animation 1");
        await box.fill(PHONE_WORDS);
        const fits = await box.evaluate((element) => element.scrollHeight <= element.clientHeight + 1);
        assert.ok(fits, "a sentence of 115 characters is shown whole");
        const lineHeight = await box.evaluate((element) => parseFloat(getComputedStyle(element).lineHeight));
        const sixLines = lineHeight * 6 + 40;
        await box.fill(Array.from({length: 20}, (_, index) => `Line ${index + 1} of the words.`).join("\n"));
        const tall = await box.evaluate((element) => ({client: element.clientHeight, scroll: element.scrollHeight}));
        assert.ok(tall.client < sixLines && tall.client < tall.scroll, `a long text stops at six lines: ${JSON.stringify(tall)}`);
        await box.fill(PHONE_WORDS);
        await shot("words");
      });

      test("faces are named in words, the face box has its own row, and the face shows as a picture (defect)", async () => {
        // Defect: the faces read "young-man-kenji", the scene's Face box was half a row wide and cut "Project face
        // (young", and no face showed as a picture. Fix: the names are words, the box takes the row, a picture stands beside it.
        await selectScene(1);
        await showPart("Avatar");
        const face = page.getByLabel("Avatar face");
        const optionList = await face.locator("option").allInnerTexts();
        assert.match(optionList[0], /^Project face \(\S+ \S+, [^()]+( \([^()]+\))?\)$/, "the project's face reads as a person: who, then how the hair or look is");
        assert.deepEqual(optionList.filter((text) => text.includes("-")), [], "no face name shows its file name's dashes");
        const faceBox = await face.boundingBox();
        const shapeBox = await page.getByRole("radiogroup", {name: "Avatar shape"}).boundingBox();
        assert.ok(faceBox.width >= shapeBox.width * 0.6, `the face box is ${faceBox.width} px, the shape row ${shapeBox.width} px`);
        const thumb = page.locator(".face-thumb").first();
        await thumb.waitFor({timeout: SEEN_LIMIT_MS});
        await page.waitForFunction(() => document.querySelector(".face-thumb").naturalWidth > 0, null, {timeout: SEEN_LIMIT_MS});
        await shot("avatar");
      });

      test("a kept picture says what to do with it (defect)", async () => {
        // Defect: no line said that a kept picture shows in the video only when a picture box of the tool takes it, and the list wrote the code word
        // "resource:" before each picture's name. Fix: one hint above the list that names the choice "A picture you made"; each picture shows its name and a small picture.
        await showPart("Picture");
        const list = page.getByRole("list", {name: "Pictures and recordings of this project"});
        await list.waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await page.locator(".panel-details").innerText(), /choose "A picture you made" in a picture box of the tool/);
        const text = await list.innerText();
        assert.ok(text.includes("picture-0123456789abcdef.png") && !text.includes("resource:"), "the picture's name is shown with no code word before it");
        assert.ok(await list.locator("img.made-thumb").count() > 0, "a small picture stands beside the name");
        await shot("picture");
      });

      test("the Export dialog names no machine, folder or file, and its Fast preview link opens the preview (defect)", async () => {
        // Defect: the dialog said "request folder", "vibe2video skill", "media-vibe-studio folder" and listed two file
        // names, and the words "Fast preview" in it only closed the dialog. Fix: plain words, and the link opens Fast preview.
        await page.getByRole("button", {name: "Make the video"}).click();
        await page.getByRole("menuitem", {name: "Export for the agent"}).click();
        const dialog = page.getByRole("dialog", {name: "Export for the agent"});
        await dialog.getByTestId("export-command").waitFor({timeout: VIEW_READY_LIMIT_MS});
        const prose = await dialog.evaluate((element) => {
          const copy = element.cloneNode(true);
          copy.querySelectorAll("pre, code").forEach((code) => code.remove());
          return copy.innerText;
        });
        assert.match(prose, /Your scenes are saved as a folder an assistant can turn into the finished video\./);
        assert.doesNotMatch(prose, /request folder|vibe2video|media-vibe-studio|request\.md|studio-project\.json/i);
        await shot("export");
        await page.route("**/api/projects/*/preview-video", (route) => route.fulfill({
          contentType: "application/json", body: JSON.stringify({status: "idle", phase: "", done: 0, total: 0, message: ""})}));
        await dialog.getByRole("button", {name: "Fast preview"}).click();
        await page.getByRole("dialog", {name: "Fast preview"}).getByRole("button", {name: "Make the preview"}).waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await page.getByRole("dialog", {name: "Export for the agent"}).count(), 0, "the export dialog is closed");
        await page.keyboard.press("Escape");
        await page.unroute("**/api/projects/*/preview-video");
      });

      test("Fast preview and Full video start only on their own button (defect)", async () => {
        // Defect: opening Fast preview or Full video from the Make menu started the work at once (minutes of machine
        // time) with a single misclick. Fix: both open on their description and a start button; a job already running shows at once.
        const startList = {preview: 0, full: 0};
        const running = {status: "running", phase: "draw", done: 1, total: 4, message: "Drawing the scenes", sceneCount: 2,
                         elapsedSeconds: 5};
        const idle = {status: "idle", phase: "", done: 0, total: 0, message: ""};
        let isFullRunning = false;
        await page.route("**/api/projects/*/preview-video", (route) => {
          if (route.request().method() === "POST") {
            startList.preview += 1;
          }
          return route.fulfill({contentType: "application/json", body: JSON.stringify(startList.preview ? running : idle)});
        });
        await page.route("**/api/projects/*/full-video", (route) => {
          if (route.request().method() === "POST") {
            startList.full += 1;
          }
          return route.fulfill({contentType: "application/json", body: JSON.stringify(startList.full || isFullRunning ? running : idle)});
        });
        const openWay = async (menuName, dialogName) => {
          await page.getByRole("button", {name: "Make the video"}).click();
          await page.getByRole("menuitem", {name: menuName}).click();
          return page.getByRole("dialog", {name: dialogName});
        };
        const preview = await openWay("Fast preview", "Fast preview");
        await preview.getByRole("button", {name: "Make the preview"}).waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await preview.getByRole("progressbar").count(), 0);
        assert.equal(startList.preview, 0, "opening Fast preview started nothing");
        await shot("preview-before");
        await preview.getByRole("button", {name: "Make the preview"}).click();
        await preview.getByRole("progressbar").waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(startList.preview, 1, "the button started one preview");
        await page.keyboard.press("Escape");
        await preview.waitFor({state: "hidden"});

        const full = await openWay("Full video", "Full video");
        await full.getByRole("button", {name: "Make the video"}).waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await full.getByRole("progressbar").count(), 0);
        assert.equal(startList.full, 0, "opening Full video started nothing");
        assert.match(await full.innerText(), /another computer/);
        assert.doesNotMatch(await full.innerText(), /mac box|mac-box/i);
        await shot("full-before");
        await full.getByRole("button", {name: "Make the video"}).click();
        await full.getByRole("progressbar").waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(startList.full, 1, "the button started one video");
        await page.keyboard.press("Escape");
        await full.waitFor({state: "hidden"});

        // a video already running shows at once, with no start button
        const again = await openWay("Full video", "Full video");
        await again.getByRole("progressbar").waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await again.getByRole("button", {name: "Make the video"}).count(), 0);
        assert.equal(startList.full, 1, "opening it again started nothing");
        await page.keyboard.press("Escape");
        await page.unroute("**/api/projects/*/preview-video");
        await page.unroute("**/api/projects/*/full-video");
      });

      test("a scene the tool's page cannot draw is listed under Problems in words (defect)", async () => {
        // Defect: the page's error showed only over the picture, with backticks, and the Problems list stayed empty.
        // Fix: it is also listed under Problems, worded "This scene cannot be drawn: ...", without the backticks.
        const folder = await makeProject(page, `Usability hash ${size.name}`, (project) => {
          const scene = model.buildSceneFromTemplate(withFullExample(findTool("hash_table")), "scene-1", "Hash");
          delete scene.data.resize;
          project.scenes = [scene];
        });
        await openProject(page, folder);
        const strip = page.locator(".frame-note[role='alert']");
        await strip.waitFor({timeout: VIEW_READY_LIMIT_MS});
        assert.match(await strip.innerText(), /^This scene cannot be drawn: a resize event needs resize in the data/);
        await showPart("Scene");
        const problems = page.getByRole("list", {name: "Problems"});
        await problems.waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await problems.innerText(), /This scene cannot be drawn: a resize event needs resize in the data/);
        await shot("problems");
      });
    });
  }
});
