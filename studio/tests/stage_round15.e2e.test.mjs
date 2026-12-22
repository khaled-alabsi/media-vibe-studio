// The design critic's round 15: the page becomes a stage. Each of the 14 findings (D1 to D14) is checked in a real browser: the stage's dark
// backdrop and size, the folding and resizing panels, the short transitions (none for reduced motion), the pictures of the scenes, the tool cards,
// the start screen, the timeline, the look cards, the phone's scene stepper, the Make dialogs' summary, the avatar dragged on the stage, the component
// bar's order, the Back button, and the login and start headers. Screenshots go to temp/round15-shots/.
// Run: node --test --test-timeout=900000 studio/tests/stage_round15.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, or MVS_PAGE_DIR=<folder of another build> to serve that build (to see a test
// fail on the older page: temp/round15-old-page/).
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {appendFileSync, mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {TOOL_FAMILIES} from "../web/src/tool_families.js";
import {expectNoSidewaysOverflow, findLookFaults} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "round15-shots");
const READY_LIMIT_MS = 180000;
const ACT_LIMIT_MS = 12000;           // one action or one wait of a test: the page answers inside this or the test fails
const DRAWN_LIMIT_MS = 40000;
const THUMB_LIMIT_MS = 180000;        // each call for small pictures starts a browser on the server: measured 6 to 21 s for one picture on a Mac with its memory full
const SHOT_LIMIT_MS = 60000;
const PLAY_LIMIT_MS = 30000;
const DESKTOP = {name: "1440", options: {viewport: {width: 1440, height: 900}}};
const PHONE = {name: "375", options: {...devices["iPhone 13"], viewport: {width: 375, height: 800}}};
const TABLET = {name: "768", options: {viewport: {width: 768, height: 900}}};
const SMALL = {name: "320", options: {viewport: {width: 320, height: 700}, hasTouch: true}};
const MAX_TRANSITION_SECONDS = 0.25;

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let catalogue;
let heartFolder;
let pieFolder;
let avatarFolder;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round15-"));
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

async function logIn(page) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
}

function findTool(name) {
  return catalogue.templates.find((entry) => entry.name === name);
}

// Make a project through the API and give me its folder; `edit` changes the project before it is saved.
async function makeProject(page, name, kind, edit) {
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name, kind}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  edit(project);
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  return made.folder;
}

// A scene of the tool `toolName`, its animations each saying a short sentence of words.
function makeScene(project, toolName, number) {
  const scene = model.buildSceneFromTemplate(findTool(toolName), `scene-${number}`, `Scene ${number} ${toolName}`, project.resolution);
  scene.animations = scene.animations.map((animation, index) => ({...animation, words: `Scene ${number} animation ${index + 1} says one short sentence.`}));
  return scene;
}

before(async () => {
  if (!process.env.MVS_KEEP_BUILT_PAGE && !process.env.MVS_PAGE_DIR) {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  mkdirSync(SHOT_DIR, {recursive: true});
  serverUrl = await startStudio();
  browser = await chromium.launch();
  const page = await browser.newPage();
  await logIn(page);
  catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  heartFolder = await makeProject(page, "How a heart pumps", "long", (project) => {
    project.scenes = ["chapter", "pie", "flowchart", "matrix"].map((name, index) => makeScene(project, name, index + 1));
  });
  pieFolder = await makeProject(page, "Many pies", "long", (project) => {
    project.scenes = ["chapter", "pie", "matrix", "pie", "pie"].map((name, index) => makeScene(project, name, index + 1));
  });
  avatarFolder = await makeProject(page, "A face on the stage", "long", (project) => {
    project.scenes = [{...makeScene(project, "chapter", 1), avatar: {shape: "circle", corner: "top-right", size: "small"}}];
  });
  await page.close();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  if (projectsDir) {
    rmSync(projectsDir, {recursive: true, force: true});
  }
});

// A new page of `size` and `scheme`, logged in, with every wait short. Motion is off unless a test asks for it: a measure taken while a panel
// is still sliding is a wrong measure.
async function openPage(size, {scheme = "light", reducedMotion = "reduce"} = {}) {
  const context = await browser.newContext({...size.options, colorScheme: scheme, reducedMotion});
  const page = await context.newPage();
  page.setDefaultTimeout(ACT_LIMIT_MS);
  await logIn(page);
  return {context, page};
}

async function openEditor(page, folder) {
  await page.goto(`${serverUrl}/#/project/${folder}`);
  await page.reload();
  await page.getByRole("button", {name: "All projects"}).waitFor();
}

const waitDrawn = (page) => page.waitForFunction(() => document.querySelector("[data-testid=frame]")?.dataset.pageState === "drawn",
                                                 undefined, {timeout: DRAWN_LIMIT_MS});
// Every small picture on the page that a person can see has been drawn or has failed (none still waits). A picture below the fold, or in a
// box that scrolls (the component bar's tools beyond its end) is never asked for, and is not counted: the point at its middle shows something else.
const waitForSettledThumbs = (page) => page.waitForFunction(() => {
  const isSeen = (box) => {
    const rect = box.getBoundingClientRect();
    const hit = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
    return rect.width > 0 && Boolean(hit) && box.contains(hit);
  };
  const list = [...document.querySelectorAll(".thumb")].filter(isSeen);
  // on a small screen the only picture may be below the fold: there is then none to wait for, but the page has pictures
  return document.querySelector(".thumb") !== null && list.every((box) => box.dataset.thumbState !== "waiting");
}, undefined, {timeout: THUMB_LIMIT_MS});
// The same wait; when it runs out, the error says which pictures still wait.
async function waitThumbs(page) {
  try {
    await waitForSettledThumbs(page);
  } catch (error) {
    const states = await page.evaluate(() => [...document.querySelectorAll(".thumb")].map((box) => {
      const rect = box.getBoundingClientRect();
      return `${box.className.replace("thumb ", "")}:${box.dataset.thumbState}@${Math.round(rect.left)},${Math.round(rect.top)}`;
    }));
    throw new Error(`${error.message}\npictures: ${states.join("  ")}`);
  }
}
const showTab = (page, name) => page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name}).click();
const luminanceOf = (colour) => {
  const [red, green, blue] = colour.match(/-?\d*\.?\d+/g).slice(0, 3).map(Number);
  return (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255;
};
const colourOf = (page, selector, property = "backgroundColor") => page.locator(selector).first().evaluate((element, name) => getComputedStyle(element)[name], property);
// The colour a person sees behind an element: its own background, else its nearest parent's that is not transparent.
const seenBackground = (page, selector) => page.locator(selector).first().evaluate((element) => {
  for (let at = element; at; at = at.parentElement) {
    const colour = getComputedStyle(at).backgroundColor;
    if (!/rgba\(.*, 0\)$/.test(colour) && colour !== "transparent") {
      return colour;
    }
  }
  return "rgb(255, 255, 255)";
});
const widthOf = async (page, selector) => (await page.locator(selector).first().boundingBox()).width;
const savedProject = async (page, folder) => (await page.request.get(`${serverUrl}/api/projects/${folder}`)).json();

// Wait for the page's save of the project that `isDone` accepts; it gives the saved project.
async function waitForProjectSave(page, isDone) {
  const response = await page.waitForResponse((answer) => {
    if (answer.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)) {
      return false;
    }
    return isDone(JSON.parse(answer.request().postData() || "{}"));
  }, {timeout: ACT_LIMIT_MS * 2});
  return JSON.parse(response.request().postData());
}

describe("D1: the live view is a stage", () => {
  test("the stage is a dark backdrop, the panels are lighter, and the frame takes the middle", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, heartFolder);
    await waitDrawn(page);
    const stage = luminanceOf(await colourOf(page, ".frame-box"));
    const panel = luminanceOf(await seenBackground(page, ".panel-scenes"));
    assert.ok(stage < 0.3, `the stage's backdrop is dark (luminance ${stage.toFixed(2)})`);
    assert.ok(panel > stage + 0.4, `the panels are lighter than the stage (${panel.toFixed(2)} against ${stage.toFixed(2)})`);
    const box = await page.locator(".frame-box").boundingBox();
    const frame = await page.locator("[data-testid=frame]").boundingBox();
    assert.ok(frame.width >= box.width - 48 || frame.height >= box.height - 48,
              `the frame takes the stage at the largest size: frame ${Math.round(frame.width)}x${Math.round(frame.height)} in ${Math.round(box.width)}x${Math.round(box.height)}`);
    await context.close();
  });
});

describe("D2: the side panels resize and fold, and a stage-only mode hides both", () => {
  test("a handle drags the scene panel wider, an arrow key moves it, Enter folds it, and the width is kept after a reload", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, heartFolder);
    const before = await widthOf(page, ".panel-scenes");
    const handle = await page.getByTestId("handle-scenes").boundingBox();
    await page.mouse.move(handle.x + handle.width / 2, handle.y + 200);
    await page.mouse.down();
    await page.mouse.move(handle.x + handle.width / 2 + 60, handle.y + 200, {steps: 5});
    await page.mouse.up();
    const dragged = await widthOf(page, ".panel-scenes");
    assert.ok(Math.abs(dragged - before - 60) <= 6, `a drag of 60 px widens the panel by 60 px: ${before} to ${dragged}`);
    await page.getByTestId("handle-scenes").focus();
    await page.keyboard.press("ArrowRight");
    assert.ok(Math.abs(await widthOf(page, ".panel-scenes") - dragged - 16) <= 4, "an arrow key moves the border by 16 px");
    await page.reload();
    await page.getByRole("button", {name: "All projects"}).waitFor();
    assert.ok(Math.abs(await widthOf(page, ".panel-scenes") - dragged - 16) <= 6, "the width is kept after a reload");
    await page.getByTestId("handle-scenes").focus();
    await page.keyboard.press("Enter");
    assert.equal(await page.locator(".panel-scenes").isVisible(), false, "Enter folds the scene panel away");
    await page.getByRole("button", {name: "Scenes"}).first().click();
    assert.equal(await page.locator(".panel-scenes").isVisible(), true, "the Scenes button in the top bar brings it back");
    await context.close();
  });

  test("the Stage only button and the F key hide both panels, and Escape brings them back", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, heartFolder);
    const stageWidth = await widthOf(page, ".frame-box");
    await page.getByRole("button", {name: "Stage only"}).click();
    assert.equal(await page.locator(".panel-scenes").isVisible(), false);
    assert.equal(await page.locator(".panel-details").isVisible(), false);
    assert.ok(await widthOf(page, ".frame-box") > stageWidth + 300, "the stage takes the room of both panels");
    await page.keyboard.press("Escape");
    assert.equal(await page.locator(".panel-scenes").isVisible(), true, "Escape brings the panels back");
    await page.locator("body").click({position: {x: 700, y: 5}});
    await page.keyboard.press("f");
    assert.equal(await page.locator(".panel-details").isVisible(), false, "the F key hides the panels");
    await page.keyboard.press("Escape");
    assert.equal(await page.locator(".panel-details").isVisible(), true);
    await context.close();
  });
});

// Run `action` while the page samples, every frame for a second, the strength (opacity) of the element `selector`; give {isSeen, low}.
async function lowestOpacityWhile(page, selector, action) {
  const sampling = page.evaluate((chosen) => new Promise((resolve) => {
    let low = 1;
    let isSeen = false;
    const end = performance.now() + 1000;
    const tick = () => {
      const element = document.querySelector(chosen);
      if (element) {
        isSeen = true;
        low = Math.min(low, Number(getComputedStyle(element).opacity));
      }
      if (performance.now() < end) {
        requestAnimationFrame(tick);
      } else {
        resolve({isSeen, low});
      }
    };
    tick();
  }), selector);
  await action();
  return sampling;
}

describe("D3: transitions are short, and none when the system asks for less motion", () => {
  const longest = (text) => Math.max(...text.split(",").map((part) => parseFloat(part)));
  const durations = (page) => page.evaluate(() => {
    const read = (selector) => {
      const element = document.querySelector(selector);
      return element ? getComputedStyle(element).transitionDuration : "none";
    };
    return {panels: read(".panels"), sceneCard: read(".scene-card"), timelineAnimation: read(".timeline-animation")};
  });

  test("the panels and the cards move for a moment, never longer than 250 ms", async () => {
    const {context, page} = await openPage(DESKTOP, {reducedMotion: "no-preference"});
    await openEditor(page, heartFolder);
    const found = await durations(page);
    for (const [name, text] of Object.entries(found)) {
      assert.ok(longest(text) > 0 && longest(text) <= MAX_TRANSITION_SECONDS, `${name} moves for a short time: "${text}"`);
    }
    await page.getByRole("button", {name: "Share"}).click();
    const dialog = page.getByRole("dialog");
    await dialog.waitFor();
    const modal = await page.locator(".mantine-Modal-content").first().evaluate((element) => getComputedStyle(element).transitionDuration);
    assert.ok(longest(modal) > 0 && longest(modal) <= MAX_TRANSITION_SECONDS, `a dialog fades in, in at most 250 ms: "${modal}"`);
    await page.keyboard.press("Escape");
    await page.getByRole("button", {name: "Make"}).click();
    const menu = await page.locator(".mantine-Menu-dropdown").evaluate((element) => getComputedStyle(element).transitionDuration);
    assert.ok(longest(menu) > 0 && longest(menu) <= MAX_TRANSITION_SECONDS, `a menu fades in, in at most 250 ms: "${menu}"`);
    await context.close();
  });

  test("nothing moves when the system asks for reduced motion", async () => {
    const {context, page} = await openPage(DESKTOP, {reducedMotion: "reduce"});
    await openEditor(page, heartFolder);
    const found = await durations(page);
    for (const [name, text] of Object.entries(found)) {
      assert.equal(longest(text), 0, `${name} does not move: "${text}"`);
    }
    await page.getByRole("button", {name: "Share"}).click();
    await page.getByRole("dialog").waitFor();
    await page.keyboard.press("Escape");
    await page.getByRole("dialog").waitFor({state: "detached"});
    const dialog = await lowestOpacityWhile(page, ".mantine-Modal-content", () => page.getByRole("button", {name: "Share"}).click());
    assert.deepEqual(dialog, {isSeen: true, low: 1}, "a dialog shows at full strength from its first frame");
    await page.keyboard.press("Escape");
    await page.getByRole("dialog").waitFor({state: "detached"});
    const menu = await lowestOpacityWhile(page, ".mantine-Menu-dropdown", () => page.getByRole("button", {name: "Make"}).click());
    assert.deepEqual(menu, {isSeen: true, low: 1}, "a menu shows at full strength from its first frame");
    await context.close();
  });

  test("a dialog and a menu fade in when motion is allowed", async () => {
    const {context, page} = await openPage(DESKTOP, {reducedMotion: "no-preference"});
    await openEditor(page, heartFolder);
    const dialog = await lowestOpacityWhile(page, ".mantine-Modal-content", () => page.getByRole("button", {name: "Share"}).click());
    assert.equal(dialog.isSeen, true);
    assert.ok(dialog.low < 0.95, `a dialog fades in: its lowest strength was ${dialog.low}`);
    await page.keyboard.press("Escape");
    await page.getByRole("dialog").waitFor({state: "detached"});
    const menu = await lowestOpacityWhile(page, ".mantine-Menu-dropdown", () => page.getByRole("button", {name: "Make"}).click());
    assert.ok(menu.isSeen && menu.low < 0.95, `a menu fades in: its lowest strength was ${menu.low}`);
    await context.close();
  });

  test("the old picture stays on the stage while the next one is built", async () => {
    const {context, page} = await openPage(DESKTOP, {reducedMotion: "reduce"});
    await openEditor(page, heartFolder);
    await waitDrawn(page);
    await page.evaluate(() => {
      window.emptyMoments = 0;
      const look = () => {
        const shown = [...document.querySelectorAll("[data-testid=frame] iframe")].filter((frame) => getComputedStyle(frame).opacity > 0.5)
          .some((frame) => frame.contentDocument && frame.contentDocument.body && frame.contentDocument.body.innerText.trim().length > 0);
        if (!shown) {
          window.emptyMoments += 1;
        }
        window.watching = requestAnimationFrame(look);
      };
      look();
    });
    const rebuilt = page.waitForResponse((answer) => answer.url().endsWith("/api/preview"), {timeout: ACT_LIMIT_MS * 2});
    await page.getByRole("textbox", {name: "Scene title"}).fill("A title that builds the picture again");   // drawn in the picture; within a title's 48 letters
    await rebuilt;
    await waitDrawn(page);
    const empty = await page.evaluate(() => { cancelAnimationFrame(window.watching); return window.emptyMoments; });
    assert.equal(empty, 0, "no moment shows an empty stage while the picture is built again");
    await context.close();
  });
});

describe("D4: the scene list shows a picture of each scene", () => {
  test("each scene's card holds a drawn picture, and a changed title draws a new one", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, heartFolder);
    await waitThumbs(page);
    const cards = page.locator(".scene-card");
    assert.equal(await cards.count(), 4);
    for (let index = 0; index < 4; index += 1) {
      const picture = cards.nth(index).locator(".scene-thumb img");
      await picture.waitFor();
      assert.ok(await picture.evaluate((image) => image.complete && image.naturalWidth > 0), `scene ${index + 1} has a picture`);
    }
    const firstAddress = await cards.first().locator(".scene-thumb img").getAttribute("src");
    await page.getByRole("textbox", {name: "Scene title"}).fill("A changed title");
    await page.waitForFunction((old) => document.querySelector(".scene-card .scene-thumb img")?.getAttribute("src") !== old, firstAddress,
                               {timeout: THUMB_LIMIT_MS});
    await context.close();
  });
});

describe("D4: a server older than the pictures", () => {
  test("defect: a server with no route for the pictures filled the console with 404 answers", async () => {
    // The page asked a server of the earlier version for pictures 26 times and got a 404 each time. The catalogue now says whether the server draws
    // pictures, and the page asks only then: with no such word the scene list shows flat blocks, asks for nothing and the page works as before.
    const {context, page} = await openPage(DESKTOP);
    await page.goto("about:blank");      // the page that logged in knows the real catalogue, and asks for pictures until it is loaded again
    const asked = [];
    const consoleErrors = [];
    page.on("request", (request) => { if (request.url().includes("/api/thumbnails")) { asked.push(request.url()); } });
    page.on("console", (message) => { if (message.type() === "error") { consoleErrors.push(message.text()); } });
    await page.route("**/api/templates", async (route) => {
      const answer = await (await route.fetch()).json();
      delete answer.thumbnails;
      await route.fulfill({json: answer});
    });
    await openEditor(page, heartFolder);
    await page.waitForFunction(() => [...document.querySelectorAll(".scene-thumb")].every((box) => box.dataset.thumbState === "failed"),
                               undefined, {timeout: ACT_LIMIT_MS});
    assert.equal(await page.locator(".scene-card").count(), 4, "the scene list is there");
    assert.deepEqual(asked, [], "the page asked for no picture");
    assert.deepEqual(consoleErrors, [], "the console holds no error");
    await context.close();
  });
});

describe("D5: the tool picker shows cards with a picture, grouped, with a search box", () => {
  test("every tool is a card with a picture and a line, in groups, and the search narrows them", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, heartFolder);
    await page.getByRole("button", {name: "Change tool"}).click();
    const dialog = page.getByRole("dialog");
    await dialog.waitFor();
    // the ready-made scenes are cards too, but they are not tools
    const cards = dialog.locator('.tool-row:not([aria-label^="Ready-made scene "])');
    const familyToolCount = TOOL_FAMILIES.reduce((count, family) => count + family.tools.length, 0);
    const otherCardCount = catalogue.templates.reduce((count, entry) => count + (entry.example.other_cards || []).length, 0);
    assert.equal(await cards.count(), catalogue.templates.length - familyToolCount + TOOL_FAMILIES.length + otherCardCount,
                 "every tool is one card, the tools of one job share one, and a tool that draws two things has two");
    // a tool of several kinds offers one button per kind
    const pickCount = otherCardCount + catalogue.templates.reduce((count, entry) => count + Math.max(1, Object.keys(entry.example.by_kind || {}).length), 0);
    assert.equal(await dialog.locator('button[aria-label^="Tool "]').count(), pickCount, "every tool can be picked");
    assert.ok(await cards.first().locator("small").innerText(), "a card says what the tool is for");
    await dialog.locator(".tool-row .thumb img").first().waitFor({timeout: THUMB_LIMIT_MS});
    const groupTitles = await dialog.locator(".tool-group-title").allTextContents();   // the page shows them in capitals
    for (const name of ["Maths graphs and geometry", "Statistics and probability", "Data structures and algorithms", "People and stories"]) {
      assert.ok(groupTitles.includes(name), `the group ${name} is shown (${groupTitles.join(", ")})`);
    }
    await dialog.getByRole("searchbox").fill("pie");
    const narrowed = await cards.count();
    assert.ok(narrowed >= 1 && narrowed <= 4, `the search "pie" keeps ${narrowed} cards`);
    await dialog.screenshot({path: path.join(SHOT_DIR, "tool-picker-cards-1440-light.png"), timeout: SHOT_LIMIT_MS});
    await context.close();
  });
});

describe("D6: the start screen", () => {
  test("New project is the large card on top, and the projects are cards with a picture, the newest first", async () => {
    const {context, page} = await openPage(DESKTOP);
    const folder = await makeProject(page, "Newest of all", "short", (project) => { project.scenes = [makeScene(project, "pie", 1)]; });
    await page.goto(serverUrl);
    await page.getByRole("button", {name: "Create project"}).waitFor();
    const form = await page.locator("form.new-project").boundingBox();
    const tiles = page.locator('section[aria-label="Your projects"] .project-tile');     // the samples are tiles too, below
    await tiles.first().waitFor();
    const first = await tiles.first().boundingBox();
    assert.ok(form.y + form.height <= first.y, "New project is above the projects");
    assert.ok(form.width >= 600, `the New project card is large: ${Math.round(form.width)} px wide`);
    assert.match(await tiles.first().getAttribute("aria-label"), /Newest of all/, "the project made last is the first card");
    await tiles.first().scrollIntoViewIfNeeded();     // a card below the fold has its picture drawn once it is seen
    await waitThumbs(page);
    await tiles.first().locator(".thumb img").waitFor({timeout: THUMB_LIMIT_MS});
    assert.ok(await tiles.first().locator(".thumb img").evaluate((image) => image.complete && image.naturalWidth > 0), "a card shows its first scene");
    await page.request.delete(`${serverUrl}/api/projects/${folder}`);
    await context.close();
  });
});

describe("D7: the timeline", () => {
  test("scenes are blocks as long as their time, their animations are inside, and a click on an animation goes there", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, heartFolder);
    const scenes = page.locator(".timeline-scene");
    assert.equal(await scenes.count(), 4);
    assert.equal(await page.locator(".timeline-animation").count(), await page.evaluate(() => document.querySelectorAll(".timeline-animation").length));
    const seconds = await scenes.evaluateAll((list) => list.map((element) => Number(element.dataset.seconds)));
    const widths = await scenes.evaluateAll((list) => list.map((element) => element.getBoundingClientRect().width));
    for (let index = 1; index < 4; index += 1) {
      const expected = seconds[index] / seconds[0];
      assert.ok(Math.abs(widths[index] / widths[0] - expected) <= expected * 0.08 + 0.05, `scene ${index + 1} is as long as its time: ${widths} for ${seconds}`);
    }
    const animationsInThirdScene = await scenes.nth(2).locator(".timeline-animation").count();
    assert.ok(animationsInThirdScene >= 2, "the animations of a scene are inside its block");
    const before = await page.getByTestId("playhead").evaluate((element) => element.getBoundingClientRect().left);
    await scenes.nth(2).locator(".timeline-animation").nth(1).click();
    await page.locator(".scene-card.selected").filter({hasText: "Scene 3"}).waitFor();
    assert.match(await page.locator(".animation-count").innerText(), /Animation 2 of/);
    assert.ok(await page.getByTestId("playhead").evaluate((element) => element.getBoundingClientRect().left) > before + 50, "the playhead moves to the animation");
    assert.match(await page.getByLabel("Time in the video").innerText(), /^0:\d\d \/ 0:\d\d$/);
    await scenes.nth(2).locator(".timeline-animation").nth(1).focus();
    await page.keyboard.press("ArrowRight");
    await page.waitForFunction(() => document.querySelector(".timeline-animation.chosen")?.dataset.animation !== "1");
    await context.close();
  });

  test("Play all plays the scenes one after the other and Stop all ends it", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, heartFolder);
    await waitDrawn(page);
    await page.getByRole("button", {name: "Play all"}).click();
    await page.getByRole("button", {name: "Stop all"}).waitFor();
    await page.locator(".scene-card.selected").filter({hasText: "Scene 2"}).waitFor({timeout: PLAY_LIMIT_MS});
    await page.getByRole("button", {name: "Stop all"}).click();
    await page.getByRole("button", {name: "Play all"}).waitFor();
    await context.close();
  });
});

describe("D8: the look is chosen from pictures, and the accent colour can be changed", () => {
  test("look cards show the scene in each look, and an accent colour is saved and drawn", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, heartFolder);
    await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Scene"}).click();
    const group = page.getByRole("radiogroup", {name: "Look of this scene"});
    await group.waitFor();
    const cards = group.getByRole("radio");
    assert.equal(await cards.count(), catalogue.styles.length + 1, "the project's look and one card for each look");
    await group.locator(".thumb img").first().waitFor({timeout: THUMB_LIMIT_MS});
    const save = waitForProjectSave(page, (project) => project.scenes[0].style === "whiteboard");
    await cards.filter({hasText: /Whiteboard/i}).click();
    assert.equal((await save).scenes[0].style, "whiteboard");
    const allSave = waitForProjectSave(page, (project) => project.style === "whiteboard");
    await page.getByRole("button", {name: "Use this look for all scenes"}).click();
    const forAll = await allSave;
    assert.ok(forAll.scenes.every((scene) => scene.style === undefined), "the scenes follow the project's look");
    assert.equal(await group.getByRole("radio", {name: /Look: Same as the project \(Whiteboard\)/}).getAttribute("aria-checked"), "true");
    const accentSave = waitForProjectSave(page, (project) => (project.styleColours || {}).accent === "#e11d48");
    await page.getByRole("textbox", {name: "Accent colour"}).fill("#e11d48");
    await page.keyboard.press("Enter");
    assert.equal(((await accentSave).styleColours || {}).accent, "#e11d48");
    await context.close();
  });
});

describe("D8: the Scene tab opens whatever the server's catalogue holds", () => {
  test("defect: the Scene tab turned the whole page white when the catalogue had no colours of the looks", async () => {
    // The look cards read the accent colour of the shown look from the catalogue's colours of the looks; a catalogue without them, or a scene
    // whose look the catalogue does not list, threw "Cannot read properties of undefined (reading 'dark')" and the page went blank.
    const folder = await (async () => {
      const page = await browser.newPage();
      await logIn(page);
      const made = await makeProject(page, "A look nobody lists", "long", (project) => {
        project.scenes = [{...makeScene(project, "pie", 1), style: "a look no list holds"}];
      });
      await page.close();
      return made;
    })();
    const {context, page} = await openPage(DESKTOP);
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    await page.route("**/api/templates", async (route) => {
      const answer = await (await route.fetch()).json();
      delete answer.styleColours;
      delete answer.styles;
      await route.fulfill({json: answer});
    });
    await openEditor(page, folder);
    await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Scene"}).click();
    await page.getByRole("radiogroup", {name: "Look of this scene"}).waitFor();
    assert.equal(await page.getByRole("textbox", {name: "Accent colour"}).isVisible(), true, "the accent colour box is there");
    assert.deepEqual(errors, [], "the page threw no error");
    await context.close();
  });
});

describe("D9: on a phone the scene changes from the View tab, and the Scenes tab fills its space", () => {
  test("a swipe changes the scene, the scenes are two columns of pictures, and each tab has an icon", async () => {
    const {context, page} = await openPage(PHONE);
    await openEditor(page, heartFolder);
    const chosenScene = () => page.locator(".panel-scenes .scene-card")
      .evaluateAll((cards) => cards.findIndex((card) => card.classList.contains("selected")) + 1);
    assert.equal(await chosenScene(), 1);
    const session = await context.newCDPSession(page);
    const box = await page.locator(".frame-box").boundingBox();
    const y = Math.round(box.y + box.height / 2);
    await session.send("Input.dispatchTouchEvent", {type: "touchStart", touchPoints: [{x: 300, y}]});
    await session.send("Input.dispatchTouchEvent", {type: "touchMove", touchPoints: [{x: 200, y}]});
    await session.send("Input.dispatchTouchEvent", {type: "touchEnd", touchPoints: []});
    await page.locator(".panel-scenes .scene-card").nth(1).and(page.locator(".selected")).waitFor({state: "attached"});
    assert.equal(await chosenScene(), 2);
    await page.getByRole("button", {name: "Add a part or a scene"}).click();     // the "+" opens the component bar in a sheet; every part and tool is on the screen
    const bar = page.getByRole("toolbar", {name: "Components"});
    await bar.getByRole("button", {name: "All tools…"}).waitFor();
    const outside = await bar.getByRole("button").evaluateAll((list) => list.filter((element) => {
      const box = element.getBoundingClientRect();
      return box.left < 0 || box.right > window.innerWidth;
    }).map((element) => element.getAttribute("aria-label") || element.textContent));
    assert.deepEqual(outside, [], "no button of the bar in the sheet is past the side of the screen");
    await page.keyboard.press("Escape");
    await bar.waitFor({state: "hidden"});
    for (const tab of ["Scenes", "View", "Details"]) {
      assert.equal(await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: tab}).locator("svg").count(), 1, `the ${tab} tab has an icon`);
    }
    await showTab(page, "Scenes");
    await waitThumbs(page);
    const lefts = await page.locator(".scene-card").evaluateAll((list) => [...new Set(list.map((element) => Math.round(element.getBoundingClientRect().left)))]);
    assert.equal(lefts.length, 2, `the scenes are two columns: ${lefts}`);
    assert.ok(await widthOf(page, ".scene-thumb") >= 120, "a scene picture is large on a phone");
    await expectNoSidewaysOverflow(page, "the scenes tab at 375 px");
    await context.close();
  });
});

describe("D10: the Make dialogs show what each way makes", () => {
  test("the Fast preview and the Full video show a picture of each scene and one line with the length", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, heartFolder);
    await page.getByRole("button", {name: "Make"}).click();
    await page.getByRole("menuitem", {name: "Fast preview"}).click();
    const summary = page.getByTestId("make-summary");
    await summary.waitFor();
    assert.equal(await summary.locator(".make-thumb").count(), 4, "one picture for each scene");
    assert.match(await page.getByTestId("make-summary-line").innerText(), /4 scenes · \d:\d\d/);
    await page.keyboard.press("Escape");
    await page.getByRole("button", {name: "Make"}).click();
    await page.getByRole("menuitem", {name: "Full video"}).click();
    await page.getByTestId("make-summary").waitFor();
    assert.match(await page.getByTestId("make-summary-line").innerText(), /4 scenes/);
    await context.close();
  });
});

describe("D11: the avatar is dragged on the stage and its size is changed there", () => {
  test("a drag to a corner moves the avatar, and the size handle makes it large", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, avatarFolder);
    await waitDrawn(page);
    const avatar = page.getByTestId("avatar");
    await avatar.waitFor();
    const from = await avatar.boundingBox();
    const frame = await page.getByTestId("frame").boundingBox();
    const save = waitForProjectSave(page, (project) => project.scenes[0].avatar.corner === "bottom-left");
    await page.mouse.move(from.x + from.width / 2, from.y + from.height / 2);
    await page.mouse.down();
    await page.mouse.move(frame.x + 40, frame.y + frame.height - 40, {steps: 8});
    await page.mouse.up();
    assert.equal((await save).scenes[0].avatar.corner, "bottom-left");
    await page.getByTestId("avatar-box").waitFor();
    const placed = await avatar.boundingBox();
    assert.ok(placed.x + placed.width / 2 < frame.x + frame.width / 2 && placed.y + placed.height / 2 > frame.y + frame.height / 2, "the circle stands in the bottom left");
    const handle = await page.getByTestId("avatar-size-handle").boundingBox();
    const middle = {x: placed.x + placed.width / 2, y: placed.y + placed.height / 2};
    const largeSave = waitForProjectSave(page, (project) => project.scenes[0].avatar.size === "large");
    await page.mouse.move(handle.x + handle.width / 2, handle.y + handle.height / 2);
    await page.mouse.down();
    await page.mouse.move(middle.x + placed.width * 1.4, middle.y - placed.width * 1.4, {steps: 6});
    await page.mouse.up();
    assert.equal((await largeSave).scenes[0].avatar.size, "large");
    await context.close();
  });
});

describe("D12: the component bar names its groups and puts the most used tools first", () => {
  test("the bar has an In this scene and a New scene group, and the tool used most comes first", async () => {
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, pieFolder);
    const bar = page.locator(".component-bar");
    assert.match(await bar.innerText(), /In this scene/);
    assert.match(await bar.innerText(), /New scene/);
    const tools = await bar.getByRole("button", {name: /^Add (?!Voice|Picture|Avatar)/}).evaluateAll((list) => list.map((button) => button.getAttribute("aria-label")));
    assert.equal(tools[0], "Add pie", `the tool used three times is first: ${tools}`);
    assert.ok(await bar.locator(".component-chip svg").count() >= 3, "the parts of the scene have icons");
    await context.close();
  });
});

describe("D13: Back leaves the editor and the address follows the page", () => {
  test("defect: the Back button and #/ in the address left the studio or kept the editor", async () => {
    // The page used to keep its address at the editor's after "All projects", and Back left the studio instead of the editor.
    const {context, page} = await openPage(DESKTOP);
    await openEditor(page, heartFolder);
    await page.getByRole("button", {name: "All projects"}).click();
    await page.getByRole("button", {name: "Create project"}).waitFor();
    assert.match(page.url(), /#\/$/, "the address follows the page back to the start screen");
    await page.goBack();
    await page.getByRole("button", {name: "All projects"}).waitFor();
    assert.match(page.url(), new RegExp(`#/project/${heartFolder}$`), "Back returns to the editor");
    await page.goBack();
    await page.getByRole("button", {name: "Create project"}).waitFor();
    await page.evaluate((folder) => { location.hash = `#/project/${folder}`; }, heartFolder);
    await page.getByRole("button", {name: "All projects"}).waitFor();
    await page.evaluate(() => { location.hash = "#/"; });
    await page.getByRole("button", {name: "Create project"}).waitFor();
    await context.close();
  });
});

describe("D14: the login and start screens have the studio's own look", () => {
  test("the login screen has a stage beside the form on a wide screen and none on a phone", async () => {
    const wide = await browser.newContext({...DESKTOP.options});
    const wideLogin = await wide.newPage();
    wideLogin.setDefaultTimeout(ACT_LIMIT_MS);
    await wideLogin.goto(serverUrl);
    await wideLogin.getByLabel("User name").waitFor();
    assert.equal(await wideLogin.getByTestId("login-stage").isVisible(), true, "a stage beside the form at 1440 px");
    await wide.close();
    const phone = await browser.newContext({...PHONE.options});
    const phoneLogin = await phone.newPage();
    phoneLogin.setDefaultTimeout(ACT_LIMIT_MS);
    await phoneLogin.goto(serverUrl);
    await phoneLogin.getByLabel("User name").waitFor();
    assert.equal(await phoneLogin.getByTestId("login-stage").isVisible(), false, "no stage on a phone");
    await expectNoSidewaysOverflow(phoneLogin, "the login screen at 375 px");
    await phone.close();
  });

  test("the start header is dark like the stage, and a user menu logs out", async () => {
    const {context, page} = await openPage(DESKTOP);
    assert.ok(luminanceOf(await colourOf(page, ".start-header")) < 0.3, "the start header is dark");
    await page.getByRole("button", {name: "Logged in as admin"}).click();
    await page.getByRole("menuitem", {name: "Log out"}).click();
    await page.getByLabel("User name").waitFor();
    await context.close();
  });
});

describe("the sizes and the schemes: no sideways scroll, no gradient, no purple, and the screenshots", () => {
  for (const size of [DESKTOP, TABLET, PHONE, SMALL]) {
    for (const scheme of ["light", "dark"]) {
      test(`the start screen and the editor at ${size.name} px, ${scheme}`, async () => {
        const {context, page} = await openPage(size, {scheme, reducedMotion: "reduce"});
        const isPhone = size.options.viewport.width <= 820;
        await waitThumbs(page);
        await page.screenshot({path: path.join(SHOT_DIR, `start-${size.name}-${scheme}.png`), timeout: SHOT_LIMIT_MS});
        await expectNoSidewaysOverflow(page, `the start screen at ${size.name} px`);
        assert.deepEqual(await findLookFaults(page), [], `the start screen at ${size.name} px has a gradient or a purple colour`);
        await openEditor(page, heartFolder);
        await waitDrawn(page);
        if (isPhone) {
          await showTab(page, "View");
        }
        await page.screenshot({path: path.join(SHOT_DIR, `stage-${size.name}-${scheme}.png`), timeout: SHOT_LIMIT_MS});
        await expectNoSidewaysOverflow(page, `the stage at ${size.name} px`);
        assert.deepEqual(await findLookFaults(page), [], `the stage at ${size.name} px has a gradient or a purple colour`);
        await page.locator(".timeline").screenshot({path: path.join(SHOT_DIR, `timeline-${size.name}-${scheme}.png`), timeout: SHOT_LIMIT_MS});
        if (isPhone) {
          await showTab(page, "Scenes");
        }
        await waitThumbs(page);
        await page.locator(".scene-list").screenshot({path: path.join(SHOT_DIR, `scene-list-${size.name}-${scheme}.png`), timeout: SHOT_LIMIT_MS});
        await expectNoSidewaysOverflow(page, `the scene list at ${size.name} px`);
        if (size.name === "1440" || size.name === "375") {
          if (isPhone) {
            await showTab(page, "Details");
          }
          await page.getByRole("button", {name: "Change tool"}).click();
          const dialog = page.getByRole("dialog");
          await dialog.locator(".tool-row .thumb img").first().waitFor({timeout: THUMB_LIMIT_MS});
          await page.screenshot({path: path.join(SHOT_DIR, `tool-picker-${size.name}-${scheme}.png`), timeout: SHOT_LIMIT_MS});
          await expectNoSidewaysOverflow(page, `the tool picker at ${size.name} px`);
        }
        await context.close();
      });
    }
  }
});
