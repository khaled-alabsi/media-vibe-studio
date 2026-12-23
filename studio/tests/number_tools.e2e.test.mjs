// The tools critic's round 4 fixes (agenda, app screen, atom, bits), each checked in a real browser at 1280 px and on a
// 375 px phone with touch: the numbers an action takes are buttons, a target that is missing, empty or too many says so in
// red, a number or a text outside its limits is red with its range or hint, the live view keeps the last good picture and
// says what is wrong in the form's words, an app screen shows a box only for the kind it matters to, the bits' flags read
// as on, and the app screen's targets are named by their text and kind. Screenshots go to temp/number-tools/.
// Run: node --test --test-timeout=900000 studio/tests/number_tools.e2e.test.mjs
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
import {openMoreSettings} from "./open_settings.mjs";
import {withFullExample} from "./full_example.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "number-tools");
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-numbers-"));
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

// Make a project of one scene drawn with `toolName`, filled with the tool's own example, changed by `edit`.
function makeToolProject(page, name, toolName, edit = () => {}) {
  return makeProject(page, name, (project) => {
    const scene = model.buildSceneFromTemplate(withFullExample(findTool(toolName)), "scene-1", name);
    edit(scene);
    project.scenes = [scene];
  });
}

// Is a colour red, not the quiet grey of a hint?
async function expectRed(locator, what) {
  const [red, green, blue] = await locator.evaluate((element) => getComputedStyle(element).color.match(/\d+/g).map(Number));
  assert.ok(red > green + 40 && red > blue + 40, `${what} is red: rgb(${red}, ${green}, ${blue})`);
}

describe("the round 4 tool fixes", () => {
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

      test("an agenda's light action offers its stops as numbered buttons and takes one (defect)", async () => {
        // Defect: the agenda's light action showed only a box "Targets, typed" and nothing said that the number is the
        // stop's place counted from 1; its show action showed a box that does nothing.
        // Fix: a stop number is a button for each stop, a click saves a number and replaces the one chosen before, and an
        // action that takes anything shows no box.
        const folder = await makeToolProject(page, `Agenda ${size.name}`, "agenda");
        await openTool(folder);
        const light = eventOf(2, 1);
        await targetButtons(light).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await targetButtons(light).allInnerTexts(), ["Why it matters (1)", "How it works (2)", "Where it fails (3)"], "one button for each stop, by its words and counted from 1");
        assert.equal(await light.getByRole("button", {name: "How it works (2)", exact: true}).getAttribute("aria-pressed"), "true");
        assert.equal(await light.getByText("[stop number]", {exact: true}).count(), 0, "the buttons say it: no note in the program's own words");
        const saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets[0] === 3);
        await light.getByRole("button", {name: "Where it fails (3)", exact: true}).click();
        assert.deepEqual((await saved).animations[1].events[0].targets, [3], "a number, and it replaces the stop chosen before");
        const show = eventOf(1, 1);
        await show.getByRole("combobox").waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await show.getByRole("textbox", {name: "Targets, typed"}).count(), 0, "a show that takes anything has no box");
        assert.equal(await targetButtons(show).count(), 0);
        await shot("agenda-targets");
        await expectNoSidewaysOverflow(page, "the agenda's actions");
      });

      test("an atom's shells and a bit row's positions are buttons, and a pair of values keeps its typed box with its words (defect)", async () => {
        // Defect: an atom's highlight, add and remove and a bit row's flip, highlight, set and shift showed only a box
        // "Targets, typed"; nothing said that 1 is the innermost shell, that bits count from the right, or that shift takes
        // left or right first.
        // Fix: a shell number and a bit position is a button for each one the content has; set and shift, which take a pair,
        // keep the typed box with the contract's words under it.
        const atom = await makeToolProject(page, `Atom ${size.name}`, "atom");
        await openTool(atom);
        const highlight = eventOf(2, 1);
        await targetButtons(highlight).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await targetButtons(highlight).allInnerTexts(), ["Shell 1: 2 electrons", "Shell 2: 8 electrons", "Shell 3: 1 electron"],
                         "one button for each shell, by its place and its electrons");
        const add = eventOf(3, 1);
        const saved = waitForSave(page, (scene) => scene.animations[1].events[0].targets.length === 2);
        await highlight.getByRole("button", {name: "Shell 1: 2 electrons", exact: true}).click();
        assert.deepEqual((await saved).animations[1].events[0].targets, [3, 1], "highlight takes any number of shells");
        await targetButtons(add).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await add.getByText("[shell]", {exact: true}).count(), 0, "the buttons say it: no note in the program's own words");
        const bits = await makeToolProject(page, `Bits ${size.name}`, "bits");
        await openTool(bits);
        const flip = eventOf(2, 1);
        await targetButtons(flip).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await targetButtons(flip).allInnerTexts(), ["128", "64", "32", "16", "8", "4", "2", "1"],
                         "a button for each bit in the order of the picture, called by what the bit is worth");
        const shift = eventOf(3, 1);
        await shift.getByText("Direction", {exact: true}).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await shift.getByText(/^Places to slide/).count() > 0, true, "a direction and a count have a box of their own kind each");
        assert.equal(await shift.getByRole("textbox", {name: "Targets, typed"}).count(), 0, "no typed line");
        assert.equal(await targetButtons(shift).count(), 0, "a pair of direction and count has no number buttons");
        await shot("bits-targets");
        await expectNoSidewaysOverflow(page, "the bits' actions");
      });

      test("an action with nothing chosen, too many chosen or a number the content lacks says so in red (defect)", async () => {
        // Defect: an atom's highlight with no shell showed an empty box and no word; a shell removed from the content left
        // two actions naming it with no sign; an agenda's light given two stops lit one and said nothing.
        // Fix: "Choose at least one." in red when none is chosen, a red "N (missing)" button for a number the content lacks,
        // and a red line when an action that takes one target holds more.
        const atom = await makeToolProject(page, `Atom red ${size.name}`, "atom", (scene) => {
          scene.data = {...scene.data, shells: [2, 8]};
          scene.animations[0].events = [{action: "show"}];
          scene.animations[1].events = [{action: "highlight", targets: []}, {action: "highlight", targets: [3]}];
          scene.animations[2].events = [];
        });
        await openTool(atom);
        const none = eventOf(2, 1);
        await none.getByText("Choose at least one.").waitFor({timeout: SEEN_LIMIT_MS});
        await expectRed(none.getByText("Choose at least one."), "the line under an empty highlight");
        const gone = eventOf(2, 2).getByRole("button", {name: "3 (missing)", exact: true});
        await gone.waitFor({timeout: SEEN_LIMIT_MS});
        assert.equal(await gone.getAttribute("aria-pressed"), "true");
        await shot("atom-red");
        const agenda = await makeToolProject(page, `Agenda red ${size.name}`, "agenda", (scene) => {
          scene.animations[1].events = [{action: "light", targets: [2, 3]}];
        });
        await openTool(agenda);
        const two = eventOf(2, 1).getByText("This action takes one target only.");
        await two.waitFor({timeout: SEEN_LIMIT_MS});
        await expectRed(two, "the line of an action given two targets");
        const typed = await makeToolProject(page, `Agenda typed ${size.name}`, "agenda", (scene) => {
          scene.animations[1].events = [{action: "light", targets: []}];
        });
        await openTool(typed);
        await eventOf(2, 1).getByText("Choose at least one.").waitFor({timeout: SEEN_LIMIT_MS});
        await expectNoSidewaysOverflow(page, "the agenda's actions with their red lines");
      });

      test("a number box shows its range and goes red outside it, and a text box goes red with its hint when it breaks its pattern", async () => {
        // Defect: typing 99 in an atom's protons (limit 36) or 10201 in the bits was accepted with no sign, and the picture
        // went blank.
        // Fix: the number box shows "1 to 36" and both go red outside their limits; the text box shows the contract's
        // hint in red.
        const atom = await makeToolProject(page, `Range ${size.name}`, "atom");
        await openTool(atom);
        const protons = details.getByLabel("Number of protons", {exact: true});
        const range = fieldLabel("Number of protons").first();
        assert.match(await range.innerText(), /1 to 36/);
        await protons.fill("99");
        assert.equal(await protons.getAttribute("aria-invalid"), "true");
        await expectRed(range.getByText("1 to 36"), "the range of a number outside it");
        await protons.fill("11");
        assert.notEqual(await protons.getAttribute("aria-invalid"), "true");
        const bits = await makeToolProject(page, `Pattern ${size.name}`, "bits");
        await openTool(bits);
        const box = details.getByLabel("The bits", {exact: true});
        await box.fill("10201");
        assert.equal(await box.getAttribute("aria-invalid"), "true");
        const hint = details.getByText("Only 0 and 1, up to 12 of them", {exact: true});
        await expectRed(hint, "the hint of a text that breaks its pattern");
        await box.fill("0101");
        assert.notEqual(await box.getAttribute("aria-invalid"), "true");
        await shot("range");
      });

      test("a new stop starts with a name and is not empty", async () => {
        // Defect: "+ Add" on an agenda's stops added a stop with an empty name, which the contract forbids, and the picture
        // went blank until a name was typed.
        // Fix: a new item starts with a name of its own, "New", which says it is still to be named.
        const folder = await makeToolProject(page, `Stop ${size.name}`, "agenda");
        await openTool(folder);
        const saved = waitForSave(page, (scene) => scene.data.stops.length === 4);
        await details.getByRole("button", {name: "Add Stops of the route", exact: true}).click();
        const stopList = (await saved).data.stops;
        assert.deepEqual(stopList[3], {label: "New"});
        await shot("new-stop");
      });

      test("a scene that cannot be drawn keeps the last good picture dimmed and says what is wrong in the form's words", async () => {
        // Defect: clearing the name of an agenda's first stop blanked the picture and said "Cannot show this scene yet:
        // agenda: stops/0/label: '' should be non-empty".
        // Fix: the last good picture stays, dimmed, with "Name of the stop (Stops of the route 1) is empty" over it; the
        // checker's own sentence is only in the Scene part's Problems list.
        const folder = await makeToolProject(page, `Dim ${size.name}`, "agenda");
        await openTool(folder);
        await showPanel("View");
        const frame = page.getByTestId("frame");
        await frame.locator("iframe").waitFor({timeout: PREVIEW_LIMIT_MS});
        await showPart("Tool");
        const name = details.getByLabel("Name of the stop", {exact: true}).first();
        await name.fill("");
        await showPanel("View");
        const note = page.getByRole("alert");
        await note.waitFor({timeout: PREVIEW_LIMIT_MS});
        assert.equal(await note.innerText(), "Cannot show this scene yet: Name of the stop (Stops of the route 1) is empty");
        assert.equal(await frame.locator("iframe").count(), 1, "the last good picture is still there");
        assert.ok(Number(await frame.locator("iframe").evaluate((element) => getComputedStyle(element).opacity)) < 1, "and dimmed");
        await shot("dimmed");
        await showPart("Scene");
        await details.getByText("agenda: stops/0/label", {exact: false}).waitFor({timeout: SEEN_LIMIT_MS});
      });

      test("an app screen shows a box only for the kind and the device it matters to (defect)", async () => {
        // Defect: every element showed seven boxes; a heading's Side and Tone and a phone's Address changed nothing in the
        // picture.
        // Fix: the contract says which boxes belong to which kind of element and to which device.
        const folder = await makeToolProject(page, `Kinds ${size.name}`, "app_screen");
        await openTool(folder);
        const countOf = (label) => details.getByLabel(label, {exact: true}).count();
        assert.equal(await countOf("Hint in the empty box"), 1, "only the one input has it");
        assert.equal(await countOf("Typed as dots"), 1);
        assert.equal(await countOf("Success or error"), 1, "only the one notice has it");
        assert.equal(await countOf("Side of the chat"), 0, "the example holds no message");
        assert.equal(await countOf("Address in the browser bar"), 1, "a browser has an address");
        const saved = waitForSave(page, (scene) => scene.data.elements[0].kind === "message");
        await details.getByLabel("What it is", {exact: true}).first().selectOption("message");
        await saved;
        assert.equal(await countOf("Side of the chat"), 1, "a message has its side");
        assert.equal(await countOf("Hint in the empty box"), 1);
        await details.getByLabel("Browser or phone", {exact: true}).selectOption("phone");
        assert.equal(await countOf("Address in the browser bar"), 0, "a phone has none");
        await shot("kinds");
        await expectNoSidewaysOverflow(page, "the app screen's form");
      });

      test("the bits' two flags read as on when the scene leaves them out, and one click turns one off (defect)", async () => {
        // Defect: a new bits scene showed both boxes unchecked while the picture showed the place values and the number,
        // so the first click on "Show place values" checked it and changed nothing.
        // Fix: the contract's default says on, the box reads it, and the first click turns the place values off.
        const folder = await makeToolProject(page, `Flags ${size.name}`, "bits");
        await openTool(folder);
        const places = details.getByLabel("Show place values", {exact: true});
        const number = details.getByLabel("Show the number", {exact: true});
        assert.equal(await places.isChecked(), true);
        assert.equal(await number.isChecked(), true);
        const saved = waitForSave(page, (scene) => scene.data.show_places === false);
        await places.click();
        assert.equal((await saved).data.show_places, false);
        assert.equal(await places.isChecked(), false);
        assert.equal(await number.isChecked(), true, "the other flag is as it was");
        await shot("flags");
      });

      test("the app screen's buttons are named by the element's text and kind, click and type offer only their own kind, and one target replaces another", async () => {
        // Defect: the targets were bare ids ("h", "email", "go"), click accepted a heading and two elements at once, and a
        // new element's id was "element".
        // Fix: "Sign in (button)" with the id in its tooltip; click offers buttons only and type inputs only; a choice
        // replaces the one before; a new element's id starts from its kind.
        const folder = await makeToolProject(page, `Targets ${size.name}`, "app_screen", (scene) => {
          scene.data = {...scene.data, elements: [...scene.data.elements, {id: "cancel", kind: "button", text: "Cancel"}]};
        });
        await openTool(folder);
        const show = eventOf(1, 1);
        await targetButtons(show).first().waitFor({timeout: SEEN_LIMIT_MS});
        assert.deepEqual(await targetButtons(show).allInnerTexts(),
                         ["1 Welcome back (heading)", "2 sam@example.com (input)", "3 Sign in (button)", "Signed in (notice)", "Cancel (button)"]);     // the chosen ones carry their place in the play order
        assert.equal(await show.getByRole("button", {name: "3 Sign in (button)", exact: true}).getAttribute("title"), "go");
        const type = eventOf(2, 1);
        assert.deepEqual(await targetButtons(type).allInnerTexts(), ["sam@example.com (input)"], "type offers inputs only");
        const click = eventOf(3, 1);
        assert.deepEqual(await targetButtons(click).allInnerTexts(), ["Sign in (button)", "Cancel (button)"], "click offers buttons only");
        const saved = waitForSave(page, (scene) => scene.animations[2].events[0].targets[0] === "cancel");
        await click.getByRole("button", {name: "Cancel (button)", exact: true}).click();
        assert.deepEqual((await saved).animations[2].events[0].targets, ["cancel"], "the choice replaces the one before");
        await shot("app-targets");
        let added = waitForSave(page, (scene) => scene.data.elements.length === 6);
        await details.getByRole("button", {name: "Add Things on the screen", exact: true}).click();
        assert.equal((await added).data.elements[5].id, "heading", "the id starts from the kind");
        added = waitForSave(page, (scene) => scene.data.elements.length === 7);
        await details.getByRole("button", {name: "Add Things on the screen", exact: true}).click();
        assert.equal((await added).data.elements[6].id, "heading2");
      });
    });
  }
});
