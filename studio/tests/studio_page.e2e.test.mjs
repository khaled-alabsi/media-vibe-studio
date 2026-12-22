// The studio page in a real browser, at a desktop size and on a phone with touch: every feature of FEATURES.md that the
// owner sees. It builds the page, starts its own servers on free ports with their own projects folders (removed at the
// end), one at the root and one under a base path.
// Run: node --test studio/tests/studio_page.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow, findLookFaults, openSection} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const VIEW_READY_LIMIT_MS = 60000;      // d2v builds a scene's timeline, then the tool page draws it
const DESKTOP = {viewport: {width: 1440, height: 900}};
const PHONE = devices["iPhone 13"];     // a phone's screen, touch and pixel ratio, never a narrow desktop window
const USERS = {admin: "admin", sara: "sara-password"};   // the studio's admin, and a second user to share with
const BASE_PATH = "/mac/vibe-studio";   // where a reverse proxy puts the studio on the owner's home server
const SIZE_LIST = [["phone", PHONE, 320], ["phone", PHONE, 390], ["desktop", DESKTOP, 768], ["desktop", DESKTOP, 1100],
                   ["desktop", DESKTOP, 1440]];   // the widths nothing may overflow at

let serverUrl;                          // the studio at the root
let prefixedUrl;                        // the studio started with --base-path
let browser;
const serverList = [];                  // {process, projectsDir}

function startServer(extraArgumentList) {
  return new Promise((resolve, reject) => {
    const projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-e2e-"));
    const usersFile = path.join(projectsDir, "users.json");
    writeFileSync(usersFile, JSON.stringify(USERS));
    const serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                                ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir",
                                 projectsDir, "--users-file", usersFile, ...extraArgumentList],
                                {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    serverList.push({process: serverProcess, projectsDir});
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
}

before(async () => {
  const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
  assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  [serverUrl, prefixedUrl] = await Promise.all([startServer([]), startServer(["--base-path", BASE_PATH])]);
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  for (const {process: serverProcess, projectsDir} of serverList) {
    serverProcess.kill();
    rmSync(projectsDir, {recursive: true, force: true});
  }
});

async function logIn(page, user, url = serverUrl) {
  await page.goto(url);
  await page.getByRole("heading", {name: "Log in"}).waitFor();
  await page.getByLabel("User name").fill(user);
  await page.getByLabel("Password").fill(USERS[user]);
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: `Logged in as ${user}`}).waitFor();   // the start screen's user menu (round 15: it was a line of text)
}

async function createProject(page, name, kindLabel, url = serverUrl) {
  await page.goto(url);
  await page.getByRole("img", {name: "Media Vibe Studio", exact: true}).waitFor();
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: new RegExp(`^${kindLabel}`)}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
}

// Give me the wait for the page's save of the project, the one whose body holds `marker`: no line says "Saved", so the
// save is read from the request the page sends. Start it before the change, await it after.
function waitForSave(page, marker) {
  return page.waitForResponse((response) => response.request().method() === "PUT"
    && /\/api\/projects\/[^/]+$/.test(new URL(response.url()).pathname)
    && (response.request().postData() || "").includes(marker));
}

async function waitForView(page) {
  const frame = page.frameLocator("iframe[title='Scene page']");
  // a scene with the title the studio gave it prints no headline (round 16), so the view is ready when the page says it drew the scene
  await page.locator("[data-testid=frame][data-page-state=drawn]").waitFor({timeout: VIEW_READY_LIMIT_MS});
  await page.getByText("Building the view…").waitFor({state: "hidden", timeout: VIEW_READY_LIMIT_MS});
  return frame;
}

async function expectInsideScreen(page, locator) {
  const box = await locator.boundingBox();
  const size = page.viewportSize();
  assert.ok(box, "the part is shown");
  assert.ok(box.x >= 0 && box.x + box.width <= size.width + 1, `the part fits the screen's width: ${JSON.stringify(box)}`);
}

async function showPanel(page, isPhone, tabName) {
  if (isPhone) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: tabName}).tap();
  }
}

// round 15: on a tabbed layout (a phone, 768 px) the component bar is in a sheet behind the "+" button under the stage; it closes after a pick
async function openComponentBar(page, isTabbed) {
  if (isTabbed) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).click();
    await page.getByRole("button", {name: "Add a part or a scene"}).click();
  }
  return page.getByRole("toolbar", {name: "Components"});
}

// open the details of one part of the scene: Tool, Words, Avatar or Scene
async function showSettings(page, isPhone, partName) {
  await showPanel(page, isPhone, "Details");
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: partName}).click();
}

// Ways A and B: the Make menu's Export for the agent and Fast preview, at every width the page supports. The preview's
// MP4 is H.264 and AAC, which Chrome plays and the browser Playwright bundles does not, so this part runs in Chrome.
const WAYS_SHOT_WIDTHS = [320, 768, 1440];   // the widths a screenshot is kept at, in temp/ways-ab/
const PREVIEW_LIMIT_MS = 240000;             // the voice, the drawing and the joining of a project of one scene

for (const [kindName, options, width] of SIZE_LIST) {
  describe(`the Make menu at ${width} px (${kindName})`, () => {
    test("exports for the agent and makes a fast preview that plays, and nothing runs past the screen", async () => {
      // Chrome's hardware video decoder (VideoToolbox) can stall on a busy Mac: the video stays at readyState 1 and the
      // pipeline then reports an audio render error, for any H.264 file, a plain ffmpeg test clip included. The software
      // decoder plays the same file at once, so the test asks for it: it checks the preview's file, not the Mac's GPU.
      const waysBrowser = await chromium.launch({channel: "chrome", args: ["--disable-accelerated-video-decode"]});
      const context = await waysBrowser.newContext({...options, viewport: {width, height: 800}});
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      const shot = async (name) => {
        if (WAYS_SHOT_WIDTHS.includes(width)) {
          mkdirSync(path.join(REPO_ROOT, "temp", "ways-ab"), {recursive: true});
          await page.screenshot({path: path.join(REPO_ROOT, "temp", "ways-ab", `${name}-${width}.png`)});
        }
      };
      try {
        await logIn(page, "admin");
        await createProject(page, `Ways ${width}`, "Short");
        const folder = `ways-${width}`;
        // the opening card speaks one sentence, put there through the API, as the Words tab would
        const project = await (await context.request.get(`${serverUrl}/api/projects/${folder}`)).json();
        project.scenes[0].animations[0].words = "Welcome. This is the quick look at the whole video.";
        project.scenes[0].animations[0].mood = "happy";
        assert.equal((await context.request.put(`${serverUrl}/api/projects/${folder}`, {data: project})).status(), 200);
        await page.reload();
        await page.getByRole("button", {name: "All projects"}).waitFor();
        await expectNoSidewaysOverflow(page, "the top bar with the Make button");

        // Way A
        await page.getByRole("button", {name: "Make the video"}).click();
        await page.getByRole("menuitem", {name: "Full video"}).waitFor();   // the menu opens with a short fade
        assert.deepEqual(await page.getByRole("menuitem").allTextContents(),
                         ["Export for the agent", "Pre-video", "Fast preview", "Full video", "Check the facts", "Read as a viewer", "Check the pictures",
                          "Make a Short from this video", "Keep as a sample", "Upload to YouTube"]);
        await expectNoSidewaysOverflow(page, "the Make menu");
        await page.getByRole("menuitem", {name: "Export for the agent"}).click();
        const exportDialog = page.getByRole("dialog", {name: "Export for the agent"});
        await exportDialog.getByTestId("export-command").waitFor();
        assert.match(await exportDialog.getByTestId("export-path").textContent(), new RegExp(`${folder}[\\\\/]request$`));     // Windows writes the path with backslashes
        assert.match(await exportDialog.getByTestId("export-command").textContent(), /mvs run --request /);
        assert.match(await exportDialog.textContent(), /1 scene saved\./);
        const zipAddress = await exportDialog.getByRole("link", {name: "Download as a zip"}).getAttribute("href");
        const zip = await context.request.get(new URL(zipAddress, page.url()).href);
        assert.equal(zip.status(), 200);
        assert.equal((await zip.body()).subarray(0, 2).toString(), "PK");
        await expectNoSidewaysOverflow(page, "the export dialog");
        await shot("export");
        await page.keyboard.press("Escape");

        // Way B
        await page.getByRole("button", {name: "Make the video"}).click();
        await page.getByRole("menuitem", {name: "Fast preview"}).click();
        const previewDialog = page.getByRole("dialog", {name: "Fast preview"});
        await previewDialog.getByRole("button", {name: "Make the preview"}).click();
        // the bar's filled part is 0 px wide while the voice is made, which Playwright counts as hidden: wait for the
        // line under the bar, which shows from the first moment of the job
        await previewDialog.getByTestId("preview-message").waitFor();
        assert.equal(await previewDialog.getByRole("progressbar").count(), 1, "the preview shows its progress bar");
        await expectNoSidewaysOverflow(page, "the preview dialog while it works");
        await previewDialog.getByTestId("preview-video").waitFor({timeout: PREVIEW_LIMIT_MS});
        await page.waitForFunction(() => document.querySelector("video").readyState >= 2, null, {timeout: 20000});
        const video = await previewDialog.getByTestId("preview-video").evaluate((element) => ({
          seconds: element.duration, width: element.videoWidth, height: element.videoHeight}));
        assert.ok(video.seconds > 3, `the preview plays and lasts ${video.seconds} s`);
        assert.deepEqual([video.width, video.height], [540, 960], "a quarter of the Short's pixels");
        assert.match(await previewDialog.getByTestId("preview-speed").textContent(), /s of work for each second of video/);
        await expectNoSidewaysOverflow(page, "the preview dialog with the video");
        assert.deepEqual(await findLookFaults(page), [], "the preview dialog paints no gradient and no purple");
        await shot("preview");
        await page.emulateMedia({colorScheme: "dark"});
        await expectNoSidewaysOverflow(page, "the preview dialog in the dark scheme");
        await shot("preview-dark");
        await page.keyboard.press("Escape");
      } finally {
        await context.close();
        await waysBrowser.close();
      }
    });
  });
}

async function readChosenPart(page) {
  return page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {selected: true}).textContent();
}

for (const [screenName, options, isPhone] of [["desktop", DESKTOP, false], ["phone", PHONE, true]]) {
  describe(`the studio on a ${screenName}`, () => {
    let context;
    let page;

    before(async () => {
      context = await browser.newContext(options);
      page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
    });
    after(async () => context.close());

    test("asks for a login, refuses a wrong password, and lets admin in", async () => {
      await page.goto(serverUrl);
      await page.getByLabel("User name").fill("admin");
      await page.getByLabel("Password").fill("wrong");
      await page.getByRole("button", {name: "Log in"}).click();
      await page.getByRole("alert").filter({hasText: "wrong"}).waitFor();
      await logIn(page, "admin");
    });

    test("shows the logo and makes a Short project that opens with its title scene", async () => {
      await createProject(page, `Heart ${screenName}`, "Short");
      assert.match(page.url(), new RegExp(`#/project/heart-${screenName}$`));
      await showPanel(page, isPhone, "Scenes");
      await page.getByRole("button", {name: `Scene 1: Heart ${screenName}`}).waitFor();
      await showPanel(page, isPhone, "View");
      const frame = await waitForView(page);
      assert.equal(await frame.locator(".d2v-header").textContent(), `Heart ${screenName}`);
      await expectInsideScreen(page, page.getByTestId("avatar"));
      assert.equal(await page.getByTestId("avatar").evaluate((element) => getComputedStyle(element).borderRadius), "50%");
    });

    test("adds, copies, moves and deletes scenes, with the total length", async () => {
      await showPanel(page, isPhone, "Scenes");
      const list = page.getByRole("navigation", {name: "Scenes"});
      await (await openComponentBar(page, isPhone)).getByRole("button", {name: "Add word card"}).click();   // the scene list has no "add" button: a scene comes from the component bar
      await showPanel(page, isPhone, "Scenes");
      await list.getByRole("button", {name: "Copy"}).click();
      await showPanel(page, isPhone, "Scenes");
      assert.equal(await list.getByRole("listitem").count(), 3);
      await list.getByRole("button", {name: "Move scene up"}).click();
      await showPanel(page, isPhone, "Scenes");
      const titles = await list.locator(".scene-text strong").allTextContents();
      assert.deepEqual(titles, [`Heart ${screenName}`, "Word card", "Word card"]);   // round 16: a new scene is named by its tool
      await list.getByRole("button", {name: "Delete"}).click();
      await showPanel(page, isPhone, "Scenes");
      assert.equal(await list.getByRole("listitem").count(), 2);
      assert.match(await list.getByLabel("Total length").textContent(), /^Total \d+:\d\d$/);
    });

    test("changes the tool, edits the content and writes an animation, and the view shows it", async () => {
      await showSettings(page, isPhone, "Tool");
      await page.getByRole("button", {name: "Change tool"}).click();
      const picker = page.getByRole("dialog", {name: "Change this scene's tool"});
      await picker.getByLabel("Search tools").fill("pie");
      await picker.getByRole("button", {name: "Tool pie"}).click();
      await showSettings(page, isPhone, "Tool");
      await page.getByLabel("Name of the slice", {exact: true}).first().fill("Search");
      await page.getByRole("group", {name: "Targets"}).nth(1).getByRole("button", {name: "social"}).click();
      await showSettings(page, isPhone, "Voice");
      await page.getByLabel("What the voice says in animation 2").fill("Search brings more than half of all visits.");
      await page.getByLabel("Mood of animation 2").selectOption("excited");
      await showPanel(page, isPhone, "View");
      const frame = await waitForView(page);
      await frame.getByText("Search", {exact: true}).waitFor();
      assert.equal(await page.getByText("Animation 1 of 2").count() + await page.getByText("Animation 2 of 2").count(), 1);   // the pie's 2 animations; the old tool's empty third animation is dropped
    });

    test("sets the avatar to a small circle in a corner, and offers no box defect", async () => {
      // Defect: the owner saw the talking face in a square frame in some scenes, because the page offered "Box" beside
      // "Circle". Fix: the page offers None and Circle only, and the face over the live view is a round one.
      await showSettings(page, isPhone, "Avatar");
      const shapes = page.getByRole("radiogroup", {name: "Avatar shape"});
      assert.equal(await shapes.getByRole("radio", {name: "Box"}).count(), 0, "no Box shape");
      await shapes.getByRole("radio", {name: "Circle"}).click();
      await page.getByLabel("Avatar corner").selectOption("bottom-left");
      await showPanel(page, isPhone, "View");
      const avatar = page.getByTestId("avatar");
      await avatar.waitFor();
      const box = await avatar.boundingBox();
      assert.ok(Math.abs(box.width - box.height) < 1, `the face's frame is as wide as it is tall: ${box.width} x ${box.height}`);
      assert.equal(await avatar.evaluate((element) => getComputedStyle(element).borderRadius), "50%");
      await expectInsideScreen(page, avatar);
    });

    test("shows a problem d2v's checks find, beside the scene", async () => {
      await showSettings(page, isPhone, "Tool");
      await page.getByRole("textbox", {name: "Scene title"}).fill("A title far too long to fit in the corner of the scene");
      await showPanel(page, isPhone, "View");
      await page.getByRole("alert").filter({hasText: "Cannot show this scene yet"}).waitFor({timeout: VIEW_READY_LIMIT_MS});
      await showSettings(page, isPhone, "Scene");
      await page.getByRole("list", {name: "Problems"}).getByText(/characters/).waitFor();
      await showSettings(page, isPhone, "Tool");
      const saved = waitForSave(page, "Where visits come from");
      await page.getByRole("textbox", {name: "Scene title"}).fill("Where visits come from");
      await saved;
    });

    test("keeps the project after a reload, never showing the start screen meanwhile defect", async () => {
      // Defect: a reload showed the start screen while the project was still loading, so the page looked empty and a
      // tap landed on the wrong screen. Fix: the page waits for the project its address names before it shows anything.
      await page.reload();
      await page.getByText(/Loading Media Vibe Studio/).or(page.getByRole("button", {name: "All projects"})).first().waitFor();
      assert.equal(await page.getByRole("button", {name: "Create project"}).count(), 0, "no start screen on a reload");
      await page.getByRole("button", {name: "All projects"}).waitFor();
      await showPanel(page, isPhone, "Scenes");
      const titles = await page.getByRole("navigation", {name: "Scenes"}).locator(".scene-text strong").allTextContents();
      assert.deepEqual(titles, [`Heart ${screenName}`, "Where visits come from"]);
    });

    test("the tool picker fits the screen and lists the tool named by the search first defect", async () => {
      // Defect: on a phone the picker ran past the bottom of the screen, so a found tool could not be tapped, and
      // "pie" listed "agenda" first because its description holds "pieces". Fix: the picker is as tall as the screen
      // with its list scrolling inside it, and tools whose name holds the words come first.
      await showSettings(page, isPhone, "Tool");
      await page.getByRole("button", {name: "Change tool"}).click();
      const picker = page.getByRole("dialog", {name: "Change this scene's tool"});
      await picker.getByLabel("Search tools").fill("pie");
      const pickerBox = await picker.boundingBox();
      assert.ok(pickerBox.y + pickerBox.height <= page.viewportSize().height, "the picker ends inside the screen");
      assert.equal(await picker.locator(".tool-row strong").first().textContent(), "pie");
      await picker.getByRole("button", {name: "Close"}).click();
    });

    test("a tool tapped in the component bar adds a scene after the current one and leaves the current scene alone defect", async () => {
      // Defect: tapping "Add flowchart" (or any tool of the bar, or one chosen in "All tools…") swapped the current
      // scene's tool for it and wiped its content. Fix: the bar adds a new scene with that tool right after the current
      // scene; "Change tool" in the Tool settings is the one way that still changes the current scene's tool.
      const list = page.getByRole("navigation", {name: "Scenes"});
      const activate = (locator) => (isPhone ? locator.tap() : locator.click());
      const readScenes = async () => {
        await showPanel(page, isPhone, "Scenes");
        const rowList = await list.locator(".scene-text").evaluateAll((elementList) => elementList.map(
          (element) => [element.querySelector("strong").textContent, element.querySelector("small").textContent.split(" · ")[0]]));
        const selectedName = await list.locator("[aria-current='true']").getAttribute("aria-label");
        return {rowList, selectedIndex: Number(selectedName.match(/^Scene (\d+):/)[1]) - 1};
      };
      const waitForSceneCount = async (count) => {
        await showPanel(page, isPhone, "Scenes");   // on a phone the list is a tab of its own
        await list.getByRole("listitem").nth(count - 1).waitFor();
      };
      const before = await readScenes();

      // 1. a tool of the bar: a new flowchart scene right after the current scene, selected; the old scene as it was
      const bar = await openComponentBar(page, isPhone);
      await activate(bar.getByRole("button", {name: "Add flowchart"}));
      await waitForSceneCount(before.rowList.length + 1);
      const afterBar = await readScenes();
      const expectedAfterBar = [...before.rowList];
      expectedAfterBar.splice(before.selectedIndex + 1, 0, ["Flowchart", "flowchart"]);
      assert.deepEqual(afterBar.rowList, expectedAfterBar, "the flowchart is a new scene after the current one; no scene lost its tool");
      assert.equal(afterBar.selectedIndex, before.selectedIndex + 1, "the new scene is the chosen one");

      // 2. a tool of "All tools…": another new scene after it; no row of that list is marked as the scene's own tool
      const barAgain = await openComponentBar(page, isPhone);
      await activate(barAgain.getByRole("button", {name: "All tools…"}));
      const picker = page.getByRole("dialog", {name: "Add a scene with this tool"});
      assert.equal(await picker.locator(".tool-row.chosen").count(), 0, "adding a scene marks no tool as the scene's own");
      await picker.getByRole("button", {name: "Tool pie"}).click();
      await waitForSceneCount(before.rowList.length + 2);
      const afterPicker = await readScenes();
      expectedAfterBar.splice(before.selectedIndex + 2, 0, ["Pie", "pie"]);
      assert.deepEqual(afterPicker.rowList, expectedAfterBar);
      assert.equal(afterPicker.selectedIndex, before.selectedIndex + 2);

      // 3. "Change tool" still changes the chosen scene's own tool, and only that
      await showSettings(page, isPhone, "Tool");
      await page.getByRole("button", {name: "Change tool"}).click();
      const changePicker = page.getByRole("dialog", {name: "Change this scene's tool"});
      assert.equal(await changePicker.locator(".tool-row.chosen strong").textContent(), "pie", "the scene's own tool is marked");
      await changePicker.getByRole("button", {name: "Tool terminal"}).click();
      await showPanel(page, isPhone, "Scenes");
      await list.locator(".scene-text small", {hasText: /^terminal/}).waitFor();
      const afterChange = await readScenes();
      expectedAfterBar[before.selectedIndex + 2] = ["Terminal", "terminal"];   // a title the studio gave follows the tool
      assert.deepEqual(afterChange.rowList, expectedAfterBar, "the chosen scene changed its tool; the count and the others stayed");
    });

    test("adds a tool and the avatar from the component bar, and each one's settings open", async () => {
      await showSettings(page, isPhone, "Scene");   // round 16: a scene added keeps the open part; only the Scene part gives way to Tool
      const bar = await openComponentBar(page, isPhone);
      await bar.getByRole("button", {name: "Add terminal"}).click();
      await showPanel(page, isPhone, "Details");     // a phone stays on the View tab, which shows the new scene
      assert.equal((await readChosenPart(page)).trim(), "Tool");
      await page.getByRole("complementary", {name: "Scene details"}).getByText("terminal", {exact: true}).waitFor();
      await showPanel(page, isPhone, "View");
      await waitForView(page);
      const barForAvatar = await openComponentBar(page, isPhone);
      await barForAvatar.getByRole("button", {name: "Add avatar"}).click();
      assert.equal((await readChosenPart(page)).trim(), "Avatar");
      const chosenShape = page.getByRole("radiogroup", {name: "Avatar shape"}).getByRole("radio", {checked: true});
      assert.notEqual((await chosenShape.textContent()).trim(), "None", "the avatar is in the scene");
      const barForTools = await openComponentBar(page, isPhone);
      await barForTools.getByRole("button", {name: "All tools…"}).click();
      await page.getByRole("dialog", {name: "Add a scene with this tool"}).getByRole("button", {name: "Tool pie"}).click();
      await showPanel(page, isPhone, "Details");
      assert.equal((await readChosenPart(page)).trim(), "Avatar");   // round 16: a scene added keeps the part that was open
    });

    test("the language, the face and the look for all scenes sit in the Words, Avatar and Scene settings", async () => {
      assert.equal(await page.getByRole("banner").getByRole("combobox").count(), 0, "the top bar holds no settings");
      await showSettings(page, isPhone, "Voice");
      await openSection(page, "Language and narrator");
      await page.getByRole("combobox", {name: "Language", exact: true}).selectOption("de");
      await showSettings(page, isPhone, "Avatar");
      await page.getByLabel("Face for all scenes").selectOption({index: 0});
      await showSettings(page, isPhone, "Scene");
      const saved = waitForSave(page, "\"style\":\"blueprint\"");
      await page.getByRole("radio", {name: "Look: Blueprint"}).click();   // round 15: the looks are cards that draw the scene, not a list
      await page.getByRole("button", {name: "Use this look for all scenes"}).click();
      await saved;
      await page.reload();
      await page.getByRole("button", {name: "All projects"}).waitFor();
      await showSettings(page, isPhone, "Voice");
      await openSection(page, "Language and narrator");
      assert.equal(await page.getByRole("combobox", {name: "Language", exact: true}).inputValue(), "de");
      await showSettings(page, isPhone, "Scene");
      assert.equal(await page.getByRole("radio", {name: "Look: Same as the project (Blueprint)"}).getAttribute("aria-checked"), "true");
    });

    test("a save that works says nothing: no Saved line, no status mark, no count on a part or a scene defect", async () => {
      // Defect: the top bar said "Saving…" and "Saved", and scenes and tabs carried red counts of problems. Fix: a save
      // that works shows nothing, and the counts are gone; only a failure speaks.
      assert.equal(await page.locator("[role=status]:not(.undo-notice)").count(), 0);   // round 16: "Scene added. Undo" is not a save line
      assert.equal(await page.getByText(/^Saved$|^Saving/).count(), 0);
      assert.equal(await page.locator(".finding-dot, .badge").count(), 0);
      await showSettings(page, isPhone, "Scene");
      const sceneTab = page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Scene"});
      assert.equal((await sceneTab.textContent()).trim(), "Scene");
    });

    test("tapping the avatar or the words on the scene opens their settings", async () => {
      await showPanel(page, isPhone, "View");
      await page.getByRole("button", {name: "The avatar"}).click();
      assert.equal((await readChosenPart(page)).trim(), "Avatar");
      await showPanel(page, isPhone, "View");
      if (!isPhone) {     // a phone's View tab holds no words strip
        await page.getByRole("button", {name: "The words of this animation"}).click();
        assert.equal((await readChosenPart(page)).trim(), "Voice");
        await showPanel(page, isPhone, "View");
      }
      await page.locator("iframe[title='Scene page']").first().waitFor({state: "attached", timeout: 30000});   // a tap lands on a drawn picture
      await page.getByRole("button", {name: /^The drawing/}).click();
      if (isPhone) {
        assert.equal(await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View", selected: true}).count(), 1,
                     "on a phone a tap on the drawing keeps it in sight, the tapped item's controls under it");
      } else {
        assert.equal((await readChosenPart(page)).trim(), "Tool");
      }
    });

    test("a save that fails is said in a visible message defect", async () => {
      // Defect: with the "Saved" line gone, a failed save must not be silent. Fix: only a failure shows a message.
      const isSave = (route) => route.request().method() === "PUT";
      await page.route(/\/api\/projects\/[^/]+$/, (route) => (isSave(route)
        ? route.fulfill({status: 500, contentType: "application/json", body: JSON.stringify({error: "the disk is full"})})
        : route.fallback()));
      await page.getByLabel("Project name").fill(`Heart ${screenName} (not saved)`);
      await page.getByLabel("Project name").press("Enter");          // the name is saved when Enter is pressed or the box is left
      await page.getByRole("alert").filter({hasText: "Not saved: the disk is full"}).waitFor();
      await page.unroute(/\/api\/projects\/[^/]+$/);
      const saved = waitForSave(page, `"name":"Heart ${screenName}"`);
      await page.getByLabel("Project name").fill(`Heart ${screenName}`);
      await page.getByLabel("Project name").press("Enter");
      await saved;
      await page.getByRole("alert").filter({hasText: "Not saved"}).waitFor({state: "hidden"});
    });

    test("a project is still there after the page is closed and opened again, still logged in", async () => {
      await page.close();
      page = await context.newPage();
      await page.goto(serverUrl);
      const own = page.getByRole("region", {name: "Your projects"});
      await own.getByRole("button", {name: `Open Heart ${screenName}`}).click();
      await page.getByRole("button", {name: "All projects"}).waitFor();
    });

    test("the owner shares the project, and the other user finds it, opens it and edits it", async () => {
      await page.getByRole("button", {name: /^Share/}).click();
      const dialog = page.getByRole("dialog", {name: "Share the project"});
      await dialog.getByRole("button", {name: "sara"}).click();
      await dialog.getByRole("button", {name: "sara", pressed: true}).waitFor();
      await dialog.getByRole("button", {name: "Close"}).click();
      const saraContext = await browser.newContext(options);
      const saraPage = await saraContext.newPage();
      try {
        await logIn(saraPage, "sara");
        assert.equal(await saraPage.getByRole("region", {name: "Your projects"}).count(), 0);
        await saraPage.getByRole("region", {name: "Shared with you"})
          .getByRole("button", {name: `Open Heart ${screenName}`}).click();
        await saraPage.getByText("by admin", {exact: true}).waitFor();
        const saved = waitForSave(saraPage, `, by Sara`);
        await saraPage.getByLabel("Project name").fill(`Heart ${screenName}, by Sara`);
        await saraPage.getByLabel("Project name").press("Enter");
        await saved;
      } finally {
        await saraContext.close();
      }
      await page.reload();
      await page.getByRole("button", {name: "All projects"}).waitFor();
      assert.equal(await page.getByLabel("Project name").inputValue(), `Heart ${screenName}, by Sara`);
    });

    test("the colour scheme follows the device and the menu switches it", async () => {
      const scheme = () => page.evaluate(() => document.documentElement.getAttribute("data-mantine-color-scheme"));
      const pageColour = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);
      await page.emulateMedia({colorScheme: "light"});
      assert.equal(await scheme(), "light");
      const lightColour = await pageColour();
      await page.getByRole("button", {name: "Colour scheme"}).click();
      await page.getByRole("menuitem", {name: "Same as device"}).waitFor();   // the menu opens with a short fade
      assert.deepEqual(await page.getByRole("menuitem").allTextContents(), ["Light", "Dark", "Same as device"]);
      await page.getByRole("menuitem", {name: "Dark"}).click();
      assert.equal(await scheme(), "dark");
      assert.notEqual(await pageColour(), lightColour, "the dark scheme paints another page colour");
      await page.getByRole("button", {name: "Colour scheme"}).click();
      await page.getByRole("menuitem", {name: "Light"}).click();
      assert.equal(await scheme(), "light");
      await page.getByRole("button", {name: "Colour scheme"}).click();
      await page.getByRole("menuitem", {name: "Same as device"}).click();
      await page.emulateMedia({colorScheme: "dark"});
      await page.waitForFunction(() => document.documentElement.getAttribute("data-mantine-color-scheme") === "dark",
                                 null, {timeout: 5000});   // with no choice made the page follows the device
      await page.emulateMedia({colorScheme: "light"});
    });

    test("no element paints a gradient or a violet, indigo or purple colour, in either scheme", async () => {
      for (const colorScheme of ["light", "dark"]) {
        await page.emulateMedia({colorScheme});
        assert.deepEqual(await findLookFaults(page), [], `the editor, ${colorScheme}`);
        await page.getByRole("button", {name: "All projects"}).click();
        await page.getByRole("button", {name: "Create project"}).waitFor();
        assert.deepEqual(await findLookFaults(page), [], `the start screen, ${colorScheme}`);
        await page.getByRole("region", {name: "Your projects"}).getByRole("button", {name: `Open Heart ${screenName}`}).first().click();
        await page.getByRole("button", {name: "All projects"}).waitFor();
      }
    });

    if (!isPhone) {
      test("drags the avatar onto a corner of the scene", async () => {
        const frame = page.getByTestId("frame");
        const box = await frame.boundingBox();
        const dropArea = await page.getByTestId("drop-area").boundingBox();
        await page.getByRole("button", {name: "Add avatar"}).dragTo(page.getByTestId("drop-area"), {
          targetPosition: {x: box.x - dropArea.x + 20, y: box.y - dropArea.y + 20}});
        assert.equal((await readChosenPart(page)).trim(), "Avatar");
        assert.equal(await page.getByLabel("Avatar corner").inputValue(), "top-left");
        const avatarBox = await page.getByTestId("avatar").boundingBox();
        assert.ok(avatarBox.x < box.x + box.width / 2 && avatarBox.y < box.y + box.height / 2, "the avatar sits top left");
      });
    }

    if (isPhone) {
      test("scrolls the details panel by touch to its last section", async () => {
        await showPanel(page, true, "Details");
        const problems = page.locator(".panel-details .section").last();
        await problems.scrollIntoViewIfNeeded();
        await expectInsideScreen(page, problems);
        const tabs = await page.getByRole("navigation", {name: "Panels"}).boundingBox();
        const lastBox = await problems.boundingBox();
        assert.ok(lastBox.y < tabs.y, "the last section is above the tabs, never under them");
      });
    }
  });
}

for (const [kindName, options, width] of SIZE_LIST) {
  describe(`nothing runs past the side of the screen at ${width} px (${kindName})`, () => {
    test("on the login screen, the start screen, every details tab, the tool picker and the share dialog", async () => {
      const context = await browser.newContext({...options, viewport: {width, height: 800}});
      const page = await context.newPage();
      try {
        const isTabbed = width <= 820;
        await page.goto(serverUrl);
        await page.getByRole("heading", {name: "Log in"}).waitFor();
        await expectNoSidewaysOverflow(page, "the login screen");
        await logIn(page, "admin");
        await expectNoSidewaysOverflow(page, "the start screen");
        await createProject(page, `Width ${width}`, "Long");
        await expectNoSidewaysOverflow(page, "the editor");
        for (const partName of ["Tool", "Voice", "Avatar", "Scene"]) {
          if (isTabbed) {
            await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
          }
          await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: partName}).click();
          await expectNoSidewaysOverflow(page, `the ${partName} settings`);
        }
        if (isTabbed) {
          for (const tabName of ["Scenes", "View"]) {
            await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: tabName}).click();
            await expectNoSidewaysOverflow(page, `the ${tabName} tab`);
          }
        }
        await (await openComponentBar(page, isTabbed)).getByRole("button", {name: "All tools…"}).click();
        const picker = page.getByRole("dialog", {name: "Add a scene with this tool"});
        await picker.getByRole("button", {name: "Tool pie"}).waitFor();
        await expectNoSidewaysOverflow(page, "the tool picker");
        await picker.getByRole("button", {name: "Close"}).click();
        await page.getByRole("button", {name: "Share"}).click();
        await page.getByRole("dialog", {name: "Share the project"}).getByRole("button", {name: "sara"}).waitFor();
        await expectNoSidewaysOverflow(page, "the share dialog");
        await page.keyboard.press("Escape");
        await page.getByRole("button", {name: "Colour scheme"}).click();
        await page.getByRole("menuitem", {name: "Dark"}).waitFor();
        await expectNoSidewaysOverflow(page, "the colour scheme menu");
      } finally {
        await context.close();
      }
    });
  });
}

describe("the studio under a base path, as a reverse proxy serves it", () => {
  test("serves nothing at the root, and the login and an editor action work below the prefix defect", async () => {
    // Defect: the page asked for its files, its API and its template pages with addresses that start at the site's
    // root, so behind a proxy prefix every call missed. Fix: the page's addresses are relative and the server serves
    // only below its --base-path.
    const context = await browser.newContext(DESKTOP);
    const page = await context.newPage();
    const requestPathList = [];
    page.on("request", (request) => {
      if (request.url().startsWith("http")) {
        requestPathList.push(new URL(request.url()).pathname);
      }
    });
    try {
      const root = await page.goto(`${prefixedUrl}/`);
      assert.equal(root.status(), 404, "the root is not served under a base path");

      await page.goto(`${prefixedUrl}${BASE_PATH}`);   // the bare prefix goes to its slash form
      assert.equal(new URL(page.url()).pathname, `${BASE_PATH}/`);
      requestPathList.length = 0;   // from here the page asks for everything itself, so every address must be below the prefix
      await logIn(page, "admin", `${prefixedUrl}${BASE_PATH}/`);
      const cookieList = await context.cookies();
      assert.equal(cookieList.find((cookie) => cookie.name === "mvs_session").path, `${BASE_PATH}/`);

      await createProject(page, "Prefix check", "Short", `${prefixedUrl}${BASE_PATH}/`);
      assert.equal(new URL(page.url()).pathname, `${BASE_PATH}/`);
      assert.match(page.url(), /#\/project\/prefix-check$/);
      const frame = await waitForView(page);
      assert.equal(await frame.locator(".d2v-header").textContent(), "Prefix check");
      const saved = waitForSave(page, "Prefix check, edited");
      await page.getByLabel("Project name").fill("Prefix check, edited");
      await page.getByLabel("Project name").press("Enter");
      await saved;
      await page.reload();
      await page.getByRole("button", {name: "All projects"}).waitFor();
      assert.equal(await page.getByLabel("Project name").inputValue(), "Prefix check, edited");

      const outside = requestPathList.filter((requestPath) => !requestPath.startsWith(`${BASE_PATH}/`));
      assert.deepEqual(outside, [], "every request of the page and its tool page goes below the prefix");
      assert.ok(requestPathList.some((requestPath) => requestPath.startsWith(`${BASE_PATH}/media-vibe-studio/renderer_web/`)));
    } finally {
      await context.close();
    }
  });
});
