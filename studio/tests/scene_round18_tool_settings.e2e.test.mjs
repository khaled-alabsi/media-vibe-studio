// Round 18's settings of seven tools (gauge, funnel, heat map, sankey, pie, racing bars, bits), each checked in a real browser at 1280 px and on a 375 px
// phone with touch: every new setting stands in the tool's form under a plain title, the colour boxes offer the look's colours and a colour of the
// teacher's own, a change of a box is saved into the scene's data under the key the page reads, and the form's last box can be reached by touch.
// Screenshots go to temp/scene-round18-tool-settings/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round18_tool_settings.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, or MVS_PAGE_DIR=<folder of another build> to serve that build (to see a test
// fail on the older page: temp/round18-old-page/).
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round18-tool-settings");
const READY_LIMIT_MS = 180000;
const SEEN_LIMIT_MS = 30000;
const SAVE_LIMIT_MS = 60000;
const SIZE_LIST = [
  {name: "desktop", width: 1280, options: {viewport: {width: 1280, height: 800}}},
  {name: "phone", width: 375, options: {...devices["iPhone 13"], viewport: {width: 375, height: 800}}},
];

// What each tool's form must show, by the titles a teacher reads: the new boxes of the tool, then the one box the test changes and the key it saves.
const TOOL_LIST = [
  {
    tool: "gauge", edit: null,
    titles: ["Decimals of the number", "Size of the words", "Look of the dial", "Numbers on the scale", "Marks across the arc", "Shape of the dial",
             "Thickness of the arc", "Colour of the needle", "Number under the dial", "Caption under the dial", "Show the caption"],
    change: {title: "Marks across the arc", value: "many", saved: (data) => data.look.show_ticks === "many"},
    last: "Show the caption",
  },
  {
    tool: "gauge", edit: (scene) => { scene.data = {kind: "bars", min: 0, max: 100, unit: "%", caption: "Load", bars: [{id: "cpu", label: "CPU"}]}; },
    titles: ["Colour of the bar", "Highest value of this bar", "Look of the bars", "Thickness of the bars", "Ends of the bars",
             "Colour of a highlighted bar", "How the number is written"],
    change: {title: "Ends of the bars", value: "square", saved: (data) => data.bar_look.bar_ends === "square"},
    last: "How the number is written",
    name: "gauge bars",
  },
  {
    tool: "funnel", edit: null,
    titles: ["Colour of the level", "Number of each level", "Share of each level", "Decimals of the share", "Size of the words", "Look of the funnel",
             "Width of the shape", "Place of the shape", "Where the names stand", "Gap between the bands", "Thickness of a band's outline",
             "Fading of the other bands", "Dots in a pour", "Size of a dot", "Colour of the dots", "Colour of leaving dots", "Dots that leave the funnel"],
    change: {title: "Share of each level", value: "previous", saved: (data) => data.show_rates === "previous"},
    last: "Dots that leave the funnel",
  },
  {
    tool: "heat_map", edit: null,
    titles: ["Size of the words", "Look of the heat map", "Colour of the lowest numbers", "Colour of the middle numbers", "Colour of the highest numbers",
             "Value of the middle colour", "Number of the lowest colour", "Number of the highest colour", "Colour bar under the grid", "Gap between the cells",
             "Corners of the cells", "Line round each cell", "Decimals in the cells", "Colour of the highlight frame", "Thickness of the highlight frame",
             "Show row names", "Show column names"],
    change: {title: "Colour of the middle numbers", value: "success", swatch: "Green", saved: (data) => data.look.middle_colour === "success"},
    last: "Show column names",
  },
  {
    tool: "sankey", edit: null,
    titles: ["Colour of the box", "Colour of the flows", "Strength of the flows' colour", "Amount on each flow", "Size of the words", "Look of the diagram",
             "Width of the boxes", "Gap between boxes", "Total under each name", "A backing behind each label", "Column alignment", "Order in a column"],
    change: {title: "Colour of the flows", value: "into", saved: (data) => data.flow_colour === "into"},
    last: "Order in a column",
  },
  {
    tool: "pie", edit: null,
    titles: ["Size of the hole", "Unit after the number", "Size of the words", "Look of the pie", "Where the first slice starts", "Gap between the slices",
             "Pull-out distance", "Order of the slices", "Labels of the slices", "What a label shows", "Decimals of the percent", "Where a label stands",
             "Lines to moved labels", "Colour of the slice"],
    change: {title: "Order of the slices", value: "biggest_first", saved: (data) => data.look.order === "biggest_first"},
    last: "Lines to moved labels",
  },
  {
    tool: "racing_bars", edit: null,
    titles: ["Colour of the bar", "Size of the words", "Look of the race", "Thickness of the bars", "Gap between two bars", "Number at each bar's end",
             "Decimals of the numbers", "Show the period's name", "Size of the period's name", "Colour of a highlighted bar", "Glow on a highlighted bar"],
    change: {title: "Thickness of the bars", value: "thick", saved: (data) => data.look.bar_thickness === "thick"},
    last: "Glow on a highlighted bar",
  },
  {
    tool: "bits", edit: null,
    titles: ["How place values read", "How the number is written", "Size of the words", "Look of the bits", "Colour of a 1 cell", "Colour of a highlighted bit",
             "Colour of the number", "Size of the cells", "Bits in a row", "Gap after every 4 bits"],
    change: {title: "How the number is written", value: "hexadecimal", saved: (data) => data.number_as === "hexadecimal"},
    last: "Gap after every 4 bits",
  },
];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let catalogue;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round18-"));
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

describe("the round 18 settings of seven tools", () => {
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
          const find = (title) => (title.startsWith("Look of") || title === "Labels of the slices"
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
          await (entry.change.swatch ? box.getByRole("radio", {name: entry.change.swatch, exact: true}).click()
            : box.selectOption(entry.change.value));
          assert.ok(entry.change.saved((await saved).data), `choosing "${entry.change.value}" in "${entry.change.title}" is saved under the key the page reads`);
          const lastBox = details.getByLabel(entry.last, {exact: true}).first();
          await lastBox.scrollIntoViewIfNeeded();
          const bounds = await lastBox.boundingBox();
          const viewport = page.viewportSize();
          assert.ok(bounds && bounds.y >= 0 && bounds.y + bounds.height <= viewport.height + 1, `the last box "${entry.last}" is inside the screen after scrolling to it`);
          await expectNoSidewaysOverflow(page, `the ${label} form`);
        });
      }

      test("a colour box offers the look's colours and a colour of the teacher's own, and saves either", async () => {
        const folder = await makeToolProject(page, `Colours ${size.name}`, "heat_map");
        await openProject(page, folder);
        await showPart("Tool");
        const box = details.getByRole("radiogroup", {name: "Colour of the highest numbers", exact: true});     // swatches in the look's colours
        await box.waitFor({timeout: SEEN_LIMIT_MS});
        const options = await box.getByRole("radio").evaluateAll((list) => list.map((swatch) => swatch.getAttribute("aria-label")));
        assert.ok(options.includes("Green") && options.includes("A colour of my own"), `the colour box offers the look's colours and one of its own: ${options}`);
        const named = waitForSave(page, (scene) => scene.data.look?.high_colour === "success");
        await box.getByRole("radio", {name: "Green", exact: true}).click();
        assert.equal((await named).data.look.high_colour, "success", "a look colour is saved by its name");
        const own = waitForSave(page, (scene) => /^#[0-9a-f]{6}$/i.test(scene.data.look?.high_colour || ""));
        await box.getByRole("radio", {name: "A colour of my own", exact: true}).click();
        assert.match((await own).data.look.high_colour, /^#[0-9a-f]{6}$/i, "a colour of the teacher's own is saved as #rrggbb");
        await shot("colour-box");
      });

      test("the gauge's zones turn red when a zone ends past the highest value", async () => {
        // The dial's zones keep to the lowest-to-highest range: a zone that ends past the highest value is red, as the other numbers that must fit are.
        const folder = await makeToolProject(page, `Zone ${size.name}`, "gauge");
        await openProject(page, folder);
        await showPart("Tool");
        const zone = details.getByLabel("Zone ends at", {exact: true}).first();
        await zone.waitFor({timeout: SEEN_LIMIT_MS});
        await zone.fill("500");
        await zone.blur();
        assert.equal(await zone.getAttribute("aria-invalid"), "true", "a zone that ends past the highest value is red");
        await zone.fill("50");
        assert.notEqual(await zone.getAttribute("aria-invalid"), "true", "a zone inside the range is not red");
      });
    });
  }
});
