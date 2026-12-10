// The transform plane tool in the studio, in a real browser at 1280 px and on a 375 px phone with touch: it is in the tool
// picker under the maths drawings, its form is built from its contract (the shapes, the settings with their titles, the
// actions with their words), show offers the picture's parts and then the scene's shapes as buttons, its live view plays
// the eigenvector lesson, a setting changed in the form changes the picture, and the Fast preview makes a video of it.
// Screenshots go to temp/transform-plane-studio/.
// Run: node --test --test-timeout=900000 studio/tests/scene_transform_plane.e2e.test.mjs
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "transform-plane-studio");
const STUDIO_PORT = "8806";
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const SEEN_LIMIT_MS = 30000;            // a part that is already on the page shows within this
const VIEW_LIMIT_MS = 60000;            // the live view loads the page and the scene
const SAVE_LIMIT_MS = 30000;            // the page saves half a second after the last change
const PREVIEW_LIMIT_MS = 240000;        // the fast preview renders the scene's frames
const SIZE_LIST = [
  {name: "desktop", width: 1280, options: {viewport: {width: 1280, height: 800}}},
  {name: "phone", width: 375, options: {...devices["iPhone 13"], viewport: {width: 375, height: 800}}},
];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let catalogue;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-transform-plane-"));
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

// Make a project of one scene drawn with the transform plane tool, filled with the tool's own example, changed by `edit`.
function makePlaneProject(page, name, edit = () => {}) {
  return makeProject(page, name, (project) => {
    const scene = model.buildSceneFromTemplate(findTool("transform_plane"), "scene-1", name);
    project.scenes = [edit(scene) || scene];
  });
}

describe("the transform plane tool in the studio", () => {
  before(async () => {
    const page = await browser.newPage();
    await logIn(page);
    catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
    await page.close();
  });

  test("the program offers the transform plane tool with its purpose line and the eigenvector lesson as its example", () => {
    const tool = findTool("transform_plane");
    assert.ok(tool, "the catalogue the studio reads holds transform_plane");
    assert.match(tool.hint, /matrix/, "the card's purpose line says what it draws");
    assert.ok(tool.example.data.shapes.some((shape) => shape.kind === "fan"), "the example holds a fan of arrows");
    for (const action of ["matrix", "eigen", "eigenvalues", "equation"]) {
      assert.ok(tool.example.events.some((event) => event.action === action), `the example uses ${action}`);
    }
    const matrixEvent = tool.example.events.find((event) => event.action === "matrix");
    assert.ok(matrixEvent.targets.every((number) => typeof number === "number"), "the matrix is a flat list of numbers");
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
      const sceneFrame = () => page.frameLocator("iframe[title='Scene page']");

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      test("the picker lists transform_plane as a tool to change to, and choosing it fills the scene with the tool's example", async () => {
        await page.goto(serverUrl);
        await page.getByLabel("Project name").fill(`Picker ${size.name}`);
        await page.getByRole("radio", {name: /^Long/}).click();
        await page.getByRole("button", {name: "Create project"}).click();
        await page.getByRole("button", {name: "All projects"}).waitFor();
        await showPanel("Details");
        await page.getByRole("button", {name: "Change tool"}).click();
        const card = page.getByRole("button", {name: "Tool transform_plane"});
        await card.waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await card.innerText(), /matrix/, "the card says what the tool draws");
        await shot("picker");
        await card.click();
        await showPart("Tool");
        await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
        await expectNoSidewaysOverflow(page, "the transform plane tool's form");
      });

      test("the form is built from the contract: titled settings, the shapes, and the actions with their words", async () => {
        const folder = await makePlaneProject(page, `Form ${size.name}`);
        await openProject(page, folder);
        await showPart("Tool");
        await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
        // the settings the example leaves alone are behind "More settings": opened, every title is there
        await details.locator("details.field-more").evaluateAll((list) => list.forEach((part) => { part.open = true; }));
        for (const title of ["Plane or space", "Shapes and arrows", "Speed of the movements", "Matrix letter",
                             "Look of the picture"]) {
          await details.getByText(title).first().waitFor({timeout: SEEN_LIMIT_MS}).catch(async (error) => {
            await shot("form-missing-title");
            throw new Error(`the form shows no "${title}"; it shows: ${(await details.innerText()).slice(0, 1500)}\n${error.message}`);
          });
        }
        const text = await details.innerText();
        assert.doesNotMatch(text, /\bshown_for\b|\bshow_faint_grid\b|\bmatrix_position\b|\bgrid_colour\b/, "the form writes no setting key");
        await shot("form");
        await expectNoSidewaysOverflow(page, "the transform plane tool's form with its settings");
      });

      test("show offers the picture's parts and then the shapes of the scene as buttons", async () => {
        const folder = await makePlaneProject(page, `Buttons ${size.name}`);
        await openProject(page, folder);
        await showPart("Tool");
        await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
        const showButtons = await details.getByRole("group", {name: "Targets"}).first().getByRole("button").allInnerTexts();
        assert.ok(showButtons.some((text) => /fan/i.test(text)), `the shape fan is offered beside the parts: ${JSON.stringify(showButtons)}`);
        assert.ok(showButtons.some((text) => /grid/i.test(text)), `a part of the picture is offered: ${JSON.stringify(showButtons)}`);
        await shot("show-buttons");
      });

      test("the live view plays the eigenvector lesson: the grid, the fan of arrows and the matrix panel", async () => {
        const folder = await makePlaneProject(page, `Live ${size.name}`);
        await openProject(page, folder);
        await showPanel("View");
        await sceneFrame().locator(".tp-panel").waitFor({state: "attached", timeout: VIEW_LIMIT_MS});
        const facts = await page.evaluate(() => {
          const pageDocument = document.querySelector("iframe[title='Scene page']").contentDocument;
          return {paths: pageDocument.querySelectorAll("svg path").length, panel: pageDocument.querySelector(".tp-panel")?.textContent || ""};
        });
        assert.ok(facts.paths >= 10, `the plane is drawn: ${facts.paths} paths`);
        assert.ok(facts.panel.length > 0, "the matrix panel is on the page");
        await shot("live-view");
      });

      test("a setting changed in the form changes the picture and is saved with the scene", async () => {
        const folder = await makePlaneProject(page, `Setting ${size.name}`);
        await openProject(page, folder);
        await showPart("Tool");
        await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
        await page.getByRole("button", {name: "Edit as JSON"}).click();
        const box = page.getByRole("textbox", {name: "Content as JSON"});
        const content = JSON.parse(await box.inputValue());
        content.look = {...(content.look || {}), i_colour: "#ff0000"};
        const saved = page.waitForResponse((answer) => answer.request().method() === "PUT" && /\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)
          && /#ff0000/.test(answer.request().postData() || ""), {timeout: SAVE_LIMIT_MS});
        await box.fill(JSON.stringify(content));
        await box.blur();
        await saved;
        await showPanel("View");
        await page.waitForFunction(() => {
          const pageDocument = document.querySelector("iframe[title='Scene page']")?.contentDocument;
          return pageDocument && [...pageDocument.querySelectorAll("svg path")].some((path) => String(path.getAttribute("stroke")).toLowerCase() === "#ff0000");
        }, null, {timeout: VIEW_LIMIT_MS});
        await shot("setting");
      });

      test("the Fast preview makes a video of the lesson", async () => {
        const folder = await makePlaneProject(page, `Preview ${size.name}`);
        await openProject(page, folder);
        await page.getByRole("button", {name: "Make the video"}).click();
        await page.getByRole("menuitem", {name: "Fast preview"}).click();
        const previewDialog = page.getByRole("dialog", {name: "Fast preview"});
        await previewDialog.getByRole("button", {name: "Make the preview"}).click();
        await previewDialog.getByTestId("preview-video").waitFor({timeout: PREVIEW_LIMIT_MS});
        await page.waitForFunction(() => document.querySelector("video").readyState >= 2, null, {timeout: 20000});
        const seconds = await previewDialog.getByTestId("preview-video").evaluate((element) => element.duration);
        assert.ok(seconds > 3, `the preview plays and lasts ${seconds} s`);
        await shot("preview");
        await page.keyboard.press("Escape");
      });
    });
  }
});
