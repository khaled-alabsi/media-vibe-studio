// The start screen lets the person choose the first scene's tool: one click (a desktop with a mouse) or one tap (an iPhone
// 13 with a finger) on "Chalkboard" makes the project and opens it on an empty board; "Another tool" opens the tool picker and
// the picked tool's example is the first scene; "Create project" still starts with the title card. Nothing here calls a model.
// Run: node --test --test-timeout=900000 studio/tests/start_first_tool.e2e.test.mjs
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
const STEP_LIMIT_MS = 20000;            // one step of the page: a button drawn, a project opened
const SIZE_LIST = [["phone", devices["iPhone 13"]], ["desktop", {viewport: {width: 1440, height: 900}}]];
const WIDTH_LIST = [320, 390, 1440];
const PYTHON_PATH = process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python";

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    // on Windows npm is a .cmd file, which only a shell starts
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8", shell: process.platform === "win32"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-start-first-tool-e2e-"));
  const usersFile = path.join(projectsDir, "users.json");
  writeFileSync(usersFile, JSON.stringify({admin: "admin"}));
  serverUrl = await new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, PYTHON_PATH),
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

// Log in and wait for the start screen's New project form.
async function openStartScreen(page) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").waitFor();
}

// One click with a mouse, one tap with a finger; every one is counted, since the number of gestures is what a person feels.
function makePointer(page, isPhone) {
  const pointer = {count: 0};
  pointer.press = async (locator) => {
    pointer.count += 1;
    await (isPhone ? locator.tap() : locator.click());
  };
  return pointer;
}

// Give me the project the page opened, as the server holds it.
async function readOpenedProject(page) {
  await page.getByRole("button", {name: "All projects"}).waitFor({timeout: STEP_LIMIT_MS});
  const folder = new URL(page.url()).hash.replace("#/project/", "");
  const answer = await page.request.get(`${serverUrl}/api/projects/${folder}`);
  assert.equal(answer.status(), 200);
  return answer.json();
}

for (const [kindName, options] of SIZE_LIST) {
  const isPhone = kindName === "phone";
  describe(`the first scene's tool on the start screen (${kindName})`, () => {
    test("one press on Chalkboard makes the project and opens it on an empty board, ready for its first word (defect)", async () => {
      // Defect: a new project always started with a title card, so an empty chalkboard took 6 clicks (10 taps on a phone):
      // Change tool, a search, a card, then "Remove the example". Fix: the start screen offers "Chalkboard" first; one press
      // makes the project and opens it on that scene with an empty board.
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.setDefaultTimeout(STEP_LIMIT_MS);
      page.on("pageerror", (error) => { throw error; });
      try {
        await openStartScreen(page);
        const pointer = makePointer(page, isPhone);
        await page.getByLabel("Project name").fill(`Board ${kindName}`);
        await pointer.press(page.getByRole("button", {name: "Start with a chalkboard"}));
        const project = await readOpenedProject(page);
        assert.equal(pointer.count, 1, "one click or tap from the typed name to the board");
        assert.equal(project.scenes.length, 1);
        const [scene] = project.scenes;
        assert.equal(scene.template, "chalkboard");
        assert.deepEqual(scene.data.cells || [], [], "the example's words are not on the new board");
        assert.equal(scene.titleIsDefault, true);
        assert.equal(scene.avatar.size, "small");
        await page.getByText("The board is empty", {exact: false}).first().waitFor();
        const addWord = page.getByRole("button", {name: "Add word", exact: true});
        await addWord.waitFor();
        assert.equal(await addWord.isEnabled(), true);
        if (isPhone) {
          assert.equal(await page.getByRole("tab", {name: "View"}).getAttribute("aria-selected"), "true", "a phone opens on the View tab");
        }
        // the first word goes in with one more press, and the board is no longer empty
        await pointer.press(addWord);
        await page.getByRole("button", {name: "Add word", exact: true}).waitFor();
        assert.equal(pointer.count, 2);
      } finally {
        await context.close();
      }
    });

    test("Another tool opens the tool picker, and the tool picked is the first scene with its example", async () => {
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.setDefaultTimeout(STEP_LIMIT_MS);
      page.on("pageerror", (error) => { throw error; });
      try {
        await openStartScreen(page);
        const pointer = makePointer(page, isPhone);
        await page.getByLabel("Project name").fill(`Pie ${kindName}`);
        await pointer.press(page.getByRole("button", {name: "Start with another tool"}));
        await pointer.press(page.getByRole("button", {name: "Tool pie", exact: true}));
        const project = await readOpenedProject(page);
        assert.equal(pointer.count, 2, "two presses: the picker, then the tool");
        assert.equal(project.scenes.length, 1);
        assert.equal(project.scenes[0].template, "pie");
        assert.equal(project.scenes[0].title, "Pie");
      } finally {
        await context.close();
      }
    });

    test("Create project still starts with the title card, and the first-tool buttons wait for a name", async () => {
      const context = await browser.newContext(options);
      const page = await context.newPage();
      page.setDefaultTimeout(STEP_LIMIT_MS);
      page.on("pageerror", (error) => { throw error; });
      try {
        await openStartScreen(page);
        const pointer = makePointer(page, isPhone);
        assert.equal(await page.getByRole("button", {name: "Start with a chalkboard"}).isDisabled(), true, "no name yet");
        assert.equal(await page.getByRole("button", {name: "Start with another tool"}).isDisabled(), true, "no name yet");
        await page.getByLabel("Project name").fill(`Card ${kindName}`);
        await pointer.press(page.getByRole("button", {name: "Create project"}));
        const project = await readOpenedProject(page);
        assert.equal(project.scenes.length, 1);
        assert.equal(project.scenes[0].template, "chapter");
        assert.equal(project.scenes[0].avatar.size, "large");
      } finally {
        await context.close();
      }
    });
  });
}

test("a project started with another tool saves its first change with no warning about another window (defect)", async () => {
  const context = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await context.newPage();
  page.setDefaultTimeout(STEP_LIMIT_MS);
  page.on("pageerror", (error) => { throw error; });
  try {
    await openStartScreen(page);
    await page.getByLabel("Project name").fill("One window only");
    await page.getByRole("button", {name: "Start with another tool"}).click();
    await page.getByRole("button", {name: "Tool flowchart", exact: true}).click();
    const nameBox = page.getByRole("textbox", {name: "Scene title", exact: true});
    await nameBox.waitFor();   // the editor opens after the start screen's own save, so the next save is the editor's
    const saved = page.waitForResponse((response) => response.request().method() === "PUT" && response.url().includes("/projects/"));
    await nameBox.fill("Login steps");
    const answer = await (await saved).json();
    assert.equal(answer.changedElsewhere, false, "the only window was taken for another one");
  } finally {
    await context.close();
  }
});

describe("the first-scene choice fits every screen", () => {
  for (const width of WIDTH_LIST) {
    test(`at ${width} px nothing runs past the side, and each button is at least 40 px tall`, async () => {
      const context = await browser.newContext({viewport: {width, height: 800}, hasTouch: width < 820});
      const page = await context.newPage();
      page.setDefaultTimeout(STEP_LIMIT_MS);
      try {
        await openStartScreen(page);
        await page.getByLabel("Project name").fill("A rather long name for a project that fills the line");
        await expectNoSidewaysOverflow(page, `the start screen at ${width} px`);
        for (const name of ["Start with a chalkboard", "Start with another tool"]) {
          const box = await page.getByRole("button", {name}).boundingBox();
          assert.ok(box.height >= 40, `${name} is ${box.height} px tall`);
          assert.ok(box.x >= 0 && box.x + box.width <= width, `${name} stands inside the screen`);
        }
        await page.getByRole("button", {name: "Start with another tool"}).click();
        await page.getByRole("button", {name: "Tool pie", exact: true}).waitFor();
        await expectNoSidewaysOverflow(page, `the tool picker at ${width} px`);
      } finally {
        await context.close();
      }
    });
  }
});
