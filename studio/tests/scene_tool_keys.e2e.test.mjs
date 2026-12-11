// The tools critic's round 7 fixes (gauge, git history, globe, graph walk), each checked in a real browser at 1280 px and on a
// 375 px phone with touch: a line, an arc, a commit and a branch name are chosen from the scene's own boxes, places, commits and
// branches; a renamed branch follows into the commits and the actions; an action offers only the ids it can name and a pair of ids
// is two labelled choices that keep their order; a page error clears when the content is fixed; the gauge shows only the fields and
// actions of its kind; a new name starts marked. Screenshots go to temp/scene-tool-keys/.
// Run: node --test --test-timeout=900000 studio/tests/scene_tool_keys.e2e.test.mjs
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
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-tool-keys");
const READY_LIMIT_MS = 180000;          // the server imports d2v first: 37 s measured on a busy Mac
const SEEN_LIMIT_MS = 15000;            // a part that is already on the page shows within this
const SAVE_LIMIT_MS = 30000;            // the page saves half a second after the last change
const PREVIEW_LIMIT_MS = 60000;         // the page asks d2v to build the scene's timeline half a second after the last change
const DRAWN_LIMIT_MS = 30000;           // the tool's page draws the scene after its timeline is built
const GONE_LIMIT_MS = 20000;            // a sentence about a fault goes this long after the fault is fixed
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-keys-"));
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

const eventTargets = (scene) => scene.animations.map((animation) => animation.events.map((event) => event.targets));

describe("the round 7 tool fixes", () => {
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

      before(async () => {
        context = await browser.newContext(size.options);
        page = await context.newPage();
        page.on("pageerror", (error) => { throw error; });
        details = page.getByRole("complementary", {name: "Scene details"});
        await logIn(page);
      });

      after(async () => context?.close());

      test("a graph walk's line, a globe's arc and a commit's branch and parent are chosen from the scene's own parts defect", async () => {
        // Defect: "+ Add" under "Lines between nodes" gave a line with two empty text boxes and the picture said "Referenced shape does
        // not exist"; a new arc said "names a place the globe does not have"; a new commit had an empty branch ("the git history has no
        // branch") and its parents were typed names.
        // Fix: the ends of a line and an arc, a commit's branch and its parents are choices from the scene's own nodes, places,
        // branches and commits (`choose_from`); a new item starts with ones that exist.
        const walk = await makeToolProject(page, `Walk ${size.name}`, "graph_walk");
        await openDrawn(walk);
        const saved = waitForSave(page, (scene) => scene.data.edges.length === 3);
        const previewed = waitForPreview(page, (scene) => scene.data.edges.length === 3);
        await details.getByRole("button", {name: "Add Lines between nodes", exact: true}).click();
        const line = (await saved).data.edges[2];
        assert.deepEqual([line.from, line.to], ["b", "a"], "a new line joins two nodes no other line joins (a to b and a to c are taken)");
        assert.notEqual((await previewed).timeline, null, "d2v builds the scene with the new line");
        const ends = details.getByLabel("Line ends at", {exact: true}).nth(2);
        assert.equal(await ends.evaluate((element) => element.tagName), "SELECT", "the end of a line is a choice");
        assert.deepEqual((await optionList(ends)).map(([, text]) => text), ["A", "B", "C"], "each node by the text in it");
        assert.equal(await waitForNewPicture(), "drawn", "the walk draws with the new line");
        await showPart("Tool");

        const globe = await makeToolProject(page, `Globe ${size.name}`, "globe");
        await openDrawn(globe);
        const arcSaved = waitForSave(page, (scene) => scene.data.arcs.length === 2);
        const arcPreviewed = waitForPreview(page, (scene) => scene.data.arcs.length === 2);
        await details.getByRole("button", {name: "Add Arcs between places", exact: true}).click();
        const arc = (await arcSaved).data.arcs[1];
        assert.deepEqual([arc.from, arc.to], ["tyo", "fra"], "a new arc joins two places no other arc joins (fra to tyo is taken)");
        assert.notEqual((await arcPreviewed).timeline, null);
        const arcEnds = details.getByLabel("Arc ends at", {exact: true}).nth(1);
        assert.equal(await arcEnds.evaluate((element) => element.tagName), "SELECT");
        assert.deepEqual((await optionList(arcEnds)).map(([, text]) => text), ["Frankfurt", "Tokyo"]);
        assert.equal(await waitForNewPicture(), "drawn", "the globe draws with the new arc");
        await showPart("Tool");

        const history = await makeToolProject(page, `History ${size.name}`, "git_history");
        await openDrawn(history);
        const commitSaved = waitForSave(page, (scene) => scene.data.commits.length === 6);
        const commitPreviewed = waitForPreview(page, (scene) => scene.data.commits.length === 6);
        await details.getByRole("button", {name: "Add Commits in order", exact: true}).click();
        assert.deepEqual((await commitSaved).data.commits[5], {id: "commit", branch: "main", message: "keep both names 2"},
                         "a new commit is on the first branch and takes the example's message with a number, as no two commits show one message");
        assert.notEqual((await commitPreviewed).timeline, null, "d2v builds the history with the new commit");
        const branchSelect = details.getByLabel("Branch it is on", {exact: true}).nth(5);
        assert.equal(await branchSelect.evaluate((element) => element.tagName), "SELECT", "a commit's branch is a choice");
        assert.deepEqual((await optionList(branchSelect)).map(([value]) => value), ["main", "search", "tidy-up"]);
        assert.equal(await waitForNewPicture(), "drawn", "the history draws with the new commit");
        await showPart("Tool");
        const parentSaved = waitForSave(page, (scene) => (scene.data.commits[3].parents || []).length === 1);
        await details.getByRole("button", {name: "Add Commits it follows", exact: true}).nth(3).click();
        assert.deepEqual((await parentSaved).data.commits[3].parents, ["c1"], "a new parent is a commit that exists");
        const parentSelect = details.getByLabel("Commits it follows 1", {exact: true}).nth(2);       // the parents of c2 and c3 come first, then the new one of c4
        assert.equal(await parentSelect.evaluate((element) => element.tagName), "SELECT", "a parent is a choice of the commits");
        assert.deepEqual((await optionList(parentSelect)).map(([, text]) => text),
                         ["first page", "add search box", "rename menu", "rename menu again", "keep both names", "keep both names 2"],
                         "the new commit's message differs from the one it copied (round 8: a new item never shows a text another item shows)");
        await shot("choices-from-the-scene");
        await expectNoSidewaysOverflow(page, "the history's commits");
      });

      test("renaming a branch follows into the commits that are on it and into the actions that name it defect", async () => {
        // Defect: renaming the branch "search" to "feature" left commits 2, 4 and 5 on "search", marked the action "search" as
        // "(missing)" and the picture said "the git history has no branch search".
        // Fix: `choose_from` can name a list of plain values (`branches[]`), and a rename of one value follows into every box that
        // chooses from it and into the actions' targets.
        const folder = await makeToolProject(page, `Branch ${size.name}`, "git_history");
        await openDrawn(folder);
        const saved = waitForSave(page, (scene) => scene.data.branches[1] === "feature");
        const previewed = waitForPreview(page, (scene) => scene.data.branches[1] === "feature");
        await details.getByLabel("Names of the branches 2", {exact: true}).fill("feature");
        const scene = await saved;
        assert.deepEqual(scene.data.commits.map((commit) => commit.branch), ["main", "feature", "tidy-up", "feature", "feature"]);
        assert.deepEqual(eventTargets(scene), [[["c1"], ["main", "c1"], ["feature", "c1"], ["c1"]], [["c2"], ["main", "c2"]],
                                               [["c3", "c4"], ["c4", "c3"]], [["c5"], ["c5"]]]);
        assert.notEqual((await previewed).timeline, null, "d2v builds the history with the new name");
        assert.equal(await waitForNewPicture(), "drawn", "the picture is drawn, not blank");
        await showPart("Tool");
        assert.equal(await details.getByRole("button", {name: /\(missing\)/}).count(), 0, "no action names a branch that is gone");
        const branchSelect = details.getByLabel("Branch it is on", {exact: true}).nth(1);
        assert.equal(await branchSelect.inputValue(), "feature");
      });

      test("a page error goes when the content is fixed and a long word in it wraps defect", async () => {
        // Defect: after the content that broke the picture was put back, "This scene cannot be drawn: ..." stayed over the right
        // picture (the frame never reloaded), and a long class name in it ran past the note's edge on a phone.
        // Fix: the note is cleared as soon as the newest build is the one the page drew, and the note wraps long words.
        const gantt = await makeToolProject(page, `Past ${size.name}`, "gantt");
        await openTool(gantt);
        const frame = page.frameLocator("iframe[title='Scene page']");
        await showPanel("View");
        await frame.getByText("Ship", {exact: true}).waitFor({timeout: DRAWN_LIMIT_MS});
        await showPart("Tool");
        const broken = waitForSave(page, (scene) => scene.data.tasks[1].start === 8);
        await details.getByLabel("When it starts", {exact: true}).nth(1).fill("8");
        await broken;
        await showPanel("View");
        const note = page.getByRole("alert");
        await note.waitFor({timeout: PREVIEW_LIMIT_MS});
        assert.match(await note.innerText(), /^This scene cannot be drawn: Build runs from day 8 to 13/);
        await showPart("Tool");
        const fixedPreview = waitForPreview(page, (scene) => scene.data.tasks[1].start === 2);
        await details.getByLabel("When it starts", {exact: true}).nth(1).fill("2");
        assert.notEqual((await fixedPreview).timeline, null, "d2v builds the fixed scene");
        await showPanel("View");
        await note.waitFor({state: "detached", timeout: GONE_LIMIT_MS});
        assert.equal(await page.locator("[data-testid=frame]").getAttribute("data-page-state"), "drawn");
        await showPart("Scene");
        assert.equal(await details.getByText("This scene cannot be drawn", {exact: false}).count(), 0, "the Problems list holds no sentence about it");

        const walk = await makeToolProject(page, `Long word ${size.name}`, "graph_walk", (scene) => {
          scene.data.edges.push({from: "a", to: "nobody_at_all"});
          return scene;
        });
        await openProject(page, walk);
        await showPanel("View");
        const wordNote = page.getByRole("alert");
        await wordNote.waitFor({timeout: PREVIEW_LIMIT_MS});
        assert.match(await wordNote.innerText(), /^This scene cannot be drawn: org\.eclipse\.elk\.graph\.json\.JsonImportException/);
        const overflow = await wordNote.evaluate((element) => element.scrollWidth - element.clientWidth);
        assert.ok(overflow <= 1, `the note holds its long word: ${overflow} px too wide`);
        await shot("long-word");
      });

      test("a pair of ids is two labelled choices that keep the contract's order, not the order of clicks defect", async () => {
        // Defect: a `branch` action showed one row of buttons, the commit and the branch, in the order they were clicked; pressing
        // main off and on again saved the pair as [c1, main] and the picture said "the git history has no branch c1".
        // Fix: the contract names each place of the pair (`target_slots`: "Branch", "Starts on"); the form shows one choice for
        // each and saves the pair in the contract's order.
        const folder = await makeToolProject(page, `Pairs ${size.name}`, "git_history");
        await openTool(folder);
        const branch = eventOf(1, 2);
        const place = (event, title, number, animation) => event.getByLabel(`${title} of action ${number} of animation ${animation}`, {exact: true});
        await place(branch, "Branch", 2, 1).waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await targetButtons(branch).count(), 0, "no row of buttons for a pair");
        assert.equal(await typedBox(branch).count(), 0, "no typed box for a pair");
        assert.deepEqual((await optionList(place(branch, "Branch", 2, 1))).map(([value]) => value), ["main", "search", "tidy-up"]);
        assert.deepEqual((await optionList(place(branch, "Starts on", 2, 1))).map(([, text]) => text),
                         ["first page", "add search box", "rename menu", "rename menu again", "keep both names"]);
        assert.equal(await place(branch, "Branch", 2, 1).inputValue(), "main");
        assert.equal(await place(branch, "Starts on", 2, 1).inputValue(), "c1");
        let saved = waitForSave(page, (scene) => scene.animations[0].events[1].targets.join() === "main,c2");
        await place(branch, "Starts on", 2, 1).selectOption("c2");
        assert.deepEqual((await saved).animations[0].events[1].targets, ["main", "c2"]);
        saved = waitForSave(page, (scene) => scene.animations[0].events[1].targets.join() === "tidy-up,c2");
        await place(branch, "Branch", 2, 1).selectOption("tidy-up");
        assert.deepEqual((await saved).animations[0].events[1].targets, ["tidy-up", "c2"], "the branch comes first whatever was chosen first");

        const conflict = eventOf(3, 2);
        assert.equal(await place(conflict, "Merged into", 2, 3).inputValue(), "c4");
        assert.equal(await place(conflict, "Merged", 2, 3).inputValue(), "c3");
        saved = waitForSave(page, (scene) => scene.animations[2].events[1].targets.join() === "c4,c5");
        await place(conflict, "Merged", 2, 3).selectOption("c5");
        assert.deepEqual((await saved).animations[2].events[1].targets, ["c4", "c5"]);
        const forward = eventOf(2, 2);
        assert.equal(await place(forward, "Moves to", 2, 2).inputValue(), "c2");

        await details.getByRole("button", {name: "Add action to animation 4", exact: true}).click();
        saved = waitForSave(page, (scene) => scene.animations[3].events[2].action === "branch");
        await eventOf(4, 3).getByRole("combobox").first().selectOption("branch");
        assert.deepEqual((await saved).animations[3].events[2].targets, ["main", "c1"], "a new pair starts with the first branch and the first commit");
        await shot("pair-slots");
        await expectNoSidewaysOverflow(page, "the pair choices");

        const swapped = await makeToolProject(page, `Swapped ${size.name}`, "git_history", (scene) => {
          scene.animations[0].events[1].targets = ["c1", "main"];
          return scene;
        });
        await openTool(swapped);
        const wrong = eventOf(1, 2);
        assert.equal(await place(wrong, "Branch", 2, 1).inputValue(), "c1", "the wrong id stays chosen, marked");
        assert.deepEqual((await optionList(place(wrong, "Branch", 2, 1))).map(([, text]) => text)[0], "c1 (not in the list)");
        saved = waitForSave(page, (scene) => scene.animations[0].events[1].targets[0] === "main");
        await place(wrong, "Branch", 2, 1).selectOption("main");
        assert.equal((await saved).animations[0].events[1].targets[0], "main");
        saved = waitForSave(page, (scene) => scene.animations[0].events[1].targets.join() === "main,c1");
        await place(wrong, "Starts on", 2, 1).selectOption("c1");
        assert.deepEqual((await saved).animations[0].events[1].targets, ["main", "c1"], "both places chosen again: the pair is right");
      });

      test("an action offers only the ids of its kind, takes one where the page reads one and shows no typed box beside them defect", async () => {
        // Defect: the graph walk's `visit` showed five buttons (nodes and lines) and a typed box "[node id]"; `explore` offered the
        // nodes; the history's `head` the branch names beside the commits; the globe's `turn` took two places and offered the arcs.
        // Fix: each action names the kind of id it takes (`target_ids`) and how many (`max_targets`); words, not brackets.
        const walk = await makeToolProject(page, `Visit ${size.name}`, "graph_walk");
        await openTool(walk);
        const visit = eventOf(2, 1);
        await targetButtons(visit).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await buttonTexts(visit), ["A", "B", "C"], "only the nodes, each by its text");
        assert.equal(await typedBox(visit).count(), 0, "no typed box beside the buttons");
        assert.equal(await visit.getByText("[node id]", {exact: true}).count(), 0, "no bracket words");
        const saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.join() === "b");
        await visit.getByRole("button", {name: "B", exact: true}).click();
        assert.deepEqual((await saved).animations[1].events[0].targets, ["b"], "one node: the second choice replaces the first");
        assert.deepEqual(await buttonTexts(eventOf(2, 2)), ["A", "B", "C"], "frontier: nodes only");
        assert.deepEqual(await targetButtons(eventOf(3, 1)).evaluateAll((list) => list.map((button) => button.textContent)), ["A → B", "A → C"], "explore: lines only, each by the two nodes it joins");
        assert.deepEqual(await buttonTexts(eventOf(1, 1)), ["A", "B", "C", "A → B", "A → C"], "show may name a node or a line");
        await shot("walk-targets");

        const history = await makeToolProject(page, `Head ${size.name}`, "git_history");
        await openTool(history);
        const head = eventOf(1, 4);
        await targetButtons(head).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await buttonTexts(head), ["first page", "add search box", "rename menu", "rename menu again", "keep both names"],
                         "commits only, each by its message, no branch name");
        assert.equal(await typedBox(head).count(), 0);
        const headSaved = waitForSave(page, (scene) => scene.animations[0].events[3].targets.join() === "c2");
        await head.getByRole("button", {name: "add search box", exact: true}).click();
        assert.deepEqual((await headSaved).animations[0].events[3].targets, ["c2"], "HEAD stands on one commit");
        assert.deepEqual(await targetButtons(eventOf(1, 1)).evaluateAll((list) => list.map((button) => button.title)), ["c1", "c2", "c3", "c4", "c5"],
                         "show offers the commits, the ids in the tooltips");

        const globe = await makeToolProject(page, `Turn ${size.name}`, "globe");
        await openTool(globe);
        const turn = eventOf(2, 1);
        await targetButtons(turn).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await buttonTexts(turn), ["Frankfurt", "Tokyo"], "places only, each by its name");
        const turnSaved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.join() === "fra");
        await turn.getByRole("button", {name: "Frankfurt", exact: true}).click();
        assert.deepEqual((await turnSaved).animations[1].events[0].targets, ["fra"], "the globe turns to one place");
        assert.deepEqual(await buttonTexts(eventOf(1, 1)), ["Frankfurt", "Tokyo"], "mark: places only");
        assert.deepEqual(await buttonTexts(eventOf(2, 2)), ["flight"], "arc: the arc, by its id");
        assert.equal(await typedBox(turn).count(), 0);
        await shot("globe-targets");
        await expectNoSidewaysOverflow(page, "the globe's actions");
      });

      test("a gauge shows only the fields and actions of its kind, and bars with no bar is refused in words defect", async () => {
        // Defect: choosing "bars" dimmed the picture and said "Cannot read properties of undefined (reading 'length')"; the coloured
        // zones still showed for bars, "Bars that fill up" for a dial, and `highlight` (bars only) was offered on a dial.
        // Fix: `shown_for` on the zones and the bars, `for_kinds` on highlight, and an `allOf` pair that wants at least one bar.
        const folder = await makeToolProject(page, `Gauge ${size.name}`, "gauge");
        await openTool(folder);
        const actionOptions = async () => (await optionList(eventOf(1, 1).getByRole("combobox").first())).map(([value]) => value);
        assert.deepEqual(await actionOptions(), ["show", "set"], "a dial has no highlight");
        const listOf = (title) => details.getByRole("button", {name: `Add ${title}`, exact: true});     // a list is there when its Add button is
        assert.equal(await listOf("Coloured zones of the dial").count(), 1, "a dial shows its zones");
        assert.equal(await listOf("Bars that fill up").count(), 0, "and no bars");
        // a colour is a row of swatches in the look's own colours, each named in words
        const zoneColour = details.getByRole("radiogroup", {name: "Colour of the zone", exact: true}).first();
        assert.deepEqual(await zoneColour.getByRole("radio").evaluateAll((list) => list.map((swatch) => swatch.getAttribute("aria-label"))),
                         ["Main colour", "Second colour", "Green", "Orange", "Quiet grey", "Red", "A colour of my own"], "colours in words");
        const setEvent = eventOf(1, 2);
        const needle = setEvent.getByLabel(/^Needle value of /);     // each place of the action has a box of its own
        await needle.waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await needle.inputValue(), "35");
        await shot("gauge-dial");

        const previewed = waitForPreview(page, (scene) => scene.data.kind === "bars");
        await details.getByLabel("Dial or bars", {exact: true}).selectOption("bars");
        assert.equal((await previewed).timeline, null, "d2v refuses bars with no bar, before the page runs");
        await showPanel("View");
        const note = page.getByRole("alert");
        await note.waitFor({timeout: PREVIEW_LIMIT_MS});
        assert.equal(await note.innerText(), "Cannot show this scene yet: Bars that fill up is needed");
        await showPart("Tool");
        assert.equal(await listOf("Coloured zones of the dial").count(), 0, "bars show no zones");
        assert.equal(await listOf("Bars that fill up").count(), 1, "bars show the bars");
        assert.deepEqual(await actionOptions(), ["show", "set", "highlight"], "bars offer highlight");

        const barSaved = waitForSave(page, (scene) => (scene.data.bars || []).length === 1);
        await details.getByRole("button", {name: "Add Bars that fill up", exact: true}).click();
        assert.deepEqual((await barSaved).data.bars, [{id: "bar", label: "Bar 1"}], "a new bar starts with a numbered name");
        const name = details.getByLabel("Name of the bar", {exact: true});
        assert.notEqual(await name.getAttribute("aria-invalid"), "true", "a bar with its name is not red");
        assert.equal(await details.getByRole("button", {name: "Remove Bars that fill up 1", exact: true}).count(), 0, "the last bar cannot be removed");
        const named = waitForSave(page, (scene) => scene.data.bars[0].label === "Disk");
        const drawn = waitForPreview(page, (scene) => (scene.data.bars || [])[0]?.label === "Disk");
        await name.fill("Disk");
        await named;
        assert.notEqual((await drawn).timeline, null, "d2v builds the bars");
        await shot("gauge-bars");

        const barsFolder = await makeToolProject(page, `Bars ${size.name}`, "gauge", (scene) => {
          scene.data = {kind: "bars", min: 0, max: 100, unit: "%", bars: [{id: "disk", label: "Disk"}, {id: "net", label: "Network"}]};
          scene.animations = [{words: "", mood: "calm", events: [{action: "show"}, {action: "set", targets: ["disk", 35]}]},
                         {words: "", mood: "calm", events: [{action: "highlight", targets: ["net"]}]}];
          return scene;
        });
        await openTool(barsFolder);
        const barSet = eventOf(1, 2);
        await barSet.getByLabel(/^Bar value of /).waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await barSet.getByLabel(/^Bar value of /).inputValue(), "35");
        assert.equal(await barSet.getByLabel(/^Bar of /).inputValue(), "disk", "the bar is chosen from the scene's bars");
        assert.equal(await targetButtons(barSet).count(), 0, "a pair: no bar button");
        assert.deepEqual(await buttonTexts(eventOf(2, 1)), ["Disk", "Network"], "highlight offers the bars by their names");
        const highlighted = waitForSave(page, (scene) => scene.animations[1].events[0].targets.join() === "net,disk");
        await eventOf(2, 1).getByRole("button", {name: "Disk", exact: true}).click();
        assert.deepEqual((await highlighted).animations[1].events[0].targets, ["net", "disk"]);
        const backToDial = waitForSave(page, (scene) => scene.data.kind === "dial");
        await details.getByLabel("Dial or bars", {exact: true}).selectOption("dial");
        assert.deepEqual((await backToDial).animations.flatMap((animation) => animation.events.map((event) => event.action)), ["show", "set"], "highlight goes with the bars");
      });

      test("a new place, node or commit starts with a name and a new bar starts red defect", async () => {
        // Defect: a new place, node, commit and bar had an empty name that was not marked (a bar's "Name of the bar" showed 0/24 and
        // nothing red); an emptied name was not red either.
        // Fix: `minLength: 1` on each name: a new item copies the example's name where the example holds one, and an empty name is red.
        const globe = await makeToolProject(page, `Place ${size.name}`, "globe");
        await openTool(globe);
        const placeSaved = waitForSave(page, (scene) => scene.data.places.length === 3);
        await details.getByRole("button", {name: "Add Places on the globe", exact: true}).click();
        assert.equal((await placeSaved).data.places[2].label, "Tokyo 2", "a place starts with the example's name and a number, as no two places show one name");
        const placeName = details.getByLabel("Name of the place", {exact: true}).nth(2);
        await placeName.fill("");
        assert.equal(await placeName.getAttribute("aria-invalid"), "true", "an emptied place name is red");

        const walk = await makeToolProject(page, `Node ${size.name}`, "graph_walk");
        await openTool(walk);
        const nodeSaved = waitForSave(page, (scene) => scene.data.nodes.length === 4);
        await details.getByRole("button", {name: "Add Nodes of the graph", exact: true}).click();
        assert.deepEqual((await nodeSaved).data.nodes[3], {id: "node", label: "C 2"});     // round 8: the example's text with a number, as no two nodes show one text
        const nodeText = details.getByLabel("Text in the node", {exact: true}).nth(3);
        await nodeText.fill("");
        assert.equal(await nodeText.getAttribute("aria-invalid"), "true", "an emptied node text is red");

        const history = await makeToolProject(page, `Message ${size.name}`, "git_history");
        await openTool(history);
        const message = details.getByLabel("Commit message", {exact: true}).first();
        await message.fill("");
        assert.equal(await message.getAttribute("aria-invalid"), "true", "an emptied commit message is red");
        await shot("names-marked");
      });

      test("the ends of a state machine's move and an isometric link, and a venn item's circles are chosen from the scene's parts defect", async () => {
        // Defect (round 7 sweep): "+ Add" under "Moves between states" and "Links between tiles" gave two empty text boxes, and the
        // picture failed on the part that does not exist; a venn item's circles were typed names.
        // Fix: `choose_from` on the ends and on the circles of an item; a new one starts with parts that exist.
        const machine = await makeToolProject(page, `Machine ${size.name}`, "state_machine");
        await openTool(machine);
        const moveSaved = waitForSave(page, (scene) => scene.data.transitions.length === 3);
        await details.getByRole("button", {name: "Add Moves between states", exact: true}).click();
        const move = (await moveSaved).data.transitions[2];
        assert.deepEqual([move.from, move.to], ["new", "shipped"], "a new move joins two states no other move joins");
        const moveEnd = details.getByLabel("Move ends at", {exact: true}).nth(2);
        assert.equal(await moveEnd.evaluate((element) => element.tagName), "SELECT", "the end of a move is a choice");
        assert.deepEqual((await optionList(moveEnd)).map(([, text]) => text), ["New", "Paid", "Shipped"], "each state by its name");

        const iso = await makeToolProject(page, `Iso ${size.name}`, "isometric");
        await openTool(iso);
        const linkSaved = waitForSave(page, (scene) => scene.data.links.length === 2);
        await details.getByRole("button", {name: "Add Links between tiles", exact: true}).click();
        const link = (await linkSaved).data.links[1];
        assert.deepEqual([link.from, link.to], ["server", "laptop"], "a new link joins two tiles no other link joins");
        assert.equal(await details.getByLabel("Link ends at", {exact: true}).nth(1).evaluate((element) => element.tagName), "SELECT");

        const venn = await makeToolProject(page, `Venn ${size.name}`, "venn");
        await openTool(venn);
        const circleSaved = waitForSave(page, (scene) => scene.data.items[0].in.length === 2);
        await details.getByRole("button", {name: "Add Circles it belongs to", exact: true}).first().click();
        assert.deepEqual((await circleSaved).data.items[0].in, ["cats", "dogs"], "a new circle is one the item is not in yet");
        assert.equal(await details.getByLabel("Circles it belongs to 2", {exact: true}).first().evaluate((element) => element.tagName), "SELECT");
        await shot("sweep-choices");
        await expectNoSidewaysOverflow(page, "the sweep's choices");
      });

      test("a button shows the text of its part: the nodes, the commits' messages, the places' names and the bars' names defect", async () => {
        // Defect: the graph walk's node "D" showed as the button "node", the commits as "c1" to "c5", the places as "fra" and "tyo".
        // Fix: `shown_text` on the four tools' lists.
        const choices = (name) => model.collectTargetChoices(findTool(name), findTool(name).example.data).map((choice) => [choice.label, choice.title]);
        assert.deepEqual(choices("graph_walk").slice(0, 3), [["A", "a"], ["B", "b"], ["C", "c"]]);
        assert.deepEqual(choices("globe").slice(0, 2), [["Frankfurt", "fra"], ["Tokyo", "tyo"]]);
        assert.deepEqual(choices("git_history").slice(0, 2), [["first page", "c1"], ["add search box", "c2"]]);
        const bars = {kind: "bars", bars: [{id: "disk", label: "Disk"}]};
        assert.deepEqual(model.collectTargetChoices(findTool("gauge"), bars).map((choice) => [choice.label, choice.title]), [["Disk", "disk"]]);
      });
    });
  }
});
