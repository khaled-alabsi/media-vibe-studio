// Undo and Stop in a real browser, at 1280 px and on a 375 px phone with touch. Undo: Delete scene, Change tool and every
// Remove (an animation, an action, a list item) are taken back by the notice's Undo button, the top bar's Undo button and
// Ctrl+Z, with no dialog asked, and the saved project follows each way; a box keeps its own Ctrl+Z. Stop: a running full
// video is ended from its dialog, the dialog reads "Stopped", and a new start makes the video. d2v's build is the stand-in
// `fake_full_build.py`, held at the face by a named pipe, so no test waits on the clock. Screenshots go to
// temp/undo-and-stop/.
// Run: node --test --test-timeout=900000 studio/tests/undo_and_stop.e2e.test.mjs
import {after, before, beforeEach, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {closeSync, constants, mkdirSync, mkdtempSync, openSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {expectNoSidewaysOverflow, findLookFaults} from "./page_checks.mjs";

const TESTS_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(TESTS_DIR, "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "undo-and-stop");
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const VIEW_READY_LIMIT_MS = 90000;      // d2v builds a scene's timeline, then the tool page draws it
const SEEN_LIMIT_MS = 15000;            // a part that is already on the page shows within this
const BUILD_LIMIT_MS = 60000;           // the page asks the server how far the video is every 2 s
const FACE_MESSAGE = "Making the talking face 1 of 1 on the mac box";
const SIZE_LIST = [
  {name: "desktop", width: 1280, options: {viewport: {width: 1280, height: 800}}},
  {name: "phone", width: 375, options: {...devices["iPhone 13"], viewport: {width: 375, height: 800}}},
];

let browser;
let serverProcess;
let serverUrl;
let workDir;
let modeFile;
let catalogue;

function startStudio() {
  return new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir",
                           path.join(workDir, "projects")],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"],
                           env: {...process.env, MVS_FULL_BUILD_SCRIPT: path.join(TESTS_DIR, "fake_full_build.py"),
                                 FAKE_BUILD_MODE_FILE: modeFile}});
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
  workDir = mkdtempSync(path.join(tmpdir(), "mvs-undo-stop-"));
  modeFile = path.join(workDir, "mode.txt");
  writeFileSync(modeFile, "ok");
  serverUrl = await startStudio();
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  if (workDir) {
    rmSync(workDir, {recursive: true, force: true});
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

describe("undo and stop", () => {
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
      let folder;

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
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});
      const readSaved = async () => (await (await page.request.get(`${serverUrl}/api/projects/${folder}`)).json());
      // run a page action and wait for the save it causes, so the saved project can be read
      const saveAfter = async (action) => {
        const saved = page.waitForResponse((response) => response.request().method() === "PUT"
          && response.url().endsWith(`/api/projects/${folder}`));
        await action();
        await saved;
      };
      const sceneCard = (number) => page.getByRole("navigation", {name: "Scenes"}).getByRole("button", {name: new RegExp(`^Scene ${number}:`)});
      const notice = () => page.locator(".undo-notice");
      const noticeUndo = () => page.getByRole("button", {name: "Undo", exact: true});
      const topUndo = () => page.getByRole("button", {name: "Undo the last change"});

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        await logIn(page);
      });

      after(async () => context?.close());

      // each test starts from its own project: three scenes (words, a text card, a pie with two animations and actions)
      beforeEach(async () => {
        await page.keyboard.press("Escape");
        folder = await makeProject(page, `Undo ${size.name} ${Date.now()}`, (project) => {
          project.scenes[0].title = "First";
          project.scenes[0].animations[0].words = "The first scene says hello.";
          project.scenes.push(model.buildSceneFromTemplate(findTool("pie"), "scene-2", "Second"));
          project.scenes[1].animations[0].words = "The pie shows three shares.";
          project.scenes[1].animations[1].words = "Search is the biggest.";
          project.scenes.push(model.buildSceneFromTemplate(findTool("chapter"), "scene-3", "Third"));
        });
        await openProject(page, folder);
        await page.frameLocator("iframe[title='Scene page']").locator(".d2v-header").waitFor({timeout: VIEW_READY_LIMIT_MS});
      });

      test("Delete scene is taken back by the notice's Undo with no question asked, and the saved project follows", async () => {
        assert.ok(await topUndo().isDisabled(), "with nothing changed there is nothing to undo");
        const before = await readSaved();
        await selectScene(2);
        await showPanel("Scenes");
        await saveAfter(() => page.getByRole("button", {name: "Delete", exact: true}).click());
        assert.equal(await page.getByRole("dialog").count(), 0, "no confirmation dialog");
        assert.equal(await sceneCard(3).count(), 0, "the scene is gone from the list");
        assert.equal((await readSaved()).scenes.length, 2, "the saved project follows the delete");
        await notice().waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await notice().innerText(), /^Scene deleted\./);
        await expectNoSidewaysOverflow(page, "the notice after a delete");
        const undoCut = await noticeUndo().evaluate((button) => button.scrollWidth > button.clientWidth);
        assert.equal(undoCut, false, "the notice's Undo button shows its whole word");
        assert.deepEqual(await findLookFaults(page), [], "the notice paints no gradient and no purple");
        if (size.name === "phone") {
          const noticeBox = await notice().boundingBox();
          const tabsBox = await page.getByRole("tablist", {name: "Panels"}).boundingBox();
          assert.ok(noticeBox.y + noticeBox.height <= tabsBox.y + 1, "the notice sits above the three tabs");
        }
        await shot("deleted");

        await saveAfter(() => noticeUndo().click());
        assert.match(await notice().innerText(), /^Undone: Scene deleted\.$/, "once used, the notice says what came back, with no Undo of its own");
        const restored = await readSaved();
        assert.deepEqual(restored.scenes, before.scenes, "the three scenes are saved as they were, in their places");
        assert.equal(await sceneCard(2).getAttribute("aria-current"), "true", "the scene that was deleted is the chosen one again");
        assert.ok(await topUndo().isDisabled(), "nothing is left to undo");
      });

      test("Ctrl+Z, Cmd+Z and the top bar's Undo take back several deletes one step at a time, and a box keeps its own Ctrl+Z", async () => {
        const before = await readSaved();
        await selectScene(3);
        await showPanel("Scenes");
        await saveAfter(() => page.getByRole("button", {name: "Delete", exact: true}).click());
        await saveAfter(() => page.getByRole("button", {name: "Delete", exact: true}).click());
        assert.equal((await readSaved()).scenes.length, 1);
        assert.ok(await topUndo().isEnabled());

        // a typing box takes Ctrl+Z for its own text: the delete stays
        const nameBox = page.getByRole("textbox", {name: "Project name"});
        await nameBox.click();
        await nameBox.press("ControlOrMeta+z");
        assert.equal((await readSaved()).scenes.length, 1, "Ctrl+Z in the project name box does not undo a delete");
        await nameBox.evaluate((element) => element.blur());

        await saveAfter(() => page.keyboard.press("Control+z"));
        assert.equal((await readSaved()).scenes.length, 2, "Ctrl+Z puts back the newest deleted scene");
        await saveAfter(() => page.keyboard.press("Meta+z"));
        assert.deepEqual((await readSaved()).scenes, before.scenes, "Cmd+Z puts back the one before it: all three scenes as they were");
        assert.ok(await topUndo().isDisabled());

        await sceneCard(3).click();
        await showPanel("Scenes");
        await saveAfter(() => page.getByRole("button", {name: "Delete", exact: true}).click());
        await saveAfter(() => topUndo().click());
        assert.deepEqual((await readSaved()).scenes, before.scenes, "the top bar's Undo puts the scene back");
      });

      test("Change tool is taken back with the content, the actions and the words", async () => {
        const before = await readSaved();
        await selectScene(2);
        await showPart("Tool");
        await page.getByRole("button", {name: "Change tool"}).click();
        const picker = page.getByRole("dialog", {name: "Change this scene's tool"});
        await picker.waitFor({timeout: SEEN_LIMIT_MS});
        await saveAfter(() => picker.getByRole("button", {name: "Tool text_card Quiz"}).click());
        assert.equal(await page.getByRole("dialog").count(), 0, "no question after the pick");
        const changed = await readSaved();
        assert.equal(changed.scenes[1].template, "text_card");
        await notice().waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await notice().innerText(), /^Tool changed\./);

        await saveAfter(() => noticeUndo().click());
        assert.deepEqual((await readSaved()).scenes, before.scenes, "the pie, its data, its actions and its words are back");
      });

      test("Remove of an animation, an action and a list item is taken back each time", async () => {
        const before = await readSaved();
        await selectScene(2);

        // an animation
        await showPart("Voice");
        await saveAfter(() => page.getByRole("button", {name: "Remove animation 2"}).click());
        assert.equal((await readSaved()).scenes[1].animations.length, 1);
        await notice().waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await notice().innerText(), /^Animation removed\./);
        await saveAfter(() => noticeUndo().click());
        assert.deepEqual((await readSaved()).scenes, before.scenes, "the animation and its words are back");

        // an action
        await showPart("Tool");
        await saveAfter(() => page.getByRole("button", {name: "Remove action 1 of animation 2"}).click());
        assert.equal((await readSaved()).scenes[1].animations[1].events.length, before.scenes[1].animations[1].events.length - 1);
        assert.match(await notice().innerText(), /^Action removed\./);
        await saveAfter(() => noticeUndo().click());
        assert.deepEqual((await readSaved()).scenes, before.scenes, "the action is back");

        // an item of the content's list
        const firstItem = page.locator(".panel-details .field-list .list-item").first();
        const itemHeading = await firstItem.locator("legend").first().innerText();     // "Boxes of the chart: Start": the notice names the item
        // the notice is read at the click, and the top bar's Undo pressed: on a busy machine the save comes after the notice's 8 seconds
        await saveAfter(async () => {
          await firstItem.locator("button[aria-label^='Remove ']").first().click();
          await notice().filter({hasText: `Removed ${itemHeading.split(": ").pop()}.`}).waitFor({timeout: SEEN_LIMIT_MS});
          await shot("item-removed");
        });
        assert.notDeepEqual((await readSaved()).scenes[1].data, before.scenes[1].data, "the item is gone from the saved content");
        await saveAfter(() => topUndo().click());
        assert.deepEqual((await readSaved()).scenes, before.scenes, "the item is back");
      });

      test("a colour chosen by its swatch and each press of a tick box are taken back defect", async () => {
        // Defect: a colour chosen by its swatch made no Undo step, nor did the second press of a tick box: Undo stayed grey, and the colour was lost.
        // Fix: every choice of a colour and every press of a tick box is a step of its own, named by its box.
        const before = await readSaved();
        await selectScene(2);
        await showPart("Tool");
        const swatchRow = page.locator(".panel-details .swatch-row").first();
        await swatchRow.waitFor({state: "attached", timeout: SEEN_LIMIT_MS});
        await page.locator(".panel-details details.field-more").evaluateAll((list) => list.forEach((each) => { each.open = true; }));
        const boxName = await swatchRow.getAttribute("aria-label");
        await saveAfter(() => swatchRow.locator("button[data-chosen='false']").nth(1).click());
        assert.notDeepEqual((await readSaved()).scenes[1].data, before.scenes[1].data, "the colour is in the saved content");
        await notice().filter({hasText: `${boxName} changed`}).waitFor({timeout: SEEN_LIMIT_MS});
        await saveAfter(() => topUndo().click());
        assert.deepEqual((await readSaved()).scenes, before.scenes, "the colour before is back");

        const tick = page.locator(".panel-details .content-form input[type='checkbox']").first();
        const wasOn = await tick.isChecked();
        await page.locator(".panel-details details.field-more").evaluateAll((list) => list.forEach((each) => { each.open = true; }));
        await tick.scrollIntoViewIfNeeded();
        await saveAfter(() => tick.click());        // each press waits for its save: two presses give back what is saved, which saves nothing
        await saveAfter(() => tick.click());
        await saveAfter(() => topUndo().click());
        assert.equal(await tick.isChecked(), !wasOn, "the first Undo takes back the second press only");
        await saveAfter(() => topUndo().click());
        assert.equal(await tick.isChecked(), wasOn, "the second Undo takes back the first");
      });

      test("a new animation takes the cursor, and is an Undo step apart from the words typed into it defect", async () => {
        // Defect: the cursor stayed on "+ Animation", so each space typed added one more, and one Undo took the animation and its sentence together.
        // Fix: the cursor goes into the new animation's voice box, and adding it is a step of its own.
        const before = await readSaved();
        await selectScene(2);
        await showPart("Voice");
        await saveAfter(() => page.getByRole("button", {name: "+ Animation"}).click());
        await page.waitForFunction(() => document.activeElement?.name === "animation-3-words", null, {timeout: SEEN_LIMIT_MS});
        assert.match(await notice().innerText(), /^Animation added\./);
        await saveAfter(() => page.keyboard.type("We end here."));
        await page.waitForFunction(() => document.activeElement?.value === "We end here.", null, {timeout: SEEN_LIMIT_MS});
        await saveAfter(() => topUndo().click());
        assert.deepEqual((await readSaved()).scenes[1].animations.map(({words}) => words), [...before.scenes[1].animations.map(({words}) => words), ""],
                         "the first Undo takes the sentence only");
        await saveAfter(() => topUndo().click());
        assert.deepEqual((await readSaved()).scenes, before.scenes, "the second Undo takes the animation");
      });

      test("one Undo takes back all the words typed into an action's box defect", async () => {
        // Defect: each letter typed into an action's words was an Undo step of its own, so Undo took back only the last letter.
        // Fix: what is typed into one box is one step until the cursor leaves it, whichever part of the form the box belongs to.
        const withPlane = await readSaved();
        withPlane.scenes.push(model.buildSceneFromTemplate(findTool("transform_plane"), "scene-4", "Plane"));
        assert.equal((await page.request.put(`${serverUrl}/api/projects/${folder}`, {data: withPlane})).status(), 200);
        await openProject(page, folder);
        const before = await readSaved();
        await selectScene(4);
        await showPart("Tool");
        const box = page.locator("[data-field-path='animations.1.events.0.text']").locator("input, textarea").first();
        await box.waitFor({timeout: SEEN_LIMIT_MS});
        await box.fill("");
        await box.blur();
        await saveAfter(() => topUndo().click());
        await saveAfter(() => box.pressSequentially("Lean"));
        await page.waitForFunction((element) => element.value.includes("Lean"), await box.elementHandle());
        await saveAfter(() => topUndo().click());
        assert.deepEqual((await readSaved()).scenes[3], before.scenes[3], "the action's words are as they were before the typing");
      });

      test("a remove of the chalkboard's own form is taken back", async () => {
        const board = model.buildSceneFromTemplate(findTool("chalkboard"), "scene-4", "Board");
        const withBoard = await readSaved();
        withBoard.scenes.push(board);
        assert.equal((await page.request.put(`${serverUrl}/api/projects/${folder}`, {data: withBoard})).status(), 200);
        await openProject(page, folder);
        await selectScene(4);
        await showPart("Tool");
        const before = await readSaved();
        const removeButton = page.locator(".panel-details .item-buttons button[aria-label^='Remove ']").first();
        await removeButton.waitFor({timeout: VIEW_READY_LIMIT_MS});
        await saveAfter(() => removeButton.click());
        assert.notDeepEqual((await readSaved()).scenes[3], before.scenes[3], "the board lost a piece");
        assert.match(await notice().innerText(), /^Removed Word: ich\./, "the notice says what went");
        await saveAfter(() => noticeUndo().click());
        assert.deepEqual((await readSaved()).scenes, before.scenes, "the piece is back");
      });

      const needsPipe = process.platform === "win32" && "holds the build on a named pipe (mkfifo), which Windows does not have";
      test("Stop ends a running full video, the dialog reads Stopped, and a new start makes the video", {skip: needsPipe}, async () => {
        const project = await readSaved();
        project.scenes[0].avatar = {shape: "circle", corner: "top-right", size: "small"};
        assert.equal((await page.request.put(`${serverUrl}/api/projects/${folder}`, {data: project})).status(), 200);
        await page.reload();
        await page.getByRole("button", {name: "All projects"}).waitFor();
        const pipe = path.join(workDir, `hold-${size.width}-${Date.now()}`);
        assert.equal(spawnSync("mkfifo", [pipe]).status, 0);
        writeFileSync(modeFile, `hold ${pipe}`);
        try {
          await page.getByRole("button", {name: "Make the video"}).click();
          await page.getByRole("menuitem", {name: "Full video"}).click();
          const dialog = page.getByRole("dialog", {name: "Full video"});
          assert.equal(await dialog.getByRole("button", {name: "Stop"}).count(), 0, "no Stop button before a video runs");
          await dialog.getByRole("button", {name: "Make the video"}).click();
          await dialog.getByTestId("full-video-message").filter({hasText: FACE_MESSAGE}).waitFor({timeout: BUILD_LIMIT_MS});
          const stopButton = dialog.getByRole("button", {name: "Stop", exact: true});
          await stopButton.waitFor({timeout: SEEN_LIMIT_MS});
          await expectNoSidewaysOverflow(page, "the full video dialog with its Stop button");
          assert.deepEqual(await findLookFaults(page), [], "the dialog paints no gradient and no purple");
          await shot("full-running");

          await stopButton.click();
          await dialog.getByTestId("full-video-stopped").waitFor({timeout: BUILD_LIMIT_MS});
          assert.equal(await dialog.getByTestId("full-video-stopped").innerText(), "Stopped.");
          assert.equal(await dialog.getByTestId("full-video").count(), 0, "no video was made");
          assert.equal(await dialog.getByRole("button", {name: "Stop"}).count(), 0, "the Stop button is gone");
          const job = await (await page.request.get(`${serverUrl}/api/projects/${folder}/full-video`)).json();
          assert.deepEqual([job.status, job.message], ["stopped", "Stopped"]);
          await expectNoSidewaysOverflow(page, "the full video dialog after a stop");
          await shot("full-stopped");

          writeFileSync(modeFile, "ok");
          await dialog.getByRole("button", {name: "Make the video"}).click();
          await dialog.getByTestId("full-video").waitFor({state: "attached", timeout: BUILD_LIMIT_MS});
          const done = await (await page.request.get(`${serverUrl}/api/projects/${folder}/full-video`)).json();
          assert.equal(done.status, "done");
        } finally {
          writeFileSync(modeFile, "ok");
          try {
            closeSync(openSync(pipe, constants.O_WRONLY | constants.O_NONBLOCK));   // lets a build still held go, so none is left waiting
          } catch (error) {
            if (error.code !== "ENXIO") {   // ENXIO: nothing waits on the pipe, as the stop ended the build
              throw error;
            }
          }
        }
      });
    });
  }
});
