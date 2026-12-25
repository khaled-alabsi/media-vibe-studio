// Finds reefs for the effect `coralwell`: numbers of one growing step (turn, way to the next, place and direction of the tube) that leave the eye's way free and
// fill its view.  node reef-search.mjs <seed> <tries> <keep> <out.js>
import {writeFileSync} from "node:fs";

const [seed, tries, keep, out] = [Number(process.argv[2]), Number(process.argv[3]), Number(process.argv[4]), process.argv[5]];
let state = seed * 7919 + 17;
const random = () => { state = (state * 1664525 + 1013904223) % 4294967296; return state / 4294967296; };
const between = (low, high) => low + (high - low) * random();
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
const scaled = (a, k) => a.map((value) => value * k);
const unit = (a) => scaled(a, 1 / Math.hypot(...a));
const anyway = () => { for (;;) { const v = [between(-1, 1), between(-1, 1), between(-1, 1)], long = Math.hypot(...v); if (long < 1 && long > 0.1) return scaled(v, 1 / long); } };
const turnRound = (v, axis, angle) => { const [c, s] = [Math.cos(angle), Math.sin(angle)]; return add(add(scaled(v, c), cross(axis, v), s), axis, dot(axis, v) * (1 - c)); };

const STEPS_IN = 7, LEVELS = 16;
const fold = (p) => {
  let [x, y, z] = p;
  if (x + y < 0) [x, y] = [-y, -x];
  if (x + z < 0) [x, z] = [-z, -x];
  if (y + z < 0) [y, z] = [-z, -y];
  return [x, y, z];
};

// The place that a step leaves where it is
function findGoal(w) {
  let p = w.next;
  for (let i = 0; i < 80; i += 1) p = add(scaled(turnRound(p, w.axis, -w.angle), 1 / w.grow), w.next);
  return p;
}
const segment = (p, a, b) => { const [pa, ba] = [add(p, a, -1), add(b, a, -1)], h = Math.min(1, Math.max(0, dot(pa, ba) / dot(ba, ba))); return Math.hypot(...add(pa, ba, -h)); };

function mapAt(w, x, onward) {
  const size = w.grow ** -(STEPS_IN + onward);
  let p = add(w.goal, turnRound(x, w.axis, -w.angle * (STEPS_IN + onward)), size), scale = size, d = 9;
  for (let i = 0; i < LEVELS; i += 1) {
    p = fold(p);
    const limb = segment(p, [0, 0, 0], w.next) - 0.5 * w.wide;
    const q = add(p, w.root, -1), y = dot(q, w.way), away = Math.hypot(...add(q, w.way, -y)), rise = Math.min(1, Math.max(0, y / w.long));
    const wide = w.wide * (0.55 + 0.75 * rise * rise), tube = Math.max(Math.abs(away - wide) - 0.12 * w.wide, Math.max(-y, y - w.long));
    const one = Math.min(limb, tube, Math.hypot(...q) - 0.57 * w.wide) / scale;
    if (one < d) [d, w.met] = [one, 1 / scale];        // met: how large the step is that was met
    p = scaled(turnRound(add(p, w.next, -1), w.axis, w.angle), w.grow);
    scale *= w.grow;
  }
  return d;
}

const found = [];
for (let number = 0; number < tries; number += 1) {
  const w = {grow: between(1.38, 1.7), wide: between(0.2, 0.36), long: between(0.45, 0.95), axis: anyway(), angle: between(0.15, 0.6), next: unit([between(-0.2, 1), between(-0.2, 1), between(-0.2, 1)])};
  w.goal = findGoal(w);
  const [gx, gy, gz] = w.goal, edge = Math.min(gx + gy, gx + gz, gy + gz) / Math.SQRT2;
  if (edge < 0.15) continue;
  w.root = add(scaled(w.next, between(0.3, 1)), anyway(), 0.05);
  w.way = anyway();
  w.from = anyway();
  let least = 9;
  for (let k = 0; k < 8 && least > 0.1; k += 1) least = Math.min(least, mapAt(w, w.from, k / 8), mapAt(w, scaled(w.from, 0.85), k / 8) + 0.03);
  if (least < 0.1) continue;
  // Looks from the eye to the goal in a coarse picture
  const inward = scaled(w.from, -1), right = unit(cross(inward, [0.1, 1, 0.05])), above = cross(right, inward);
  let hits = 0, near = 0, all = 0;
  const depths = [];
  for (const onward of [0, 0.5]) for (let j = -3; j <= 3; j += 1) for (let i = -6; i <= 6; i += 1) {
    const look = unit(add(add(inward, right, (i / 6) * 1.7), above, (j / 3) * 0.95));
    let t = 0.03;
    for (let step = 0; step < 60 && t < 4; step += 1) { const d = mapAt(w, add(w.from, look, t), onward); if (d < 0.004 * (1 + t)) break; t += d; }
    all += 1;
    if (t < 4) { hits += 1; depths.push(t); }
    if (t < 0.3) near += 1;
  }
  const mean = depths.reduce((sum, t) => sum + t, 0) / depths.length, spread = Math.sqrt(depths.reduce((sum, t) => sum + (t - mean) ** 2, 0) / depths.length);
  const mark = Math.min(hits / all, 0.92) * 2 + Math.min(spread, 0.7) + Math.min(least, 0.2) * 2 - (near / all) * 3;
  if (hits / all > 0.6) found.push({mark, least, hits: hits / all, spread, w});
}
found.sort((a, b) => b.mark - a.mark);
const tidy = (value) => (Array.isArray(value) ? value.map((one) => +one.toFixed(4)) : +value.toFixed(4));
const list = found.slice(0, keep).map(({w}) => Object.fromEntries(Object.entries(w).filter(([name]) => name !== "goal").map(([name, value]) => [name, tidy(value)])));
writeFileSync(out, `// Reefs found by the search, best first; --study worlds shows another one in each second\nexport default ${JSON.stringify(list, null, 1)};\n`);
console.log(found.length, found.slice(0, keep).map(({mark, least, hits, spread}) => [mark, least, hits, spread].map((v) => v.toFixed(2)).join("/")).join(" "));
