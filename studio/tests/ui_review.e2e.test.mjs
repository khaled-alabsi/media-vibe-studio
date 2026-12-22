// The UI review's fixes, each checked in a real browser at 1280 px, 768 px and on a 375 px phone with touch: every box has a name,
// the help beside a field opens when it is clicked or tapped, the keyboard keys of the scene list and of the details (Delete removes
// the item the focus is on, never while the person types), one scroll area in the tool picker, the timeline's blocks join with a radius
// only at its two ends, a drag of a scene never takes the text selection of a box, and every button has a background and a border.
// Screenshots go to temp/ui-review/.
// Run: node --test --test-timeout=600000 studio/tests/ui_review.e2e.test.mjs
// Set MVS_KEEP_BUILT_PAGE=1 to run on the page as it was last built, to see the tests fail on older code.
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "ui-review");
const READY_LIMIT_MS = 180000;
const VIEW_READY_LIMIT_MS = 60000;
const SIZE_LIST = [{name: "desktop", options: {viewport: {width: 1280, height: 800}}, isPhone: false},
                   {name: "tablet", options: {viewport: {width: 768, height: 900}}, isPhone: false},
                   {name: "phone", options: devices["iPhone 13"], isPhone: true}];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-ui-review-"));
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
}

// The boxes of the page that have neither a name nor an id: what a browser warns about.
async function findUnnamedBoxes(page) {
  return page.evaluate(() => [...document.querySelectorAll("input, select, textarea")]
    .filter((box) => !box.getAttribute("name") && !box.id && box.getAttribute("aria-hidden") !== "true")
    .map((box) => `${box.tagName.toLowerCase()} ${box.getAttribute("aria-label") || box.getAttribute("placeholder") || ""}`));
}

// The boxes of the page with no `name`: a name is what a browser's form memory and a password manager read.
async function findNamelessBoxes(page) {
  return page.evaluate(() => [...document.querySelectorAll("input, select, textarea")]
    .filter((box) => !box.getAttribute("name") && box.type !== "hidden" && box.getAttribute("aria-hidden") !== "true")
    .map((box) => `${box.tagName.toLowerCase()} ${box.getAttribute("aria-label") || box.getAttribute("placeholder") || box.id || ""}`));
}

for (const size of SIZE_LIST) {
  const isTabbed = size.isPhone || size.options.viewport.width <= 820;
  describe(`the UI review fixes at ${size.name}`, () => {
    let context;
    let page;
    const click = (locator) => (size.isPhone ? locator.tap() : locator.click());
    const showPanel = async (panelName) => {
      if (isTabbed) {
        await click(page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: panelName}));
      }
    };
    const showPart = async (partName) => {
      await showPanel("Details");
      await click(page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: partName}));
    };
    const addTextCardScene = async () => {
      if (isTabbed) {
        await showPanel("View");
        await click(page.getByRole("button", {name: "Add a part or a scene"}));
      }
      await click(page.getByRole("toolbar", {name: "Components"}).getByRole("button", {name: "Add word card"}));
    };
    const readTitles = async () => {
      await showPanel("Scenes");
      return page.getByRole("navigation", {name: "Scenes"}).locator(".scene-text strong").allTextContents();
    };
    const shot = (name) => page.screenshot({path: path.join(SHOT_DIR, `${name}-${size.name}.png`)});

    before(async () => {
      context = await browser.newContext(size.options);
      page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      await logIn(page);
    });

    after(async () => {
      await context?.close();
    });

    test("the new-project page has an (i) button that opens its help when it is clicked or tapped, and every box has a name (defect)", async () => {
      // Defect: the page printed a paragraph under every field, and the boxes had no name for the browser's form memory.
      // Fix: each paragraph is behind an (i) button beside its label, and each box carries a name.
      const info = page.getByRole("button", {name: "About: What is the video about?"});
      await info.waitFor();
      assert.equal(await page.getByText(/Optional\. Write it and the model plans the scenes/).count(), 0, "the help is closed at first");
      await click(info);
      await page.getByText(/Optional\. Write it and the model plans the scenes/).waitFor();
      await shot("new-project-help");
      await page.keyboard.press("Escape");
      await page.getByText(/Optional\. Write it and the model plans the scenes/).waitFor({state: "detached"});
      assert.deepEqual(await findNamelessBoxes(page), [], "every box on the new-project page has a name");
      await expectNoSidewaysOverflow(page, "the new-project page");
    });

    test("the editor opens with every box named, the top bar in three groups, and a single scene creation", async () => {
      await page.getByLabel("Project name").fill(`Review ${size.name}`);
      await page.getByRole("radio", {name: /^Long/}).click();
      await page.getByRole("button", {name: "Create project"}).click();
      await page.getByRole("button", {name: "All projects"}).waitFor();
      await page.frameLocator("iframe[title='Scene page']").locator(".d2v-header").waitFor({timeout: VIEW_READY_LIMIT_MS});
      await showPanel("Scenes");
      assert.equal(await page.getByRole("button", {name: "+ Scene"}).count(), 0, "the scene list has no second way to add a scene");
      for (const part of ["Tool", "Voice", "Avatar", "Scene"]) {
        await showPart(part);
        assert.deepEqual(await findNamelessBoxes(page), [], `every box of the ${part} part has a name`);
      }
      assert.deepEqual(await findUnnamedBoxes(page), []);
      if (!isTabbed) {
        const bar = page.locator(".top-bar");
        assert.equal(await bar.locator(".bar-group").count(), 3, "history, panels, share and make");
        assert.equal(await bar.locator(".bar-divider").count(), 3, "a line between two groups and before the colour menu");
        for (const name of ["Undo the last change", "Scenes", "Details", "Stage only"]) {
          assert.equal(await bar.getByRole("button", {name}).locator("svg").count(), 1, `${name} has an icon`);
        }
      }
      await expectNoSidewaysOverflow(page, "the editor");
      await shot("editor");
    });

    test("the first part of the details sits under the tabs with one line between them, not two (defect)", async () => {
      // Defect: the first section's top line sat right under the tabs' bottom line, a double line.
      // Fix: the first section has no top line, and a little room under the tabs.
      await showPart("Tool");
      const tabs = page.locator(".component-tabs");
      const first = page.locator(".details > .section").first();
      const border = await first.evaluate((element) => getComputedStyle(element).borderTopWidth);
      assert.equal(border, "0px", "no top line on the first section");
      const gap = (await first.boundingBox()).y - (await tabs.boundingBox()).y - (await tabs.boundingBox()).height;
      assert.ok(gap >= 4, `room under the tabs: ${gap} px`);
    });

    test("a section of the details is a button with a chevron that folds it, and not a native details element (defect)", async () => {
      // Defect: the sections were native details elements with the browser's own arrow.
      // Fix: each is a Mantine accordion item; its header is a button that says whether it is expanded.
      await showPart("Tool");
      assert.equal(await page.locator(".details details").count(), 0, "no native details element in the details panel");
      const header = page.locator(".details .section .disclosure-header").first();
      assert.equal(await header.evaluate((element) => element.tagName), "BUTTON");
      const before = await header.getAttribute("aria-expanded");
      await click(header);
      assert.notEqual(await header.getAttribute("aria-expanded"), before, "one click folds or opens it");
      await click(header);
      assert.equal(await header.getAttribute("aria-expanded"), before);
    });

    test("every button has a background colour and a border (defect)", async () => {
      // Defect: some buttons were bare text and others had a tint, so a bar showed three kinds of button.
      // Fix: one variant for every button, and a toggle that is on shows it with the border.
      await showPanel("Details");
      const bare = await page.evaluate(() => [...document.querySelectorAll("button.mantine-Button-root, button.mantine-ActionIcon-root")]
        .filter((button) => button.offsetParent !== null && !button.disabled)
        .filter((button) => {
          const style = getComputedStyle(button);
          return style.backgroundColor === "rgba(0, 0, 0, 0)" || style.borderTopWidth === "0px" || style.borderTopStyle === "none";
        })
        .map((button) => button.getAttribute("aria-label") || button.textContent.trim()));
      assert.deepEqual(bare, [], "no visible button without a background or a border");
    });

    test("scenes are added from the component bar only, and the timeline has one round card per scene whose animations join with a radius at the row's two ends only (defect)", async () => {
      // Defect: the timeline's blocks were the parts of a scene, round on every side with a gap between them, so a scene had no block of its own.
      // Fix: each scene is one card (round, with a gap to the next card) and its animations are smaller blocks inside it that touch, and only the
      // first animation's left corners and the last animation's right corners are round.
      await addTextCardScene();
      await addTextCardScene();
      assert.equal((await readTitles()).length, 3);
      await showPanel("View");
      const cards = page.locator(".timeline-scene-card");
      assert.equal(await cards.count(), 3, "one card for each scene");
      const cardBoxes = [];
      for (let index = 0; index < 3; index += 1) {
        assert.notEqual(await cards.nth(index).evaluate((element) => getComputedStyle(element).borderTopLeftRadius), "0px", `card ${index + 1} is round`);
        cardBoxes.push(await cards.nth(index).boundingBox());
      }
      assert.ok(cardBoxes[1].x - (cardBoxes[0].x + cardBoxes[0].width) >= 2, "a gap between two cards");
      for (let sceneIndex = 0; sceneIndex < 3; sceneIndex += 1) {   // a text card has one animation; a scene of several animations is checked in timeline_two_strips.e2e.test.mjs
        const animations = page.locator(".timeline-scene").nth(sceneIndex).locator(".timeline-animation");
        const count = await animations.count();
        assert.ok(count >= 1, `scene ${sceneIndex + 1} has an animation inside its card`);
        const radii = [];
        for (let index = 0; index < count; index += 1) {
          radii.push(await animations.nth(index).evaluate((element) => {
            const style = getComputedStyle(element);
            return [style.borderTopLeftRadius, style.borderTopRightRadius, style.borderBottomRightRadius, style.borderBottomLeftRadius];
          }));
        }
        assert.ok(radii[0][0] !== "0px" && radii[0][3] !== "0px", "the first animation is round at its left");
        assert.ok(radii[count - 1][1] !== "0px" && radii[count - 1][2] !== "0px", "the last animation is round at its right");
        if (count > 1) {
          assert.deepEqual([radii[0][1], radii[0][2]], ["0px", "0px"], "and the first animation is square at its right");
        }
        for (let index = 1; index < count - 1; index += 1) {
          assert.deepEqual(radii[index], ["0px", "0px", "0px", "0px"], `animation ${index + 1} is square on every side`);
        }
        for (let index = 1; index < count; index += 1) {
          const [before, after] = [await animations.nth(index - 1).boundingBox(), await animations.nth(index).boundingBox()];
          assert.ok(after.x - (before.x + before.width) <= 0.5, "no gap between two animations");
        }
      }
      await shot("timeline");
    });

    test("the words line under the stage has room above it", async () => {
      await showPanel("View");
      const strip = page.locator(".words-strip");
      await strip.waitFor({state: "attached"});     // a phone's View tab hides the strip, its margin still reads
      const margin = await strip.evaluate((element) => parseFloat(getComputedStyle(element).marginTop));
      assert.ok(margin >= 8, `room above the words line: ${margin} px`);
    });

    test("the tool picker has one scroll area, not two (defect)", async () => {
      // Defect: the dialog and the list of tools inside it each had a scroll bar.
      // Fix: the dialog does not scroll; only the list under the search box does.
      await showPanel("View");
      if (isTabbed) {
        await click(page.getByRole("button", {name: "Add a part or a scene"}));
      }
      await click(page.getByRole("button", {name: "All tools…"}));
      const dialog = page.locator("[role=dialog].tool-picker-content");
      await dialog.getByRole("searchbox", {name: "Search tools"}).waitFor();
      const scrollers = await dialog.evaluate((root) => [root, ...root.querySelectorAll("*")]
        .filter((element) => {
          const style = getComputedStyle(element);
          return (style.overflowY === "auto" || style.overflowY === "scroll") && element.scrollHeight > element.clientHeight + 1;
        }).map((element) => element.className));
      assert.ok(scrollers.length <= 1, `at most one scrolling area, found: ${scrollers.join(" | ")}`);
      await shot("tool-picker");
      await page.keyboard.press("Escape");
      await dialog.waitFor({state: "detached"});
      if (isTabbed) {
        await page.keyboard.press("Escape");   // the sheet the picker was opened from
        await page.locator("[role=dialog]").first().waitFor({state: "detached"});
      }
    });

    test("the scene cards move the focus with the arrow keys, and Delete removes the scene the focus is on", async () => {
      if (size.isPhone) {
        return;   // a phone has no keyboard; the keys are checked at the two keyboard widths
      }
      await showPanel("Scenes");
      const cards = page.locator(".scene-card");
      assert.equal(await cards.count(), 3);
      await cards.nth(0).focus();
      await page.keyboard.press("ArrowDown");
      assert.equal(await cards.nth(1).evaluate((element) => element === document.activeElement), true, "ArrowDown moves to the next card");
      await page.keyboard.press("End");
      assert.equal(await cards.nth(2).evaluate((element) => element === document.activeElement), true, "End moves to the last card");
      await page.keyboard.press("Home");
      assert.equal(await cards.nth(0).evaluate((element) => element === document.activeElement), true, "Home moves to the first card");
      await cards.nth(1).focus();
      await page.keyboard.press("Delete");
      await page.waitForFunction(() => document.querySelectorAll(".scene-card").length === 2);
      assert.equal((await readTitles()).length, 2, "Delete removed the scene the focus was on");
      await page.getByRole("button", {name: "Undo", exact: true}).click();
      await page.waitForFunction(() => document.querySelectorAll(".scene-card").length === 3);
    });

    test("Delete types in a box and removes nothing there, and removes the item of the details the focus is on", async () => {
      if (size.isPhone) {
        return;
      }
      await showPanel("Scenes");
      await click(page.locator(".scene-card").first());
      await showPart("Voice");
      await page.getByRole("button", {name: "+ Animation"}).click();
      await page.getByRole("button", {name: "Remove animation 2"}).waitFor();
      const words = page.getByRole("textbox", {name: "What the voice says in animation 2"});
      await words.fill("one two");
      await words.evaluate((box) => box.setSelectionRange(0, 0));      // the Home key moves no cursor in a Mac's browser
      await words.press("Delete");
      assert.equal(await words.inputValue(), "ne two", "the key deleted a letter in the box");
      assert.equal(await page.getByRole("button", {name: "Remove animation 2"}).count(), 1, "and no animation was removed");
      await page.getByRole("button", {name: "Remove animation 2"}).focus();
      await page.keyboard.press("Delete");
      await page.getByRole("button", {name: "Remove animation 2"}).waitFor({state: "detached"});
    });

    test("a dragged scene carries its own kind of data, and a box inside the timeline's reach still selects its text (defect)", async () => {
      // Defect: a scene dragged in the list carried plain text and dropped into a text box as words.
      // Fix: the scene carries its own data type, so a box never takes it, and a drop outside the list does nothing.
      if (size.isPhone) {
        return;
      }
      await showPanel("Scenes");
      const types = await page.locator(".scene-card").first().evaluate((card) => {
        const transfer = new DataTransfer();
        card.dispatchEvent(new DragEvent("dragstart", {bubbles: true, dataTransfer: transfer}));
        return [...transfer.types];
      });
      assert.deepEqual(types, ["application/x-mvs-scene"], "only the scene's own data type");
      await click(page.locator(".scene-card").first());
      await showPart("Tool");
      const title = page.getByRole("textbox", {name: "Scene title"});
      await title.fill("Heart");
      await title.selectText();
      const selected = await title.evaluate((box) => box.value.slice(box.selectionStart, box.selectionEnd));
      assert.equal(selected, "Heart", "the text of a box can be selected");
    });
  });
}
