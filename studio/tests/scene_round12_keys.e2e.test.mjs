// The tools critic's round 12 fixes (scatter, scene 3d, state machine, terminal), each checked in a real browser at 1280 px and on a 375 px phone
// with touch: a move of the 3D scene names a person from a list, starts on one and gets a place only while it walks, a new person stands on a free
// place with a name of its own, the help follows the chosen option, the scatter's note, trend line and axis ranges are boxes with words, a trend
// or a curve is offered only while the content holds it, a new bell curve shows, the buttons of the terminal's `type` and the state machine's
// `show` are numbered in play order, and a list says its parts show once an action names them. Screenshots go to temp/scene-round12-keys/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round12_keys.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, or MVS_PAGE_DIR=<folder of another build> to serve that build (to see a test
// fail on the older page: temp/round12-old-page/).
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round12-keys");
const READY_LIMIT_MS = 180000;
const SEEN_LIMIT_MS = 15000;
const SAVE_LIMIT_MS = 30000;
const DRAWN_LIMIT_MS = 30000;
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round12-"));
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
    const scene = model.buildSceneFromTemplate(withFullExample(findTool(toolName)), "scene-1", name, project.resolution);
    project.scenes = [edit(scene) || scene];
  });
}

describe("the round 12 tool fixes", () => {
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
      const hintTexts = () => details.locator(".field-hint").allTextContents();
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});
      const markPicture = () => page.evaluate(() => document.querySelector("iframe[title='Scene page']")?.setAttribute("data-old", "1"));
      const waitForNewPicture = async () => {
        await showPanel("View");
        await page.waitForFunction(() => {
          const frame = document.querySelector("iframe[title='Scene page']");
          const state = document.querySelector("[data-testid=frame]")?.dataset.pageState;
          return Boolean(frame) && !frame.hasAttribute("data-old") && ["drawn", "failed"].includes(state);
        }, undefined, {timeout: DRAWN_LIMIT_MS});
        return page.locator("[data-testid=frame]").getAttribute("data-page-state");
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

      test("a move of the 3D scene names a person from a list, starts on one, and gets a place only while it walks defect", async () => {
        // Defect: "Who does it" was a typed box that started empty, so a new move stopped the scene with "no person or object has that id"; every move
        // showed "Place they go to" as 0 and 0 though none was saved, and a walk with no place stopped the scene.
        // Fix: "Who does it" is a choice of the scene's people and things and starts on the first person, the place shows only for a walk, a run or a
        // drive and starts with a place, a move that stays in place keeps none, and a lost person says so in words.
        // No action names Omar, so the only fault left after he is removed is the move that names him.
        const folder = await makeToolProject(page, `Moves ${size.name}`, "scene_3d", {edit: (scene) => {
          scene.animations.forEach((animation) => animation.events.forEach((event) => { event.targets = (event.targets || []).filter((target) => target !== "omar"); }));
        }});
        await openDrawn(folder);
        const who = details.getByRole("combobox", {name: "Who does it", exact: true});
        assert.equal(await who.count(), 4, "each of the example's four moves names its person in a choice");
        assert.deepEqual(await optionTexts(who.first()), ["Lena", "Omar", "bench"], "the people first, then the things, each by its name");
        const placeBoxes = details.getByLabel("Place they go to Place from left to right", {exact: true});
        assert.equal(await placeBoxes.count(), 1, "only Omar's walk shows a place");
        const added = await changeAndSave((scene) => scene.data.moves.length === 5, () => details.getByRole("button", {name: "Add What people do", exact: true}).click());
        assert.equal(added.data.moves[4].who, "lena", "a new move starts with the first person");
        assert.equal("to" in added.data.moves[4], false, "and with no place, as it stays");
        assert.equal(await waitForNewPicture(), "drawn", "the scene still draws");
        await showPart("Tool");
        await markPicture();
        const doBox = details.getByRole("combobox", {name: "What they do", exact: true}).nth(4);
        const walking = await changeAndSave((scene) => scene.data.moves[4].do === "walk", () => doBox.selectOption("walk"));
        assert.equal(walking.data.moves[4].to.length, 2, "a walk starts with a place");
        assert.ok(walking.data.moves[4].to.every((number) => typeof number === "number"), `the place holds numbers: ${JSON.stringify(walking.data.moves[4].to)}`);
        assert.equal(await placeBoxes.count(), 2, "and the place has its two boxes");
        assert.equal(await waitForNewPicture(), "drawn", "and the scene draws");
        await showPart("Tool");
        await shot("scene3d-new-walk");
        const idle = await changeAndSave((scene) => scene.data.moves[4].do === "idle", () => doBox.selectOption("idle"));
        assert.equal("to" in idle.data.moves[4], false, "a move that stays in place keeps no place");
        assert.deepEqual(idle.data.moves[1].to, [-1, 1.5], "Omar's walk keeps its place");
        assert.equal(await placeBoxes.count(), 1);
        const removed = await changeAndSave((scene) => scene.data.people.length === 1, () => details.getByRole("button", {name: "Remove People in the scene 2", exact: true}).click());
        assert.equal(removed.data.moves.some((move) => move.who === "omar"), false, "Omar's moves go with Omar");
        // a scene that still names a person it does not hold (written so) is said in the form's words
        const broken = await makeToolProject(page, `Lost person ${size.name}`, "scene_3d", {edit: (scene) => {
          scene.data.people = scene.data.people.filter((person) => person.id !== "omar");
          scene.animations.forEach((animation) => animation.events.forEach((event) => { event.targets = (event.targets || []).filter((target) => target !== "omar"); }));
        }});
        await openTool(broken);
        const lost = who.nth(1);
        assert.equal(await lost.inputValue(), "omar", "a lost person stays chosen");
        assert.equal(await lost.getAttribute("aria-invalid"), "true", "and is marked");
        assert.ok((await optionTexts(lost)).includes("omar (not in the list)"));
        await showPanel("View");
        const alert = page.getByRole("alert").filter({hasText: "Cannot show this scene yet"});
        await alert.waitFor({timeout: DRAWN_LIMIT_MS});
        const sentence = await alert.textContent();
        assert.match(sentence, /names nobody the scene holds/, `the sentence is in the form's words: ${sentence}`);
        assert.doesNotMatch(sentence, /no person or object has that id|`/, "and not the checker's");
        await shot("scene3d-lost-person");
        await expectNoSidewaysOverflow(page, "the 3D scene's moves");
      });

      test("a new person stands on a free place with a name of its own, a person shows as visible, and an animation stays inside the scene defect", async () => {
        // Defect: a new person was a copy of Omar on top of him with no name, "Visible from the start" was unticked on a person who is visible, and a
        // move's animation took any number.
        // Fix: a new person takes a free place, a name and an id of its own, the box is ticked as the page draws it, and an animation stays inside the scene's.
        const folder = await makeToolProject(page, `People ${size.name}`, "scene_3d");
        await openDrawn(folder);
        const visible = details.getByLabel("Visible from the start", {exact: true});     // the thing's box stands under its More settings
        assert.equal(await visible.count(), 3, "two people and one thing");
        assert.deepEqual(await visible.evaluateAll((list) => list.map((box) => box.checked)), [true, true, true], "each is visible, so each box is ticked");
        const added = await changeAndSave((scene) => scene.data.people.length === 3, () => details.getByRole("button", {name: "Add People in the scene", exact: true}).click());
        const person = added.data.people[2];
        const others = added.data.people.slice(0, 2);
        assert.ok(others.every((other) => other.x !== person.x || other.z !== person.z), `the new person's place is free: ${JSON.stringify(added.data.people)}`);
        assert.ok(typeof person.name === "string" && person.name !== "" && others.every((other) => other.name !== person.name), `a name of its own: ${person.name}`);
        assert.ok(others.every((other) => other.id !== person.id), "and an id of its own");
        assert.equal(await waitForNewPicture(), "drawn");
        await showPart("Tool");
        assert.equal(await visible.count(), 4);
        assert.deepEqual(await visible.evaluateAll((list) => list.map((box) => box.checked)), [true, true, true, true]);
        const animation = details.getByLabel("Animation it happens in", {exact: true}).first();
        assert.equal(await animation.getAttribute("max"), "2", "a move's animation stops at the scene's last animation");
        await animation.fill("9");
        assert.equal(await animation.getAttribute("aria-invalid"), "true", "and 9 is marked");
        const shotAnimation = details.getByLabel("Animation it starts in", {exact: true}).first();
        assert.equal(await shotAnimation.getAttribute("max"), "2", "so does a shot's animation");
        await animation.fill("1");
        await shot("scene3d-new-person");
        await expectNoSidewaysOverflow(page, "the 3D scene's people");
      });

      test("the help under a choice follows the chosen option and the options are words, in the 3D scene defect", async () => {
        // Defect: the help under "Where it happens" and "Which person" described the first option whatever was chosen, and the options read "man-a",
        // "woman-d", "nod-yes".
        // Fix: each option has words, and the help shows the chosen option's own sentence.
        const folder = await makeToolProject(page, `Help ${size.name}`, "scene_3d");
        await openDrawn(folder);
        const place = details.getByRole("combobox", {name: "Where it happens", exact: true});
        assert.deepEqual(await optionTexts(place), ["Street", "Park", "Beach"]);
        let hints = await hintTexts();
        assert.ok(hints.includes("Grass with trees behind, a park to stand and walk in"), `the park's own help: ${JSON.stringify(hints)}`);
        assert.equal(hints.some((hint) => /^Street:|zebra/i.test(hint)), false, "not the street's");
        const person = details.getByRole("combobox", {name: "Which person", exact: true});
        assert.deepEqual(await optionTexts(person.first()), ["Man in a green shirt", "Police officer", "Woman in a yellow top", "Woman in a purple suit"]);
        assert.ok(hints.includes("A woman in a purple suit") && hints.includes("A man in a green shirt and glasses"), `each person has its own help: ${JSON.stringify(hints)}`);
        assert.equal(hints.some((hint) => /^Man-a:/.test(hint)), false);
        const moveKind = details.getByRole("combobox", {name: "What they do", exact: true});
        const moveWords = await optionTexts(moveKind.first());
        assert.ok(["Pick up", "Nod yes", "Shake the head"].every((words) => moveWords.includes(words)), `the moves read in words: ${JSON.stringify(moveWords)}`);
        await changeAndSave((scene) => scene.data.place === "beach", () => place.selectOption("beach"));
        hints = await hintTexts();
        assert.ok(hints.some((hint) => /beach/i.test(hint) && !/^Street:/.test(hint)), `the beach's own help: ${JSON.stringify(hints)}`);
        await shot("scene3d-help");
        await expectNoSidewaysOverflow(page, "the 3D scene's choices");
      });

      test("a scatter's note, trend line and axis ranges are boxes with words, and a comma stays in the note defect", async () => {
        // Defect: a note's across, up and words were one typed line cut at every comma, the trend line's start and end were lists of numbers with Move
        // and Remove buttons, and an axis range's two boxes were named "X" and "Y".
        // Fix: a note is two number boxes and a words box, the trend's start and end are an "Across" and an "Up" box, and a range is "From" and "To".
        const folder = await makeToolProject(page, `Scatter ${size.name}`, "scatter");
        await openMoreSettings(page);      // the trend line's ends are a setting the new scene leaves alone
        await openDrawn(folder);
        const note = eventOf(3, 1);
        assert.equal(await note.getByLabel("Targets, typed").count(), 0, "no typed line for the note");
        assert.equal(await note.getByLabel("Across of action 1 of animation 3", {exact: true}).inputValue(), "90");
        assert.equal(await note.getByLabel("Up of action 1 of animation 3", {exact: true}).inputValue(), "88");
        const saved = await changeAndSave((scene) => scene.animations[2].events[0].targets[2] === "great, really",
                                          () => note.getByLabel("Words of the note of action 1 of animation 3", {exact: true}).fill("great, really"));
        assert.deepEqual(saved.animations[2].events[0].targets, [90, 88, "great, really"], "a comma stays in the words");
        await details.getByRole("checkbox", {name: "Set Line of the trend", exact: true}).check();   // typed ends only when wanted
        assert.equal(await details.getByLabel("Line starts at Across", {exact: true}).inputValue(), "0");
        assert.equal(await details.getByLabel("Line starts at Up", {exact: true}).inputValue(), "20");
        assert.equal(await details.getByLabel("Line ends at Across", {exact: true}).inputValue(), "100");
        assert.equal(await details.getByRole("button", {name: /Remove (Y|X) from Line starts at/}).count(), 0, "no Remove button on the trend line");
        assert.equal(await details.getByLabel("Horizontal axis from and to From", {exact: true}).inputValue(), "0");
        assert.equal(await details.getByLabel("Horizontal axis from and to To", {exact: true}).inputValue(), "100");
        assert.equal(await details.getByLabel("Vertical axis from and to To", {exact: true}).inputValue(), "100");
        const trendSaved = await changeAndSave((scene) => scene.data.trend.to[1] === 80, () => details.getByLabel("Line ends at Up", {exact: true}).fill("80"));
        assert.deepEqual(trendSaved.data.trend.to, [100, 80], "the line's end changes one number");
        await shot("scatter-boxes");
        await expectNoSidewaysOverflow(page, "the scatter's form");
      });

      test("a trend and a curve are offered only while the content holds them, and a new bell curve is one that shows defect", async () => {
        // Defect: "trend" and "curve" were offered with no trend line or curve, and unticking the trend line left an action that stopped the scene;
        // ticking "Set Bell curve" started a curve of height 0, a flat line.
        // Fix: each action is offered only while the content holds its part (and leaves the animations when the part goes), and a new curve starts with
        // values that draw a bell.
        const folder = await makeToolProject(page, `Curve ${size.name}`, "scatter");
        await openDrawn(folder);
        const firstAction = details.getByRole("combobox", {name: "Action 1 of animation 1", exact: true});
        let options = await optionTexts(firstAction);
        assert.equal(options.includes("Draw the bell curve"), false, `no curve in the content, so no curve: ${JSON.stringify(options)}`);
        assert.equal(options.includes("Draw the trend line"), true, "the trend line is worked out from the dots");
        await details.getByRole("checkbox", {name: "Set Line of the trend", exact: true}).check();
        const curve = details.getByRole("checkbox", {name: "Set Bell curve", exact: true});
        const withCurve = await changeAndSave((scene) => scene.data.curve !== undefined, () => curve.check());
        assert.deepEqual(withCurve.data.curve, {mean: 50, deviation: 15, height: 60}, "a bell with a height that shows");
        options = await optionTexts(firstAction);
        assert.equal(options.includes("Draw the bell curve"), true, "now a curve can be drawn");
        const without = await changeAndSave((scene) => scene.data.trend === undefined, () => details.getByRole("checkbox", {name: "Set Line of the trend", exact: true}).uncheck());
        assert.equal(without.animations.some((animation) => animation.events.some((event) => event.action === "trend")), true, "the line is still drawn, worked out from the dots");
        assert.equal(await waitForNewPicture(), "drawn", "and the scene still draws");
        await showPart("Tool");
        await shot("scatter-curve");
        await expectNoSidewaysOverflow(page, "the scatter's curve");
      });

      test("the terminal's lines are numbered in the order they play and a new line has words defect", async () => {
        // Defect: the buttons of a `type` action looked alike whichever was clicked first though the clicks are the play order (a command was typed
        // after its output), a new line had no words, and nothing said a line shows only once an action names it.
        // Fix: the chosen buttons carry their number in play order, a new line starts with the example's words, and the list says when its lines show.
        const folder = await makeToolProject(page, `Terminal ${size.name}`, "terminal");
        await openDrawn(folder);
        const first = eventOf(1, 1);
        const numbered = (await buttonTexts(first)).filter((text) => /^\d/.test(text));
        assert.equal(numbered.length, 2, `both chosen lines carry a number: ${JSON.stringify(await buttonTexts(first))}`);
        assert.match(numbered[0], /^1 git status/);
        assert.match(numbered[1], /^2 modified/);
        await details.getByRole("button", {name: "Add action to animation 2", exact: true}).click();
        const added = eventOf(2, 2);
        await added.getByRole("combobox").selectOption("type");
        for (const text of (await buttonTexts(added)).filter((button) => /^\d/.test(button))) {      // a changed action may keep the lines it named: start from none
          await added.getByRole("button", {name: text.replace(/^\d+\s+/, ""), exact: false}).first().click();
        }
        assert.equal((await buttonTexts(added)).filter((button) => /^\d/.test(button)).length, 0, `no line is chosen yet: ${JSON.stringify(await buttonTexts(added))}`);
        await changeAndSave((scene) => scene.animations[1].events[1]?.targets?.[0] === "o1", () => added.getByRole("button", {name: /^modified/}).click());
        const reversed = await changeAndSave((scene) => (scene.animations[1].events[1]?.targets || []).join() === "o1,c1", () => added.getByRole("button", {name: /git status/}).click());
        assert.deepEqual(reversed.animations[1].events[1].targets, ["o1", "c1"], "the click order is the play order");
        assert.deepEqual((await buttonTexts(added)).filter((text) => /^\d/.test(text)).sort().map((text) => text.slice(0, 2)), ["1 ", "2 "]);
        assert.match((await buttonTexts(added)).find((text) => /^1 /.test(text)), /^1 modified/, "the output chosen first is number 1");
        const hints = await hintTexts();
        assert.ok(hints.some((hint) => hint.includes("once an action under Actions on each animation names it")), `the list says when its lines show: ${JSON.stringify(hints)}`);
        const grown = await changeAndSave((scene) => scene.data.lines.length === 3, () => details.getByRole("button", {name: "Add Lines on the screen", exact: true}).click());
        assert.ok(typeof grown.data.lines[2].text === "string" && grown.data.lines[2].text !== "", `a new line has words: ${JSON.stringify(grown.data.lines[2])}`);
        await shot("terminal-order");
        await expectNoSidewaysOverflow(page, "the terminal's form");
      });

      test("the state machine's show action numbers its states and moves in play order and says when a state shows defect", async () => {
        // Defect: the states and the moves of a `show` action stood mixed in one row, the chosen ones looked alike though the order is the drawing
        // order, and nothing said a new state shows only once an action names it.
        // Fix: the buttons are in two groups, "States" and "Moves", the chosen ones are numbered, and the lists say when their parts show.
        const folder = await makeToolProject(page, `Machine ${size.name}`, "state_machine");
        await openDrawn(folder);
        const show = eventOf(1, 1);
        assert.equal(await show.getByRole("group", {name: "States"}).count(), 1, "a group of states");
        assert.equal(await show.getByRole("group", {name: "Moves"}).count(), 1, "and a group of moves");
        const texts = (await buttonTexts(show)).filter((text) => /^\d/.test(text));
        assert.deepEqual(texts.sort(), ["1 New (start)", "2 New → Paid", "3 Paid", "4 Paid → Shipped", "5 Shipped (end)"], "numbered in the order they are drawn");
        const hints = await hintTexts();
        assert.ok(hints.some((hint) => hint.startsWith("A state shows once an action under Actions on each animation names it")), `the states' list says it: ${JSON.stringify(hints)}`);
        assert.ok(hints.some((hint) => hint.startsWith("A move shows once an action under Actions on each animation names it")), `and the moves' list: ${JSON.stringify(hints)}`);
        await shot("state-machine-order");
        await expectNoSidewaysOverflow(page, "the state machine's form");
      });
    });
  }
});
