// Round 19's settings of seven tools (tree, hash table, linked list, data structure, memory, state machine, flowchart), each checked in a real browser at
// 1440 px and on a 375 px phone with touch: every new setting stands in the tool's form under a plain title, a change of a box is saved into the scene's
// data under the key the page reads, a colour box offers the look's colours and a colour of the teacher's own, and the form's last box can be reached by touch.
// Screenshots go to temp/scene-round19-tool-settings/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round19_tool_settings.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, or MVS_PAGE_DIR=<folder of another build> to serve that build.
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round19-tool-settings");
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
    tool: "tree",
    titles: ["Size of the words", "Look of the tree", "Shape of the nodes", "Shape of the branches", "Width of the lines", "Space between the nodes",
             "Colour of the lit node", "Colour of the dot", "Size of the dot"],
    change: {title: "Shape of the branches", value: "right_angle", saved: (data) => data.look.branch_style === "right_angle"},
    last: "Size of the dot",
  },
  {
    tool: "hash_table",
    titles: ["Name of the hash function", "Size of the words", "Look of the table", "Colour of a found key", "Colour of a missing key", "Colour of lit parts",
             "Width of the arrows", "Number the buckets", "Arrows inside a chain", "Show the rule"],
    change: {title: "Width of the arrows", value: "thick", saved: (data) => data.look.arrow_width === "thick"},
    last: "Show the rule",
  },
  {
    tool: "linked_list",
    titles: ["Kind of list", "Words after the last node", "Size of the words", "Look of the list", "Show the next box", "Size of the nodes", "Width of the arrows",
             "Dashed arrows", "Colour of each pointer's name", "Colour of head", "Colour of current", "Colour of prev"],
    change: {title: "Kind of list", value: "doubly", saved: (data) => data.kind === "doubly"},
    last: "Colour of prev",
  },
  {
    tool: "data_structure",
    titles: ["Number the cells from", "Where the counters stand",
             "Starting cell colours", "Size of the words", "Look of the cells", "Size of the cells", "Space between the cells", "Corners of the cells",
             "Colour of a lit cell", "Colour of a finished cell", "Colour of the cross-out", "Width of the cross-out"],
    change: {title: "Corners of the cells", value: "square", saved: (data) => data.look.corners === "square"},
    last: "Width of the cross-out",
  },
  {     // a queue has its own three boxes, and an array does not show them
    tool: "data_structure", name: "queue", edit: (scene) => { scene.data = {...scene.data, kind: "queue", show_indexes: undefined, index_from: undefined};
                                                              scene.animations.forEach((animation) => { animation.events = []; }); },
    titles: ["Show queue end words", "Word under the first cell", "Word under the last cell", "Corners of the cells", "Width of the cross-out"],
    change: {title: "Corners of the cells", value: "square", saved: (data) => data.look.corners === "square"},
    last: "Width of the cross-out",
  },
  {
    tool: "memory",
    titles: ["Size of the words", "The two areas", "Show the call stack", "Show the heap", "Name above the call stack", "Name above the objects",
             "Width of the frames", "Width of the objects", "Side of the heap", "Newest frame", "Look of the memory", "Shape of the objects",
             "Width of the arrows", "Colour of the lit part", "Colour of a freed object"],
    change: {title: "Side of the heap", value: "left", saved: (data) => data.areas.heap_side === "left"},
    last: "Colour of a freed object",
  },
  {
    tool: "state_machine",
    titles: ["Size of the words", "Look of the chart", "Width of the lines", "Colour of the current state", "Glow round the current state", "Colour of the dot",
             "Size of the dot", "Hand-drawn lines", "Space between the states", "Size of the states"],
    change: {title: "Hand-drawn lines", value: "always", saved: (data) => data.look.hand_drawn === "always"},
    last: "Size of the states",
  },
  {
    tool: "flowchart",
    titles: ["Size of the words", "Look of the chart", "Arrowheads", "Width of the lines", "Colour of the current step", "Glow round the current step",
             "Colour of the dot", "Size of the dot", "Hand-drawn lines", "Space between the boxes", "Size of the boxes"],
    change: {title: "Space between the boxes", value: "roomy", saved: (data) => data.look.spacing === "roomy"},
    last: "Size of the boxes",
  },
];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let catalogue;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round19-"));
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

// Make a project of one scene drawn with `toolName`, filled with the tool's own example.
function makeToolProject(page, name, toolName, edit = () => {}) {
  return makeProject(page, name, "long", (project) => {
    project.scenes = [model.buildSceneFromTemplate(findTool(toolName), "scene-1", name, project.resolution)];
    edit(project.scenes[0]);
  });
}

describe("the round 19 settings of seven tools", () => {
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
      // A box is a field with a label, a group (a folded set of boxes) with the title as its name, or a list, whose name is the title and the
      // number of its items ("Starting cell colours 0 of at most 20").
      const find = (title) => details.getByLabel(title, {exact: true}).or(details.getByRole("group", {name: title, exact: true}))
        .or(details.getByRole("group", {name: new RegExp(`^${title.replace(/[^\w ]/g, "\\$&")} \\d+( of at most \\d+)?$`)}));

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
          await find(entry.titles[0]).first().waitFor({timeout: SEEN_LIMIT_MS});
          const missing = [];
          for (const title of entry.titles) {
            if ((await find(title).count()) < 1) {
              missing.push(title);
            }
          }
          assert.deepEqual(missing, [], `the ${entry.tool} form lacks boxes titled ${missing.join(", ")}`);
          const box = details.getByLabel(entry.change.title, {exact: true}).first();
          await box.scrollIntoViewIfNeeded();
          await shot(`${entry.tool}-form`);
          const saved = waitForSave(page, (scene) => entry.change.saved(scene.data));
          await box.selectOption(entry.change.value);
          assert.ok(entry.change.saved((await saved).data), `choosing "${entry.change.value}" in "${entry.change.title}" is saved under the key the page reads`);
          const lastBox = find(entry.last).first();
          await lastBox.scrollIntoViewIfNeeded();
          const bounds = await lastBox.boundingBox();
          const viewport = page.viewportSize();
          assert.ok(bounds && bounds.y >= 0 && bounds.y + bounds.height <= viewport.height + 1, `the last box "${entry.last}" is inside the screen after scrolling to it`);
          await expectNoSidewaysOverflow(page, `the ${entry.tool} form`);
        });
      }

      test("a colour box offers the look's colours and a colour of the teacher's own, and saves either", async () => {
        const folder = await makeToolProject(page, `Colours ${size.name}`, "tree");
        await openProject(page, folder);
        await showPart("Tool");
        const box = details.getByRole("radiogroup", {name: "Colour of the lit node", exact: true});     // swatches in the look's colours
        await box.waitFor({timeout: SEEN_LIMIT_MS});
        const options = await box.getByRole("radio").evaluateAll((list) => list.map((swatch) => swatch.getAttribute("aria-label")));
        assert.ok(options.includes("Green") && options.includes("A colour of my own"), `the colour box offers the look's colours and one of its own: ${options}`);
        const named = waitForSave(page, (scene) => scene.data.look?.lit_colour === "success");
        await box.getByRole("radio", {name: "Green", exact: true}).click();
        assert.equal((await named).data.look.lit_colour, "success", "a look colour is saved by its name");
        const own = waitForSave(page, (scene) => /^#[0-9a-f]{6}$/i.test(scene.data.look?.lit_colour || ""));
        await box.getByRole("radio", {name: "A colour of my own", exact: true}).click();
        assert.match((await own).data.look.lit_colour, /^#[0-9a-f]{6}$/i, "a colour of the teacher's own is saved as #rrggbb");
        await shot("colour-box");
      });

      test("the number a data structure's cells start from is saved as a whole number", async () => {
        const folder = await makeToolProject(page, `Start number ${size.name}`, "data_structure");
        await openProject(page, folder);
        await showPart("Tool");
        const box = details.getByLabel("Number the cells from", {exact: true}).first();
        await box.waitFor({timeout: SEEN_LIMIT_MS});
        const saved = waitForSave(page, (scene) => scene.data.index_from === 1);
        await box.fill("1");
        await box.blur();
        assert.strictEqual((await saved).data.index_from, 1, "the first cell's number is saved as the whole number 1");
      });
    });
  }
});
