// Animating the chalkboard (when each thing appears): a chip moves a word into another animation and is one Undo step,
// the writing order is numbered, the action menu reads in everyday words, and a new arrow is drawn after its two ends.
// Run: node --test --test-timeout=900000 studio/tests/chalkboard_animating.e2e.test.mjs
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
const SIZE_LIST = [["phone", devices["iPhone 13"]], ["desktop", {viewport: {width: 1440, height: 900}}]];
const BOARD_SCENE_INDEX = 1;            // the opening card is scene 1; "Add chalkboard" adds the board as scene 2
const SAVE_LIMIT_MS = 60000;            // a save waits behind the server's board rebuilds
const SHOT_DIR = path.join(REPO_ROOT, "temp", "chalkboard-animating");

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-chalk-animate-e2e-"));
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
  rmSync(projectsDir, {recursive: true, force: true, maxRetries: 10, retryDelay: 200});      // the ending server may still write its last file
});

// Log in, make a project, add a chalkboard scene, and wait until the live view has drawn it.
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
  await showView(page, isPhone);
}

// On a phone the live view and the details are two tabs: show the live view and wait until it has drawn the scene.
async function showView(page, isPhone) {
  if (isPhone) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).click();
  }
  await page.getByText("Building the view…").waitFor({state: "hidden", timeout: VIEW_READY_LIMIT_MS});
  await page.locator('iframe[title="Scene page"]:not(.loading)').waitFor();
}

async function showDetails(page, isPhone) {
  if (isPhone) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
  }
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

// The card of one action in "Actions on each animation", found by its action menu.
function findEvent(page, animationNumber, actionNumber) {
  return page.locator(".event").filter({has: page.getByLabel(`Action ${actionNumber} of animation ${animationNumber}`, {exact: true})});
}

const writesOf = (scene, index) => (scene.animations[index].events || []).filter((event) => event.action === "write").flatMap((event) => event.targets);

for (const [kindName, options] of SIZE_LIST) {
  describe(`when each thing appears (${kindName})`, () => {
    test("a word's chip in animation 2 moves it there, numbered, and one Undo takes back only that chip defect", async () => {
      // Defect: a chip pressed in animation 2 left the word written by animation 1 too (the board writes it once, so nothing
      // moved), the emptied action of animation 1 stayed with a red line, and one Undo also took back the actions added
      // before it, since a chip, "+ Action" and the action menu were no Undo steps. The menu read "write", "mark", "go".
      // Fix: the chip moves the word and removes the emptied action; each change of an action is its own Undo step; the
      // chips of a write are numbered in the writing order; the menu reads "Writes", "Rings", "Moves the camera to".
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Animate ${kindName}`, isPhone);
        await showDetails(page, isPhone);
        const menu = page.getByLabel("Action 1 of animation 2", {exact: true});
        await menu.waitFor();
        let saved = waitForSavedBoard(page, (scene) => scene && (scene.animations[2].events || []).length === 2);
        await page.getByRole("button", {name: "Add action to animation 3"}).click();
        const added = await saved;
        assert.deepEqual(writesOf(added, 1), ["sum"], "before the chip, animation 2 writes only the sentence");
        saved =waitForSavedBoard(page, (scene) => scene && writesOf(scene, 1).includes("wir"));
        await findEvent(page, 2, 1).getByRole("button", {name: "Word: wir", exact: true}).click();
        const moved = await saved;
        assert.deepEqual(writesOf(moved, 0), [], "animation 1 no longer writes the word");
        assert.equal((moved.animations[0].events || []).some((event) => event.action === "write"), false, "its emptied write is gone");
        assert.deepEqual(writesOf(moved, 1), ["sum", "wir"]);
        await findEvent(page, 2, 1).getByRole("button", {name: "2 Word: wir", exact: true}).waitFor();
        await page.screenshot({path: path.join(SHOT_DIR, `moved-${kindName}.png`), fullPage: !isPhone});

        saved = waitForSavedBoard(page, (scene) => scene && writesOf(scene, 0).includes("wir"));
        await page.getByRole("button", {name: "Undo the last change"}).click();
        const undone = await saved;
        assert.deepEqual(writesOf(undone, 1), ["sum"], "the chip is taken back");
        assert.equal((undone.animations[2].events || []).length, 2, "the action added before it stays");
        const optionList = await menu.locator("option").allTextContents();
        assert.ok(optionList.includes("Writes") && optionList.includes("Rings"), `the action menu reads ${optionList.join(", ")}`);
      } finally {
        await context.close();
      }
    });

    test("the when-it-appears list moves the only word of animation 1 later, and the board still draws defect", async () => {
      // Defect: the order things appear in was spread over every animation's chips, and moving the one word of animation
      // 1 into animation 2 greyed the stage with "animation 1 shows nothing", though the board shows its title there.
      // Fix: a "When it appears" list with Earlier and Later for each thing; a chalkboard whose first animation shows its
      // title or a thing no action writes is drawn.
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Appear ${kindName}`, isPhone);
        await showDetails(page, isPhone);
        const firstAnimation = page.getByRole("group", {name: "Brought in by animation 1"});
        await firstAnimation.waitFor();
        const saved = waitForSavedBoard(page, (scene) => scene && writesOf(scene, 1)[0] === "wir");
        await firstAnimation.getByRole("button", {name: "Later: Word: wir", exact: true}).click();
        const moved = await saved;
        assert.deepEqual(writesOf(moved, 0), [], "animation 1 writes nothing now");
        assert.deepEqual(writesOf(moved, 1), ["wir", "sum"], "wir is written first in animation 2");
        await page.getByRole("group", {name: "Brought in by animation 2"}).getByText("1. Word: wir").waitFor();
        await showView(page, isPhone);
        assert.equal(await page.getByTestId("frame").getAttribute("class"), "frame", "the stage draws the board, not greyed");
        await page.screenshot({path: path.join(SHOT_DIR, `appear-${kindName}.png`), fullPage: !isPhone});
      } finally {
        await context.close();
      }
    });

    test("an arrow added under the board is drawn by an animation, not there from the first frame defect", async () => {
      // Defect: a new arrow got no action, so it stood on the board from the first frame, joined to things written later.
      // Fix: the animation that writes the later of its two ends draws it with an arrow action.
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Arrow ${kindName}`, isPhone);
        const saved = waitForSavedBoard(page, (scene) => scene && (scene.data.arrows || []).length === 3);
        await page.getByRole("button", {name: "Draw an arrow", exact: true}).click();
        await page.keyboard.press("Enter");          // the Arrow tool's Enter adds one from the picked word
        const scene = await saved;
        const arrow = scene.data.arrows[2];
        const arrowId = `${arrow.from}->${arrow.to}`;
        const drawingList = scene.animations.filter((animation) => (animation.events || []).some(
          (event) => event.action === "arrow" && event.targets.includes(arrowId)));
        assert.equal(drawingList.length, 1, `one animation draws the new arrow ${arrowId}`);
      } finally {
        await context.close();
      }
    });
  });
}
