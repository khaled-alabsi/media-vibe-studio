// The tools critic's round 5 fixes (clock, conveyor, cycle, data structure), each checked in a real browser at 1280 px and on a
// 375 px phone with touch: a new item of a list of plain values is a value, a data structure's cell actions are buttons for the
// cells, a typed action offers no buttons and no "(missing)", a clock's start takes its kind's value and says so, an array,
// a stack and a queue each offer their own actions in plain words, a stack's cells stop at 10, a number or a word is one box,
// and a new station or stage starts from the example. Screenshots go to temp/time-and-cell-tools/.
// Run: node --test --test-timeout=900000 studio/tests/time_and_cell_tools.e2e.test.mjs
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
import {withFullExample} from "./full_example.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "time-and-cell-tools");
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const SEEN_LIMIT_MS = 15000;            // a part that is already on the page shows within this
const SAVE_LIMIT_MS = 30000;            // the page saves half a second after the last change
const PREVIEW_LIMIT_MS = 60000;         // the page asks d2v to build the scene's timeline half a second after the last change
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-timecell-"));
  return new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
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

// Give me the wait for d2v's answer to the page's request for the timeline of a scene that satisfies `isWanted`; it gives
// the answer's JSON. Start it before the change and await it after.
function waitForPreview(page, isWanted) {
  return page.waitForResponse((answer) => {
    if (answer.request().method() !== "POST" || !new URL(answer.url()).pathname.endsWith("/api/preview")) {
      return false;
    }
    return isWanted(JSON.parse(answer.request().postData() || "{}").scene);
  }, {timeout: PREVIEW_LIMIT_MS}).then((answer) => answer.json());
}

// Make a project of one scene drawn with `toolName`, filled with the tool's own example, changed by `edit`.
function makeToolProject(page, name, toolName, edit = () => {}) {
  return makeProject(page, name, (project) => {
    const scene = model.buildSceneFromTemplate(withFullExample(findTool(toolName)), "scene-1", name);
    project.scenes = [edit(scene) || scene];
  });
}

// Give me a data structure scene whose content is `change` applied to the example's, with the actions the new kind keeps.
function changeStructure(scene, change) {
  return model.changeSceneContent(findTool("data_structure"), scene, {...scene.data, ...change});
}

// Is a colour red, not the quiet grey of a hint?
async function expectRed(locator, what) {
  const [red, green, blue] = await locator.evaluate((element) => getComputedStyle(element).color.match(/\d+/g).map(Number));
  assert.ok(red > green + 40 && red > blue + 40, `${what} is red: rgb(${red}, ${green}, ${blue})`);
}

describe("the round 5 tool fixes", () => {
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
      const typedBox = (event) => event.getByRole("textbox", {name: "Targets, typed", exact: true});
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      test("a new item of a list of plain values is a value, not an empty object defect", async () => {
        // Defect: "+ Add" under "Values in the cells" (and an atom's shells) added `{}`; the live view dimmed and said
        // "values/6: {} is not of type 'string', 'number'".
        // Fix: an item that is a text or a number stays a text or a number; only an item with parts is filled from the example.
        const structure = await makeToolProject(page, `Cells ${size.name}`, "data_structure");
        await openTool(structure);
        let saved = waitForSave(page, (scene) => scene.data.values.length === 7);
        let previewed = waitForPreview(page, (scene) => scene.data.values.length === 7);
        await details.getByRole("button", {name: "Add Values in the cells", exact: true}).click();
        const values = (await saved).data.values;
        assert.deepEqual(values.slice(0, 6), [2, 5, 8, 12, 16, 23]);
        assert.ok(["string", "number"].includes(typeof values[6]), `the new cell is a text or a number, not ${JSON.stringify(values[6])}`);
        assert.notEqual((await previewed).timeline, null, "d2v builds the scene with the new cell");
        await showPanel("View");
        assert.equal(await page.getByRole("alert").count(), 0, "the picture is not dimmed");
        const atom = await makeToolProject(page, `Shells ${size.name}`, "atom");
        await openTool(atom);
        saved = waitForSave(page, (scene) => scene.data.shells.length === 4);
        previewed = waitForPreview(page, (scene) => scene.data.shells.length === 4);
        await details.getByRole("button", {name: "Add Electrons on each shell", exact: true}).click();
        const shells = (await saved).data.shells;
        assert.equal(typeof shells[3], "number", `a new shell is a number, not ${JSON.stringify(shells[3])}`);
        assert.notEqual((await previewed).timeline, null);
      });

      test("a data structure's cell actions offer one button for each cell, and its typed actions offer no counter button and no (missing) defect", async () => {
        // Defect: highlight, done and cross_out offered one button, the counter "looks", and no way to name a cell; the example's
        // own cells showed as red "0 (missing)"; compare, point and count showed "looks" and red "mid (missing)".
        // Fix: a button for each cell of an array; the typed actions keep only their typed box with the contract's words.
        const folder = await makeToolProject(page, `Actions ${size.name}`, "data_structure");
        await openTool(folder);
        const crossOut = eventOf(3, 1);
        await targetButtons(crossOut).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await targetButtons(crossOut).allInnerTexts(), ["2 (0)", "5 (1)", "8 (2)", "12 (3)", "16 (4)", "23 (5)"],
                         "one button for each cell, by the value in it and its place, no counter");
        assert.equal(await crossOut.getByRole("button", {name: "5 (1)", exact: true}).getAttribute("aria-pressed"), "true");
        assert.equal(await crossOut.getByRole("button", {name: "16 (4)", exact: true}).getAttribute("aria-pressed"), "false");
        assert.equal(await details.getByText("(missing)").count(), 0, "no target of the example is missing");
        for (const [animation, number, typed] of [[1, 2, "mid, 2"], [2, 1, "2"], [2, 2, "looks, 1"], [3, 2, "mid, 4"]]) {
          const event = eventOf(animation, number);
          assert.equal(await targetButtons(event).count(), 0, `animation ${animation} action ${number}: no button`);
          // round 14: each place of such an action has a box of its own kind, so no typed line is left
          assert.equal(await typedBox(event).count(), 0, `animation ${animation} action ${number}: no typed line (the example typed "${typed}")`);
        }
        const saved = waitForSave(page, (scene) => scene.animations[2].events[0].targets.includes(4));
        await crossOut.getByRole("button", {name: "16 (4)", exact: true}).click();
        assert.deepEqual((await saved).animations[2].events[0].targets, [0, 1, 2, 4]);
        await details.getByRole("button", {name: "Add action to animation 4", exact: true}).click();
        const added = eventOf(4, 3);
        await added.getByRole("combobox").selectOption("highlight");
        assert.deepEqual(await targetButtons(added).allInnerTexts(), ["2 (0)", "5 (1)", "8 (2)", "12 (3)", "16 (4)", "23 (5)"]);
        assert.equal(await targetButtons(added).evaluateAll((list) => list.filter((button) => button.getAttribute("aria-pressed") === "true").length), 1, "a new action names a cell from the start");
        assert.equal(await added.getByText("Choose at least one.").count(), 0);
        await shot("cell-buttons");
        await expectNoSidewaysOverflow(page, "the data structure's actions");
      });

      test("a stack has a button for each cell it holds at that moment, never the counter defect", async () => {
        // Defect: the same counter button, and "Choose at least one." with no box to answer it, stood under every action of a stack.
        // Fix: a stack's cells are counted through each push and pop, so its cell actions have one button for each.
        const folder = await makeToolProject(page, `Stack ${size.name}`, "data_structure", (scene) => {
          const stack = changeStructure(scene, {kind: "stack", values: [1, 2, 3]});
          stack.animations[3].events.push({action: "highlight", targets: []});
          return stack;
        });
        await openTool(folder);
        const crossOut = eventOf(3, 1);
        await targetButtons(crossOut).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await targetButtons(crossOut).allInnerTexts(), ["1 (0)", "2 (1)", "3 (2)"]);
        assert.equal(await typedBox(crossOut).count(), 0, "no typed line");
        assert.equal(await crossOut.getByText("(missing)").count(), 0);
        const empty = eventOf(4, 3);
        await empty.getByText("Choose at least one.").waitFor({timeout: SEEN_LIMIT_MS});
        const saved = waitForSave(page, (scene) => scene.animations[3].events[2].targets.length === 1);
        await empty.getByRole("button", {name: "2 (1)", exact: true}).click();
        assert.deepEqual((await saved).animations[3].events[2].targets, [1]);
      });

      test("a cycle's advance and spin take typed numbers with no stage buttons, and start takes one stage defect", async () => {
        // Defect: advance showed the stage buttons plan, do, check, act and a red "3 (missing)"; pressing "plan" turned the
        // targets into `3, plan`; start let two stages be chosen.
        // Fix: advance and spin keep their typed box, start's choice replaces the one before.
        const folder = await makeToolProject(page, `Cycle ${size.name}`, "cycle");
        await openTool(folder);
        const advance = eventOf(3, 1);
        await advance.getByText(/^Stages to move/).first().waitFor({timeout: SEEN_LIMIT_MS});   // round 14: a number box of its own, no typed line
        assert.equal(await targetButtons(advance).count(), 0, "no stage button under a count");
        assert.equal(await typedBox(advance).count(), 0, "no typed line");
        assert.equal(await details.getByText("(missing)").count(), 0);
        await advance.getByRole("combobox").selectOption("spin");
        assert.equal(await targetButtons(advance).count(), 0, "nor under laps");
        const start = eventOf(2, 1);
        // round 14: the stage is one choice box of its own (a stage's words), so it can only hold one stage
        const stage = start.getByLabel(/^Stage of/);
        assert.deepEqual(await stage.locator("option").allInnerTexts(), ["Plan", "Do", "Check", "Act"]);
        assert.equal(await stage.inputValue(), "plan");
        const saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets[0] === "check");
        await stage.selectOption("check");
        assert.deepEqual((await saved).animations[1].events[0].targets, ["check"], "one stage, and it replaces the one before");
        await shot("cycle-targets");
      });

      test("a clock's start takes the kind of value its kind needs, shows what that is, and turns red with it defect", async () => {
        // Defect: changing "Kind of clock" from countdown to clock left the start at 30; the clock drew NaN:NaN and neither the
        // form nor the live view said what a clock needs.
        // Fix: the contract ties the start to the kind (a time such as 09:00 for a clock, seconds for the others); the box takes
        // that kind, turns red with its hint, and the live view says it in the form's words.
        const folder = await makeToolProject(page, `Clock ${size.name}`, "clock");
        await openTool(folder);
        const start = () => details.getByLabel("Time it starts at", {exact: true});
        assert.equal(await start().getAttribute("type"), "number", "a countdown starts at seconds");
        await details.getByText("Seconds to count down from, such as 30", {exact: true}).waitFor({timeout: SEEN_LIMIT_MS});
        assert.notEqual(await start().getAttribute("aria-invalid"), "true");
        let saved = waitForSave(page, (scene) => scene.data.mode === "clock");
        let previewed = waitForPreview(page, (scene) => scene.data.mode === "clock");
        await details.getByLabel("Kind of clock", {exact: true}).selectOption("clock");
        assert.equal((await saved).data.start, "09:00", "the clock starts at a time of day");
        assert.notEqual((await previewed).timeline, null, "the picture stays");
        assert.notEqual(await start().getAttribute("type"), "number", "a clock starts at a time written as text");
        assert.notEqual(await start().getAttribute("aria-invalid"), "true");
        previewed = waitForPreview(page, (scene) => scene.data.start === "30");
        await start().fill("30");
        const hint = details.getByText("A time of day such as 09:00", {exact: true});
        await expectRed(hint, "the hint of a start that is no time");
        assert.equal(await details.getByLabel("Time it starts at kind", {exact: true}).count(), 0, "no choice of the kind of value above the box");
        assert.equal((await previewed).timeline, null, "d2v refuses a clock that starts at 30");
        await showPanel("View");
        const note = page.getByRole("alert");
        await note.waitFor({timeout: PREVIEW_LIMIT_MS});
        assert.equal(await note.innerText(), "Cannot show this scene yet: Time it starts at is not allowed: A time of day such as 09:00");
        await shot("clock-start");
        await showPart("Tool");
        saved = waitForSave(page, (scene) => scene.data.start === "09:00");
        previewed = waitForPreview(page, (scene) => scene.data.start === "09:00");
        await start().fill("09:00");
        assert.equal((await saved).data.start, "09:00");
        assert.notEqual(await start().getAttribute("aria-invalid"), "true", "a time is right");
        assert.notEqual((await previewed).timeline, null);
        saved = waitForSave(page, (scene) => scene.data.mode === "stopwatch");
        await details.getByLabel("Kind of clock", {exact: true}).selectOption("stopwatch");
        assert.equal((await saved).data.start, 0, "a stopwatch starts at no seconds");
        assert.equal(await start().getAttribute("type"), "number");
        assert.notEqual(await start().getAttribute("aria-invalid"), "true");
        saved = waitForSave(page, (scene) => scene.data.start === 5);
        await start().fill("5");
        assert.equal((await saved).data.start, 5, "a number of seconds is saved as a number");
        await expectNoSidewaysOverflow(page, "the clock's form");
      });

      test("a stack's cells stop at 10: the list says so, offers no more, and the live view words the fault in the form's labels defect", async () => {
        // Defect: with kind stack the cells list said "11 of at most 20", kept "+ Add", and the live view said the checker's
        // own sentence "values: 11 items, at most 10 allowed".
        // Fix: the list's limit, its legend and the message read the schema the stack's own pair of rules makes.
        const tooMany = await makeToolProject(page, `Eleven ${size.name}`, "data_structure",
                                              (scene) => changeStructure(scene, {kind: "stack", values: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]}));
        await openTool(tooMany);
        const legend = details.locator("legend", {hasText: "Values in the cells"});
        await legend.waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await legend.innerText(), /11 of at most 10/);
        assert.equal(await details.getByRole("button", {name: "Add Values in the cells", exact: true}).count(), 0, "no more cells offered");
        await showPanel("View");
        const note = page.getByRole("alert");
        await note.waitFor({timeout: PREVIEW_LIMIT_MS});
        assert.equal(await note.innerText(), "Cannot show this scene yet: Values in the cells holds at most 10 items");
        await shot("stack-eleven");
        const nine = await makeToolProject(page, `Nine ${size.name}`, "data_structure",
                                           (scene) => changeStructure(scene, {kind: "stack", values: [1, 2, 3, 4, 5, 6, 7, 8, 9]}));
        await openTool(nine);
        const saved = waitForSave(page, (scene) => scene.data.values.length === 10);
        await details.getByRole("button", {name: "Add Values in the cells", exact: true}).click();
        await saved;
        assert.match(await details.locator("legend", {hasText: "Values in the cells"}).innerText(), /10 of at most 10/);
        assert.equal(await details.getByRole("button", {name: "Add Values in the cells", exact: true}).count(), 0, "the button goes at 10");
        const array = await makeToolProject(page, `Array ${size.name}`, "data_structure");
        await openTool(array);
        assert.match(await details.locator("legend", {hasText: "Values in the cells"}).innerText(), /6 of at most 20/);
      });

      test("a stack offers a stack's actions in plain words and a change of kind drops the old kind's actions defect", async () => {
        // Defect: a stack or a queue offered all 13 actions (compare, swap, enqueue, cross_out ...) and kept the array's compare
        // and point events, drawing an arrow over a stack cell.
        // Fix: each action names the kinds it is for, the select lists the kind's own actions with their names in words
        // ("cross out"), and a change of kind takes the others' events out.
        const folder = await makeToolProject(page, `Kinds ${size.name}`, "data_structure");
        await openTool(folder);
        const optionTexts = (event) => event.getByRole("combobox").locator("option").allInnerTexts();
        assert.deepEqual(await optionTexts(eventOf(3, 1)),
                         ["Show", "Light up", "Turn green for good", "Cross out", "Compare two cells", "Swap two cells", "Change a value", "Move an arrow", "Change the counter"],
                         "an array's own, in words");
        const saved = waitForSave(page, (scene) => scene.data.kind === "stack");
        await details.getByLabel("Array, stack or queue", {exact: true}).selectOption("stack");
        const scene = await saved;
        assert.deepEqual(scene.animations.flatMap((animation) => animation.events.map((event) => event.action)), ["show", "count", "cross_out", "count", "done"],
                         "compare and point are gone");
        assert.deepEqual(await optionTexts(eventOf(3, 1)), ["Show", "Light up", "Turn green for good", "Cross out", "Change the counter", "Put on top (push)", "Take off the top (pop)"]);
        assert.equal(await eventOf(3, 1).getByRole("combobox").inputValue(), "cross_out", "the value stays the contract's name");
        await shot("stack-actions");
      });

      test("a number or a word is one box: no choice of the kind above it, 2.5 stays a number, and what is typed stays as typed defect", async () => {
        // Defect: every cell, a counter's start and a clock's start showed "is a name / a number" above their box (6 cells made a form
        // 780 px long), and a time "09:00" was called a name.
        // Fix: one box that keeps a typed number a number, a decimal too, and any other text as it is.
        const folder = await makeToolProject(page, `Boxes ${size.name}`, "data_structure");
        await openTool(folder);
        const cell = details.getByLabel("Values in the cells 1", {exact: true});
        await cell.waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await details.getByLabel("Values in the cells 1 kind", {exact: true}).count(), 0, "no choice above a cell");
        assert.equal(await details.getByLabel("Value to start with kind", {exact: true}).count(), 0, "nor above a counter's start");
        assert.equal(await details.getByLabel("Value to start with", {exact: true}).inputValue(), "0");
        let saved = waitForSave(page, (scene) => scene.data.values[0] === 2.5);
        await cell.fill("2.5");
        assert.equal((await saved).data.values[0], 2.5, "a decimal is a number");
        saved = waitForSave(page, (scene) => scene.data.values[0] === "x");
        await cell.fill("x");
        assert.equal((await saved).data.values[0], "x", "a word stays a word");
        saved = waitForSave(page, (scene) => scene.data.values[0] === 2);
        await cell.fill("2.0");
        assert.equal((await saved).data.values[0], 2);
        assert.equal(await cell.inputValue(), "2.0", "what is typed stays as typed while it means the same number");
        saved = waitForSave(page, (scene) => scene.data.counters[0].value === 12);
        await details.getByLabel("Value to start with", {exact: true}).fill("12");
        assert.equal((await saved).data.counters[0].value, 12);
        await shot("one-box");
        await expectNoSidewaysOverflow(page, "the cells' form");
      });

      test("a new station or stage starts from the example's name and time, and an emptied name turns red defect", async () => {
        // Defect: "+ Add" under the stations and the stages added an item with no name (an empty box in the line and in the ring)
        // and a station with the least time the box takes, 0.1 s; nothing turned red.
        // Fix: a name is needed (minLength 1) and a new item starts from the example's name and time.
        const conveyor = await makeToolProject(page, `Line ${size.name}`, "conveyor");
        await openTool(conveyor);
        let saved = waitForSave(page, (scene) => scene.data.stations.length === 3);
        await details.getByRole("button", {name: "Add Stations of the line", exact: true}).click();
        assert.deepEqual((await saved).data.stations[2], {id: "station", label: "Test 2", seconds: 1.8});     // no two stations show one name
        const station = details.getByLabel("Name of the station", {exact: true}).nth(2);
        assert.notEqual(await station.getAttribute("aria-invalid"), "true");
        await station.fill("");
        assert.equal(await station.getAttribute("aria-invalid"), "true", "an emptied name is red");
        await shot("station-empty");
        const cycle = await makeToolProject(page, `Ring ${size.name}`, "cycle");
        await openTool(cycle);
        saved = waitForSave(page, (scene) => scene.data.stages.length === 5);
        await details.getByRole("button", {name: "Add Stages of the cycle", exact: true}).click();
        assert.deepEqual((await saved).data.stages[4], {id: "stage", name: "Act 2"});     // no two stages show one name
        const stage = details.getByLabel("Name of the stage", {exact: true}).nth(4);
        await stage.fill("");
        assert.equal(await stage.getAttribute("aria-invalid"), "true");
      });
    });
  }
});
