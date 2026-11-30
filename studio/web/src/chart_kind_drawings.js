// The small drawing of each kind of ready-made diagram that the kind picker shows above the kind's name, so a teacher sees what
// a "Network of dots and lines" looks like before choosing it. Each drawing is a list of SVG shapes on a 64 by 40 sheet, kept as
// data (not as JSX) so a plain Node test can check that every kind the contract names has one. Every shape takes its colour
// from `currentColor`, or from the page's own body colour for a gap, so the drawing follows the theme in both colour schemes.

import {CHART_KIND_NAMES} from "./chalkboard_model.js";

export const DRAWING_WIDTH = 64;
export const DRAWING_HEIGHT = 40;

const LINE = {fill: "none", stroke: "currentColor", strokeWidth: 2, strokeLinecap: "round", strokeLinejoin: "round"};
const THIN = {...LINE, strokeWidth: 1.2, opacity: 0.55};                   // an axis: there, but quieter than the data
const SOLID = {fill: "currentColor", stroke: "none"};
const SOFT = {fill: "currentColor", fillOpacity: 0.3, stroke: "none"};
const GAP = {stroke: "var(--mantine-color-body)", strokeWidth: 1};         // a thin separator between touching bars
const HOLLOW = {fill: "var(--mantine-color-body)", stroke: "currentColor", strokeWidth: 1.8};

const round = (number) => Math.round(number * 10) / 10;

// Give me the shapes of an arrow from (x1, y1) to (x2, y2): its shaft and a two-stroke head.
function drawArrow(x1, y1, x2, y2) {
  const angle = Math.atan2(y2 - y1, x2 - x1);
  const headAt = (turn) => `${round(x2 - 6 * Math.cos(angle + turn))} ${round(y2 - 6 * Math.sin(angle + turn))}`;
  return [["path", {d: `M${x1} ${y1}L${x2} ${y2}`, ...LINE}],
          ["path", {d: `M${headAt(0.45)}L${x2} ${y2}L${headAt(-0.45)}`, ...LINE}]];
}

// The bell curve's heights along x, and the part of it under the curve between two x values.
const bellY = (x) => round(34 - 27 * Math.exp(-(((x - 32) / 10) ** 2) / 2));
const BELL_POINTS = Array.from({length: 29}, (_, step) => 4 + step * 2).map((x) => `${x} ${bellY(x)}`);
const SHADED_POINTS = Array.from({length: 9}, (_, step) => 22 + step * 2.5).map((x) => `${x} ${bellY(x)}`);

export const CHART_KIND_DRAWINGS = {
  bar_chart: [
    ["path", {d: "M4 35H60", ...THIN}],
    ...[[8, 14], [21, 24], [34, 18], [47, 28]].map(([x, height]) => ["rect", {x, y: 35 - height, width: 10, height, rx: 1, ...SOLID}]),
  ],
  histogram: [
    ["path", {d: "M4 35H60", ...THIN}],
    ...[8, 16, 26, 22, 12, 6].map((height, place) => ["rect", {x: 8 + place * 8, y: 35 - height, width: 8, height, ...SOLID, ...GAP}]),
  ],
  pie_chart: [
    ["path", {d: "M32 20L32 4A16 16 0 0 1 47 25.5Z", ...SOLID}],
    ["path", {d: "M32 20L47 25.5A16 16 0 0 1 19.7 30.3Z", ...SOFT}],
    ["circle", {cx: 32, cy: 20, r: 16, ...LINE}],
    ["path", {d: "M32 20L19.7 30.3", ...LINE}],
  ],
  line_chart: [
    ["path", {d: "M6 4V35H58", ...THIN}],
    ["polyline", {points: "9 28 21 17 33 24 45 9 56 13", ...LINE}],
    ...[[9, 28], [21, 17], [33, 24], [45, 9], [56, 13]].map(([cx, cy]) => ["circle", {cx, cy, r: 2.6, ...SOLID}]),
  ],
  scatter_clusters: [
    ...[[11, 11], [17, 8], [20, 15], [13, 17], [24, 10]].map(([cx, cy]) => ["circle", {cx, cy, r: 2.6, ...SOLID}]),
    ...[[42, 28], [48, 25], [52, 32], [44, 34], [56, 27]].map(([cx, cy]) => ["circle", {cx, cy, r: 2.4, ...HOLLOW}]),
  ],
  regression: [
    ["path", {d: "M6 4V35H58", ...THIN}],
    ["path", {d: "M9 31L57 9", ...LINE}],
    ...[[13, 26], [20, 31], [27, 21], [35, 22], [42, 13], [50, 17]].map(([cx, cy]) => ["circle", {cx, cy, r: 2.6, ...SOLID}]),
  ],
  classes: [
    ["path", {d: "M31 3L38 37", ...LINE, strokeDasharray: "3 3"}],
    ...[[10, 10], [18, 18], [12, 26], [22, 8], [21, 30]].map(([cx, cy]) => ["circle", {cx, cy, r: 2.6, ...SOLID}]),
    ...[[47, 9], [55, 18], [49, 27], [44, 18], [56, 32]].map(([cx, cy]) => ["circle", {cx, cy, r: 2.4, ...HOLLOW}]),
  ],
  number_line: [
    ["path", {d: "M4 22H60", ...THIN}],
    ...[10, 22, 34, 46, 58].map((x) => ["path", {d: `M${x} 19V25`, ...THIN}]),
    ["path", {d: "M22 22H46", ...LINE, strokeWidth: 4}],
    ["circle", {cx: 22, cy: 22, r: 4, ...SOLID}],
    ["circle", {cx: 46, cy: 22, r: 4, ...HOLLOW}],
  ],
  unit_circle: [
    ["path", {d: "M8 20H56M32 3V37", ...THIN}],
    ["circle", {cx: 32, cy: 20, r: 15, ...LINE}],
    ["path", {d: "M32 20L43 9.5", ...LINE}],
    ["circle", {cx: 43, cy: 9.5, r: 2.8, ...SOLID}],
    ["path", {d: "M40 20A8 8 0 0 0 37.7 14.3", ...THIN, opacity: 0.9}],
  ],
  venn: [
    ["circle", {cx: 24, cy: 20, r: 15, ...SOFT}],
    ["circle", {cx: 40, cy: 20, r: 15, ...SOFT}],
    ["circle", {cx: 24, cy: 20, r: 15, ...LINE}],
    ["circle", {cx: 40, cy: 20, r: 15, ...LINE}],
  ],
  network: [
    ...[[12, 12, 30, 8], [30, 8, 51, 15], [12, 12, 22, 31], [22, 31, 46, 32], [30, 8, 22, 31], [51, 15, 46, 32]]
      .map(([x1, y1, x2, y2]) => ["path", {d: `M${x1} ${y1}L${x2} ${y2}`, ...LINE, strokeWidth: 1.6}]),
    ...[[12, 12], [30, 8], [51, 15], [22, 31], [46, 32]].map(([cx, cy]) => ["circle", {cx, cy, r: 4.4, ...SOLID}]),
  ],
  triangle: [
    ["polygon", {points: "8 34 56 34 40 7", ...SOFT}],
    ["polygon", {points: "8 34 56 34 40 7", ...LINE}],
    ...[[8, 34], [56, 34], [40, 7]].map(([cx, cy]) => ["circle", {cx, cy, r: 3, ...SOLID}]),
  ],
  normal_curve: [
    ["path", {d: "M4 34H60", ...THIN}],
    ["polygon", {points: `${SHADED_POINTS.join(" ")} 42 34 22 34`, ...SOFT}],
    ["polyline", {points: BELL_POINTS.join(" "), ...LINE}],
  ],
  vectors: [
    ["path", {d: "M10 4V34H58", ...THIN}],
    ...drawArrow(10, 34, 50, 14),
    ...drawArrow(10, 34, 28, 9),
  ],
  point_3d: [
    ["path", {d: "M22 28V4M22 28H58M22 28L7 37", ...THIN}],
    ["path", {d: "M42 13V28M42 28L28 33", ...THIN, strokeDasharray: "2 3", opacity: 0.9}],
    ["circle", {cx: 42, cy: 13, r: 4, ...SOLID}],
  ],
};

// Give me one choice for each kind of the contract's list, in its order: the kind's own word, its plain name and its drawing.
export function listKindChoices(kindList) {
  return kindList.map((kind) => ({kind, name: CHART_KIND_NAMES[kind] || String(kind).replace(/_/g, " "), shapes: CHART_KIND_DRAWINGS[kind] || []}));
}
