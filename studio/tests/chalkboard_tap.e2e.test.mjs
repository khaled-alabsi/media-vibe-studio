// A tap on what the chalkboard drew in the live view picks that thing in the form, with a mouse on a desktop and with a
// finger on a phone: a tap on a word puts the cursor in that word's card, which is titled by what it holds.
// Run: node --test --test-timeout=900000 studio/tests/chalkboard_tap.e2e.test.mjs
// MVS_PAGE_DIR serves another build of the page (an old one, to see the test fail there); MVS_KEEP_BUILT_PAGE=1 skips the build.
import {after, before, describe, test} from "node:test";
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

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-chalk-tap-e2e-"));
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

// Give me the point of the page (CSS pixels) at the middle of the piece `pieceId` the board drew in the live view.
async function findPiecePoint(page, pieceId) {
  const frame = page.locator('iframe[title="Scene page"]');
  const frameBox = await frame.boundingBox();
  const inner = await frame.evaluate((element, wanted) => {
    const piece = element.contentDocument.querySelector(`[data-piece="${wanted}"]`);
    const box = piece ? piece.getBoundingClientRect() : null;
    return {width: element.contentWindow.innerWidth, box: box && {x: box.x + box.width / 2, y: box.y + box.height / 2}};
  }, pieceId);
  assert.ok(inner.box, `the board drew no piece named ${pieceId}`);
  const scale = frameBox.width / inner.width;
  return {x: frameBox.x + inner.box.x * scale, y: frameBox.y + inner.box.y * scale};
}

for (const [kindName, options] of SIZE_LIST) {
  describe(`a tap on the chalkboard (${kindName})`, () => {
    test("a tap on a word the board drew puts the cursor in that word's card, titled by the word", async () => {
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await page.goto(serverUrl);
        await page.getByLabel("User name").fill("admin");
        await page.getByLabel("Password").fill("admin");
        await page.getByRole("button", {name: "Log in"}).click();
        await page.getByLabel("Project name").fill(`Tap ${kindName}`);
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
        const saved = JSON.parse((await saving).request().postData());
        const word = saved.scenes[BOARD_SCENE_INDEX].data.cells.find((cell) => cell.text);
        if (isPhone) {
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).click();
        }
        await page.getByText("Building the view…").waitFor({state: "hidden", timeout: VIEW_READY_LIMIT_MS});
        await page.locator('iframe[title="Scene page"]:not(.loading)').waitFor();

        // 1. the tap, by mouse or by finger, on the word's middle
        const point = await findPiecePoint(page, `cell:${word.id}`);
        if (isPhone) {
          await page.touchscreen.tap(point.x, point.y);
        } else {
          await page.mouse.click(point.x, point.y);
        }

        // 2. the word's card holds the cursor, and its title is the word, not a cell number
        const card = page.locator(`[data-board-item="cell:${word.id}"]`);
        await card.locator(":focus").waitFor({timeout: 10000});
        assert.equal(await card.locator(".card-head strong").innerText(), `Word: ${word.text}`);
        const isCovered = await page.evaluate(() => {   // a notice at the panel's foot must not hide the box being typed in
          const box = document.activeElement;
          const rect = box.getBoundingClientRect();
          const hit = document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2);
          return !(hit === box || box.contains(hit));
        });
        assert.equal(isCovered, false, "the box with the cursor is in view and nothing covers it");
        assert.equal(await page.locator(".cell-card .card-head").filter({hasText: /^Cell \d/}).count(), 0, "no card is titled Cell N");
        mkdirSync(path.join(REPO_ROOT, "temp", "chalkboard-tap"), {recursive: true});
        await page.screenshot({path: path.join(REPO_ROOT, "temp", "chalkboard-tap", `picked-${kindName}.png`)});

        // 3. a formula just added holds the cursor at once, so the person types without scrolling to find its card
        await page.getByRole("button", {name: "Add formula", exact: true}).click();
        const newCard = page.locator(".cell-card").last();
        await newCard.locator("textarea:focus").waitFor({timeout: 10000});
        assert.match(await newCard.locator(".card-head strong").innerText(), /^Formula/);
      } finally {
        await context.close();
      }
    });
  });
}
