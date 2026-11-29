// Features: the whole page's colours come from two hue values in one theme file; the page's own addresses follow a base
// path. Run: node --test studio/tests/theme.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync, readdirSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as theme from "../web/src/theme.js";
import {addBasePath, findBasePath} from "../web/src/base_path.js";

const SRC_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../web/src");
const PURPLE_RANGE = [250, 335];   // indigo, violet, purple and the pink next to it

function isPurple(hex) {
  const {hue, saturation} = theme.readHexHue(hex);
  return saturation > 0.2 && hue >= PURPLE_RANGE[0] && hue <= PURPLE_RANGE[1];
}

test("changing the primary hue changes the primary colour and the greys that carry its tint", () => {
  const teal = theme.buildTheme({primaryHue: 180});
  const orange = theme.buildTheme({primaryHue: 30});

  assert.notEqual(teal.colors.brand[6], orange.colors.brand[6]);
  assert.ok(Math.abs(theme.readHexHue(orange.colors.brand[6]).hue - 30) <= 3);
  assert.ok(Math.abs(theme.readHexHue(teal.colors.brand[6]).hue - 180) <= 3);
  assert.notEqual(teal.colors.dark[7], orange.colors.dark[7]);
  assert.notEqual(teal.colors.gray[2], orange.colors.gray[2]);
  assert.notEqual(theme.buildCssVariables({primaryHue: 180}).dark["--mvs-frame-bg"],
                  theme.buildCssVariables({primaryHue: 30}).dark["--mvs-frame-bg"]);
});

test("changing the accent hue changes only the accent, which Mantine's red follows", () => {
  const base = theme.buildTheme({primaryHue: 180, accentHue: 14});
  const moved = theme.buildTheme({primaryHue: 180, accentHue: 45});

  assert.notEqual(base.colors.accent[6], moved.colors.accent[6]);
  assert.deepEqual(moved.colors.red, moved.colors.accent);
  assert.deepEqual(base.colors.brand, moved.colors.brand);
});

test("the default theme has no violet, indigo or purple in any scale", () => {
  const made = theme.buildTheme();
  for (const [name, scale] of Object.entries(made.colors)) {
    assert.equal(scale.length, 10, name);
    assert.deepEqual(scale.filter(isPurple), [], name);
  }
  assert.equal(isPurple(made.white) || isPurple(made.black), false);
});

test("the default theme's text reads at 4.5 to 1 or better in both colour schemes", () => {
  const {colors, white} = theme.buildTheme();
  const darkPage = colors.dark[7];

  assert.ok(theme.calculateContrast(white, colors.brand[6]) >= 4.5, "white text on the filled button, light scheme");
  assert.ok(theme.calculateContrast(colors.gray[6], white) >= 4.5, "dimmed text, light scheme");
  assert.ok(theme.calculateContrast(colors.accent[6], white) >= 4.5, "a problem message, light scheme");
  assert.ok(theme.calculateContrast(colors.dark[2], darkPage) >= 4.5, "dimmed text, dark scheme");
  assert.ok(theme.calculateContrast(colors.dark[0], darkPage) >= 7, "text, dark scheme");
  assert.ok(theme.calculateContrast(colors.accent[4], darkPage) >= 4.5, "a problem message, dark scheme");
  assert.ok(theme.calculateContrast(colors.brand[4], darkPage) >= 4.5, "the primary colour as text, dark scheme");
});

test("a filled button in the dark scheme carries readable text on a fill that stands off the page (defect)", () => {
  // Defect: the dark scheme filled buttons with shade 4 while Mantine took their text colour from shade 6, so "Make"
  // showed near-white words on light teal at 1.73 to 1.
  const {colors, white, primaryShade} = theme.buildTheme();
  const darkFill = colors.brand[primaryShade.dark];
  assert.ok(theme.calculateContrast(white, darkFill) >= 4.5, "white text on the filled button, dark scheme");
  assert.ok(theme.calculateContrast(darkFill, colors.dark[7]) >= 3, "the filled button against the dark page");
});

test("every button variant has a background colour and a border (defect)", async () => {
  // Defect: the light, subtle and outline buttons had no background or no border, so a toolbar showed three kinds of button.
  // Fix: the theme's colour resolver gives each of them the default button's background and border; a filled button gets a border.
  const {DEFAULT_THEME, mergeMantineTheme} = await import("@mantine/core");
  const mantineTheme = mergeMantineTheme(DEFAULT_THEME, theme.buildTheme());
  for (const variant of ["filled", "light", "subtle", "outline", "default"]) {
    for (const color of ["brand", "red"]) {
      const colours = theme.resolveVariantColours({color, theme: mantineTheme, variant});
      assert.ok(colours.background && !/transparent|rgba\(0, 0, 0, 0\)/.test(colours.background), `${variant} ${color} has a background`);
      assert.match(colours.border, /^(1px|calc\()[^]*solid/, `${variant} ${color} has a border`);
    }
  }
});

test("the (i) help button has no background and no border (defect)", async () => {
  // Defect: the one-look rule for buttons gave the small (i) help buttons a background and a border too.
  // Fix: the transparent kind keeps Mantine's bare look, and the help button uses it.
  const {DEFAULT_THEME, mergeMantineTheme} = await import("@mantine/core");
  const mantineTheme = mergeMantineTheme(DEFAULT_THEME, theme.buildTheme());
  const colours = theme.resolveVariantColours({color: "brand", theme: mantineTheme, variant: "transparent"});
  assert.match(colours.background, /transparent/);
  assert.match(colours.border, /transparent|none|^$/);
  const source = readFileSync(new URL("../web/src/InfoButton.jsx", import.meta.url), "utf8");
  assert.match(source, /variant="transparent"/);
});

test("the chalk swatches of the chalkboard's form show the colours the board draws with", () => {
  const page = readFileSync(path.join(SRC_DIR, "../../../renderer_web/templates/chalkboard.html"), "utf8");
  const chalk = Object.fromEntries([...page.match(/const CHALK = \{([^}]*)\}/)[1].matchAll(/(\w+): "(#[0-9a-f]{6})"/g)].map((found) => [found[1], found[2]]));
  assert.deepEqual(theme.CHALK_SWATCH_COLOURS, chalk);
});

test("no colour code is written outside the theme file", () => {
  const colourCode = /#[0-9a-fA-F]{3,8}\b|\b(rgba?|hsla?|oklch|oklab|lab|lch|hwb)\(/;
  const fileList = [...readdirSync(SRC_DIR).filter((name) => name !== "theme.js").map((name) => path.join(SRC_DIR, name)),
                    path.join(SRC_DIR, "../index.html")];
  for (const file of fileList) {
    const found = readFileSync(file, "utf8").split("\n").filter((line) => colourCode.test(line));
    assert.deepEqual(found, [], `${path.basename(file)} writes a colour code`);
  }
});

test("the page's base path is read from its own address, and put before the root file paths of a timeline", () => {
  assert.equal(findBasePath("http://home.example/mac/vibe-studio/"), "/mac/vibe-studio");
  assert.equal(findBasePath("http://home.example/mac/vibe-studio/index.html"), "/mac/vibe-studio");
  assert.equal(findBasePath("http://127.0.0.1:8790/"), "");

  const timeline = {template: "pie", items: [{src: "/media-vibe-studio/assets/props/car.png"}, {src: "/node_modules/x.js"}],
                    text: "/not a file", already: "/mac/vibe-studio/media-vibe-studio/assets/a.png"};
  assert.deepEqual(addBasePath(timeline, "/mac/vibe-studio"),
                   {template: "pie", items: [{src: "/mac/vibe-studio/media-vibe-studio/assets/props/car.png"},
                                             {src: "/mac/vibe-studio/node_modules/x.js"}],
                    text: "/not a file", already: "/mac/vibe-studio/media-vibe-studio/assets/a.png"});
  assert.equal(addBasePath(timeline, ""), timeline);
});
