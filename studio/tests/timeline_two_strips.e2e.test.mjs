// The timeline's two strips, checked in a real browser at three widths: the play strip (a time ruler with the play line and its grab head) is
// above the scene strip; the grip of each scene sits on top of the scene's box; the grab head moves the play line and selects no text; a
// scene dragged by its grip never moves the play line, and the line that shows where it lands stands over the animations.
// Run: node --test --test-timeout=900000 studio/tests/timeline_two_strips.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium} from "playwright";
import * as model from "../web/src/project_model.js";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const READY_LIMIT_MS = 180000;
const ACT_LIMIT_MS = 12000;           // one action or one wait of a test: the page answers inside this or the test fails
const SIZE_LIST = [{name: "1440", width: 1440, height: 900}, {name: "1100", width: 1100, height: 800}, {name: "768", width: 768, height: 1024}];

let browser;
let serverProcess;
let serverUrl;
let projectsDir;
let catalogue;
let folder;

function startStudio() {
  projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-two-strips-"));
  return new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
    const limit = setTimeout(() => reject(new Error("the studio printed no ready line")), READY_LIMIT_MS);
    serverProcess.on("exit", (code) => reject(new Error(`the studio ended with ${code}`)));
    serverProcess.stdout.on("data", (chunk) => {
      const match = String(chunk).match(/Media Vibe Studio on (http:\/\/[^/]+)\//);
      if (match) {
        clearTimeout(limit);
        resolve(match[1]);
      }
    });
  });
}

async function logIn(page) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Create project"}).waitFor();
}

function makeScene(project, toolName, number) {
  const entry = catalogue.templates.find((one) => one.name === toolName);
  const scene = model.buildSceneFromTemplate(entry, `scene-${number}`, `Scene ${number} ${toolName}`, project.resolution);
  scene.animations = scene.animations.map((animation, index) => ({...animation, words: `Scene ${number} sentence ${index + 1} says one short thing.`}));
  return scene;
}

before(async () => {
  const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
  assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  serverUrl = await startStudio();
  browser = await chromium.launch();
  const page = await browser.newPage();
  await logIn(page);
  catalogue = await (await page.request.get(`${serverUrl}/api/templates`)).json();
  const made = await (await page.request.post(`${serverUrl}/api/projects`, {data: {name: "Two strips", kind: "long"}})).json();
  const project = await (await page.request.get(`${serverUrl}/api/projects/${made.folder}`)).json();
  project.scenes = ["chapter", "pie", "flowchart", "matrix"].map((name, index) => makeScene(project, name, index + 1));
  assert.equal((await page.request.put(`${serverUrl}/api/projects/${made.folder}`, {data: project})).status(), 200);
  folder = made.folder;
  await page.close();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  if (projectsDir) {
    rmSync(projectsDir, {recursive: true, force: true});
  }
});

async function openEditor(size) {
  const context = await browser.newContext({viewport: {width: size.width, height: size.height}, reducedMotion: "reduce"});
  const page = await context.newPage();
  page.setDefaultTimeout(ACT_LIMIT_MS);
  await logIn(page);
  await page.goto(`${serverUrl}/#/project/${folder}`);
  await page.reload();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  await page.locator(".timeline-scene").nth(3).waitFor();
  return {context, page};
}

const boxOf = async (locator) => locator.evaluate((element) => {
  const {left, top, right, bottom, width, height} = element.getBoundingClientRect();
  return {left, top, right, bottom, width, height};
});
const readTitles = (page) => page.locator(".timeline-scene-title").allInnerTexts();

for (const size of SIZE_LIST) {
  describe(`the two strips at ${size.name}`, () => {
    test(`the play strip is above the scene strip, each grip sits on top of its scene box, and the play line has a grab head on the ruler (defect) ${size.name}`, async () => {
      // Defect: the play line stood behind the scene boxes with nothing to grab, the scenes were dragged by their title text, and the line that
      // showed where a scene lands was a shadow behind the animations. Fix: a ruler strip above the scene strip carries the play line and its grab
      // head; a grip on top of each scene box is the only thing that drags the scene; the landing line is drawn over the animations.
      const {context, page} = await openEditor(size);
      const ruler = await boxOf(page.getByRole("slider", {name: "Play position"}));
      const scenes = await boxOf(page.locator(".timeline-scenes"));
      assert.ok(ruler.bottom <= scenes.top + 0.5, `the ruler (ends ${ruler.bottom}) is above the scene strip (starts ${scenes.top})`);
      const sceneCount = await page.locator(".timeline-scene").count();
      assert.equal(sceneCount, 4);
      assert.equal(await page.locator(".timeline [draggable=true]").count(), sceneCount, "only the grips drag");
      assert.equal(await page.locator(".timeline-scene-handle[draggable=true]").count(), sceneCount, "and a grip is what drags");
      for (let index = 0; index < sceneCount; index += 1) {
        const block = await boxOf(page.locator(".timeline-scene").nth(index));
        const grip = page.locator(".timeline-scene-handle").nth(index);
        const gripBox = await boxOf(grip);
        const firstAnimation = await boxOf(page.locator(".timeline-scene").nth(index).locator(".timeline-animation").first());
        assert.ok(gripBox.left >= block.left - 1 && gripBox.right <= block.right + 1, `grip ${index + 1} lies inside its scene's box`);
        assert.ok(gripBox.bottom <= firstAnimation.top + 0.5, `grip ${index + 1} sits on top of the animations, not behind them`);
        const isGripHit = await grip.evaluate((element) => {
          const rect = element.getBoundingClientRect();
          return element.contains(document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2));
        });
        assert.ok(isGripHit, `the point at the middle of grip ${index + 1} is the grip itself`);
      }
      // one card per scene: its title on it, as long as the scene's time, its animations inside it as smaller blocks
      assert.equal(await page.locator(".timeline-scene-card").count(), sceneCount, "one card for each scene");
      const secondList = await page.locator(".timeline-scene").evaluateAll((list) => list.map((element) => Number(element.dataset.seconds)));
      const widthList = [];
      for (let index = 0; index < sceneCount; index += 1) {
        const card = await boxOf(page.locator(".timeline-scene-card").nth(index));
        widthList.push(card.width);
        const title = await boxOf(page.locator(".timeline-scene-card").nth(index).locator(".timeline-scene-title"));
        assert.ok(title.left >= card.left && title.right <= card.right + 0.5 && title.top >= card.top && title.bottom <= card.bottom, `card ${index + 1} carries its title`);
        const animationList = page.locator(".timeline-scene-card").nth(index).locator(".timeline-animation");
        assert.ok(await animationList.count() >= 1, `card ${index + 1} holds its animations`);
        for (let at = 0; at < await animationList.count(); at += 1) {
          const animation = await boxOf(animationList.nth(at));
          assert.ok(animation.left >= card.left && animation.right <= card.right + 0.5 && animation.top >= title.bottom - 0.5 && animation.bottom <= card.bottom, `animation ${at + 1} lies inside card ${index + 1}, under its title`);
          assert.ok(animation.height < card.height, "an animation is a smaller block than its card");
        }
      }
      for (let index = 1; index < sceneCount; index += 1) {
        const expected = secondList[index] / secondList[0];
        assert.ok(Math.abs(widthList[index] / widthList[0] - expected) <= expected * 0.1 + 0.1, `card ${index + 1} is as long as its scene's time: ${widthList} for ${secondList}`);
      }
      // the animations of one scene touch, and only the row's two ends are round
      const cornerList = await page.locator(".timeline-scene").nth(2).locator(".timeline-animation").evaluateAll((list) => list.map((element) => {
        const style = getComputedStyle(element);
        return {left: element.getBoundingClientRect().left, right: element.getBoundingClientRect().right, round: [style.borderTopLeftRadius, style.borderTopRightRadius, style.borderBottomRightRadius, style.borderBottomLeftRadius].map((one) => one !== "0px")};
      }));
      assert.equal(cornerList.length, 3, "the third scene has three animations");
      assert.deepEqual(cornerList.map((one) => one.round), [[true, false, false, true], [false, false, false, false], [false, true, true, false]], "round only at the two ends of the row");
      assert.ok(cornerList[1].left - cornerList[0].right <= 0.5 && cornerList[2].left - cornerList[1].right <= 0.5, "no gap between two animations");
      const head = page.getByTestId("playhead-handle");
      const headBox = await boxOf(head);
      const lineBox = await boxOf(page.getByTestId("playhead"));
      assert.ok(headBox.top >= ruler.top - 0.5 && headBox.bottom <= ruler.bottom + 0.5, "the grab head stands on the ruler");
      assert.ok(lineBox.top <= ruler.top + 0.5 && lineBox.bottom >= scenes.bottom - 0.5, "the line hangs from the ruler through the whole scene strip");
      assert.ok(await head.evaluate((element) => {
        const rect = element.getBoundingClientRect();
        return element === document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 3);
      }), "the head takes the pointer");
      await expectNoSidewaysOverflow(page, "the timeline");
      // An animation's block shows a small icon and no visible word "animation"; its title and its label still say it in full words.
      const blockList = page.locator(".timeline-animation");
      for (let at = 0; at < await blockList.count(); at += 1) {
        const block = blockList.nth(at);
        assert.equal(await block.locator("svg").count(), 1, `block ${at + 1} shows an icon`);
        assert.doesNotMatch(await block.innerText(), /animation/i, `block ${at + 1} shows no visible word "animation"`);
        assert.match(await block.getAttribute("title"), /^Animation \d+/, `block ${at + 1} keeps the full words in its title`);
        assert.match(await block.getAttribute("aria-label"), /animation \d+/i, `block ${at + 1} keeps the full words in its label`);
      }
      await context.close();
    });

    test(`dragging the grab head or the ruler moves only the play line and selects no text (defect) ${size.name}`, async () => {
      // Defect: a drag at the timeline selected or dragged the scene's title text and the play line did not move with the pointer. Fix: the grab
      // head and the ruler move the line and the animation under it; while it is dragged the page selects no text.
      const {context, page} = await openEditor(size);
      const titlesBefore = await readTitles(page);
      const before = (await boxOf(page.getByTestId("playhead"))).left;
      const headBox = await boxOf(page.getByTestId("playhead-handle"));
      const secondScene = await boxOf(page.locator(".timeline-scene").nth(1));   // the second scene is in view at every width
      const startY = headBox.top + headBox.height / 3;
      await page.mouse.move(headBox.left + headBox.width / 2, startY);
      await page.mouse.down();
      await page.mouse.move(secondScene.left + secondScene.width / 2, startY + 3, {steps: 12});
      assert.ok(await page.evaluate(() => document.documentElement.classList.contains("is-dragging-timeline")), "the page is marked as dragging");
      assert.equal(await page.locator(".timeline-scene-title").first().evaluate((element) => getComputedStyle(element).userSelect), "none",
                   "no text is selectable while the line is dragged");
      assert.ok((await boxOf(page.getByTestId("playhead"))).left > before + 50, "the line follows the pointer");
      await page.mouse.up();
      assert.equal(await page.evaluate(() => String(window.getSelection())), "", "no text was selected");
      assert.equal(await page.evaluate(() => document.documentElement.classList.contains("is-dragging-timeline")), false, "the mark is gone after the drop");
      await page.locator(".timeline-scene.selected").nth(0).waitFor();
      assert.equal(await page.locator(".timeline-animation.chosen").getAttribute("data-scene"), "1", "the scene under the line is the chosen scene");
      assert.deepEqual(await readTitles(page), titlesBefore, "no scene moved");
      // a press on the ruler itself, away from the head, and a drag from there back into the first scene
      const ruler = await boxOf(page.getByRole("slider", {name: "Play position"}));
      const firstScene = await boxOf(page.locator(".timeline-scene").nth(0));
      await page.mouse.move(firstScene.left + 10, ruler.bottom - 3);
      await page.mouse.down();
      await page.mouse.move(firstScene.left + firstScene.width / 2, ruler.bottom - 3, {steps: 6});
      await page.mouse.up();
      await page.locator(".timeline-scene").nth(0).locator(".timeline-animation.chosen").waitFor();
      assert.equal(await page.evaluate(() => String(window.getSelection())), "", "no text was selected by the ruler either");
      await context.close();
    });

    test(`a scene dragged by its grip never moves the play line, and its landing line stands over the animations (defect) ${size.name}`, async () => {
      // Defect: dragging a scene showed a landing shadow behind the animations and the dragged text, not the landing place. Fix: the landing line is drawn
      // over the animations across the scene strip, and the play line stays where it was until the scene is dropped.
      const {context, page} = await openEditor(size);
      await page.locator(".timeline-scene").nth(1).locator(".timeline-animation").first().click();
      await page.locator(".timeline-scene.selected").nth(0).waitFor();
      await page.locator(".timeline-scene").nth(1).locator(".timeline-animation.chosen").waitFor();
      const lineBefore = (await boxOf(page.getByTestId("playhead"))).left;
      const selectedBefore = await page.locator(".timeline-scene.selected").getAttribute("aria-label");
      const grip = await boxOf(page.locator(".timeline-scene-handle").first());
      const secondScene = await boxOf(page.locator(".timeline-scene").nth(1));   // the second scene is in view at every width; the strip scrolls sideways when it is wide
      await page.mouse.move(grip.left + grip.width / 2, grip.top + grip.height / 2);
      await page.mouse.down();
      await page.mouse.move(secondScene.left + secondScene.width / 2, grip.top + 40, {steps: 10});
      await page.mouse.move(secondScene.right - 6, grip.top + 40, {steps: 4});
      const dropLine = page.getByTestId("drop-line");
      await dropLine.waitFor();
      const lineBox = await boxOf(dropLine);
      const animationsBox = await boxOf(page.locator(".timeline-animations").nth(1));
      assert.ok(lineBox.top <= animationsBox.top && lineBox.bottom >= animationsBox.bottom, "the landing line covers the animations' height");
      const layers = await page.evaluate(() => ({line: Number(getComputedStyle(document.querySelector("[data-testid=drop-line]")).zIndex),
                                                 animations: Math.max(...[...document.querySelectorAll(".timeline-animation")].map((one) => Number(getComputedStyle(one).zIndex) || 0))}));
      assert.ok(layers.line > layers.animations, `the landing line (layer ${layers.line}) is above every animation (layer ${layers.animations})`);
      assert.equal((await boxOf(page.getByTestId("playhead"))).left, lineBefore, "the play line did not move while a scene was dragged");
      assert.equal(await page.locator(".timeline-scene.selected").getAttribute("aria-label"), selectedBefore, "and the chosen scene did not change");
      await page.mouse.up();
      assert.deepEqual(await readTitles(page), ["1 Scene 2 pie", "2 Scene 1 chapter", "3 Scene 3 flowchart", "4 Scene 4 matrix"], "the first scene went after the second one");
      const movedWords = await page.locator(".timeline-scene").nth(1).locator(".timeline-animation span").allInnerTexts();
      assert.ok(movedWords.length >= 1 && movedWords.every((text) => text.startsWith("Scene 1 sentence")), `its animations went with it: ${movedWords}`);
      await context.close();
    });
  });
}
