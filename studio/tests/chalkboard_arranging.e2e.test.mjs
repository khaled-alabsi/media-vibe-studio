// Arranging the chalkboard: a board emptied of its example still draws what is added, the notes stand over the board, the
// add row keeps its size on a full board, a full board folds its cards, and the picked word moves row by row.
// Run: node --test --test-timeout=900000 studio/tests/chalkboard_arranging.e2e.test.mjs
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
const SAVE_LIMIT_MS = 60000;            // a save waits behind the server's board rebuilds: eight adds queue eight of them
const SHOT_DIR =path.join(REPO_ROOT, "temp", "chalkboard-arranging");

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-chalk-arrange-e2e-"));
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

for (const [kindName, options] of SIZE_LIST) {
  describe(`a board emptied of its example (${kindName})`, () => {
    test("a word added after Remove the example is written by the first animation and drawn, and the note stands over the board defect", async () => {
      // Defect: after "Remove the example" the animations named nothing, a word added under the board was never drawn, the
      // board kept showing the old example, and the note saying so was painted under the board.
      // Fix: the first animation with no action writes the new thing, and the notes stand over the board.
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Emptied ${kindName}`, isPhone);
        await showDetails(page, isPhone);
        let saved = waitForSavedBoard(page, (scene) => scene && (scene.data.cells || []).length === 0);
        await page.getByRole("complementary", {name: "Scene details"}).getByRole("button", {name: "Remove the example", exact: true}).click();
        const emptied = await saved;
        assert.ok(emptied.animations.every((animation) => (animation.events || []).length === 0), "the example's actions went with it");
        // an emptied board draws no page: the stage says it is empty
        if (isPhone) {
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).click();
        }
        await page.getByText("The board is empty.", {exact: false}).waitFor({timeout: VIEW_READY_LIMIT_MS});
        saved = waitForSavedBoard(page, (scene) => scene && (scene.data.cells || []).length === 1);
        await page.getByRole("button", {name: "Add word", exact: true}).click();
        const board = await saved;
        const wordId = board.data.cells[0].id;
        assert.deepEqual(board.animations[0].events, [{action: "write", targets: [wordId]}], "the first animation writes the new word");
        const typingBox = page.locator("input:focus, textarea:focus");
        await typingBox.waitFor({timeout: 10000});
        saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells[0].text === "Haus");
        await typingBox.fill("Haus");
        await saved;
        await showView(page, isPhone);
        const frame = page.locator('iframe[title="Scene page"]');
        await frame.evaluate((element, id) => new Promise((resolve, reject) => {
          const limit = Date.now() + 30000;
          const look = () => {
            if (element.contentDocument && element.contentDocument.querySelector(`[data-piece="${id}"]`)) {
              resolve();
            } else if (Date.now() > limit) {
              reject(new Error(`the board drew no ${id}`));
            } else {
              requestAnimationFrame(look);
            }
          };
          look();
        }), `cell:${wordId}`);
        const notes = page.locator(".frame-notes");
        if (await notes.count() > 0) {
          const [notesLayer, frameLayer] = await Promise.all([notes.evaluate((box) => Number(getComputedStyle(box).zIndex) || 0),
                                                              page.locator(".frame").first().evaluate((box) => Number(getComputedStyle(box).zIndex) || 0)]);
          assert.ok(notesLayer > frameLayer, `the notes (${notesLayer}) stand over the board (${frameLayer})`);
        }
        await page.screenshot({path: path.join(SHOT_DIR, `emptied-${kindName}.png`)});
      } finally {
        await context.close();
      }
    });
  });
}

describe("a word put in its own place (desktop)", () => {
  test("dragging one word out of its row leaves the row's other word where it stood defect", async () => {
    // Defect: the first drag gave the word its own place and the board laid its row out again without it, so "ich",
    // left alone in row 1, slid to the row's middle while the person dragged "du".
    // Fix: the drop also writes the place each other word of that row stood at, in the same Undo step.
    const context = await browser.newContext({viewport: {width: 1440, height: 900}});
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    const frame = page.locator('iframe[title="Scene page"]');
    const pointOf = async (pieceId) => {
      const frameBox = await frame.boundingBox();
      const inner = await frame.evaluate((element, wanted) => {
        const piece = element.contentDocument.querySelector(`[data-piece="${wanted}"]`);
        const box = piece ? piece.getBoundingClientRect() : null;
        return {width: element.contentWindow.innerWidth, box: box && {x: box.x + box.width / 2, y: box.y + box.height / 2}};
      }, pieceId);
      assert.ok(inner.box, `the board drew no piece named ${pieceId}`);
      const scale = frameBox.width / inner.width;
      return {x: frameBox.x + inner.box.x * scale, y: frameBox.y + inner.box.y * scale};
    };
    try {
      await openBoard(page, "Row mate", false);
      const matePoint = await pointOf("cell:ich");
      const start = await pointOf("cell:du");
      await page.mouse.click(start.x, start.y);
      const box = await page.getByTestId("pick-box").boundingBox();
      const saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => cell.id === "du" && cell.at));
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      await page.mouse.down();
      for (let step = 1; step <= 6; step += 1) {
        await page.mouse.move(box.x + box.width / 2 + step * 6, box.y + box.height / 2 + step * 12);
      }
      await page.mouse.up();
      const board = await saved;
      assert.ok(board.data.cells.find((cell) => cell.id === "ich").at, "the row's other word got its own place in the same save");
      await showView(page, false);
      await page.locator('iframe[title="Previous scene page"]').waitFor({state: "detached", timeout: VIEW_READY_LIMIT_MS});
      const afterPoint = await pointOf("cell:ich");
      assert.ok(Math.abs(afterPoint.x - matePoint.x) < 3 && Math.abs(afterPoint.y - matePoint.y) < 3,
                `"ich" is drawn where it stood: ${JSON.stringify(matePoint)} then ${JSON.stringify(afterPoint)}`);
    } finally {
      await context.close();
    }
  });

  test("the Arrow button draws an arrow from the word a drag starts on to the word it ends on defect", async () => {
    // Defect: the Arrow button added an arrow from the picked word to the next one, ends the person never chose, so an
    // arrow from "ich" to "wir" took an Undo and a hunt for the round handle.
    // Fix: the button turns on an arrow tool, as Line does: a drag from one word to another draws the arrow between them.
    const context = await browser.newContext({viewport: {width: 1440, height: 900}});
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    const frame = page.locator('iframe[title="Scene page"]');
    const pointOf = async (pieceId) => {
      const frameBox = await frame.boundingBox();
      const inner = await frame.evaluate((element, wanted) => {
        const piece = element.contentDocument.querySelector(`[data-piece="${wanted}"]`);
        const box = piece ? piece.getBoundingClientRect() : null;
        return {width: element.contentWindow.innerWidth, box: box && {x: box.x + box.width / 2, y: box.y + box.height / 2}};
      }, pieceId);
      assert.ok(inner.box, `the board drew no piece named ${pieceId}`);
      const scale = frameBox.width / inner.width;
      return {x: frameBox.x + inner.box.x * scale, y: frameBox.y + inner.box.y * scale};
    };
    try {
      await openBoard(page, "Arrow tool", false);
      // the example already joins "ich" and "du" to "wir"; "du" to "ich" is a new arrow
      await page.getByRole("button", {name: "Draw an arrow", exact: true}).click();
      const from = await pointOf("cell:du");          // measured with the tool on: turning it on scrolls the board into sight
      const to = await pointOf("cell:ich");
      assert.match(await page.getByTestId("stage-line").innerText(), /^Drag from one word, formula or diagram to another/);
      const saved = waitForSavedBoard(page, (scene) => scene && (scene.data.arrows || []).some((arrow) => arrow.from === "du" && arrow.to === "ich"));
      await page.mouse.move(from.x, from.y);
      await page.mouse.down();
      for (let step = 1; step <= 6; step += 1) {
        await page.mouse.move(from.x + (to.x - from.x) * step / 6, from.y + (to.y - from.y) * step / 6);
      }
      await page.mouse.up();
      const noSave = new Promise((resolve) => { setTimeout(resolve, 8000, "none"); });
      if (await Promise.race([saved.then(() => "saved"), noSave]) !== "saved") {
        assert.fail(`no arrow saved; the line under the board says: ${await page.getByTestId("stage-line").innerText()}`);
      }
      assert.equal(await page.getByRole("button", {name: "Draw an arrow", exact: true}).getAttribute("aria-pressed"), "false",
                   "the tool turns off once the arrow is drawn");
    } finally {
      await context.close();
    }
  });

  test("the Arrow tool's drag from a matrix's second row draws the arrow from that row defect", async () => {
    // Defect (round 21's B9): the Arrow tool took only a whole formula, so an arrow from row 2 of a matrix had to be
    // chosen in the arrow's card from a list of every place. Fix: a drag that starts on a row of the matrix's numbers
    // starts the arrow at that row.
    const context = await browser.newContext({viewport: {width: 1440, height: 900}});
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    const frame = page.locator('iframe[title="Scene page"]:not(.loading)');
    const pointIn = async (selector) => {             // the middle of the first element `selector` finds in the drawn board
      const frameBox = await frame.boundingBox();
      const inner = await frame.evaluate((element, wanted) => {
        const found = element.contentDocument.querySelector(wanted);
        const box = found ? found.getBoundingClientRect() : null;
        return {width: element.contentWindow.innerWidth, box: box && {x: box.x + box.width / 2, y: box.y + box.height / 2}};
      }, selector);
      assert.ok(inner.box, `the board drew nothing for ${selector}`);
      const scale = frameBox.width / inner.width;
      return {x: frameBox.x + inner.box.x * scale, y: frameBox.y + inner.box.y * scale};
    };
    try {
      await openBoard(page, "Matrix arrow", false);
      const typed = waitForSavedBoard(page, (scene) => scene && (scene.data.cells || []).some((cell) => /end\{pmatrix\}/.test(cell.math || "")));
      await page.getByRole("group", {name: "Add to the board"}).getByRole("button", {name: "Add formula", exact: true}).click();
      await page.keyboard.type("\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}");
      const formula = (await typed).data.cells.find((cell) => /end\{pmatrix\}/.test(cell.math || ""));
      await page.frameLocator('iframe[title="Scene page"]:not(.loading)')
        .locator(`[data-piece="cell:${formula.id}"] [data-anchor='{"matrix":1,"row":2,"column":1}']`).waitFor({state: "attached", timeout: VIEW_READY_LIMIT_MS});
      await page.keyboard.press("Escape");
      await page.getByRole("button", {name: "Draw an arrow", exact: true}).click();
      const from = await pointIn(`[data-piece="cell:${formula.id}"] [data-anchor='{"matrix":1,"row":2,"column":1}']`);
      const to = await pointIn('[data-piece="cell:wir"]');
      const saved = waitForSavedBoard(page, (scene) => scene && (scene.data.arrows || []).some((arrow) => arrow.to === "wir" && arrow.from.startsWith(formula.id)));
      await page.mouse.move(from.x, from.y);
      await page.mouse.down();
      for (let step = 1; step <= 6; step += 1) {
        await page.mouse.move(from.x + (to.x - from.x) * step / 6, from.y + (to.y - from.y) * step / 6);
      }
      await page.mouse.up();
      const arrow = (await saved).data.arrows.find((item) => item.to === "wir" && item.from.startsWith(formula.id));
      assert.equal(arrow.from, `${formula.id}:row 2`, "the arrow starts at the row the drag started on");
    } finally {
      await context.close();
    }
  });

  test("the first drag on a word that is not picked moves it defect", async () => {
    // Defect: only the picked thing's box could be dragged, so a drag on a word not picked yet only picked it, and the
    // person had to drag a second time.
    // Fix: a mouse drag on a word that is not picked picks it and moves it in the same gesture.
    const context = await browser.newContext({viewport: {width: 1440, height: 900}});
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    const frame = page.locator('iframe[title="Scene page"]');
    const pointOf = async (pieceId) => {
      const frameBox = await frame.boundingBox();
      const inner = await frame.evaluate((element, wanted) => {
        const piece = element.contentDocument.querySelector(`[data-piece="${wanted}"]`);
        const box = piece ? piece.getBoundingClientRect() : null;
        return {width: element.contentWindow.innerWidth, box: box && {x: box.x + box.width / 2, y: box.y + box.height / 2}};
      }, pieceId);
      assert.ok(inner.box, `the board drew no piece named ${pieceId}`);
      const scale = frameBox.width / inner.width;
      return {x: frameBox.x + inner.box.x * scale, y: frameBox.y + inner.box.y * scale};
    };
    try {
      await openBoard(page, "First drag", false);
      const start = await pointOf("cell:wir");
      const noSave = new Promise((resolve) => { setTimeout(resolve, 8000, "none"); });
      const saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => cell.id === "wir" && cell.at));
      await page.mouse.move(start.x, start.y);
      await page.mouse.down();
      for (let step = 1; step <= 8; step += 1) {
        await page.mouse.move(start.x + step * 10, start.y + step * 4);
      }
      await page.mouse.up();
      if (await Promise.race([saved.then(() => "saved"), noSave]) !== "saved") {
        assert.fail(`one drag saved no place; the line under the board says: ${await page.getByTestId("stage-line").innerText()}`);
      }
      assert.match(await page.getByTestId("stage-line").innerText(), /^Word: wir picked/, "the dragged word is the picked one");
    } finally {
      await context.close();
    }
  });

  test("a menu changed in a word's card is its own Undo step defect", async () => {
    // Defect: a card's menus (a word's row, its frame, a diagram's kind) marked no Undo step, so Undo after a menu change
    // took back the change before it, often the whole word or diagram, and the menu's change stayed.
    // Fix: every menu changed in a card is one Undo step, named by the menu.
    const context = await browser.newContext({viewport: {width: 1440, height: 900}});
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await openBoard(page, "Menu undo", false);
      const rowMenu = page.getByLabel("Word 1 row", {exact: true});
      await rowMenu.waitFor({timeout: VIEW_READY_LIMIT_MS});
      let saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells[0].stage === 2);
      await rowMenu.selectOption("2");
      await saved;
      const notice = page.locator(".undo-notice");
      assert.match(await notice.innerText(), /^Word 1 row changed\./);
      saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells[0].stage === 1);
      await notice.getByRole("button", {name: "Undo", exact: true}).click();
      const board = await saved;
      assert.deepEqual(board.data.cells.map((cell) => cell.id), ["ich", "du", "wir"], "Undo takes back the row alone");
    } finally {
      await context.close();
    }
  });

  test("a dragged word stays where it was put when another word is added defect", async () => {
    // Defect: a drag was stored as a distance from the place the board gives, so adding a word moved every row and the
    // dragged word slid away from where it was put.
    // Fix: a drop writes the word's own place (`at`), and the board leaves it out of its rows.
    const context = await browser.newContext({viewport: {width: 1440, height: 900}});
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    const frame = page.locator('iframe[title="Scene page"]');
    const pointOf = async (pieceId) => {
      const frameBox = await frame.boundingBox();
      const inner = await frame.evaluate((element, wanted) => {
        const piece = element.contentDocument.querySelector(`[data-piece="${wanted}"]`);
        const box = piece ? piece.getBoundingClientRect() : null;
        return {width: element.contentWindow.innerWidth, box: box && {x: box.x + box.width / 2, y: box.y + box.height / 2}};
      }, pieceId);
      assert.ok(inner.box, `the board drew no piece named ${pieceId}`);
      const scale = frameBox.width / inner.width;
      return {x: frameBox.x + inner.box.x * scale, y: frameBox.y + inner.box.y * scale};
    };
    try {
      await openBoard(page, "Placed word", false);
      const start = await pointOf("cell:du");
      await page.mouse.click(start.x, start.y);
      const box = await page.getByTestId("pick-box").boundingBox();
      let saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => cell.id === "du" && (cell.at || cell.move)));
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      await page.mouse.down();
      for (let step = 1; step <= 6; step += 1) {
        await page.mouse.move(box.x + box.width / 2 + step * 7, box.y + box.height / 2 + step * 9);
      }
      await page.mouse.up();
      const dropped = (await saved).data.cells.find((cell) => cell.id === "du");
      await showView(page, false);
      await page.locator('iframe[title="Previous scene page"]').waitFor({state: "detached", timeout: VIEW_READY_LIMIT_MS});
      const placedPoint = await pointOf("cell:du");
      saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.length === 4);
      await page.getByRole("button", {name: "Add word", exact: true}).click();
      const board = await saved;
      assert.deepEqual(board.data.cells.find((cell) => cell.id === "du").at, dropped.at, "the word keeps its place in the scene");
      assert.ok(dropped.at, `the drop wrote a place: ${JSON.stringify(dropped)}`);
      await showView(page, false);
      await page.locator('iframe[title="Previous scene page"]').waitFor({state: "detached", timeout: VIEW_READY_LIMIT_MS});
      const afterPoint = await pointOf("cell:du");
      // the board's words grow or shrink together when one is added, so the placed word keeps its middle, not its size
      assert.ok(Math.abs(afterPoint.x - placedPoint.x) < 3 && Math.abs(afterPoint.y - placedPoint.y) < 3,
                `the word is drawn where it was put: ${JSON.stringify(placedPoint)} then ${JSON.stringify(afterPoint)}`);
      await page.screenshot({path: path.join(SHOT_DIR, "placed-desktop.png")});

      // a word just added goes where the first tap on an empty spot of the board lands
      // an empty spot: at least 40 screen pixels from every piece the board drew, and off the avatar
      const frameBox = await frame.boundingBox();
      const avatarBox = await page.getByTestId("avatar-box").boundingBox().catch(() => null);
      const spot = await frame.evaluate((element, far) => {
        const boxList = [...element.contentDocument.querySelectorAll("[data-piece]")].map((piece) => piece.getBoundingClientRect())
          .filter((box) => box.width > 0 || box.height > 0);
        const [width, height] = [element.contentWindow.innerWidth, element.contentWindow.innerHeight];
        for (let y = height * 0.3; y < height - far; y += far / 2) {
          for (let x = far; x < width - far; x += far / 2) {
            if (boxList.every((box) => x < box.left - far || x > box.right + far || y < box.top - far || y > box.bottom + far)) {
              return {x, y, width};
            }
          }
        }
        return null;
      }, 40 * (await frame.evaluate((element) => element.contentWindow.innerWidth)) / frameBox.width);
      assert.ok(spot, "the board has an empty spot");
      const spotScale = frameBox.width / spot.width;
      const tapPoint = {x: frameBox.x + spot.x * spotScale, y: frameBox.y + spot.y * spotScale};
      assert.ok(!avatarBox || tapPoint.x < avatarBox.x || tapPoint.y < avatarBox.y, "the empty spot is off the avatar");
      saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.length === 5);
      await page.getByRole("button", {name: "Add word", exact: true}).click();
      const added = (await saved).data.cells.at(-1);
      await page.getByTestId("stage-line").getByText(/added\. (Tap an empty spot of the board to put it there|Tap the board to place it)/).waitFor();
      saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => cell.id === added.id && cell.at));
      await page.locator('iframe[title="Previous scene page"]').waitFor({state: "detached", timeout: VIEW_READY_LIMIT_MS});     // the board with the new word is drawn
      await page.waitForTimeout(1500);     // a tap within a second of the add is not taken yet
      await page.mouse.click(tapPoint.x, tapPoint.y);
      const put = (await saved).data.cells.find((cell) => cell.id === added.id);
      const frameHeight = await frame.evaluate((element) => element.contentWindow.innerHeight);
      assert.ok(Math.abs(put.at[0] - spot.x / spot.width) < 0.01 && Math.abs(put.at[1] - spot.y / frameHeight) < 0.01,
                `the tap put the word there: ${put.at}, tapped at ${spot.x / spot.width}, ${spot.y / frameHeight}`);
    } finally {
      await context.close();
    }
  });
});

describe("a full board (desktop)", () => {
  test("a full board keeps its add buttons, blocked with why, folds the cards, and the picked word steps a row later defect", async () => {
    // Defect: on a full board the Word, Formula and diagram buttons vanished and the row under the board shrank; every card
    // stood open, so the form ran thousands of pixels; and the picked word's row could be changed only in its card.
    // Fix: the buttons stay, blocked, with "The board holds 8 ...: remove one first."; a full board folds each card's
    // settings except the picked one's; the "Picked on the board" card has "Move up a row" and "Move down a row".
    const context = await browser.newContext({viewport: {width: 1440, height: 900}});
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await openBoard(page, "Full board", false);
      for (let added = 3; added < 8; added += 1) {
        const countList = [];
        const saved = waitForSavedBoard(page, (scene) => { countList.push(scene?.data.cells.length); return scene && scene.data.cells.length === added + 1; });
        await page.getByRole("button", {name: "Add word", exact: true}).click();
        await saved.catch((error) => assert.fail(`${error.message}: word ${added + 1} was saved nowhere, the saves held ${countList} things`));
      }
      const addRow = page.getByRole("group", {name: "Add to the board"});
      for (const name of ["Add word", "Add formula", "Add ready-made diagram", "Add drawn diagram"]) {
        assert.equal(await addRow.getByRole("button", {name, exact: true}).isDisabled(), true, `${name} stays, blocked`);
      }
      await addRow.getByText("The board holds 8 words, formulas and diagrams: remove one first.").waitFor();
      const details = page.locator(".panel-details");
      const shownLooks = details.getByRole("button", {name: "Look and place on the board"});
      assert.equal(await shownLooks.count(), 8, "each card has its settings fold");
      const openCount = await details.locator(".cell-card .cell-more .mantine-Accordion-control[aria-expanded=true]")
        .filter({hasText: "Look and place on the board"}).count();
      assert.equal(openCount, 1, "only the picked word's settings stand open");
      const picked = page.getByRole("region", {name: "Picked on the board"});
      // round 10: words added one after another fill rows of three, so the last of the eight stands in row 3
      await picked.getByText(/^Row 3 of [48]$/).waitFor();     // a tall board has eight rows, a wide one four
      const saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.at(-1).stage === 4);
      await picked.getByRole("button", {name: "Move down a row"}).click();
      await saved.catch(async (error) => {
        await page.screenshot({path: path.join(SHOT_DIR, "full-desktop-failed.png"), fullPage: true});
        throw error;
      });
      const rows = Number((await picked.getByText(/^Row 4 of [48]$/).innerText()).split(" of ")[1]);
      assert.equal(await picked.getByRole("button", {name: "Move down a row"}).isDisabled(), rows === 4, "only the board's last row stops here");
      await page.screenshot({path: path.join(SHOT_DIR, "full-desktop.png"), fullPage: true});
    } finally {
      await context.close();
    }
  });
});
