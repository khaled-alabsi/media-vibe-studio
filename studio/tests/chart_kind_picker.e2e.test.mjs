// A ready-made diagram's card chooses its kind from a grid of small drawings, each with its plain name under it, with a mouse on
// a desktop and with a finger on a phone, and with the keyboard; the choice reaches the saved project, and the card never needs a
// sideways scroll from 320 to 1440 px.
// Run: node --test --test-timeout=900000 studio/tests/chart_kind_picker.e2e.test.mjs
// MVS_PAGE_DIR serves another build of the page (an old one, to see the test fail there); MVS_KEEP_BUILT_PAGE=1 skips the build.
// MVS_SHOT_DIR=<folder> saves a picture of the picker at 390 and 1440 px, in the light and the dark scheme, into that folder.
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const CONTRACT = JSON.parse(readFileSync(path.join(REPO_ROOT, "renderer_web/templates/chalkboard.contract.json"), "utf8"));
const KIND_LIST = CONTRACT.data_schema.properties.cells.items.properties.chart.properties.kind.enum;
const KIND_NAMES = {
  bar_chart: "Bar chart", histogram: "Histogram", pie_chart: "Pie chart", line_chart: "Line chart",
  scatter_clusters: "Groups of points", regression: "Points and a best-fit line", classes: "Two classes split by a line",
  number_line: "Number line", unit_circle: "Unit circle", venn: "Venn diagram", network: "Network of dots and lines",
  triangle: "Triangle", normal_curve: "Bell curve", vectors: "Arrows from the origin", point_3d: "A point in 3D",
};
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const SAVE_LIMIT_MS = 30000;
const SIZE_LIST = [["phone", devices["iPhone 13"]], ["desktop", {viewport: {width: 1440, height: 900}}]];
const BOARD_SCENE_INDEX = 1;            // the opening card is scene 1; "Add chalkboard" adds the board as scene 2
const GROUP_NAME = "Ready-made diagram 1 kind";

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-kind-picker-e2e-"));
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

// Give me the next saved project whose board scene `isWanted(scene)` accepts, as the page sent it to the server.
function waitForSavedBoard(page, isWanted) {
  return page.waitForResponse((answer) => {
    if (answer.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)) {
      return false;
    }
    const project = JSON.parse(answer.request().postData() || "{}");
    return isWanted((project.scenes || [])[BOARD_SCENE_INDEX], project);
  }, {timeout: SAVE_LIMIT_MS}).then((answer) => JSON.parse(answer.request().postData()));
}

// Log in, make a project, add a chalkboard scene, then a ready-made diagram from the row under the board; leave its card open.
async function openDiagramCard(page, name, isPhone) {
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
  const boardSaved = waitForSavedBoard(page, (scene) => Boolean(scene));
  await page.getByRole("button", {name: "Add chalkboard"}).click();
  await boardSaved;
  const saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((cell) => cell.chart));
  await showPanel(page, isPhone, "View");
  await page.getByRole("button", {name: "Add ready-made diagram", exact: true}).click();
  const project = await saved;
  await showPanel(page, isPhone, "Details");
  return project.scenes[BOARD_SCENE_INDEX].data.cells.find((cell) => cell.chart);
}

async function showPanel(page, isPhone, tabName) {
  if (isPhone) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: tabName}).click();
  }
}

// Give me the picker's group, with the card's own tab ("Tool") shown when the card has tabs.
async function findKindGroup(page) {
  const toolTab = page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Tool"});
  if (await toolTab.isVisible() && (await toolTab.getAttribute("aria-selected")) !== "true") {
    await toolTab.click();
  }
  const group = page.getByRole("radiogroup", {name: GROUP_NAME, exact: true});
  await group.waitFor({timeout: 20000});
  return group;
}

// Give me the saved diagram's kind, read from the server's copy of the project.
async function readSavedKind(context, folder) {
  const project = await (await context.request.get(`${serverUrl}/api/projects/${folder}`)).json();
  return project.scenes[BOARD_SCENE_INDEX].data.cells.find((cell) => cell.chart).chart.kind;
}

for (const [kindName, options] of SIZE_LIST) {
  describe(`the kind picker of a ready-made diagram (${kindName})`, () => {
    test("each kind is a button with its drawing and name; a pick, a tap or the keyboard changes the saved kind defect", async () => {
      // Defect: a diagram's kind was a plain dropdown of names, so a teacher could not see what a "Network of dots and lines" or a
      // "Bell curve" looks like before choosing it.
      // Fix: a grid of buttons, each a small drawing with its plain name under it, chosen by mouse, finger or keyboard.
      const isPhone = kindName === "phone";
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      try {
        const cell = await openDiagramCard(page, `Picker ${kindName}`, isPhone);
        assert.equal(cell.chart.kind, "bar_chart", "a new ready-made diagram starts as a bar chart");
        const group = await findKindGroup(page);
        const radioList = group.getByRole("radio");

        // 1. one choice for each kind of the contract, in its order, each named, drawn and at least 40 px tall
        assert.equal(await radioList.count(), KIND_LIST.length, "one choice for each kind the contract names");
        assert.deepEqual(await radioList.evaluateAll((list) => list.map((item) => item.textContent.trim())), KIND_LIST.map((kind) => KIND_NAMES[kind]),
                         "each choice shows its plain name, in the contract's order");
        const boxList = await radioList.evaluateAll((list) => list.map((item) => {
          const box = item.getBoundingClientRect();
          const drawing = item.querySelector("svg.kind-drawing");
          const drawn = drawing ? drawing.getBoundingClientRect() : null;
          return {height: box.height, drawingWidth: drawn ? drawn.width : 0, drawingHeight: drawn ? drawn.height : 0,
                  shapes: drawing ? drawing.children.length : 0, name: item.textContent.trim()};
        }));
        for (const box of boxList) {
          assert.ok(box.height >= 40, `${box.name} is ${box.height} px tall, under the 40 px a finger needs`);
          assert.ok(box.drawingWidth >= 40 && box.drawingHeight >= 24 && box.shapes >= 2, `${box.name} shows a drawing: ${JSON.stringify(box)}`);
        }

        // 2. the bar chart is the chosen one, marked by a tick as well as by colour; the others carry no tick
        assert.equal(await group.getByRole("radio", {name: "Bar chart", exact: true}).getAttribute("aria-checked"), "true");
        assert.equal(await group.locator('[aria-checked="true"]').count(), 1, "one choice is chosen");
        assert.equal(await group.locator('[aria-checked="true"] .kind-mark').count(), 1, "the chosen one carries a tick");
        assert.equal(await group.locator(".kind-mark").count(), 1, "no other choice carries one");
        assert.equal(await radioList.evaluateAll((list) => list.filter((item) => item.tabIndex === 0).length), 1, "one tab stop for the whole group");

        // 3. a tap or a click on "Pie chart" saves that kind, with the diagram's own settings for it, and notes an Undo step
        let saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((item) => item.chart && item.chart.kind === "pie_chart"));
        const pie = group.getByRole("radio", {name: "Pie chart", exact: true});
        if (isPhone) {
          await pie.tap();
        } else {
          await pie.click();
        }
        const board = (await saved).scenes[BOARD_SCENE_INDEX];
        assert.equal(board.data.cells.find((item) => item.chart).chart.kind, "pie_chart");
        assert.equal(await readSavedKind(context, `picker-${kindName}`), "pie_chart", "the server holds the picked kind");
        assert.equal(await pie.getAttribute("aria-checked"), "true");
        assert.equal(await group.getByRole("radio", {name: "Bar chart", exact: true}).getAttribute("aria-checked"), "false");
        assert.match(await page.locator(".undo-notice").innerText(), /^Ready-made diagram 1 kind changed\./, "a pick is its own Undo step");

        // 4. the keyboard: an arrow moves to the next choice without changing anything, Space picks it
        await pie.focus();
        await page.keyboard.press("ArrowRight");
        assert.equal(await page.evaluate(() => document.activeElement.textContent.trim()), "Line chart", "the right arrow moves to the next kind");
        assert.equal(await pie.getAttribute("aria-checked"), "true", "moving does not change the diagram yet");
        saved = waitForSavedBoard(page, (scene) => scene && scene.data.cells.some((item) => item.chart && item.chart.kind === "line_chart"));
        await page.keyboard.press("Space");
        await saved;
        assert.equal(await readSavedKind(context, `picker-${kindName}`), "line_chart", "Space picks the kind the arrow reached");
        await page.keyboard.press("ArrowLeft");
        await page.keyboard.press("ArrowLeft");
        await page.keyboard.press("ArrowLeft");
        assert.equal(await page.evaluate(() => document.activeElement.textContent.trim()), "Bar chart", "three arrows left reach the first kind");
        await page.keyboard.press("ArrowLeft");
        assert.equal(await page.evaluate(() => document.activeElement.textContent.trim()), "A point in 3D", "the left arrow goes round to the last kind");
        await page.keyboard.press("Home");
        assert.equal(await page.evaluate(() => document.activeElement.textContent.trim()), "Bar chart", "Home reaches the first kind");
        await page.keyboard.press("End");
        assert.equal(await page.evaluate(() => document.activeElement.textContent.trim()), "A point in 3D", "End reaches the last kind");
      } finally {
        await context.close();
      }
    });
  });
}

describe("the kind picker's layout", () => {
  test("the card needs no sideways scroll at 320, 390 and 1440 px, in both colour schemes defect", async () => {
    // Defect: a grid of 15 drawings with names under them is the widest thing a diagram's card can hold; a fixed column count
    // would push the page sideways on a small phone.
    // Fix: the grid takes as many columns as fit, down to two at 320 px.
    const context = await browser.newContext({viewport: {width: 1440, height: 900}});
    const page = await context.newPage();
    page.on("pageerror", (error) => { throw error; });
    try {
      await openDiagramCard(page, "Picker widths", false);
      for (const width of [1440, 390, 320]) {
        await page.setViewportSize({width, height: width < 800 ? 800 : 900});
        const isNarrow = width <= 820;
        await showPanel(page, isNarrow, "Details");
        const group = await findKindGroup(page);
        for (const scheme of ["light", "dark"]) {
          await page.emulateMedia({colorScheme: scheme});
          await group.scrollIntoViewIfNeeded();
          await expectNoSidewaysOverflow(page, `${width} px, ${scheme}`);
          const inside = await group.evaluate((element) => {
            const frame = element.getBoundingClientRect();
            return [...element.querySelectorAll('[role="radio"]')].every((item) => {
              const box = item.getBoundingClientRect();
              return box.left >= frame.left - 1 && box.right <= frame.right + 1 && item.scrollWidth <= item.clientWidth + 1;
            });
          });
          assert.ok(inside, `${width} px, ${scheme}: every choice and its name stay inside the group`);
          if (process.env.MVS_SHOT_DIR && width !== 320) {
            mkdirSync(process.env.MVS_SHOT_DIR, {recursive: true});
            await page.screenshot({path: path.join(process.env.MVS_SHOT_DIR, `picker-${width}-${scheme}.png`)});
          }
        }
      }
    } finally {
      await context.close();
    }
  });
});
