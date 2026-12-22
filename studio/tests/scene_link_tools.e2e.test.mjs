// The tools critic's round 6 fixes (dialogue, flowchart, funnel, gantt), each checked in a real browser at 1280 px and on a
// 375 px phone with touch: an arrow's ends, a line's speaker and a task's waits are chosen from the scene's own boxes, people
// and tasks; an action offers only the ids it can name; a page error is said in plain words and the last good picture stays;
// the gantt's typed pairs offer no task buttons; a renamed id follows into every field that names it; a pyramid has no pour;
// a new level, task or box starts with a name; a zero length is red; colour and shape choices read in words; a target
// button shows the text of its box. Screenshots go to temp/scene-link-tools/.
// Run: node --test --test-timeout=900000 studio/tests/scene_link_tools.e2e.test.mjs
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-link-tools");
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const SEEN_LIMIT_MS = 15000;            // a part that is already on the page shows within this
const SAVE_LIMIT_MS = 30000;            // the page saves half a second after the last change
const PREVIEW_LIMIT_MS = 60000;         // the page asks d2v to build the scene's timeline half a second after the last change
const DRAWN_LIMIT_MS = 30000;           // the tool's page draws the scene within this after its timeline is built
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-links-"));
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
    const scene = model.buildSceneFromTemplate(findTool(toolName), "scene-1", name);
    project.scenes = [edit(scene) || scene];
  });
}

// Is a colour red, not the quiet grey of a hint?
async function expectRed(locator, what) {
  const [red, green, blue] = await locator.evaluate((element) => getComputedStyle(element).color.match(/\d+/g).map(Number));
  assert.ok(red > green + 40 && red > blue + 40, `${what} is red: rgb(${red}, ${green}, ${blue})`);
}

// The ends of every arrow of a flowchart scene as "from->to", in the scene's order.
const edgeIds = (scene) => scene.data.edges.map((edge) => `${edge.from}->${edge.to}`);
const eventTargets = (scene) => scene.animations.map((animation) => animation.events.map((event) => event.targets));

describe("the round 6 tool fixes", () => {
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
        return page.locator("[data-testid=frame]").getAttribute("data-page-state");
      };

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      test("an arrow, a line and a wait are chosen from the scene's own boxes, people and tasks, and a new one starts with ids that exist defect", async () => {
        // Defect: "+ Add" under "Arrows between boxes" gave two empty boxes and the picture went blank ("Referenced shape does not
        // exist"); under "Lines they say" a speaker's box was empty; under "Tasks it waits for" a task name was.
        // Fix: a box that must name another box, person or task is a choice of the scene's own, showing each one's text, and a
        // new item starts with the first ids (two different ones for an arrow's ends).
        const flowchart = await makeToolProject(page, `Arrows ${size.name}`, "flowchart");
        await openTool(flowchart);
        const saved = waitForSave(page, (scene) => scene.data.edges.length === 5);
        const previewed = waitForPreview(page, (scene) => scene.data.edges.length === 5);
        await details.getByRole("button", {name: "Add Arrows between boxes", exact: true}).click();
        const edge = (await saved).data.edges[4];
        assert.deepEqual([edge.from, edge.to], ["start", "session"], "a new arrow joins two boxes no other arrow joins (start to check is taken)");
        assert.notEqual((await previewed).timeline, null, "d2v builds the scene with the new arrow");
        const ends = details.getByLabel("Arrow ends at", {exact: true}).nth(4);
        assert.equal(await ends.evaluate((element) => element.tagName), "SELECT", "the end of an arrow is a choice");
        assert.deepEqual((await optionList(ends)).map(([, text]) => text),
                         ["User submits form", "Password correct?", "Create session", "Show error"], "each box by the text in it");
        const changed = waitForSave(page, (scene) => scene.data.edges[4].to === "retry");
        await ends.selectOption({label: "Show error"});
        assert.equal((await changed).data.edges[4].to, "retry", "the saved value is the box's name");
        await shot("arrow-ends");
        await expectNoSidewaysOverflow(page, "the flowchart's arrows");

        const dialogue = await makeToolProject(page, `Lines ${size.name}`, "dialogue");
        await openTool(dialogue);
        const lineSaved = waitForSave(page, (scene) => scene.data.lines.length === 3);
        await details.getByRole("button", {name: "Add Lines they say", exact: true}).click();
        assert.equal((await lineSaved).data.lines[2].by, "mia", "a new line is said by the first person");
        const speaker = details.getByLabel("Who says it", {exact: true}).nth(2);
        assert.equal(await speaker.evaluate((element) => element.tagName), "SELECT");
        assert.deepEqual((await optionList(speaker)).map(([, text]) => text), ["Mia", "Sam"]);

        const gantt = await makeToolProject(page, `Waits ${size.name}`, "gantt");
        await openTool(gantt);
        const waitSaved = waitForSave(page, (scene) => scene.data.tasks[2].after.length === 2);
        await details.getByRole("button", {name: "Add Tasks it waits for", exact: true}).nth(2).click();
        assert.deepEqual((await waitSaved).data.tasks[2].after, ["build", "plan"], "a new wait starts with a task the others do not name");
        const waitFor = details.getByLabel("Tasks it waits for 2", {exact: true}).last();
        assert.equal(await waitFor.evaluate((element) => element.tagName), "SELECT");
        assert.deepEqual((await optionList(waitFor)).map(([, text]) => text), ["Plan", "Build", "Ship"]);
      });

      test("an action offers only the ids it can name: send the arrows, a dialogue's actions people or lines, and say one line defect", async () => {
        // Defect: `send` offered the 4 boxes beside the 4 arrows (a box broke the scene with "Cannot read properties of undefined");
        // the dialogue's `say` offered people and lines and took two targets, `wave` offered the lines.
        // Fix: an action names which kind of id it takes (`target_ids`), and says how many (`max_targets`).
        const flowchart = await makeToolProject(page, `Send ${size.name}`, "flowchart");
        await openTool(flowchart);
        const send = eventOf(3, 1);
        await targetButtons(send).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await targetButtons(send).evaluateAll((list) => list.map((button) => button.textContent)),
                         ["User submits form → Password correct?", "Password correct? → Create session", "Password correct? → Show error",
                          "Show error → User submits form"], "only the arrows, each by the two boxes it joins");
        const show = eventOf(1, 1);
        assert.equal(await targetButtons(show).count(), 8, "show still offers the boxes and the arrows");
        const dialogue = await makeToolProject(page, `Say ${size.name}`, "dialogue");
        await openTool(dialogue);
        const say = eventOf(2, 1);
        await targetButtons(say).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await targetButtons(say).evaluateAll((list) => list.map((button) => button.title)),
                         ["Why is the site slow on Mondays? (q)", "Everyone logs in at nine. (a)"], "only the lines");
        const saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.includes("a"));
        await targetButtons(say).nth(1).click();
        assert.deepEqual((await saved).animations[1].events[0].targets, ["a"], "one line: the second choice replaces the first");
        const enter = eventOf(1, 1);
        assert.deepEqual(await targetButtons(enter).evaluateAll((list) => list.map((button) => button.textContent)), ["Mia", "Sam"], "only the people");
        await details.getByRole("button", {name: "Add action to animation 3", exact: true}).click();
        const wave = eventOf(3, 2);
        await wave.getByRole("combobox").selectOption("wave");
        assert.deepEqual(await targetButtons(wave).evaluateAll((list) => list.map((button) => button.title)), ["mia", "sam"]);
        const waveSaved = waitForSave(page, (scene) => scene.animations[2].events[1].targets.join() === "sam");
        await targetButtons(wave).nth(1).click();
        assert.deepEqual((await waveSaved).animations[2].events[1].targets, ["sam"], "one person");
        await shot("send-and-say");
      });

      test("a scene the tool's page cannot draw says so in plain words, keeps the last good picture dimmed and keeps the raw text under More defect", async () => {
        // Defect: the live view printed the page's own words ("task build runs from 8 to 13, outside 0 to 10" as "Cannot show this
        // scene yet: ..."), the picture went blank, and the Problems list ran past the panel's edge on a long unbroken word.
        // Fix: "This scene cannot be drawn: <first words>", the last picture that drew stays, dimmed, the raw text sits under More
        // in the Problems list and a long word wraps.
        const folder = await makeToolProject(page, `Past ${size.name}`, "gantt");
        await openTool(folder);
        const frame = page.frameLocator("iframe[title='Scene page']");
        await showPanel("View");
        await frame.getByText("Ship", {exact: true}).waitFor({timeout: DRAWN_LIMIT_MS});
        await showPart("Tool");
        const saved = waitForSave(page, (scene) => scene.data.tasks[1].start === 8);
        await details.getByLabel("When it starts", {exact: true}).nth(1).fill("8");
        await saved;
        await showPanel("View");
        const note = page.getByRole("alert");
        await note.waitFor({timeout: PREVIEW_LIMIT_MS});
        const said = "Build runs from day 8 to 13 but the timeline ends at day 10. Make the timeline longer or Build shorter.";
        assert.equal(await note.innerText(), `This scene cannot be drawn: ${said}`);
        assert.match(await page.locator("[data-testid=frame]").getAttribute("class"), /dimmed/, "the picture is dimmed");
        await frame.getByText("Ship", {exact: true}).waitFor({timeout: DRAWN_LIMIT_MS});
        await shot("page-error");
        await showPart("Scene");
        const problems = details.getByRole("list", {name: "Problems"});
        await problems.getByText("More", {exact: true}).first().click();
        assert.ok(await problems.getByText(said, {exact: true}).count() >= 1, "the raw text is under More");
        const long = await makeToolProject(page, `Long ${size.name}`, "flowchart", (scene) => {
          scene.data.edges.push({from: "start", to: "no_such_box_with_a_name_that_cannot_break_anywhere_0123456789"});
          return scene;
        });
        await openProject(page, long);
        await showPart("Scene");
        await details.getByText("Referenced shape does not exist", {exact: false}).first().waitFor({state: "attached", timeout: PREVIEW_LIMIT_MS});
        const overflow = await details.evaluate((element) => element.scrollWidth - element.clientWidth);
        assert.ok(overflow <= 1, `the details panel does not scroll sideways: ${overflow} px too wide`);
        await expectNoSidewaysOverflow(page, "the Problems list");
      });

      test("a missing target is said in the form's words in the live view defect", async () => {
        // Defect: with a person removed, the live view said the checker's "dialogue: `enter` names sam".
        // Fix: it names the action and the animation as the form does: "Action 1 of animation 1 names sam, which the content no longer holds".
        // removing a person in the form takes their name out of the actions, so the project is made with the name left behind
        const folder = await makeToolProject(page, `Gone ${size.name}`, "dialogue", (scene) => {
          scene.data.characters.splice(1, 1);
          scene.data.lines = scene.data.lines.map((line) => ({...line, by: "mia"}));
        });
        await openProject(page, folder);
        await showPanel("View");
        const note = page.getByRole("alert");
        await note.waitFor({timeout: PREVIEW_LIMIT_MS});
        assert.equal(await note.innerText(), "Cannot show this scene yet: Action 1 of animation 1 names sam, which the content no longer holds");
      });

      test("the gantt's typed pairs offer no task buttons and say in words what to type defect", async () => {
        // Defect: today, progress and delay showed the task buttons beside a typed pair; tapping "plan" turned "build, 0.4" into
        // "build, 0.4, plan", and the hint was "[task id, share from 0 to 1]".
        // Fix: the typed box stays and the buttons go; the hint says it in words.
        const folder = await makeToolProject(page, `Pairs ${size.name}`, "gantt");
        await openTool(folder);
        const progress = eventOf(2, 2);
        await progress.getByText(/^Share done/).first().waitFor({timeout: SEEN_LIMIT_MS});
        // round 14: each place of the pair has a box of its own kind (a task choice, a number), so no typed line is left
        for (const [animation, number] of [[2, 1], [2, 2], [4, 1]]) {
          assert.equal(await typedBox(eventOf(animation, number)).count(), 0, `animation ${animation} action ${number}: no typed line`);
          assert.equal(await targetButtons(eventOf(animation, number)).count(), 0, `animation ${animation} action ${number}: no task button`);
        }
        await eventOf(4, 1).getByText(/^Days longer/).first().waitFor({timeout: SEEN_LIMIT_MS});
        await eventOf(2, 1).getByText(/^Day\b/).first().waitFor({timeout: SEEN_LIMIT_MS});
        await shot("gantt-pairs");
      });

      test("renaming a box, a person or a task follows into the arrows, lines, waits and actions that name it defect", async () => {
        // Defect: renaming the box "check" to "decide" changed the actions but not the arrows, and the picture failed with
        // "Referenced shape does not exist: check"; the same for a person's lines and a task's waits.
        // Fix: every box that is a choice from the renamed list follows, and an arrow's own name ("start->check") in the actions.
        const flowchart = await makeToolProject(page, `Rename ${size.name}`, "flowchart");
        await openTool(flowchart);
        await showPanel("View");
        await page.locator("iframe[title='Scene page']").waitFor({state: "attached", timeout: DRAWN_LIMIT_MS});
        await markPicture();
        await showPart("Tool");
        const saved = waitForSave(page, (scene) => scene.data.nodes[1].id === "decide");
        const previewed = waitForPreview(page, (scene) => scene.data.nodes[1].id === "decide");
        await openMore(details, 1).fill("decide");
        const scene = await saved;
        assert.deepEqual(edgeIds(scene), ["start->decide", "decide->session", "decide->retry", "retry->start"]);
        assert.deepEqual(eventTargets(scene), [[["start", "start->decide", "decide"]],
                                               [["decide->session", "session", "decide->retry", "retry", "retry->start"]],
                                               [["start->decide", "decide->session"]]]);
        assert.notEqual((await previewed).timeline, null);
        assert.equal(await waitForNewPicture(), "drawn", "the picture is drawn, not blank");
        await showPart("Tool");

        const dialogue = await makeToolProject(page, `Person ${size.name}`, "dialogue");
        await openTool(dialogue);
        const personSaved = waitForSave(page, (changed) => changed.data.characters[0].id === "maria");
        await openMore(details, 0).fill("maria");
        const person = await personSaved;
        assert.deepEqual(person.data.lines.map((line) => line.by), ["maria", "sam"]);
        assert.deepEqual(person.animations[0].events[0].targets, ["maria", "sam"]);

        const gantt = await makeToolProject(page, `Task ${size.name}`, "gantt");
        await openTool(gantt);
        const taskSaved = waitForSave(page, (changed) => changed.data.tasks[1].id === "make");
        await openMore(details, 1).fill("make");
        const task = await taskSaved;
        assert.deepEqual(task.data.tasks.map((item) => item.after), [undefined, ["plan"], ["make"]], "ship now waits for make");
        assert.deepEqual(task.animations[1].events.map((event) => event.targets), [[4], ["make", 0.4]], "a typed pair's task follows, its number stays");
      });

      test("switching a funnel to a pyramid drops the pour and no longer offers it defect", async () => {
        // Defect: with "Funnel or pyramid" set to pyramid, animation 2 kept `pour` and the picture said "pour needs a funnel whose
        // every level has a value"; the action select still offered pour.
        // Fix: the funnel's choice is named by the contract (`kind_field`) and `pour` is for a funnel only.
        const folder = await makeToolProject(page, `Shape ${size.name}`, "funnel");
        await openTool(folder);
        const pourSelect = eventOf(2, 1).getByRole("combobox");
        assert.deepEqual((await optionList(pourSelect)).map(([value]) => value), ["show", "highlight", "pour"]);
        const saved = waitForSave(page, (scene) => scene.data.shape === "pyramid");
        await details.getByLabel("Funnel or pyramid", {exact: true}).selectOption("pyramid");
        const scene = await saved;
        assert.deepEqual(scene.animations.flatMap((animation) => animation.events.map((event) => event.action)), ["show", "highlight"], "pour is gone");
        await showPanel("View");
        assert.equal(await page.getByRole("alert").count(), 0, "no sentence about pour");
        await showPart("Tool");
        assert.deepEqual((await optionList(eventOf(3, 1).getByRole("combobox"))).map(([value]) => value), ["show", "highlight"]);
      });

      test("a new level, task or box starts with a name and a number, and a level takes no negative number defect", async () => {
        // Defect: "+ Add" gave a level with no name and no number (the whole picture went blank with "pour needs a funnel whose every
        // level has a value"), a task with no name and a box with no text; -20 was taken as a level's number.
        // Fix: a name is needed (minLength 1) and a new item copies the example's name and number; a number is 0 or more.
        const funnel = await makeToolProject(page, `Level ${size.name}`, "funnel");
        await openTool(funnel);
        await showPanel("View");
        await page.locator("iframe[title='Scene page']").waitFor({state: "attached", timeout: DRAWN_LIMIT_MS});
        await markPicture();
        await showPart("Tool");
        const saved = waitForSave(page, (scene) => scene.data.levels.length === 4);
        await details.getByRole("button", {name: "Add Levels from top to bottom", exact: true}).click();
        assert.deepEqual((await saved).data.levels[3], {id: "level", name: "Paid 2", value: 27});     // round 8: the example's name with a number, as no two levels show one name; round 14: its number goes on from the narrowing (1000, 300, 90, 27)
        assert.equal(await waitForNewPicture(), "drawn", "pour works with the new level");
        await showPart("Tool");
        const number = details.getByLabel("Number of the level", {exact: true}).nth(3);
        await details.getByText("0 or more", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
        await number.fill("-20");
        assert.equal(await number.getAttribute("aria-invalid"), "true", "-20 is red");
        const gantt = await makeToolProject(page, `Add task ${size.name}`, "gantt");
        await openTool(gantt);
        const taskSaved = waitForSave(page, (scene) => scene.data.tasks.length === 4);
        await details.getByRole("button", {name: "Add Tasks of the plan", exact: true}).click();
        assert.deepEqual((await taskSaved).data.tasks[3], {id: "task", name: "Ship 2", start: 7, length: 1});
        const flowchart = await makeToolProject(page, `Add box ${size.name}`, "flowchart");
        await openTool(flowchart);
        const boxSaved = waitForSave(page, (scene) => scene.data.nodes.length === 5);
        await details.getByRole("button", {name: "Add Boxes of the chart", exact: true}).click();
        assert.deepEqual((await boxSaved).data.nodes[4], {id: "node", label: "Show error 2"});
        const text = details.getByLabel("Text in the box", {exact: true}).nth(4);
        await text.fill("");
        assert.equal(await text.getAttribute("aria-invalid"), "true", "an emptied text is red");
      });

      test("a length of 0 and a task that runs past the timeline turn red and say what is wanted defect", async () => {
        // Defect: 0 in "How long it takes" stayed normal with no range beside the label, and a start of 8 with a length of 5 in a
        // timeline of 10 days was told only after the picture failed.
        // Fix: "more than 0" is read like a least number, and a page-only `fits_in` turns the length red when it runs past.
        const folder = await makeToolProject(page, `Length ${size.name}`, "gantt");
        await openTool(folder);
        const length = details.getByLabel("How long it takes", {exact: true}).nth(1);
        await details.getByText("more than 0", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.notEqual(await length.getAttribute("aria-invalid"), "true");
        // Defect: a 0 typed here jumped back to the old number, so 0.5 could not be typed. Fix: the box takes the old number only when it changes.
        await length.fill("");
        await length.pressSequentially("0.5");
        assert.equal(await length.inputValue(), "0.5", "a number that starts with 0 can be typed");
        await length.fill("0");
        await length.blur();                     // while the cursor is in the box a 0 may still become 0.5
        assert.equal(await length.getAttribute("aria-invalid"), "true", "0 is red");
        await length.fill("5");
        assert.notEqual(await length.getAttribute("aria-invalid"), "true", "5 days from day 2 fit in 10");
        const hint = details.getByText("In the timeline's unit, and the task must end by the last day", {exact: true}).nth(1);
        await hint.waitFor({timeout: SEEN_LIMIT_MS});
        await details.getByLabel("When it starts", {exact: true}).nth(1).fill("8");
        assert.equal(await length.getAttribute("aria-invalid"), "true", "8 + 5 runs past 10");
        await expectRed(hint, "the hint of a task that runs past the timeline");
        await shot("gantt-length");
      });

      test("colour and shape choices read in words and the saved value stays the contract's defect", async () => {
        // Defect: "Colour of the box" offered primary, secondary, success, warning, muted and "Shape of the box" offered io.
        // Fix: each option has a plain label next to the saved value (`enum_titles`).
        const folder = await makeToolProject(page, `Words ${size.name}`, "flowchart");
        await openTool(folder);
        const shape = details.getByLabel("Shape of the box", {exact: true}).first();
        assert.deepEqual(await optionList(shape), [["", "As the tool draws it"], ["start", "Start (rounded)"], ["step", "Step (box)"],
                                                   ["decision", "Decision (diamond)"], ["io", "Input or output (slanted)"], ["end", "End (rounded)"]]);
        // a colour is a row of swatches in the look's own colours, each named in words
        const colour = details.getByRole("radiogroup", {name: "Colour of the box", exact: true}).first();
        assert.deepEqual(await colour.getByRole("radio").evaluateAll((list) => list.map((swatch) => swatch.getAttribute("aria-label"))),
                         ["Automatic (the default)", "Main colour", "Second colour", "Green", "Orange", "Quiet grey", "Red", "A colour of my own"]);
        const saved = waitForSave(page, (scene) => scene.data.nodes[0].shape === "io");
        await shape.selectOption({label: "Input or output (slanted)"});
        assert.equal((await saved).data.nodes[0].shape, "io");
        await shot("choice-words");
      });

      test("a target button shows the text of its box, and its name is in the tooltip defect", async () => {
        // Defect: the funnel's `show` offered visit, cart and paid, the flowchart's boxes start, check, session and retry.
        // Fix: the contract names the field that holds an item's shown text (`shown_text`); the id stays in the tooltip.
        const funnel = await makeToolProject(page, `Buttons ${size.name}`, "funnel");
        await openTool(funnel);
        const highlight = eventOf(3, 1);
        await targetButtons(highlight).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await targetButtons(highlight).evaluateAll((list) => list.map((button) => [button.textContent, button.title])),
                         [["Visited", "visit"], ["Added to cart", "cart"], ["Paid", "paid"]]);
        assert.equal(await highlight.getByRole("button", {name: "Added to cart", exact: true}).getAttribute("aria-pressed"), "true");
        const flowchart = await makeToolProject(page, `Boxes ${size.name}`, "flowchart");
        await openTool(flowchart);
        const show = eventOf(1, 1);
        await targetButtons(show).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await targetButtons(show).evaluateAll((list) => list.slice(0, 4).map((button) => button.textContent)),
                         ["User submits form", "Password correct?", "Create session", "Show error"]);
        await shot("button-text");
      });
    });
  }
});
