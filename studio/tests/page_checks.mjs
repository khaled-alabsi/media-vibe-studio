// Checks of a studio page that every browser test of the studio runs: nothing runs past the screen's side, and nothing
// paints a gradient or a violet, indigo or purple colour.
import assert from "node:assert/strict";
import {beforeEach} from "node:test";
import "./no_local_settings.mjs";

const PURPLE_RANGE = [250, 335];        // indigo, violet, purple and the pink next to it, in degrees of hue

const QUIET_MS = 500;                   // no request open for this long: the page asks for nothing more by itself
const LOOK_EVERY_MS = 100;

// Follow the page's requests from now on, and give me a function that waits until the server has answered every one. When it has not in time, the
// error names the requests still open. (Playwright's own "networkidle" names none, so a page that never settled could not be explained.)
function followRequests(page) {
  const openSet = new Set();
  let lastChange = Date.now();
  const note = (change) => (request) => {
    change(request);
    lastChange = Date.now();
  };
  page.on("request", note((request) => openSet.add(request)));
  page.on("requestfinished", note((request) => openSet.delete(request)));
  page.on("requestfailed", note((request) => openSet.delete(request)));

  return async function waitUntilAnswered(limitMs = 120000) {
    const end = Date.now() + limitMs;
    while (openSet.size > 0 || Date.now() - lastChange < QUIET_MS) {
      if (Date.now() > end) {
        throw new Error(`after ${limitMs / 1000} s the page still waits for: ${[...openSet].map((request) => `${request.method()} ${request.url()}`).join(", ") || "nothing, but it keeps asking"}`);
      }
      await page.waitForTimeout(LOOK_EVERY_MS);
    }
  };
}

// What a group of tests on one page gives to `afterEach`: each test ends when the server has answered everything the page asked it. `readPage` gives the page,
// which the group opens in its `before`; its requests are followed from the first test on.
export function endWhenAnswered(readPage) {
  let waitUntilAnswered = null;
  beforeEach(() => { waitUntilAnswered = waitUntilAnswered ?? followRequests(readPage()); });
  return async () => waitUntilAnswered();
}

// Give the thing at the path ("nodes.1") another name in the content's JSON: the form asks for no name of a thing that has words of its own.
export async function renameInJson(details, path, name) {
  await details.getByRole("button", {name: "Edit as JSON"}).click();
  const box = details.getByLabel("Content as JSON", {exact: true});
  const data = JSON.parse(await box.inputValue());
  path.split(".").reduce((part, key) => part[key], data).id = name;
  await box.fill(JSON.stringify(data));
  await details.getByRole("button", {name: "Show as form"}).click();
}

// Nothing runs past the right edge of the screen, and the page needs no sideways scroll. A part inside a box that
// scrolls by itself (the component bar) or clips what it holds (the live view's frame) may be wider than the screen.
export async function expectNoSidewaysOverflow(page, where) {
  const overflowList = await page.evaluate(() => {
    const screenWidth = window.innerWidth;
    const isClipped = (element) => {
      for (let parent = element.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
        const style = getComputedStyle(parent);
        const clips = style.overflowX !== "visible";
        if (clips && parent.getBoundingClientRect().right <= screenWidth + 1) {
          return true;
        }
      }
      return false;
    };
    const found = [];
    if (document.documentElement.scrollWidth > screenWidth) {
      found.push(`the page scrolls sideways: ${document.documentElement.scrollWidth} > ${screenWidth}`);
    }
    for (const element of document.querySelectorAll("body *")) {
      const box = element.getBoundingClientRect();
      if (box.width > 0 && box.height > 0 && getComputedStyle(element).visibility !== "hidden"
          && box.right > screenWidth + 1 && !isClipped(element)) {
        found.push(`${element.tagName.toLowerCase()}.${String(element.className).slice(0, 40)} ends at ${Math.round(box.right)} of ${screenWidth}`);
      }
    }
    return found.slice(0, 5);
  });
  assert.deepEqual(overflowList, [], `${where}: something runs past the screen's side`);
}

// Every colour the page paints, read from the browser: no gradient anywhere and nothing violet, indigo or purple.
export async function findLookFaults(page) {
  return page.evaluate((purpleRange) => {
    const toRgb = (text) => {
      const parts = text.match(/-?\d*\.?\d+/g);
      if (!parts || parts.length < 3) {
        return null;
      }
      const isUnit = text.startsWith("color(");
      const [red, green, blue] = parts.slice(0, 3).map((part) => (isUnit ? Number(part) * 255 : Number(part)));
      const alpha = parts.length > 3 ? Number(parts[3]) : 1;
      return {red, green, blue, alpha};
    };
    const readHue = ({red, green, blue}) => {
      const [r, g, b] = [red, green, blue].map((part) => part / 255);
      const high = Math.max(r, g, b);
      const low = Math.min(r, g, b);
      const spread = high - low;
      if (spread === 0) {
        return {hue: 0, saturation: 0};
      }
      const hue = high === r ? ((g - b) / spread) % 6 : high === g ? (b - r) / spread + 2 : (r - g) / spread + 4;
      const lightness = (high + low) / 2;
      return {hue: (hue * 60 + 360) % 360, saturation: spread / (1 - Math.abs(2 * lightness - 1))};
    };
    const faultList = [];
    for (const element of document.querySelectorAll("body *")) {
      const style = getComputedStyle(element);
      const name = `${element.tagName.toLowerCase()}.${String(element.className.baseVal ?? element.className).slice(0, 30)}`;
      if (style.backgroundImage.includes("gradient")) {
        faultList.push(`${name} has a gradient`);
      }
      for (const property of ["color", "backgroundColor", "borderTopColor", "borderLeftColor", "outlineColor", "fill", "stroke"]) {
        const rgb = toRgb(style[property] || "");
        if (rgb && rgb.alpha > 0.05) {
          const {hue, saturation} = readHue(rgb);
          if (saturation > 0.2 && hue >= purpleRange[0] && hue <= purpleRange[1]) {
            faultList.push(`${name} ${property} is purple (${style[property]})`);
          }
        }
      }
    }
    return faultList.slice(0, 5);
  }, PURPLE_RANGE);
}

// Open a section of the scene's details when it is folded, and leave it open when it is open: a section the page
// remembers as the user left it may already be either.
// The button inside a section's open panel. A section's header is a button too and can carry the same name as the
// button in it ("Make a picture"), and the open panel is a region named by its header, so a bare role query finds two.
export function sectionButton(page, title, name = title) {
  return page.getByRole("region", {name: title, exact: true}).getByRole("button", {name, exact: true});
}

export async function openSection(page, title) {
  const header = page.locator(".section > .mantine-Accordion-item > .disclosure-header", {hasText: new RegExp(`^${title}$`)});
  if ((await header.getAttribute("aria-expanded")) !== "true") {
    await header.click();
  }
}
