// A picked word is written on the board itself: a second tap or click on the picked word opens a box laid over it, the
// typing changes the word as one Undo step, Enter keeps it and Escape puts the old words back (round 21's B11). Nothing
// here calls a model.
// Run: node --test --test-timeout=900000 studio/tests/board_typing.e2e.test.mjs
// MVS_PAGE_DIR serves another build of the page (an old one, to see the test fail there); MVS_KEEP_BUILT_PAGE=1 skips the build.
import {after, before, describe, test} from "node:test";
import "./no_local_settings.mjs";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const STEP_LIMIT_MS = 30000;            // one step of the page: a button drawn, a project opened
const BOARD_DRAWN_LIMIT_MS = 60000;     // the live view's drawing of the board after a change
const SAVE_LIMIT_MS = 60000;            // a change saved to the server
const DRAWN_FRAME = 'iframe[title="Scene page"]:not(.loading)';

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-board-typing-e2e-"));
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
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  rmSync(projectsDir, {recursive: true, force: true});
});

// Log in, start a project on an empty chalkboard, and give me the page once its board is drawn.
async function openEmptyBoard(options, name, isPhone) {
  const context = await browser.newContext(options);
  const page = await context.newPage();
  page.setDefaultTimeout(STEP_LIMIT_MS);
  page.on("pageerror", (error) => { throw error; });
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill(name);
  const start = page.getByRole("button", {name: "Start with a chalkboard"});
  await (isPhone ? start.tap() : start.click());
  await page.getByTestId("frame").waitFor({timeout: BOARD_DRAWN_LIMIT_MS});
  await page.locator(".frame-note").getByText("The board is empty", {exact: false}).waitFor({timeout: BOARD_DRAWN_LIMIT_MS});
  return {context, page};
}

// Give me the first cell of the next saved board scene `isWanted(cell)` accepts, as the page sent it to the server.
async function waitForSavedWord(page, isWanted) {
  const response = await page.waitForResponse((answer) => {
    if (answer.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)) {
      return false;
    }
    const project = JSON.parse(answer.request().postData() || "{}");
    return (project.scenes || []).some((scene) => scene.template === "chalkboard" && (scene.data.cells || []).some(isWanted));
  }, {timeout: SAVE_LIMIT_MS});
  const project = JSON.parse(response.request().postData());
  return project.scenes.find((scene) => scene.template === "chalkboard").data.cells.find(isWanted);
}

// Add a word under or beside the board, write `text` where the page put the cursor, and wait until the board draws it.
async function addWord(page, text, isPhone) {
  const add = page.getByRole("group", {name: "Add to the board"}).getByRole("button", {name: "Add word", exact: true});
  await (isPhone ? add.tap() : add.click());
  const saving = waitForSavedWord(page, (cell) => cell.text === text);
  await page.keyboard.type(text);
  const word = await saving;
  await page.frameLocator(DRAWN_FRAME).locator(`[data-piece="cell:${word.id}"]`).first().waitFor({timeout: BOARD_DRAWN_LIMIT_MS});
  await page.getByTestId("pick-box").waitFor();
  return word.id;
}

// Tap or click the middle of the box round the picked thing.
async function pressPickBox(page, isPhone) {
  const box = await page.getByTestId("pick-box").boundingBox();
  const middle = {x: box.x + box.width / 2, y: box.y + box.height / 2};
  await (isPhone ? page.touchscreen.tap(middle.x, middle.y) : page.mouse.click(middle.x, middle.y));
}

for (const [label, options, isPhone] of [["1440 px with a mouse", {viewport: {width: 1440, height: 900}}, false],
                                         ["an iPhone 13 with a finger", devices["iPhone 13"], true]]) {
  describe(`typing on the board, ${label}`, () => {
    test("a second press on the picked word opens a box over it that writes the word (defect)", async () => {
      // Defect (round 21's B11): to change "Hallo" a person had to find its card in the long form or the strip under the
      // board; a second press on the picked word only picked it again. Fix: the second press lays a box over the word.
      const {context, page} = await openEmptyBoard(options, `Typing ${isPhone ? "phone" : "desktop"}`, isPhone);
      try {
        const id = await addWord(page, "Hallo", isPhone);
        await pressPickBox(page, isPhone);
        const typing = page.getByTestId("board-text-box");
        await typing.waitFor();
        assert.equal(await typing.inputValue(), "Hallo");
        const [typingBox, pickBox] = await Promise.all([typing.boundingBox(), page.getByTestId("pick-box").boundingBox()]);
        const typingMiddle = typingBox.y + typingBox.height / 2;
        assert.ok(typingMiddle >= pickBox.y && typingMiddle <= pickBox.y + pickBox.height,
                  `the box's middle at ${Math.round(typingMiddle)} px lies on the word, ${Math.round(pickBox.y)} to ${Math.round(pickBox.y + pickBox.height)}`);
        // 40 screen px, give or take the scaling's rounding
        assert.ok(typingBox.height >= 39.5, `the box is ${Math.round(typingBox.height)} px tall, a finger's target`);
        let saving = waitForSavedWord(page, (cell) => cell.id === id && cell.text === "Haus");
        await typing.fill("Haus");
        await page.keyboard.press("Enter");
        await saving;
        await typing.waitFor({state: "detached"});
        // the whole typing is one Undo step, which brings "Hallo" back
        saving = waitForSavedWord(page, (cell) => cell.id === id && cell.text === "Hallo");
        const undo = page.getByRole("button", {name: "Undo the last change"});
        await (isPhone ? undo.tap() : undo.click());
        await saving;
        // Escape puts the words back as they were before the box opened
        await page.getByTestId("pick-box").waitFor();
        await pressPickBox(page, isPhone);
        await typing.waitFor();
        await typing.fill("Baum");
        saving = waitForSavedWord(page, (cell) => cell.id === id && cell.text === "Hallo");
        await page.keyboard.press("Escape");
        await saving;
        await typing.waitFor({state: "detached"});
      } finally {
        await context.close();
      }
    });

    test("a word dragged onto another turns its box red and says so, and the drop still lands (defect)", async () => {
      // Defect (round 21's B16): a thing dragged onto another stood there with no sign. Fix: while it covers more than 30
      // percent of another, its box is red and the line under the board says so; letting go still places it.
      const {context, page} = await openEmptyBoard(options, `Cover ${isPhone ? "phone" : "desktop"}`, isPhone);
      try {
        const firstId = await addWord(page, "Hallo", isPhone);
        const secondId = await addWord(page, "Haus", isPhone);
        const frame = page.locator(DRAWN_FRAME);
        const frameBox = await frame.boundingBox();
        const target = await frame.evaluate((element, wanted) => {
          const box = element.contentDocument.querySelector(`[data-piece="${wanted}"]`).getBoundingClientRect();
          return {x: box.x + box.width / 2, y: box.y + box.height / 2, width: element.contentWindow.innerWidth};
        }, `cell:${firstId}`);
        const scale = frameBox.width / target.width;
        const to = [frameBox.x + target.x * scale, frameBox.y + target.y * scale];
        const pickBox = await page.getByTestId("pick-box").boundingBox();
        const from = [pickBox.x + pickBox.width / 2, pickBox.y + pickBox.height / 2];
        const saving = waitForSavedWord(page, (cell) => cell.id === secondId && Array.isArray(cell.at));
        const session = isPhone ? await context.newCDPSession(page) : null;
        const touch = (type, point) => session.send("Input.dispatchTouchEvent", {type, touchPoints: point ? [{x: point[0], y: point[1]}] : []});
        if (isPhone) {
          await touch("touchStart", from);
          for (let step = 1; step <= 4; step += 1) {
            await touch("touchMove", [from[0] + (to[0] - from[0]) * step / 4, from[1] + (to[1] - from[1]) * step / 4]);
          }
        } else {
          await page.mouse.move(...from);
          await page.mouse.down();
          await page.mouse.move(...to, {steps: 4});
        }
        await page.locator('[data-testid="pick-box"].covering').waitFor({timeout: 5000});
        await page.getByText(/lies over another thing/).waitFor({timeout: 5000});
        await (isPhone ? touch("touchEnd", null) : page.mouse.up());
        await saving;
        await page.locator('[data-testid="pick-box"].covering').waitFor({state: "detached"});
      } finally {
        await context.close();
      }
    });
  });
}
