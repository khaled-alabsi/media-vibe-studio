// Shared steps of the browser tests: which layout the screen has, how to reach a tool in it, and how to open the history.
import path from "node:path";
import {expect} from "@playwright/test";
import {installFakeModelServer} from "./fake_model_server.js";
import {expectNoLookFaults, expectNoSidewaysOverflow} from "./page_checks.js";

export const SCREENSHOT_DIR = path.resolve(process.cwd(), "../temp/model-server-ui");

export const TOOL_TITLE_DICT = {
  speak: "Speak text", voices: "Voices", transcribe: "Write down a recording", music: "Make music", draw: "Draw a picture",
  "cut-out": "Cut out", points: "Find points", svg: "Redraw as SVG", presenter: "Presenter clip", models: "Models",
};
const GROUP_OF_TOOL = {
  speak: "Sound", voices: "Sound", transcribe: "Sound", music: "Sound", draw: "Pictures", "cut-out": "Pictures", points: "Pictures",
  svg: "Pictures", presenter: "Video", models: "Server",
};

// "wide" (1440 and up), "laptop" (1100), "tablet" (768) or "phone" (under 768).
export function layoutOf(page) {
  const {width} = page.viewportSize();
  return width >= 1440 ? "wide" : width >= 1100 ? "laptop" : width >= 768 ? "tablet" : "phone";
}

// Press a control the way the device does: a tap on a touch screen, a click with a mouse.
export async function press(locator) {
  const hasTouch = await locator.page().evaluate(() => navigator.maxTouchPoints > 0);
  if (hasTouch) {
    await locator.tap();
  } else {
    await locator.click();
  }
}

// Open the page with the stand-in model server and wait until the tool has its title.
export async function openApp(page, toolId = "speak", serverOptions = {}) {
  const server = await installFakeModelServer(page, serverOptions);
  await page.goto(`/#/${toolId}`);
  await expect(page.getByRole("heading", {level: 1, name: TOOL_TITLE_DICT[toolId]})).toBeVisible();
  return server;
}

// Reach a tool through the screen's own navigation: the rail, the menu button, or the bottom bar and the tool picker.
export async function goToTool(page, toolId) {
  const layout = layoutOf(page);
  const title = TOOL_TITLE_DICT[toolId];
  if (layout === "tablet") {
    await press(page.getByRole("button", {name: "Open the list of tools"}));
    await press(page.getByRole("link", {name: title, exact: true}));
  } else if (layout === "phone") {
    await press(page.getByRole("tab", {name: GROUP_OF_TOOL[toolId]}));
    const switcher = page.getByRole("radio", {name: title, exact: true});
    const dropdown = page.locator("input[aria-label='Tool in this group']");
    if (await switcher.count()) {
      await press(switcher.first());
    } else if (await dropdown.count()) {
      if ((await dropdown.inputValue()) !== title) {
        await press(dropdown);
        await press(page.getByRole("option", {name: title, exact: true}));
      }
    }
  } else {
    await press(page.getByRole("link", {name: title, exact: true}));
  }
  await expect(page.getByRole("heading", {level: 1, name: title})).toBeVisible();
}

// Make the history visible: a column on a wide screen, a drawer on every other.
export async function openHistory(page) {
  if (layoutOf(page) !== "wide") {
    await press(page.getByRole("button", {name: "Open the history"}));
  }
  const panel = page.getByRole("heading", {name: "History", exact: true}).last();
  await expect(panel).toBeVisible();
  await waitUntilStill(page.getByRole("dialog"));   // a drawer slides in; measure and shoot only when it stands
}

// Wait until an element's box is the same on two checks one animation frame apart (and, when it is a drawer, has come in).
export async function waitUntilStill(locator) {
  if ((await locator.count()) === 0) {
    return;
  }
  await expect.poll(async () => {
    const first = await locator.first().boundingBox();
    await locator.page().evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    const second = await locator.first().boundingBox();
    return Boolean(first && second && first.x === second.x && first.y === second.y && first.width === second.width && first.height === second.height);
  }).toBe(true);
}

export async function closeHistory(page) {
  if (layoutOf(page) !== "wide") {
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog", {name: "History"})).toBeHidden();
  }
}

// The checks every screen state must pass, then a screenshot named for the project, the colour scheme and the state.
export async function checkAndShoot(page, testInfo, name) {
  // let every transition end (a menu fades in, a drawer slides in); a spinner that never ends is given 2 seconds
  await page.evaluate(() => Promise.race([
    Promise.all(document.getAnimations().map((animation) => animation.finished.catch(() => {}))),
    new Promise((resolve) => setTimeout(resolve, 2000)),
  ]));
  const scheme = await page.evaluate(() => document.documentElement.getAttribute("data-mantine-color-scheme"));
  const where = `${testInfo.project.name} ${scheme} ${name}`;
  await expectNoSidewaysOverflow(page, where);
  await expectNoLookFaults(page, where);
  await page.screenshot({path: path.join(SCREENSHOT_DIR, `${testInfo.project.name}-${scheme}-${name}.png`)});
}

// Wait until the model list has loaded: the memory choice shows, whatever the tool.
export async function waitForModels(page) {
  await expect(page.getByRole("switch", {name: /^Keep both loaded/}).first()).toBeVisible();
}

export async function expectModelButton(page, name) {
  await expect(page.getByRole("button", {name: new RegExp(`^[A-Za-z ]+: ${name}$`)})).toBeVisible();
}
