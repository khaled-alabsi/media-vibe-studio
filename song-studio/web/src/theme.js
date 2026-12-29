// The one theme file of Song Studio. Every colour of the page is made here from two hues: a petrol blue (buttons, what is chosen) and a
// brick red (problems and deleting only). No colour code is written anywhere else; app.css reads the CSS variables this file defines.
import {createTheme} from "@mantine/core";

export const PRIMARY_HUE = 200;
export const ACCENT_HUE = 12;
export const MOTION_MS = 140;

const PRIMARY_SATURATION = 62;
const ACCENT_SATURATION = 68;
const NEUTRAL_SATURATION = 10;
// Shade 0 is the lightest, 9 the darkest; shade 6 is the filled button in both schemes, on which white text reads at 4.5 to 1 or better
const COLOUR_LIGHTNESS = [96, 90, 80, 70, 56, 42, 29, 24, 19, 14];
const GREY_LIGHTNESS = [97, 94, 90, 84, 68, 52, 36, 28, 20, 13];
const DARK_LIGHTNESS = [92, 84, 74, 60, 32, 25, 18, 13, 10, 7];

const buildHsl = (hue, saturation, lightness) => `hsl(${hue} ${saturation}% ${lightness}%)`;

// Give me "#rrggbb": Mantine works out hover shades only from colours written this way
export function convertHslToHex(hue, saturation, lightness) {
  const l = lightness / 100;
  const reach = (saturation / 100) * Math.min(l, 1 - l);
  const part = (shift) => {
    const place = (shift + hue / 30) % 12;
    return Math.round(255 * (l - reach * Math.max(-1, Math.min(place - 3, 9 - place, 1)))).toString(16).padStart(2, "0");
  };
  return `#${part(0)}${part(8)}${part(4)}`;
}

const buildScale = (hue, saturation, lightnessList) => lightnessList.map((lightness) => convertHslToHex(hue, saturation, lightness));
const accentScale = buildScale(ACCENT_HUE, ACCENT_SATURATION, COLOUR_LIGHTNESS);
const FONT = "\"Instrument Sans Variable\", system-ui, -apple-system, \"Segoe UI\", sans-serif";

export const theme = createTheme({
  primaryColor: "brand",
  primaryShade: {light: 6, dark: 6},
  autoContrast: true,
  colors: {
    brand: buildScale(PRIMARY_HUE, PRIMARY_SATURATION, COLOUR_LIGHTNESS),
    red: accentScale,
    gray: buildScale(PRIMARY_HUE, NEUTRAL_SATURATION, GREY_LIGHTNESS),
    dark: buildScale(PRIMARY_HUE, NEUTRAL_SATURATION, DARK_LIGHTNESS),
  },
  white: convertHslToHex(PRIMARY_HUE, 20, 99),
  black: convertHslToHex(PRIMARY_HUE, 26, 12),
  fontFamily: FONT,
  headings: {fontFamily: FONT, fontWeight: "650"},
  defaultRadius: "sm",
  respectReducedMotion: true,
  components: {
    Button: {defaultProps: {variant: "default"}},
    ActionIcon: {defaultProps: {variant: "default", size: 40}},
    Drawer: {defaultProps: {transitionProps: {duration: MOTION_MS}}},
    Modal: {defaultProps: {transitionProps: {duration: MOTION_MS}, centered: true}},
    Menu: {defaultProps: {transitionProps: {duration: MOTION_MS}, position: "bottom-end", withinPortal: true}},
  },
});

export const buildCssVariables = () => ({
  variables: {},
  light: {
    "--mantine-color-body": buildHsl(PRIMARY_HUE, 16, 96),
    "--studio-surface": buildHsl(PRIMARY_HUE, 20, 99),
    "--studio-rule": buildHsl(PRIMARY_HUE, 12, 82),
    "--studio-dim": buildHsl(PRIMARY_HUE, 14, 34),
    "--studio-chosen": buildHsl(PRIMARY_HUE, 46, 88),
    "--studio-problem": buildHsl(ACCENT_HUE, ACCENT_SATURATION, 36),
    "--studio-stage": buildHsl(PRIMARY_HUE, 20, 12),
  },
  dark: {
    "--mantine-color-body": buildHsl(PRIMARY_HUE, 16, 8),
    "--studio-surface": buildHsl(PRIMARY_HUE, 14, 12),
    "--studio-rule": buildHsl(PRIMARY_HUE, 12, 25),
    "--studio-dim": buildHsl(PRIMARY_HUE, 12, 74),
    "--studio-chosen": buildHsl(PRIMARY_HUE, 42, 22),
    "--studio-problem": buildHsl(ACCENT_HUE, ACCENT_SATURATION, 74),
    "--studio-stage": buildHsl(PRIMARY_HUE, 20, 5),
  },
});

export function buildFaviconHref() {
  const [fill, mark] = [convertHslToHex(PRIMARY_HUE, PRIMARY_SATURATION, 29), convertHslToHex(PRIMARY_HUE, 20, 99)];
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="10" fill="${fill}"/>`
    + `<path d="M14 40V26M26 50V14M38 42V22M50 36V28" fill="none" stroke="${mark}" stroke-width="6" stroke-linecap="round"/></svg>`;
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
}
