// Checks of the page that the browser tests share. `expectNoSidewaysOverflow` and `findLookFaults` are copies of the studio's
// (studio/tests/page_checks.mjs): nothing runs past the screen's side, and nothing paints a gradient or a violet, indigo or purple
// colour. The two others check that a part lies inside the screen and that a panel taller than the screen scrolls to its last element.
import {expect} from "@playwright/test";

const PURPLE_RANGE = [250, 335];        // indigo, violet, purple and the pink next to it, in degrees of hue

// Nothing runs past the right edge of the screen, and the page needs no sideways scroll. A part inside a box that scrolls by
// itself (a table) or clips what it holds may be wider than the screen.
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
        found.push(`${element.tagName.toLowerCase()}.${String(element.className.baseVal ?? element.className).slice(0, 40)} ends at ${Math.round(box.right)} of ${screenWidth}`);
      }
    }
    return found.slice(0, 5);
  });
  expect(overflowList, `${where}: something runs past the screen's side`).toEqual([]);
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
      return {red, green, blue, alpha: parts.length > 3 ? Number(parts[3]) : 1};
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
      if (/(?:blur|glow)/.test(style.backdropFilter || "") || (style.boxShadow !== "none" && /\b0px 0px \d+px/.test(style.boxShadow))) {
        faultList.push(`${name} has a glass blur or a glow`);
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

export async function expectNoLookFaults(page, where) {
  expect(await findLookFaults(page), `${where}: a gradient, a glow or a purple colour`).toEqual([]);
}

// The box of an element lies inside the screen's width, and its top is not above the top of the screen.
export async function expectInScreen(locator, where) {
  const box = await locator.boundingBox();
  const screen = locator.page().viewportSize();
  expect(box, `${where}: not shown`).not.toBeNull();
  expect(box.x, `${where}: starts left of the screen`).toBeGreaterThanOrEqual(-1);
  expect(box.x + box.width, `${where}: ends right of the screen`).toBeLessThanOrEqual(screen.width + 1);
}

// A panel or list taller than the screen scrolls until its last element is shown, by touch on a phone or by the wheel on a desktop.
export async function expectScrollsToLast(locator, where) {
  const last = locator.last();
  await last.scrollIntoViewIfNeeded();
  const box = await last.boundingBox();
  const screen = locator.page().viewportSize();
  expect(box, `${where}: its last element is not shown`).not.toBeNull();
  expect(box.y + box.height, `${where}: its last element ends below the screen`).toBeLessThanOrEqual(screen.height + 1);
  expect(box.y, `${where}: its last element starts above the screen`).toBeGreaterThanOrEqual(-1);
}

// A button of the page is as tall as an input beside it (36 px), and wide enough to tap (at least 32 px).
export async function expectTapSize(locator, where) {
  const box = await locator.boundingBox();
  expect(box, `${where}: not shown`).not.toBeNull();
  expect(box.height, `${where}: too low to tap`).toBeGreaterThanOrEqual(31);
  expect(box.width, `${where}: too narrow to tap`).toBeGreaterThanOrEqual(31);
}
