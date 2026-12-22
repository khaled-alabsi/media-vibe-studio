// The one theme file of Media Vibe Studio. Every colour the page shows is made here from two hue values: the primary
// hue (buttons, links, the chosen part) and the accent hue (problems and warnings). Change PRIMARY_HUE or ACCENT_HUE
// and the whole page, in both colour schemes, takes the new colour. No colour code is written anywhere else.
//
// Ported from the docs website's theme (docs/sources/styles/theme.css and its global.css): the same shape (one hue for
// the accent colour, greys that carry a faint tint of a hue, a lighter accent for dark backgrounds, a text colour that
// is a dark grey and not black, 8 px corners, the system font, a heading scale of 1.8, 1.5, 1.25 and 1.125 rem), and
// its teal accent hue 180. The docs' purple base hue is not taken: the greys here carry the primary hue.

import {defaultVariantColorsResolver} from "@mantine/core";

export const PRIMARY_HUE = 180;   // degrees on the colour wheel: 180 is teal, the docs website's accent hue
export const ACCENT_HUE = 14;     // 14 is a red-orange; Mantine's own red (inputs with an error, alerts) uses it too

// The chalkboard page's own chalk colours, so a swatch in the chalkboard's form shows the chalk the board draws with; a
// test keeps them equal to the board page's `CHALK`. They are the board's colours, not the studio's, so no hue makes them.
export const CHALK_SWATCH_COLOURS = {white: "#f5f3ea", yellow: "#ffe08a", pink: "#ffb3c9", blue: "#a9d6ff", green: "#b6e8b0",
                                     orange: "#ffc08a", soft: "#d5ddd5"};
export const MOTION_MS = 160;    // how long a menu, a dialog, a tab or a new part takes to appear; none moves longer than 250 ms (app.css uses 120 to 160)

const PRIMARY_SATURATION = 62;   // as soft as the docs' accent (chroma about 0.11)
const ACCENT_SATURATION = 70;
const NEUTRAL_SATURATION = 10;    // the greys carry a trace of the primary hue, so nothing looks pasted on

// the ten shades of each scale, as lightness percents from the lightest shade (0) to the darkest (9); shade 6 is the
// filled button in the light scheme: white text on it reads at 4.5 to 1 or better
const COLOUR_LIGHTNESS = [96, 90, 80, 70, 58, 44, 30, 25, 20, 15];
const GREY_LIGHTNESS = [97, 94, 90, 84, 68, 54, 38, 30, 22, 14];   // shade 6 is the dimmed text: 7:1 on white
const DARK_LIGHTNESS = [90, 82, 72, 60, 30, 24, 18, 13, 10, 7];    // 0 text, 2 dimmed text, 4 borders, 7 page background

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

// Give me the hue (0 to 360) of a "#rrggbb" colour, and how colourful it is (0 to 1).
export function readHexHue(hex) {
  const [red, green, blue] = [1, 3, 5].map((start) => parseInt(hex.slice(start, start + 2), 16) / 255);
  const high = Math.max(red, green, blue);
  const low = Math.min(red, green, blue);
  const spread = high - low;
  let hue = 0;
  if (spread > 0) {
    if (high === red) {
      hue = ((green - blue) / spread) % 6;
    } else if (high === green) {
      hue = (blue - red) / spread + 2;
    } else {
      hue = (red - green) / spread + 4;
    }
  }
  const lightness = (high + low) / 2;
  const saturation = spread === 0 ? 0 : spread / (1 - Math.abs(2 * lightness - 1));
  return {hue: Math.round(((hue * 60) + 360) % 360), saturation};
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

// Give me how every button of the page is coloured: all of them have a background and a border. A filled button keeps its
// fill and gets a border in the fill's hover shade; every other variant (subtle, light, outline, transparent) is drawn
// as the default variant, a plain background with a border, and a red one keeps only its red text.
export function resolveVariantColours(input) {
  if (["subtle", "light", "outline"].includes(input.variant)) {   // "transparent" stays bare: the (i) help buttons
    const plain = defaultVariantColorsResolver({...input, variant: "default"});
    return input.color === "red" ? {...plain, color: "var(--mantine-color-red-text)"} : plain;
  }
  const own = defaultVariantColorsResolver(input);
  return input.variant === "filled" && own.hover ? {...own, border: `1px solid ${own.hover}`} : own;
}

// Give me Mantine's theme for two hues.
export function buildTheme({primaryHue = PRIMARY_HUE, accentHue = ACCENT_HUE} = {}) {
  const accent = buildColourScale(accentHue, ACCENT_SATURATION, COLOUR_LIGHTNESS);
  const system = "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif";
  return {
    primaryColor: "brand",
    primaryShade: {light: 6, dark: 6},   // one shade in both schemes, so a filled button's text colour fits its fill
    autoContrast: true,
    variantColorResolver: resolveVariantColours,
    colors: {
      brand: buildColourScale(primaryHue, PRIMARY_SATURATION, COLOUR_LIGHTNESS),
      accent,
      red: accent,
      gray: buildColourScale(primaryHue, NEUTRAL_SATURATION, GREY_LIGHTNESS),
      dark: buildColourScale(primaryHue, NEUTRAL_SATURATION, DARK_LIGHTNESS),
    },
    white: convertHslToHex(primaryHue, 30, 99),
    black: convertHslToHex(primaryHue, 25, 16),   // the text colour: a dark tinted grey, as the docs use
    fontFamily: system,
    lineHeights: {xs: "1.3", sm: "1.45", md: "1.55", lg: "1.6", xl: "1.65"},
    headings: {
      fontFamily: system,
      fontWeight: "650",
      sizes: {
        h1: {fontSize: "1.8125rem", lineHeight: "1.2"},
        h2: {fontSize: "1.5rem", lineHeight: "1.2"},
        h3: {fontSize: "1.25rem", lineHeight: "1.2"},
        h4: {fontSize: "1.125rem", lineHeight: "1.2"},
        h5: {fontSize: "1rem", lineHeight: "1.2"},
        h6: {fontSize: "0.875rem", lineHeight: "1.2"},
      },
    },
    radius: {xs: "4px", sm: "8px", md: "8px", lg: "12px", xl: "16px"},
    defaultRadius: "sm",
    respectReducedMotion: true,   // a menu, a dialog and a tab then appear at once when the system asks for no motion
  };
}

// Give me the colours the page needs that Mantine has no name for: the live view's frame, the note over it, and the
// avatar's rim. Mantine writes them as CSS variables beside its own, one set for each colour scheme.
export function buildCssVariables({primaryHue = PRIMARY_HUE} = {}) {
  return {
    variables: {"--mvs-photo-shade": `hsl(${primaryHue} 25% 8% / 0.5)`},      // over a photo: the part that is not shown; the photo is the same in both schemes
    light: {
      "--mvs-stage-bg": convertHslToHex(primaryHue, 16, 22),            // the stage: a dark backdrop in both schemes, the panels lighter
      "--mvs-stage-floor": convertHslToHex(primaryHue, 16, 17),         // the strip of the stage the picture stands on
      "--mvs-stage-edge": convertHslToHex(primaryHue, 14, 36),          // the flat 1 px edge round the picture
      "--mvs-card-selected": convertHslToHex(primaryHue, 45, 88),       // the chosen scene's row
      "--mvs-frame-bg": convertHslToHex(primaryHue, 20, 14),
      "--mvs-note-bg": `hsl(${primaryHue} 25% 8% / 0.82)`,
      "--mvs-note-text": convertHslToHex(primaryHue, 30, 99),
      "--mvs-avatar-rim": convertHslToHex(primaryHue, 30, 99),
    },
    dark: {
      "--mvs-stage-bg": convertHslToHex(primaryHue, 20, 6),
      "--mvs-stage-floor": convertHslToHex(primaryHue, 20, 4),
      "--mvs-stage-edge": convertHslToHex(primaryHue, 14, 24),
      "--mvs-card-selected": convertHslToHex(primaryHue, 30, 24),
      "--mvs-frame-bg": convertHslToHex(primaryHue, 20, 4),
      "--mvs-note-bg": `hsl(${primaryHue} 25% 8% / 0.88)`,
      "--mvs-note-text": convertHslToHex(primaryHue, 30, 96),
      "--mvs-avatar-rim": convertHslToHex(primaryHue, 30, 96),
    },
  };
}

// Give me the browser tab's icon as a data address: the mark in the primary colour.
export function buildFaviconHref({primaryHue = PRIMARY_HUE} = {}) {
  const fill = convertHslToHex(primaryHue, PRIMARY_SATURATION, COLOUR_LIGHTNESS[6]);
  const rim = convertHslToHex(primaryHue, 30, 99);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="2" y="2" width="60" height="60" rx="12" fill="${fill}"/>`
    + `<path d="M14 46V18l9 14 9-14v28" fill="none" stroke="${rim}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>`
    + `<path d="M38 22l14 10-14 10z" fill="${rim}"/></svg>`;
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
}
