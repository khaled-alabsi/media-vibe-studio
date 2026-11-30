// A ready-made diagram that lists names and numbers together (a pie chart's shares, a bar chart's bars) shows one row for each
// share: its name box, its number box and its buttons side by side, and one "+ Add" that adds a name and a number together.
// Each change is saved into the two lists the board reads, at the right place, and is one Undo step. Nothing here calls a model.
// Run: node --test --test-timeout=900000 studio/tests/diagram_pairs.e2e.test.mjs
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
const SAME_ROW_PX = 8;                  // two boxes of one row have their middles this close
const NAME_BOX_MIN_PX = 70;             // a name box on a phone is wide enough to read a short name
const DESKTOP = {viewport: {width: 1440, height: 900}};
const PHONE = devices["iPhone 13"];     // a phone's screen, touch and pixel ratio, never a narrow desktop window

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-diagram-pairs-e2e-"));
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

// Give me the first ready-made diagram of the saved project's scenes, or undefined.
function findChart(sceneList) {
  for (const scene of sceneList || []) {
    const cell = ((scene.data || {}).cells || []).find((candidate) => candidate.chart);
    if (cell) {
      return cell.chart;
    }
  }
  return undefined;
}

// Give me the wait for the page's save of the project once its diagram satisfies `isDone`. Start it before the change.
function waitForSave(page, isDone) {
  return page.waitForResponse((response) => {
    if (response.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(response.url()).pathname)) {
      return false;
    }
    const chart = findChart(JSON.parse(response.request().postData() || "{}").scenes);
    return chart !== undefined && isDone(chart);
  });
}

// Log in, start a project on an empty chalkboard, add a ready-made diagram, pick the pie chart and give me the page once its
// card shows the shares. `folder` is the name the server saves the project under.
async function openPieCard(options, name, isPhone) {
  const context = await browser.newContext(options);
  const page = await context.newPage();
  page.setDefaultTimeout(STEP_LIMIT_MS);
  page.on("pageerror", (error) => { throw error; });
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill(name);
  const press = (button) => (isPhone ? button.tap() : button.click());
  await press(page.getByRole("button", {name: "Start with a chalkboard"}));
  await page.getByTestId("frame").waitFor({timeout: BOARD_DRAWN_LIMIT_MS});
  await page.locator(".frame-note").getByText("The board is empty", {exact: false}).waitFor({timeout: BOARD_DRAWN_LIMIT_MS});
  const panelTab = (tabName) => page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: tabName});
  if (isPhone && await panelTab("View").isVisible()) {
    await press(panelTab("View"));
  }
  await press(page.getByRole("button", {name: "Add ready-made diagram", exact: true}));
  if (isPhone && await panelTab("Details").isVisible()) {
    await press(panelTab("Details"));
  }
  const kindGrid = page.getByRole("radiogroup", {name: "Ready-made diagram 1 kind"});
  await kindGrid.waitFor();
  await press(kindGrid.getByRole("radio", {name: "Pie chart"}));
  await page.getByRole("textbox", {name: "Names 3", exact: true}).waitFor();
  return {context, page, press, folder: name.toLowerCase().replace(/[^a-z0-9]+/g, "-")};
}

for (const [kindName, options] of [["desktop 1440 x 900 with a mouse", DESKTOP], ["iPhone 13 with a finger", PHONE]]) {
  const isPhone = options === PHONE;
  describe(`a pie chart's shares on ${kindName}`, () => {
    test("each share is one row, a change saves at its place, Remove takes the name and the number, and each is one Undo step defect", async () => {
      // Defect: a pie's names were one list and its numbers another list 230 px lower, each item with its own three buttons, so
      // changing share B from 30 to 35 meant finding "Numbers 2" far below the names. Fix: one row for each share (its name box,
      // its number box and its buttons), one "+ Add" for a new share; the project still saves the two lists.
      const {context, page, press, folder} = await openPieCard(options, `Pie rows ${isPhone ? "phone" : "desktop"}`, isPhone);
      const nameBox = (place) => page.getByRole("textbox", {name: `Names ${place}`, exact: true});
      const numberBox = (place) => page.getByRole("spinbutton", {name: `Numbers ${place}`, exact: true});
      const readSaved = async () => findChart((await (await context.request.get(`${serverUrl}/api/projects/${folder}`)).json()).scenes);
      try {
        // 1. every share's name and number stand in one row, the remove button after them
        for (const place of [1, 2, 3]) {
          const [name, number] = await Promise.all([nameBox(place).boundingBox(), numberBox(place).boundingBox()]);
          assert.ok(Math.abs((name.y + name.height / 2) - (number.y + number.height / 2)) <= SAME_ROW_PX,
                    `share ${place}: the name box is at ${Math.round(name.y)} px and the number box at ${Math.round(number.y)} px, not in one row`);
          const remove = await page.getByRole("button", {name: `Remove share ${place}`, exact: true}).boundingBox();
          assert.ok(Math.abs((name.y + name.height / 2) - (remove.y + remove.height / 2)) <= SAME_ROW_PX, `share ${place}: the remove button is in the row`);
          assert.ok(number.x >= name.x + name.width - 1 && remove.x >= number.x + number.width - 1, `share ${place}: name, then number, then remove, from left to right`);
          assert.ok(name.width >= NAME_BOX_MIN_PX, `share ${place}: the name box is ${Math.round(name.width)} px wide`);
        }
        assert.equal(await page.getByRole("button", {name: "Remove Names 1", exact: true}).count(), 0, "no remove button of a names list of its own");
        assert.equal(await page.getByRole("button", {name: "Remove Numbers 1", exact: true}).count(), 0, "no remove button of a numbers list of its own");
        await expectNoSidewaysOverflow(page, "the pie chart's card");

        // 2. a number changed in row 2 is saved at place 2 of the numbers, the names stay as they were
        let saved = waitForSave(page, (chart) => chart.values.join() === "50,35,20");
        await numberBox(2).fill("35");
        await saved;
        let chart = await readSaved();
        assert.deepEqual([chart.names, chart.values], [["A", "B", "C"], [50, 35, 20]]);

        // 3. a name changed in row 3 is saved at place 3 of the names
        saved = waitForSave(page, (chart) => chart.names.join() === "A,B,Hats");
        await nameBox(3).fill("Hats");
        await saved;
        chart = await readSaved();
        assert.deepEqual([chart.names, chart.values], [["A", "B", "Hats"], [50, 35, 20]]);

        // 4. a new share adds a name and a number together, and one Undo takes both back
        saved = waitForSave(page, (chart) => chart.names.length === 4 && chart.values.length === 4);
        await press(page.getByRole("button", {name: "Add share", exact: true}));
        await saved;
        chart = await readSaved();
        assert.equal(chart.names.length, 4, "the new share has a name");
        assert.equal(chart.values.length, 4, "the new share has a number");
        assert.deepEqual(chart.names.slice(0, 3), ["A", "B", "Hats"]);
        assert.deepEqual(chart.values.slice(0, 3), [50, 35, 20]);
        await nameBox(4).waitFor();
        saved = waitForSave(page, (chart) => chart.names.length === 3 && chart.values.length === 3);
        await press(page.getByRole("button", {name: "Undo the last change"}));
        await saved;

        // 5. Remove in row 2 takes the name B and the number 35, and one Undo brings both back
        saved = waitForSave(page, (chart) => chart.names.join() === "A,Hats" && chart.values.join() === "50,20");
        await press(page.getByRole("button", {name: "Remove share 2", exact: true}));
        await saved;
        chart = await readSaved();
        assert.deepEqual([chart.names, chart.values], [["A", "Hats"], [50, 20]]);
        saved = waitForSave(page, (chart) => chart.names.length === 3 && chart.values.length === 3);
        await press(page.getByRole("button", {name: "Undo the last change"}));
        await saved;
        chart = await readSaved();
        assert.deepEqual([chart.names, chart.values], [["A", "B", "Hats"], [50, 35, 20]]);

        // 6. Move down in row 1 swaps the two names and the two numbers together
        saved = waitForSave(page, (chart) => chart.names.join() === "B,A,Hats" && chart.values.join() === "35,50,20");
        await press(page.getByRole("button", {name: "Move share 1 down", exact: true}));
        await saved;
        chart = await readSaved();
        assert.deepEqual([chart.names, chart.values], [["B", "A", "Hats"], [35, 50, 20]]);
      } finally {
        await context.close();
      }
    });
  });
}
