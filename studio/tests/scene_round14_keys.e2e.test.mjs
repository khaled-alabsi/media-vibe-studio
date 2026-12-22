// Round 14's fixes of what the earlier rounds left half done, each checked in a real browser at 1280 px and on a 375 px phone with touch: a new period,
// funnel level and gauge bar go on from the ones before, a key added to a hash table that grows is copied into the grown table, a quiz's right answer
// is chosen by the answers' words, a new pendulum, a 3D walk and a tree walk start where they belong, the typed tools' actions have boxes of their own
// kind, the face choices read as people with a picture, the details' sections are folded or open as the user left them for each scene, the tools and
// their actions say what they do in everyday words, and a chalk mark can name the animation that wipes it. Screenshots go to temp/scene-round14-keys/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round14_keys.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, or MVS_PAGE_DIR=<folder of another build> to serve that build (to see a test
// fail on the older page: temp/round14-old-page/).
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

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round14-keys");
const READY_LIMIT_MS = 180000;
const SEEN_LIMIT_MS = 15000;
const SAVE_LIMIT_MS = 30000;
const DRAWN_LIMIT_MS = 30000;
const REDRAW_LIMIT_MS = 8000;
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round14-"));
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
  if (!process.env.MVS_KEEP_BUILT_PAGE && !process.env.MVS_PAGE_DIR) {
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

// Make a project of `kind` ("long" or "short") through the API and give me its folder; `edit` changes the project before it is saved.
async function makeProject(page, name, kind, edit) {
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name, kind}})).json();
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
function makeToolProject(page, name, toolName, {edit = () => {}} = {}) {
  return makeProject(page, name, "long", (project) => {
    const scene = model.buildSceneFromTemplate(findTool(toolName), "scene-1", name, project.resolution);
    project.scenes = [edit(scene) || scene];
  });
}

describe("the round 14 fixes", () => {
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
      const buttonTexts = (event) => targetButtons(event).evaluateAll((list) => list.map((button) => button.textContent));
      const optionTexts = (select) => select.locator("option").evaluateAll((list) => list.map((option) => option.textContent));
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});
      const pageState = () => page.locator("[data-testid=frame]").getAttribute("data-page-state");
      const markPicture = () => page.evaluate(() => document.querySelector("iframe[title='Scene page']")?.setAttribute("data-old", "1"));
      // The newest picture of the scene is drawn or failed, seen from any panel (the page keeps the frame while its panel is hidden).
      const waitForNewPictureAnywhere = () => page.waitForFunction(() => {
        const frame = document.querySelector("iframe[title='Scene page']");
        const state = document.querySelector("[data-testid=frame]")?.dataset.pageState;
        return Boolean(frame) && !frame.hasAttribute("data-old") && ["drawn", "failed"].includes(state);
      }, undefined, {timeout: DRAWN_LIMIT_MS});
      const waitForNewPicture = async () => {
        await showPanel("View");
        await waitForNewPictureAnywhere();
        return pageState();
      };
      const openDrawn = async (folder) => {
        await openTool(folder);
        await showPanel("View");
        await page.waitForFunction(() => document.querySelector("[data-testid=frame]")?.dataset.pageState === "drawn", undefined, {timeout: DRAWN_LIMIT_MS});
        await markPicture();
        await showPart("Tool");
      };
      const changeAndDraw = async (isDone, change) => {
        const saved = waitForSave(page, isDone);
        await change();
        const scene = await saved;
        const state = await waitForNewPicture();
        await showPart("Tool");
        await markPicture();
        return {scene, state};
      };
      const changeAndSave = async (isDone, change) => {
        const saved = waitForSave(page, isDone);
        await change();
        return saved;
      };

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      // A test ends when the page has no request open, so the next test's page does not wait behind queued drawings.
      afterEach(async () => page.waitForLoadState("networkidle", {timeout: 120000}));


      test("a new period, funnel level and gauge bar go on from the ones before them defect", async () => {
        // Defect: a new period of racing bars had no name, a new funnel level was as wide as the one above it, and a new gauge bar had no name, so
        // the page marked each red until the writer filled it in.
        // Fix: the period is named after the last ("2040" after 2000 and 2020), the level's number follows the narrowing (1000, 300, 90 go on to 27)
        // and the bar is "Bar 1".
        const periods = await makeToolProject(page, `Periods ${size.name}`, "racing_bars");
        await openTool(periods);
        const addedPeriod = await changeAndSave((scene) => scene.data.periods.length === 3, () => details.getByRole("button", {name: "Add Periods of time", exact: true}).click());
        assert.equal(addedPeriod.data.periods[2].label, 2040, "the new period goes on from 2000 and 2020");
        const funnel = await makeToolProject(page, `Levels ${size.name}`, "funnel");
        await openTool(funnel);
        const addedLevel = await changeAndSave((scene) => scene.data.levels.length === 4, () => details.getByRole("button", {name: "Add Levels from top to bottom", exact: true}).click());
        assert.equal(addedLevel.data.levels[3].value, 27, "the new level narrows as the three before it do");
        const gauge = await makeToolProject(page, `Bars ${size.name}`, "gauge", {edit: (scene) => {
          scene.data = {kind: "bars", min: 0, max: 100, unit: "%", caption: "Load", bars: [{id: "cpu", label: "CPU"}]};
        }});
        await openTool(gauge);
        const addedBar = await changeAndSave((scene) => scene.data.bars.length === 2, () => details.getByRole("button", {name: "Add Bars that fill up", exact: true}).click());
        assert.equal(addedBar.data.bars[1].label, "Bar 1", "the new bar has a name");
        await shot("new-items");
        await expectNoSidewaysOverflow(page, "the new items' forms");
      });

      test("a key added to a hash table that grows is copied into the grown table defect", async () => {
        // Defect: a key added to the table was missing from the table it grows to, and the page said the grown table lacked it.
        // Fix: the key is added to the grown table too, and a key removed from the table leaves it.
        const folder = await makeToolProject(page, `Growing table ${size.name}`, "hash_table");
        await openTool(folder);
        const before = findTool("hash_table").example.data;
        const added = await changeAndSave((scene) => scene.data.entries.length === before.entries.length + 1,
                                          () => details.getByRole("button", {name: "Add Keys already in the table", exact: true}).click());
        assert.equal(added.data.resize.entries.length, before.resize.entries.length + 1, "the grown table holds the new key");
        const [newKey] = added.data.entries.at(-1);
        assert.deepEqual(added.data.resize.entries.find(([key]) => key === newKey), [newKey, newKey.length % 8], "in the bucket the rule gives it");
        const removed = await changeAndSave((scene) => scene.data.entries.length === before.entries.length,
                                            () => details.getByRole("button", {name: `Remove Keys already in the table ${before.entries.length + 1}`}).click());
        assert.equal(removed.data.resize.entries.length, before.resize.entries.length, "a key taken out leaves the grown table");
        await expectNoSidewaysOverflow(page, "the hash table's form");
      });

      test("a quiz's right answer is chosen by the answers' own words defect", async () => {
        // Defect: the right answer was a number counted from 0, so a writer counted the answers, and a removed answer left the number pointing at another.
        // Fix: a choice of the answers' words, and the choice follows its answer when an answer before it is removed.
        const folder = await makeToolProject(page, `Quiz ${size.name}`, "text_card", {edit: (scene) => {
          scene.data = {kind: "quiz", question: "Capital of Italy?", choices: ["Paris", "Rome", "Berlin"], answer: 1};
        }});
        await openTool(folder);
        const answer = details.getByLabel("Right answer", {exact: true});
        assert.deepEqual(await answer.locator("option").evaluateAll((list) => list.map((option) => option.textContent)), ["Paris", "Rome", "Berlin"]);
        assert.equal(await answer.inputValue(), "1", "the right one is chosen");
        const chosen = await changeAndSave((scene) => scene.data.answer === 2, () => answer.selectOption({label: "Berlin"}));
        assert.equal(chosen.data.answer, 2, "choosing Berlin saves its place");
        const removed = await changeAndSave((scene) => scene.data.choices.length === 2,
                                            () => details.getByRole("button", {name: "Remove Answers to pick from 1"}).click());
        assert.deepEqual([removed.data.choices, removed.data.answer], [["Rome", "Berlin"], 1], "the right answer is still Berlin after Paris goes");
        await shot("quiz-answer");
      });

      test("a new pendulum hangs a step from the other defect", async () => {
        // Defect: a new pendulum hung from the same point as the last one.
        // Fix: the pendulums' places are their pivots, so a new one takes a free place.
        const physics = await makeToolProject(page, `Pendulums ${size.name}`, "physics");
        await openTool(physics);
        const swing = findTool("physics").example.data.pendulums[0];
        const hung = await changeAndSave((scene) => scene.data.pendulums.length === 2, () => details.getByRole("button", {name: "Add Swinging pendulums", exact: true}).click());
        const [across, down] = hung.data.pendulums[1].pivot.map((value, index) => Math.abs(value - swing.pivot[index]));
        assert.ok(across >= 260 || down >= 120, `the new pendulum hangs a step from the other, not beside it: ${JSON.stringify(hung.data.pendulums[1].pivot)} and ${JSON.stringify(swing.pivot)}`);
      });

      test("a new 3D walk starts a step from the person it belongs to defect", async () => {
        // Defect: a new walk, run or drive went to 0 and 0, the middle of the picture, wherever the person stood.
        // Fix: it starts a step from the person or the thing.
        const walk3d = await makeToolProject(page, `Walk ${size.name}`, "scene_3d");
        await openTool(walk3d);
        const example = findTool("scene_3d").example.data;
        const added = await changeAndSave((scene) => scene.data.moves.length === example.moves.length + 1,
                                          () => details.getByRole("button", {name: "Add What people do", exact: true}).click());
        const newMove = added.data.moves.at(-1);
        const changed = await changeAndSave((scene) => scene.data.moves.at(-1).do === "walk",
                                            () => details.getByLabel("What they do", {exact: true}).last().selectOption({label: "Walk"}));
        const place = changed.data.moves.at(-1).to;
        const owner = [...example.people, ...example.objects].find((one) => one.id === newMove.who);
        assert.ok(Array.isArray(place) && (place[0] !== 0 || place[1] !== 0), `the walk does not start at 0 and 0: ${JSON.stringify(place)} for ${newMove.who}`);
        assert.deepEqual(place, [owner.x + 2, owner.z], "a step across from where the person stands");
      });

      test("a new tree walk starts at the top node defect", async () => {
        // Defect: a walk down a tree could start at any node.
        // Fix: a new walk, and an action changed to a walk, begins with the top node.
        const tree = await makeToolProject(page, `Tree walk ${size.name}`, "tree");
        await openTool(tree);
        await changeAndSave((scene) => scene.animations[0].events.length === 2, () => details.getByRole("button", {name: "Add action to animation 1"}).click());
        const added = await changeAndSave((scene) => scene.animations[0].events[1].action === "walk",
                                          () => details.getByLabel("Action 2 of animation 1", {exact: true}).selectOption({label: "Walk a path down the tree"}));
        assert.equal(added.animations[0].events[1].targets[0], "site", "a new walk starts at the top node");
        // animation 2's action shows the nodes "app" and "index"; changed to a walk it must still begin at the top
        const changed = await changeAndSave((scene) => scene.animations[1].events[0].action === "walk",
                                            () => details.getByLabel("Action 1 of animation 2", {exact: true}).selectOption({label: "Walk a path down the tree"}));
        assert.deepEqual(changed.animations[1].events[0].targets, ["site", "app", "index"], "an action changed to a walk starts with the top node");
      });

      test("the typed tools' actions have boxes of their own kind, not one typed line defect", async () => {
        // Defect: the bits, clock, cycle, data structure, gantt, gauge and hash table took the targets of most actions as one typed text.
        // Fix: a bit action has a place and a number of its own.
        const folder = await makeToolProject(page, `Bits ${size.name}`, "bits");
        await openTool(folder);
        await changeAndSave((scene) => scene.animations[0].events.length === 2, () => details.getByRole("button", {name: "Add action to animation 1"}).click());
        const set = await changeAndSave((scene) => scene.animations[0].events[1].action === "set", () => details.getByLabel("Action 2 of animation 1", {exact: true}).selectOption({label: "set"}));
        assert.deepEqual(set.animations[0].events[1].targets, [0, 0], "a set starts with the first bit and the value 0");
        assert.equal(await eventOf(1, 2).getByLabel("Targets, typed").count(), 0, "no typed line");
        await shot("bits-set");
        await expectNoSidewaysOverflow(page, "the bits' set action");
      });

      test("each face reads as a person with a picture defect", async () => {
        // Defect: the face choices read "young-woman" and "old-man" with no picture to tell them apart.
        // Fix: a title that says who it is ("Young woman, long dark hair"), and a gallery with each face's picture.
        const folder = await makeToolProject(page, `Faces ${size.name}`, "chapter");
        await openProject(page, folder);
        await showPart("Avatar");
        const face = details.getByLabel("Face for all scenes", {exact: true});
        const options = await face.locator("option").evaluateAll((list) => list.map((option) => option.textContent));
        assert.ok(options.some((text) => text.includes("Young woman, long dark hair")), `a face reads as a person: ${options.join(" | ")}`);
        assert.equal(options.filter((text) => /^[a-z]+-[a-z-]+$/.test(text)).length, 0, "no face reads as a file name");
        await details.locator(".disclosure-header", {hasText: "See every face"}).click();
        const cards = details.getByRole("group", {name: "Faces to choose from"}).locator("button");
        await cards.first().waitFor({timeout: SEEN_LIMIT_MS});   // the gallery opens with the section's transition
        assert.ok(await cards.count() >= 10, "every face has a card");
        assert.equal(await cards.first().locator("img").count(), 1, "with its picture");
        await shot("faces");
        await expectNoSidewaysOverflow(page, "the face gallery");
      });

      test("a section the user folds or opens stays so for that scene defect", async () => {
        // Defect: every section of the details came back open on each visit, and the long form could not be kept folded to the part in use.
        // Fix: the language and the model's writing are folded until opened, and what the user opens or folds is remembered for the scene.
        const folder = await makeToolProject(page, `Sections ${size.name}`, "chapter");
        await openProject(page, folder);
        await showPart("Voice");
        const headerOf = (title) => details.locator(".section .disclosure-header", {hasText: new RegExp(`^${title}$`)});
        const isOpen = async (title) => (await headerOf(title).getAttribute("aria-expanded")) === "true";
        assert.equal(await isOpen("Language and narrator"), false, "the language starts folded");
        await headerOf("Language and narrator").click();
        assert.equal(await isOpen("Language and narrator"), true);
        await showPart("Tool");
        assert.equal(await isOpen("Content"), true, "the content starts open");
        await headerOf("Content").click();
        assert.equal(await isOpen("Content"), false);
        await page.reload();
        await page.getByRole("button", {name: "All projects"}).waitFor();
        await showPart("Tool");
        assert.equal(await isOpen("Content"), false, "the folded content stays folded after a reload");
        await showPart("Voice");
        assert.equal(await isOpen("Language and narrator"), true, "and the opened language stays open");
        await shot("sections");
      });

      test("a tool and its actions say what they do in everyday words defect", async () => {
        // Defect: the page showed the models' sentences, with code words in backticks (`mark_word`, `start_between`) and field names.
        // Fix: each tool, action and field the page draws has a sentence in everyday words (`hint`).
        const folder = await makeToolProject(page, `Wording ${size.name}`, "chalkboard");
        await openTool(folder);
        const toolLine = await details.locator(".tool-now .short-text-body").innerText();
        assert.equal(toolLine, findTool("chalkboard").hint);
        const helpList = await details.locator(".event .short-text-body").allInnerTexts();
        assert.ok(helpList.length > 0, "the actions show their help");
        assert.deepEqual(helpList.filter((text) => /[`_]/.test(text)), [], "no action help holds a code word");
        const scene3d = await makeToolProject(page, `Wording 3D ${size.name}`, "scene_3d");
        await openTool(scene3d);
        const text = await details.innerText();
        assert.ok(text.includes("Where the walk, run or drive ends: across, then back to front"), "a field's hint reads in everyday words");
        assert.ok(!text.includes("start_between") && !text.includes("[x, z]"), "and no code word shows");
      });

      test("a chalk mark names the animation that wipes it off defect", async () => {
        // Defect: a chalk ring stayed on its word until the scene ended, and the page had no box for how long a mark stays.
        // Fix: a mark has a choice "Wiped off at the end of animation" (this animation or a later one); "Never" keeps the
        // ring until the scene ends.
        const folder = await makeToolProject(page, `Chalk mark ${size.name}`, "chalkboard");
        await openTool(folder);
        const mark = eventOf(3, 1);
        const until = mark.getByLabel("Wiped off at the end of animation of action 1 of animation 3", {exact: true});
        await until.waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await until.inputValue(), "", "never: the ring stays until the scene ends");
        const saved = await changeAndSave((scene) => scene.animations[2].events[0].until === 3, () => until.selectOption("3"));
        assert.equal(saved.animations[2].events[0].action, "mark");
        const cleared = await changeAndSave((scene) => scene.animations[2].events[0].until === undefined, () => until.selectOption(""));
        assert.equal(cleared.animations[2].events[0].until, undefined, "emptied, the ring stays again");
        await shot("chalk-mark-end");
        await expectNoSidewaysOverflow(page, "the chalk mark's end animation");
      });
    });
  }
});
