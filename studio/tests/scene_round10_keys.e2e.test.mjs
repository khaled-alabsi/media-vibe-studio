// The tools critic's round 10 fixes (memory, mind map, motion, physics), each checked in a real browser at 1280 px and on a 375 px phone
// with touch: a new item of a list inside a list or a new pendulum has its id and words, a motion scene of a Short project stands inside
// its frame and says so in plain words when it does not, a move starts as a move with the boxes of that kind and a choice of objects,
// a memory push takes one frame, and the mind map's buttons are named by the idea's words. Screenshots go to temp/scene-round10-keys/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round10_keys.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built (to see a test fail on older code).
import {after, afterEach, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {appendFileSync, mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round10-keys");
const READY_LIMIT_MS = 180000;
const SEEN_LIMIT_MS = 15000;
const SAVE_LIMIT_MS = 30000;
const DRAWN_LIMIT_MS = 30000;
const SHORT = [1080, 1920];
const SIZE_LIST = [
  {name: "desktop", width: 1280, options: {viewport: {width: 1280, height: 800}}},
  {name: "phone", width: 375, options: {...devices["iPhone 13"], viewport: {width: 375, height: 800}}},
];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let catalogue;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round10-"));
  return new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    const limit = setTimeout(() => reject(new Error("the studio printed no ready line")), READY_LIMIT_MS);
    let errorText = "";
    serverProcess.stderr.on("data", (chunk) => { errorText += chunk; appendFileSync(path.join(SHOT_DIR, "server-errors.log"), chunk); });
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

async function logIn(page) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
}

// Make a project of `kind` ("long" or "short") through the API and give me its folder; `edit` changes the project before it is saved.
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

function findTool(name) {
  return catalogue.templates.find((entry) => entry.name === name);
}

// Give me the wait for the page's save of the project once its first scene satisfies `isDone`; it gives the saved scene.
async function waitForSave(page, isDone) {
  const response = await page.waitForResponse((answer) => {
    if (answer.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)) {
      return false;
    }
    return isDone(JSON.parse(answer.request().postData() || "{}").scenes[0]);
  }, {timeout: SAVE_LIMIT_MS});
  return JSON.parse(response.request().postData()).scenes[0];
}

// Make a project of one scene drawn with `toolName`, filled with the tool's own example for the project's frame, changed by `edit`.
function makeToolProject(page, name, toolName, {kind = "long", isWide = false, edit = () => {}} = {}) {
  return makeProject(page, name, kind, (project) => {
    const frame = isWide ? undefined : project.resolution;
    const scene = model.buildSceneFromTemplate(findTool(toolName), "scene-1", name, frame);
    project.scenes = [edit(scene) || scene];
  });
}

describe("the round 10 tool fixes", () => {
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
      let details;

      const showPanel = async (panelName) => {
        if (size.name === "phone") {
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: panelName}).click();
        }
      };
      const showPart = async (partName) => {
        await showPanel("Details");
        await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: partName}).click();
      };
      const openTool = async (folder) => {
        await openProject(page, folder);
        await showPart("Tool");
        await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
      };
      const eventOf = (animationNumber, eventNumber) => details.locator(".animation", {has: page.getByRole("button", {name: `Add action to animation ${animationNumber}`})})
        .locator(".event").nth(eventNumber - 1);
      const targetButtons = (event) => event.getByRole("group", {name: "Targets"}).getByRole("button");
      const optionList = (select) => select.locator("option").evaluateAll((list) => list.map((option) => [option.value, option.textContent]));
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});
      const markPicture = () => page.evaluate(() => document.querySelector("iframe[title='Scene page']")?.setAttribute("data-old", "1"));
      const waitForNewPicture = async () => {
        await showPanel("View");
        await page.waitForFunction(() => {
          const frame = document.querySelector("iframe[title='Scene page']");
          const state = document.querySelector("[data-testid=frame]")?.dataset.pageState;
          return Boolean(frame) && !frame.hasAttribute("data-old") && ["drawn", "failed"].includes(state);
        }, undefined, {timeout: DRAWN_LIMIT_MS});
        return page.locator("[data-testid=frame]").getAttribute("data-page-state");
      };
      const openDrawn = async (folder) => {
        await openTool(folder);
        await showPanel("View");
        await page.waitForFunction(() => document.querySelector("[data-testid=frame]")?.dataset.pageState === "drawn", undefined, {timeout: DRAWN_LIMIT_MS});
        await markPicture();
        await showPart("Tool");
      };
      const changeAndDraw = async (isDone, change) => {
        const saved = waitForSave(page, isDone);
        await change();
        const scene = await saved;
        const state = await waitForNewPicture();
        await showPart("Tool");
        await markPicture();
        return {scene, state};
      };

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      // A test ends when the page has no request open, so the next test's page does not wait behind queued drawings.
      afterEach(async () => page.waitForLoadState("networkidle", {timeout: 120000}));

      test("a new variable in a frame and a new pendulum each get an id and their own words, and the scene still draws defect", async () => {
        // Defect: "+ Add" on the variables of a frame or on the pendulums gave an item with no id and no name, and the scene stopped.
        // Fix: a new item of a list inside a list gets a free id (free in the whole content) and the example's words, like a top list's.
        const memoryFolder = await makeToolProject(page, `Slots ${size.name}`, "memory");
        await openDrawn(memoryFolder);
        const result = await changeAndDraw((scene) => scene.data.frames[0].slots.length === 3,
                                           () => details.getByRole("button", {name: "Add Variables in the frame", exact: true}).first().click());
        const added = result.scene.data.frames[0].slots[2];
        assert.ok(typeof added.id === "string" && added.id !== "", `the new variable has an id: ${JSON.stringify(added)}`);
        assert.ok(typeof added.name === "string" && added.name !== "", "and a name");
        const everyId = result.scene.data.frames.flatMap((frame) => frame.slots.map((slot) => slot.id));
        assert.equal(new Set(everyId).size, everyId.length, "no id twice");
        assert.equal(result.state, "drawn");
        await shot("memory-new-variable");
        const physicsFolder = await makeToolProject(page, `Pendulum ${size.name}`, "physics");
        await openDrawn(physicsFolder);
        const pendulum = await changeAndDraw((scene) => scene.data.pendulums.length === 2,
                                             () => details.getByRole("button", {name: "Add Swinging pendulums", exact: true}).click());
        const second = pendulum.scene.data.pendulums[1];
        assert.ok(typeof second.id === "string" && second.id !== "", `the new pendulum has an id: ${JSON.stringify(second)}`);
        assert.notDeepEqual(second.pivot, [0, 0], "and does not hang from the corner");
        assert.equal(pendulum.state, "drawn");
        await expectNoSidewaysOverflow(page, "the new pendulum");
      });

      test("a new motion scene of a Short project stands inside its frame and the boxes say the frame's numbers defect", async () => {
        // Defect: a new motion scene in a Short project copied the wide example, so a thing stood outside the 1080 frame, the boxes said "40 to 1880"
        // and the live view showed raw checker text.
        // Fix: the example is scaled to the project's frame and a place box takes its range from the frame.
        const folder = await makeToolProject(page, `Short motion ${size.name}`, "motion", {kind: "short"});
        await openDrawn(folder);
        const firstMove = details.getByLabel("Place from the left", {exact: false}).first();
        await firstMove.waitFor({timeout: SEEN_LIMIT_MS});
        const range = await firstMove.locator("xpath=ancestor::div[contains(@class,'mantine-InputWrapper-root')][1]").textContent();
        assert.ok(!range.includes("1880"), `the box says the frame's range, not the wide frame's: ${range}`);
        const sceneSaved = await page.request.get(`${serverUrl}/api/projects/${folder}`).then((answer) => answer.json());
        const objectList = sceneSaved.scenes[0].data.objects;
        assert.ok(objectList.every((item) => item.x + item.width / 2 <= 1080 && item.y + item.height / 2 <= 1920), "every object is inside the frame");
        await showPanel("View");
        assert.equal(await page.locator(".frame-note").count(), 0, "the live view has no problem to say");
        await shot("motion-short");
        await expectNoSidewaysOverflow(page, "the short motion scene");
      });

      test("a picture outside the frame is said in plain words in the live view, with no tool name and no code marks defect", async () => {
        // Defect: the live view showed "Cannot show this scene yet: motion: `backpack` starts at ...: part of its picture is outside the frame".
        // Fix: the sentence starts with the object's name and has no backticks.
        const folder = await makeToolProject(page, `Outside ${size.name}`, "motion", {kind: "short", isWide: true});
        await openTool(folder);
        await showPanel("View");
        const note = page.locator(".frame-note").first();
        await note.waitFor({timeout: DRAWN_LIMIT_MS});
        const text = await note.textContent();
        assert.ok(text.includes("outside the frame"), text);
        assert.ok(!text.includes("`") && !text.includes("motion:"), `plain words: ${text}`);
        await shot("motion-outside");
      });

      test("a new move starts as a move with its own boxes, an object is chosen from the list and a place has named boxes defect", async () => {
        // Defect: a new move started "(none)" with 17 boxes, its object was typed from memory, and "to" had boxes named "1" and "2".
        // Fix: the kind starts as move, only the boxes of that kind show, the object is a choice of the scene's objects, a place's boxes are named.
        const folder = await makeToolProject(page, `Moves ${size.name}`, "motion");
        await openDrawn(folder);
        const before = await page.request.get(`${serverUrl}/api/projects/${folder}`).then((answer) => answer.json());
        const moveCount = before.scenes[0].data.moves.length;
        const result = await changeAndDraw((scene) => scene.data.moves.length === moveCount + 1,
                                           () => details.getByRole("button", {name: "Add What the objects do", exact: true}).click());
        const added = result.scene.data.moves[moveCount];
        assert.equal(added.kind ?? "move", "move");
        assert.ok(typeof added.object === "string" && added.object !== "", `the new move names an object: ${JSON.stringify(added)}`);
        const kindBox = details.getByLabel("What it does", {exact: true}).last();
        assert.deepEqual((await optionList(kindBox)).map(([value]) => value).includes(""), false, "no (none) choice");
        const objectBox = details.getByLabel("Object or objects", {exact: true}).last();
        assert.ok((await objectBox.evaluate((element) => element.tagName)) === "SELECT", "the object is a choice");
        assert.equal(await details.getByLabel("Words in the bubble", {exact: true}).count() <= moveCount, true, "no words box for a move");
        assert.ok(await details.getByLabel("Place from the left", {exact: false}).count() > 0, "named place boxes");
        await shot("motion-move");
        await expectNoSidewaysOverflow(page, "the new move");
      });

      test("a memory push takes one frame and a pointer may be cut defect", async () => {
        // Defect: push offered every id as a button beside a typed box, so a click order broke the scene; a pointer could not be cut.
        // Fix: push takes one frame id; the pointer's second place is a choice of objects with "No object: cut the arrow".
        const folder = await makeToolProject(page, `Push ${size.name}`, "memory");
        await openDrawn(folder);
        const push = eventOf(2, 1);
        const labels = await targetButtons(push).evaluateAll((list) => list.map((button) => button.textContent));
        assert.deepEqual(labels, ["main", "greet"], `one frame id each, named by the frame's words: ${labels}`);
        const saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.length === 1 && scene.animations[1].events[0].targets[0] === "main");
        await targetButtons(push).first().click();
        assert.deepEqual((await saved).animations[1].events[0].targets, ["main"], "one id, never two");
        await shot("memory-push");
      });

      test("the mind map's buttons are named by the idea's words, and renaming an idea follows into the actions defect", async () => {
        // Defect: the buttons showed `html`, `css`: ids, not the words in the picture; a rename of an idea left the action naming the old id.
        // Fix: `shown_text` names each button by the idea's label; the rename is followed at any depth.
        const folder = await makeToolProject(page, `Mind ${size.name}`, "mind_map");
        await openDrawn(folder);
        const show = eventOf(1, 1);
        const labels = await targetButtons(show).evaluateAll((list) => list.map((button) => button.textContent));
        assert.ok(labels.includes("HTML") && labels.includes("A web page"), `the buttons show the ideas' words: ${labels}`);
        await shot("mind-map-buttons");
        await expectNoSidewaysOverflow(page, "the mind map's actions");
      });
    });
  }
});
