// Drawing on the chalkboard with a mouse and a finger: a drag from a picked word's arrow handle to another word draws an
// arrow between the two, Remove takes the picked thing off the board, the face fades while a thing is picked, a picked
// arrow has a box a finger can hold, and the picked card's buttons are a finger's size on a touch screen.
// Run: node --test --test-timeout=900000 studio/tests/chalkboard_drawing.e2e.test.mjs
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
const VIEW_READY_LIMIT_MS = 90000;      // d2v builds a scene's timeline, then the chalkboard page draws it
const SAVE_LIMIT_MS = 60000;            // a save waits behind the server's board rebuilds
const SIZE_LIST = [["phone", devices["iPhone 13"]], ["desktop", {viewport: {width: 1440, height: 900}}]];
const BOARD_SCENE_INDEX = 1;            // the opening card is scene 1; "Add chalkboard" adds the board as scene 2
const FINGER_PX = 40;                   // the least size of a finger's target

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-chalk-drawing-e2e-"));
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

// Log in, make a project, add a chalkboard scene (the tool's example: ich, du, wir), and wait until the live view drew it.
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

// Give me the point of the page (CSS pixels) at the middle of the piece `pieceId` the board drew in the live view. A
// phone draws the board again when the View tab first shows, so the piece is awaited in the frame that is not loading.
async function findPiecePoint(page, pieceId) {
  const drawnFrame = 'iframe[title="Scene page"]:not(.loading)';
  await page.frameLocator(drawnFrame).locator(`[data-piece="${pieceId}"]`).first().waitFor({state: "attached", timeout: VIEW_READY_LIMIT_MS});
  const frame = page.locator(drawnFrame);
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

async function tapAt(page, point, isPhone) {
  if (isPhone) {
    await page.touchscreen.tap(point.x, point.y);
  } else {
    await page.mouse.click(point.x, point.y);
  }
}

// Pick the word `id` on the board by a tap on its chalk, and wait for the box round it.
async function pickWord(page, id, isPhone) {
  await tapAt(page, await findPiecePoint(page, `cell:${id}`), isPhone);
  await page.getByTestId("pick-box").waitFor({timeout: 10000});
}

for (const [kindName, options] of SIZE_LIST) {
  const isPhone = kindName === "phone";
  describe(`drawing on the board (${kindName})`, () => {
    test("a line drawn under the sentence is written with the sentence, in its animation defect", async () => {
      // Defect (round 21's B14): a line drawn under "ich + du = wir", which animation 2 writes, got a new animation 4 of
      // its own with two silent seconds. Fix: a line drawn at a word or a sentence is written right after it.
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Line under ${kindName}`, isPhone);
        const saving = waitForSavedBoard(page, (scene) => scene && (scene.data.drawings || []).length === 1);
        await page.getByRole("button", {name: "Draw a straight line"}).click();
        await page.getByTestId("draw-layer").waitFor();
        const sentence = await findPiecePoint(page, "sentence:sum");
        const start = [sentence.x - 40, sentence.y + 12];
        const end = [sentence.x + 40, sentence.y + 12];
        if (isPhone) {
          const session = await context.newCDPSession(page);
          await session.send("Input.dispatchTouchEvent", {type: "touchStart", touchPoints: [{x: start[0], y: start[1]}]});
          await session.send("Input.dispatchTouchEvent", {type: "touchMove", touchPoints: [{x: end[0], y: end[1]}]});
          await session.send("Input.dispatchTouchEvent", {type: "touchEnd", touchPoints: []});
        } else {
          await page.mouse.move(...start);
          await page.mouse.down();
          await page.mouse.move(...end, {steps: 4});
          await page.mouse.up();
        }
        const saved = await saving;
        const drawingId = saved.data.drawings[0].id;
        assert.equal(saved.animations.length, 3, "no animation of its own");
        const sentenceWrite = saved.animations.flatMap((animation) => animation.events || [])
          .find((event) => event.action === "write" && event.targets.includes("sum"));
        assert.deepEqual(sentenceWrite.targets.slice(sentenceWrite.targets.indexOf("sum"), sentenceWrite.targets.indexOf("sum") + 2),
                         ["sum", drawingId], `the line is written right after the sentence: ${JSON.stringify(saved.animations)}`);
      } finally {
        await context.close();
      }
    });

    test("a drag from the picked word's arrow handle to another word draws an arrow between the two defect", async () => {
      // Defect: a drag from one word to another ended as a tap and drew nothing, and the Arrow button joined the picked word
      // to the first other word of the list. Fix: the picked word has a round arrow handle; a drag from it to another word
      // draws the arrow between exactly those two, as one Undo step.
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Draw arrow ${kindName}`, isPhone);
        await pickWord(page, "ich", isPhone);
        const handle = await page.getByTestId("arrow-handle").boundingBox({timeout: 10000});
        assert.ok(handle.width >= FINGER_PX - 1 && handle.height >= FINGER_PX - 1, `the handle is a finger's size: ${JSON.stringify(handle)}`);
        const target = await findPiecePoint(page, "cell:du");
        const start = {x: handle.x + handle.width / 2, y: handle.y + handle.height / 2};
        const saving = waitForSavedBoard(page, (scene) => scene && (scene.data.arrows || []).some((arrow) => arrow.from === "ich" && arrow.to === "du"));
        await page.mouse.move(start.x, start.y);
        await page.mouse.down();
        for (let step = 1; step <= 10; step += 1) {
          await page.mouse.move(start.x + (target.x - start.x) * step / 10, start.y + (target.y - start.y) * step / 10);
        }
        await page.getByTestId("aim-target").waitFor({timeout: 5000});
        await page.mouse.up();
        const drawn = await saving;
        assert.deepEqual(drawn.data.arrows.map((arrow) => `${arrow.from}->${arrow.to}`), ["ich->wir", "du->wir", "ich->du"]);
        assert.match(await page.getByTestId("stage-line").innerText(), /^Arrow: ich to du picked/);

        const undoing = waitForSavedBoard(page, (scene) => scene && scene.data.arrows.length === 2);
        await page.getByRole("button", {name: "Undo the last change"}).click();
        await undoing;
      } finally {
        await context.close();
      }
    });

    test("Remove takes the picked word off the board with its arrows, and the face fades while it is picked defect", async () => {
      // Defect: a phone had no way to remove the thing picked on the board, and the face covered the board's lower part
      // while a thing was picked. Fix: a Remove button (under the board on a phone, in the Picked card on a desktop) and
      // the Delete key remove it as one Undo step; the face and the example note fade and let taps through.
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Remove ${kindName}`, isPhone);
        await pickWord(page, "du", isPhone);
        const avatar = page.locator(".avatar-wrap");
        if (await avatar.count()) {
          assert.equal(await avatar.evaluate((element) => getComputedStyle(element).opacity), "0.2", "the face fades while a thing is picked");
          assert.equal(await avatar.evaluate((element) => getComputedStyle(element).pointerEvents), "none", "a tap goes through the face");
        }
        const saving = waitForSavedBoard(page, (scene) => scene && !scene.data.cells.some((cell) => cell.id === "du"));
        if (isPhone) {
          const remove = page.getByRole("button", {name: "Remove Word: du", exact: true});
          const box = await remove.boundingBox();
          assert.ok(box.width >= FINGER_PX - 1 && box.height >= FINGER_PX - 1, `the Remove button is a finger's size: ${JSON.stringify(box)}`);
          await remove.click();
        } else {
          assert.match(await page.getByTestId("stage-line").innerText(), /Delete removes it\.$/);
          await page.getByRole("region", {name: "Picked on the board"}).getByRole("button", {name: "Remove", exact: true}).click();
        }
        const removed = await saving;
        assert.deepEqual(removed.data.arrows.map((arrow) => `${arrow.from}->${arrow.to}`), ["ich->wir"], "the word's arrow went with it");
        await page.getByText("Removed Word: du").first().waitFor({timeout: 10000});
      } finally {
        await context.close();
      }
    });

    test("the Picked card rings the picked word in the animation shown, in one press defect", async () => {
      // Defect: a word's ring was a colour in one panel and a `mark` action in another, and nothing on the picked word
      // drew it. Fix: "Ring it in animation N" on the Picked card adds the ring to the animation the stage shows.
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Ring ${kindName}`, isPhone);
        await pickWord(page, "wir", isPhone);
        if (isPhone) {
          await page.getByRole("button", {name: "Open its card", exact: true}).click();
        }
        const saving = waitForSavedBoard(page, (scene) => scene && scene.animations.some((animation) => (animation.events || [])
          .some((event) => event.action === "mark" && event.targets.includes("wir"))));
        await page.getByRole("region", {name: "Picked on the board"}).getByRole("button", {name: /^Ring it in animation \d+( \(after it is written\))?$/}).click();
        await saving;
        await page.getByRole("region", {name: "Picked on the board"}).getByRole("button", {name: /^Ringed in animation \d+: tap to take it away$/}).waitFor({timeout: 10000});
      } finally {
        await context.close();
      }
    });

    test("the Line and the Pen draw chalk on the board with a mouse or a finger, and the board draws it defect", async () => {
      // Defect: nothing on the board could be drawn by hand. Fix: the Line and Pen buttons under the board turn on a layer
      // over it; a drag draws a chalk line there, saved as a drawing, written by an animation, picked, and drawn by the board.
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Draw line ${kindName}`, isPhone);
        // the board grows while a drawing tool is on (the timeline folds away), so it is measured by the drawing layer
        // that lies over it, after the tool is on
        let frame = null;
        const measureBoard = async () => {
          await page.getByTestId("draw-layer").waitFor();
          await page.waitForFunction(() => {      // the stage has finished growing: two frames give the same size
            const box = document.querySelector('[data-testid="draw-layer"]').getBoundingClientRect();
            const same = window.lastDrawBox && window.lastDrawBox.width === box.width && window.lastDrawBox.height === box.height;
            window.lastDrawBox = {width: box.width, height: box.height};
            return same;
          }, null, {polling: "raf", timeout: 10000});
          frame = await page.getByTestId("draw-layer").boundingBox();
        };
        const dragAcross = async (pointList) => {
          if (isPhone) {
            // a finger's drag: touch pointer events through the page's own CDP session
            const session = await context.newCDPSession(page);
            const touch = (type, [x, y]) => session.send("Input.dispatchTouchEvent", {type, touchPoints: type === "touchEnd" ? [] : [{x, y}]});
            await touch("touchStart", pointList[0]);
            for (const point of pointList.slice(1)) {
              await touch("touchMove", point);
            }
            await touch("touchEnd", pointList.at(-1));
            return;
          }
          await page.mouse.move(...pointList[0]);
          await page.mouse.down();
          for (const point of pointList.slice(1)) {
            await page.mouse.move(...point);
          }
          await page.mouse.up();
        };
        const at = (fx, fy) => [frame.x + frame.width * fx, frame.y + frame.height * fy];

        let saving = waitForSavedBoard(page, (scene) => scene && (scene.data.drawings || []).length === 1);
        await page.getByRole("button", {name: "Draw a straight line"}).click();
        await measureBoard();
        await dragAcross([at(0.2, 0.8), at(0.4, 0.82), at(0.7, 0.85)]);
        let saved = await saving;
        assert.equal(saved.data.drawings[0].points.length, 2, "a line keeps its two ends");
        assert.ok(Math.abs(saved.data.drawings[0].points[0][0] - 0.2) < 0.02 && Math.abs(saved.data.drawings[0].points[1][0] - 0.7) < 0.02,
                  `the line's ends are where the drag went: ${JSON.stringify(saved.data.drawings[0].points)}`);
        await page.getByText(/^Line 1 picked/).waitFor({timeout: 10000});
        await page.locator('iframe[title="Scene page"]').evaluate((element) => new Promise((resolve, reject) => {
          const limit = Date.now() + 30000;
          const look = () => {
            const drawn = element.contentDocument && element.contentDocument.querySelector('[data-piece="drawing:drawing"]');
            if (drawn) {
              resolve();
            } else if (Date.now() > limit) {
              reject(new Error("the board drew no drawing:drawing piece"));
            } else {
              requestAnimationFrame(look);
            }
          };
          look();
        }));

        saving = waitForSavedBoard(page, (scene) => scene && (scene.data.drawings || []).length === 2);
        await page.getByRole("button", {name: "Draw with the chalk"}).click();
        await measureBoard();
        await page.evaluate(() => {
          window.drawLog = [];
          for (const type of ["pointerdown", "pointermove", "pointerup", "pointercancel"]) {
            document.addEventListener(type, (event) => window.drawLog.push(`${type}:${event.target.getAttribute("aria-label") || event.target.className} at ${Math.round(event.clientY)} `
                + `(layer ${JSON.stringify(document.querySelector('[data-testid="draw-layer"]')?.getBoundingClientRect().toJSON())})`), true);
          }
        });
        await dragAcross(Array.from({length: 30}, (_, step) => at(0.2 + step * 0.015, 0.7 + 0.05 * Math.sin(step / 3))));
        saved = await saving.catch(async (error) => {
          const log = await page.evaluate(() => [...new Set(window.drawLog)].join(", "));
          throw new Error(`no second drawing was saved; the line under the board says: ${await page.getByTestId("stage-line").textContent()}; `
                          + `the pointer events were: ${log}`, {cause: error});
        });
        assert.ok(saved.data.drawings[1].points.length > 2 && saved.data.drawings[1].points.length <= 40, "a pen stroke keeps its path");
      } finally {
        await context.close();
      }
    });

    test("Underline it puts a chalk line under the picked word, and a chalk is chosen by its swatch defect", async () => {
      // Defect: a word had no underline, and a chalk colour was a menu of colour words. Fix: "Underline it" on the Picked
      // card, and round swatches in the chalk boxes of the chalkboard's form, the chosen one ringed.
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Underline ${kindName}`, isPhone);
        await pickWord(page, "ich", isPhone);
        if (isPhone) {
          await page.getByRole("button", {name: "Open its card", exact: true}).click();
        }
        let saving = waitForSavedBoard(page, (scene) => scene && scene.data.cells.find((cell) => cell.id === "ich").underline === "yellow");
        await page.getByRole("region", {name: "Picked on the board"}).getByRole("button", {name: "Underline it"}).click();
        await saving;
        const card = page.locator('[data-board-item="cell:ich"]');
        const swatches = card.getByRole("radiogroup", {name: "Word 1 chalk", exact: true});
        saving = waitForSavedBoard(page, (scene) => scene && scene.data.cells.find((cell) => cell.id === "ich").colour === "pink");
        await swatches.getByRole("radio", {name: "pink", exact: true}).click();
        await saving;
        assert.equal(await swatches.getByRole("radio", {name: "pink", exact: true}).getAttribute("aria-checked"), "true");
        const box = await swatches.getByRole("radio", {name: "pink", exact: true}).boundingBox();
        assert.ok(box.width >= (isPhone ? FINGER_PX - 1 : 24), `a swatch is a finger's size on a touch screen: ${JSON.stringify(box)}`);
      } finally {
        await context.close();
      }
    });

    test("a picked arrow's box is a finger's size, and the picked card's buttons are too on a touch screen defect", async () => {
      // Defect: a picked arrow's box was the tight box of its strokes, a few pixels across, and the Picked card's buttons
      // were 26 px tall on a touch screen. Fix: an arrow's box is at least 40 screen pixels each way round its middle, and
      // every button of the chalkboard's form is at least 40 px tall under a finger.
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Arrow box ${kindName}`, isPhone);
        await tapAt(page, await findPiecePoint(page, "arrow:du->wir"), isPhone);
        await page.getByText(/^Arrow: du to wir picked/).waitFor({timeout: 10000});
        const box = await page.getByTestId("pick-box").boundingBox();
        assert.ok(box.width >= FINGER_PX && box.height >= FINGER_PX, `the arrow's box is a finger's size: ${JSON.stringify(box)}`);
        if (isPhone) {
          await page.getByRole("button", {name: "Open its card", exact: true}).click();
          const goTo = await page.getByRole("button", {name: "Go to its card", exact: true}).boundingBox();
          assert.ok(goTo.height >= FINGER_PX - 1, `"Go to its card" is a finger's size: ${JSON.stringify(goTo)}`);
        }
      } finally {
        await context.close();
      }
    });

    test("a tap inside the axes of a picked drawn diagram adds a point where it lands defect", async () => {
      // Defect: a tap on a picked drawn diagram only picked it again; a point was added only by typing its two numbers in
      // the diagram's card. Fix: the board page marks the area between the axes with their numbers, and a tap there adds
      // a point at the numbers under the finger, as one Undo step "Point added".
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        await openBoard(page, `Plot point ${kindName}`, isPhone);
        let saved = waitForSavedBoard(page, (scene) => scene && (scene.data.cells || []).some((cell) => cell.plot));
        await page.getByRole("button", {name: "Add drawn diagram", exact: true}).click();
        const plotId = (await saved).data.cells.find((cell) => cell.plot).id;
        await showView(page, isPhone);
        await page.getByTestId("pick-box").waitFor({timeout: 10000});
        // the screen point where the diagram's numbers are (2, 3)
        const drawnFrame = page.locator('iframe[title="Scene page"]:not(.loading)');
        await page.frameLocator('iframe[title="Scene page"]:not(.loading)').locator(`[data-piece="cell:${plotId}"] [data-axes]`)
          .waitFor({state: "attached", timeout: VIEW_READY_LIMIT_MS});
        const frameBox = await drawnFrame.boundingBox();
        const inner = await drawnFrame.evaluate((element, piece) => {
          const area = element.contentDocument.querySelector(`[data-piece="${piece}"] [data-axes]`);
          const box = area.getBoundingClientRect();
          return {width: element.contentWindow.innerWidth, box: {x: box.x, y: box.y, width: box.width, height: box.height},
                  axes: JSON.parse(area.getAttribute("data-axes"))};
        }, `cell:${plotId}`);
        const scale = frameBox.width / inner.width;
        const share = {x: (2 - inner.axes.x[0]) / (inner.axes.x[1] - inner.axes.x[0]), y: (inner.axes.y[1] - 3) / (inner.axes.y[1] - inner.axes.y[0])};
        const point = {x: frameBox.x + (inner.box.x + share.x * inner.box.width) * scale, y: frameBox.y + (inner.box.y + share.y * inner.box.height) * scale};
        saved = waitForSavedBoard(page, (scene) => scene && (scene.data.cells.find((cell) => cell.id === plotId).plot.points || []).length === 1);
        await tapAt(page, point, isPhone);
        const plot = (await saved).data.cells.find((cell) => cell.id === plotId).plot;
        assert.deepEqual(plot.points, [{at: [2, 3]}], "the point stands at the numbers under the tap");
        assert.deepEqual([plot.x, plot.y], [inner.axes.x, inner.axes.y], "the axes keep the ranges they were drawn with");
        await page.locator(".undo-notice").getByText(/^Point added\./).waitFor({timeout: 10000});
      } finally {
        await context.close();
      }
    });
  });
}
