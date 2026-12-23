// The strip under a phone's chalkboard: every add button is on the screen without a sideways swipe, in two rows; with a
// formula picked its words box stands above the tab bar and the line under the board is one line; a finger's drag on a
// word that is not picked picks it and moves it, as a mouse drag does. A desktop keeps its full words in the column
// beside the board.
// Run: node --test --test-timeout=900000 studio/tests/phone_strip.e2e.test.mjs
// MVS_PAGE_DIR serves another build of the page (an old one, to see the test fail there); MVS_KEEP_BUILT_PAGE=1 skips the build.
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const VIEW_READY_LIMIT_MS = 90000;      // d2v builds a scene's timeline, then the chalkboard page draws it
const SAVE_LIMIT_MS = 60000;            // a save waits behind the server's board rebuilds
const SEEN_LIMIT_MS = 10000;
const BOARD_SCENE_INDEX = 1;            // the opening card is scene 1; "Add chalkboard" adds the board as scene 2
const FINGER_PX = 40;                   // the least size of a finger's target
const DRAG_PX = 80;                     // a finger's drag on a word, in screen pixels
const ADD_WORD_LIST = ["Word", "Formula", "Sentence", "Diagram", "Drawn", "Arrow", "Line", "Pen"];
const SHOT_DIR = path.join(REPO_ROOT, "temp", "round-25-phone-look");

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-phone-strip-e2e-"));
  const usersFile = path.join(projectsDir, "users.json");
  writeFileSync(usersFile, JSON.stringify({admin: "admin"}));
  serverUrl = await new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir,
                           "--users-file", usersFile], {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    const limit = setTimeout(() => reject(new Error("the studio server printed no ready line")), SERVER_READY_LIMIT_MS);
    let errorText = "";
    serverProcess.stderr.on("data", (chunk) => { errorText += chunk; });
    serverProcess.on("exit", (code) => reject(new Error(`the studio server ended with ${code}: ${errorText}`)));
    serverProcess.stdout.on("data", (chunk) => {
      const match = String(chunk).match(/Media Vibe Studio on http:\/\/[^:]+:(\d+)\//);
      if (match) {
        clearTimeout(limit);
        resolve(`http://127.0.0.1:${match[1]}`);
      }
    });
  });
  browser = await chromium.launch();
  mkdirSync(SHOT_DIR, {recursive: true});
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  rmSync(projectsDir, {recursive: true, force: true});
});

// Log in, make a project, add a chalkboard scene (the tool's example: ich, du, wir in three animations), and wait until the
// live view drew it.
async function openBoard(page, name, isPhone) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: /^Short/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  if (isPhone) {
    await page.getByRole("button", {name: "Add a part or a scene"}).click();
  }
  const saving = waitForSavedBoard(page, (scene) => Boolean(scene));
  await page.getByRole("button", {name: "Add chalkboard"}).click();
  await saving;
  if (isPhone) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).click();
  }
  await page.getByText("Building the view…").waitFor({state: "hidden", timeout: VIEW_READY_LIMIT_MS});
  await page.locator('iframe[title="Scene page"]:not(.loading)').waitFor();
}

// Give me the next saved project's board scene that `isWanted(scene)` accepts, as the page sent it to the server.
async function waitForSavedBoard(page, isWanted) {
  const response = await page.waitForResponse((answer) => {
    if (answer.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)) {
      return false;
    }
    const project = JSON.parse(answer.request().postData() || "{}");
    return isWanted((project.scenes || [])[BOARD_SCENE_INDEX]);
  }, {timeout: SAVE_LIMIT_MS});
  return JSON.parse(response.request().postData()).scenes[BOARD_SCENE_INDEX];
}

// Give me the point of the page (CSS pixels) at the middle of the piece `pieceId` the board drew in the live view.
async function findPiecePoint(page, pieceId) {
  const drawnFrame = 'iframe[title="Scene page"]:not(.loading)';
  await page.frameLocator(drawnFrame).locator(`[data-piece="${pieceId}"]`).first().waitFor({state: "attached", timeout: VIEW_READY_LIMIT_MS});
  const frame = page.locator(drawnFrame);
  const frameBox = await frame.boundingBox();
  const inner = await frame.evaluate((element, wanted) => {
    const box = element.contentDocument.querySelector(`[data-piece="${wanted}"]`).getBoundingClientRect();
    return {width: element.contentWindow.innerWidth, x: box.x + box.width / 2, y: box.y + box.height / 2};
  }, pieceId);
  const scale = frameBox.width / inner.width;
  return {x: frameBox.x + inner.x * scale, y: frameBox.y + inner.y * scale, frameBox};
}

// Give me what each add button shows, and where it stands on the screen.
async function readAddButtons(page, groupSelector) {
  return page.evaluate((selector) => [...document.querySelectorAll(selector)].map((button) => {
    const box = button.getBoundingClientRect();
    return {text: button.innerText.trim(), left: box.left, right: box.right, top: box.top, width: box.width, height: box.height};
  }), `${groupSelector} button`);
}

describe("the strip under a phone's chalkboard", () => {
  test("every add button is on the screen in two rows, with no sideways swipe defect", async () => {
    // Defect: the add buttons were one row 1,273 px wide on a 390 px phone: Arrow, Line and Pen stood about 1,000 px to
    // the right and could not be seen without a swipe. Fix: the buttons wrap into two rows that fit the screen width.
    const context = await browser.newContext(devices["iPhone 13"]);
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await openBoard(page, "Strip buttons", true);
      const width = page.viewportSize().width;
      const buttonList = await readAddButtons(page, ".phone-strip [aria-label='Add to the board']");
      assert.deepEqual(buttonList.map((button) => button.text), ADD_WORD_LIST, "each button is an icon and one short word");
      for (const button of buttonList) {
        assert.ok(button.left >= 0 && button.right <= width, `"${button.text}" stands from ${Math.round(button.left)} to ${Math.round(button.right)} px of a ${width} px screen`);
        assert.ok(button.width >= FINGER_PX && button.height >= FINGER_PX, `"${button.text}" is a finger's size: ${Math.round(button.width)} x ${Math.round(button.height)} px`);
      }
      const rowCount = new Set(buttonList.map((button) => Math.round(button.top))).size;
      assert.equal(rowCount, 2, "the buttons stand in two rows");
      assert.equal(await page.locator(".phone-strip").evaluate((strip) => strip.scrollWidth <= strip.clientWidth), true, "the strip does not scroll sideways");
      await expectNoSidewaysOverflow(page, "the phone's strip");
      await page.screenshot({path: path.join(SHOT_DIR, "test-strip.png")});
    } finally {
      await context.close();
    }
  });

  test("with a formula picked its words box is above the tab bar and the line under the board is one line defect", async () => {
    // Defect: with a formula picked, the box that writes it stood half under the bottom tab bar (its maths keys wholly),
    // and the line under the board took two or three lines. Fix: the picked thing's box comes first under the stepper, and
    // the line on a phone is one short line.
    const context = await browser.newContext(devices["iPhone 13"]);
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await openBoard(page, "Strip formula", true);
      await page.getByRole("group", {name: "Add to the board", exact: true}).getByRole("button", {name: "Add formula", exact: true}).tap();
      const wordsBox = page.getByRole("textbox", {name: "Write the picked thing", exact: true});
      await wordsBox.waitFor({timeout: SEEN_LIMIT_MS});
      // the box takes the cursor and the browser scrolls it into view; the person sees the view as it stands at its top
      await page.locator(".live-view").evaluate((view) => { view.scrollTop = 0; });
      const tabs = await page.getByRole("tablist", {name: "Panels"}).boundingBox();
      const box = await wordsBox.boundingBox();
      await page.screenshot({path: path.join(SHOT_DIR, "test-formula-picked.png")});
      const stack = await page.evaluate(() => [".frame-box", ".stage-line", ".stage-pick-buttons", ".stage-text-box", ".formula-keys", ".board-add-buttons"].map((selector) => {
        const found = document.querySelector(selector);
        const rect = found ? found.getBoundingClientRect() : null;
        return `${selector} ${rect ? `${Math.round(rect.top)}-${Math.round(rect.bottom)}` : "none"}`;
      }).join(", "));
      console.log(`formula picked, from the top: ${stack}`);
      assert.ok(box.y + box.height <= tabs.y, `the words box ends at ${Math.round(box.y + box.height)} px, the tab bar starts at ${Math.round(tabs.y)} px`);
      const line = await page.getByTestId("stage-line").boundingBox();
      assert.ok(line.height < 36, `the line under the board is one line: ${Math.round(line.height)} px tall`);
      const keys = await page.getByRole("group", {name: "Maths keys of the picked formula"}).boundingBox();
      assert.ok(keys.y < tabs.y, `the maths keys start at ${Math.round(keys.y)} px, above the tab bar at ${Math.round(tabs.y)} px`);
      await page.screenshot({path: path.join(SHOT_DIR, "test-formula-picked.png")});
    } finally {
      await context.close();
    }
  });

  test("a finger's drag on a word that is not picked picks it and moves it defect", async () => {
    // Defect: on a phone a drag with a finger that started on a word, formula, sentence or diagram that was not picked did
    // nothing: no pick, no move, no message. Fix: a touch drag of more than 8 px picks it and moves it in the same gesture,
    // as a mouse drag does; a short tap still picks.
    const context = await browser.newContext(devices["iPhone 13"]);
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await openBoard(page, "Strip finger drag", true);
      assert.equal(await page.getByTestId("pick-box").count(), 0, "nothing is picked before the drag");
      const start = await findPiecePoint(page, "cell:du");
      const dy = start.y < start.frameBox.y + start.frameBox.height / 2 ? DRAG_PX : -DRAG_PX;
      const session = await context.newCDPSession(page);
      const touch = (type, point) => session.send("Input.dispatchTouchEvent", {type, touchPoints: type === "touchEnd" ? [] : [point]});
      const saving = waitForSavedBoard(page, (scene) => scene && Array.isArray(scene.data.cells.find((cell) => cell.id === "du").at));
      await touch("touchStart", {x: start.x, y: start.y});
      for (let step = 1; step <= 8; step += 1) {
        await touch("touchMove", {x: start.x, y: start.y + dy * step / 8});
      }
      await touch("touchEnd", {});
      const saved = await saving;
      const place = saved.data.cells.find((cell) => cell.id === "du").at;
      assert.ok(place.length === 2 && place.every((value) => value >= 0 && value <= 1), `the word has a new place: ${JSON.stringify(place)}`);
      await page.getByTestId("pick-box").waitFor({timeout: SEEN_LIMIT_MS});
      assert.match(await page.getByTestId("stage-line").innerText(), /^Word: du picked/, "the dragged word is the picked one");

      // a short tap on another word still picks it
      const other = await findPiecePoint(page, "cell:wir");
      // the picked word's many settings under the board leave the board itself half the screen
      const board = await page.locator(".live-view > .frame-box").boundingBox();
      assert.ok(board.height >= page.viewportSize().height * 0.45, `the board keeps its height beside a picked word's settings: ${Math.round(board.height)} px`);
      // the test browser sends no click for the first tap after a drag made through its touch events (a bare page with one
      // button does the same), so that tap is spent first
      await page.touchscreen.tap(other.x, other.y);
      await page.waitForTimeout(600);     // past the double tap's time, which the board reads as one tap
      await page.touchscreen.tap(other.x, other.y);
      await page.getByTestId("stage-line").filter({hasText: /^Word: wir picked/}).waitFor({timeout: SEEN_LIMIT_MS});
    } finally {
      await context.close();
    }
  });
});

describe("the smallest phone, 320 x 640", () => {
  test("the bar above the picture is one row, and a help line of two lines is read whole above the buttons defect", async () => {
    // Defect: the light and dark button stood on a row of its own under the bar, and the second line of a long help line ("Pull it to another
    // day, its right end to make it longer.") ran under the picked bar's buttons and was cut.
    // Fix: the project's name gives up a little room, and the row of the help line is as high as its words.
    const context = await browser.newContext({viewport: {width: 320, height: 640}, isMobile: true, hasTouch: true});
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await page.goto(serverUrl);
      await page.getByLabel("User name").fill("admin");
      await page.getByLabel("Password").fill("admin");
      await page.getByRole("button", {name: "Log in"}).click();
      await page.getByRole("button", {name: "Create project"}).waitFor();
      const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
      const {folder} = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Smallest phone", kind: "short"}})).json();
      const project = await (await page.request.get(`${serverUrl}/api/projects/${folder}`)).json();
      project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((tool) => tool.name === "gantt"), "scene-1", "Plan")];
      assert.equal((await page.request.put(`${serverUrl}/api/projects/${folder}`, {data: project})).status(), 200);
      await page.goto(`${serverUrl}/#/project/${folder}`);
      await page.reload();
      await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).tap();
      await page.waitForFunction(() => document.querySelector("[data-testid=frame]")?.dataset.pageState === "drawn", undefined, {timeout: VIEW_READY_LIMIT_MS});

      const topList = await page.locator(".top-bar button:visible").evaluateAll((list) => list.map((button) => Math.round(button.getBoundingClientRect().top)));
      assert.ok(Math.max(...topList) - Math.min(...topList) < FINGER_PX / 2, `every button of the bar stands in one row: their tops are ${topList}`);

      await page.frameLocator('iframe[title="Scene page"]:not(.loading)').locator("[data-field='tasks.0']").first().tap();
      const line = page.getByTestId("stage-line").filter({hasText: "Pull it to another day, its right end to make it longer."});
      await line.waitFor({timeout: SEEN_LIMIT_MS});
      const [heights, lineBox, stripBox] = [await line.evaluate((element) => [element.clientHeight, element.scrollHeight]), await line.boundingBox(),
                                            await page.locator(".phone-strip").boundingBox()];
      assert.ok(heights[0] >= heights[1], `the words need ${heights[1]} px and the line has ${heights[0]}`);
      assert.ok(stripBox.y >= lineBox.y + lineBox.height - 1, "the buttons start under the line");
      await page.screenshot({path: path.join(SHOT_DIR, "smallest-phone.png")});
      await expectNoSidewaysOverflow(page, "320 px");
    } finally {
      await context.close();
    }
  });
});

describe("the add buttons of a desktop", () => {
  test("at 1440 x 900 they keep their full words in the column beside the board", async () => {
    const context = await browser.newContext({viewport: {width: 1440, height: 900}});
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await openBoard(page, "Strip desktop", false);
      assert.equal(await page.locator(".live-view").getAttribute("data-side-tools"), "true");
      const buttonList = await readAddButtons(page, ".board-add-row");
      assert.deepEqual(buttonList.map((button) => button.text),
                       ["Word", "Formula", "Sentence", "Ready-made diagram", "Drawn diagram", "Arrow", "Line", "Pen"]);
      const board = await page.locator(".frame").boundingBox();
      for (const button of buttonList) {
        assert.ok(button.right <= board.x, `"${button.text}" ends at ${Math.round(button.right)} px, left of the board at ${Math.round(board.x)}`);
      }
      await expectNoSidewaysOverflow(page, "1440 px");
    } finally {
      await context.close();
    }
  });
});
