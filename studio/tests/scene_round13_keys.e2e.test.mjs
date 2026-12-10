// The tools critic's round 13 fixes (tree, unit chart, venn), each checked in a real browser at 1280 px and on a 375 px phone with touch: the tree's top
// node and the nodes below it have boxes at any depth, a tree's show and walk buttons are numbered and say the nodes' words, a scene edited in Details
// is drawn at its real size when View is opened, a venn thing cannot name a circle twice, a unit chart's picture is a choice and a name, its grow has
// a thing and a number of places, its numbers are red when they run past the total, its room and caption actions come and go with the content, the
// fix text names what the user sees, and two notes over the live view are both readable. Screenshots go to temp/scene-round13-keys/.
// Run: node --test --test-timeout=900000 studio/tests/scene_round13_keys.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, or MVS_PAGE_DIR=<folder of another build> to serve that build (to see a test
// fail on the older page: temp/round13-old-page/).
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
import {openMoreSettings} from "./open_settings.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "scene-round13-keys");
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
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-round13-"));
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
  await openMoreSettings(page);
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

describe("the round 13 tool fixes", () => {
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

      test("the tree's top node and the nodes below it have boxes at any depth defect", async () => {
        // Defect: the top of the tree was one text box ("Top of the tree"), typing there stopped the scene with "is not of type 'object'", and no node
        // below it had a box, so only "Edit as JSON" could change the tree.
        // Fix: the node's schema is read where the contract refers to it, so the top node and every node below it have a name, a text, a colour and a
        // list of nodes below it, however deep.
        const folder = await makeToolProject(page, `Tree boxes ${size.name}`, "tree");
        await openDrawn(folder);
        const wordBoxes = details.getByLabel("Text of the node", {exact: true});
        assert.equal(await wordBoxes.count(), 5, "each of the example's five nodes has a text box");
        assert.equal(await wordBoxes.first().inputValue(), "my-site/", "the top node's text is in the first");
        assert.equal(await details.getByRole("textbox", {name: "Top of the tree", exact: true}).count(), 0, "and the top of the tree is no text box");
        assert.equal(await details.getByRole("textbox", {name: "Top of the tree"}).count(), 0, "under any name that starts with it");
        const renamed = await changeAndSave((scene) => scene.data.root.label === "Company", () => wordBoxes.first().fill("Company"));
        assert.equal(typeof renamed.data.root, "object", "the top node stays a node");
        assert.deepEqual([renamed.data.root.id, renamed.data.root.children.length], ["site", 2], "with its name and its children");
        assert.equal(await waitForNewPicture(), "drawn", "and the scene draws");
        await showPart("Tool");
        const addButtons = details.getByRole("button", {name: "Add Nodes below it", exact: true});
        assert.equal(await addButtons.count(), 5, "each node has a list of the nodes below it");
        // a node's own "+ Add" stands after its children, so the order is app, src, (deepest new node), index, public, top: the third is below "index.html"
        const deeper = await changeAndSave((scene) => (scene.data.root.children[1].children[0].children || []).length === 1, () => addButtons.nth(2).click());
        const child = deeper.data.root.children[1].children[0].children[0];
        assert.ok(typeof child.id === "string" && child.id !== "" && !["site", "src", "app", "public", "index"].includes(child.id), `a new node has a name of its own: ${JSON.stringify(child)}`);
        assert.equal(await wordBoxes.count(), 6, "and a text box of its own");
        await changeAndSave((scene) => scene.data.root.children[1].children[0].children[0].label === "Deep leaf", () => wordBoxes.nth(5).fill("Deep leaf"));
        const deepest = await changeAndSave((scene) => (scene.data.root.children[1].children[0].children[0].children || []).length === 1, () => addButtons.nth(2).click());
        assert.equal(deepest.data.root.children[1].children[0].children[0].children.length, 1, "a node five levels down");
        assert.equal(await wordBoxes.count(), 7);
        await changeAndSave((scene) => scene.data.root.children[1].children[0].children[0].children[0].label === "Fifth", () => wordBoxes.nth(6).fill("Fifth"));
        assert.equal(await waitForNewPicture(), "drawn", "a tree five levels deep draws");
        await showPart("Tool");
        await shot("tree-boxes");
        await expectNoSidewaysOverflow(page, "the tree's form");
      });

      test("a tree's show and walk buttons are numbered, say the nodes' words, and a walk must go down a branch defect", async () => {
        // Defect: the buttons under a tree's show and walk showed no order and said "site", "src", "public" (the names) where the picture says "my-site/",
        // "src/", "public/", and a walk could be named from a node to one that is not below it.
        // Fix: both actions number their chosen buttons in play order, each button shows the node's text, and a walk step to a node that is not a child of
        // the one before says so.
        const folder = await makeToolProject(page, `Tree buttons ${size.name}`, "tree");
        await openDrawn(folder);
        assert.deepEqual(await buttonTexts(eventOf(1, 1)), ["1 my-site/", "2 src/", "app.js", "3 public/", "index.html"], "show: the nodes' words, the chosen ones numbered in order");
        const walk = eventOf(3, 1);
        assert.deepEqual(await buttonTexts(walk), ["1 my-site/", "src/", "app.js", "2 public/", "3 index.html"], "walk: numbered in the order walked");
        assert.equal(await details.getByText(/is not directly below/).count(), 0, "a walk down the branches says nothing");
        const longer = await changeAndSave((scene) => scene.animations[2].events[0].targets.length === 4, () => walk.getByRole("button", {name: "app.js", exact: true}).click());
        assert.deepEqual(longer.animations[2].events[0].targets, ["site", "public", "index", "app"]);
        const note = details.getByText("app.js is not directly below index.html, so the walk cannot go from one to the other.");
        await note.waitFor({timeout: SEEN_LIMIT_MS});
        await shot("tree-walk-broken");
        await changeAndSave((scene) => scene.animations[2].events[0].targets.length === 3, () => walk.getByRole("button", {name: /app\.js/}).click());
        assert.equal(await details.getByText(/is not directly below/).count(), 0, "and the note goes with the step");
        await expectNoSidewaysOverflow(page, "the tree's actions");
      });

      test("a scene changed in Details is drawn at its real size when View is opened defect", async () => {
        // Defect: on a phone, a scene changed in Details was built while View was hidden, so the tool's page measured its labels in a box with no width
        // and View showed the tree squeezed into narrow bars with the labels over each other.
        // Fix: when View is shown after the picture was drawn hidden, the page draws it again at its real size.
        const folder = await makeToolProject(page, `Tree view ${size.name}`, "tree");
        await openDrawn(folder);
        const direction = details.getByRole("combobox", {name: "Direction of the tree", exact: true});
        const saved = waitForSave(page, (scene) => scene.data.direction === "right");
        await direction.selectOption("right");
        await saved;
        // drawn while View is hidden on a phone: the page's frame is made and holds the tree's labels before View is opened (its state stays "loading")
        await page.waitForFunction(() => {
          const frame = document.querySelector("iframe[title='Scene page']");
          return Boolean(frame) && !frame.hasAttribute("data-old") && (frame.contentDocument?.querySelectorAll(".tree-label").length ?? 0) > 0;
        }, undefined, {timeout: DRAWN_LIMIT_MS});
        await showPanel("View");
        const measure = () => page.frameLocator("iframe[title='Scene page']").locator(".tree-label").evaluateAll((list) => list.map((label) => {
          const box = label.getBoundingClientRect();
          return {text: label.textContent, left: box.left, top: box.top, right: box.right, bottom: box.bottom, isCut: label.scrollWidth > label.clientWidth + 1};
        }));
        const isRight = (labels) => labels.length === 5 && labels.every((label) => !label.isCut && label.right - label.left > 60)
          && labels.every((label, place) => labels.slice(place + 1).every((other) => label.right <= other.left + 1 || other.right <= label.left + 1
                                                                                     || label.bottom <= other.top + 1 || other.bottom <= label.top + 1));
        let labels = [];
        try {
          await page.waitForFunction(() => document.querySelector("[data-testid=frame]")?.dataset.pageState === "drawn", undefined, {timeout: REDRAW_LIMIT_MS});
          for (let tries = 0; tries < 40 && !isRight(labels); tries += 1) {
            labels = await measure().catch(() => []);      // the picture is drawn again while this loop waits for it
            if (!isRight(labels)) {
              await page.waitForFunction(() => document.querySelector("[data-testid=frame]")?.dataset.pageState === "drawn", undefined, {timeout: REDRAW_LIMIT_MS});
            }
          }
        } catch (error) {
          if (error.name !== "TimeoutError") {
            throw error;
          }
        }
        assert.ok(isRight(labels), `the five labels are whole and apart: ${JSON.stringify(labels)}`);
        await shot("tree-view-after-details");
        await expectNoSidewaysOverflow(page, "the live view");
      });

      test("a venn thing offers only the circles it is not in yet, and the same circle twice is said in words defect", async () => {
        // Defect: a venn thing could name the same circle twice, which stopped the scene with "undefined is not iterable" and listed a stack line.
        // Fix: a thing's list of circles may not repeat (`uniqueItems`): it offers only the circles left, no "+ Add" once every circle is named, and a
        // list that does repeat is said in the form's words.
        const folder = await makeToolProject(page, `Venn circles ${size.name}`, "venn");
        await openDrawn(folder);
        const addButtons = details.getByRole("button", {name: "Add Circles it belongs to", exact: true});
        assert.equal(await addButtons.count(), 2, "the thing that is in both circles has no \"+ Add\"");
        const added = await changeAndSave((scene) => scene.data.items[0].in.length === 2, () => addButtons.first().click());
        assert.deepEqual(added.data.items[0].in, ["cats", "dogs"], "a new circle is one the thing is not in");
        assert.equal(await addButtons.count(), 1, "now it is in both, and has no \"+ Add\" either");
        const first = details.getByRole("combobox", {name: "Circles it belongs to 1", exact: true}).first();
        const second = details.getByRole("combobox", {name: "Circles it belongs to 2", exact: true}).first();
        assert.deepEqual(await optionTexts(first), ["Cats"], "the first circle offers only itself, the other is taken");
        assert.deepEqual(await optionTexts(second), ["Dogs"]);
        await shot("venn-circles");
        const twiceFolder = await makeToolProject(page, `Venn twice ${size.name}`, "venn", {edit: (scene) => { scene.data.items[0].in = ["cats", "cats"]; }});
        await openTool(twiceFolder);
        await showPanel("View");
        const alert = page.getByRole("alert").filter({hasText: "Cannot show this scene yet"});
        await alert.waitFor({timeout: DRAWN_LIMIT_MS});
        assert.match(await alert.textContent(), /holds the same value twice/, "the live view says it in the form's words");
        await showPart("Scene");
        const problems = await details.getByRole("list", {name: "Problems"}).textContent();
        assert.doesNotMatch(problems, /at async|render_web_clip|undefined is not iterable/, `no stack line in the Problems: ${problems}`);
        await shot("venn-twice");
        await expectNoSidewaysOverflow(page, "the venn's form");
      });

      test("a unit chart's picture is a choice of where it comes from and the words defect", async () => {
        // Defect: "Picture of the thing" was one empty-looking text box that needed "object:umbrella" typed whole, with a hint about `object:` and `photo:`.
        // Fix: a choice "A picture from the library" or "A photo of a real thing", then a box for the words, with the library's names offered.
        const folder = await makeToolProject(page, `Unit pictures ${size.name}`, "unit_chart");
        await openDrawn(folder);
        const kinds = details.getByRole("combobox", {name: "Picture of the thing kind", exact: true});
        assert.equal(await kinds.count(), 4, "each of the four things chooses where its picture comes from");
        assert.deepEqual(await optionTexts(kinds.first()), ["A picture from the library", "A photo of a real thing"]);
        const words = details.getByRole("textbox", {name: "Picture of the thing", exact: true});
        assert.equal(await words.first().inputValue(), "umbrella", "the box holds the words, not \"object:umbrella\"");
        const saved = await changeAndSave((scene) => scene.data.items[0].src === "object:tractor", () => words.first().fill("tractor"));
        assert.equal(saved.data.items[0].src, "object:tractor", "the saved picture starts with the kind");
        const photo = await changeAndSave((scene) => scene.data.items[0].src === "photo:tractor", () => kinds.first().selectOption({label: "A photo of a real thing"}));
        assert.equal(photo.data.items[0].src, "photo:tractor", "another kind keeps the words");
        await shot("unit-chart-pictures");
        await expectNoSidewaysOverflow(page, "the unit chart's pictures");
      });

      test("a unit chart's grow names a thing from a list and a number of places, and a wrong name is found defect", async () => {
        // Defect: a grow was a typed line ("worry, 2"), and a typed "wory, 2" was never said to be wrong.
        // Fix: a grow has a choice of the room's things and a box for the places, and a thing the room does not hold says so by its action and its animation.
        const folder = await makeToolProject(page, `Unit grow ${size.name}`, "unit_chart");
        await openDrawn(folder);
        const grow = eventOf(3, 1);
        assert.equal(await grow.getByLabel("Targets, typed").count(), 0, "no typed line");
        const thing = grow.getByRole("combobox", {name: "Thing of action 1 of animation 3", exact: true});
        const places = grow.getByLabel("Places it takes of action 1 of animation 3", {exact: true});
        assert.deepEqual(await optionTexts(thing), ["Umbrella", "Call back", "Gift", "Big worry"]);
        assert.equal(await thing.inputValue(), "worry");
        assert.equal(await places.inputValue(), "2");
        const another = await changeAndSave((scene) => scene.animations[2].events[0].targets[0] === "umbrella", () => thing.selectOption("umbrella"));
        assert.deepEqual(another.animations[2].events[0].targets, ["umbrella", 2]);
        const wider = await changeAndSave((scene) => scene.animations[2].events[0].targets[1] === 3, () => places.fill("3"));
        assert.deepEqual(wider.animations[2].events[0].targets, ["umbrella", 3]);
        const typoFolder = await makeToolProject(page, `Unit typo ${size.name}`, "unit_chart", {edit: (scene) => { scene.animations[2].events[0].targets = ["wory", 2]; }});
        await openTool(typoFolder);
        const typo = eventOf(3, 1).getByRole("combobox", {name: "Thing of action 1 of animation 3", exact: true});
        assert.equal(await typo.inputValue(), "wory", "the wrong name stays shown");
        assert.equal(await typo.getAttribute("aria-invalid"), "true", "and is marked");
        await showPart("Scene");
        await details.getByRole("list", {name: "Problems"}).getByText(`Action 1 of animation 3: Thing is "wory", which the content does not hold`).waitFor({timeout: SEEN_LIMIT_MS});
        await shot("unit-chart-grow");
        await expectNoSidewaysOverflow(page, "the unit chart's grow");
      });

      test("a unit chart's numbers are red while they run past the total defect", async () => {
        // Defect: a thing that takes more places than the room has, or groups that count more icons than the total, were found only when the live view
        // failed; the boxes of the numbers showed nothing.
        // Fix: "Places it takes" is red above the total, and every group's "Number of icons" is red while the groups together count more than the total.
        const folder = await makeToolProject(page, `Unit totals ${size.name}`, "unit_chart");
        await openDrawn(folder);
        const places = details.getByRole("spinbutton", {name: "Places it takes", exact: true});
        assert.equal(await places.count(), 4, "each thing has a box for its places");
        const worry = places.nth(3);
        await worry.fill("9");
        assert.equal(await worry.getAttribute("aria-invalid"), "true", "9 places in a room of 4 is red");
        await worry.fill("3");
        assert.notEqual(await worry.getAttribute("aria-invalid"), "true", "3 places is not");
        await worry.fill("");
        const grown = await changeAndSave((scene) => scene.data.groups.length === 1, () => details.getByRole("button", {name: "Add Groups of icons", exact: true}).click());
        assert.equal(grown.data.groups.length, 1);
        const count = details.getByRole("spinbutton", {name: "Number of icons", exact: true}).first();
        await count.fill("9");
        assert.equal(await count.getAttribute("aria-invalid"), "true", "a group of 9 icons in a total of 4 is red");
        await count.fill("4");
        assert.notEqual(await count.getAttribute("aria-invalid"), "true", "a group that fills the total is not");
        await details.getByRole("button", {name: "Add Groups of icons", exact: true}).click();
        const second = details.getByRole("spinbutton", {name: "Number of icons", exact: true}).nth(1);
        await second.fill("2");
        assert.equal(await count.getAttribute("aria-invalid"), "true", "two groups that count 6 of 4 are both red");
        assert.equal(await second.getAttribute("aria-invalid"), "true");
        await shot("unit-chart-totals");
        await expectNoSidewaysOverflow(page, "the unit chart's numbers");
      });

      test("a unit chart's room and caption actions come and go with the content defect", async () => {
        // Defect: "Things in the room" and the actions put, grow and take_out stayed while the icon was a dot (which stops the scene), and `caption` was
        // offered with no caption to show.
        // Fix: the things exist only for a square (and go with their actions when it is a dot), and `caption` is offered only while the chart has one.
        const folder = await makeToolProject(page, `Unit room ${size.name}`, "unit_chart");
        await openDrawn(folder);
        const firstAction = details.getByRole("combobox", {name: "Action 1 of animation 1", exact: true});
        assert.deepEqual(await optionTexts(firstAction), ["show", "fill", "highlight", "caption", "put", "grow", "take out"], "a room of squares has every action");
        const dot = await changeAndDraw((scene) => scene.data.icon === "dot", () => details.getByRole("combobox", {name: "Dots or squares", exact: true}).selectOption("dot"));
        assert.equal("items" in dot.scene.data, false, "a dot has no things in the room");
        assert.equal(dot.scene.animations.some((animation) => animation.events.some((event) => ["put", "grow", "take_out"].includes(event.action))), false, "and none of their actions");
        assert.equal(dot.state, "drawn", "so the scene draws");
        assert.equal(await details.locator("legend", {hasText: "Things in the room"}).count(), 0, "the form does not offer them");
        assert.deepEqual(await optionTexts(firstAction), ["show", "fill", "highlight", "caption"]);
        const noCaption = await changeAndDraw((scene) => !("caption" in scene.data), () => details.getByRole("textbox", {name: "Caption of the chart", exact: true}).fill(""));
        assert.equal(noCaption.scene.animations.some((animation) => animation.events.some((event) => event.action === "caption")), false, "a chart with no caption plays no caption");
        assert.equal(noCaption.state, "drawn");
        assert.deepEqual(await optionTexts(firstAction), ["show", "fill", "highlight"], "and does not offer one");
        const square = await changeAndSave((scene) => scene.data.icon === "square", () => details.getByRole("combobox", {name: "Dots or squares", exact: true}).selectOption("square"));
        assert.deepEqual(square.data.items, [], "a square starts an empty room");
        assert.equal(await details.locator("legend", {hasText: "Things in the room"}).count(), 1);
        assert.deepEqual(await optionTexts(firstAction), ["show", "fill", "highlight", "put", "grow", "take out"]);
        await shot("unit-chart-room");
        await expectNoSidewaysOverflow(page, "the unit chart's room");
      });

      test("the fix for a missing thing names the typed box when there are no buttons, and the button when there are defect", async () => {
        // Defect: with no things in the room, the Problems list told the user to tap a "(missing)" button for each put, but a put with no things to
        // choose from shows only the box "Targets, typed".
        // Fix: the fix names the box the user sees; once the room has things, it names the button.
        const folder = await makeToolProject(page, `Unit missing ${size.name}`, "unit_chart", {edit: (scene) => { scene.data.items = []; }});
        await openTool(folder);
        const put = eventOf(2, 1);
        assert.equal(await put.getByLabel("Targets, typed").inputValue(), "worry", "the put shows only a typed box");
        assert.equal(await put.getByRole("button", {name: /missing/}).count(), 0, "and no button");
        await showPart("Scene");
        const problems = details.getByRole("list", {name: "Problems"});
        await problems.getByText("Animation 2: the action put names worry, which the content no longer holds").waitFor({timeout: SEEN_LIMIT_MS});
        const text = await problems.textContent();
        assert.match(text, /Targets, typed/, `the fix names the box: ${text}`);
        assert.doesNotMatch(text, /\(missing\)/, "and no button that is not there");
        await shot("unit-chart-missing-typed");
        await showPart("Tool");
        await changeAndSave((scene) => scene.data.items.length === 1, () => details.getByRole("button", {name: "Add Things in the room", exact: true}).click());
        assert.equal(await put.getByRole("button", {name: "worry (missing)"}).count(), 1, "with a thing in the room the missing one is a button");
        await showPart("Scene");
        await problems.getByText("Remove it in the Tool part, under Actions on each animation: tap worry (missing).").first().waitFor({timeout: SEEN_LIMIT_MS});
        await expectNoSidewaysOverflow(page, "the unit chart's problems");
      });

      test("two notes over the live view are both readable defect", async () => {
        // Defect: when the checker's finding and the page's own error were both shown, the two notes were drawn at the same spot over each other and
        // neither could be read.
        // Fix: the notes stack, one under the other.
        const folder = await makeToolProject(page, `Unit notes ${size.name}`, "unit_chart", {edit: (scene) => { scene.animations[2].events[0].targets = ["worry", 9]; }});
        await openProject(page, folder);
        await showPanel("View");
        await page.waitForFunction(() => document.querySelector("[data-testid=frame]")?.dataset.pageState === "failed", undefined, {timeout: DRAWN_LIMIT_MS});
        await showPart("Tool");
        // a change of the content runs the checker again; a move keeps the wrong name in the action (a removal now takes the names
        // it leaves wrong out of the actions, so it no longer makes a second note)
        const firstId = (await (await page.request.get(`${serverUrl}/api/projects/${folder}`)).json()).scenes[0].data.items[0].id;
        await changeAndSave((scene) => scene.data.items[0].id !== firstId, () => details.getByRole("button", {name: "Move Things in the room 2 up", exact: true}).click());
        await showPanel("View");
        await page.waitForFunction(() => document.querySelectorAll(".frame-note").length === 2, undefined, {timeout: DRAWN_LIMIT_MS});
        const boxes = await page.locator(".frame-note").evaluateAll((list) => list.map((note) => {
          const box = note.getBoundingClientRect();
          return {text: note.textContent, top: box.top, bottom: box.bottom, left: box.left, right: box.right, isCut: note.scrollHeight > note.clientHeight + 1};
        }));
        assert.equal(boxes.length, 2);
        assert.ok(boxes.every((box) => box.bottom - box.top > 10 && !box.isCut), `both notes have a height and are whole: ${JSON.stringify(boxes)}`);
        const [upper, lower] = [...boxes].sort((one, other) => one.top - other.top);
        assert.ok(upper.bottom <= lower.top + 1, `the notes do not overlap: ${JSON.stringify(boxes)}`);
        const frame = await page.locator("[data-testid=drop-area]").boundingBox();
        assert.ok(boxes.every((box) => box.left >= frame.x - 1 && box.right <= frame.x + frame.width + 1), "and both stay inside the live view");
        await shot("two-notes");
        await expectNoSidewaysOverflow(page, "the live view's notes");
      });
    });
  }
});
