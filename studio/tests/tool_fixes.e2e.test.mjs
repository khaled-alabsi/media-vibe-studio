// The tools critic's round 3 fixes (chalkboard, chapter, text card, kinetic text), each checked in a real browser at
// 1280 px and on a 375 px phone with touch: a text card's actions and fields follow its kind, a text box stops at its
// limit, the chalkboard's counters and "+" buttons follow the contract, a renamed id is followed by the animations, a new
// action starts with a target, the chapter offers its two targets, the empty target and settings boxes are gone, and
// a field's help shows as one line. Screenshots go to temp/tool-fixes/.
// Run: node --test --test-timeout=900000 studio/tests/tool_fixes.e2e.test.mjs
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

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
// an item's hidden name stands behind its card's closed "More" (the `place`-th card that has one): open it, then type
const openMore = (panel, place) => ({fill: async (text) => {
  const more = panel.locator("details.field-more").nth(place);
  if (!(await more.evaluate((element) => element.open))) {
    await more.locator("summary").click();
  }
  await more.getByLabel("Name to refer to it", {exact: true}).fill(text);
}});
const SHOT_DIR = path.join(REPO_ROOT, "temp", "tool-fixes");
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const SEEN_LIMIT_MS = 15000;            // a part that is already on the page shows within this
const SAVE_LIMIT_MS = 30000;            // the page saves half a second after the last change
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-tools-"));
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

// Make a project of one scene drawn with `toolName`, filled with the tool's own example, changed by `edit`.
function makeToolProject(page, name, toolName, edit = () => {}) {
  return makeProject(page, name, (project) => {
    const scene = model.buildSceneFromTemplate(findTool(toolName), "scene-1", name);
    edit(scene);
    project.scenes = [scene];
  });
}

describe("the tool fixes", () => {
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

      const showPart = async (partName) => {
        if (size.name === "phone") {
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
        }
        await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: partName}).click();
      };
      const openTool = async (folder) => {
        await openProject(page, folder);
        await showPart("Tool");
        await details.locator(".disclosure-header", {hasText: "Actions on each animation"}).waitFor({timeout: SEEN_LIMIT_MS});
      };
      const eventOf = (animationNumber, eventNumber) => details.locator(".animation", {has: page.getByRole("button", {name: `Add action to animation ${animationNumber}`})})
        .locator(".event").nth(eventNumber - 1);
      const fieldLabel = (text) => details.locator(".mantine-InputWrapper-label", {hasText: text});
      const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      test("a text card offers only the actions of its kind, and a change of kind drops the old kind's actions (defect)", async () => {
        // Defect: choosing "quote" on a new text card left the myth card's actions "stamp" and "fact" in its animations and
        // offered the actions of all four kinds, so the card stayed empty until each animation was repaired by hand.
        // Fix: each action list holds only the actions of the card's kind, and a change of kind drops the other events.
        const folder = await makeToolProject(page, `Kind ${size.name}`, "text_card");
        await openTool(folder);
        const animationTwoAction = details.getByLabel("Action 1 of animation 2", {exact: true});
        assert.deepEqual(await animationTwoAction.locator("option").allInnerTexts(), ["show", "stamp", "fact"], "a myth card offers its own actions");
        const saved = waitForSave(page, (scene) => scene.data.kind === "quote");
        await details.getByLabel("Kind of card", {exact: true}).selectOption("quote");
        const scene = await saved;
        assert.deepEqual(scene.animations.map((animation) => animation.events.map((event) => event.action)), [["show"], [], []]);
        assert.equal(await animationTwoAction.count(), 0, "the myth card's stamp is gone from animation 2");
        await page.getByRole("button", {name: "Add action to animation 2"}).click();
        assert.deepEqual(await animationTwoAction.locator("option").allInnerTexts(), ["show", "author"], "a quote offers its own actions");
        await shot("kind");
      });

      test("a text card shows the fields its kind needs with a star, and hides the fields of the other kinds (defect)", async () => {
        // Defect: a quiz card showed the boxes of all four kinds (13 in all) and marked none of them as required.
        // Fix: the chosen kind's required boxes carry a star, and the boxes only another kind requires are not shown.
        const folder = await makeToolProject(page, `Fields ${size.name}`, "text_card", (scene) => {
          scene.data = {kind: "quiz", question: "Which one is round?", choices: ["A circle", "A square"], answer: 0};
          scene.animations = scene.animations.map((animation) => ({...animation, events: []}));
        });
        await openTool(folder);
        await details.getByLabel("The question", {exact: true}).waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await fieldLabel("The question").first().innerText(), /\*/, "the question is marked required");
        for (const hidden of ["Words of the quote", "Who said it", "Word to explain", "The myth", "The fact"]) {
          assert.equal(await details.getByLabel(hidden, {exact: true}).count(), 0, `${hidden} is not shown for a quiz`);
        }
        assert.equal(await fieldLabel("Right answer").count(), 1, "the right answer is chosen from the answers' words, so it has no counting rule to explain");
        await shot("quiz");
        await details.getByLabel("Kind of card", {exact: true}).selectOption("quote");
        await details.getByLabel("Words of the quote", {exact: true}).waitFor({timeout: SEEN_LIMIT_MS});
        assert.match(await fieldLabel("Words of the quote").first().innerText(), /\*/);
        assert.match(await fieldLabel("Who said it").first().innerText(), /\*/);
        assert.equal(await details.getByLabel("The question", {exact: true}).count(), 0, "the quiz's question is not shown for a quote");
        await expectNoSidewaysOverflow(page, "the text card's form");
      });

      test("a text box stops at its limit, so the picture never goes empty from a typed word (defect)", async () => {
        // Defect: typing past the limit of the chapter's label showed "32/24" in red and replaced the whole picture with
        // "Cannot show this scene yet: chapter: label: 32 characters".
        // Fix: the box stops at the limit.
        const folder = await makeToolProject(page, `Limit ${size.name}`, "chapter");
        await openTool(folder);
        const box = details.getByLabel("Small line above the title", {exact: true});
        assert.equal(await box.getAttribute("maxlength"), "24");
        await box.fill("");
        await box.pressSequentially("Part 2 of a very long label text");
        assert.equal((await box.inputValue()).length, 24);
        assert.match(await fieldLabel("Small line above the title").first().innerText(), /24\/24/);
      });

      test("the chalkboard counts a word, its meaning and a sentence by the contract's own limits, and stops at them (defect)", async () => {
        // Defect: the form counted 56 characters for a word and for its meaning (the contract allows 22 and 28), so a
        // word of 34 letters showed "34/56" in grey while the picture went empty.
        // Fix: each box counts and stops at the limit the contract gives it.
        const limits = (await (await page.request.get(`${serverUrl}/api/templates`)).json()).templates
          .find((entry) => entry.name === "chalkboard").dataSchema.properties;
        const wordLimit = limits.cells.items.properties.text.maxLength;
        const noteLimit = limits.cells.items.properties.note.maxLength;
        const sentenceLimit = limits.sentences.items.properties.text.maxLength;
        const folder = await makeToolProject(page, `Counters ${size.name}`, "chalkboard", (scene) => {
          scene.data = {cells: [{id: "ich", text: "ich", note: "I", stage: 1}], sentences: [{id: "sum", text: "ich + du"}]};
          scene.animations = scene.animations.map((animation) => ({...animation, events: []}));
        });
        await openTool(folder);
        assert.match(await fieldLabel(/^Word/).first().innerText(), new RegExp(`/${wordLimit}$`));
        assert.match(await fieldLabel("Meaning, written small under it").first().innerText(), new RegExp(`/${noteLimit}$`));
        assert.match(await fieldLabel(/^Sentence/).first().innerText(), new RegExp(`/${sentenceLimit}$`));
        const word = details.getByLabel("Word 1", {exact: true});
        await word.fill("");
        await word.pressSequentially("a".repeat(wordLimit + 12));
        assert.equal((await word.inputValue()).length, wordLimit, "a word stops at its own limit");
        await shot("counters");
      });

      test("the chalkboard offers no more cells, arrows or sentences than a board holds (defect)", async () => {
        // Defect: "+ Word" stayed offered with 8 cells and one more click gave "cells: 9 items, at most 8 allowed" over an
        // empty picture; the same for arrows and sentences.
        // Fix: each "+" button is gone at the contract's limit, and one line says how many a board holds.
        const schema = findTool("chalkboard").dataSchema.properties;
        const [cellMax, arrowMax, sentenceMax] = [schema.cells.maxItems, schema.arrows.maxItems, schema.sentences.maxItems];
        const folder = await makeToolProject(page, `Full ${size.name}`, "chalkboard", (scene) => {
          scene.data = {cells: Array.from({length: cellMax - 1}, (_, index) => ({id: `w${index + 1}`, text: `w${index + 1}`, stage: 1})),
                        arrows: Array.from({length: arrowMax - 1}, () => ({from: "w1", to: "w2"})),
                        sentences: Array.from({length: sentenceMax - 1}, (_, index) => ({id: `s${index + 1}`, text: "x"}))};
          scene.animations = scene.animations.map((animation) => ({...animation, events: []}));
        });
        await openTool(folder);
        if (size.name === "phone") {      // round 4: a thing is added with the row under the board, on the View side of a phone
          await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).click();
        }
        const addRow = page.getByRole("group", {name: "Add to the board", exact: true});
        for (const button of ["Add word", "Add formula", "Add ready-made diagram", "Add drawn diagram", "Draw an arrow", "Add sentence"]) {
          await addRow.getByRole("button", {name: button, exact: true}).waitFor({timeout: SEEN_LIMIT_MS});
        }
        const saved = waitForSave(page, (scene) => scene.data.cells.length === cellMax && scene.data.arrows.length === arrowMax
          && scene.data.sentences.length === sentenceMax);
        for (const button of ["Add word", "Draw an arrow", "Add sentence"]) {
          await addRow.getByRole("button", {name: button, exact: true}).click();
          if (button === "Draw an arrow") {          // the Arrow tool: Enter adds one
            await page.keyboard.press("Enter");
          }
        }
        await saved;
        for (const button of ["Add word", "Add formula", "Add ready-made diagram", "Add drawn diagram", "Draw an arrow", "Add sentence"]) {
          assert.equal(await page.getByRole("button", {name: button, exact: true}).isDisabled(), true, `${button} stays at the limit, blocked`);
        }
        await showPart("Tool");
        const text = await details.innerText();
        assert.match(text, new RegExp(`A board holds at most ${cellMax} words, formulas and diagrams\\.`));
        assert.match(text, new RegExp(`A board holds at most ${arrowMax} arrows\\.`));
        assert.match(text, new RegExp(`A board holds at most ${sentenceMax} sentences\\.`));
        await shot("limits");
      });

      test("renaming a phrase's id in the form renames it in the animations, and a new phrase gets an id (defect)", async () => {
        // Defect: typing "intro" over the id "p1" left the animation naming p1, the picture went empty and the animation showed a red
        // "p1 (missing)"; "+ Add" gave a phrase with an empty id.
        // Fix: the animations follow a renamed id, and a new phrase gets a free id.
        const folder = await makeToolProject(page, `Rename ${size.name}`, "kinetic_text");
        await openTool(folder);
        let saved = waitForSave(page, (scene) => scene.data.phrases[0].id === "intro");
        await openMore(details, 0).fill("intro");
        const scene = await saved;
        assert.deepEqual(scene.animations.map((animation) => animation.events.map((event) => event.targets)), [[["intro"]], [["p2"]]]);
        assert.equal(await details.getByRole("button", {name: /\(missing\)/}).count(), 0, "no red missing chip");
        assert.equal(await eventOf(1, 1).locator("button[title='intro']").getAttribute("aria-pressed"), "true", "a phrase's button shows its words, its id is in the tooltip");
        saved = waitForSave(page, (changed) => changed.data.phrases.length === 3);
        await details.getByRole("button", {name: "Add Phrases that move", exact: true}).click();
        assert.deepEqual((await saved).data.phrases.map((phrase) => phrase.id), ["intro", "p2", "phrase"]);
        saved = waitForSave(page, (changed) => changed.data.phrases.length === 4);
        await details.getByRole("button", {name: "Add Phrases that move", exact: true}).click();
        assert.deepEqual((await saved).data.phrases.map((phrase) => phrase.id), ["intro", "p2", "phrase", "phrase2"]);
        await shot("rename");
      });

      test("a new action that needs a target starts with one, and an empty one says so in red (defect)", async () => {
        // Defect: "+ Action" on a kinetic text animation added "say" with no phrase and the page said "none chosen: all" under
        // it, while the picture showed "event names phrase undefined"; the chapter's "show" really does mean all.
        // Fix: the new action takes the first phrase; with none chosen the line reads "Choose at least one." in red; the
        // chapter's action keeps "none chosen: all".
        const folder = await makeToolProject(page, `Need ${size.name}`, "kinetic_text");
        await openTool(folder);
        const saved = waitForSave(page, (scene) => scene.animations[0].events.length === 2);
        await page.getByRole("button", {name: "Add action to animation 1"}).click();
        const added = eventOf(1, 2);
        assert.deepEqual((await saved).animations[0].events[1], {action: "say", targets: ["p1"]});
        assert.equal(await added.locator("button[title='p1']").getAttribute("aria-pressed"), "true", "a phrase's button shows its words, its id is in the tooltip");
        assert.equal(await added.getByText("none chosen: all").count(), 0);
        await added.locator("button[title='p1']").click();
        const warning = added.getByText("Choose at least one.");
        await warning.waitFor({timeout: SEEN_LIMIT_MS});
        const [red, green, blue] = await warning.evaluate((element) => getComputedStyle(element).color.match(/\d+/g).map(Number));
        assert.ok(red > green + 40 && red > blue + 40, `the line is red, not the quiet grey of a hint: rgb(${red}, ${green}, ${blue})`);
        await shot("need");

        const chapter = await makeToolProject(page, `Need chapter ${size.name}`, "chapter");
        await openTool(chapter);
        await page.getByRole("button", {name: "Add action to animation 1"}).click();
        const show = eventOf(1, 2);
        await show.getByText("none chosen: all").waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await show.getByText("Choose at least one.").count(), 0);
      });

      test("the chapter offers its card and its subtitle as buttons (defect)", async () => {
        // Defect: the chapter's "show" action offered an empty box named "Targets, typed"; the subtitle appeared only
        // when the word "subtitle" was typed there from memory.
        // Fix: the contract names the two targets and the page offers them as buttons.
        const folder = await makeToolProject(page, `Subtitle ${size.name}`, "chapter");
        await openTool(folder);
        const second = eventOf(2, 1);
        await second.getByRole("group", {name: "Targets"}).waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await second.getByRole("group", {name: "Targets"}).getByRole("button").allInnerTexts(), ["card", "subtitle"]);
        assert.equal(await second.getByRole("textbox", {name: "Targets, typed"}).count(), 0);
        assert.equal(await second.getByRole("button", {name: "subtitle", exact: true}).getAttribute("aria-pressed"), "true");
        const saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.includes("card"));
        await second.getByRole("button", {name: "card", exact: true}).click();
        assert.deepEqual((await saved).animations[1].events[0].targets, ["subtitle", "card"]);
        await shot("chapter");
      });

      test("an action shows no typed targets box where it takes none or buttons hold the same, and other settings are folded (defect)", async () => {
        // Defect: every text card action carried an empty "Targets, typed" box though it takes none, every action of
        // every tool an "Other settings" box whose hint belonged to another tool, and kinetic text a typed box beside
        // the buttons that hold the same value.
        // Fix: no typed box for an action that takes none or has buttons; "Other settings" sits folded under "More
        // settings" with "{}" as its hint.
        const card = await makeToolProject(page, `Boxes card ${size.name}`, "text_card");
        await openTool(card);
        assert.equal(await details.getByRole("textbox", {name: "Targets, typed"}).count(), 0, "a text card action takes no target");
        assert.equal(await details.getByRole("textbox", {name: "Other settings"}).count(), 0, "the settings box is folded");
        const summary = details.locator(".disclosure-header", {hasText: "More settings"}).first();
        await summary.click();
        const settings = details.getByRole("textbox", {name: "Other settings"}).first();
        assert.equal(await settings.getAttribute("placeholder"), "{}");
        await shot("boxes");
        const kinetic = await makeToolProject(page, `Boxes kinetic ${size.name}`, "kinetic_text");
        await openTool(kinetic);
        assert.equal(await details.getByRole("textbox", {name: "Targets, typed"}).count(), 0, "buttons hold the targets");
        assert.ok(await details.locator("button[title='p1']").count() > 0, "a phrase's button shows its words, its id is in the tooltip");
      });

      test("a field's help shows as one line under its box (defect)", async () => {
        // Defect: the kinetic text box held "**word**" and "*word*" with no line saying which is large and which small;
        // the chalkboard's "Stage" said nothing of what a stage is.
        // Fix: the first sentence of the contract's help for a field shows under the box.
        const kinetic = await makeToolProject(page, `Help kinetic ${size.name}`, "kinetic_text");
        await openTool(kinetic);
        await details.getByText("**word** is strong (large, accent), *word* is soft (small, muted)", {exact: true}).first()
          .waitFor({timeout: SEEN_LIMIT_MS});
        await shot("help");
        await expectNoSidewaysOverflow(page, "the kinetic text form with its help lines");
        const board = await makeToolProject(page, `Help board ${size.name}`, "chalkboard");
        await openTool(board);
        await details.getByText(/^Things with 1 stand first on the board/).first().waitFor({timeout: SEEN_LIMIT_MS});
        await expectNoSidewaysOverflow(page, "the chalkboard form with its help line");
      });
    });
  }
});
