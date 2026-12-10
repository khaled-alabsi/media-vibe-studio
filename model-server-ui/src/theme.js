// The one theme file of the model workbench. Every colour the page shows is made here from two hue values: the primary
// hue (a deep green: the rail, buttons, the chosen part) and the accent hue (a vermilion: only problems and the record
// button). Change PRIMARY_HUE or ACCENT_HUE and the whole page, in both colour schemes, takes the new colour. No colour
// code is written anywhere else; the style sheet reads the CSS variables this file defines.
//
// Same shape as the studio's theme (studio/web/src/theme.js): greys that carry a faint tint of the primary hue, ten
// shades per scale, one shade for filled buttons in both schemes. The differences are the hues (150 and 14), the 4 px
// corners, and IBM Plex for text and for every id, seed, size and time.

import {defaultVariantColorsResolver} from "@mantine/core";

export const PRIMARY_HUE = 150;   // degrees on the colour wheel: 150 is a deep green
export const ACCENT_HUE = 14;     // 14 is a vermilion; Mantine's own red (inputs with an error, alerts) uses it too
export const MOTION_MS = 140;     // how long a menu, a drawer or a new part takes to appear

const PRIMARY_SATURATION = 52;
const ACCENT_SATURATION = 72;
const NEUTRAL_SATURATION = 8;     // the greys carry a trace of the primary hue

// Shade 0 is the lightest, shade 9 the darkest. Shade 6 is the filled button in both schemes: white text on it reads at
// 4.5 to 1 or better.
const COLOUR_LIGHTNESS = [96, 90, 80, 70, 58, 42, 30, 25, 20, 15];
const GREY_LIGHTNESS = [97, 94, 90, 84, 68, 54, 38, 30, 22, 14];   // shade 6 is the dimmed text: 7:1 on white
const DARK_LIGHTNESS = [90, 82, 72, 60, 30, 24, 18, 13, 10, 7];    // 0 text, 2 dimmed text, 4 borders, 7 page background

export const FONT_TEXT = "\"IBM Plex Sans\", system-ui, -apple-system, \"Segoe UI\", sans-serif";
export const FONT_MONO = "\"IBM Plex Mono\", ui-monospace, SFMono-Regular, Menlo, monospace";

// Give me "#rrggbb" for a hue (0 to 360), a saturation and a lightness (0 to 100).
export function convertHslToHex(hue, saturation, lightness) {
  const s = saturation / 100;
  const l = lightness / 100;
  const chroma = (1 - Math.abs(2 * l - 1)) * s;
  const x = chroma * (1 - Math.abs(((hue / 60) % 2) - 1));
  const match = l - chroma / 2;
  const sector = Math.floor((((hue % 360) + 360) % 360) / 60);
  const [red, green, blue] = [[chroma, x, 0], [x, chroma, 0], [0, chroma, x], [0, x, chroma], [x, 0, chroma],
                               [chroma, 0, x]][sector];
  return `#${[red, green, blue].map((part) => Math.round((part + match) * 255).toString(16).padStart(2, "0")).join("")}`;
}

// Give me the ten shades of one hue, as Mantine takes a colour: ten "#rrggbb" strings.
export function buildColourScale(hue, saturation, lightnessList) {
  return lightnessList.map((lightness) => convertHslToHex(hue, saturation, lightness));
}

// Give me how readable text of one colour is on another: 1 (unreadable) to 21; 4.5 is the usual minimum.
export function calculateContrast(firstHex, secondHex) {
  const luminance = (hex) => {
    const [red, green, blue] = [1, 3, 5].map((start) => {
      const part = parseInt(hex.slice(start, start + 2), 16) / 255;
      return part <= 0.03928 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
  };
  const [bright, dim] = [luminance(firstHex), luminance(secondHex)].sort((a, b) => b - a);
  return (bright + 0.05) / (dim + 0.05);
}

// Give me how every button is coloured: all of them have a background and a border; only the transparent variant (the
// small (i) help buttons) stays bare. A filled button keeps its fill and gets a border in its hover shade.
export function resolveVariantColours(input) {
  if (["subtle", "light", "outline"].includes(input.variant)) {
    const plain = defaultVariantColorsResolver({...input, variant: "default"});
    return input.color === "red" ? {...plain, color: "var(--mantine-color-red-text)"} : plain;
  }
  const own = defaultVariantColorsResolver(input);
  return input.variant === "filled" && own.hover ? {...own, border: `1px solid ${own.hover}`} : own;
}

// Give me Mantine's theme for two hues.
export function buildTheme({primaryHue = PRIMARY_HUE, accentHue = ACCENT_HUE} = {}) {
  const accent = buildColourScale(accentHue, ACCENT_SATURATION, COLOUR_LIGHTNESS);
  return {
    primaryColor: "brand",
    primaryShade: {light: 6, dark: 6},
    autoContrast: true,
    variantColorResolver: resolveVariantColours,
    colors: {
      brand: buildColourScale(primaryHue, PRIMARY_SATURATION, COLOUR_LIGHTNESS),
      accent,
      red: accent,
      gray: buildColourScale(primaryHue, NEUTRAL_SATURATION, GREY_LIGHTNESS),
      dark: buildColourScale(primaryHue, NEUTRAL_SATURATION, DARK_LIGHTNESS),
    },
    white: convertHslToHex(primaryHue, 24, 99),
    black: convertHslToHex(primaryHue, 22, 13),
    fontFamily: FONT_TEXT,
    fontFamilyMonospace: FONT_MONO,
    lineHeights: {xs: "1.3", sm: "1.45", md: "1.55", lg: "1.6", xl: "1.65"},
    headings: {
      fontFamily: FONT_TEXT,
      fontWeight: "600",
      sizes: {
        h1: {fontSize: "1.6rem", lineHeight: "1.2"},
        h2: {fontSize: "1.3rem", lineHeight: "1.25"},
        h3: {fontSize: "1.1rem", lineHeight: "1.3"},
        h4: {fontSize: "1rem", lineHeight: "1.3"},
        h5: {fontSize: "0.9375rem", lineHeight: "1.3"},
        h6: {fontSize: "0.875rem", lineHeight: "1.3"},
      },
    },
    radius: {xs: "2px", sm: "4px", md: "4px", lg: "4px", xl: "4px"},
    defaultRadius: "sm",
    respectReducedMotion: true,
    components: {
      Button: {defaultProps: {size: "sm"}},
      ActionIcon: {defaultProps: {size: 36}},
      TextInput: {defaultProps: {size: "sm"}},
      Select: {defaultProps: {size: "sm", allowDeselect: false}},
    },
  };
}

// Give me the colours the page needs that Mantine has no name for. Mantine writes them as CSS variables beside its own,
// one set for each colour scheme; app.css reads them.
export function buildCssVariables({primaryHue = PRIMARY_HUE, accentHue = ACCENT_HUE} = {}) {
  const hex = (saturation, lightness, hue = primaryHue) => convertHslToHex(hue, saturation, lightness);
  return {
    variables: {},
    light: {
      "--mantine-color-body": hex(14, 95),
      "--msui-surface": hex(20, 99),
      "--msui-rule": hex(12, 82),
      "--msui-rule-strong": hex(12, 62),
      "--msui-stage-bg": hex(10, 90),
      "--msui-stage-plate": hex(20, 99),
      "--msui-rail-bg": hex(38, 13),
      "--msui-rail-text": hex(20, 93),
      "--msui-rail-dim": hex(14, 70),
      "--msui-rail-active": hex(36, 23),
      "--msui-rail-rule": hex(30, 22),
      "--msui-checker-a": hex(8, 96),
      "--msui-checker-b": hex(8, 84),
      "--msui-marker": hex(55, 28),
      "--msui-marker-text": hex(24, 99),
      "--msui-wave": hex(10, 66),
      "--msui-wave-played": hex(52, 30),
      "--msui-record": convertHslToHex(accentHue, ACCENT_SATURATION, 46),
      "--msui-record-text": hex(24, 99),
      "--msui-selected": hex(40, 90),
    },
    dark: {
      "--mantine-color-body": hex(16, 7),
      "--msui-surface": hex(14, 10),
      "--msui-rule": hex(12, 19),
      "--msui-rule-strong": hex(12, 32),
      "--msui-stage-bg": hex(16, 5),
      "--msui-stage-plate": hex(14, 10),
      "--msui-rail-bg": hex(30, 5),
      "--msui-rail-text": hex(20, 90),
      "--msui-rail-dim": hex(12, 64),
      "--msui-rail-active": hex(30, 15),
      "--msui-rail-rule": hex(24, 15),
      "--msui-checker-a": hex(8, 16),
      "--msui-checker-b": hex(8, 26),
      "--msui-marker": hex(60, 68),
      "--msui-marker-text": hex(30, 8),
      "--msui-wave": hex(10, 32),
      "--msui-wave-played": hex(50, 66),
      "--msui-record": convertHslToHex(accentHue, ACCENT_SATURATION, 52),
      "--msui-record-text": hex(24, 99),
      "--msui-selected": hex(36, 17),
    },
  };
}

// Give me the browser tab's icon as a data address: a square in the primary colour with a level meter in it.
export function buildFaviconHref({primaryHue = PRIMARY_HUE} = {}) {
  const fill = convertHslToHex(primaryHue, PRIMARY_SATURATION, COLOUR_LIGHTNESS[6]);
  const mark = convertHslToHex(primaryHue, 24, 99);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="2" y="2" width="60" height="60" rx="6" fill="${fill}"/>`
    + `<path d="M16 44V28M26 44V18M36 44V24M46 44V32" fill="none" stroke="${mark}" stroke-width="5" stroke-linecap="square"/></svg>`;
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
}
