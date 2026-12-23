// The tools critic's round 9 fixes (layer stack, linked list, map, matrix), each checked in a real browser at 1280 px and on a 375 px
// phone with touch: a packet's text and the layer it stops at are two boxes, the second names of a pair of stacks are made when the
// pair is ticked, send is offered only for a pair; a matrix's item moves by an item choice and two numbers in their range and a new
// item or place starts a step from the last; a map's view, bends, countries, rivers and travelling thing are boxes with their own words
// and checks; a linked list's nodes are chosen by their positions at that moment; an action that names a layer the content lost says so
// by its animation. Screenshots go to temp/scene-round9-keys/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round9_keys.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built (to see a test fail on older code).
import {after, afterEach, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {appendFileSync, mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {expectNoSidewaysOverflow, followRequests} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round9-keys");
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const SEEN_LIMIT_MS = 15000;            // a part that is already on the page shows within this
const SAVE_LIMIT_MS = 30000;            // the page saves half a second after the last change
const DRAWN_LIMIT_MS = 30000;           // the tool's page draws the scene after its timeline is built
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round9-"));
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

// Give me the wait for the page's save of the project once its first scene satisfies `isDone`; it gives the saved scene.
// Start it before the change and await it after.
async function waitForSave(page, isDone) {
  const response = await page.waitForResponse((answer) => {
    if (answer.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(answer.url()).pathname)) {
      return false;
    }
    return isDone(JSON.parse(answer.request().postData() || "{}").scenes[0]);
  }, {timeout: SAVE_LIMIT_MS});
  return JSON.parse(response.request().postData()).scenes[0];
}

// Make a project of one scene drawn with `toolName`, filled with the tool's own example, changed by `edit`.
function makeToolProject(page, name, toolName, edit = () => {}) {
  return makeProject(page, name, (project) => {
    const scene = model.buildSceneFromTemplate(findTool(toolName), "scene-1", name);
    project.scenes = [edit(scene) || scene];
  });
}

describe("the round 9 tool fixes", () => {
  before(async () => {
    const page = await browser.newPage();
    await logIn(page);
    catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
    await page.close();
  });

  for (const size of SIZE_LIST) {
    describe(`at ${size.width} px`, () => {
      let context;
      let page;
      let waitUntilAnswered;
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
      const openTool = async (folder) => {
        await openProject(page, folder);
        await showPart("Tool");
        await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
      };
      const eventOf = (animationNumber, eventNumber) => details.locator(".animation", {has: page.getByRole("button", {name: `Add action to animation ${animationNumber}`})})
        .locator(".event").nth(eventNumber - 1);
      const targetButtons = (event) => event.getByRole("group", {name: "Targets"}).getByRole("button");
      const optionList = (select) => select.locator("option").evaluateAll((list) => list.map((option) => [option.value, option.textContent]));
      const buttonTexts = (event) => targetButtons(event).evaluateAll((list) => list.map((button) => button.textContent));
      const actionNames = async (event) => (await optionList(event.getByRole("combobox").first())).map(([value]) => value);
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});
      const markPicture = () => page.evaluate(() => document.querySelector("iframe[title='Scene page']")?.setAttribute("data-old", "1"));
      // the tool's page has drawn the scene after the change, or has said it cannot: the frame's own state ("drawn" or "failed")
      const waitForNewPicture = async () => {
        await showPanel("View");
        await page.waitForFunction(() => {
          const frame = document.querySelector("iframe[title='Scene page']");
          const state = document.querySelector("[data-testid=frame]")?.dataset.pageState;
          return Boolean(frame) && !frame.hasAttribute("data-old") && ["drawn", "failed"].includes(state);
        }, undefined, {timeout: DRAWN_LIMIT_MS});
        return page.locator("[data-testid=frame]").getAttribute("data-page-state");
      };
      // Open a tool's scene and wait until its page has drawn it, then mark that picture.
      const openDrawn = async (folder) => {
        await openTool(folder);
        await showPanel("View");
        await page.waitForFunction(() => document.querySelector("[data-testid=frame]")?.dataset.pageState === "drawn", undefined, {timeout: DRAWN_LIMIT_MS});
        await markPicture();
        await showPart("Tool");
      };
      // the scene saved after the change, and the picture the tool's page drew from it
      const changeAndDraw = async (isDone, change) => {
        const saved = waitForSave(page, isDone);
        await change();
        const scene = await saved;
        const state = await waitForNewPicture();
        await showPart("Tool");
        await markPicture();
        return {scene, state};
      };

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        waitUntilAnswered = followRequests(page);
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      // Each change of a scene makes the server check and draw it, one drawing at a time. A test that changes a scene many times leaves
      // drawings queued behind its last change; the next test's page would wait behind them. So a test ends when the page has no request open.
      afterEach(async () => waitUntilAnswered());

      test("a packet's text and the layer it stops at are two boxes and a comma in the text breaks nothing defect", async () => {
        // Defect: the packet's layer button wrote the layer's id into the packet's text, several layers could be chosen, and a comma in the
        // packet's text split it in two so the scene stopped.
        // Fix: `down` and `up` give each place its own box (`target_slots`): the packet's text (at most 12 characters) and the layer it stops
        // at, a choice that may be left empty for "the bottom".
        const folder = await makeToolProject(page, `Packet ${size.name}`, "layer_stack");
        await openDrawn(folder);
        const down = eventOf(2, 1);
        const textBox = down.getByLabel("Packet text of action 1 of animation 2", {exact: true});
        const layerBox = down.getByLabel("Stops at layer of action 1 of animation 2", {exact: true});
        await textBox.waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await textBox.inputValue(), "GET /home");
        assert.equal(await layerBox.inputValue(), "transport");
        assert.deepEqual(await optionList(layerBox), [["", "the bottom"], ["app", "Application"], ["transport", "Transport"], ["internet", "Internet"], ["link", "Link"]]);
        assert.equal(await targetButtons(down).count(), 0, "no layer buttons that write an id into the text");

        let result = await changeAndDraw((scene) => scene.animations[1].events[0].targets[0] === "GET /a, b", () => textBox.fill("GET /a, b"));
        assert.deepEqual(result.scene.animations[1].events[0].targets, ["GET /a, b", "transport"], "a comma stays in the text");
        assert.equal(result.state, "drawn", "the scene draws with a comma in the packet's text");
        result = await changeAndDraw((scene) => scene.animations[1].events[0].targets.length === 1, () => layerBox.selectOption(""));
        assert.deepEqual(result.scene.animations[1].events[0].targets, ["GET /a, b"], "no layer: the packet goes to the bottom");
        assert.equal(result.state, "drawn");
        const saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets[1] === "internet");
        await layerBox.selectOption("internet");
        assert.deepEqual((await saved).animations[1].events[0].targets, ["GET /a, b", "internet"]);
        await shot("layer-packet");
        await expectNoSidewaysOverflow(page, "the layer stack's packet");
      });

      test("ticking two stacks gives the names their second one and send is offered only for a pair defect", async () => {
        // Defect: ticking "Two stacks side by side" left one name above the stacks and the scene stopped; `send` was offered with one stack.
        // Fix: a rule that sizes a list by a box (`allOf` with `else`) makes the list follow it, and `send` is offered only while the
        // content holds a pair (`needs_data`).
        const folder = await makeToolProject(page, `Pair ${size.name}`, "layer_stack");
        await openDrawn(folder);
        assert.equal((await actionNames(eventOf(1, 1))).includes("send"), false, "one stack: no send");
        const isPair = details.getByRole("checkbox", {name: "Two stacks side by side", exact: true});
        await isPair.waitFor({timeout: SEEN_LIMIT_MS});
        const result = await changeAndDraw((scene) => scene.data.pair === true, () => isPair.check());
        assert.equal(result.scene.data.labels.length, 2, "the second name is made with the pair");
        assert.equal(result.state, "drawn", "the pair draws with its two names");
        assert.equal((await actionNames(eventOf(1, 1))).includes("send"), true, "a pair: send is offered");
        const saved = waitForSave(page, (scene) => scene.data.pair === false);
        await isPair.uncheck();
        assert.equal((await saved).data.labels.length, 1, "one stack: one name");
        await shot("layer-pair");
        await expectNoSidewaysOverflow(page, "the layer stack's pair");
      });

      test("an action that names a layer the content lost says so by its animation in the form and in the live view defect", async () => {
        // Defect: a layer removed that a packet stops at left the scene stopped with a page error that named no animation and no action, and the
        // form never marked the typed target.
        // Fix: the form checks each place of an action (`findMissingTargets`): the choice shows "(not in the list)" in red and the live view
        // says `Action 1 of animation 2: Stops at layer is "transport", which the content does not hold`.
        const removing = await makeToolProject(page, `Removed ${size.name}`, "layer_stack");
        await openDrawn(removing);
        const saved = waitForSave(page, (scene) => scene.data.layers.length === 3);
        await details.getByRole("button", {name: "Remove Layers of the stack 2", exact: true}).click();
        const followed = (await saved).animations;
        assert.equal(JSON.stringify(followed).includes('"transport"'), false, "removing a layer in the form takes its name out of the actions");
        // a scene that still names a layer it does not hold (written so) is marked, and said in the form's words
        const folder = await makeToolProject(page, `Lost ${size.name}`, "layer_stack", (scene) => {
          scene.data.layers = scene.data.layers.filter((layer) => layer.id !== "transport");
        });
        await openProject(page, folder);
        await showPart("Tool");
        const layerBox = eventOf(2, 1).getByLabel("Stops at layer of action 1 of animation 2", {exact: true});
        assert.equal(await layerBox.getAttribute("aria-invalid"), "true", "the choice is marked");
        assert.ok((await optionList(layerBox)).some(([value, label]) => value === "transport" && label === "transport (not in the list)"));
        await showPanel("View");
        await page.getByRole("alert").filter({hasText: 'Action 1 of animation 2: Stops at layer is "transport", which the content does not hold'}).waitFor({timeout: SEEN_LIMIT_MS});
        await shot("layer-lost");
      });

      test("a matrix item moves by an item choice and two numbers in their range, and a new item starts a step from the last defect", async () => {
        // Defect: the quadrant buttons read top_left, an empty `move` stopped the scene, x and y were typed with no range, and a new item
        // started on top of the last one.
        // Fix: `move` gives each place its own box (an item, then two numbers inside their range), the quadrants read "Quick wins (top left
        // corner)" under "Quadrants", and a new item takes the free place nearest the last one (`distinct` with `step`).
        const folder = await makeToolProject(page, `Matrix ${size.name}`, "matrix");
        await openDrawn(folder);
        await details.getByRole("button", {name: "Add action to animation 1", exact: true}).click();
        let saved = waitForSave(page, (scene) => scene.animations[0].events[1].action === "move");
        await eventOf(1, 2).getByRole("combobox").first().selectOption("move");
        assert.deepEqual((await saved).animations[0].events[1].targets, ["cache", 0.5, 0.5], "a new move starts with an item and a place in the middle");
        const xBox = eventOf(1, 2).getByLabel("Place from left to right of action 2 of animation 1", {exact: true});
        assert.equal(await xBox.inputValue(), "0.5");
        await xBox.fill("2");
        assert.equal(await xBox.getAttribute("aria-invalid"), "true", "a place past 0.95 is red");
        saved = waitForSave(page, (scene) => scene.animations[0].events[1].targets[1] === 0.9);
        await xBox.fill("0.9");
        assert.deepEqual((await saved).animations[0].events[1].targets, ["cache", 0.9, 0.5]);

        const highlight = eventOf(3, 1);
        await targetButtons(highlight).first().waitFor({timeout: SEEN_LIMIT_MS});
        const texts = await buttonTexts(highlight);
        assert.ok(texts.includes("Quick wins (top left corner)"), `the quadrant by its name and its corner: ${texts}`);
        assert.equal(texts.some((text) => /top_left/.test(text.replace(/^\d+ /, "")) && !/\(/.test(text)), false, "no code word as a button");
        assert.deepEqual(await highlight.getByRole("group", {name: "Targets"}).getByRole("group").evaluateAll((list) => list.map((group) => group.getAttribute("aria-label"))),
                         ["Quadrants", "Items"]);

        saved = waitForSave(page, (scene) => scene.data.items.length === 3);
        await details.getByRole("button", {name: "Add Items on the matrix", exact: true}).click();
        await details.getByRole("button", {name: "Add Items on the matrix", exact: true}).click();
        const items = (await saved).data.items;
        const places = new Set(items.map((item) => `${item.x},${item.y}`));
        assert.equal(places.size, 3, `no two items on one place: ${[...places]}`);
        assert.ok(items.every((item) => item.x >= 0.05 && item.x <= 0.95 && item.y >= 0.08 && item.y <= 0.92), "inside the matrix");
        assert.ok(Math.abs(items[1].x - items[0].x) <= 0.3 + 1e-9 && Math.abs(items[1].y - items[0].y) <= 0.2 + 1e-9,
                  `a step from the last, far enough that the two names do not touch: ${[...places]}`);
        assert.equal(await details.getByText(/^Same place as/).count(), 0);
        await shot("matrix-items");
        await expectNoSidewaysOverflow(page, "the matrix's items");
      });

      test("a map's view is chosen by its titles, a bend starts between the route's places and a new place starts a step away defect", async () => {
        // Defect: the view was a JSON box showing `null`; a new bend of a route started at 0, 0 in boxes named X and Y; a new place started on
        // top of the last.
        // Fix: the view is chosen from "Fit the places", "The whole world" and "A region" (with its four edges in boxes), a bend is a pair of
        // boxes (Longitude, Latitude) that starts half way between the route's two places (`start_between`), a new place takes the free
        // place nearest the last (`distinct` with `step`).
        const folder = await makeToolProject(page, `Map ${size.name}`, "map");
        await openDrawn(folder);
        const view = details.getByLabel("Part of the world shown kind", {exact: true});
        await view.waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await optionList(view), [["unset", "Fit the places (default)"], ["0", "The whole world"], ["1", "A region"]]);
        assert.equal(await view.inputValue(), "unset", "no view is set: the places are fitted");
        let result = await changeAndDraw((scene) => Array.isArray(scene.data.view), () => view.selectOption("1"));
        assert.deepEqual(result.scene.data.view, [-12, 35, 45, 70], "a region starts as Europe");
        assert.equal(result.state, "drawn");
        const west = details.getByLabel("Part of the world shown region West edge", {exact: true});
        const saved = waitForSave(page, (scene) => scene.data.view[0] === -20);
        await west.fill("-20");
        assert.deepEqual((await saved).data.view, [-20, 35, 45, 70]);
        result = await changeAndDraw((scene) => scene.data.view === "world", () => view.selectOption("0"));
        assert.equal(result.state, "drawn", "the whole world draws");
        result = await changeAndDraw((scene) => scene.data.view === undefined, () => view.selectOption("unset"));
        assert.equal("view" in result.scene.data, false, "no view is left out");

        result = await changeAndDraw((scene) => (scene.data.routes[0].via || []).length === 1, () => details.getByRole("button", {name: "Add Bends of the route", exact: true}).click());
        assert.deepEqual(result.scene.data.routes[0].via, [[-32.66, 45.41]], "a bend half way between Frankfurt and New York");
        assert.equal(result.state, "drawn");
        assert.equal(await details.getByLabel("Bends of the route 1 Longitude", {exact: true}).inputValue(), "-32.66");
        assert.equal(await details.getByLabel("Bends of the route 1 Latitude", {exact: true}).inputValue(), "45.41");

        const placeSaved = waitForSave(page, (scene) => scene.data.places.length === 3);
        await details.getByRole("button", {name: "Add Places on the map", exact: true}).click();
        const places = (await placeSaved).data.places;
        assert.notDeepEqual([places[2].lon, places[2].lat], [places[1].lon, places[1].lat], "not on top of the last place");
        assert.ok(Math.abs(places[2].lon - places[1].lon) <= 10 && Math.abs(places[2].lat - places[1].lat) <= 10, "a step from the last place");
        await shot("map-view-bends");
        await expectNoSidewaysOverflow(page, "the map's view and bends");
      });

      test("a country or river typed from memory is checked against the map's names and a travelling thing needs no code prefix defect", async () => {
        // Defect: a country and a river were typed from memory ("Germnay" stopped the scene at the page), and what travels a route had to be
        // typed with the code word `object:`.
        // Fix: the boxes know the names the map draws from (`names_from`): a wrong country or river is red with "Not a country the map
        // knows", the travelling thing shows only its words ("ship") and is saved as `object:ship` (`value_prefix`).
        const folder = await makeToolProject(page, `Names ${size.name}`, "map");
        await openDrawn(folder);
        const country = details.getByLabel("Name of the country", {exact: true}).first();
        await country.waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await details.getByText("Not a country the map knows", {exact: true}).count(), 0, "Germany is a country");
        const saved = waitForSave(page, (scene) => scene.data.shades[0].country === "Germnay");
        await country.fill("Germnay");
        await saved;
        await details.getByText("Not a country the map knows", {exact: true}).waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await country.getAttribute("aria-invalid"), "true", "the box is red");
        await country.fill("France");
        await details.getByText("Not a country the map knows", {exact: true}).waitFor({state: "detached", timeout: SEEN_LIMIT_MS});

        await details.getByRole("button", {name: "Add Rivers to draw", exact: true}).click();
        const river = details.getByLabel("English name of the river", {exact: true}).first();
        await river.fill("Saalee");
        await details.getByText("Not a river the map knows", {exact: true}).waitFor({timeout: SEEN_LIMIT_MS});
        await river.fill("saale");
        await details.getByText("Not a river the map knows", {exact: true}).waitFor({state: "detached", timeout: SEEN_LIMIT_MS});

        const src = details.getByLabel("What travels the route", {exact: true}).first();
        const srcSaved = waitForSave(page, (scene) => scene.data.routes[0].src === "object:ship");
        await src.fill("ship");
        assert.equal((await srcSaved).data.routes[0].src, "object:ship", "the code word is put before the words");
        assert.equal(await src.inputValue(), "ship", "the box shows only the words");
        await shot("map-names");
        await expectNoSidewaysOverflow(page, "the map's names");
      });

      test("a linked list's nodes are chosen by their positions at that moment and an insert and a remove are boxes defect", async () => {
        // Defect: the positions of `point`, `insert` and `remove` were typed in a box that said `[name, i] or [name, null]`, with no range, so
        // a position past the end stopped the scene; `highlight` offered no node.
        // Fix: each place of `point`, `insert` and `remove` is its own choice (an arrow, a node or "no node", a new place, a value) from the
        // positions the list holds after the actions before it, and `highlight` and `done` offer those nodes as buttons.
        const folder = await makeToolProject(page, `List ${size.name}`, "linked_list");
        await openDrawn(folder);
        const point = eventOf(1, 2);
        const arrow = point.getByLabel("Arrow of action 2 of animation 1", {exact: true});
        await arrow.waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual((await optionList(arrow)).map(([value]) => value), ["head", "current", "prev"]);
        const node = point.getByLabel("Points at node of action 2 of animation 1", {exact: true});
        assert.deepEqual(await optionList(node), [["", "no node"], ["0", "3 (0)"], ["1", "7 (1)"], ["2", "12 (2)"], ["3", "20 (3)"]]);
        const saved = waitForSave(page, (scene) => scene.animations[0].events[1].targets[1] === null);
        await node.selectOption("");
        assert.deepEqual((await saved).animations[0].events[1].targets, ["head", null], "no node is saved as null");

        const insert = eventOf(2, 1);
        assert.deepEqual(await optionList(insert.getByLabel("New place of action 1 of animation 2", {exact: true})),
                         [["0", "before 3 (0)"], ["1", "before 7 (1)"], ["2", "before 12 (2)"], ["3", "before 20 (3)"], ["4", "at the end (4)"]], "a new node may go after the last");
        assert.equal(await insert.getByLabel("Value of action 1 of animation 2", {exact: true}).inputValue(), "9");
        const remove = eventOf(3, 1);
        const removeNode = remove.getByLabel("Node of action 1 of animation 3", {exact: true});
        assert.deepEqual((await optionList(removeNode)).map(([value]) => value), ["0", "1", "2", "3", "4"], "the list has 5 nodes after the insert");
        const removeSaved = waitForSave(page, (scene) => scene.animations[2].events[0].targets[0] === 4);
        await removeNode.selectOption("4");
        assert.deepEqual((await removeSaved).animations[2].events[0].targets, [4]);

        await details.getByRole("button", {name: "Add action to animation 3", exact: true}).click();
        const addedSaved = waitForSave(page, (scene) => scene.animations[2].events[1]?.action === "highlight");
        await eventOf(3, 2).getByRole("combobox").first().selectOption("highlight");
        await addedSaved;
        assert.deepEqual(await buttonTexts(eventOf(3, 2)), ["3 (0)", "7 (1)", "9 (2)", "12 (3)"], "after the insert and the remove the list holds 4 nodes");
        await shot("linked-list");
        await expectNoSidewaysOverflow(page, "the linked list's nodes");
      });
    });
  }
});
