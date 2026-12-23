// The tools critic's round 8 fixes (hash table, heat map, hosts, isometric), each checked in a real browser at 1280 px and on a 375 px
// phone with touch: a key and its bucket are two boxes of their own kinds and a bucket stays in the table; the table after a resize can
// be left out; a heat map's rows, columns and numbers are one grid; its cells are chosen from the scene's own rows and columns; a hologram
// is one of the nine shows, raised by a host of the cast, with its label and its place in boxes; a host is never added twice; a step
// names an animation the scene has; two tiles never share a place; the links of an action are named by their tiles and numbered in order.
// Screenshots go to temp/scene-round8-keys/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round8_keys.e2e.test.mjs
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
import {expectNoSidewaysOverflow} from "./page_checks.mjs";
import {withFullExample} from "./full_example.mjs";
import {openMoreSettings} from "./open_settings.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round8-keys");
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const SEEN_LIMIT_MS = 15000;            // a part that is already on the page shows within this
const SAVE_LIMIT_MS = 30000;            // the page saves half a second after the last change
const PREVIEW_LIMIT_MS = 60000;         // the page asks d2v to build the scene's timeline half a second after the last change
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round8-"));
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
  await openMoreSettings(page);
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

const eventTargets = (scene) => scene.animations.map((animation) => animation.events.map((event) => event.targets));

describe("the round 8 tool fixes", () => {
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
      const optionList = (select) => select.locator("option").evaluateAll((list) => list.map((option) => [option.value, option.textContent]));
      const buttonTexts = (event) => targetButtons(event).evaluateAll((list) => list.map((button) => button.textContent));
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});
      // the picture now on the page is marked, so the next one made after a change is told from it
      const markPicture = () => page.evaluate(() => document.querySelector("iframe[title='Scene page']")?.setAttribute("data-old", "1"));
      // the tool's page has drawn the scene after the change, or has said it cannot: the frame's own state ("drawn" or "failed")
      const waitForNewPicture = async () => {
        await showPanel("View");
        await page.waitForFunction(() => {
          const frame = document.querySelector("iframe[title='Scene page']");
          const state = document.querySelector("[data-testid=frame]")?.dataset.pageState;
          return Boolean(frame) && !frame.hasAttribute("data-old") && ["drawn", "failed"].includes(state);
        }, undefined, {timeout: DRAWN_LIMIT_MS});
        const state = await page.locator("[data-testid=frame]").getAttribute("data-page-state");
        return state === "drawn" ? state : `${state}: ${await page.getByText(/This scene cannot be drawn|is needed|must be|is empty/).allInnerTexts()}`;
      };
      // Open a tool's scene and wait until its page has drawn it, then mark that picture.
      const openDrawn = async (folder) => {
        await openTool(folder);
        await showPanel("View");
        await page.waitForFunction(() => document.querySelector("[data-testid=frame]")?.dataset.pageState === "drawn", undefined, {timeout: DRAWN_LIMIT_MS});
        await markPicture();
        await showPart("Tool");
      };

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      // Each change of a scene makes the server check and draw it, one drawing at a time. A test that changes a scene many times leaves
      // drawings queued behind its last change; the next test's page would wait behind them. So a test ends when the page has no request open.
      afterEach(async () => page.waitForLoadState("networkidle", {timeout: 120000}));

      test("a hash table's key and bucket are boxes of their own kinds, a bucket stays in the table and a new key is a free word defect", async () => {
        // Defect: a key and its bucket were two untyped text boxes with swap arrows; a bucket typed became text ("1") and the scene stopped
        // drawing; "+ Add" gave two empty texts and the scene stopped; the bucket numbers of put, get and highlight were typed with no range.
        // Fix: the form reads `prefixItems`: a key (text or number) and a bucket (a whole number below the table's buckets, red outside),
        // a new entry is the free key "key" in bucket 0, `highlight` offers the table's buckets as buttons and `put` and `get` say the range.
        // (a table that grows names every key again in `resize.entries`, so the table here has no resize: a new key must be in both lists)
        const folder = await makeToolProject(page, `Hash ${size.name}`, "hash_table", (scene) => {
          delete scene.data.resize;
          scene.data.placed_by = "hand";      // each key's bucket is typed here; tool_rules.test.mjs reads the rules
          scene.animations[3].events = [];
          return scene;
        });
        await openDrawn(folder);
        const keyBox = (number) => details.getByLabel(`Keys already in the table ${number} Key`, {exact: true});
        const bucketBox = (number) => details.getByLabel(`Keys already in the table ${number} Bucket`, {exact: true});
        await keyBox(2).waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await keyBox(2).inputValue(), "dog");
        assert.equal(await bucketBox(2).getAttribute("type"), "number", "the bucket is a number box");
        let saved = waitForSave(page, (scene) => scene.data.entries[1][1] === 1);
        await bucketBox(2).fill("1");
        assert.deepEqual((await saved).data.entries[1], ["dog", 1], "a typed bucket is saved as a number");

        saved = waitForSave(page, (scene) => scene.data.entries.length === 3);
        const previewed = waitForPreview(page, (scene) => scene.data.entries.length === 3);
        await details.getByRole("button", {name: "Add Keys already in the table", exact: true}).click();
        assert.deepEqual((await saved).data.entries[2], ["key", 0], "a new entry is a key no other entry has, in the first bucket");
        assert.notEqual((await previewed).timeline, null, "d2v builds the scene with the new entry");
        assert.equal(await waitForNewPicture(), "drawn", "the table draws with the new entry");
        await showPart("Tool");

        await bucketBox(3).fill("9");
        assert.equal(await bucketBox(3).getAttribute("aria-invalid"), "true", "a bucket past the table's last is red");
        await details.getByText("0 to 3", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
        await bucketBox(3).fill("2");
        assert.equal(await bucketBox(3).getAttribute("aria-invalid"), null);

        const put = eventOf(1, 1);
        await put.getByText("The key, then its bucket number: from 0 to one less than the number of buckets", {exact: true}).waitFor({timeout: SEEN_LIMIT_MS});
        await details.getByRole("button", {name: "Add action to animation 1", exact: true}).click();
        saved = waitForSave(page, (scene) => scene.animations[0].events[1].action === "highlight");
        await eventOf(1, 2).getByRole("combobox").first().selectOption("highlight");
        await saved;
        assert.deepEqual(await buttonTexts(eventOf(1, 2)), ["0", "1", "2", "3"], "the table's buckets are the buttons");
        assert.equal(await typedBox(eventOf(1, 2)).count(), 0, "no typed box beside them");
        saved = waitForSave(page, (scene) => scene.animations[0].events[1].targets.join() === "2");
        await eventOf(1, 2).getByRole("button", {name: "2", exact: true}).click();
        assert.deepEqual((await saved).animations[0].events[1].targets, [2], "a bucket stays a number");
        await shot("hash-entries");
        await expectNoSidewaysOverflow(page, "the hash table's entries");
      });

      test("the table after resizing can be left out and the resize action goes with it defect", async () => {
        // Defect: "Table after resizing" was always on the screen and emptying its number said it "is needed", so no scene could go
        // without a resize; the `resize` action was offered whether a resize was set or not.
        // Fix: an object the content may leave out whose parts are required is set by a box ("Set Table after resizing"); the action
        // `resize` (`needs_data`) is offered only while the table holds it.
        const folder = await makeToolProject(page, `Resize ${size.name}`, "hash_table");
        await openTool(folder);
        const isSet = details.getByRole("checkbox", {name: "Set Table after resizing", exact: true});
        await isSet.waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await isSet.isChecked(), true, "the example holds a resize");
        assert.ok((await optionList(eventOf(1, 1).getByRole("combobox").first())).map(([value]) => value).includes("resize"));
        let saved = waitForSave(page, (scene) => scene.data.resize === undefined);
        await isSet.uncheck();
        const withoutResize = await saved;
        assert.equal("resize" in withoutResize.data, false, "the table is saved with no resize");
        assert.deepEqual(withoutResize.animations[3].events, [], "the resize action goes with the resize it plays");
        assert.equal((await optionList(eventOf(1, 1).getByRole("combobox").first())).map(([value]) => value).includes("resize"), false);
        assert.equal(await details.getByLabel("New number of buckets", {exact: true}).count(), 0, "no fields of a resize that is not set");
        saved = waitForSave(page, (scene) => scene.data.resize !== undefined);
        await isSet.check();
        assert.deepEqual((await saved).data.resize, findTool("hash_table").example.data.resize, "a resize starts as the example's");
        assert.ok((await optionList(eventOf(1, 1).getByRole("combobox").first())).map(([value]) => value).includes("resize"));
        await shot("hash-resize");
      });

      test("a heat map's rows, columns and numbers are one grid: a new row has its numbers and a moved or removed one takes them along defect", async () => {
        // Defect: the rows, the columns and the numbers were three lists; a new row stopped the scene ("values must be 3 rows of 2
        // numbers"), moving a row name left its numbers behind, and the boxes were called "Numbers row by row 1 2". "Show numbers in
        // cells" showed unchecked while the picture showed the numbers.
        // Fix: `values` is a grid of `rows` and `columns` (`grid_of`): a box for each cell under its row's name, a new row or column adds
        // empty cells, a moved or removed row or column moves or removes its numbers; the checkbox starts as the page draws (`default`).
        const folder = await makeToolProject(page, `Grid ${size.name}`, "heat_map");
        await openDrawn(folder);
        const showValues = details.getByRole("checkbox", {name: "Show numbers in cells", exact: true});
        await showValues.waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await showValues.isChecked(), true, "the numbers are shown, so the box is checked");
        const cell = (rowName, columnName) => details.getByLabel(`Numbers ${rowName}, ${columnName}`, {exact: true});
        assert.equal(await cell("North", "Jan").inputValue(), "2");
        assert.equal(await cell("South", "Jul").inputValue(), "27");
        await details.getByRole("group", {name: "North", exact: true}).waitFor({timeout: SEEN_LIMIT_MS});

        let saved = waitForSave(page, (scene) => scene.data.rows.length === 3);
        const previewed = waitForPreview(page, (scene) => scene.data.rows.length === 3);
        await details.getByRole("button", {name: "Add Names of the rows", exact: true}).click();
        const added = await saved;
        assert.deepEqual(added.data.rows, ["North", "South", "Row"]);
        assert.deepEqual(added.data.values, [[2, 18], [9, 27], [null, null]], "a new row with no numbers yet");
        assert.notEqual((await previewed).timeline, null, "d2v builds the grid with the new row");
        assert.equal(await waitForNewPicture(), "drawn");
        await showPart("Tool");

        saved = waitForSave(page, (scene) => scene.data.rows[0] === "South");
        await details.getByRole("button", {name: "Move Names of the rows 1 down", exact: true}).click();
        const moved = await saved;
        assert.deepEqual(moved.data.rows, ["South", "North", "Row"]);
        assert.deepEqual(moved.data.values, [[9, 27], [2, 18], [null, null]], "the numbers move with the row's name");

        saved = waitForSave(page, (scene) => scene.data.columns.length === 1);
        await details.getByRole("button", {name: "Remove Names of the columns 1", exact: true}).click();
        const narrowed = await saved;
        assert.deepEqual(narrowed.data.columns, ["Jul"]);
        assert.deepEqual(narrowed.data.values, [[27], [18], [null]], "the removed column's number goes from every row");

        saved = waitForSave(page, (scene) => scene.data.columns.length === 2);
        await details.getByRole("button", {name: "Add Names of the columns", exact: true}).click();
        assert.deepEqual((await saved).data.values, [[27, null], [18, null], [null, null]], "an empty cell in each row");
        saved = waitForSave(page, (scene) => scene.data.values[0][1] === 5);
        await cell("South", "Column").fill("5");
        assert.deepEqual((await saved).data.values, [[27, 5], [18, null], [null, null]]);
        await shot("heat-grid");
        await expectNoSidewaysOverflow(page, "the heat map's grid");
      });

      test("the cells of a heat map's frame are chosen from its rows and columns and a renamed row follows into them defect", async () => {
        // Defect: the cells to frame were typed ("South|Jul"); renaming the row South left a stale name that framed the whole Jul column
        // with no word said.
        // Fix: rows and columns are ids (`ids`), the buttons name them, a choice of a row and a column adds a cell (`target_cells`), a
        // renamed row or column follows into the cells and a cell naming a missing row or column is shown red as missing.
        const folder = await makeToolProject(page, `Cells ${size.name}`, "heat_map", (scene) => {
          scene.animations[1].events[0].targets = ["South|Jul", "Gone|Jul"];
          return scene;
        });
        await openTool(folder);
        const frame = eventOf(2, 1);
        await targetButtons(frame).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await buttonTexts(frame), ["North", "South", "Jan", "Jul", "South | Jul", "Gone|Jul (missing)"],
                         "rows and columns as buttons, the chosen cell by its two names, a cell of a row that is gone marked");
        assert.equal(await frame.getByRole("button", {name: "South | Jul", exact: true}).getAttribute("aria-pressed"), "true");
        assert.equal(await typedBox(frame).count(), 0, "no typed box");
        let saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.includes("North|Jan"));
        await frame.getByLabel("Row of the cell of action 1 of animation 2", {exact: true}).selectOption("North");
        await frame.getByLabel("Column of the cell of action 1 of animation 2", {exact: true}).selectOption("Jan");
        await frame.getByRole("button", {name: "Add the cell of action 1 of animation 2", exact: true}).click();
        assert.deepEqual((await saved).animations[1].events[0].targets, ["South|Jul", "Gone|Jul", "North|Jan"], "a cell is a row, a bar and a column");
        saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.includes("Mid|Jul"));
        await details.getByLabel("Names of the rows 2", {exact: true}).fill("Mid");
        const renamed = await saved;
        assert.deepEqual(renamed.data.rows, ["North", "Mid"]);
        assert.deepEqual(renamed.animations[1].events[0].targets, ["Mid|Jul", "Gone|Jul", "North|Jan"], "the renamed row follows into its cell");
        assert.deepEqual(await buttonTexts(eventOf(2, 1)), ["North", "Mid", "Jan", "Jul", "Mid | Jul", "North | Jan", "Gone|Jul (missing)"]);
        await shot("heat-cells");
        await expectNoSidewaysOverflow(page, "the heat map's cells");
      });

      test("a hologram is one of the nine shows, raised by a host of the cast, with its label and its place in boxes defect", async () => {
        // Defect: the hologram offered the host buttons "ada" and "milo" as its show (the scene stopped), the nine shows were only in the
        // help text, and the host that raises it, its label and its place could only be typed as JSON; a new hologram opened from no one.
        // Fix: `fixed_targets` lists the nine shows (one is chosen), `event_fields` gives each setting its box: "Raised by" is a choice of
        // the cast, "Label under it" a text, "Floats to" a choice, "How far into the animation" a number from 0 to 1; a new hologram starts
        // with a host of the cast.
        const folder = await makeToolProject(page, `Holo ${size.name}`, "hosts");
        await openTool(folder);
        const hologram = eventOf(2, 1);
        await targetButtons(hologram).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await buttonTexts(hologram), ["Rocket launch", "Booster comes back", "Refuel in orbit", "When to fly to Mars", "The trip to Mars", "Landing on Mars", "Earth", "Mars", "Rocket"],
                         "the nine shows, no host");
        assert.equal(await typedBox(hologram).count(), 0, "no typed box");
        let saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.join() === "trip");
        await hologram.getByRole("button", {name: "The trip to Mars", exact: true}).click();
        assert.deepEqual((await saved).animations[1].events[0].targets, ["trip"], "one show: the second choice replaces the first");

        const raisedBy = hologram.getByLabel("Raised by of action 1 of animation 2", {exact: true});
        assert.equal(await raisedBy.inputValue(), "ada");
        assert.deepEqual((await optionList(raisedBy)).map(([value]) => value), ["ada", "milo"], "the hosts of the cast");
        saved = waitForSave(page, (scene) => scene.animations[1].events[0].from === "milo");
        await raisedBy.selectOption("milo");
        assert.equal((await saved).animations[1].events[0].from, "milo");
        const label = hologram.getByLabel("Label under it of action 1 of animation 2", {exact: true});
        assert.equal(await label.inputValue(), "Starship");
        saved = waitForSave(page, (scene) => !("text" in scene.animations[1].events[0]));
        await label.fill("");
        assert.equal("text" in (await saved).animations[1].events[0], false, "an emptied label is left out");

        const move = eventOf(3, 1);
        const floatsTo = move.getByLabel("Floats to of action 1 of animation 3", {exact: true});
        assert.deepEqual(await optionList(floatsTo), [["ada", "Ada"], ["milo", "Milo"], ["middle", "Between the two hosts"]]);
        assert.equal(await floatsTo.inputValue(), "middle");
        const off = eventOf(3, 2).getByLabel("How far into the animation of action 2 of animation 3", {exact: true});
        assert.equal(await off.inputValue(), "0.8");
        await off.fill("2");
        assert.equal(await off.getAttribute("aria-invalid"), "true", "a share of the animation past 1 is red");
        await off.fill("0.5");

        await details.getByRole("button", {name: "Add action to animation 1", exact: true}).click();
        const previewed = waitForPreview(page, (scene) => scene.animations[0].events.length === 2 && scene.animations[0].events[1].action === "hologram");
        saved = waitForSave(page, (scene) => scene.animations[0].events[1].action === "hologram");
        await eventOf(1, 2).getByRole("combobox").first().selectOption("hologram");
        assert.deepEqual((await saved).animations[0].events[1], {action: "hologram", targets: ["rocket_launch"], from: "ada"},
                         "a new hologram starts with the first of the nine shows and a host of the cast");
        assert.equal((await previewed).findings?.some((finding) => finding.code === "EVENT_TARGET_UNKNOWN") ?? false, false, "d2v finds no host missing");
        await shot("hosts-hologram");
        await expectNoSidewaysOverflow(page, "the hosts' hologram");
      });

      test("a host is never added twice and a step names an animation the scene has defect", async () => {
        // Defect: with milo removed, "+ Add" on the hosts gave ada twice and the scene stopped ("has non-unique elements"); a step could
        // name animation 9 in a scene of 3 animations and then never happened, with no word said.
        // Fix: a list that may not repeat (`uniqueItems`) starts a new value with one it does not hold; a number that names an animation
        // (`animation_number`) is red past the scene's last animation and says "1 to 3".
        const folder = await makeToolProject(page, `Cast ${size.name}`, "hosts");
        await openDrawn(folder);
        await details.getByRole("button", {name: "Remove Hosts in the studio 2", exact: true}).click();
        let saved = waitForSave(page, (scene) => scene.data.cast.join() === "ada,milo");
        await details.getByRole("button", {name: "Add Hosts in the studio", exact: true}).click();
        assert.deepEqual((await saved).data.cast, ["ada", "milo"], "the new host is the one the list does not hold");
        // the studio holds up to three of the seven hosts: with two, one more can still be added
        assert.equal(await details.getByRole("button", {name: "Add Hosts in the studio", exact: true}).count(), 1, "a third host can come");

        const animationBox = details.getByLabel("Animation it happens in", {exact: true}).first();
        await animationBox.fill("9");
        assert.equal(await animationBox.getAttribute("aria-invalid"), "true", "animation 9 of 3 is red");
        await details.getByText("1 to 3", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
        await animationBox.fill("2");
        assert.equal(await animationBox.getAttribute("aria-invalid"), null);
        await shot("hosts-animation");
      });

      test("two tiles never share a place, a new tile is a new name and the links are named by their tiles and numbered defect", async () => {
        // Defect: two tiles on one column and row hid each other and the link vanished; "+ Add" gave a laptop called "Web server", so
        // two buttons carried one name; the link buttons read "laptop->server"; two chosen links looked the same, in any order.
        // Fix: a new tile takes a free place and a name for its kind ("Laptop"); a place taken shows "Same place as ..." in red; a link
        // button reads "Your laptop → Web server"; an action played in order numbers its chosen buttons.
        const folder = await makeToolProject(page, `Tiles ${size.name}`, "isometric", (scene) => {
          scene.data.tiles[0].column = 0;
          scene.data.tiles[0].row = 0;
          scene.data.tiles[1].column = 1;
          scene.data.tiles[1].row = 0;
          scene.data.links.push({from: "server", to: "laptop"});
          scene.animations[1].events[0].targets = ["server->laptop"];
          return scene;
        });
        await openDrawn(folder);
        const saved = waitForSave(page, (scene) => scene.data.tiles.length === 3);
        await details.getByRole("button", {name: "Add Tiles with devices", exact: true}).click();
        const added = (await saved).data.tiles[2];
        assert.deepEqual(added, {id: "tile", label: "Laptop", object: "laptop", column: 2, row: 0}, "a new name for its kind, the first free place");
        assert.equal(await details.getByText(/^Same place as/).count(), 0, "no tile shares a place");

        const columnOfFirst = details.getByLabel("Column on the grid", {exact: true}).first();
        let placed = waitForSave(page, (scene) => scene.data.tiles[0].column === 1);
        await columnOfFirst.fill("1");
        await placed;
        await details.getByText("Same place as Your laptop: change Column on the grid or Row on the grid", {exact: true}).waitFor({timeout: SEEN_LIMIT_MS});
        placed = waitForSave(page, (scene) => scene.data.tiles[0].column === 0);
        await columnOfFirst.fill("0");
        await placed;
        await details.getByText(/^Same place as/).waitFor({state: "detached", timeout: SEEN_LIMIT_MS});

        const send = eventOf(2, 1);
        await targetButtons(send).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await buttonTexts(send), ["Your laptop → Web server", "1 Web server → Your laptop", "Web server → Laptop"],
                         "links by their tiles, the chosen one numbered, the added device joined to the one before it");
        assert.deepEqual(await targetButtons(send).evaluateAll((list) => list.map((button) => button.title)), ["laptop->server", "server->laptop", "server->tile"], "the ids in the tooltips");
        const both = waitForSave(page, (scene) => scene.animations[1].events[0].targets.join() === "server->laptop,laptop->server");
        await send.getByRole("button", {name: "Your laptop → Web server", exact: true}).click();
        assert.deepEqual((await both).animations[1].events[0].targets, ["server->laptop", "laptop->server"]);
        assert.deepEqual(await buttonTexts(send), ["2 Your laptop → Web server", "1 Web server → Your laptop", "Web server → Laptop"], "the order the links play in");

        const show = eventOf(1, 1);
        assert.deepEqual(await show.getByRole("group", {name: "Targets"}).getByRole("group").evaluateAll((list) => list.map((group) => group.getAttribute("aria-label"))),
                         ["Tiles", "Links"], "tile and link buttons under their titles");
        await shot("isometric-links");
        await expectNoSidewaysOverflow(page, "the isometric's tiles and links");
      });
    });
  }
});
