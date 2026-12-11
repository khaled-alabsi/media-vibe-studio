// The experience critic's round 16 fixes, each checked in a real browser at 1440 px and on a 375 px phone with touch: a new scene is named by
// its tool and prints no headline until the person names it, a scene that still holds the tool's example says so (in the list, on the stage and
// in its Tool part), the start screen plans the scenes from a topic (a stand-in model host answers), one face can be given to every scene, a click on
// the words strip or on a text of the stage puts the cursor in its box, a scene is dragged to another place (desktop) or moved with Alt and an arrow
// key, add, copy and move are taken back by Undo, the Make dialogs list what looks unfinished (each line opens its scene), and the fast preview
// can be made for the chosen scene alone. Screenshots go to temp/scene-round16-experience/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round16_experience.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, or MVS_PAGE_DIR=<folder of another build> to serve that build (to see a test
// fail on the older page: temp/round16-old-page/).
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round16-experience");
const READY_LIMIT_MS = 180000;
const SEEN_LIMIT_MS = 15000;
const SIZE_LIST = [
  {name: "desktop", width: 1440, options: {viewport: {width: 1440, height: 900}}},
  {name: "phone", width: 375, options: {...devices["iPhone 13"], viewport: {width: 375, height: 800}}},
];

let browser;
let fakeUrl;
let serverUrl;
let catalogue;
const processList = [];
const folderList = [];

function startProcess(command, argumentList, readyPattern, environment = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, argumentList, {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"], env: {...process.env, ...environment}});
    processList.push(child);
    const limit = setTimeout(() => reject(new Error(`${argumentList[0]} printed no ready line`)), READY_LIMIT_MS);
    let errorText = "";
    child.stderr.on("data", (chunk) => { errorText += chunk; });
    child.on("exit", (code) => reject(new Error(`${argumentList[0]} ended with ${code}: ${errorText}`)));
    child.stdout.on("data", (chunk) => {
      const match = String(chunk).match(readyPattern);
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
  const python = path.join(REPO_ROOT, ".venv/bin/python");
  fakeUrl = await startProcess(python, ["studio/tests/fake_model_host.py"], /fake model host on (http:\/\/\S+)/);
  const projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round16-"));
  folderList.push(projectsDir);
  serverUrl = await startProcess(python, ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                                 /Media Vibe Studio on (http:\/\/[^/]+)\//,
                                 {MVS_LM_URL: fakeUrl, MVS_LM_MODEL: "fake-language-model", MVS_PICTURE_URL: fakeUrl});
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  processList.forEach((child) => child.kill());
  folderList.forEach((folder) => rmSync(folder, {recursive: true, force: true, maxRetries: 5, retryDelay: 200}));
});

async function logIn(page) {
  await page.goto(serverUrl);
  const userName = page.getByLabel("User name");
  const start = page.getByRole("button", {name: "Create project"});
  await userName.or(start).waitFor();     // a context that logged in before is already past the login form
  if (await userName.isVisible()) {
    await userName.fill("admin");
    await page.getByLabel("Password").fill("admin");
    await page.getByRole("button", {name: "Log in"}).click();
  }
  await start.waitFor();
}

// Make a project of `kind` through the API and give me its folder; `edit` changes the project before it is saved.
async function makeProject(page, name, kind, edit) {
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name, kind}})).json();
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

// A scene of `toolName` holding the tool's example, named `title`; `own` is true when the person named it (the video prints the title).
function makeScene(project, toolName, title, id, {own = false} = {}) {
  const scene = model.buildSceneFromTemplate(findTool(toolName), id, title, project.resolution);
  return own ? scene : {...scene, titleIsDefault: true};
}

// The text of the headline the scene's page draws now (the page that is shown, not one still loading beside it).
async function waitForHeader(page, wanted) {
  await page.waitForFunction((text) => {
    const frame = document.querySelector("iframe[title='Scene page']:not(.loading)");
    const header = frame && frame.contentDocument && frame.contentDocument.querySelector(".d2v-header");
    return Boolean(header) && header.textContent === text;
  }, wanted, {timeout: SEEN_LIMIT_MS});
}

describe("the round 16 experience fixes", () => {
  before(async () => {
    const page = await browser.newPage();
    await logIn(page);
    catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
    await page.close();
  });

  for (const size of SIZE_LIST) {
    const isPhone = size.name === "phone";
    describe(`at ${size.width} px`, () => {
      let context;
      let page;
      const showPanel = async (panelName) => {
        if (isPhone) {
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: panelName}).tap();
        }
      };
      // a new scene comes from the component bar's "New scene" group (on a phone, in the sheet behind the "+" button under the stage)
      const addTextCardScene = async () => {
        if (isPhone) {
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).tap();
          await page.getByRole("button", {name: "Add a part or a scene"}).tap();
        }
        await page.getByRole("toolbar", {name: "Components"}).getByRole("button", {name: "Add word card"}).click();
      };
      const showPart = async (partName) => {
        await showPanel("Details");
        await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: partName}).click();
      };
      const sceneList = () => page.getByRole("navigation", {name: "Scenes"});
      const readTitles = async () => {
        await showPanel("Scenes");
        return sceneList().locator(".scene-text strong").allTextContents();
      };
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});
      const noticeUndo = () => page.getByRole("button", {name: "Undo", exact: true});

      before(async () => {
        context = await browser.newContext(size.options);
      });
      after(async () => context.close());
      const freshPage = async () => {
        await page?.close();
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
      };

      test("a new scene is named by its tool, prints no headline, and says it holds the tool's example", async () => {
        await freshPage();
        await logIn(page);
        const folder = await makeProject(page, `Named ${size.name}`, "long", () => {});
        await openProject(page, folder);
        await showPanel("Scenes");
        await addTextCardScene();
        await showPanel("Scenes");
        const titles = await readTitles();
        assert.equal(titles.length, 2);
        assert.equal(titles[1], "Word card", "the new scene is named by its tool, not 'New scene'");
        assert.equal(await sceneList().locator(".scene-example").count(), 1, "only the new scene says it holds the example");
        assert.equal(await sceneList().locator(".scene-example").textContent(), "Example content");
        await showPanel("View");
        await waitForHeader(page, "");
        assert.match(await page.locator(".example-note").textContent(), /^Example: replace with your own/);
        await showPart("Tool");
        assert.equal(await page.getByRole("textbox", {name: "Scene title"}).inputValue(), "Word card");
        await page.getByText("Not shown in the video until you change it.").waitFor({timeout: SEEN_LIMIT_MS});
        await page.getByText("This is the tool's example: change it to your own.").waitFor({timeout: SEEN_LIMIT_MS});
        await shot("new-scene-example");
        await page.getByRole("textbox", {name: "Scene title"}).fill("The four chambers");
        await page.getByText("Shown as the headline of the scene in the video.").waitFor({timeout: SEEN_LIMIT_MS});
        await showPanel("View");
        await waitForHeader(page, "The four chambers");
        assert.equal(await page.locator(".example-note").count(), 1, "the content is still the example, so the note stays");
      });

      test("an empty animation says it is a pause, and an animation is explained", async () => {
        await showPart("Voice");
        await page.getByText("One animation is one sentence the voice says; the picture changes when the next animation starts.").waitFor({timeout: SEEN_LIMIT_MS});
        await page.getByText(/\(empty: a pause\)/).first().waitFor({timeout: SEEN_LIMIT_MS});
        const pauseCount = await page.getByText(/\(empty: a pause\)/).count();
        await page.getByLabel("What the voice says in animation 1").fill("The heart has four chambers.");
        assert.equal(await page.getByText(/\(empty: a pause\)/).count(), pauseCount - 1, "an animation with words is no pause");
      });

      test("the start screen plans the scenes from a topic, the plan is changed, and the scenes are built", async () => {
        await freshPage();
        await logIn(page);
        await page.getByLabel("Project name").fill(`Planned ${size.name}`);
        await page.getByLabel("What the video is about").fill("Why the heart has four chambers");
        await page.getByRole("button", {name: "Create and plan the scenes"}).click();
        const planned = page.getByRole("list", {name: "The planned scenes"});
        await planned.waitFor({timeout: SEEN_LIMIT_MS});
        const rowCount = await planned.locator(".plan-row").count();
        assert.ok(rowCount >= 4, `the plan holds ${rowCount} scenes`);
        const toolOfLast = await page.getByLabel(`Tool of planned scene ${rowCount}`).inputValue();
        assert.ok(catalogue.templates.some((entry) => entry.name === toolOfLast), `a tool the model made up becomes one of the studio's (${toolOfLast})`);
        assert.notEqual(await page.getByLabel("What the voice says in planned scene 1").inputValue(), "");
        await page.getByLabel("Title of planned scene 1").fill("Why four chambers");
        await shot("plan");
        await expectNoSidewaysOverflow(page, "the plan dialog");
        await page.getByRole("button", {name: `Build ${rowCount} scenes`}).click();
        await planned.waitFor({state: "detached"});
        const titles = await readTitles();
        assert.equal(titles.length, rowCount + 1, "the planned scenes come after the opening scene");
        assert.equal(titles[1], "Why four chambers");
        assert.equal(await sceneList().locator("[aria-current='true']").getAttribute("aria-label"), "Scene 2: Why four chambers");
      });

      test("an empty project offers the plan too, and a plan is taken back by Undo", async () => {
        const folder = await makeProject(page, `Empty ${size.name}`, "short", () => {});
        await openProject(page, folder);
        await showPanel("Scenes");
        await page.getByRole("button", {name: "Draft for me"}).click();
        await page.getByLabel("What the video is about").fill("How a heart pumps blood");
        await page.getByRole("button", {name: "Draft the scenes"}).click();
        await page.getByRole("list", {name: "The planned scenes"}).waitFor({timeout: SEEN_LIMIT_MS});
        await page.getByRole("button", {name: /^Build \d+ scenes$/}).click();
        assert.ok((await readTitles()).length >= 5);
        await noticeUndo().click();
        assert.equal((await readTitles()).length, 1, "Undo takes the whole plan back");
      });

      test("one face is given to every scene, and Undo takes it back", async () => {
        await freshPage();
        await logIn(page);
        const [firstFace, secondFace] = catalogue.faces;
        const folder = await makeProject(page, `Faces ${size.name}`, "long", (project) => {
          project.scenes = [0, 1, 2].map((place) => ({...makeScene(project, "text_card", `Scene ${place + 1}`, `s${place + 1}`, {own: true}),
            avatar: {shape: "circle", size: "small", corner: "top-right", face: place === 1 ? secondFace : firstFace}}));
          project.face = firstFace;
        });
        await openProject(page, folder);
        await showPanel("Scenes");
        await sceneList().getByRole("button", {name: "Scene 2: Scene 2"}).click();
        await showPart("Avatar");
        const saved = page.waitForResponse((answer) => answer.request().method() === "PUT"
          && JSON.parse(answer.request().postData() || "{}").face === secondFace);
        await page.getByRole("button", {name: "Use this face in every scene"}).click();
        const project = JSON.parse((await saved).request().postData());
        assert.equal(project.face, secondFace, "the chosen scene's face is the project's face");
        assert.ok(project.scenes.every((scene) => scene.avatar.face === undefined), "no scene keeps a face of its own");
        await shot("one-face");
        await noticeUndo().click();
        await showPanel("Details");
        assert.equal(await page.getByLabel("Face for all scenes").inputValue(), firstFace);
      });

      test("a click on the words strip and on a text of the stage puts the cursor in its box", async () => {
        await freshPage();
        await logIn(page);
        const folder = await makeProject(page, `Clicks ${size.name}`, "long", (project) => {
          project.scenes = [makeScene(project, "text_card", "Hearts of glass", "s1", {own: true})];
        });
        await openProject(page, folder);
        await showPanel("View");
        await waitForHeader(page, "Hearts of glass");
        if (size.name !== "phone") {     // a phone's View tab holds no words strip
          await page.getByRole("button", {name: "The words of this animation"}).click();
          await page.waitForFunction(() => document.activeElement && document.activeElement.getAttribute("aria-label") === "What the voice says in animation 1",
                                     undefined, {timeout: SEEN_LIMIT_MS});
          await showPanel("View");
        }
        await page.waitForFunction(() => document.querySelector("[data-testid=frame]")?.dataset.pageState === "drawn", undefined, {timeout: SEEN_LIMIT_MS});
        await waitForHeader(page, "Hearts of glass");
        // the stage is measured again when its tab is shown: wait until it has its real size, and one more frame for the page to take it
        await page.waitForFunction(() => document.querySelector(".frame").getBoundingClientRect().width > 100, undefined, {timeout: SEEN_LIMIT_MS});
        await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
        const point = await page.evaluate(() => {
          const frame = document.querySelector("iframe[title='Scene page']:not(.loading)");
          const rect = frame.contentDocument.querySelector(".d2v-header").getBoundingClientRect();
          const frameRect = frame.getBoundingClientRect();
          const scale = frameRect.width / frame.clientWidth;
          const x = frameRect.left + (rect.left + rect.width / 2) * scale;
          const y = frameRect.top + (rect.top + rect.height / 2) * scale;
          const under = frame.contentDocument.elementsFromPoint((x - frameRect.left) / scale, (y - frameRect.top) / scale)
            .map((element) => `${element.tagName}.${element.className}:${(element.textContent || "").slice(0, 20)}`);
          return {x, y, scale, header: [rect.left, rect.top, rect.width, rect.height], clientWidth: frame.clientWidth, under};
        });
        if (isPhone) {
          await page.touchscreen.tap(point.x, point.y);
        } else {
          await page.mouse.click(point.x, point.y);
        }
        try {
          await page.waitForFunction(() => document.activeElement && document.activeElement.getAttribute("aria-label") === "Scene title",
                                     undefined, {timeout: SEEN_LIMIT_MS});
        } catch (error) {
          const state = await page.evaluate(() => ({
            active: document.activeElement && (document.activeElement.getAttribute("aria-label") || document.activeElement.tagName),
            tabs: [...document.querySelectorAll("[role=tab][aria-selected=true]")].map((tab) => tab.textContent),
            titleBox: Boolean(document.querySelector("[aria-label='Scene title']")),
          }));
          await shot("stage-click-failed");
          throw new Error(`the click at ${JSON.stringify(point)} put the cursor nowhere useful: ${JSON.stringify(state)}`);
        }
        await shot("stage-click");
      });

      test("add, copy and move are taken back by Undo", async () => {
        await freshPage();
        await logIn(page);
        const folder = await makeProject(page, `Undo ${size.name}`, "long", (project) => {
          project.scenes = [makeScene(project, "text_card", "First", "s1", {own: true}), makeScene(project, "text_card", "Second", "s2", {own: true})];
        });
        await openProject(page, folder);
        await showPanel("Scenes");
        await addTextCardScene();
        assert.equal((await readTitles()).length, 3);
        await noticeUndo().click();
        assert.deepEqual(await readTitles(), ["First", "Second"], "the added scene is gone");
        await showPanel("Scenes");
        await sceneList().getByRole("button", {name: "Copy"}).click();
        assert.equal((await readTitles()).length, 3);
        await noticeUndo().click();
        assert.deepEqual(await readTitles(), ["First", "Second"], "the copy is gone");
        await showPanel("Scenes");
        await sceneList().getByRole("button", {name: "Move scene down"}).click();
        assert.deepEqual(await readTitles(), ["Second", "First"]);
        await noticeUndo().click();
        assert.deepEqual(await readTitles(), ["First", "Second"], "the scene is back in its place");
      });

      test("the Make dialogs list what looks unfinished, each line opens its scene, and a scene can be previewed alone", async () => {
        await freshPage();
        await logIn(page);
        const folder = await makeProject(page, `Check ${size.name}`, "long", (project) => {
          project.scenes = [makeScene(project, "text_card", "Done", "s1", {own: true}), makeScene(project, "pie", "Pie", "s2")];
        });
        await openProject(page, folder);
        const requests = [];
        await page.route("**/api/projects/*/preview-video", (route) => {
          if (route.request().method() === "POST") {
            requests.push(route.request().postData());
            route.fulfill({status: 200, contentType: "application/json", body: JSON.stringify({status: "failed", message: "stopped for the test"})});
          } else {
            route.continue();
          }
        });
        const openMake = async (wayName) => {
          await page.getByRole("button", {name: "Make the video"}).click();
          await page.getByRole("menuitem", {name: wayName}).click();
        };
        await openMake("Fast preview");
        const check = page.getByRole("region", {name: "Not finished yet"});
        await check.waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await check.textContent(), /Not finished yet\. You can make it anyway/);
        assert.ok(await check.getByRole("button").count() >= 2, "the unfinished scene has a name line and an example line");
        await shot("make-check");
        await expectNoSidewaysOverflow(page, "the fast preview dialog");
        await page.getByRole("button", {name: "Close"}).click();
        await openMake("Full video");
        await page.getByRole("region", {name: "Not finished yet"}).waitFor({timeout: SEEN_LIMIT_MS});
        await page.getByRole("region", {name: "Not finished yet"}).getByRole("button", {name: /^Scene 2 \(Pie\)/}).first().click();
        await page.getByRole("dialog").waitFor({state: "detached"});
        await showPanel("Scenes");
        assert.equal(await sceneList().locator("[aria-current='true']").getAttribute("aria-label"), "Scene 2: Pie", "the line opened its scene");
        await openMake("Fast preview");
        await page.getByRole("button", {name: "Preview scene 2 only"}).click();
        await page.getByTestId("preview-failed").waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(requests.length, 1);
        assert.equal(JSON.parse(requests[0]).sceneId, "s2", "the request names the scene to preview alone");
      });

      if (!isPhone) {
        test("adding a scene from the component bar keeps the part of the scene that was open", async () => {
          await freshPage();
          await logIn(page);
          const folder = await makeProject(page, `Part ${size.name}`, "long", (project) => {
            project.scenes = [makeScene(project, "text_card", "First", "s1", {own: true})];
          });
          await openProject(page, folder);
          await showPart("Voice");
          await page.getByRole("toolbar", {name: "Components"}).getByRole("button", {name: "Add flowchart"}).click();
          assert.equal((await readTitles()).length, 2);
          assert.equal(await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Voice"}).getAttribute("aria-selected"), "true",
                       "the Words part stays open for the new scene");
          await page.getByLabel("What the voice says in animation 1").waitFor({timeout: SEEN_LIMIT_MS});
        });

        test("a scene is dragged to another place, and Alt with an arrow key moves it", async () => {
          await freshPage();
          await logIn(page);
          const folder = await makeProject(page, `Drag ${size.name}`, "long", (project) => {
            project.scenes = ["One", "Two", "Three"].map((title, place) => makeScene(project, "text_card", title, `s${place + 1}`, {own: true}));
          });
          await openProject(page, folder);
          const cards = sceneList().locator(".scene-card");
          const last = await cards.nth(2).boundingBox();
          await cards.nth(0).dragTo(cards.nth(2), {targetPosition: {x: 20, y: last.height - 4}});
          assert.deepEqual(await readTitles(), ["Two", "Three", "One"], "the first scene went below the last");
          await noticeUndo().click();
          assert.deepEqual(await readTitles(), ["One", "Two", "Three"], "Undo puts it back");
          await cards.nth(2).focus();
          await page.keyboard.press("Alt+ArrowUp");
          assert.deepEqual(await readTitles(), ["One", "Three", "Two"], "Alt and the up arrow moved the scene up one place");
          await shot("drag");
        });

        test("a scene is dragged by its grip on the timeline", async () => {
          await freshPage();
          await logIn(page);
          const folder = await makeProject(page, `Timeline drag ${size.name}`, "long", (project) => {
            project.scenes = ["One", "Two", "Three"].map((title, place) => makeScene(project, "text_card", title, `s${place + 1}`, {own: true}));
          });
          await openProject(page, folder);
          const blocks = page.getByRole("group", {name: "Timeline"}).locator(".timeline-scene");
          await blocks.nth(2).waitFor({timeout: SEEN_LIMIT_MS});
          const last = await blocks.nth(2).boundingBox();
          await blocks.nth(0).locator(".timeline-scene-handle").dragTo(blocks.nth(2), {targetPosition: {x: last.width - 4, y: 10}});
          assert.deepEqual(await readTitles(), ["Two", "Three", "One"], "the first scene went after the last one");
          await noticeUndo().click();
          assert.deepEqual(await readTitles(), ["One", "Two", "Three"], "Undo puts it back");
        });
      }
    });
  }
});
