// The design critic's round 1 faults, each checked in a real browser at 1280 px and on a 375 px phone: the "All tools…"
// button inside the screen, the scene list's tool names in words, the Words tab opening on the words, one look for
// every Remove button, the phone's top bar keeping "Make" on the first row, and the start screen leading with the
// user's projects. Screenshots go to temp/design-fixes/.
// Run: node --test --test-timeout=600000 studio/tests/design_fixes.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import "./no_local_settings.mjs";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium} from "playwright";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "design-fixes");
const READY_LIMIT_MS = 60000;
const VIEW_READY_LIMIT_MS = 60000;
const SIZE_LIST = [{name: "desktop", width: 1280, height: 800}, {name: "phone", width: 375, height: 800}];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-design-"));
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
  if (!process.env.MVS_KEEP_BUILT_PAGE) {   // set it to run the tests on the page as it was last built, to see them fail on older code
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

async function openNewProject(page, name) {
  await logIn(page);
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: /^Long/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  await page.frameLocator("iframe[title='Scene page']").locator(".d2v-header").waitFor({timeout: VIEW_READY_LIMIT_MS});
}

for (const size of SIZE_LIST) {
  describe(`the design fixes at ${size.width} px`, () => {
    let page;

    before(async () => {
      page = await browser.newPage({viewport: {width: size.width, height: size.height}});
      await openNewProject(page, `Design ${size.name}`);
    });

    after(async () => page?.close());

    test("the button that opens every tool stands inside the screen (defect)", async () => {
      // Defect: the bar scrolled sideways and "All tools…" sat 242 px past its right edge at 1280 px.
      if (size.name === "phone") {
        await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).click();
        await page.getByRole("button", {name: "Add a part or a scene"}).click();   // round 15: on a phone the bar is in a sheet behind the "+" button
      }
      const box = await page.getByRole("button", {name: "All tools…"}).boundingBox();
      assert.ok(box && box.x >= 0 && box.x + box.width <= size.width, `All tools… at ${JSON.stringify(box)}`);
      await page.screenshot({path: path.join(SHOT_DIR, `bar-${size.name}.png`)});
      if (size.name === "phone") {
        await page.keyboard.press("Escape");
      }
    });

    test("the scene list names a tool in words, never by its code name (defect)", async () => {
      // Defect: the list read "text_card · 0:06" where every other place said "text card".
      if (size.name === "phone") {
        await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "View"}).click();
        await page.getByRole("button", {name: "Add a part or a scene"}).click();   // round 15: on a phone the bar is in a sheet behind the "+" button
      }
      await page.getByRole("toolbar", {name: "Components"}).getByRole("button", {name: "Add word card"}).click();
      if (size.name === "phone") {
        await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Scenes"}).click();
      }
      const listText = await page.getByRole("navigation", {name: "Scenes"}).innerText();
      assert.match(listText, /word card ·/);
      assert.doesNotMatch(listText, /text_card/);
    });

    test("a tool's form names its fields in plain words, never by their code names (defect)", async () => {
      // Defect: the text card's form labelled its fields "kind", "word kind", "myth word", the keys of its data.
      // Fix: each field shows the title its tool's contract gives it ("Kind of card").
      if (size.name === "phone") {
        await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
      }
      await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Tool"}).click();
      const details = page.getByRole("complementary", {name: "Scene details"});
      await details.getByLabel("Kind of card", {exact: true}).waitFor();
      const labelList = await details.locator(".mantine-InputWrapper-label").allInnerTexts();
      for (const codeName of ["kind", "word kind", "myth word", "fact word"]) {
        assert.ok(!labelList.some((label) => label.trim().toLowerCase() === codeName), `a field still reads "${codeName}": ${labelList.join(" | ")}`);
      }
    });

    test("the Words tab opens on the words, with the language last", async () => {
      if (size.name === "phone") {
        await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).click();
      }
      await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Voice"}).click();
      const titleList = await page.locator(".panel-details .section .disclosure-header").allInnerTexts();
      assert.deepEqual(titleList, ["What the voice says", "Write with the model", "Announcer style", "Language and narrator"]);
    });

    test("every Remove button is one square trash button as tall as the input beside it (defect)", async () => {
      // Defect: an animation's Remove was grey text, an action's a bare "✕"; then every Remove was a red word, wider than it
      // needed and shorter than the select beside it. Fix: one red trash icon button, square, at the input's height,
      // whose title names what it removes.
      await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Tool"}).click();
      const lookList = await page.locator(".panel-details button[aria-label^='Remove']").evaluateAll((buttonList) =>
        buttonList.map((button) => {
          const box = button.getBoundingClientRect();
          const input = button.parentElement.querySelector("select, input");
          return {label: button.getAttribute("aria-label"), title: button.title, text: button.innerText.trim(),
                  hasIcon: Boolean(button.querySelector("svg")), width: box.width, height: box.height,
                  inputHeight: input ? input.getBoundingClientRect().height : null,
                  color: getComputedStyle(button).color, border: getComputedStyle(button).borderTopWidth};
        }));
      assert.ok(lookList.length > 0, "the Tool tab shows a Remove button");
      for (const look of lookList) {
        assert.equal(look.text, "", `${look.label} shows no word`);
        assert.ok(look.hasIcon, `${look.label} shows the trash icon`);
        assert.equal(look.title, look.label, `${look.label} names what it removes on hover`);
        assert.ok(Math.abs(look.width - look.height) < 1, `${look.label} is square: ${look.width} by ${look.height}`);
      }
      const besideInput = lookList.filter((look) => look.inputHeight !== null);
      assert.ok(besideInput.length > 0, "a Remove button stands beside a select");
      for (const look of besideInput) {
        assert.ok(Math.abs(look.height - look.inputHeight) < 1, `${look.label} is ${look.height} tall, its input ${look.inputHeight}`);
      }
      assert.equal(new Set(lookList.map((look) => `${look.color} ${look.border}`)).size, 1, JSON.stringify(lookList));
      // Defect: the ↑ and ↓ beside a trash button were small text buttons, shorter than the trash, so the row was uneven.
      const rowList = await page.locator(".panel-details .item-buttons").evaluateAll((rows) => rows.map((row) =>
        [...row.querySelectorAll("button")].map((button) => {
          const box = button.getBoundingClientRect();
          return {label: button.getAttribute("aria-label"), width: box.width, height: box.height};
        })));
      for (const row of rowList) {
        for (const button of row) {
          assert.ok(Math.abs(button.width - button.height) < 1 && Math.abs(button.height - row[0].height) < 1,
                    `${button.label} is ${button.width} by ${button.height}, the row's first ${row[0].height} tall`);
        }
      }
    });

    test("the top bar keeps Make on the logo's row", async () => {
      // Defect: at 375 px "Make" fell onto a row of its own and the project name was cut to 17 letters.
      const logoBox = await page.getByRole("button", {name: "All projects"}).boundingBox();
      const makeBox = await page.getByRole("button", {name: "Make the video"}).boundingBox();
      assert.ok(Math.abs(makeBox.y + makeBox.height / 2 - (logoBox.y + logoBox.height / 2)) < 8,
                `Make at ${makeBox.y}, the logo at ${logoBox.y}`);
      const shareBox = await page.getByRole("button", {name: "Share"}).boundingBox();
      const schemeBox = await page.getByRole("button", {name: "Colour scheme"}).boundingBox();
      assert.equal(Math.round(shareBox.height), Math.round(schemeBox.height), "Share and the colour button share a height");
      await page.screenshot({path: path.join(SHOT_DIR, `top-bar-${size.name}.png`)});
    });

    test("the project name reads as plain text, a click edits it, Enter saves the new name and Escape puts the old one back", async () => {
      const nameBox = page.getByRole("textbox", {name: "Project name"});
      const oldName = `Design ${size.name}`;
      assert.equal(await nameBox.getAttribute("title"), "Rename the project");
      const look = await nameBox.evaluate((element) => { const style = getComputedStyle(element); return `${style.borderTopWidth} ${style.borderTopStyle} ${style.borderTopColor} ${style.backgroundColor}`; });
      assert.match(look, /^(0px |\d+(\.\d+)?px none |\d+(\.\d+)?px solid rgba\(0, 0, 0, 0\) )/, `the name shows no visible input border: ${look}`);
      assert.match(look, /rgba\(0, 0, 0, 0\)$/, `and no input background: ${look}`);
      await nameBox.click();
      await nameBox.press("ControlOrMeta+a");
      await nameBox.pressSequentially("Renamed once");
      await nameBox.press("Escape");
      assert.equal(await nameBox.inputValue(), oldName, "Escape restores the old name");
      assert.equal(await nameBox.evaluate((element) => document.activeElement === element), false, "Escape leaves the box");
      await nameBox.click();
      await nameBox.press("ControlOrMeta+a");
      await nameBox.pressSequentially("Renamed twice");
      await nameBox.press("Enter");
      assert.equal(await nameBox.inputValue(), "Renamed twice", "Enter saves the new name");
      await page.getByRole("button", {name: "Undo the last change"}).click();
      assert.equal(await nameBox.inputValue(), oldName, "one Undo takes the rename back");
    });

    test("the start screen leads with the New project card and shows the projects as cards under it (round 15, D6, replaces the earlier order)", async () => {
      await page.getByRole("button", {name: "All projects"}).click();
      const projectsTop = (await page.getByRole("region", {name: "Your projects"}).boundingBox()).y;
      const formTop = (await page.getByRole("heading", {name: "New project"}).boundingBox()).y;
      assert.ok(formTop < projectsTop, `Your projects at ${projectsTop}, New project at ${formTop}`);
      await page.screenshot({path: path.join(SHOT_DIR, `start-${size.name}.png`), fullPage: true});
    });
  });
}
