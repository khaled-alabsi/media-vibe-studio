// Finds five reefs for `coralwell` that look as different as possible from the same eye and can grow into each other, in a circle, with the eye's way always free.
// node reef-chain.mjs <seed> <tries>
import {readFileSync} from "node:fs";
const source = readFileSync(new URL("./reef-search.mjs", import.meta.url), "utf8");
const seed = Number(process.argv[2]), tries = Number(process.argv[3]);
let state = seed * 7919 + 17;
const random = () => { state = (state * 1664525 + 1013904223) % 4294967296; return state / 4294967296; };
// The same shapes as in the search: its functions are taken from its own text, between these two lines
const shared = source.slice(source.indexOf("const between"), source.indexOf("const found = [];")).replace("0.75 * rise * rise", "1.15 * rise * rise");
const {between, unit, add, scaled, cross, findGoal, mapAt, anyway} = new Function("random", `${shared}; return {between, unit, add, scaled, cross, findGoal, mapAt, anyway};`)(random);

const BASE = {grow: 1.5869, wide: 0.3555, long: 0.8684, axis: [0.6982, -0.6779, -0.2301], angle: 0.5927, next: [0.3924, 0.7719, 0.5001], root: [0.1521, 0.3712, 0.2224],
              way: [0.8519, -0.2908, -0.4355], from: [0.8087, -0.5048, -0.302]};
const NAMES = ["grow", "wide", "long", "axis", "angle", "next", "root", "way"];
const mixed = (one, two, k) => {
  const w = {from: BASE.from};
  for (const name of NAMES) w[name] = Array.isArray(one[name]) ? add(scaled(one[name], 1 - k), two[name], k) : one[name] * (1 - k) + two[name] * k;
  w.axis = unit(w.axis);
  w.way = unit(w.way);
  w.goal = findGoal(w);
  return w;
};
const LEAST = 0.09;
const roomOf = (w, parts = 4) => { let least = 9; for (let k = 0; k < parts && least > LEAST; k += 1) least = Math.min(least, mapAt(w, w.from, k / parts), mapAt(w, scaled(w.from, 0.85), k / parts) + 0.03); return least; };
const viewOf = (w) => {
  const inward = scaled(w.from, -1), right = unit(cross(inward, [0.1, 1, 0.05])), above = cross(right, inward), depths = [];
  let large = 0;
  for (let j = -3; j <= 3; j += 1) for (let i = -6; i <= 6; i += 1) {
    const look = unit(add(add(inward, right, (i / 6) * 1.7), above, (j / 3) * 0.95));
    let t = 0.03;
    for (let step = 0; step < 60 && t < 4; step += 1) { const d = mapAt(w, add(w.from, look, t), 0.3); if (d < 0.004 * (1 + t)) break; t += d; }
    depths.push(Math.min(t, 2.5));
    if (t < 2.5 && w.met / t > 0.28) large += 1;
  }
  depths.large = large / depths.length;
  return depths;
};
const list = [{w: mixed(BASE, BASE, 0), view: viewOf(mixed(BASE, BASE, 0))}];
const shares = [];
for (let number = 0; number < tries; number += 1) {
  const w = {grow: between(1.42, 1.72), wide: between(0.18, 0.4), long: between(0.45, 1.05), angle: between(0.2, 0.75)};
  w.axis = unit(add(BASE.axis, anyway(), between(0, 0.6)));
  w.next = unit(add(BASE.next, anyway(), between(0, 0.6)));
  w.root = add(scaled(w.next, between(0.25, 1)), anyway(), 0.06);
  w.way = unit(add(BASE.way, anyway(), between(0.3, 1.6)));
  const whole = mixed(w, w, 0), [gx, gy, gz] = whole.goal;
  if (Math.min(gx + gy, gx + gz, gy + gz) / Math.SQRT2 < 0.12 || roomOf(whole, 6) < LEAST) continue;
  const view = viewOf(whole), hits = view.filter((t) => t < 2.5).length / view.length, near = view.filter((t) => t < 0.3).length / view.length;
  shares.push(view.large);
  if (hits > 0.6 && hits < 0.9 && near < 0.14 && view.large > 0.3) list.push({w: whole, view});
}
const free = (one, two) => { for (let k = 1; k < 10; k += 1) if (roomOf(mixed(one, two, k / 10), 3) < LEAST) return false; return true; };
const unlike = (one, two) => one.reduce((sum, t, at) => sum + Math.abs(t - two[at]), 0) / one.length;
console.log(list.length, "reefs with a free way; large forms", shares.sort((a, b) => b - a).filter((_, at) => at % 100 === 0).map((v) => v.toFixed(2)).join(" "), "base", list[0].view.large.toFixed(2));
let best = null;
for (let turn = 0; turn < 400; turn += 1) {
  const chain = [0];
  while (chain.length < 5) {
    // Of a handful of chance picks that can be reached, the one least like all before it
    let pick = -1, most = 0;
    for (let go = 0; go < 14; go += 1) {
      const at = Math.floor(random() * list.length);
      if (chain.includes(at) || !free(list[chain.at(-1)].w, list[at].w)) continue;
      const far = Math.min(...chain.map((other) => unlike(list[other].view, list[at].view)));
      if (far > most) [pick, most] = [at, far];
    }
    if (pick < 0) break;
    chain.push(pick);
  }
  if (chain.length < 5 || !free(list[chain.at(-1)].w, list[0].w)) continue;
  let least = 9;
  for (const a of chain) for (const b of chain) if (a !== b) least = Math.min(least, unlike(list[a].view, list[b].view));
  if (!best || least > best.least) best = {least, chain};
}
if (!best) console.log("no circle found");
else {
  console.log("least unlike", best.least.toFixed(3));
  const tidy = (value) => (Array.isArray(value) ? `[${value.map((one) => +one.toFixed(3)).join(", ")}]` : +value.toFixed(3));
  for (const at of best.chain) console.log(`{${NAMES.map((name) => `${name}: ${tidy(list[at].w[name])}`).join(", ")}, room: ${roomOf(list[at].w, 8).toFixed(2)}}`);
}
