// The geometry tool in the studio, in a real browser at 1280 px and on a 375 px phone with touch: it is in the tool
// picker under the maths drawings, its form is built from its contract (the points, the parts, the settings with their
// titles, the actions with their words), its live view plays the figure with the degrees of its angles, a setting changed
// in the form changes the picture, and the Fast preview makes a video of it. Screenshots go to temp/geometry-studio/.
// Run: node --test --test-timeout=900000 studio/tests/scene_geometry.e2e.test.mjs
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "geometry-studio");
const STUDIO_PORT = "8805";
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const SEEN_LIMIT_MS = 30000;            // a part that is already on the page shows within this
const VIEW_LIMIT_MS = 60000;            // the live view loads the page, the font and the scene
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-geometry-"));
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

// Make a project of one scene drawn with the geometry tool, filled with the tool's own example, changed by `edit`.
function makeGeometryProject(page, name, edit = () => {}) {
  return makeProject(page, name, (project) => {
    const scene = model.buildSceneFromTemplate(findTool("geometry"), "scene-1", name);
    project.scenes = [edit(scene) || scene];
  });
}

describe("the geometry tool in the studio", () => {
  before(async () => {
    const page = await browser.newPage();
    await logIn(page);
    catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
    await page.close();
  });

  test("the program offers the geometry tool with its purpose line and its example", () => {
    const tool = findTool("geometry");
    assert.ok(tool, "the catalogue the studio reads holds geometry");
    assert.match(tool.hint, /ruler and a compass/, "the card's purpose line says what it draws");
    assert.ok(tool.example.data.points.length >= 3 && tool.example.data.parts.length >= 4, "the example is a figure with its points and parts");
    assert.ok(tool.example.events.some((event) => event.action === "measure"), "the example shows the main actions, measuring among them");
    assert.ok(tool.example.events.some((event) => event.action === "move"), "the example moves a point");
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

      test("the picker lists geometry as a tool to change to, and choosing it fills the scene with the tool's example", async () => {
        await page.goto(serverUrl);
        await page.getByLabel("Project name").fill(`Picker ${size.name}`);
        await page.getByRole("radio", {name: /^Long/}).click();
        await page.getByRole("button", {name: "Create project"}).click();
        await page.getByRole("button", {name: "All projects"}).waitFor();
        await showPanel("Details");
        await page.getByRole("button", {name: "Change tool"}).click();
        const card = page.getByRole("button", {name: "Tool geometry"});
        await card.waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await card.innerText(), /ruler and a compass/, "the card says what the tool draws");
        await shot("picker");
        await card.click();
        await showPart("Tool");
        await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
        await expectNoSidewaysOverflow(page, "the geometry tool's form");
      });

      test("the form is built from the contract: titled settings, the points and parts, and the actions with their words", async () => {
        const folder = await makeGeometryProject(page, `Form ${size.name}`);
        await openProject(page, folder);
        await showPart("Tool");
        await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
        // the settings the example leaves alone are behind "More settings": opened, every title is there
        await details.locator("details.field-more").evaluateAll((list) => list.forEach((part) => { part.open = true; }));
        for (const title of ["Points", "Parts of the figure", "Unit written after lengths", "Size of the words", "Look of the figure"]) {
          await details.getByText(title).first().waitFor({timeout: SEEN_LIMIT_MS}).catch(async (error) => {
            await shot("form-missing-title");
            throw new Error(`the form shows no "${title}"; it shows: ${(await details.innerText()).slice(0, 1500)}\n${error.message}`);
          });
        }
        const text = await details.innerText();
        assert.doesNotMatch(text, /\bshown_for\b|\bangle_decimals\b|\bshow_point_names\b/, "the form writes no setting key");
        await shot("form");
        await expectNoSidewaysOverflow(page, "the geometry tool's form with its settings");
      });

      test("the live view plays the figure with the degrees of its angles and the angle sign in a full-size font", async () => {
        const folder = await makeGeometryProject(page, `Live ${size.name}`);
        await openProject(page, folder);
        await showPanel("View");
        await sceneFrame().locator(".gm-tag").first().waitFor({state: "attached", timeout: VIEW_LIMIT_MS});
        const facts = await page.evaluate(async () => {
          const frameWindow = document.querySelector("iframe[title='Scene page']").contentWindow;
          const pageDocument = frameWindow.document;
          frameWindow.D2V.seek(600);                       // the end of the scene: every animation has played, the angles are measured
          const words = [...pageDocument.querySelectorAll(".gm-tag, .gm-note")].map((element) => element.textContent);
          const signFaces = await pageDocument.fonts.load('16px "Geometry signs"', "∠");   // the font is fetched when asked for
          return {paths: pageDocument.querySelectorAll("svg g path").length, words, signFont: signFaces.length > 0};
        });
        assert.ok(facts.paths >= 3, `the figure is drawn: ${facts.paths} paths`);
        assert.ok(facts.words.some((word) => /\d+°/.test(word)), `an angle reads its degrees: ${JSON.stringify(facts.words)}`);
        assert.ok(facts.signFont, "the font with the angle sign is loaded by the live view");
        await page.evaluate(() => document.querySelector("iframe[title='Scene page']").contentWindow.D2V.seek(8));   // a drawn figure for the picture
        await shot("live-view");
      });

      test("a setting changed in the form changes the picture and is saved with the scene", async () => {
        const folder = await makeGeometryProject(page, `Setting ${size.name}`);
        await openProject(page, folder);
        await showPart("Tool");
        await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
        await page.getByRole("button", {name: "Edit as JSON"}).click();
        const box = page.getByRole("textbox", {name: "Content as JSON"});
        const content = JSON.parse(await box.inputValue());
        content.look = {...(content.look || {}), line_colour: "#ff0000"};
        const saved = page.waitForResponse((answer) => answer.request().method() === "PUT" && /\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)
          && /#ff0000/.test(answer.request().postData() || ""), {timeout: SAVE_LIMIT_MS});
        await box.fill(JSON.stringify(content));
        await box.blur();
        await saved;
        await showPanel("View");
        await page.waitForFunction(() => {
          const pageDocument = document.querySelector("iframe[title='Scene page']")?.contentDocument;
          return pageDocument && [...pageDocument.querySelectorAll("svg g path")].some((path) => path.getAttribute("stroke") === "#ff0000");
        }, null, {timeout: VIEW_LIMIT_MS});
        const drawnRed = await page.evaluate(() => {
          const frameWindow = document.querySelector("iframe[title='Scene page']").contentWindow;
          let mostRedShown = 0;                            // the lines are drawn somewhere along the scene: look at every second
          for (let second = 1; second <= 40; second += 1) {
            frameWindow.D2V.seek(second);
            const redShown = [...frameWindow.document.querySelectorAll("svg g path")]
              .filter((path) => path.getAttribute("stroke") === "#ff0000" && Number(path.parentElement.getAttribute("opacity")) > 0.5).length;
            mostRedShown = Math.max(mostRedShown, redShown);
          }
          return mostRedShown;
        });
        assert.ok(drawnRed >= 1,`the lines are drawn in the colour the form set: ${drawnRed} red paths shown`);
        await page.evaluate(() => document.querySelector("iframe[title='Scene page']").contentWindow.D2V.seek(8));   // a drawn figure for the picture
        await shot("setting");
      });

      test("the Fast preview makes a video of the figure", async () => {
        const folder = await makeGeometryProject(page, `Preview ${size.name}`);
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
