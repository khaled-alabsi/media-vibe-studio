// The chalkboard on a phone with a finger: the picked thing's chalk, when it appears and its ring are set under the board
// with the board in sight, the animations are stepped there, the pick comes back after the Details tab, and the Undo
// notice says what it undid without covering the buttons under the board.
// Run: node --test --test-timeout=900000 studio/tests/chalkboard_phone.e2e.test.mjs
// MVS_PAGE_DIR serves another build of the page (an old one, to see the test fail there); MVS_KEEP_BUILT_PAGE=1 skips the build.
import {after, before, describe, test} from "node:test";
import "./no_local_settings.mjs";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const VIEW_READY_LIMIT_MS = 90000;      // d2v builds a scene's timeline, then the chalkboard page draws it
const BOARD_SCENE_INDEX = 1;            // the opening card is scene 1; "Add chalkboard" adds the board as scene 2
const SAVE_LIMIT_MS = 60000;            // a save waits behind the server's board rebuilds
const SEEN_LIMIT_MS = 10000;
const SHOT_DIR = path.join(REPO_ROOT, "temp", "chalkboard-phone");

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-chalk-phone-e2e-"));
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

// Log in, make a project, add a chalkboard scene (the tool's example: ich, du, wir in three animations), and wait until
// the live view drew it.
async function openBoard(page, name) {
  page.on("pageerror", (error) => console.log(`page error: ${error.message}`));   // a crash shows in the log, not as a missing box
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: /^Short/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  await page.getByRole("button", {name: "Add a part or a scene"}).click();
  const saving = waitForSavedBoard(page, (scene) => Boolean(scene));
  await page.getByRole("button", {name: "Add chalkboard"}).click();
  await saving;
  await showTab(page, "View");
  await page.getByText("Building the view…").waitFor({state: "hidden", timeout: VIEW_READY_LIMIT_MS});
}

async function showTab(page, name) {
  await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name}).click();
}

// Give me the next saved project whose board scene `isWanted(scene)` accepts, as the page sent it to the server.
async function waitForSavedBoard(page, isWanted) {
  const response = await page.waitForResponse((answer) => {
    if (answer.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)) {
      return false;
    }
    const project = JSON.parse(answer.request().postData() || "{}");
    return isWanted((project.scenes || [])[BOARD_SCENE_INDEX], project);
  }, {timeout: SAVE_LIMIT_MS});
  return JSON.parse(response.request().postData()).scenes[BOARD_SCENE_INDEX];
}

// Tap the word `id` where the board drew it, and wait for the box round the pick.
async function pickWord(page, id) {
  const drawnFrame = 'iframe[title="Scene page"]:not(.loading)';
  await page.frameLocator(drawnFrame).locator(`[data-piece="cell:${id}"]`).first().waitFor({state: "attached", timeout: VIEW_READY_LIMIT_MS});
  const frame = page.locator(drawnFrame);
  const frameBox = await frame.boundingBox();
  const inner = await frame.evaluate((element, wanted) => {
    const box = element.contentDocument.querySelector(`[data-piece="cell:${wanted}"]`).getBoundingClientRect();
    return {width: element.contentWindow.innerWidth, x: box.x + box.width / 2, y: box.y + box.height / 2};
  }, id);
  const scale = frameBox.width / inner.width;
  await page.touchscreen.tap(frameBox.x + inner.x * scale, frameBox.y + inner.y * scale);
  await page.getByTestId("pick-box").waitFor({timeout: SEEN_LIMIT_MS}).catch(async (error) => {
    await page.screenshot({path: path.join(SHOT_DIR, `no-pick-${id}.png`)});    // what the screen showed when the pick never came
    console.log(`no pick: the frame stood at ${JSON.stringify(frameBox)}, the word at ${JSON.stringify(inner)} inside it`);
    throw error;
  });
}

describe("the chalkboard on a phone", () => {
  test("a picked word's chalk, when it appears and its ring are set under the board, with the board in sight defect", async () => {
    // Defect: on a phone a word's colour and the animation that writes it were only in the Details tab, so each change
    // hid the board, and the animations could only be stepped on the timeline far below it. Fix: under the board, the
    // picked thing's chalk swatches, "Written in" choices and ring button, and a stepper of the animations.
    const context = await browser.newContext(devices["iPhone 13"]);
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await openBoard(page, "Phone sheet");
      await pickWord(page, "ich");
      const sheet = page.getByRole("group", {name: "Settings of Word: ich"});
      await sheet.waitFor({timeout: SEEN_LIMIT_MS});
      const rowNames = await page.locator(".phone-strip > .stage-pick-buttons button, .phone-strip > .board-add-buttons button").evaluateAll((list) => list.map((each) => each.getAttribute("aria-label") || each.textContent));
      assert.ok(rowNames.indexOf("Open its card") < rowNames.indexOf("Add word"), `while a word is picked, its buttons come first: ${rowNames}`);
      // round 10 defect: the add buttons shrank to 15 px, each a cut-off plus sign
      const addWidths = await page.locator(".phone-strip .board-add-buttons button").evaluateAll((list) => list.map((each) => Math.round(each.getBoundingClientRect().width)));
      assert.ok(addWidths.length > 0 && addWidths.every((width) => width >= 40), `every add button is a finger wide: ${addWidths}`);

      let saving = waitForSavedBoard(page, (scene) => scene && scene.data.cells.find((cell) => cell.id === "ich").colour === "pink");
      await sheet.getByRole("radiogroup", {name: "Chalk of Word: ich"}).getByRole("radio", {name: "pink"}).tap();
      await saving;

      saving = waitForSavedBoard(page, (scene) => scene && (scene.animations[1].events || []).some((event) => event.action === "write"
        && event.targets.includes("ich")));
      await sheet.getByRole("group", {name: "When Word: ich appears"}).getByRole("button", {name: "Animation 2", exact: true}).tap();
      await saving;

      await page.getByRole("button", {name: "Next animation"}).tap();
      await page.getByText("Animation 2 of 3", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
      saving = waitForSavedBoard(page, (scene) => scene && (scene.animations[1].events || []).some((event) => event.action === "mark"
        && event.targets.includes("ich")));
      await sheet.getByRole("button", {name: "Ring it in animation 2"}).tap();
      await saving;

      const frameBox = await page.locator('iframe[title="Scene page"]').first().boundingBox();
      const height = page.viewportSize().height;
      assert.ok(frameBox.y >= 0 && frameBox.y < height / 2, `the board stays in sight: its top at ${Math.round(frameBox.y)} px of ${height}`);
      const rowBox = await page.locator(".stage-pick-buttons").boundingBox();
      assert.ok(rowBox.height < 60, `the row under the board is one line: ${Math.round(rowBox.height)} px tall`);
      await page.screenshot({path: path.join(SHOT_DIR, "sheet.png")});

      await page.getByRole("button", {name: "Undo the last change"}).tap();
      const notice = page.locator(".undo-notice");
      await notice.getByText(/^Undone: Ring added in animation \d+\.$/).waitFor({timeout: SEEN_LIMIT_MS});
      const noticeBox = await notice.boundingBox();
      const stripBox = await page.locator(".stage-pick-buttons").boundingBox();
      assert.ok(noticeBox.y + noticeBox.height <= stripBox.y || noticeBox.y >= stripBox.y + stripBox.height,
                "the notice does not cover the row under the board");
      await page.screenshot({path: path.join(SHOT_DIR, "undone.png")});
    } finally {
      await context.close();
    }
  });

  test("a formula added under the board is drawn at once and written with maths keys, with the board in sight defect", async () => {
    // Defect: a new formula was a dashed empty box until the stage was moved to the animation that writes it, and its
    // maths pieces were only in the Details tab, as raw LaTeX. Fix: the stage moves to that animation, and a row of maths
    // keys under the board puts a fraction in, its first letter selected so the next typing replaces it.
    const context = await browser.newContext(devices["iPhone 13"]);
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await openBoard(page, "Phone formula");
      const animationBefore = await page.locator(".animation-stepper-count").textContent();
      let saving = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => typeof cell.math === "string"));
      await page.getByRole("group", {name: "Add to the board", exact: true}).getByRole("button", {name: "Add formula", exact: true}).tap();
      const added = await saving;
      const formulaId = added.data.cells.find((cell) => typeof cell.math === "string").id;
      const writing = added.animations.findIndex((animation) => (animation.events || []).some((event) => event.action === "write" && event.targets.includes(formulaId)));
      if (writing >= 0) {
        await page.getByText(`Animation ${writing + 1} of ${added.animations.length}`, {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
      }
      console.log(`stage before the add: ${animationBefore}; the formula is written by animation ${writing + 1}`);
      const keys = page.getByRole("group", {name: "Maths keys of the picked formula"});
      await keys.waitFor({timeout: SEEN_LIMIT_MS});
      saving = waitForSavedBoard(page, (scene) => scene && scene.data.cells.find((cell) => cell.id === formulaId).math === "\\frac{3}{b}");
      await keys.getByRole("button", {name: "Add Fraction to the picked formula", exact: true}).tap();
      await page.keyboard.type("3");
      await saving;
      const frameBox = await page.locator('iframe[title="Scene page"]').first().boundingBox();
      assert.ok(frameBox.y >= 0 && frameBox.y < page.viewportSize().height / 2, "the board stays in sight while the formula is written");
      await page.screenshot({path: path.join(SHOT_DIR, "formula-keys.png")});
    } finally {
      await context.close();
    }
  });

  test("a word picked before the Details tab is still picked and boxed back on the View tab defect", async () => {
    // Defect: after a change in the Details tab, back on View the word was still named as picked but had no box and no
    // arrow handle, so it could not be dragged. Fix: the box is measured again when the view shows.
    const context = await browser.newContext(devices["iPhone 13"]);
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await openBoard(page, "Phone back");
      await pickWord(page, "ich");
      await page.getByRole("button", {name: "Open its card", exact: true}).tap();
      const swatches = page.locator('[data-board-item="cell:ich"]').getByRole("radiogroup", {name: "Word 1 chalk", exact: true});
      const saving = waitForSavedBoard(page, (scene) => scene && scene.data.cells.find((cell) => cell.id === "ich").colour === "pink");
      await swatches.getByRole("radio", {name: "pink", exact: true}).tap();
      await saving;
      await showTab(page, "View");
      await page.getByTestId("pick-box").waitFor({timeout: VIEW_READY_LIMIT_MS});
      const box = await page.getByTestId("pick-box").boundingBox();
      assert.ok(box && box.width > 0, "the picked word has its box again");
    } finally {
      await context.close();
    }
  });
});
