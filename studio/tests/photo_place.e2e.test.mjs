// A place on a photo is set on the photo itself, in a real browser at 1280 px with a mouse and on a 390 px phone with a finger: the frame is pulled by its
// middle and by a corner, a click on the photo brings it there, a face the program finds is a box to click, the arrow keys step it, each pull is one Undo
// step, and the numbers stand behind "Exact numbers". The faces are found by the program's own small model; no other model is called.
// Run: node --test --test-timeout=900000 studio/tests/photo_place.e2e.test.mjs   (MVS_KEEP_BUILT_PAGE=1 runs on the page as it was last built)
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const PORTRAIT_FILE = path.join(REPO_ROOT, "studio", "samples", "_media", "077262c9b0c87d5a81175876.jpg");     // one face, of a sample the repository keeps
const READY_LIMIT_MS = 180000;     // the server imports the program first
const SAVE_LIMIT_MS = 30000;
const FINGER_PX = 44;              // the least side of a finger's target
const START = {x: 0.1, y: 0.1, w: 0.3, h: 0.2};     // the first spot before each test
const SIZE_LIST = [
  {name: "desktop", options: {viewport: {width: 1280, height: 800}}},
  {name: "phone", options: {...devices["iPhone 13"], viewport: {width: 390, height: 844}}},
];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let catalogue;

before(async () => {
  if (!process.env.MVS_KEEP_BUILT_PAGE && !process.env.MVS_PAGE_DIR) {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8", shell: process.platform === "win32"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-photo-place-"));
  const pythonPath = process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python";
  serverUrl = await new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, pythonPath), ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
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
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  rmSync(projectsDir, {recursive: true, force: true, maxRetries: 10, retryDelay: 200});
});

async function logIn(page) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
}

// Make a project of one spotlight scene over the portrait, with one spot at START, and open its form.
async function openSpotScene(page, size) {
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: `Places ${size.name}`, kind: "long"}})).json();
  const kept = await (await page.request.post(`${serverUrl}/api/make/own-picture`,
                                              {data: {folder: made.folder, name: "portrait.jpg", data: readFileSync(PORTRAIT_FILE).toString("base64")}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  const entry = catalogue.templates.find((tool) => tool.name === "spotlight_photo");
  const scene = model.buildSceneFromTemplate(entry, "scene-1", "The actor", project.resolution);
  scene.data = {...scene.data, src: `resource:${kept.file}`, spots: [{...scene.data.spots[0], ...START}, ...scene.data.spots.slice(1)]};
  project.pictures = [{file: kept.file, prompt: "portrait.jpg"}];
  project.scenes = [scene];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  if (size.name === "phone") {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
  }
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Tool"}).click();
  const field = page.locator(".photo-place").first();
  await field.locator("img").evaluate((image) => image.decode());
  await field.scrollIntoViewIfNeeded();
  return field;
}

// Give me the first spot as the page saves it, once it satisfies `isDone`; `act` makes the change.
async function saveAfter(page, isDone, act) {
  const [answer] = await Promise.all([
    page.waitForResponse((response) => response.request().method() === "PUT" && /\/api\/projects\/[^/]+$/.test(new URL(response.url()).pathname)
                                       && isDone(JSON.parse(response.request().postData()).scenes[0].data.spots[0]), {timeout: SAVE_LIMIT_MS}),
    act(),
  ]);
  return JSON.parse(answer.request().postData()).scenes[0].data.spots[0];
}

// Pull an element by its middle with the mouse, or with a finger on the phone.
async function pull(page, size, target, across, down) {
  const box = await target.boundingBox();
  const [x, y] = [box.x + box.width / 2, box.y + box.height / 2];
  if (size.name === "desktop") {
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + across, y + down, {steps: 5});
    await page.mouse.up();
    return;
  }
  const touch = await page.context().newCDPSession(page);
  const send = (type, touchPoints) => touch.send("Input.dispatchTouchEvent", {type, touchPoints});
  await send("touchStart", [{x, y}]);
  for (let step = 1; step <= 5; step += 1) {
    await send("touchMove", [{x: x + across * step / 5, y: y + down * step / 5}]);
  }
  await send("touchEnd", []);
}

const isNear = (found, wanted) => Math.abs(found - wanted) < 0.02;     // a pull lands on whole screen pixels

describe("a place on a photo", () => {
  before(async () => {
    const page = await browser.newPage();
    await logIn(page);
    catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
    await page.close();
  });

  for (const size of SIZE_LIST) {
    test(`is pulled, made larger, put on a face and taken back (${size.name})`, async () => {
      const context = await browser.newContext(size.options);
      const page = await context.newPage();
      await logIn(page);
      const field = await openSpotScene(page, size);
      const photo = await field.locator("img").boundingBox();
      const frame = field.locator(".photo-place-mark");

      // 1. the middle moves it and keeps its size, the lower right corner makes it larger and keeps its upper left corner
      const moved = await saveAfter(page, (spot) => spot.x !== START.x, () => pull(page, size, frame, photo.width * 0.2, photo.height * 0.3));
      assert.ok(isNear(moved.x, 0.3) && isNear(moved.y, 0.4), `moved to ${moved.x}, ${moved.y}`);
      assert.deepEqual([moved.w, moved.h], [START.w, START.h]);
      const corner = field.locator("[data-corner=se]");
      if (size.name === "phone") {
        const target = await corner.boundingBox();
        assert.ok(target.width >= FINGER_PX && target.height >= FINGER_PX, `the corner is ${target.width} x ${target.height} px`);
      }
      const larger = await saveAfter(page, (spot) => spot.w !== START.w, () => pull(page, size, corner, photo.width * 0.1, photo.height * 0.1));
      assert.deepEqual([larger.x, larger.y], [moved.x, moved.y]);
      assert.ok(isNear(larger.w, 0.4) && isNear(larger.h, 0.3), `grew to ${larger.w} x ${larger.h}`);

      // 2. each pull is one step for Undo
      const back = await saveAfter(page, (spot) => spot.w === START.w, () => page.getByRole("button", {name: "Undo the last change"}).click());
      assert.deepEqual([back.x, back.y, back.w, back.h], [moved.x, moved.y, START.w, START.h]);

      // 3. the face of the portrait takes the frame
      const face = field.getByRole("button", {name: /use face 1$/});
      const {faces} = await (await page.request.post(`${serverUrl}/api/make/faces`, {data: {folder: page.url().split("/").at(-1), file: (await field.locator("img").getAttribute("src")).split("/").at(-1)}})).json();
      const onFace = await saveAfter(page, (spot) => isNear(spot.x, faces[0].x) && isNear(spot.w, faces[0].w), () => face.click());
      assert.ok(isNear(onFace.y, faces[0].y) && isNear(onFace.h, faces[0].h));
      assert.equal(await face.count(), 0, "a face the frame stands on is not offered again");

      // 4. a click on the photo brings the frame's middle there
      const box = await field.locator(".photo-place-area").boundingBox();
      const clicked = await saveAfter(page, (spot) => spot.y !== onFace.y, () => field.locator(".photo-place-area").click({position: {x: box.width * 0.5, y: box.height * 0.85}}));
      assert.ok(isNear(clicked.x + clicked.w / 2, 0.5) && clicked.y + clicked.h <= 1.001, `the frame stands at ${clicked.x}, ${clicked.y}`);
      await expectNoSidewaysOverflow(page, `the form on the ${size.name}`);
      await context.close();
    });
  }

  test("is stepped with the arrow keys, and its numbers stand behind Exact numbers", async () => {
    const size = SIZE_LIST[0];
    const context = await browser.newContext(size.options);
    const page = await context.newPage();
    await logIn(page);
    const field = await openSpotScene(page, {...size, name: "keys"});      // a project of its own
    await field.locator(".photo-place-mark").focus();
    const stepped = await saveAfter(page, (spot) => spot.y !== START.y, async () => {
      await page.keyboard.press("ArrowRight");
      await page.keyboard.press("Shift+ArrowDown");
    });
    assert.deepEqual([stepped.x, stepped.y], [0.11, 0.15]);

    const leftEdge = page.locator('[data-field-path="spots.0.x"] input');
    assert.equal(await leftEdge.isVisible(), false);
    await page.getByText("Exact numbers", {exact: true}).first().click();
    assert.equal(await leftEdge.inputValue(), "0.11");
    const typed = await saveAfter(page, (spot) => spot.x === 0.25, () => leftEdge.fill("0.25"));
    assert.equal(typed.y, 0.15);
    await context.close();
  });

  test("a recording's place to point at is a frame on the recording or words, in boxes with names defect", async () => {
    // The defect: each place of a screen recording was one box of JSON ({"id": "title-box", "x": 0.74, ...}), since it is either four numbers or words.
    // The fix: the contract names the two ways, so the form offers them as a choice and shows the boxes of the chosen one, with the frame.
    const context = await browser.newContext(SIZE_LIST[0].options);
    const page = await context.newPage();
    await logIn(page);
    const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Recording", kind: "long"}})).json();
    const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
    const scene = model.buildSceneFromTemplate(catalogue.templates.find((tool) => tool.name === "screen_recording"), "scene-1", "The page", project.resolution);
    project.scenes = [scene];
    assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
    await page.goto(`${serverUrl}/#/project/${made.folder}`);
    await page.reload();
    await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Tool"}).click();

    const mark = page.locator('.list-item[data-field-path="marks.0"]');
    await mark.waitFor();
    assert.equal(await mark.getByText("JSON").count(), 0);
    assert.equal(await mark.locator(".photo-place video").count(), 1);
    const choice = mark.getByRole("combobox", {name: "How you give the place"});
    const saveMark = async (isDone, act) => {
      const [answer] = await Promise.all([
        page.waitForResponse((response) => response.request().method() === "PUT" && isDone(JSON.parse(response.request().postData()).scenes[0].data.marks[0]), {timeout: SAVE_LIMIT_MS}),
        act(),
      ]);
      return JSON.parse(answer.request().postData()).scenes[0].data.marks[0];
    };
    const inWords = await saveMark((one) => one.find === "the Save button", async () => {
      await choice.selectOption({label: "Words for what to point at"});
      await mark.getByLabel("What to point at", {exact: true}).fill("the Save button");
    });
    assert.equal(inWords.x, undefined);
    assert.equal(inWords.label, scene.data.marks[0].label, "its words on the picture stay");
    const asFrame = await saveMark((one) => one.find === undefined, () => choice.selectOption({label: "A frame on the recording"}));
    assert.ok(asFrame.width >= 0.1 && asFrame.height >= 0.1, "the new frame is large enough to see and pull");
    assert.equal(await mark.locator(".photo-place-mark.is-frame").count(), 1);
    await context.close();
  });
});
