// The tools critic's round 11 fixes (pie, racing bars, request and response, sankey), each checked in a real browser at 1280 px and on a 375 px phone
// with touch: the values of racing bars follow the things that race and a play range is chosen from the periods, a send takes one exchange and a
// highlight one card, a renamed exchange follows into its cards, an optional JSON box can be emptied, a flow never closes a loop and a trace shows its
// order, and a pie's figure shows only for a donut. Screenshots go to temp/scene-round11-keys/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round11_keys.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, or MVS_PAGE_DIR=<folder of another build> to serve that build (to see a test
// fail on the older page: temp/round11-old-page/).
import {after, afterEach, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {appendFileSync, mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import * as model from "../web/src/project_model.js";
import {endWhenAnswered, expectNoSidewaysOverflow, renameInJson} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round11-keys");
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round11-"));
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

describe("the round 11 tool fixes", () => {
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
      const expectRed = async (locator, what) => {
        const [red, green, blue] = await locator.evaluate((element) => getComputedStyle(element).color.match(/\d+/g).map(Number));
        assert.ok(red > green + 40 && red > blue + 40, `${what} is red: rgb(${red}, ${green}, ${blue})`);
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
      afterEach(endWhenAnswered(() => page));

      test("a new thing that races has a box in every period, and a renamed thing keeps its numbers defect", async () => {
        // Defect: each period's values were a typed list of ids ("name" and a number), so a new thing had no value in any period and a thing renamed
        // in the list lost all its bars.
        // Fix: each period shows one number box for every thing, named by the thing's own name, and the list's changes are followed.
        const folder = await makeToolProject(page, `Race ${size.name}`, "racing_bars");
        await openDrawn(folder);
        assert.equal(await details.getByLabel(/Value of each thing \d+ name/).count(), 0, "no typed id box");
        assert.equal(await details.getByLabel("Value of each thing Apples", {exact: true}).count(), 2, "a box for Apples in each of the two periods");
        const added = await changeAndDraw((scene) => scene.data.items.length === 3, () => details.getByRole("button", {name: "Add Things that race", exact: true}).click());
        const newItem = added.scene.data.items[2];
        assert.ok(added.scene.data.periods.every((period) => period.values[newItem.id] === 0), `a 0 for the new thing in each period: ${JSON.stringify(added.scene.data.periods)}`);
        assert.equal(await details.getByLabel(`Value of each thing ${newItem.name}`, {exact: true}).count(), 2, "and a box for it in each period");
        assert.equal(added.state, "drawn");
        await shot("racing-new-thing");
        const renamed = await changeAndDraw((scene) => scene.data.items[0].id === "apple", () => renameInJson(details, "items.0", "apple"));
        assert.deepEqual(renamed.scene.data.periods.map((period) => period.values.apple), [5, 4], "the numbers follow the new id");
        assert.equal(renamed.scene.data.periods.some((period) => "a" in period.values), false, "and the old key is gone");
        assert.equal(renamed.state, "drawn");
        const typed = details.getByLabel("Value of each thing Apples", {exact: true}).nth(1);
        const saved = waitForSave(page, (scene) => scene.data.periods[1].values.apple === 7);
        await typed.fill("7");
        assert.equal((await saved).data.periods[1].values.apple, 7);
        await expectNoSidewaysOverflow(page, "the racing bars' grid of values");
      });

      test("the number of bars shows the 8 it means when empty, and the play range is chosen from the periods defect", async () => {
        // Defect: "Number of bars shown" was empty though empty meant 8, and the play range was two names typed from memory, so a wrong one stopped
        // the scene and a renamed period was not followed.
        // Fix: the box shows its start, the range is a choice of the periods, and a renamed period follows into the action.
        const folder = await makeToolProject(page, `Range ${size.name}`, "racing_bars");
        await openDrawn(folder);
        assert.equal(await details.getByLabel("Number of bars shown", {exact: true}).getAttribute("placeholder"), "8", "the start is in the box");
        const play = eventOf(2, 1);
        assert.equal(await play.getByLabel("Targets, typed").count(), 0, "no box to type period names into");
        const from = play.getByLabel("From period of action 1 of animation 2", {exact: true});
        assert.deepEqual(await optionTexts(from), ["Current period", "2000", "2020"]);
        assert.equal(await play.getByLabel("To period of action 1 of animation 2", {exact: true}).count(), 0, "an end shows once a start is chosen");
        let saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.length === 1);
        await from.selectOption("2000");
        assert.deepEqual((await saved).animations[1].events[0].targets, ["2000"]);
        const to = play.getByLabel("To period of action 1 of animation 2", {exact: true});
        assert.deepEqual(await optionTexts(to), ["Last period", "2000", "2020"]);
        saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.length === 2);
        await to.selectOption("2020");
        assert.deepEqual((await saved).animations[1].events[0].targets, ["2000", "2020"]);
        await shot("racing-play-range");
        const renamed = await changeAndDraw((scene) => String(scene.animations[1].events[0].targets[1]) === "2021",
                                            () => details.getByLabel("Name of the period", {exact: true}).nth(1).fill("2021"));
        assert.deepEqual(renamed.scene.animations[1].events[0].targets.map(String), ["2000", "2021"], "a renamed period follows into the range");
        assert.equal(renamed.state, "drawn", "and the scene still draws");
        saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.length === 0);
        await from.selectOption("");
        assert.deepEqual((await saved).animations[1].events[0].targets, [], "no start: the current period to the last");
        await expectNoSidewaysOverflow(page, "the racing bars' play range");
      });

      test("a send takes one exchange, a highlight one card, and a renamed exchange follows into its cards defect", async () => {
        // Defect: every action offered the exchanges and the cards, send took several targets, and a new highlight started on an exchange, so the
        // scene stopped; renaming the exchange left the highlight naming the old card.
        // Fix: send and reply take one exchange, a highlight takes cards, and a rename follows into the cards.
        const folder = await makeToolProject(page, `Call ${size.name}`, "request_response");
        await openDrawn(folder);
        assert.deepEqual(await buttonTexts(eventOf(1, 1)), ["POST /orders"], "a send offers the exchanges only, called by what they ask");
        await details.getByRole("button", {name: "Add action to animation 2", exact: true}).click();
        const added = eventOf(2, 2);
        await added.getByRole("combobox").selectOption("highlight");
        assert.deepEqual(await buttonTexts(added), ["POST /orders", "201 Created (POST /orders)"], "a highlight offers the cards only");
        await added.getByText("Choose at least one.").waitFor({timeout: SEEN_LIMIT_MS});
        const saved = waitForSave(page, (scene) => scene.animations[1].events[1]?.targets?.[0] === "order.request");
        await targetButtons(added).first().click();
        assert.deepEqual((await saved).animations[1].events[1].targets, ["order.request"]);
        const renamed = await changeAndDraw((scene) => scene.data.exchanges[0].id === "buy", () => renameInJson(details, "exchanges.0", "buy"));
        assert.deepEqual(renamed.scene.animations[1].events.map((event) => event.targets), [["buy"], ["buy.request"]], "the send, the reply and the highlight follow");
        assert.equal(renamed.state, "drawn");
        assert.deepEqual(await buttonTexts(eventOf(2, 2)), ["POST /orders", "201 Created (POST /orders)"], "the cards keep their names: an id is no name");
        await shot("request-response-cards");
        await expectNoSidewaysOverflow(page, "the request's actions");
      });

      test("the data sent with a request can be emptied, and an empty name or path is red defect", async () => {
        // Defect: emptying "Data sent with it" showed "not valid JSON yet" and kept the old data; the client's name, the method and the path could be
        // emptied with no sign and the card drew blank.
        // Fix: an empty optional box leaves the field out, and the four texts need at least one character.
        const folder = await makeToolProject(page, `Body ${size.name}`, "request_response");
        await openDrawn(folder);
        const body = details.getByLabel("Data sent with it as JSON", {exact: true});
        const saved = waitForSave(page, (scene) => !("body" in scene.data.exchanges[0].request));
        await body.fill("");
        assert.deepEqual((await saved).data.exchanges[0].request, {method: "POST", path: "/orders"}, "the card has no body");
        assert.equal(await details.getByText("not valid JSON yet").count(), 0, "and the box says nothing is wrong");
        await body.fill('{"item": "cup"}');
        await waitForSave(page, (scene) => scene.data.exchanges[0].request.body?.item === "cup");
        // the method may stay empty: a drawn arrow between two parties needs one line of words, no web request
        const methodSaved = waitForSave(page, (scene) => !scene.data.exchanges[0].request.method);
        await details.getByLabel("Method of the request", {exact: true}).fill("");
        assert.equal("method" in (await methodSaved).data.exchanges[0].request, false, "an empty method is left out");
        for (const label of ["Name of the client", "Name of the server", "Path of the request"]) {
          const box = details.getByLabel(label, {exact: true});
          await box.fill("");
          assert.equal(await box.getAttribute("aria-invalid"), "true", `${label} is marked wrong when empty`);
          await box.fill("x");
        }
        const second = await changeAndDraw((scene) => scene.data.exchanges.length === 2, () => details.getByRole("button", {name: "Add Requests and answers", exact: true}).click());
        const exchange = second.scene.data.exchanges[1];
        assert.deepEqual([exchange.request.method, exchange.request.path, exchange.response.status], ["GET", "/new", 200], "a new exchange is a request of its own, not a copy of the first");
        await shot("request-response-body");
        await expectNoSidewaysOverflow(page, "the request's form");
      });

      test("a new flow never closes a loop, and a flow that does says so defect", async () => {
        // Defect: "+ Add" on the flows gave the reverse of the first flow, and the scene stopped with "circular link" naming no flow.
        // Fix: a new flow joins two boxes with no way back, and a flow that closes a loop is red with its reason.
        const folder = await makeToolProject(page, `Flows ${size.name}`, "sankey");
        await openDrawn(folder);
        const added = await changeAndDraw((scene) => scene.data.links.length === 4, () => details.getByRole("button", {name: "Add Flows between boxes", exact: true}).click());
        const link = added.scene.data.links[3];
        assert.deepEqual([link.from, link.to], ["rent", "food"], "forward, not the way back");
        assert.equal(added.state, "drawn");
        assert.equal(await details.getByText("cannot lead back").count(), 0, "no loop, no sentence");
        const toBox = details.getByLabel("Flow ends at", {exact: true}).nth(3);
        const saved = waitForSave(page, (scene) => scene.data.links[3].to === "pay");
        await toBox.selectOption("pay");
        await saved;
        const sentence = details.getByText(/closes a loop.*cannot lead back/).first();
        await sentence.waitFor({timeout: SEEN_LIMIT_MS});
        await expectRed(sentence, "the loop's sentence");
        assert.equal(await details.getByText(/closes a loop/).count(), 2, "under each of the two flows of the loop");
        await shot("sankey-loop");
        await expectNoSidewaysOverflow(page, "the sankey's flows");
      });

      test("a trace's buttons are numbered in the path's order and a step with no flow is red defect", async () => {
        // Defect: the buttons of a trace showed no order, Food then Salary saved a path no band follows and every band dimmed with no word, and one
        // box said "Choose at least one" though a path needs two.
        // Fix: the buttons are numbered in the order they are played, a step no flow follows is red, and a path says it needs two boxes.
        const folder = await makeToolProject(page, `Trace ${size.name}`, "sankey");
        await openTool(folder);
        await details.getByRole("button", {name: "Add action to animation 3", exact: true}).click();
        const added = eventOf(3, 2);
        await added.getByRole("combobox").selectOption("trace");
        await added.getByText("Choose at least two.").waitFor({timeout: SEEN_LIMIT_MS});
        let saved = waitForSave(page, (scene) => scene.animations[2].events[1].targets.length === 1);
        await added.getByRole("button", {name: "Food", exact: true}).click();
        await saved;
        await added.getByText("Choose at least two.").waitFor({timeout: SEEN_LIMIT_MS});
        saved = waitForSave(page, (scene) => scene.animations[2].events[1].targets.length === 2);
        await added.getByRole("button", {name: "Salary", exact: true}).click();
        assert.deepEqual((await saved).animations[2].events[1].targets, ["food", "pay"]);
        assert.deepEqual((await buttonTexts(added)).filter((text) => /^\d/.test(text)).sort(), ["1 Food", "2 Salary"], "the chosen buttons carry their number in the path's order, and stay where the boxes are listed");
        const sentence = added.getByText("No flow runs from Food to Salary", {exact: false});
        await sentence.waitFor({timeout: SEEN_LIMIT_MS});
        await expectRed(sentence, "the broken step");
        await shot("sankey-trace-reversed");
        saved = waitForSave(page, (scene) => scene.animations[2].events[1].targets.length === 1);
        await added.getByRole("button", {name: "1 Food", exact: true}).click();
        await saved;
        saved = waitForSave(page, (scene) => scene.animations[2].events[1].targets.length === 2);
        await added.getByRole("button", {name: "Food", exact: true}).click();
        assert.deepEqual((await saved).animations[2].events[1].targets, ["pay", "food"]);
        assert.equal(await added.getByText(/No flow runs from/).count(), 0, "Salary then Food follows a band");
        await shot("sankey-trace-ordered");
        await expectNoSidewaysOverflow(page, "the sankey's trace");
      });

      test("the pie's figure in the centre is on the form only while the donut is ticked defect", async () => {
        // Defect: "Figure in the centre" stayed on the form, ticked and filled, with "Donut with a hole" unticked, and the picture shows no figure.
        // Fix: the figure's boxes show only for a donut.
        const folder = await makeToolProject(page, `Pie ${size.name}`, "pie");
        await openDrawn(folder);
        const donut = details.getByRole("checkbox", {name: "Donut with a hole", exact: true});
        assert.equal(await details.getByLabel("Number in the centre", {exact: true}).count(), 1, "shown for a donut");
        let saved = waitForSave(page, (scene) => scene.data.donut === false);
        await donut.uncheck();
        assert.equal((await saved).data.donut, false);
        assert.equal(await details.getByLabel("Number in the centre", {exact: true}).count(), 0, "hidden without the hole");
        assert.equal(await details.getByText("Figure in the centre").count(), 0);
        await shot("pie-no-donut");
        saved = waitForSave(page, (scene) => scene.data.donut === true);
        await donut.check();
        assert.deepEqual((await saved).data.centre, {value: "48,000", caption: "visits a month"}, "the figure was kept");
        assert.equal(await details.getByLabel("Number in the centre", {exact: true}).count(), 1);
        await shot("pie-donut");
        await expectNoSidewaysOverflow(page, "the pie's form");
      });
    });
  }
});
