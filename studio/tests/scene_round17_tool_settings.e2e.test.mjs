// Round 17's settings of seven tools (chalkboard, matrix, scatter, physics, graph walk, venn, unit chart), each checked in a real browser at 1440 px and on a
// 375 px phone with touch: every new setting stands in the tool's form under a plain title, a change of a box is saved into the scene's data under the key
// the page reads, a colour box offers the look's colours and a colour of the teacher's own, the chalkboard's look and writing settings stand in its own form,
// and an action that moves has its two timing boxes, "How long it takes" and "Gap between the parts". Screenshots go to temp/scene-round17-tool-settings/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round17_tool_settings.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, or MVS_PAGE_DIR=<folder of another build> to serve that build (to see a test
// fail on the older page: temp/round17-old-page/).
import {after, afterEach, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {appendFileSync, mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";
import {openMoreSettings} from "./open_settings.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round17-tool-settings");
const READY_LIMIT_MS = 180000;
const SEEN_LIMIT_MS = 30000;
const SAVE_LIMIT_MS = 60000;
const SIZE_LIST = [
  {name: "desktop", width: 1440, options: {viewport: {width: 1440, height: 900}}},
  {name: "phone", width: 375, options: {...devices["iPhone 13"], viewport: {width: 375, height: 800}}},
];

// What each tool's form must show, by the titles a teacher reads: the new boxes of the tool, then the one box the test changes and the key it saves.
const TOOL_LIST = [
  {
    tool: "matrix",
    titles: ["Colour of each corner", "Size of the dots", "Grid lines", "Show the axis words", "Size of a lit item", "Size of the words"],
    change: {title: "Size of the words", value: "large", saved: (data) => data.text_size === "large"},
    last: "Size of the words",
  },
  {
    tool: "scatter",
    titles: ["Show the group names", "Size of the words", "Look of the plot", "Size of a dot", "Show the grid lines", "Numbers on the axes", "Width of the lines",
             "Style of the lines", "Colour of the trend line", "Colour of the bell curve", "Fill under the bell curve"],
    change: {title: "Size of a dot", value: "20", saved: (data) => data.look.dot_size === 20},
    last: "Fill under the bell curve",
  },
  {
    tool: "physics",
    titles: ["Strength of gravity", "Air drag", "Walls at the sides", "Floor", "Speed of the motion", "Size of the labels", "Pendulum strings", "Size of the words"],
    change: {title: "Size of the words", value: "small", saved: (data) => data.text_size === "small"},
    last: "Size of the words",
  },
  {
    tool: "graph_walk",
    titles: ["Lines have arrow heads", "Name of the waiting list", "Line under the name", "Colour of the current node", "Colour of visited nodes",
             "Colour of the nodes found", "Speed of the walk", "Size of the words"],
    change: {title: "Name of the waiting list", value: "To do", saved: (data) => data.frontier_title === "To do"},
    last: "Size of the words",
  },
  {
    tool: "venn",
    titles: ["Strength of the circles' fill", "Colour of the lit part", "Strength of the lit part", "Names of the circles", "Look of the things", "Size of the words"],
    change: {title: "Look of the things", value: "plain", saved: (data) => data.item_look === "plain"},
    last: "Size of the words",
  },
  {
    tool: "unit_chart", edit: (scene) => { scene.data = {total: 20, icon: "dot", columns: 5, groups: [{id: "in", count: 12, style: "primary", label: "In"}]}; },
    titles: ["Show the legend", "Counts in the legend", "Largest size of an icon", "Space between the icons", "Colour of empty icons", "Order of filling", "Size of the words"],
    change: {title: "Order of filling", value: "columns", saved: (data) => data.fill_order === "columns"},
    last: "Size of the words",
    name: "unit chart",
  },
];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let catalogue;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round17-"));
  return new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    const limit = setTimeout(() => reject(new Error("the studio printed no ready line")), READY_LIMIT_MS);
    let errorText = "";
    serverProcess.stderr.on("data", (chunk) => { errorText += chunk; appendFileSync(path.join(SHOT_DIR, "server-errors.log"), chunk); });
    serverProcess.on("exit", (code) => reject(new Error(`the studio ended with ${code}: ${errorText}`)));
    serverProcess.stdout.on("data", (chunk) => {
      const match = String(chunk).match(/Media Vibe Studio on (http:\/\/[^/]+)\//);
      if (match) {
        clearTimeout(limit);
        resolve(match[1]);
      }
    });
  });
}

before(async () => {
  if (!process.env.MVS_KEEP_BUILT_PAGE && !process.env.MVS_PAGE_DIR) {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  mkdirSync(SHOT_DIR, {recursive: true});
  serverUrl = await startStudio();
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  if (projectsDir) {
    rmSync(projectsDir, {recursive: true, force: true});
  }
});

async function logIn(page) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
}

// Make a project of `kind` ("long" or "short") through the API and give me its folder; `edit` changes the project before it is saved.
async function makeProject(page, name, kind, edit) {
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name, kind}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  edit(project);
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  return made.folder;
}

async function openProject(page, folder) {
  await openMoreSettings(page);
  await page.goto(`${serverUrl}/#/project/${folder}`);
  await page.reload();
  await page.getByRole("button", {name: "All projects"}).waitFor();
}

function findTool(name) {
  return catalogue.templates.find((entry) => entry.name === name);
}

// Give me the wait for the page's save of the project once its first scene satisfies `isDone`; it gives the saved scene.
async function waitForSave(page, isDone) {
  const response = await page.waitForResponse((answer) => {
    if (answer.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)) {
      return false;
    }
    return isDone(JSON.parse(answer.request().postData() || "{}").scenes[0]);
  }, {timeout: SAVE_LIMIT_MS});
  return JSON.parse(response.request().postData()).scenes[0];
}

// Make a project of one scene drawn with `toolName`, filled with the tool's own example, changed by `edit`.
function makeToolProject(page, name, toolName, edit) {
  return makeProject(page, name, "long", (project) => {
    const scene = model.buildSceneFromTemplate(findTool(toolName), "scene-1", name, project.resolution);
    if (edit) {
      edit(scene);
    }
    project.scenes = [scene];
  });
}

describe("the round 17 settings of seven tools", () => {
  before(async () => {
    const page = await browser.newPage();
    await logIn(page);
    catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
    await page.close();
  });

  for (const size of SIZE_LIST) {
    describe(`at ${size.width} px`, () => {
      let context;
      let page;
      let details;

      const showPanel = async (panelName) => {
        if (size.name === "phone") {
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: panelName}).click();
        }
      };
      const showPart = async (partName) => {
        await showPanel("Details");
        await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: partName}).click();
      };
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      // A test ends when the page has no request open, so the next test's page does not wait behind queued drawings.
      afterEach(async () => page.waitForLoadState("networkidle", {timeout: 120000}));

      for (const entry of TOOL_LIST) {
        const label = entry.name || entry.tool;
        test(`the ${label} form shows each new setting under a plain title, saves a change and reaches its last box by touch`, async () => {
          const folder = await makeToolProject(page, `${label} ${size.name}`, entry.tool, entry.edit);
          await openProject(page, folder);
          await showPart("Tool");
          const find = (title) => (title.startsWith("Look of the plot") || title === "Colour of each corner"
            ? details.getByRole("group", {name: title, exact: true}) : details.getByLabel(title, {exact: true}));
          await find(entry.titles[0]).first().waitFor({timeout: SEEN_LIMIT_MS});
          const missing = [];
          for (const title of entry.titles) {
            if ((await find(title).count()) < 1) {
              missing.push(title);
            }
          }
          assert.deepEqual(missing, [], `the ${label} form lacks boxes titled ${missing.join(", ")}`);
          const box = details.getByLabel(entry.change.title, {exact: true}).first();
          await box.scrollIntoViewIfNeeded();
          await shot(`${label.replace(" ", "-")}-form`);
          const saved = waitForSave(page, (scene) => entry.change.saved(scene.data));
          if ((await box.evaluate((element) => element.tagName)) === "SELECT") {
            await box.selectOption(entry.change.value);
          } else {
            await box.fill(entry.change.value);
            await box.blur();
          }
          assert.ok(entry.change.saved((await saved).data), `changing "${entry.change.title}" is saved under the key the page reads`);
          const lastBox = details.getByLabel(entry.last, {exact: true}).first();
          await lastBox.scrollIntoViewIfNeeded();
          const bounds = await lastBox.boundingBox();
          const viewport = page.viewportSize();
          assert.ok(bounds && bounds.y >= 0 && bounds.y + bounds.height <= viewport.height + 1, `the last box "${entry.last}" is inside the screen after scrolling to it`);
          await expectNoSidewaysOverflow(page, `the ${label} form`);
        });
      }

      test("a colour box offers the look's colours and a colour of the teacher's own, and saves either", async () => {
        const folder = await makeToolProject(page, `Colours ${size.name}`, "scatter");
        await openProject(page, folder);
        await showPart("Tool");
        const box = details.getByRole("radiogroup", {name: "Colour of the trend line", exact: true});     // swatches in the look's colours
        await box.waitFor({timeout: SEEN_LIMIT_MS});
        const options = await box.getByRole("radio").evaluateAll((list) => list.map((swatch) => swatch.getAttribute("aria-label")));
        assert.ok(options.includes("Green") && options.includes("A colour of my own"), `the colour box offers the look's colours and one of its own: ${options}`);
        const named = waitForSave(page, (scene) => scene.data.look?.trend_colour === "success");
        await box.getByRole("radio", {name: "Green", exact: true}).click();
        assert.equal((await named).data.look.trend_colour, "success", "a look colour is saved by its name");
        const own = waitForSave(page, (scene) => /^#[0-9a-f]{6}$/i.test(scene.data.look?.trend_colour || ""));
        await box.getByRole("radio", {name: "A colour of my own", exact: true}).click();
        assert.match((await own).data.look.trend_colour, /^#[0-9a-f]{6}$/i, "a colour of the teacher's own is saved as #rrggbb");
        await details.getByLabel(/own colour$/).first().waitFor({timeout: SEEN_LIMIT_MS});
        await shot("colour-box");
      });

      test("the chalkboard's own form holds the chalk and board settings, offers an own chalk colour and saves a change", async () => {
        const folder = await makeToolProject(page, `Chalk ${size.name}`, "chalkboard");
        await openProject(page, folder);
        await showPart("Tool");
        await details.getByText("The chalk and the look of the board").click();
        const titles = ["Colour of the board", "Size of the words", "Colour of the pointer", "Speed of the writing", "Thickness of the chalk",
                        "Camera move time", "Falling chalk dust"];
        const missing = [];
        for (const title of titles) {
          if ((await details.getByLabel(title, {exact: true}).count()) < 1) {
            missing.push(title);
          }
        }
        assert.deepEqual(missing, [], `the chalkboard form lacks boxes titled ${missing.join(", ")}`);
        const board = details.getByLabel("Colour of the board", {exact: true});
        await board.scrollIntoViewIfNeeded();
        await shot("chalkboard-look");
        const saved = waitForSave(page, (scene) => scene.data.board_colour === "black");
        await board.selectOption("black");
        assert.equal((await saved).data.board_colour, "black", "the board's colour is saved under the key the page reads");
        const pointer = details.getByLabel("Colour of the pointer", {exact: true});
        const options = await pointer.locator("option").evaluateAll((list) => list.map((option) => option.textContent));
        assert.ok(options.includes("A colour of my own"), `the pointer's colour box offers a colour of its own: ${options}`);
        const own = waitForSave(page, (scene) => /^#[0-9a-f]{6}$/i.test(scene.data.pointer_colour || ""));
        await pointer.selectOption({label: "A colour of my own"});
        assert.match((await own).data.pointer_colour, /^#[0-9a-f]{6}$/i, "a colour of the teacher's own is saved as #rrggbb");
        await expectNoSidewaysOverflow(page, "the chalkboard form");
      });

      test("an action that moves has its two timing boxes, and a typed time is saved on the action", async () => {
        const folder = await makeToolProject(page, `Timing ${size.name}`, "matrix");
        await openProject(page, folder);
        await showPart("Tool");
        const seconds = details.getByLabel(/^How long it takes of /).first();
        await seconds.waitFor({timeout: SEEN_LIMIT_MS});
        assert.ok((await details.getByLabel(/^Gap between the .* of /).count()) >= 1, "an action that brings in parts one by one has a gap box");
        const saved = waitForSave(page, (scene) => (scene.animations || []).some((animation) => (animation.events || []).some((event) => event.seconds === 2)));
        await seconds.fill("2");
        await seconds.blur();
        await saved;
        await shot("timing-boxes");
      });
    });
  }
});
