// A tap on what the chalkboard drew in the live view picks that thing in the form, with a mouse on a desktop and with a
// finger on a phone: a tap on a word puts the cursor in that word's card, which is titled by what it holds.
// Run: node --test --test-timeout=900000 studio/tests/chalkboard_tap.e2e.test.mjs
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
  // the drawn page, not one still loading: on a busy machine the view swaps its frame after the first draw
  await page.frameLocator('iframe[title="Scene page"]:not(.loading)').locator(`[data-piece="${pieceId}"]`).first()
    .waitFor({state: "attached", timeout: VIEW_READY_LIMIT_MS}).catch(() => {});
  const frame = page.locator('iframe[title="Scene page"]:not(.loading)');
  // the board stands still first: the strip under it changes its height with the pick, and the board moves with it
  await frame.evaluate((element) => new Promise((resolve) => {
    let last = "";
    const look = () => {
      const box = element.getBoundingClientRect();
      const now = [box.x, box.y, box.width].join(" ");
      if (now === last) {
        resolve();
      } else {
        last = now;
        requestAnimationFrame(() => requestAnimationFrame(look));
      }
    };
    look();
  }));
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

// Give me a point of the page (CSS pixels) on the drawn board that is at least `gap` screen pixels from every piece (beyond
// the reach of a tap, which picks the nearest chalk within 22 screen pixels) and off the avatar.
async function findEmptyPoint(page, gap) {
  const frame = page.locator('iframe[title="Scene page"]');
  const frameBox = await frame.boundingBox();
  const avatarBox = await page.getByTestId("avatar-box").boundingBox().catch(() => null);
  const frameGap = gap * await frame.evaluate((element) => element.contentWindow.innerWidth) / frameBox.width;
  const spot = await frame.evaluate((element, far) => {
    const boxList = [...element.contentDocument.querySelectorAll("[data-piece]")].map((piece) => piece.getBoundingClientRect())
      .filter((box) => box.width > 0 || box.height > 0);
    const [width, height] = [element.contentWindow.innerWidth, element.contentWindow.innerHeight];
    const pointList = [];
    for (let y = far; y < height - far; y += far / 2) {
      for (let x = far; x < width - far; x += far / 2) {
        if (boxList.every((box) => x < box.left - far || x > box.right + far || y < box.top - far || y > box.bottom + far)) {
          pointList.push({x, y});
        }
      }
    }
    const largest = [...element.contentDocument.querySelectorAll("[data-piece]")]
      .map((piece) => ({name: piece.dataset.piece, box: piece.getBoundingClientRect()}))
      .sort((one, other) => other.box.width * other.box.height - one.box.width * one.box.height).slice(0, 4)
      .map(({name, box}) => `${name} ${Math.round(box.width)} x ${Math.round(box.height)}`);
    return {width, pointList, largest};
  }, frameGap);
  const addRow = await page.evaluate(() => {
    const row = document.querySelector(".board-add-row");
    return row ? `${Math.round(row.getBoundingClientRect().height)} px tall, ${Math.round(row.getBoundingClientRect().width)} wide: `
      + [...row.children].map((child) => `${child.textContent.trim() || child.getAttribute("aria-label")}@${Math.round(child.getBoundingClientRect().top)}`).join(" ") : "none";
  });
  const scale = frameBox.width / spot.width;
  const point = spot.pointList.map((inner) => ({x: frameBox.x + inner.x * scale, y: frameBox.y + inner.y * scale}))
    .find((outer) => !avatarBox || outer.x < avatarBox.x - 10 || outer.x > avatarBox.x + avatarBox.width + 10
                                 || outer.y < avatarBox.y - 10 || outer.y > avatarBox.y + avatarBox.height + 10);
  assert.ok(point, `the board has an empty spot to tap: ${spot.pointList.length} spots clear of the pieces, the frame ${spot.width} px wide`
                   + ` shown ${Math.round(frameBox.width)} x ${Math.round(frameBox.height)}, the avatar ${JSON.stringify(avatarBox)}, the largest pieces ${spot.largest.join(", ")}, the add row ${addRow}`);
  return point;
}

// Log in, make a project, add a chalkboard scene, and wait until the live view has drawn it; give me the saved board scene.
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
  const saved = JSON.parse((await saving).request().postData());
  await showView(page, isPhone);
  return saved.scenes[BOARD_SCENE_INDEX];
}

// On a phone the live view and the details are two tabs: show the live view and wait until it has drawn the scene.
async function showView(page, isPhone) {
  if (isPhone) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).click();
  }
  await page.getByText("Building the view…").waitFor({state: "hidden", timeout: VIEW_READY_LIMIT_MS});
  await page.locator('iframe[title="Scene page"]:not(.loading)').waitFor();
}

async function tapAt(page, point, isPhone) {
  if (isPhone) {
    await page.touchscreen.tap(point.x, point.y);
  } else {
    await page.mouse.click(point.x, point.y);
  }
}

// On a phone a pick stays on the board: its card opens with "Open its card" under the board. A desktop opens it at the tap.
async function openPickedCard(page, isPhone) {
  if (isPhone) {
    await page.getByRole("button", {name: "Open its card", exact: true}).click();
  }
}

// Wait until the picked thing's card is shown. On a phone "Open its card" also puts the cursor in it; a desktop's click only shows it, so the
// keys stay on the board (Delete takes the thing away).
async function waitForShownCard(page, card, isPhone) {
  if (isPhone) {
    await card.locator(":focus").waitFor({timeout: 10000});
    return;
  }
  await card.and(page.locator("[data-selected]")).waitFor({timeout: 10000});
  await page.waitForFunction((element) => {
    const box = element.getBoundingClientRect();
    return box.height > 0 && box.top < window.innerHeight && box.bottom > 0;
  }, await card.elementHandle(), {timeout: 10000});
  assert.equal(await card.locator(":focus").count(), 0, "the cursor stays out of the card, so Delete still reaches the board");
}

// A finger swipe across the stage from `start` to `end`, sent as the touch events the page listens to.
async function swipeStage(page, start, end) {
  await page.getByTestId("drop-area").evaluate((stage, points) => {
    const touchAt = (point) => new Touch({identifier: 1, target: stage, clientX: point.x, clientY: point.y});
    stage.dispatchEvent(new TouchEvent("touchstart", {bubbles: true, touches: [touchAt(points.start)], changedTouches: [touchAt(points.start)]}));
    stage.dispatchEvent(new TouchEvent("touchend", {bubbles: true, touches: [], changedTouches: [touchAt(points.end)]}));
  }, {start, end});
}

// Give me the next saved project whose board scene `isWanted(scene)` accepts, as the page sent it to the server.
async function waitForSavedBoard(page, isWanted) {
  const response = await page.waitForResponse((answer) => {
    if (answer.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)) {
      return false;
    }
    const project = JSON.parse(answer.request().postData() || "{}");
    return isWanted((project.scenes || [])[BOARD_SCENE_INDEX], project);
  }, {timeout: 20000});
  return JSON.parse(response.request().postData());
}

for (const [kindName, options] of SIZE_LIST) {
  describe(`adding things to the chalkboard (${kindName})`, () => {
    test("an add under the board picks the new thing, Undo takes back only that add, and the example's leftovers go in one tap (defect)", async () => {
      // Defect: the "+" buttons sat far down the form and marked no Undo step, so Undo after adding a word took back the whole
      // chalkboard scene; a new word was not picked, and one added word made the board stop counting as the example.
      // Fix: a row under the board adds each thing, picks it, and marks "Word added"; the example note stays while example words
      // stand on the board, and "Remove the example" takes them off.
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Add ${kindName}`, isPhone);
        const stageLine = page.getByTestId("stage-line");
        const notice = page.locator(".undo-notice");

        // 1. "Word" under the board: the new word is picked, gets the cursor, and stands after the example's words
        let saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => cell.id === "word"));
        await page.getByRole("button", {name: "Add word", exact: true}).click();
        let board = (await saved).scenes[BOARD_SCENE_INDEX];
        // round 10: it joins the last row ("wir" alone in row 2), as a teacher writes the next word beside the last
        assert.equal(board.data.cells.find((cell) => cell.id === "word").stage, 2, "the new word stands beside the example's last word");
        assert.match(await stageLine.innerText(), isPhone ? /^Word \(still empty\) added\. Drag it to move it\.$/
                                                         : /^Word \(still empty\) added\. Drag it to move it\. Tap an empty spot to let go\.$/,
                     "the new word is picked on the board, and the line says a drag moves it");
        assert.match(await notice.innerText(), /^Word added\./);
        saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => cell.text === "Haus"));
        const typingBox = page.locator("input:focus, textarea:focus");     // the word's card on a desktop, the box under the board on a phone
        await typingBox.waitFor({timeout: 10000});
        await typingBox.fill("Haus");
        await saved;
        if (isPhone) {
          assert.equal(await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View", selected: true}).count(), 1,
                       "on a phone the board stays in sight while the word is written");
        }
        await page.getByText("Example: replace with your own").waitFor({timeout: 10000});

        // 2. "Arrow" under the board, then Enter, starts at the picked word; Undo takes back the arrow alone
        await showView(page, isPhone);
        saved = waitForSavedBoard(page, (scene) => scene && (scene.data.arrows || []).some((arrow) => arrow.from === "word"));
        await page.getByRole("button", {name: "Draw an arrow", exact: true}).click();
        await page.keyboard.press("Enter");
        board = (await saved).scenes[BOARD_SCENE_INDEX];
        assert.deepEqual(board.data.arrows.at(-1), {from: "word", to: "ich"});
        assert.match(await notice.innerText(), /^Arrow added\./);
        saved = waitForSavedBoard(page, (scene, project) => project.scenes.length === BOARD_SCENE_INDEX + 1
          && !(scene.data.arrows || []).some((arrow) => arrow.from === "word"));
        await notice.getByRole("button", {name: "Undo", exact: true}).click();
        board = (await saved).scenes[BOARD_SCENE_INDEX];
        assert.equal(board.template, "chalkboard", "Undo keeps the scene");
        assert.equal(board.data.cells.some((cell) => cell.text === "Haus"), true, "Undo takes back the arrow, not the word before it");

        // 3. "Remove the example" takes the example's words, arrows and sentence off, and the example note goes
        if (isPhone) {
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
        }
        saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.length === 1);
        // the form's button; the example note on the stage has its own, pressed in the next case
        await page.getByRole("complementary", {name: "Scene details"}).getByRole("button", {name: "Remove the example", exact: true}).click();
        board = (await saved).scenes[BOARD_SCENE_INDEX];
        assert.deepEqual(board.data.cells.map((cell) => cell.text), ["Haus"]);
        assert.deepEqual([board.data.arrows || [], board.data.sentences || []], [[], []]);
        assert.match(await notice.innerText(), /^Example removed\./);
        await showView(page, isPhone);
        await page.getByText("Example: replace with your own").waitFor({state: "hidden", timeout: 10000});
        mkdirSync(path.join(REPO_ROOT, "temp", "chalkboard-tap"), {recursive: true});
        await page.screenshot({path: path.join(REPO_ROOT, "temp", "chalkboard-tap", `added-${kindName}.png`)});
      } finally {
        await context.close();
      }
    });

    test("the example is removed from the stage, and the emptied board shows no faded example and no error (defect)", async () => {
      // Defect: emptying a new chalkboard took a trip to the Details panel (on a phone a tab and a scroll), and the emptied board
      // kept the removed example faded on the stage under "Cannot show this scene yet: Words and diagrams needs at least 1 items".
      // Fix: the example note on the stage has its own "Remove the example" button; an empty board shows no old drawing and says
      // in plain words to add a word with the buttons under the board; the first word is drawn at once.
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Empty ${kindName}`, isPhone);
        const frame = page.getByTestId("frame");

        // 1. the stage's own button takes the example off, with no tab change on a phone
        let saved = waitForSavedBoard(page, (scene) => scene && (scene.data.cells || []).length === 0);
        await page.getByTestId("drop-area").getByRole("button", {name: "Remove the example", exact: true}).click();
        const board = (await saved).scenes[BOARD_SCENE_INDEX];
        assert.deepEqual([board.data.arrows || [], board.data.sentences || []], [[], []], "the example's arrows and sentence went too");

        // 2. the empty board: no old drawing, no error, a plain line saying what to do
        await page.getByText(/^The board is empty\. Add a word, a formula or a diagram with the buttons (under|on the left of) the board\.$/)
          .waitFor({timeout: 10000});
        assert.equal(await page.getByText(/Cannot show this scene yet/).count(), 0, "no error over an empty board");
        assert.equal(await frame.locator("iframe").count(), 0, "the removed example is not shown faded");
        assert.equal(await frame.evaluate((element) => element.classList.contains("dimmed")), false, "the stage is not dimmed");
        mkdirSync(path.join(REPO_ROOT, "temp", "chalkboard-tap"), {recursive: true});
        await page.screenshot({path: path.join(REPO_ROOT, "temp", "chalkboard-tap", `empty-${kindName}.png`)});

        // 3. the first word is drawn
        saved = waitForSavedBoard(page, (scene) => scene && (scene.data.cells || []).some((cell) => cell.text === "Haus"));
        await page.getByRole("button", {name: "Add word", exact: true}).click();
        const typingBox = page.locator("input:focus, textarea:focus");
        await typingBox.waitFor({timeout: 10000});
        await typingBox.fill("Haus");
        await saved;
        await showView(page, isPhone);
        assert.equal(await page.getByText("The board is empty.", {exact: false}).count(), 0, "the empty line goes with the first word");
      } finally {
        await context.close();
      }
    });
  });

  describe(`what a tap picks on the chalkboard (${kindName})`, () => {
    test("the picked thing is marked on the board and its card is tinted; an empty spot or Escape lets it go", async () => {
      // Defect: after a tap on a word nothing on the board showed what was picked, and the card's tint went the moment the
      // cursor left its box; a tap on an empty spot of the board did nothing, and the hint "Edit the drawing" showed only on hover.
      // Fix: a box is drawn round the picked thing (dashed while it is not drawn yet), its card keeps its tint, a line under the
      // stage names it, and an empty spot or Escape lets it go; on a phone a tap on the dark stage beside the board does too.
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        const scene = await openBoard(page, `Pick ${kindName}`, isPhone);
        const word = scene.data.cells.find((cell) => cell.text);
        const stageLine = page.getByTestId("stage-line");
        assert.match(await stageLine.innerText(), isPhone ? /^Tap a word, formula or sentence/ : /^Tap a word, formula, arrow or sentence/,
                     "the line under the stage says what a tap does");

        // 1. a tap on the word: its card is tinted and stays tinted, the line names it, and a box stands round it on the board
        const point = await findPiecePoint(page, `cell:${word.id}`);
        await tapAt(page, point, isPhone);
        await openPickedCard(page, isPhone);
        const card = page.locator(`[data-board-item="cell:${word.id}"]`);
        await waitForShownCard(page, card, isPhone);
        assert.equal(await card.getAttribute("data-selected"), "true", "the picked card is marked");
        await page.evaluate(() => document.activeElement.blur());
        assert.equal(await card.getAttribute("data-selected"), "true", "the tint stays when the cursor leaves the card");
        await showView(page, isPhone);
        assert.equal(await stageLine.innerText(), isPhone ? `Word: ${word.text} picked. Drag it to move it.`
                     : `Word: ${word.text} picked. Drag it to move it, or press Tab to reach its handle and use the arrow keys. Tap an empty spot to let go. Delete removes it.`);
        const box = await page.getByTestId("pick-box").boundingBox();
        const wordNow = await findPiecePoint(page, `cell:${word.id}`);
        assert.ok(box && wordNow.x > box.x && wordNow.x < box.x + box.width && wordNow.y > box.y && wordNow.y < box.y + box.height,
                  `the box on the board stands round the word: box ${JSON.stringify(box)}, the word's middle now ${JSON.stringify(wordNow)}, at the tap ${JSON.stringify(point)}`);
        mkdirSync(path.join(REPO_ROOT, "temp", "chalkboard-tap"), {recursive: true});
        await page.screenshot({path: path.join(REPO_ROOT, "temp", "chalkboard-tap", `pick-box-${kindName}.png`)});

        // 2. a tap on an empty spot lets it go: on the desktop's board; on the phone, whose full portrait board has no spot clear
        // of the words (defect: the pick could then never be let go there, with no Escape key), on the dark stage beside the board
        if (isPhone) {
          const frameBox = await page.getByTestId("frame").boundingBox();
          const stageBox = await page.getByTestId("drop-area").boundingBox();
          await tapAt(page, {x: (stageBox.x + frameBox.x) / 2, y: frameBox.y + frameBox.height / 2}, isPhone);
        } else {
          await tapAt(page, await findEmptyPoint(page, 40), isPhone);
        }
        await page.getByTestId("pick-box").waitFor({state: "detached", timeout: 10000});
        assert.equal(await page.locator("[data-board-item][data-selected]").count(), 0, "no card stays marked");
        assert.match(await stageLine.innerText(), /^Tap a word/);

        // 3. Escape lets it go too
        await tapAt(page, await findPiecePoint(page, `cell:${word.id}`), isPhone);
        await openPickedCard(page, isPhone);
        await waitForShownCard(page, card, isPhone);
        await page.keyboard.press("Escape");
        await page.locator("[data-board-item][data-selected]").waitFor({state: "detached", timeout: 10000});
      } finally {
        await context.close();
      }
    });

    test("a tap reaches a card in a folded group, and a diagram's card is shown from its title", async () => {
      // Defect: with the group of words folded, a tap on a word moved the cursor nowhere; a tap on a diagram put it in a box deep
      // in the diagram's settings, not on the diagram's card.
      // Fix: the group opens and the word's box gets the cursor; a diagram's card gets the cursor on its title.
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        const scene = await openBoard(page, `Fold ${kindName}`, isPhone);
        const word = scene.data.cells.find((cell) => cell.text);
        await tapAt(page, await findPiecePoint(page, `cell:${word.id}`), isPhone);
        await openPickedCard(page, isPhone);
        const card = page.locator(`[data-board-item="cell:${word.id}"]`);
        await waitForShownCard(page, card, isPhone);

        // 1. the group of words folded, then a tap on the word
        const groupControl = page.locator(".mantine-Accordion-control", {hasText: "Words, formulas and diagrams"});
        await groupControl.click();
        await page.waitForFunction((label) => [...document.querySelectorAll(".mantine-Accordion-control")]
          .some((control) => control.textContent.includes(label) && control.getAttribute("aria-expanded") === "false"), "Words, formulas and diagrams");
        await showView(page, isPhone);
        // a second press on the picked word types on the board (round 26), so the pick is let go first
        // (a phone has no Escape: a finger taps the dark stage beside the board, low down, since a second touch on the word's own
        // place within 300 ms would be a double tap, which sends no click)
        if (isPhone) {
          const frameBox = await page.getByTestId("frame").boundingBox();
          const stageBox = await page.getByTestId("drop-area").boundingBox();
          await tapAt(page, {x: (stageBox.x + frameBox.x) / 2, y: frameBox.y + frameBox.height * 0.7}, isPhone);
        } else {
          await page.keyboard.press("Escape");
        }
        await page.getByTestId("pick-box").waitFor({state: "detached", timeout: 10000});
        await tapAt(page, await findPiecePoint(page, `cell:${word.id}`), isPhone);
        await openPickedCard(page, isPhone);
        await waitForShownCard(page, card, isPhone);

        // 2. a ready-made diagram added under the board, drawn, then tapped: its card's title holds the cursor
        await showView(page, isPhone);
        await page.getByRole("button", {name: "Add ready-made diagram", exact: true}).click();
        await showView(page, isPhone);
        await page.waitForFunction(() => {
          const element = document.querySelector('iframe[title="Scene page"]:not(.loading)');
          return element && element.contentDocument.querySelector('[data-piece="cell:chart"]');
        }, null, {timeout: VIEW_READY_LIMIT_MS});
        // the add row leaves a phone's view scrolled down to it: the board's top, where the diagram stands, comes back first
        await page.locator(".live-view").evaluate((view) => { view.scrollTop = 0; });
        await tapAt(page, await findPiecePoint(page, "cell:chart"), isPhone);
        await page.getByTestId("stage-line").filter({hasNotText: `Word: ${word.text}`}).filter({hasText: "picked"})
          .waitFor({timeout: 10000}).catch(async () => {
            const state = await page.getByTestId("frame").evaluate((frame) => ({state: frame.dataset.pageState, box: frame.getBoundingClientRect().toJSON(),
              hit: (() => { const e = document.elementFromPoint(window.innerWidth / 2, frame.getBoundingClientRect().top + 40); return e && e.className; })(),
              scrolled: [...document.querySelectorAll("*")].filter((e) => e.scrollTop > 0).map((e) => `${e.tagName}.${e.className}: ${e.scrollTop}`)
                .concat([`window: ${window.scrollY}`])}));
            assert.fail(`the tap on the diagram picked nothing new; the line under the board: ${await page.getByTestId("stage-line").innerText()};`
                        + ` the frame ${JSON.stringify(state)}; the diagram at ${JSON.stringify(await findPiecePoint(page, "cell:chart"))}`);
          });
        await openPickedCard(page, isPhone);
        await waitForShownCard(page, page.locator('[data-board-item="cell:chart"]'), isPhone);
      } finally {
        await context.close();
      }
    });
  });

  describe(`moving a thing on the chalkboard (${kindName})`, () => {
    test("a picked word is dragged by its box to a new place, and stepped with the arrow keys", async () => {
      // Defect: a word stood only where the board put it; nothing on the page could move it.
      // Fix: the box round the picked word drags it; the drop writes how far it moved, the board draws it there, and an
      // arrow key steps it a hundredth of the frame.
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        const scene = await openBoard(page, `Move ${kindName}`, isPhone);
        const word = scene.data.cells.find((cell) => cell.text);
        const before = await findPiecePoint(page, `cell:${word.id}`);
        await tapAt(page, before, isPhone);
        await page.getByTestId("pick-box").waitFor({timeout: 10000});

        // 1. the drag: 80 screen pixels right, by the box's middle
        const box = await page.getByTestId("pick-box").boundingBox();
        const frame = page.locator('iframe[title="Scene page"]');
        const frameWidth = await frame.evaluate((element) => element.contentWindow.innerWidth);
        const scale = (await frame.boundingBox()).width / frameWidth;
        const saving = page.waitForResponse((response) => response.request().method() === "PUT"
          && ((JSON.parse(response.request().postData() || "{}").scenes || [])[BOARD_SCENE_INDEX]?.data.cells || [])
            .some((cell) => cell.id === word.id && cell.at));
        await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
        await page.mouse.down();
        for (let step = 1; step <= 8; step += 1) {
          await page.mouse.move(box.x + box.width / 2 + step * 10, box.y + box.height / 2);
        }
        await page.mouse.up();
        const moved = JSON.parse((await saving).request().postData()).scenes[BOARD_SCENE_INDEX].data.cells.find((cell) => cell.id === word.id);
        // the drop writes where the box's middle stands (`at`); a snap to another thing's edge may pull it up to 8 screen pixels
        const frameLeft = (await frame.boundingBox()).x;
        const wantedAcross = (box.x + box.width / 2 + 80 - frameLeft) / scale / frameWidth;
        assert.ok(Math.abs(moved.at[0] - wantedAcross) < 8 / scale / frameWidth + 0.002, `the word stands where it was dropped: ${moved.at}`);
        assert.equal(moved.move, undefined, "the place replaces a move");

        // 2. the board draws it there
        await page.waitForFunction(() => {
          const element = document.querySelector('iframe[title="Scene page"]:not(.loading)');
          return element && !document.querySelector('iframe[title="Previous scene page"]');
        }, null, {timeout: VIEW_READY_LIMIT_MS});
        await showView(page, isPhone);
        const after = await findPiecePoint(page, `cell:${word.id}`);
        // a drop may snap up to 8 screen pixels onto another thing's edge or middle, across or down
        assert.ok(Math.abs(after.x - before.x - 80) < 10 && Math.abs(after.y - before.y) < 10,
                  `the word stands about 80 px further right on the board: ${JSON.stringify(before)} then ${JSON.stringify(after)}`);

        // 3. an arrow key on the box steps it down a hundredth
        const stepping = page.waitForResponse((response) => response.request().method() === "PUT"
          && ((JSON.parse(response.request().postData() || "{}").scenes || [])[BOARD_SCENE_INDEX]?.data.cells || [])
            .some((cell) => cell.id === word.id && cell.at && cell.at[1] > moved.at[1] + 0.005));
        await page.getByTestId("pick-box").focus();
        await page.keyboard.press("ArrowDown");
        await stepping;
        mkdirSync(path.join(REPO_ROOT, "temp", "chalkboard-tap"), {recursive: true});
        await page.screenshot({path: path.join(REPO_ROOT, "temp", "chalkboard-tap", `moved-${kindName}.png`)});

        // 4. the card at the top of the form names the picked word and how far it moved, and puts it back
        if (isPhone) {
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
        }
        const pickedCard = page.getByRole("region", {name: "Picked on the board", exact: true});
        await pickedCard.getByText(/^Stands where you put it: \d+% across, \d+% down the frame$/).waitFor({timeout: 10000});
        await page.screenshot({path: path.join(REPO_ROOT, "temp", "chalkboard-tap", `picked-card-${kindName}.png`)});
        const puttingBack = page.waitForResponse((response) => response.request().method() === "PUT"
          && ((JSON.parse(response.request().postData() || "{}").scenes || [])[BOARD_SCENE_INDEX]?.data.cells || [])
            .some((cell) => cell.id === word.id && !cell.move && !cell.at));
        await pickedCard.getByRole("button", {name: "Put it back", exact: true}).click();
        await puttingBack;
        await pickedCard.getByText(/^Stands where you put it/).waitFor({state: "detached", timeout: 10000});
      } finally {
        await context.close();
      }
    });

    test("a pick stays on the phone's board, no swipe changes the scene while it is held, and a drop stops at the edge (defect)", async () => {
      // Defect: on a phone every pick jumped to the Details tab, so the finger never got to drag; a sideways drag of a
      // picked word changed the scene; a word dropped past the side of the board was saved out of sight; the line under
      // the board never said the word could be dragged.
      // Fix: a phone stays on the board with "Open its card" under it, the swipe is off while a thing is picked, a drop
      // stops at the board's edge, and the line says "Drag it to move it".
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        const scene = await openBoard(page, `Hold ${kindName}`, isPhone);
        const word = scene.data.cells.find((cell) => cell.text);
        await tapAt(page, await findPiecePoint(page, `cell:${word.id}`), isPhone);
        await page.getByTestId("pick-box").waitFor({timeout: 10000});
        assert.match(await page.getByTestId("stage-line").innerText(), /picked\. Drag it to move it[.,]/);

        // 1. on a phone the board stays in sight, and its card is one tap away
        if (isPhone) {
          const viewTab = page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"});
          assert.equal(await viewTab.getAttribute("aria-selected"), "true", "the pick stays on the View tab");
          const frameBox = await page.getByTestId("frame").boundingBox();
          await swipeStage(page, {x: frameBox.x + 20, y: frameBox.y + frameBox.height / 2},
                           {x: frameBox.x + frameBox.width - 20, y: frameBox.y + frameBox.height / 2});
          const chosen = await page.locator(".panel-scenes .scene-card")
            .evaluateAll((cards) => cards.findIndex((card) => card.classList.contains("selected")) + 1);
          assert.equal(chosen, 2, "no swipe changes the scene while a thing is picked");
        }

        // 2. a drag far past the left side of the board: the drop stops with the word at the board's edge
        const box = await page.getByTestId("pick-box").boundingBox();
        const frame = page.locator('iframe[title="Scene page"]');
        const frameBox = await frame.boundingBox();
        const frameWidth = await frame.evaluate((element) => element.contentWindow.innerWidth);
        const wordLeft = await frame.evaluate((element, wanted) =>
          element.contentDocument.querySelector(`[data-piece="${wanted}"]`).getBoundingClientRect().left, `cell:${word.id}`);
        const saving = page.waitForResponse((response) => response.request().method() === "PUT"
          && ((JSON.parse(response.request().postData() || "{}").scenes || [])[BOARD_SCENE_INDEX]?.data.cells || [])
            .some((cell) => cell.id === word.id && cell.at));
        await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
        await page.mouse.down();
        for (let step = 1; step <= 10; step += 1) {
          await page.mouse.move(box.x + box.width / 2 - step * frameBox.width / 4, box.y + box.height / 2);
        }
        await page.mouse.up();
        const moved = JSON.parse((await saving).request().postData()).scenes[BOARD_SCENE_INDEX].data.cells.find((cell) => cell.id === word.id);
        const halfWidth = box.width / 2 / (frameBox.width / frameWidth);      // the pick box's half width, in frame pixels
        assert.ok(moved.at[0] * frameWidth >= halfWidth - 0.02 * frameWidth,     // the pick box reaches a few pixels past the chalk
                  `the word stays on the board: its middle stands at ${moved.at[0]} of the frame, half of it is ${Math.round(halfWidth)} px; it stood ${Math.round(wordLeft)} px from the left`);
        if (isPhone) {
          await page.getByRole("button", {name: "Put it back", exact: true}).waitFor({timeout: 10000});
          await openPickedCard(page, isPhone);
          await page.locator(`[data-board-item="cell:${word.id}"] :focus`).waitFor({timeout: 10000});
        }
      } finally {
        await context.close();
      }
    });
  });

  describe(`a tap on the chalkboard (${kindName})`, () => {
    test("a tap on a word the board drew shows that word's card, titled by the word", async () => {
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

        // 1. the tap, by mouse or by finger, on the word's middle (on a phone, then "Open its card")
        const point = await findPiecePoint(page, `cell:${word.id}`);
        await tapAt(page, point, isPhone);
        await openPickedCard(page, isPhone);

        // 2. the word's card holds the cursor, and its title is the word, not a cell number
        const card = page.locator(`[data-board-item="cell:${word.id}"]`);
        await waitForShownCard(page, card, isPhone);
        assert.equal(await card.locator(".card-head strong").innerText(), `Word: ${word.text}`);
        const wordBox = isPhone ? card.locator(":focus") : card.locator("input").first();
        mkdirSync(path.join(REPO_ROOT, "temp", "chalkboard-tap"), {recursive: true});
        await page.screenshot({path: path.join(REPO_ROOT, "temp", "chalkboard-tap", `picked-${kindName}.png`)});
        // a notice at the panel's foot must not hide the word's box; a phone's panel takes no tap while it still comes in, so that move ends first
        const cover = await wordBox.evaluate(async (box) => {
          let covering = "";
          for (let frame = 0; frame < 120; frame += 1) {
            const rect = box.getBoundingClientRect();
            const hit = document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2);
            if (hit === box || box.contains(hit)) {
              return "";
            }
            covering = `${hit?.tagName}.${hit?.className} over ${box.tagName} at ${Math.round(rect.x)}, ${Math.round(rect.y)}`;
            await new Promise((resolve) => requestAnimationFrame(resolve));
          }
          return covering;
        });
        assert.equal(cover, "", "the word's box is in view and nothing covers it");
        assert.equal(await page.locator(".cell-card .card-head").filter({hasText: /^Cell \d/}).count(), 0, "no card is titled Cell N");

        // 3. a formula just added under the board holds the cursor at once: in its card on a desktop, in the box under the
        // board on a phone, so the person types without scrolling to find it
        await showView(page, isPhone);
        await page.getByRole("button", {name: "Add formula", exact: true}).click();
        if (isPhone) {
          await page.getByRole("textbox", {name: "Write the picked thing", exact: true}).and(page.locator(":focus")).waitFor({timeout: 10000});
        } else {
          const newCard = page.locator(".cell-card").last();
          await newCard.locator("textarea:focus").waitFor({timeout: 10000});
          assert.match(await newCard.locator(".card-head strong").innerText(), /^Formula/);
          // (defect) the formula's box showed only its LaTeX; it now has the formula drawn under it while it is typed
          await page.keyboard.type("\\frac{1}{2}");
          const preview = newCard.locator(".formula-preview");
          await preview.locator("mfrac").waitFor({timeout: 10000});
          const drawn = await preview.evaluate((element) => {
            const fraction = element.querySelector("mfrac").getBoundingClientRect();
            return {height: fraction.height, text: element.textContent};
          });
          assert.equal(drawn.text, "12", "the fraction's top and bottom are drawn, no backslash or brace is shown");
          assert.ok(drawn.height > 20, `the fraction stands as two rows, ${drawn.height} px tall`);
          // (defect) a matrix's entries were changed only inside its LaTeX; now each one is a box of a grid
          await newCard.getByRole("button", {name: /^Add Matrix 2 x 2 to /}).click();
          const grid = newCard.getByRole("group", {name: /, the matrix$/});
          await grid.getByRole("textbox", {name: /row 2 column 2$/}).fill("9");
          await grid.getByRole("button", {name: "+ Column", exact: true}).click();
          const written = await newCard.locator("textarea").first().inputValue();
          assert.match(written, /\\begin\{pmatrix\} 1 & 2 & 0 \\\\ 3 & 9 & 0 \\end\{pmatrix\}/, `the formula reads ${written}`);
          assert.equal(await grid.getByRole("textbox").count(), 6, "the grid shows 2 rows of 3 boxes");
        }
      } finally {
        await context.close();
      }
    });
  });
}
