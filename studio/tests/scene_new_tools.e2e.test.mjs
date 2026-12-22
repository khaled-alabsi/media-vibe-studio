// The function plot and the number line in the studio, in a real browser at 1280 px and on a 375 px phone with touch: each is
// in the tool picker with its purpose line, its form is built from its contract (titled settings, no setting key shown, the
// actions with their words), its live view plays the example, a setting changed in the form changes the picture, and the
// Fast preview makes a video of it. Screenshots go to temp/new-tools-studio/.
// Run: node --test --test-timeout=900000 studio/tests/scene_new_tools.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built (to see a test fail on older code).
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "new-tools-studio");
const STUDIO_PORT = "8802";
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const SEEN_LIMIT_MS = 30000;            // a part that is already on the page shows within this
const VIEW_LIMIT_MS = 60000;            // the live view loads the page, the font and the scene
const SAVE_LIMIT_MS = 30000;            // the page saves half a second after the last change
const PREVIEW_LIMIT_MS = 240000;        // the fast preview renders the scene's frames
const SIZE_LIST = [
  {name: "desktop", width: 1280, options: {viewport: {width: 1280, height: 800}}},
  {name: "phone", width: 375, options: {...devices["iPhone 13"], viewport: {width: 375, height: 800}}},
];

// What each tool offers: its purpose line, the titles its form shows, a setting to change, and what the live view must show.
const TOOL_LIST = [
  {
    name: "function_plot",
    purpose: /graph of formulas/,
    titles: ["Curves", "Horizontal axis from and to", "Size of the words", "Look of the plot"],
    keys: /\bx_range\b|\bshow_curve_names\b|\bcurve_width\b|\bx_ticks\b/,
    look: {curve_width: 11, axis_colour: "#ff0000"},
    mainActions: ["draw", "trace", "tangent", "area", "roots", "zoom"],
    isDrawn: "pageDocument.querySelectorAll('svg path[stroke-linejoin=\"round\"]').length >= 2 && pageDocument.querySelectorAll('.fp-xtick').length >= 3",
    isChanged: "[...pageDocument.querySelectorAll('svg line, svg path')].some((shape) => shape.getAttribute('stroke') === '#ff0000')",
  },
  {
    name: "number_line",
    purpose: /number line for jumps/,
    titles: ["Line from and to", "Direction of the line", "Size of the words", "Look of the line", "Jumps"],
    keys: /\blabel_every\b|\bshade_strength\b|\bline_width\b|\bdenominator\b/,
    look: {line_width: 12, line_colour: "#ff0000"},
    mainActions: ["show", "mark", "jump", "shade", "compare"],
    isDrawn: "pageDocument.querySelectorAll('.nl-num').length >= 5 && pageDocument.querySelectorAll('svg line').length >= 1",
    isChanged: "[...pageDocument.querySelectorAll('svg line, svg path')].some((shape) => shape.getAttribute('stroke') === '#ff0000')",
  },
];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let catalogue;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-new-tools-"));
  return new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", STUDIO_PORT, "--projects-dir", projectsDir],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    const limit = setTimeout(() => reject(new Error("the studio printed no ready line")), READY_LIMIT_MS);
    let errorText = "";
    serverProcess.stderr.on("data", (chunk) => { errorText += chunk; });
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
  if (!process.env.MVS_KEEP_BUILT_PAGE) {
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

// Make a Long project through the API and give me its folder; `edit` changes the project before it is saved.
async function makeProject(page, name, edit) {
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name, kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  edit(project);
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  return made.folder;
}

async function openProject(page, folder) {
  await page.goto(`${serverUrl}/#/project/${folder}`);
  await page.reload();
  await page.getByRole("button", {name: "All projects"}).waitFor();
}

function findTool(name) {
  return catalogue.templates.find((entry) => entry.name === name);
}

// Make a project of one scene drawn with the tool, filled with the tool's own example.
function makeToolProject(page, name, toolName) {
  return makeProject(page, name, (project) => {
    project.scenes = [model.buildSceneFromTemplate(findTool(toolName), "scene-1", name)];
  });
}

describe("the function plot and the number line in the studio", () => {
  before(async () => {
    const page = await browser.newPage();
    await logIn(page);
    catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
    await page.close();
  });

  for (const tool of TOOL_LIST) {
    test(`the program offers ${tool.name} with its purpose line, the example's main actions and the lesson guide`, () => {
      const entry = findTool(tool.name);
      assert.ok(entry, `the catalogue the studio reads holds ${tool.name}`);
      assert.match(entry.hint, tool.purpose, "the card's purpose line says what it draws");
      const actionList = new Set(entry.example.events.map((event) => event.action));
      for (const action of tool.mainActions) {
        assert.ok(actionList.has(action), `the example shows the ${action} action`);
      }
      assert.match(entry.useFor, /Choose/, "the scene designer is told when to choose it");
      assert.match(entry.useFor, /instead/, "and which tool fits better in the other cases");
    });
  }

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
      const sceneFrame = () => page.frameLocator("iframe[title='Scene page']");

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      for (const tool of TOOL_LIST) {
        describe(tool.name, () => {
          test("the picker lists it with its purpose line, and choosing it fills the scene with the example", async () => {
            await page.goto(serverUrl);
            await page.getByLabel("Project name").fill(`Picker ${tool.name} ${size.name}`);
            await page.getByRole("radio", {name: /^Long/}).click();
            await page.getByRole("button", {name: "Create project"}).click();
            await page.getByRole("button", {name: "All projects"}).waitFor();
            await showPanel("Details");
            await page.getByRole("button", {name: "Change tool"}).click();
            const card = page.getByRole("button", {name: `Tool ${tool.name}`, exact: true});
            await card.waitFor({timeout: SEEN_LIMIT_MS});
            assert.match(await card.innerText(), tool.purpose, "the card says what the tool draws");
            await shot(`${tool.name}-picker`);
            await card.click();
            await showPart("Tool");
            await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
            await expectNoSidewaysOverflow(page, `the ${tool.name} form`);
          });

          test("the form is built from the contract: titled settings and no setting key", async () => {
            const folder = await makeToolProject(page, `Form ${tool.name} ${size.name}`, tool.name);
            await openProject(page, folder);
            await showPart("Tool");
            await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
            // the settings the example leaves alone are behind "More settings": opened, every title is there
            await details.locator("details.field-more").evaluateAll((list) => list.forEach((part) => { part.open = true; }));
            for (const title of tool.titles) {
              await details.getByText(title).first().waitFor({timeout: SEEN_LIMIT_MS}).catch(async (error) => {
                await shot(`${tool.name}-form-missing-title`);
                throw new Error(`the form shows no "${title}"; it shows: ${(await details.innerText()).slice(0, 1500)}\n${error.message}`);
              });
            }
            assert.doesNotMatch(await details.innerText(), tool.keys, "the form writes no setting key");
            await shot(`${tool.name}-form`);
            await expectNoSidewaysOverflow(page, `the ${tool.name} form with its settings`);
          });

          test("the live view plays the example", async () => {
            const folder = await makeToolProject(page, `Live ${tool.name} ${size.name}`, tool.name);
            await openProject(page, folder);
            await showPanel("View");
            await sceneFrame().locator("svg").first().waitFor({timeout: VIEW_LIMIT_MS});
            await page.waitForFunction((condition) => {
              const pageDocument = document.querySelector("iframe[title='Scene page']")?.contentDocument;
              return pageDocument && new Function("pageDocument", `return ${condition}`)(pageDocument);
            }, tool.isDrawn, {timeout: VIEW_LIMIT_MS});
            await shot(`${tool.name}-live-view`);
          });

          test("a setting changed in the form changes the picture and is saved with the scene", async () => {
            const folder = await makeToolProject(page, `Setting ${tool.name} ${size.name}`, tool.name);
            await openProject(page, folder);
            await showPart("Tool");
            await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
            await page.getByRole("button", {name: "Edit as JSON"}).click();
            const box = page.getByRole("textbox", {name: "Content as JSON"});
            const content = JSON.parse(await box.inputValue());
            content.look = {...(content.look || {}), ...tool.look};
            const saved = page.waitForResponse((answer) => answer.request().method() === "PUT" && /\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)
              && /#ff0000/.test(answer.request().postData() || ""), {timeout: SAVE_LIMIT_MS});
            await box.fill(JSON.stringify(content));
            await box.blur();
            await saved;
            await showPanel("View");
            await page.waitForFunction((condition) => {
              const pageDocument = document.querySelector("iframe[title='Scene page']")?.contentDocument;
              return pageDocument && new Function("pageDocument", `return ${condition}`)(pageDocument);
            }, tool.isChanged, {timeout: VIEW_LIMIT_MS});
            await shot(`${tool.name}-setting`);
          });

          test("the Fast preview makes a video of it", async () => {
            const folder = await makeToolProject(page, `Preview ${tool.name} ${size.name}`, tool.name);
            await openProject(page, folder);
            await page.getByRole("button", {name: "Make the video"}).click();
            await page.getByRole("menuitem", {name: "Fast preview"}).click();
            const previewDialog = page.getByRole("dialog", {name: "Fast preview"});
            await previewDialog.getByRole("button", {name: "Make the preview"}).click();
            await previewDialog.getByTestId("preview-video").waitFor({timeout: PREVIEW_LIMIT_MS});
            await page.waitForFunction(() => document.querySelector("video").readyState >= 2, null, {timeout: 20000});
            const seconds = await previewDialog.getByTestId("preview-video").evaluate((element) => element.duration);
            assert.ok(seconds > 3, `the preview plays and lasts ${seconds} s`);
            await shot(`${tool.name}-preview`);
            await page.keyboard.press("Escape");
          });
        });
      }
    });
  }
});
