// The Picked card and the formula keys of the chalkboard form: a maths key is one Undo step named for its piece; "Point at it" on
// the Picked card (and on a phone's strip) makes the laser point at the picked thing in the animation the stage shows; the part
// of the Picked card that stays in sight while the form scrolls is one short line.
// Run: node --test --test-timeout=900000 studio/tests/picked_card.e2e.test.mjs
// MVS_PAGE_DIR serves another build of the page (an old one, to see the test fail there); MVS_KEEP_BUILT_PAGE=1 skips the build.
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const VIEW_READY_LIMIT_MS = 90000;      // d2v builds a scene's timeline, then the chalkboard page draws it
const SAVE_LIMIT_MS = 90000;            // a change reaches the server, which answers one request at a time while d2v builds a preview
const SIZE_LIST = [["phone", devices["iPhone 13"]], ["desktop", {viewport: {width: 1440, height: 900}}]];
const BOARD_SCENE_INDEX = 1;            // the opening card is scene 1; "Add chalkboard" adds the board as scene 2
const MOST_STICKY_PX = 70;              // the part of the Picked card that stays in sight while the form scrolls

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-picked-card-e2e-"));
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

// Log in, make a project, add a chalkboard scene (with the example's words and animations), and wait until the live view has drawn it.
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
  const saving = page.waitForResponse((response) => response.request().method() === "PUT"
    && /\/api\/projects\/[^/]+$/.test(new URL(response.url()).pathname)
    && (JSON.parse(response.request().postData() || "{}").scenes || []).length > BOARD_SCENE_INDEX);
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

// Give me the next saved project's board scene that `isWanted(scene)` accepts, as the page sent it to the server.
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

async function press(button, isPhone) {
  await (isPhone ? button.tap() : button.click());
}

const hasPointAction = (scene, id) => (scene.animations || []).some((animation) => (animation.events || [])
  .some((event) => event.action === "point" && (event.targets || []).includes(id)));

// Pick a new word, open the form that holds the Picked card, and check the part that stays in sight is one short line; the
// screenshot of the form goes to temp/round-25-picked-look/ for a look in the light and the dark scheme.
async function checkShortPickedCard(kindName, options, colorScheme) {
  const isPhone = kindName === "phone";
  const context = await browser.newContext({...options, colorScheme});
  const page = await context.newPage();
  page.on("pageerror", (error) => { throw error; });
  try {
    await openBoard(page, `Short card ${kindName} ${colorScheme}`, isPhone);
    const saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => cell.id === "word"));
    await press(page.getByRole("button", {name: "Add word", exact: true}), isPhone);
    await saved;
    if (isPhone) {
      await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
    }
    const card = page.getByRole("region", {name: "Picked on the board", exact: true});
    await card.getByRole("button", {name: "Go to its card", exact: true}).waitFor({timeout: 10000});
    const measured = await page.evaluate(() => {
      const sticky = document.querySelector(".picked-card");
      const button = [...document.querySelectorAll("button")].find((each) => each.textContent.trim() === "Go to its card");
      return {position: getComputedStyle(sticky).position, height: sticky.getBoundingClientRect().height,
              hasWrittenIn: Boolean(sticky.querySelector("select")),
              buttonInsideSticky: Boolean(button.closest(".picked-card")),
              pageWidth: document.documentElement.scrollWidth, screenWidth: window.innerWidth};
    });
    if (!isPhone) {
      assert.equal(measured.position, "sticky", "the line stays in sight on a desktop");
    }
    assert.ok(measured.height <= MOST_STICKY_PX, `the line that stays in sight is ${Math.round(measured.height)} px tall (at most ${MOST_STICKY_PX})`);
    assert.equal(measured.hasWrittenIn, true, "the line holds the Written in choice");
    assert.equal(measured.buttonInsideSticky, false, "Go to its card is in the row that scrolls with the form");
    assert.ok(measured.pageWidth <= measured.screenWidth, "no sideways scroll");
    await expectNoSidewaysOverflow(page, `${kindName} with a picked word`);
    mkdirSync(path.join(REPO_ROOT, "temp", "round-25-picked-look"), {recursive: true});
    await page.locator(".picked-card").evaluate((element) => element.scrollIntoView({block: "start"}));
    await page.screenshot({path: path.join(REPO_ROOT, "temp", "round-25-picked-look", `picked-${kindName}-${colorScheme}.png`)});
  } finally {
    await context.close();
  }
}

for (const [kindName, options] of SIZE_LIST) {
  describe(`the Picked card and the formula keys (${kindName})`, () => {
    const isPhone = kindName === "phone";

    test("a maths key is one Undo step named for its piece, and Undo takes back only that piece (defect)", async () => {
      // Defect: after "Add formula" and a maths key such as (2x2), one Undo took back the new empty formula and the matrix text
      // stayed in the other formula: the key press was stored like typing, not as an Undo step.
      // Fix: a key press marks one Undo step named for the piece ("Matrix 2 x 2 added") before it changes the formula.
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Keys ${kindName}`, isPhone);
        const notice = page.locator(".undo-notice");
        let saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => typeof cell.math === "string"));
        await press(page.getByRole("button", {name: "Add formula", exact: true}), isPhone);
        const withFormula = await saved;
        const formulaCount = withFormula.data.cells.filter((cell) => typeof cell.math === "string").length;
        // the next save that has no matrix: Undo's, since the key's own save holds one
        saved = waitForSavedBoard(page, (scene) => scene && !scene.data.cells.some((cell) => /pmatrix/.test(cell.math || ""))
          && scene.data.cells.some((cell) => typeof cell.math === "string"));
        await press(page.getByRole("button", {name: /^Add Matrix 2 x 2 to /}), isPhone);
        await notice.getByText(/^Matrix 2 x 2 added\./).waitFor({timeout: 10000});
        await press(notice.getByRole("button", {name: "Undo", exact: true}), isPhone);
        await notice.getByText(/^Undone: Matrix 2 x 2 added\./).waitFor({timeout: 10000});
        const afterUndo = await saved;
        assert.equal(afterUndo.data.cells.filter((cell) => typeof cell.math === "string").length, formulaCount,
                     "Undo took back the matrix and kept the formula it was put in");
      } finally {
        await context.close();
      }
    });

    test("Point at it makes the laser point at the picked thing in the animation the stage shows, and Stop pointing takes it away (defect)", async () => {
      // Defect: the ring had a button on the Picked card, but the laser could be set only in a long list of actions under the form
      // (add an action, choose "Points at", tick the thing among the chips).
      // Fix: "Point at it in animation N" on the Picked card, and on a phone's strip, adds the thing to a `point` action of the
      // animation the stage shows as one Undo step ("Laser points at ..."); a second press takes it away.
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Laser ${kindName}`, isPhone);
        let saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => cell.id === "word"));
        await press(page.getByRole("button", {name: "Add word", exact: true}), isPhone);
        await saved;
        const notice = page.locator(".undo-notice");

        saved = waitForSavedBoard(page, (scene) => scene && hasPointAction(scene, "word"));
        await press(page.getByRole("button", {name: /^Point at it in animation \d+/}), isPhone);
        await notice.getByText(/^Laser points at /).waitFor({timeout: 10000});     // before the save: the notice fades while a slow server answers
        const pointing = await saved;
        const animation = pointing.animations.find((each) => (each.events || []).some((event) => event.action === "point"));
        assert.deepEqual(animation.events.find((event) => event.action === "point").targets, ["word"], "the laser names the picked word");

        saved = waitForSavedBoard(page, (scene) => scene && !hasPointAction(scene, "word"));
        await press(page.getByRole("button", {name: /^Stop pointing at it/}), isPhone);
        const stopped = await saved;
        assert.equal(stopped.animations.some((each) => (each.events || []).some((event) => event.action === "point")), false,
                     "no point action is left with no target");
      } finally {
        await context.close();
      }
    });

    test("the part of the Picked card that stays in sight is one short line, and its other buttons scroll with the form (defect)", async () => {
      // Defect: the Picked card stayed in sight at the top of the form and was about 230 px tall (name, row, "Written in" and
      // three lines of buttons), so a quarter of the panel hid the field being edited.
      // Fix: only one line (the name and "Written in") stays in sight, 70 px or less; the buttons stand in a row under it that
      // scrolls with the form.
      await checkShortPickedCard(kindName, options, "light");
      await checkShortPickedCard(kindName, options, "dark");
    });
  });
}
