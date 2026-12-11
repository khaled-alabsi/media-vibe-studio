// The chalkboard's own form in the studio page, driven as a user at the widths the page supports on a phone with touch
// and on a desktop: the board's options, the parts, a word, a formula, a ready-made and a drawn diagram, the arrows
// (their ends picked from the cells and from a formula's rows, columns and entries), the sentences, moving, copying,
// renaming and removing, and the actions with their targets listed by kind. Each step is read back from the project the
// page saved, and the live view must still draw the scene.
// Run: node --test --test-timeout=900000 studio/tests/chalkboard.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow, findLookFaults} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const VIEW_READY_LIMIT_MS = 90000;      // d2v builds a scene's timeline, then the chalkboard page draws it
const DESKTOP = {viewport: {width: 1440, height: 900}};
const PHONE = devices["iPhone 13"];     // a phone's screen, touch and pixel ratio, never a narrow desktop window
const SIZE_LIST = [["phone", PHONE, 320], ["phone", PHONE, 390], ["desktop", DESKTOP, 768], ["desktop", DESKTOP, 1440]];
const SHOT_WIDTHS = [320, 768, 1440];   // the widths a screenshot is kept at, in temp/chalkboard-ui/shots/
const MATRIX = "\\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}";

let serverUrl;
let serverProcess;
let browser;
let projectsDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {     // MVS_PAGE_DIR serves another build of the page
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-chalk-e2e-"));
  const usersFile = path.join(projectsDir, "users.json");
  writeFileSync(usersFile, JSON.stringify({admin: "admin"}));
  serverUrl = await new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir,
                           "--users-file", usersFile], {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    const limit = setTimeout(() => reject(new Error("the studio server printed no ready line")), SERVER_READY_LIMIT_MS);
    let errorText = "";
    serverProcess.stderr.on("data", (chunk) => { errorText += chunk; });
    serverProcess.on("exit", (code) => reject(new Error(`the studio server ended with ${code}: ${errorText}`)));
    serverProcess.stdout.on("data", (chunk) => {
      const match = String(chunk).match(/Media Vibe Studio on http:\/\/[^:]+:(\d+)\//);
      if (match) {
        clearTimeout(limit);
        resolve(`http://127.0.0.1:${match[1]}`);
      }
    });
  });
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  rmSync(projectsDir, {recursive: true, force: true});
});

async function logIn(page) {
  await page.goto(serverUrl);
  await page.getByRole("heading", {name: "Log in"}).waitFor();
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Logged in as admin"}).waitFor();   // the start screen's user menu (round 15: it was a line of text)
}

async function createProject(page, name) {
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: /^Short/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
}

const BOARD_SCENE_INDEX = 1;   // the project's opening card is scene 1; "Add chalkboard" in the bar adds the board as scene 2

// Give me the wait for the page's save of the project once its chalkboard scene satisfies `isDone`. Start it before the change.
function waitForSave(page, isDone) {
  return page.waitForResponse((response) => {
    if (response.request().method() !== "PUT" || !/\/api\/projects\/[^/]+$/.test(new URL(response.url()).pathname)) {
      return false;
    }
    return isDone(JSON.parse(response.request().postData() || "{}").scenes[BOARD_SCENE_INDEX]);
  });
}

async function showPanel(page, isPhone, tabName) {
  if (isPhone) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: tabName}).click();
  }
}

for (const [kindName, options, width] of SIZE_LIST) {
  describe(`the chalkboard's form at ${width} px (${kindName})`, () => {
    test("every option of the chalkboard can be set from the page and reaches the saved project", async () => {
      const isPhone = kindName === "phone";
      const context = await browser.newContext({...options, viewport: {width, height: 900}});
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      const folder = `board-${width}`;
      const shot = async (name) => {
        if (SHOT_WIDTHS.includes(width)) {
          mkdirSync(path.join(REPO_ROOT, "temp", "chalkboard-ui", "shots"), {recursive: true});
          await page.screenshot({path: path.join(REPO_ROOT, "temp", "chalkboard-ui", "shots", `${name}-${width}.png`), fullPage: true});
        }
      };
      const readSaved = async () => (await (await context.request.get(`${serverUrl}/api/projects/${folder}`)).json()).scenes[BOARD_SCENE_INDEX];
      const text = (name) => page.getByRole("textbox", {name, exact: true});
      const number = (name) => page.getByRole("spinbutton", {name, exact: true});
      const choice = (name) => page.getByRole("combobox", {name, exact: true});
      // a chalk is chosen by its round swatch in the row its box is named by
      const pickChalk = (name, colour) => page.getByRole("radiogroup", {name, exact: true}).getByRole("radio", {name: colour, exact: true}).click();
      const press = (name) => page.getByRole("button", {name, exact: true});
      const tick = (name) => page.getByRole("checkbox", {name, exact: true});
      const panelTab = (tabName) => page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: tabName});
      const addOnBoard = async (name) => {      // round 4: a thing is added with the row under the board, then its card is filled in Details
        if (await panelTab("View").isVisible()) {
          await panelTab("View").click();
        }
        await press(name).click();
        if (name === "Draw an arrow") {           // the Arrow tool: Enter adds one, whose ends its card chooses
          await page.keyboard.press("Enter");
        }
        if (await panelTab("Details").isVisible()) {
          await panelTab("Details").click();
        }
      };
      const openMore = async (place, number) => {   // a cell's name and what it holds sit in its folded "More"; `place` is its name ("Word 3"), `number` its card
        if (!(await text(`${place} name for the animations`).isVisible())) {
          await page.locator(".cell-card").nth(number - 1).getByRole("button", {name: "More", exact: true}).click();
        }
        await text(`${place} name for the animations`).waitFor();
      };
      try {
        await logIn(page);
        await createProject(page, `Board ${width}`);
        if (width <= 820) {          // round 15: below 820 px the component bar is in a sheet behind the "+" button under the stage
          await page.getByRole("button", {name: "Add a part or a scene"}).click();
        }
        await page.getByRole("button", {name: "Add chalkboard"}).click();
        await showPanel(page, width <= 820, "Details");     // up to 820 px the panels are tabs
        await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Tool"}).click();
        await text("Word 1").waitFor();

        // 1. the board: title, line under it, wiped board; an unticked box leaves the setting out
        await tick("Title written").check();
        await pickChalk("Line under the title", "pink");
        let saved = waitForSave(page, (scene) => scene.data.clean_board === true);
        await tick("Clean board").check();
        await saved;
        let scene = await readSaved();
        assert.deepEqual([scene.data.title_written, scene.data.underline, scene.data.clean_board], [true, "pink", true]);
        await tick("Title written").uncheck();
        saved = waitForSave(page, (changed) => !("clean_board" in changed.data) && !("title_written" in changed.data));
        await tick("Clean board").uncheck();
        await saved;
        scene = await readSaved();
        assert.equal(scene.data.underline, "pink");
        assert.equal("title_written" in scene.data || "clean_board" in scene.data, false);

        // 2. parts: two parts, renamed, a heading, the camera's start, a cell put on the second part
        await press("Add part").click();          // the first part added makes two
        await text("Part 1 name").fill("rules");
        await text("Part 2 name").fill("plural");
        await text("Part 2 heading").fill("Plural");
        await choice("The camera starts on").selectOption("plural");
        saved = waitForSave(page, (changed) => changed.data.cells[1].part === "plural");
        await choice("Word 2 part").selectOption("plural");
        await saved;
        scene = await readSaved();
        assert.deepEqual(scene.data.parts, ["rules", "plural"]);
        assert.deepEqual(scene.data.part_titles, {plural: "Plural"});
        assert.equal(scene.data.starts_on, "plural");
        assert.equal(await choice("Word 1 part").inputValue(), "", "a cell with no part stands on the first part");

        // 3. a word: its text, meaning, frame, chalk, ring chalk and stage
        await text("Word 1").fill("ich bin");
        await text("Word 1 meaning").fill("I am");
        await choice("Word 1 frame").selectOption("circle");
        await pickChalk("Word 1 chalk", "pink");
        await pickChalk("Word 1 ring chalk", "blue");
        saved = waitForSave(page, (changed) => changed.data.cells[0].stage === 3);
        await choice("Word 1 row").selectOption("3");
        await saved;
        scene = await readSaved();
        assert.deepEqual(scene.data.cells[0], {id: "ich", text: "ich bin", note: "I am", frame: "circle", colour: "pink",
                                               mark: "blue", stage: 3});

        // 4. a formula: a piece of LaTeX added where the cursor stands; its matrix's places are offered to the arrows
        await addOnBoard("Add formula");
        await openMore("Formula 1", 4);
        assert.equal(await choice("Formula 1 holds").inputValue(), "math", "a new formula cell holds a formula");
        await text("Formula 1 name for the animations").fill("M");
        saved = waitForSave(page, (changed) => changed.data.cells[3].math === MATRIX);
        await press("Add Matrix 2 x 2 to Formula 1").click();
        await saved;
        saved = waitForSave(page, (changed) => changed.data.cells[3].math.length > MATRIX.length);
        await press("Add Power to Formula 1").click();
        await saved;
        assert.match((await readSaved()).data.cells[3].math, /x\^\{2\}/, "the piece is added to the formula");
        saved = waitForSave(page, (changed) => changed.data.cells[3].math === MATRIX);
        await text("Formula 1").fill(MATRIX);
        await saved;

        // 5. a ready-made diagram: its kind changes the settings shown
        await addOnBoard("Add ready-made diagram");
        // (round 21) the kind is a grid of small drawings, one button each, in place of a dropdown
        const kindGrid = page.getByRole("radiogroup", {name: "Ready-made diagram 1 kind"});
        await kindGrid.waitFor();
        assert.equal(await text("Names 1").count(), 1, "a bar chart lists its names");
        await kindGrid.getByRole("radio", {name: "Histogram"}).click();
        await tick("curve").waitFor();
        assert.equal(await text("Names 1").count(), 0, "a histogram has no names");
        assert.equal(await tick("curve").count(), 1, "a histogram can leave its bell curve out");
        await kindGrid.getByRole("radio", {name: "Network of dots and lines"}).click();
        await press("Add edges").click();
        await choice("edges 3 from").selectOption("C");
        await choice("edges 3 to").selectOption("A");
        saved = waitForSave(page, (changed) => JSON.stringify(changed.data.cells[4].chart.edges[2]) === "[\"C\",\"A\",2.5]");
        await number("edges 3 weight").fill("2.5");
        await saved;
        scene = await readSaved();
        assert.equal(scene.data.cells[4].chart.kind, "network");
        assert.equal(scene.data.cells[4].id, "chart");
        const stepLine = await page.getByText(/Drawn in \d+ steps/).first().textContent();
        assert.match(stepLine, /pick "step 2"/, "the step line says how to bring the steps in");
        assert.doesNotMatch(stepLine, /chart:2/, "the step line names no id");

        // 6. a drawn diagram: axes, a point, a line through the point's name and a pair of coordinates
        await addOnBoard("Add drawn diagram");
        await choice("Drawn diagram 1 axes").waitFor();
        await page.locator(".disclosure-header").filter({hasText: /^Points/}).click();      // a list of pieces opens when it is tapped
        await press("Add points").click();
        saved = waitForSave(page, (changed) => changed.data.cells[5]?.plot?.points?.[0]?.name === "P");
        await text("Name of the point").first().fill("P");
        await saved;
        saved = waitForSave(page, (changed) => changed.data.cells[5]?.plot?.points?.[0]?.at?.[0] === 2);
        await number("Place of the point x").first().fill("2");
        await saved;
        await page.locator(".disclosure-header").filter({hasText: /^Lines and arrows/}).click();
        await press("Add lines").click();
        await choice("Points it goes through 1 kind").selectOption({label: "a name"});
        assert.equal(await page.locator("datalist option[value='P']").count() > 0, true, "the box offers the drawn points' names");
        saved = waitForSave(page, (changed) => changed.data.cells[5].plot.lines[0].through[0] === "P");
        await choice("Points it goes through 1").fill("P");          // a box with a list of the points' names to pick from
        await saved;
        saved = waitForSave(page, (changed) => changed.data.cells[5].plot.lines[0].through[1][0] === 4);
        await number("Points it goes through 2 x").fill("4");
        await saved;
        scene = await readSaved();
        assert.deepEqual(scene.data.cells[5].plot.lines[0].through, ["P", [4, 2]]);

        // 7. arrows: an end picked from the cells, and from a row of the formula's matrix
        await addOnBoard("Draw an arrow");
        await choice("Arrow 3 from").selectOption("M:row 1");
        saved = waitForSave(page, (changed) => changed.data.arrows[2].to === "M:row 2");
        await choice("Arrow 3 to").selectOption("M:row 2");
        await saved;
        assert.ok((await choice("Arrow 3 to").locator("option").allTextContents()).includes("(1 2; 3 4), row 2 column 2"), "every entry is offered, said in words");
        saved = waitForSave(page, (changed) => changed.data.arrows[2].colour === "green");
        await pickChalk("Arrow 3 chalk", "green");
        await saved;
        scene = await readSaved();
        assert.deepEqual(scene.data.arrows[2], {from: "M:row 1", to: "M:row 2", colour: "green"});

        // 8. a sentence: its words, chalks, the one word to ring and its part
        await addOnBoard("Add sentence");
        await text("Sentence 2 text").waitFor();
        await text("Sentence 2 text").fill("Wir lernen jetzt");
        await pickChalk("Sentence 2 chalk", "blue");
        await press("Underline Sentence 2").click();     // the line's chalk shows once the sentence has a line
        await pickChalk("Sentence 2 line", "orange");
        await pickChalk("Sentence 2 ring chalk", "green");
        await choice("Sentence 2 part").selectOption("plural");
        saved = waitForSave(page, (changed) => changed.data.sentences[1].mark_word === "lernen");
        // (defect) the word to ring was typed a second time; now it is one of the sentence's own words, a button
        await page.getByRole("group", {name: "Sentence 2 word to ring"}).getByRole("button", {name: "lernen", exact: true}).click();
        await saved;
        scene = await readSaved();
        assert.deepEqual(scene.data.sentences[1], {id: "sentence", text: "Wir lernen jetzt", colour: "blue", underline: "orange",
                                                    mark: "green", mark_word: "lernen", part: "plural"});

        // 9. moving, copying and removing a cell, then renaming one: its arrows and the actions that name it follow
        await press("Move word 2 earlier in the list").click();
        await press("Copy word 1").click();
        await press("Remove word 2").click();
        saved = waitForSave(page, (changed) => changed.data.cells.some((cell) => cell.id === "we"));
        await openMore("Word 3", 3);
        await text("Word 3 name for the animations").fill("we");
        await saved;
        scene = await readSaved();
        assert.deepEqual(scene.data.cells.map((cell) => cell.id), ["du", "ich", "we", "M", "chart", "diagram"]);
        assert.deepEqual(scene.data.arrows.slice(0, 2), [{from: "ich", to: "we"}, {from: "du", to: "we"}]);
        assert.ok(JSON.stringify(scene.animations).includes("\"we\"") && !JSON.stringify(scene.animations).includes("\"wir\""),
                  "the actions that wrote it name it as renamed");

        // 10. actions: each lists only the ids it can name, grouped by kind
        const animationOne = page.locator(".animation", {has: page.getByRole("button", {name: "Add action to animation 1"})});
        await press("Add action to animation 1").click();
        let added = animationOne.locator(".event").last();
        await added.getByRole("combobox").selectOption("go");
        saved = waitForSave(page, (changed) => changed.animations[0].events.at(-1).targets?.[0] === "plural");
        await added.getByRole("group", {name: "Parts of the board"}).getByRole("button", {name: "Part: Plural", exact: true}).click();
        await saved;
        assert.equal(await added.getByRole("group", {name: "Arrows"}).count(), 0, "the camera's move lists no arrows");
        await press("Add action to animation 1").click();
        added = animationOne.locator(".event").last();
        await added.getByRole("combobox").selectOption("point");
        // a new action starts with the first cell chosen, and a point keeps it: it is let go to name the formula's place only
        await added.locator('button[title="du"]').click();      // the button shows "Word: ..."; its id is its title
        saved = waitForSave(page, (changed) => changed.animations[0].events.at(-1).targets?.[0] === "M:entry 1 2");
        await added.getByRole("group", {name: "Rows, columns and entries of a matrix"}).getByRole("button", {name: "(1 2; 3 4), row 1 column 2", exact: true}).click();
        await saved;
        // how the laser marks its target: only a point has it, and "Automatic" leaves the board to choose from the target
        assert.equal(await added.getByRole("spinbutton", {name: /^Laser size/}).count(), 0, "the laser's dot has no size box");
        const laserBox = added.getByLabel(/^Laser of action \d+ of animation 1$/);
        assert.deepEqual(await laserBox.locator("option").allTextContents(),
                         ["Automatic (underline a line of text, circle the rest)", "Underlines it", "Circles it"],
                         "the laser's choice offers no resting dot");
        saved = waitForSave(page, (changed) => changed.animations[0].events.at(-1).trace === "underline");
        await laserBox.selectOption("underline");
        await saved;
        saved = waitForSave(page, (changed) => !("trace" in changed.animations[0].events.at(-1)));
        await laserBox.selectOption("");
        await saved;
        saved = waitForSave(page, (changed) => changed.animations[0].events.at(-1).trace === "circle");
        await laserBox.selectOption("circle");
        await saved;
        await press("Add action to animation 1").click();
        added = animationOne.locator(".event").last();
        await added.getByRole("combobox").selectOption("erase");
        assert.equal(await added.getByLabel(/^Laser of action/).count(), 0, "an erase has no laser choice");
        assert.equal(await added.getByRole("group", {name: "Rows, columns and entries of a matrix"}).count(), 0, "an erase lists no places");
        saved = waitForSave(page, (changed) => changed.animations[0].events.at(-1).targets?.[0] === "M:row 1->M:row 2");
        await added.getByRole("group", {name: "Arrows"}).getByRole("button", {name: "Arrow: (1 2; 3 4), row 1 to (1 2; 3 4), row 2", exact: true}).click();
        await saved;
        scene = await readSaved();
        assert.deepEqual(scene.animations[0].events.slice(-3).map((event) => [event.action, event.targets]),
                         [["go", ["plural"]], ["point", ["M:entry 1 2"]], ["erase", ["M:row 1->M:row 2"]]]);
        assert.equal(scene.animations[0].events.at(-2).trace, "circle", "the point keeps how its laser marks it");

        // 11. nothing runs past the screen, and the live view still draws the scene
        await expectNoSidewaysOverflow(page, "the chalkboard form");
        assert.deepEqual(await findLookFaults(page), [], "the form paints no gradient and no purple");
        await shot("form");
        await showPanel(page, isPhone, "View");
        await page.getByText("Building the view…").waitFor({state: "hidden", timeout: VIEW_READY_LIMIT_MS});
        assert.equal(await page.getByRole("alert").count(), 0, "d2v shows no problem with the scene");
        await shot("view");
      } catch (error) {         // keep what the page looked like and what it had saved, for whoever reads the failure
        mkdirSync(path.join(REPO_ROOT, "temp", "chalkboard-ui"), {recursive: true});
        await page.screenshot({path: path.join(REPO_ROOT, "temp", "chalkboard-ui", `failure-${width}.png`), fullPage: true});
        console.log("the scene as saved:", JSON.stringify(await readSaved()));
        throw error;
      } finally {
        await context.close();
      }
    });
  });
}
