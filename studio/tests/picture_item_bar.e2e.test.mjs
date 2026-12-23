// On a desktop, a click on an item of the picture shows a bar on the picture: move it, add another, remove it.
// Run: node --test --test-timeout=900000 studio/tests/picture_item_bar.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built (to see the test fail on older code).
import {after, before, test} from "node:test";
import "./no_local_settings.mjs";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium} from "playwright";
import * as model from "../web/src/project_model.js";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const IS_WINDOWS = process.platform === "win32";
const PYTHON = path.join(REPO_ROOT, ".venv", IS_WINDOWS ? "Scripts/python.exe" : "bin/python");
const READY_LIMIT_MS = 180000;          // the server imports d2v first
const SEEN_LIMIT_MS = 15000;
const SAVED_LIMIT_MS = 60000;           // a save waits behind the small tool pictures while a busy computer draws them

let browser;
let serverProcess;
let serverUrl;
let projectsDir;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-item-bar-"));
  return new Promise((resolve, reject) => {
    serverProcess = spawn(PYTHON, ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"], env: {...process.env, PYTHONUTF8: "1", PYTHONUNBUFFERED: "1"}});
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
    const build = spawnSync("npm run build:studio", {cwd: REPO_ROOT, encoding: "utf8", shell: true});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  serverUrl = await startStudio();
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  if (projectsDir) {
    rmSync(projectsDir, {recursive: true, force: true, maxRetries: 5});
  }
});

// Open a new project whose one scene is the tool's example, with what a test does and reads in it.
async function openToolScene(toolName, projectName = `Item bar ${toolName}`) {
  const page = await browser.newPage({viewport: {width: 1440, height: 900}});
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: projectName, kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === toolName), "scene-1", "Item bar")];
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  const readData = async () => (await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json()).scenes[0].data;
  // do `action` and give back once the save it causes has been answered
  const saveAfter = async (action) => {
    const saved = page.waitForResponse((response) => response.request().method() === "PUT" && response.url().endsWith(`/api/projects/${made.folder}`),
                                       {timeout: SAVED_LIMIT_MS});
    await action();
    await saved;
  };
  const findMiddle = async (text) => {
    const label = page.frameLocator("iframe[title='Scene page']").getByText(text, {exact: true}).first();
    await label.waitFor({timeout: SEEN_LIMIT_MS});
    const element = await label.elementHandle();      // a click picks only what has faded in
    await (await element.ownerFrame()).waitForFunction((word) => {
      let shown = 1;
      for (let part = word; part; part = part.parentElement) {
        shown *= Number(getComputedStyle(part).opacity);
      }
      return shown > 0.3;
    }, element, {timeout: SEEN_LIMIT_MS});
    const box = await label.boundingBox();
    return [box.x + box.width / 2, box.y + box.height / 2];
  };
  const clickText = async (text) => page.mouse.click(...await findMiddle(text));
  return {page, readData, saveAfter, findMiddle, clickText};
}

test("a slice clicked on the picture is moved, added to and removed from the bar on the picture", async () => {
  const {page, readData, saveAfter, clickText} = await openToolScene("pie");
  const readNames = async () => (await readData()).slices.map((slice) => slice.label);

  await clickText("Social");
  const bar = page.getByRole("toolbar", {name: "Social picked"});
  await saveAfter(() => bar.getByRole("button", {name: "Move earlier"}).click({timeout: SEEN_LIMIT_MS}));
  assert.deepEqual(await readNames(), ["Social", "Search", "Direct"]);
  await saveAfter(() => bar.getByRole("button", {name: "Remove Social"}).click());
  assert.deepEqual(await readNames(), ["Search", "Direct"]);
  await clickText("Direct");
  await saveAfter(() => page.getByRole("toolbar", {name: "Direct picked"}).getByRole("button", {name: "Add"}).click({timeout: SEEN_LIMIT_MS}));
  assert.deepEqual(await readNames(), ["Search", "Direct", "New"], "the new slice stands after the picked one, with none of the example's words");
  await page.getByRole("toolbar", {name: "New picked"}).waitFor({timeout: SEEN_LIMIT_MS});
  await saveAfter(() => page.keyboard.type("Gym", {delay: 30}));
  await page.waitForTimeout(1500);
  assert.deepEqual(await readNames(), ["Search", "Direct", "Gym"], "typing named the new slice");
});

test("the form lights the item picked on the picture after a move and after Undo defect", async () => {
  // Defect: after a frame was moved, or the move taken back, the bar named one frame and the form lit another, so words typed there would
  // change the wrong one. Fix: the light is set again each time the content changes.
  const {page, saveAfter, clickText} = await openToolScene("lobby_wall");
  const findLit = async () => page.locator(".panel-details .list-item.is-picked-item").evaluateAll((list) => list.map((item) => [...item.querySelectorAll("input")].map((box) => box.value).filter(Boolean)[0]));
  const readPicked = async () => (await page.getByRole("toolbar", {name: / picked$/}).getAttribute("aria-label")).replace(" picked", "");
  const expectSame = async (moment) => {
    await page.waitForTimeout(700);
    const picked = await readPicked();
    const lit = await findLit();
    assert.equal(lit.length, 1, `${moment}: one item is lit, not ${lit}`);
    assert.ok(String(lit[0]).startsWith(picked) || picked.startsWith(String(lit[0])), `${moment}: the bar names ${picked}, the form lights ${lit[0]}`);
  };
  await clickText("First role");
  await expectSame("picked");
  const bar = page.getByRole("toolbar", {name: / picked$/});
  await saveAfter(() => bar.getByRole("button", {name: "Move later"}).click({timeout: SEEN_LIMIT_MS}));
  await expectSame("moved once");
  await saveAfter(() => bar.getByRole("button", {name: "Move later"}).click({timeout: SEEN_LIMIT_MS}));
  await expectSame("moved twice");
  await saveAfter(() => page.getByRole("button", {name: "Undo", exact: true}).first().click());
  await expectSame("taken back");
});

test("a photo is changed from its bar and by a double-click on it defect", async () => {
  // Defect: a photo picked on the picture could be changed only by its box in the form, and a double-click on it did nothing.
  // Fix: the bar of a photo, and of a thing that holds one, has "Change picture"; the double-click opens the same choice.
  const photo = path.join(REPO_ROOT, "studio/samples/_media/ee846f1c718337a8d862dd56.jpg");
  const single = await openToolScene("memorial_photo");
  const frame = await single.page.frameLocator("iframe[title='Scene page']").locator("canvas[data-field=src]").boundingBox();
  await single.page.mouse.click(frame.x + frame.width / 2, frame.y + frame.height * 0.3);
  const before = (await single.readData()).src;
  await single.page.getByRole("toolbar", {name: / picked$/}).getByRole("button", {name: "Change picture"}).click({timeout: SEEN_LIMIT_MS});
  await single.saveAfter(() => single.page.getByRole("dialog", {name: "Choose a picture"}).locator("input[type=file]").setInputFiles(photo));
  await single.page.getByRole("dialog").waitFor({state: "hidden", timeout: SAVED_LIMIT_MS});
  await single.page.waitForTimeout(2500);
  const after = (await single.readData()).src;
  assert.ok(after.startsWith("resource:") && after !== before, `the new photo is in the box: ${after}`);

  const several = await openToolScene("lobby_wall", "Item bar wall photo");
  await several.findMiddle("First role");      // the wall has faded in
  const spot = await several.page.frameLocator("iframe[title='Scene page']").locator("[data-field='frames.0']").first().boundingBox();
  await several.page.mouse.dblclick(spot.x + spot.width / 2, spot.y + spot.height * 0.4);
  await several.page.getByRole("dialog", {name: "Choose a picture"}).waitFor({timeout: SEEN_LIMIT_MS});
});

// The defect: with many buttons (a step of a process path: a colour, "Add a side path") the bar was wider than a small laptop's stage,
// so the bin and "Done" were cut off. The fix: the name gives way first, then the buttons go on in a second row.
test("every button of a full bar stands on the stage at 1100 and 1440 px defect", async () => {
  const {page, clickText} = await openToolScene("process_path");
  for (const width of [1440, 1100]) {
    await page.setViewportSize({width, height: 800});
    await clickText("Request");
    const bar = page.getByRole("toolbar", {name: "Request picked"});
    await bar.getByRole("button", {name: "Colour of the step"}).click({timeout: SEEN_LIMIT_MS});
    await page.getByRole("menuitem", {name: "Second colour"}).click();
    await bar.getByRole("button", {name: "Colour of the step: Second colour"}).waitFor({timeout: SEEN_LIMIT_MS});
    const stage = await page.getByTestId("drop-area").boundingBox();
    const box = await bar.boundingBox();
    assert.ok(box.x >= stage.x && box.x + box.width <= stage.x + stage.width + 1, `the bar stands on the stage at ${width} px`);
    for (const button of await bar.getByRole("button").all()) {
      const place = await button.boundingBox();
      const words = await button.innerText() || await button.getAttribute("aria-label");
      assert.ok(place.x >= box.x && place.x + place.width <= box.x + box.width + 1 && place.y >= box.y && place.y + place.height <= box.y + box.height + 1,
                `"${words}" stands inside the bar at ${width} px: ${JSON.stringify({place, box})}`);
    }
    await bar.getByRole("button", {name: "Done"}).click();
  }
});

// The defect: on a small laptop the bar of a block took a second row, and with it a second strip of the drawing, though shorter buttons fit into one.
// The fix: a bar that was measured to take a second row shows its move buttons as arrows, then "Done" as a tick.
test("the bar of a block stands in one row at 1100 and 1440 px defect", async () => {
  const {page, clickText} = await openToolScene("hardware_stack");
  const blockName = (await (await page.request.get(`${serverUrl}/api/templates`)).json()).templates.find((entry) => entry.name === "hardware_stack").example.data.blocks[0].title;
  for (const width of [1440, 1100]) {
    await page.setViewportSize({width, height: 800});
    await clickText(blockName);
    const bar = page.getByRole("toolbar", {name: `${blockName} picked`});
    await bar.waitFor({timeout: SEEN_LIMIT_MS});
    const box = await bar.boundingBox();
    assert.ok(box.height < 60, `the bar is one row high at ${width} px: ${box.height}`);
    await bar.getByRole("button", {name: "Done"}).click();
  }
});

// The defect: at 1100 px the bar of a station took a second row, for "Mark as the slowest" beside "Add a time".
// The fix: at its tightest the bar says "Slowest"; the button's name stays the whole sentence.
test("the bar of a station stands in one row at 1100 px defect", async () => {
  const {page, clickText} = await openToolScene("conveyor");
  await page.setViewportSize({width: 1100, height: 800});
  await clickText("Build");
  const bar = page.getByRole("toolbar", {name: "Build picked"});
  await bar.getByRole("button", {name: "Mark as the slowest"}).waitFor({timeout: SEEN_LIMIT_MS});
  assert.equal(await bar.getByRole("button", {name: "Add a time"}).count(), 1);
  const box = await bar.boundingBox();
  assert.ok(box.height < 60, `the bar is one row high: ${box.height}`);
});

// The defect: the bar of a thing with a short name ("New", just added) put its last button in a second row, however wide the stage was: the name
// counted for less in the bar's width than the room it took in the row. The fix: the name counts for the 40 px it takes.
test("the bar of a thing just added stands in one row at 1440 px defect", async () => {
  const {page, clickText, saveAfter} = await openToolScene("pie", "Item bar short name");
  await clickText("Direct");
  await saveAfter(() => page.getByRole("toolbar", {name: "Direct picked"}).getByRole("button", {name: "Add"}).click({timeout: SEEN_LIMIT_MS}));
  const bar = page.getByRole("toolbar", {name: "New picked"});
  await bar.waitFor({timeout: SEEN_LIMIT_MS});
  await page.waitForTimeout(700);
  const box = await bar.boundingBox();
  assert.ok(box.height < 60, `the bar is one row high: ${box.height}`);
  assert.equal(await bar.getByText("Done", {exact: true}).count(), 1, "with so much room its buttons keep their words");
});

// The defect: a memory with more in it than it holds was refused with the page's own words ("gpu adds up to 61.6 GB"), and nothing led to the box.
// The fix: the red line under the picture names the memory by its title, stands alone, and its button puts the cursor into the box.
test("a memory that is too full is named in one red line that opens its box defect", async () => {
  const {page, readData, saveAfter} = await openToolScene("hardware_stack", "Item bar full memory");
  const data = await readData();
  const [part] = data.parts;
  const block = data.blocks.find((one) => one.id === part.place[0].block);
  const slot = page.locator(".panel-details [data-field-path='parts.0.place.0.gb'] input").first();
  await page.getByText("Building the view…").waitFor({state: "hidden", timeout: SAVED_LIMIT_MS});
  await saveAfter(() => slot.evaluate((input) => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(input, "900");
    input.dispatchEvent(new Event("input", {bubbles: true}));
    input.dispatchEvent(new Event("change", {bubbles: true}));
    input.blur();
  }));
  const line = page.getByTestId("content-fault");
  await line.waitFor({timeout: SEEN_LIMIT_MS});
  assert.match(await line.innerText(), new RegExp(`^${block.title.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")} holds`));
  await line.getByRole("button", {name: "Show its box"}).click();
  await page.waitForFunction(() => document.activeElement?.closest("[data-field-path]")?.dataset.fieldPath === "parts.0.place.0.gb", null, {timeout: SEEN_LIMIT_MS});
  await page.waitForTimeout(3000);            // the page's own refusal comes once the scene is drawn again
  assert.equal(await page.locator(".frame-note[role='alert']").count(), 0, "the page's own error does not say it a second time");
});

// The defect: a stage of a ring pulled to another place was no longer picked, so the next press on Delete or Remove did nothing
// or took the stage that had moved aside. The fix keeps the pulled stage picked at its new place, where a tool's page moves it itself.
test("a stage pulled to another place of the ring stays the picked one, and Remove takes it defect", async () => {
  const {page, readData, saveAfter, findMiddle} = await openToolScene("cycle");
  const names = (await readData()).stages.map((stage) => stage.name);
  const from = await findMiddle(names[0]);
  const to = await findMiddle(names[2]);
  assert.equal(await page.getByRole("toolbar", {name: `${names[0]} picked`}).count(), 0, "nothing is picked before the pull");
  await saveAfter(async () => {
    await page.mouse.move(...from);
    await page.mouse.down();
    await page.mouse.move((from[0] + to[0]) / 2, (from[1] + to[1]) / 2, {steps: 5});
    await page.mouse.move(...to, {steps: 5});
    await page.mouse.up();
  });
  assert.equal((await readData()).stages[2].name, names[0]);
  const bar = page.getByRole("toolbar", {name: `${names[0]} picked`});
  await saveAfter(() => bar.getByRole("button", {name: `Remove ${names[0]}`}).click({timeout: SEEN_LIMIT_MS}));
  assert.deepEqual((await readData()).stages.map((stage) => stage.name), names.slice(1));
});
