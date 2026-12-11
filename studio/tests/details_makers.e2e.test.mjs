// The details panel's makers in a real browser, at a desktop size and on a phone with touch: words written by a model,
// the voice spoken by Kokoro, a picture and a face. The model hosts are a fake one (studio/tests/fake_model_host.py), so
// no real model is loaded or called; the voice is really spoken by Kokoro. A second server with no host shows the plain
// message. Screenshots at 320, 768 and 1440 px go to temp/details/.
// Run: node --test --test-timeout=600000 studio/tests/details_makers.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {openSection, sectionButton} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "details");
const READY_LIMIT_MS = 180000;
const VIEW_READY_LIMIT_MS = 60000;
const MAKE_LIMIT_MS = 60000;            // Kokoro loads its model on the first voice
const DESKTOP = {viewport: {width: 1440, height: 900}};
const PHONE = devices["iPhone 13"];
const DEAD_HOST = "http://127.0.0.1:1/v1";

let browser;
let fakeHost;                           // {process, url}
let serverUrl;                          // the studio with the fake hosts
let noHostUrl;                          // the studio whose language host is dead and whose picture host is not set
const processList = [];
const folderList = [];

function startProcess(command, argumentList, readyPattern, environment = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, argumentList, {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"],
                                                env: {...process.env, ...environment}});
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

function startStudio(environment) {
  const projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-makers-"));
  folderList.push(projectsDir);
  return startProcess(path.join(REPO_ROOT, ".venv/bin/python"),
                      ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                      /Media Vibe Studio on (http:\/\/[^/]+)\//, environment);
}

before(async () => {
  const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
  assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  mkdirSync(SHOT_DIR, {recursive: true});
  const fakeUrl = await startProcess(path.join(REPO_ROOT, ".venv/bin/python"), ["studio/tests/fake_model_host.py"],
                                     /fake model host on (http:\/\/\S+)/);
  fakeHost = {url: fakeUrl};
  [serverUrl, noHostUrl] = await Promise.all([
    startStudio({MVS_LM_URL: fakeUrl, MVS_LM_MODEL: "fake-language-model", MVS_PICTURE_URL: fakeUrl}),
    startStudio({MVS_LM_URL: DEAD_HOST, MVS_PICTURE_URL: ""}),
  ]);
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  processList.forEach((child) => child.kill());
  folderList.forEach((folder) => rmSync(folder, {recursive: true, force: true}));
});

async function openNewProject(page, url, name) {
  await page.goto(url);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: /^Short/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  await page.frameLocator("iframe[title='Scene page']").locator(".d2v-header").waitFor({timeout: VIEW_READY_LIMIT_MS});
}

async function showSettings(page, isPhone, partName) {
  if (isPhone) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).tap();
  }
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: partName}).click();
}

async function expectNoSidewaysScroll(page, where) {
  const sizes = await page.evaluate(() => ({scroll: document.documentElement.scrollWidth, screen: window.innerWidth}));
  assert.ok(sizes.scroll <= sizes.screen, `${where}: the page scrolls sideways (${sizes.scroll} > ${sizes.screen})`);
}

for (const [screenName, options, isPhone] of [["desktop", DESKTOP, false], ["phone", PHONE, true]]) {
  describe(`the makers of the details panel on a ${screenName}`, () => {
    let context;
    let page;
    const projectName = `Makers ${screenName}`;

    before(async () => {
      context = await browser.newContext(options);
      page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      await openNewProject(page, serverUrl, projectName);
    });
    after(async () => context.close());

    test("the model writes the words of each animation, and the owner keeps them", async () => {
      await showSettings(page, isPhone, "Voice");
      await page.getByRole("button", {name: "+ Animation"}).click();
      await openSection(page, "Write with the model");
      await sectionButton(page, "Write with the model").click();
      const draft = page.getByRole("group", {name: "Words the model wrote"});
      await draft.waitFor();
      assert.equal(await draft.getByRole("listitem").count(), 2, "one sentence for each of the 2 animations");
      assert.match(await draft.getByRole("listitem").first().textContent(), new RegExp(`^Part 1 of ${projectName}`));
      await draft.getByRole("button", {name: "Use these words"}).click();
      assert.match(await page.getByLabel("What the voice says in animation 2").inputValue(), new RegExp(`^Part 2 of ${projectName}`));
      await draft.waitFor({state: "detached"});
      await page.screenshot({path: path.join(SHOT_DIR, `words-${screenName}.png`)});
    });

    test("the voice of an animation is really spoken by Kokoro and played on the page", async () => {
      await showSettings(page, isPhone, "Voice");
      await page.getByLabel("What the voice says in animation 1").fill("The heart pumps blood around the whole body.");
      await page.getByRole("button", {name: "Make the voice of animation 1"}).click();
      const player = page.getByLabel("Voice of animation 1", {exact: true});
      await player.waitFor({timeout: MAKE_LIMIT_MS});
      await page.waitForFunction(() => {
        const audio = document.querySelector("audio");
        return audio && audio.readyState >= 1 && audio.duration > 1.5 && audio.duration < 8;
      }, null, {timeout: MAKE_LIMIT_MS});
      assert.match(await player.getAttribute("src"), /^api\/projects\/[a-z0-9-]+\/media\/voice-[0-9a-f]{16}\.wav$/);
      await page.screenshot({path: path.join(SHOT_DIR, `voice-${screenName}.png`)});
    });

    test("a picture is made from a prompt, kept in the scene, and listed with its prompt", async () => {
      await showSettings(page, isPhone, "Picture");
      await sectionButton(page, "Make a picture").waitFor();
      assert.equal(await sectionButton(page, "Make a picture").isDisabled(), true, "no prompt, no picture");
      await page.getByLabel("Picture prompt").fill("a red heart on a wooden table");
      await sectionButton(page, "Make a picture").click();
      const made = page.getByRole("img", {name: "Made picture: a red heart on a wooden table"});
      await made.waitFor({timeout: MAKE_LIMIT_MS});
      await page.waitForFunction(() => [...document.images].some((image) => image.alt.startsWith("Made picture") && image.naturalWidth > 0));
      await page.getByRole("button", {name: "Keep in this scene"}).click();
      const list = page.getByRole("list", {name: "Pictures and recordings of this project"});
      await list.getByText("a red heart on a wooden table").waitFor();
      assert.equal(await list.getByRole("button", {name: "In this scene"}).getAttribute("aria-pressed"), "true");
      await expectNoSidewaysScroll(page, "the picture part");
      await page.screenshot({path: path.join(SHOT_DIR, `picture-${screenName}.png`)});
    });

    test("a face is made from a description and becomes the scene's avatar face", async () => {
      await showSettings(page, isPhone, "Avatar");
      await page.getByLabel("Face prompt").fill("a man of 40 with a grey beard and glasses");
      await sectionButton(page, "Make a face").click();
      await page.getByRole("img", {name: /^Made face/}).waitFor({timeout: MAKE_LIMIT_MS});
      const saved = page.waitForResponse((response) => response.request().method() === "PUT"
        && (response.request().postData() || "").includes("madeFaces"));   // the page saves after a pause; read the save
      await page.getByRole("button", {name: "Use in this scene"}).click();
      await saved;
      assert.match(await page.getByLabel("Avatar face").inputValue(), /^made:face-[0-9a-f]{16}\.png$/);
      assert.match(await page.getByLabel("Avatar face").locator("option:checked").textContent(), /^Made: a man of 40/);
      if (isPhone) {
        await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).tap();
      }
      const style = await page.getByTestId("avatar").getAttribute("style");
      assert.match(style, /\/media\/face-[0-9a-f]{16}\.png/);
      await expectNoSidewaysScroll(page, "the avatar part");
      await showSettings(page, isPhone, "Avatar");
      await page.screenshot({path: path.join(SHOT_DIR, `face-${screenName}.png`)});
    });

    test("the made pictures and faces are still there after a reload", async () => {
      await page.reload();
      await page.getByRole("button", {name: "All projects"}).waitFor();
      await showSettings(page, isPhone, "Picture");
      await page.getByRole("list", {name: "Pictures and recordings of this project"}).getByText("a red heart on a wooden table").waitFor();
      await page.waitForFunction(() => [...document.images].some((image) => image.alt === "a red heart on a wooden table" && image.naturalWidth > 0));
    });
  });
}

describe("with no model host that answers", () => {
  test("each maker says in plain words that no host answers, and the page keeps working", async () => {
    const context = await browser.newContext(DESKTOP);
    const page = await context.newPage();
    try {
      await openNewProject(page, noHostUrl, "No host");
      await showSettings(page, false, "Voice");
      await openSection(page, "Write with the model");
      await sectionButton(page, "Write with the model").click();
      await page.getByRole("alert").filter({hasText: `No language model host answers at ${DEAD_HOST}`}).waitFor();
      await page.screenshot({path: path.join(SHOT_DIR, "no-host-words-desktop.png")});
      await showSettings(page, false, "Picture");
      await page.getByLabel("Picture prompt").fill("a heart");
      await sectionButton(page, "Make a picture").click();
      await page.getByRole("alert").filter({hasText: "No picture host is set"}).waitFor();
      await showSettings(page, false, "Voice");
      await page.getByLabel("What the voice says in animation 1").fill("Still typing works.");
      assert.equal(await page.getByLabel("What the voice says in animation 1").inputValue(), "Still typing works.");
    } finally {
      await context.close();
    }
  });
});

async function pickTool(page, toolName) {
  await page.getByRole("button", {name: "Change tool"}).click();
  await page.getByLabel("Search tools").fill(toolName);
  await page.getByRole("button", {name: `Tool ${toolName}`, exact: true}).click();
}

describe("the actions editor and the content form of the details panel", () => {
  for (const width of [320, 768, 1440]) {
    test(`an animation with long words never pushes its actions past the panel at ${width} px defect`, async () => {
      // Seen: an animation whose words are one long sentence made its row, its action select and its hint wider than the
      // panel, cut off at the right edge. Fix: the animation's column may shrink, so the words end in an ellipsis.
      const isPhone = width < 820;
      const context = await browser.newContext(isPhone ? {...PHONE, viewport: {width, height: 700}} : {viewport: {width, height: 900}});
      const page = await context.newPage();
      try {
        await openNewProject(page, serverUrl, `Long words ${width}`);
        await showSettings(page, isPhone, "Voice");
        await page.getByLabel("What the voice says in animation 1").fill("Two matrices of the same size can be added, and the rule fits in one sentence.");
        await showSettings(page, isPhone, "Tool");
        await page.getByLabel("Action 1 of animation 1", {exact: true}).waitFor();
        const overflowList = await page.evaluate(() => {
          const panelRight = document.querySelector(".details").getBoundingClientRect().right;
          return [...document.querySelectorAll(".details .animation, .details .event, .details .event-select")]
            .filter((element) => element.getBoundingClientRect().right > panelRight + 1)
            .map((element) => element.className.slice(0, 30));
        });
        assert.deepEqual(overflowList, [], "nothing of the actions runs past the panel's right edge");
        await expectNoSidewaysScroll(page, `the actions at ${width}`);
        await page.screenshot({path: path.join(SHOT_DIR, `animation-long-words-${width}.png`)});
      } finally {
        await context.close();
      }
    });
  }

  test("the content form shows the scene's own data after a change of tool defect", async () => {
    // Reported: after Change tool from chalkboard to chapter the form's "title" box showed the value from before. Not
    // seen in this page's own build; this test keeps the form tied to the scene's data through two tool changes.
    const context = await browser.newContext(DESKTOP);
    const page = await context.newPage();
    try {
      await openNewProject(page, serverUrl, "Stale form");
      await showSettings(page, false, "Tool");
      const readForm = async () => [await page.getByLabel("Title of the chapter", {exact: true}).inputValue(),
                                    await page.getByLabel("Small line above the title", {exact: true}).inputValue()];
      const held = await readForm();
      await pickTool(page, "chalkboard");
      await pickTool(page, "chapter");
      // back in the tool it was changed away from, the scene holds what it held there, and the form says the same
      assert.deepEqual(await readForm(), held);
      assert.equal(await page.getByRole("textbox", {name: "Scene title"}).inputValue(), "Stale form", "the scene's own title stays");
    } finally {
      await context.close();
    }
  });

  test("an action target the content no longer holds is shown as missing, removable, and listed as a problem defect", async () => {
    // Seen: after the content was replaced through "Edit as JSON", an animation's action still named `wir`; the page showed
    // only the ids the data holds, so `wir` was invisible and unremovable, and the build refused the scene. Fix: the
    // missing target shows as "wir (missing)", a tap removes it, and the Scene part lists it under Problems.
    const context = await browser.newContext(DESKTOP);
    const page = await context.newPage();
    try {
      await openNewProject(page, serverUrl, "Missing target");
      await showSettings(page, false, "Tool");
      await pickTool(page, "chalkboard");
      await page.getByRole("button", {name: "Edit as JSON"}).click();
      await page.getByLabel("Content as JSON").fill('{"cells": [{"id": "a", "text": "a", "stage": 1}], "sentences": [{"id": "rule", "text": "a"}]}');
      const missing = page.getByRole("button", {name: "wir (missing)"});
      await missing.first().waitFor();
      assert.equal(await missing.count(), 2, "the example names wir in animation 1 and in animation 3");
      await showSettings(page, false, "Scene");
      const problems = page.getByRole("list", {name: "Problems"});
      await problems.getByText("Animation 1: the action write names wir").waitFor();
      await problems.getByText("Animation 3: the action mark names wir").waitFor();
      await showSettings(page, false, "Tool");
      await missing.first().click();
      await missing.first().click();
      await missing.first().waitFor({state: "detached"});
      await showSettings(page, false, "Scene");
      await page.getByText("the action write names wir").waitFor({state: "detached"});
    } finally {
      await context.close();
    }
  });
});

describe("the details panel at the smallest and middle widths", () => {
  for (const width of [320, 768, 1440]) {
    test(`shows the Words, Picture and Avatar parts inside a ${width} px screen`, async () => {
      const isPhone = width < 820;
      const colorScheme = width === 768 ? "dark" : "light";   // the middle width is also looked at in the dark scheme
      const context = await browser.newContext(isPhone ? {...PHONE, viewport: {width, height: 700}, colorScheme}
                                                       : {viewport: {width, height: 900}, colorScheme});
      const page = await context.newPage();
      try {
        await openNewProject(page, serverUrl, `Width ${width}`);
        await showSettings(page, isPhone, "Voice");
        await openSection(page, "Write with the model");
        await sectionButton(page, "Write with the model").click();
        await page.getByRole("group", {name: "Words the model wrote"}).waitFor();
        await expectNoSidewaysScroll(page, `Words at ${width}`);
        await page.screenshot({path: path.join(SHOT_DIR, `width-${width}-words.png`)});
        await showSettings(page, isPhone, "Picture");
        await page.getByLabel("Picture prompt").fill("a blue whale under the ice");
        await sectionButton(page, "Make a picture").click();
        await page.getByRole("button", {name: "Keep in this scene"}).waitFor({timeout: MAKE_LIMIT_MS});
        await expectNoSidewaysScroll(page, `Picture at ${width}`);
        await page.screenshot({path: path.join(SHOT_DIR, `width-${width}-picture.png`)});
        await showSettings(page, isPhone, "Avatar");
        await page.getByLabel("Face prompt").fill("an older woman with white hair");
        await sectionButton(page, "Make a face").click();
        await page.getByRole("button", {name: "Use in this scene"}).waitFor({timeout: MAKE_LIMIT_MS});
        await expectNoSidewaysScroll(page, `Avatar at ${width}`);
        await page.screenshot({path: path.join(SHOT_DIR, `width-${width}-face.png`)});
        const tabBox = await page.getByRole("tablist", {name: "Part of the scene"}).boundingBox();
        assert.ok(tabBox.x >= 0 && tabBox.x + tabBox.width <= width + 1, "the part tabs fit the screen");
      } finally {
        await context.close();
      }
    });
  }
});
