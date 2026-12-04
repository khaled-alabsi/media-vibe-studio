// A desktop's tall chalkboard uses the dark room beside it: the "Add to the board" buttons stand in a column on the board's
// left and the line about the picked thing on its right, so the board grows into the height they took under it. A phone
// keeps its row under the board. Nothing here calls a model.
// Run: node --test --test-timeout=900000 studio/tests/board_room.e2e.test.mjs
// MVS_PAGE_DIR serves another build of the page (an old one, to see the test fail there); MVS_KEEP_BUILT_PAGE=1 skips the build.
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const STEP_LIMIT_MS = 30000;            // one step of the page: a button drawn, a project opened
const BOARD_DRAWN_LIMIT_MS = 60000;     // the live view's first drawing of the board
const OLD_DESKTOP_BOARD_PX = 484;       // the tall board's height at 1440 x 900 with the add row under it

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-board-room-e2e-"));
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

describe("the room beside a desktop's tall board", () => {
  test("at 1440 x 900 the add buttons stand left of the board and the line right of it, and the board grows (defect)", async () => {
    // Defect: the add row, the line and the rows under the board took 253 px under a tall board, which stood 272 x 484 px
    // in an 810 px wide stage with 263 px of empty dark stage on each side. Fix: the add buttons go in a column on the
    // board's left and the line on its right, so the board takes their height.
    const {context, page} = await openEmptyBoard({viewport: {width: 1440, height: 900}}, "Room desktop", false);
    try {
      const board = await page.locator(".frame").boundingBox();
      const addGroup = await page.locator(".live-view").getByRole("group", {name: "Add to the board"}).boundingBox();
      const line = await page.getByTestId("stage-line").boundingBox();
      assert.ok(board.height > OLD_DESKTOP_BOARD_PX + 40, `the board is ${Math.round(board.height)} px tall (it was ${OLD_DESKTOP_BOARD_PX})`);
      assert.ok(addGroup.x + addGroup.width <= board.x, `the add buttons end at ${Math.round(addGroup.x + addGroup.width)} px, left of the board at ${Math.round(board.x)}`);
      assert.ok(line.x >= board.x + board.width, `the line starts at ${Math.round(line.x)} px, right of the board's end at ${Math.round(board.x + board.width)}`);
      for (const button of await page.locator(".board-add-row button").all()) {
        const box = await button.boundingBox();
        const text = await button.innerText();
        assert.ok(box.x + box.width <= addGroup.x + addGroup.width + 1, `"${text}" stays inside the column`);
        assert.ok(await button.evaluate((element) => element.scrollWidth <= element.clientWidth + 1), `"${text}" is not cut off`);
      }
      await page.getByText("with the buttons on the left of the board", {exact: false}).waitFor();
      // round 21's B3: turning on the Line kept the board's place only when nothing under it was hidden
      await page.locator(".board-add-row").getByRole("button", {name: "Line"}).click();
      const boardWithLine = await page.locator(".frame").boundingBox();
      assert.deepEqual([boardWithLine.x, boardWithLine.y, boardWithLine.height].map(Math.round), [board.x, board.y, board.height].map(Math.round),
                       "the board keeps its place and size while the Line is on");
      await page.keyboard.press("Escape");
      await page.locator(".board-add-row").getByRole("button", {name: "Add word", exact: true}).click();
      await page.getByText("The board is empty", {exact: false}).waitFor({state: "detached", timeout: BOARD_DRAWN_LIMIT_MS});
      await expectNoSidewaysOverflow(page, "1440 px with the side column");
    } finally {
      await context.close();
    }
  });

  test("on a phone the add buttons stay in the row under the board", async () => {
    const {context, page} = await openEmptyBoard(devices["iPhone 13"], "Room phone", true);
    try {
      await page.locator(".phone-strip").getByRole("group", {name: "Add to the board"}).waitFor();
      // both boxes in one read of the page; the group itself has no box on a phone (its buttons stand in the strip's row)
      const [board, addGroup] = await page.evaluate(() => [".frame", ".phone-strip .board-add-buttons button"].map((selector) => {
        const box = document.querySelector(selector).getBoundingClientRect();
        return {y: box.top, height: box.height};
      }));
      assert.ok(addGroup.y >= board.y + board.height - 1, `the add buttons start at ${Math.round(addGroup.y)} px, under the board's end at ${Math.round(board.y + board.height)}`);
      assert.equal(await page.locator(".live-view").getAttribute("data-side-tools"), "false");
    } finally {
      await context.close();
    }
  });
});
