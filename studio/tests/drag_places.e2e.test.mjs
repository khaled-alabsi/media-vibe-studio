// A matrix item dragged with the mouse on the studio's picture gets its new place in the scene's numbers.
// Run: node --test --test-timeout=900000 studio/tests/drag_places.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built.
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

let browser;
let serverProcess;
let serverUrl;
let projectsDir;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-drag-places-"));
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

// A new project with one scene of the tool, opened in a window of its own; `readData` gives the scene's content as it is saved.
async function openToolScene(template, change = {}) {
  const context = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await context.newPage();
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
  const catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: `Drag ${template}`, kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = [model.buildSceneFromTemplate(catalogue.templates.find((entry) => entry.name === template), "scene-1", template)].map((scene) => ({...scene, ...change}));
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  await page.goto(`${serverUrl}/#/project/${made.folder}`);
  await page.reload();
  const readScene = async () => (await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json()).scenes[0];
  const readData = async () => (await readScene()).data;
  return {context, page, project, readData, readScene};
}

test("what a picked thing does in the animation on the screen is chosen in its bar, and the bar and the note cover nothing defect", async () => {
  // Defect: a box was lit only by finding its action in the form; the bar ran out of the stage at 1100 px, and the note with Undo lay
  // over the form's "+ Action" for 8 seconds and took its click.
  // Fix: the bar has "In animation 1" with a tick for each action that names the thing, it is as narrow as the stage, and the note stands in the Play row.
  const {context, page, project, readScene} = await openToolScene("flowchart");
  const boxId = project.scenes[0].data.nodes[0].id;
  const isLit = (scene) => (scene.animations[0].events || []).some((event) => event.action === "highlight" && event.targets.includes(boxId));
  const waitForLit = async (wanted) => {
    let found = !wanted;
    for (let tries = 0; tries < 60 && found !== wanted; tries += 1) {     // the studio saves a moment after a change
      await page.waitForTimeout(250);
      found = isLit(await readScene());
    }
    assert.equal(found, wanted);
  };
  assert.equal(isLit(await readScene()), false);
  for (const [width, height] of [[1440, 900], [1100, 800]]) {
    await page.setViewportSize({width, height});
    await page.getByRole("button", {name: /^Scene 1, animation 1/}).click();
    const box = page.frameLocator("iframe[title='Scene page']").locator("[data-field='nodes.0']").first();
    await box.waitFor({timeout: SEEN_LIMIT_MS});
    await page.waitForTimeout(1000);          // the stage takes its new size and the box has faded in
    const spot = await box.boundingBox();
    await page.mouse.click(spot.x + spot.width / 2, spot.y + spot.height / 2);
    await page.getByRole("button", {name: "In animation 1"}).click();
    await page.getByRole("menuitem", {name: "Make it stand out", exact: true}).click();
    await page.getByRole("menuitem", {name: "Make it stand out (on)", exact: true}).waitFor({timeout: SEEN_LIMIT_MS});
    await waitForLit(true);
    const [bar, stage] = [await page.locator(".picture-item-bar").boundingBox(), await page.getByTestId("drop-area").boundingBox()];
    assert.ok(bar.x >= stage.x && bar.x + bar.width <= stage.x + stage.width, `at ${width} px the bar runs out of the stage: ${JSON.stringify({bar, stage})}`);
    const coveredList = await page.evaluate(() => {
      const note = document.querySelector(".undo-notice").getBoundingClientRect();
      return [...document.querySelectorAll("button, input, select, textarea")].filter((control) => !control.closest(".undo-notice, [role=menu]")).filter((control) => {
        const own = control.getBoundingClientRect();
        return own.width > 0 && own.left < note.right && own.right > note.left && own.top < note.bottom && own.bottom > note.top;
      }).map((control) => control.getAttribute("aria-label") || control.textContent).filter((name) => !name.startsWith("The drawing"));
    });
    assert.deepEqual(coveredList, [], `at ${width} px the note lies over a control`);
    await page.keyboard.press("Escape");
    await page.locator(".undo-notice").getByRole("button", {name: "Undo"}).click();
    await waitForLit(false);
  }
  await context.close();
});

test("a click on a bit turns it over, and a double-click types and turns none defect", async () => {
  // Defect: a click on a bit picked the whole row and changed nothing; a bit was turned by typing all of them in the form.
  // Fix: the bit under a single click turns over, and one Undo turns it back.
  const {context, page, readData} = await openToolScene("bits");
  await page.getByRole("button", {name: /^Scene 1, animation 1/}).click();
  const lowest = page.frameLocator("iframe[title='Scene page']").locator(".bit").first();
  await page.waitForFunction(() => {
    const bit = document.querySelector("iframe[title='Scene page']")?.contentDocument?.querySelector(".bit");
    return Boolean(bit) && Number(getComputedStyle(bit).opacity) > 0.9;
  }, undefined, {timeout: SEEN_LIMIT_MS});
  const waitForBits = async (wanted) => {
    let bits = "";
    for (let tries = 0; tries < 60 && bits !== wanted; tries += 1) {     // the studio saves a moment after a change
      await page.waitForTimeout(250);
      ({bits} = await readData());
    }
    assert.equal(bits, wanted);
  };
  const box = await lowest.boundingBox();
  const [x, y] = [box.x + box.width / 2, box.y + box.height / 2];
  assert.equal((await readData()).bits, "00101101");
  await page.mouse.click(x, y);
  await page.locator(".undo-notice", {hasText: "Bit turned to 0"}).waitFor();
  await waitForBits("00101100");
  await page.getByRole("button", {name: "Undo the last change"}).click();
  await waitForBits("00101101");
  await page.mouse.dblclick(x, y);
  await page.waitForTimeout(1500);          // longer than the wait for a second click and the save after a change
  assert.equal((await readData()).bits, "00101101", "a double-click turned a bit");
  await context.close();
});

test("a party pulled onto a party keeps its name in its box and sends it a message defect", async () => {
  // Defect: the pulled party's name ran twice as far as its box, out of the picture. Fix: only the outer of two marked parts is moved.
  const data = {parties: [{id: "app", label: "App"}, {id: "api", label: "API"}, {id: "db", label: "Data"}],
                messages: [{id: "ask", from: "app", to: "api", request: {method: "GET", path: "/users"}}]};
  const {context, page, readData} = await openToolScene("request_response", {data, animations: [{words: "", mood: "neutral", events: [{action: "send", targets: ["ask"]}]}]});
  const partyOf = (place) => page.frameLocator("iframe[title='Scene page']").locator(`[data-field='parties.${place}']`);
  await partyOf(1).first().waitFor({timeout: SEEN_LIMIT_MS});
  const findMiddle = async (locator) => {
    const box = await locator.boundingBox();
    return {x: box.x + box.width / 2, y: box.y + box.height / 2};
  };
  const [from, to] = [await findMiddle(partyOf(1).first()), await findMiddle(partyOf(2).first())];
  await page.mouse.move(from.x, from.y);
  await page.mouse.down();
  await page.mouse.move(to.x, to.y, {steps: 8});
  const [box, name] = [await findMiddle(partyOf(1).first()), await findMiddle(partyOf(1).last())];
  assert.ok(Math.abs(box.x - to.x) < 3 && Math.abs(name.x - box.x) < 3, `the name left its box: ${JSON.stringify({box, name, to})}`);
  await page.mouse.up();
  let messages = [];
  for (let tries = 0; tries < 60 && messages.length < 2; tries += 1) {     // the studio saves a moment after a change
    await page.waitForTimeout(250);
    ({messages} = await readData());
  }
  assert.deepEqual([messages[1]?.from, messages[1]?.to], ["api", "db"]);
  await context.close();
});

test("a pulled pin of the map and of the globe stays where it is let go while it is picked defect", async () => {
  // Defect: the map zoomed anew and the globe turned after the pull, so the pin stood somewhere else than where it was let go.
  // Fix: the view of the pull is held while the pin stays picked; Escape lets it go.
  for (const tool of ["map", "globe"]) {
    const {context, page, project, readData} = await openToolScene(tool);
    await page.getByRole("button", {name: /^Scene 1, animation 1/}).click();
    const readPin = () => page.evaluate(() => {
      const frame = [...document.querySelectorAll("iframe[title='Scene page']")].pop();
      const pin = [...(frame?.contentDocument?.querySelectorAll("[data-field='places.0']") || [])].map((one) => (one.tagName === "circle" ? one : one.querySelector("circle"))).find(Boolean);
      if (!pin) {
        return null;
      }
      const [box, outer] = [pin.getBoundingClientRect(), frame.getBoundingClientRect()];
      const zoom = outer.width / frame.offsetWidth;
      return box.width > 0 ? {x: outer.left + (box.left + box.width / 2) * zoom, y: outer.top + (box.top + box.height / 2) * zoom} : null;
    });
    let pin = null;
    for (let tries = 0; tries < 60 && !pin; tries += 1) {
      await page.waitForTimeout(250);
      pin = await readPin();
    }
    await page.waitForTimeout(1000);          // the page has drawn the animation chosen
    pin = await readPin();
    const [x, y] = [pin.x + 60, pin.y + 50];
    await page.mouse.move(pin.x, pin.y);
    await page.mouse.down();
    await page.mouse.move(x, y, {steps: 8});
    await page.mouse.up();
    let {places} = project.scenes[0].data;
    for (let tries = 0; tries < 60 && places[0].lat === project.scenes[0].data.places[0].lat; tries += 1) {     // the studio saves a moment after a change
      await page.waitForTimeout(250);
      ({places} = await readData());
    }
    await page.waitForTimeout(2500);          // the picture is made again with the new place
    const held = await readPin();
    assert.ok(Math.hypot(held.x - x, held.y - y) < 4, `${tool}: the pin left the place it was let go at: ${JSON.stringify({held, x, y})}`);
    await page.keyboard.press("Escape");
    let own = held;
    for (let tries = 0; tries < 40 && (!own || Math.hypot(own.x - x, own.y - y) < 4); tries += 1) {
      await page.waitForTimeout(250);
      own = await readPin();
    }
    assert.ok(own && Math.hypot(own.x - x, own.y - y) >= 4, `${tool}: the picture is drawn in its own view once the pin is not picked`);
    await context.close();
  }
});

test("a pull over a recording makes a place in the animation on the screen, and its frame lies over the recording defect", async () => {
  // Defect: the place got an animation of its own beside the action the pull wrote, and the pulled recording covered its own frame and every circle.
  // Fix: the action is written first, and a thing whose pull the page draws keeps its layer.
  const {context, page, project, readScene} = await openToolScene("screen_recording");
  const before = project.scenes[0];
  await page.getByRole("button", {name: /^Scene 1, animation 1/}).click();
  await page.waitForFunction(() => document.querySelector("iframe[title='Scene page']")?.contentDocument?.querySelector("[data-field='src'] video")?.readyState >= 2, undefined, {timeout: SEEN_LIMIT_MS});
  await page.waitForTimeout(1000);          // the page has drawn the animation chosen
  const stage = await page.locator("iframe[title='Scene page']").last().boundingBox();
  const at = (x, y) => [stage.x + stage.width * x, stage.y + stage.height * y];
  await page.mouse.move(...at(0.3, 0.4));
  await page.mouse.down();
  await page.mouse.move(...at(0.5, 0.7), {steps: 8});
  const isFrameOnTop = await page.evaluate(() => {
    const pageDocument = [...document.querySelectorAll("iframe[title='Scene page']")].pop().contentDocument;
    const drawn = pageDocument.querySelector(".rec-new-place");
    drawn.style.pointerEvents = "auto";
    const box = drawn.getBoundingClientRect();
    return pageDocument.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2) === drawn;
  });
  assert.equal(isFrameOnTop, true, "the frame of the new place is hidden");
  await page.mouse.up();
  let after = before;
  for (let tries = 0; tries < 60 && after.data.marks.length === before.data.marks.length; tries += 1) {     // the studio saves a moment after a change
    await page.waitForTimeout(250);
    after = await readScene();
  }
  const made = after.data.marks.at(-1);
  assert.equal(after.animations.length, before.animations.length, "the place got an animation of its own");
  assert.ok(after.animations[0].events.some((event) => event.action === "point" && event.targets.includes(made.id)), JSON.stringify(after.animations[0]));
  await page.getByRole("button", {name: "In animation 1"}).waitFor();      // the bar of the new place
  await context.close();
});

test("a matrix item dragged on the picture moves in the scene's numbers", async () => {
  const {context, page, project, readData} = await openToolScene("matrix");
  await page.getByRole("button", {name: /^Scene 1, animation 2/}).click();      // the animation that brings the item in
  const item = page.frameLocator("iframe[title='Scene page']").locator("[data-field='items.0'] .dot");
  await page.waitForFunction(() => {
    const pageDocument = document.querySelector("iframe[title='Scene page']")?.contentDocument;
    const marked = pageDocument?.querySelector("[data-field='items.0']");
    return Boolean(marked) && Number(pageDocument.defaultView.getComputedStyle(marked).opacity) > 0.9;
  }, undefined, {timeout: SEEN_LIMIT_MS});
  const before = project.scenes[0].data.items[0];
  const box = await item.boundingBox();
  const [x, y] = [box.x + box.width / 2, box.y + box.height / 2];
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 120, y + 60, {steps: 8});
  await page.mouse.up();
  let after = before;
  for (let tries = 0; tries < 40 && after.x === before.x; tries += 1) {     // the studio saves a moment after a change
    await page.waitForTimeout(250);
    after = (await readData()).items[0];
  }
  assert.ok(after.x > before.x && after.y < before.y, `the item did not move right and down: ${JSON.stringify({before, after})}`);
  await context.close();
});
