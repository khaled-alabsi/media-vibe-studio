// Lets the clothes of the `wardrobe_` templates fall as cloth does and writes each one's shape into `assets/wardrobe/<garment>.json`.
//
// Usage: node scripts/wardrobe/drape_clothes.mjs [garment name ...]     (no name: all of them)
//
// A garment is a tube of cloth for the body and one for each sleeve. It hangs on a hanger (pinned along its shoulders) or on a hook (pinned at the loop of
// its neck, before a wall), and falls until it rests. All places are in metres: x to the right, y up from the neck, z from the wall to the viewer.
import {writeFileSync} from "node:fs";
import {fileURLToPath} from "node:url";

const FOLDER = fileURLToPath(new URL("../../assets/wardrobe", import.meta.url));
const ROUND = 88, ROW_STEP = 0.0145, STEPS = 360, PASSES = 16, GRAVITY = -4, SECONDS_PER_STEP = 1 / 90, DAMPING = 0.985, SMALLEST = 1e4;
const STRAP = 0.62, STRAP_LONG = 0.24;                                                            // a dress: where its straps lie on the hanger (share of the half width), and how far its bodice reaches down

// neck, shoulder: half widths; slope: how steeply the shoulder falls; body: [how far down, half width, half depth, how much too wide the cloth is] in order.
// sleeve: {long, from, to (half widths), lean} or null. stiff: how much the cloth fights a bend. hung: "hanger" or "hook".
const GARMENT_DICT = {
  coat_a: {hung: "hanger", neck: 0.062, shoulder: 0.15, slope: 0.34, stiff: 0.5, seed: 3, body: [[0.02, 0.16, 0.075, 0], [0.3, 0.17, 0.08, 0.05], [0.68, 0.22, 0.1, 0.11]], sleeve: {long: 0.42, from: 0.068, to: 0.056, lean: 0.16}},
  coat_b: {hung: "hanger", neck: 0.062, shoulder: 0.155, slope: 0.32, stiff: 0.4, seed: 11, body: [[0.02, 0.165, 0.075, 0], [0.32, 0.18, 0.085, 0.07], [0.74, 0.25, 0.11, 0.15]], sleeve: {long: 0.44, from: 0.07, to: 0.058, lean: 0.2}},
  coat_c: {hung: "hanger", neck: 0.062, shoulder: 0.15, slope: 0.36, stiff: 0.6, seed: 23, body: [[0.02, 0.16, 0.08, 0], [0.28, 0.17, 0.085, 0.04], [0.62, 0.2, 0.095, 0.09]], sleeve: {long: 0.41, from: 0.07, to: 0.06, lean: 0.12}},
  robe: {hung: "hanger", neck: 0.07, shoulder: 0.225, slope: 0.26, stiff: 0.1, seed: 5, body: [[0.02, 0.235, 0.07, 0], [0.4, 0.26, 0.08, 0.1], [1.28, 0.36, 0.12, 0.2]], sleeve: {long: 0.5, from: 0.12, to: 0.21, lean: 0.34}},
  dancer: {hung: "hanger", neck: 0.085, shoulder: 0.15, slope: 0.1, stiff: 0.05, seed: 8, body: [[0.02, 0.17, 0.055, 0], [0.42, 0.185, 0.06, 0.06], [0.98, 0.24, 0.08, 0.3]], sleeve: null},
  evening: {hung: "hanger", neck: 0.075, shoulder: 0.16, slope: 0.16, stiff: 0.06, seed: 14, body: [[0.02, 0.18, 0.06, 0], [0.36, 0.155, 0.055, 0.04], [0.6, 0.2, 0.07, 0.08], [1.34, 0.33, 0.13, 0.34]], sleeve: null},
  jacket: {hung: "hanger", neck: 0.068, shoulder: 0.215, slope: 0.27, stiff: 0.35, seed: 19, body: [[0.02, 0.225, 0.075, 0], [0.34, 0.215, 0.075, 0.02], [0.66, 0.245, 0.085, 0.05]], sleeve: {long: 0.56, from: 0.085, to: 0.066, lean: 0.12}},
  gown: {hung: "hanger", neck: 0.055, shoulder: 0.195, slope: 0.3, stiff: 0.14, seed: 27, body: [[0.02, 0.205, 0.065, 0], [0.38, 0.185, 0.06, 0.02], [0.62, 0.225, 0.07, 0.05], [1.3, 0.235, 0.08, 0.1]], sleeve: {long: 0.17, from: 0.09, to: 0.095, lean: 0.4}},
};

const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value)), ease = (value) => value * value * (3 - 2 * value);
const makeNoise = (seed) => (index) => { const value = Math.sin((index + seed * 57.3) * 127.1 + 311.7) * 43758.5453; return value - Math.floor(value); };

// What a row down the body measures, read between the rows the garment names.
function readRow(list, down) {
  const next = list.findIndex(([at]) => at >= down), [a, b] = next <= 0 ? [list.at(next), list.at(next)] : [list[next - 1], list[next]], part = a === b ? 0 : ease((down - a[0]) / (b[0] - a[0]));

  return a.slice(1).map((value, k) => value + (b[k + 1] - value) * part);
}

function layTube({rowCount, find}) {
  const pointList = [];
  for (let row = 0; row < rowCount; row += 1) {
    for (let k = 0; k < ROUND; k += 1) {
      pointList.push(find(row, k / ROUND * 2 * Math.PI));
    }
  }
  return pointList;
}

function drape(name, spec) {
  const noise = makeNoise(spec.seed), {neck, shoulder, slope, body, sleeve, stiff, hung} = spec, long = body.at(-1)[0], yokeRows = 9;
  const foldCount = 6 + Math.round(3 * noise(1)), phase = 6.28 * noise(2), ripple = (round, extra) => 1 + extra * (0.75 * Math.sin(foldCount * round + phase) + 0.4 * Math.sin((foldCount * 2 + 1) * round + phase * 2.3));
  const fall = (x) => slope * Math.max(0, Math.abs(x) - neck) + 0.02 * Math.min(1.1, Math.abs(x) / shoulder) ** 7, start = hung === "hook" ? 0.13 : 0;

  // 1. The body: a yoke that grows from the neck to the shoulders, then the rows down to the hem.
  const bodyRows = yokeRows + Math.round(long / ROW_STEP), piece = [];
  const bodyPoints = layTube({rowCount: bodyRows, find: (row, round) => {
    if (row < yokeRows) {
      const part = row / (yokeRows - 1), wide = neck + (shoulder - neck) * part, deep = 0.045 + (body[0][2] - 0.045) * part, x = wide * Math.cos(round);
      if (!sleeve) {                                                                              // a dress: two straps over the hanger, a round neckline between them, an armhole at each side
        const u = Math.abs(Math.cos(round)), flat = Math.max(0, Math.abs(u - STRAP) - 0.1), dip = u < STRAP ? (Math.sin(round) > 0 ? 0.17 : 0.12) * (1 - (1 - flat / (STRAP - 0.1)) ** 2.4) : 0.17 * (flat / (0.9 - STRAP)) ** 0.7, top = -fall(shoulder * u) - dip;
        const down = top + (-STRAP_LONG - top) * part, open = clamp((-down - 0.0) / 0.1);
        return [shoulder * Math.cos(round) * (1 + 0.06 * part), down, body[0][1] / shoulder * deep * Math.sign(Math.sin(round)) * Math.max(0.12, Math.abs(Math.sin(round))) * (0.1 + 0.9 * open) * 1.1];
      }
      return [x, -fall(x) - 0.012 * part * Math.abs(Math.sin(round)), deep * Math.sin(round) + start];
    }
    const down = (row - yokeRows + 1) * ROW_STEP, [wide, deep, extra] = readRow(body, down), swell = ripple(round, extra), x = Math.max(wide, shoulder * (1 - down * 4)) * Math.cos(round) * swell;
    if (!sleeve) {
      return [x, -STRAP_LONG - down * (long - STRAP_LONG) / long, deep * Math.sin(round) * swell * 1.25];
    }
    return [x, -down - 0.012 - fall(x) * (1 - 0.75 * clamp(down / 0.35)), deep * Math.sin(round) * swell * 1.25 + start];
  }});
  piece.push({name: "body", rowCount: bodyRows, first: 0});
  const place = bodyPoints;

  // 2. The sleeves, sewn to the shoulder's end.
  const seamList = [];
  if (sleeve) {
    [-1, 1].forEach((side) => {
      const first = place.length, rowCount = Math.round(sleeve.long / ROW_STEP), {lean} = sleeve, head = [side * (shoulder - 0.014), -fall(shoulder) + 0.004];
      place.push(...layTube({rowCount, find: (row, round) => {                                     // the head is a ring that stands upright in the armhole; further down the ring lies flat round the arm
        const part = row / (rowCount - 1), wide = sleeve.from + (sleeve.to - sleeve.from) * part, high = sleeve.from * 1.05 * (1 - Math.cos(round)), down = high + (sleeve.long - high) * part;
        const out = 0.46 * wide * (1 + Math.cos(round)) * ease(clamp(part / 0.22)) ** 0.6 + Math.tan(lean) * down * part;
        return [head[0] + side * out, head[1] - down, wide * Math.sin(round) * (0.72 + 0.28 * clamp(part * 4)) * ripple(round, 0.05 * part) + start];
      }}));
      piece.push({name: side < 0 ? "left" : "right", rowCount, first});
      for (let k = 0; k < ROUND; k += 1) {                                                       // each point of the sleeve's head keeps its place beside the nearest point of the body
        let best = 0, least = Infinity;
        for (let one = 0; one < ROUND * (yokeRows + 14); one += 1) {
          const far = Math.hypot(...[0, 1, 2].map((axisAt) => place[one][axisAt] - place[first + k][axisAt]));
          if (far < least) { [best, least] = [one, far]; }
        }
        seamList.push([first + k, best, Math.min(least, 0.02)]);
      }
    });
  }

  // 3. The threads of the cloth: along, across, both slants, and long ones that fight a bend.
  const count = place.length, now = new Float64Array(count * 3), before = new Float64Array(count * 3), held = new Uint8Array(count), threadList = [];
  place.forEach((point, k) => { now.set(point, k * 3); before.set(point, k * 3); });
  const measure = (a, b) => Math.hypot(now[a * 3] - now[b * 3], now[a * 3 + 1] - now[b * 3 + 1], now[a * 3 + 2] - now[b * 3 + 2]);
  const tie = (a, b, power, longer = 1) => threadList.push([a, b, measure(a, b) * longer, power]);
  piece.forEach(({rowCount, first}) => {
    const at = (row, k) => first + row * ROUND + (k + ROUND) % ROUND;
    for (let row = 0; row < rowCount; row += 1) {
      for (let k = 0; k < ROUND; k += 1) {
        tie(at(row, k), at(row, k + 1), 1);
        tie(at(row, k), at(row, k + 3), 0.35 * stiff);
        if (row + 1 < rowCount) {
          tie(at(row, k), at(row + 1, k), 1);
          tie(at(row, k), at(row + 1, k + 1), 0.4);
          tie(at(row, k), at(row + 1, k - 1), 0.4);
        }
        if (row + 3 < rowCount) {
          tie(at(row, k), at(row + 3, k), 0.35 * stiff);
        }
      }
    }
  });
  seamList.forEach(([a, b, far]) => threadList.push([a, b, far, 0.9]));

  // 4. What holds it: the hanger along the shoulders, or the hook at the middle of the neck's back.
  for (let k = 0; k < ROUND; k += 1) {
    const round = k / ROUND * 2 * Math.PI;
    if (hung === "hook") {
      held[k] = Math.abs(round - 1.5 * Math.PI) < 0.3 ? 1 : 0;
    } else {
      for (let row = 0; row < yokeRows; row += 1) {
        const isHeld = sleeve ? row === 0 || Math.abs(Math.sin(round)) < 0.2 : row === 0 && Math.abs(Math.abs(Math.cos(round)) - STRAP) < 0.12;
        held[row * ROUND + k] = isHeld ? 1 : held[row * ROUND + k];
      }
      piece.slice(1).forEach(({first}) => { held[first + k] = Math.cos(round) > 0.5 ? 1 : 0; });  // the sleeve's head rests on the hanger's end too
    }
  }

  // No point gets further from the head of its own column than its thread is long; on a hook the neck's front gets no further from the loop than its ring allows.
  const leashList = piece.flatMap(({rowCount, first}, one) => Array.from({length: (rowCount - 1) * ROUND}, (_, k) => {
    const point = first + ROUND + k, head = first + k % ROUND, far = [...Array(Math.floor(k / ROUND) + 1).keys()].reduce((sum, row) => sum + measure(first + (row + 1) * ROUND + k % ROUND, first + row * ROUND + k % ROUND), 0);
    return [point, head, far * (one ? 1.02 : 1.01)];
  }));

  // 5. The fall.
  const pull = GRAVITY * SECONDS_PER_STEP ** 2, wallAt = hung === "hook" ? 0.012 : -10;
  const order = threadList.map((thread, k) => ({thread, at: noise(k)})).sort((a, b) => a.at - b.at).map(({thread}) => thread), pack = (find, Kind = Float64Array) => Kind.from(order, find);
  const fromList = pack(([a]) => a * 3, Int32Array), toList = pack(([, b]) => b * 3, Int32Array), restList = pack(([, , rest]) => rest);
  const shareA = pack(([a, b, , power]) => held[a] ? 0 : held[b] ? power : power / 2), shareB = pack(([a, b, , power]) => held[b] ? 0 : held[a] ? power : power / 2);
  for (let step = 0; step < STEPS; step += 1) {
    const wind = 0.00005 * Math.sin(step * 0.05) * clamp(1 - step / 260), calm = step > STEPS - 120 ? 0.93 : DAMPING;
    for (let k = 0; k < count; k += 1) {
      if (held[k]) { continue; }
      for (let axis = 0; axis < 3; axis += 1) {
        const at = k * 3 + axis, moved = (now[at] - before[at]) * calm;
        before[at] = now[at];
        now[at] += moved + (axis === 1 ? pull : wind * (noise(k % ROUND + axis * 100) - 0.4));
      }
    }
    for (let pass = 0; pass < PASSES; pass += 1) {
      for (let one = 0; one < order.length; one += 1) {
        const ax = fromList[one], bx = toList[one], dx = now[bx] - now[ax], dy = now[bx + 1] - now[ax + 1], dz = now[bx + 2] - now[ax + 2], far = Math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-9;
        const off = (far - restList[one]) / far, partA = off * shareA[one], partB = off * shareB[one];
        now[ax] += dx * partA; now[ax + 1] += dy * partA; now[ax + 2] += dz * partA;
        now[bx] -= dx * partB; now[bx + 1] -= dy * partB; now[bx + 2] -= dz * partB;
      }
      keepApart({now, piece, held, wallAt});
    }
    keepLength(now, held, leashList);
  }

  // 6. The last touch: small creases that no cloth keeps are smoothed out, and each sleeve hangs beside the body, never inside it.
  piece.forEach(({rowCount, first}, one) => {
    for (let turn = 0; turn < 4; turn += 1) {
      const old = Float64Array.from(now);
      for (let row = 1; row < rowCount; row += 1) {
        for (let k = 0; k < ROUND; k += 1) {
          const at = first + row * ROUND + k, nextList = [first + row * ROUND + (k + 1) % ROUND, first + row * ROUND + (k + ROUND - 1) % ROUND, ...(row + 1 < rowCount ? [at + ROUND, at - ROUND] : [])];
          if (!held[at]) {
            for (let axis = 0; axis < 3; axis += 1) { now[at * 3 + axis] = 0.5 * old[at * 3 + axis] + 0.5 * nextList.reduce((sum, next) => sum + old[next * 3 + axis], 0) / nextList.length; }
          }
        }
      }
    }
    if (one) {                                                                                     // a sleeve is lined and stiff: it keeps most of its round shape
      for (let at = first; at < first + rowCount * ROUND; at += 1) {
        for (let axis = 0; axis < 3; axis += 1) { now[at * 3 + axis] += 0.65 * (place[at][axis] - now[at * 3 + axis]); }
      }
      const side = one === 1 ? -1 : 1, edgeAt = (y) => {
        let edge = 0;
        for (let at = 0; at < piece[0].rowCount * ROUND; at += 1) { if (Math.abs(now[at * 3 + 1] - y) < 0.012) { edge = Math.max(edge, now[at * 3] * side); } }
        return edge;
      };
      let pushed = 0;
      for (let row = 3; row < rowCount; row += 1) {
        const ring = Array.from({length: ROUND}, (_, k) => (first + row * ROUND + k) * 3), inner = Math.min(...ring.map((at) => now[at] * side)), y = ring.reduce((sum, at) => sum + now[at + 1], 0) / ROUND;
        pushed = Math.max(pushed * 0.97, pushed + clamp(edgeAt(y) - 0.004 - inner - pushed, -0.002, 0.012));
        ring.forEach((at) => { now[at] += side * pushed; });
      }
    }
  });

  const {min, max} =[...Array(count).keys()].reduce((box, k) => ({min: Math.min(box.min, now[k * 3 + 1]), max: Math.max(box.max, now[k * 3 + 1])}), {min: 0, max: 0});
  console.log(`${name}: ${count} points, ${(max - min).toFixed(2)} m long`);
  return {hung, round: ROUND, pieces: piece, points: Array.from(now, (value) => Math.round(value * SMALLEST))};
}

function keepLength(now, held, leashList) {
  leashList.forEach(([point, head, most]) => {
    const a = point * 3, b = head * 3, dx = now[a] - now[b], dy = now[a + 1] - now[b + 1], dz = now[a + 2] - now[b + 2], far = Math.hypot(dx, dy, dz);
    if (far > most && !held[point]) {
      const part = 1 - most / far;
      now[a] -= dx * part;
      now[a + 1] -= dy * part;
      now[a + 2] -= dz * part;
    }
  });
}

// Front and back of a tube never pass through each other, a sleeve stays outside the body, and nothing goes through the wall.
function keepApart({now, piece, held, wallAt}) {
  const least = 0.006;
  piece.forEach(({rowCount, first, name}) => {
    for (let row = 0; row < rowCount; row += 1) {
      for (let k = 1; k < ROUND / 2; k += 1) {
        const front = first + row * ROUND + k, back = first + row * ROUND + ROUND - k, gap = now[front * 3 + 2] - now[back * 3 + 2];
        if (gap < least) {
          const push = (least - gap) / 2;
          if (!held[front]) { now[front * 3 + 2] += push; }
          if (!held[back]) { now[back * 3 + 2] -= push; }
        }
      }
      if (name !== "body") {
        const side = name === "left" ? -1 : 1, body = Math.min(piece[0].rowCount - 1, 14 + row), edge = now[(piece[0].first + body * ROUND + (side > 0 ? 0 : ROUND / 2)) * 3];
        for (let k = 0; k < ROUND && row > 6; k += 1) {
          const at = (first + row * ROUND + k) * 3, inside = edge * side - 0.03 - now[at] * side;
          if (inside > 0) { now[at] += side * inside * 0.2; }
        }
      }
    }
  });
  for (let at = 2; at < now.length; at += 3) {
    if (now[at] < wallAt) { now[at] = wallAt; }
  }
}

const wanted = process.argv.slice(2);
for (const [name, spec] of Object.entries(GARMENT_DICT)) {
  if (!wanted.length || wanted.includes(name)) {
    writeFileSync(`${FOLDER}/${name}.json`, JSON.stringify(drape(name, spec)));
  }
}
