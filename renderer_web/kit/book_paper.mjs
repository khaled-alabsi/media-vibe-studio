// The paper of the book: the curve of its open pages, and sheets that move as paper does (a page being turned, a page being torn).
//
// A sheet is a net of points held together at fixed distances. Gravity, air and a hand's grip move it in small steps, so the bend, the lag of the
// free edge and the settling at the end come from the movement itself. Every run gives the same movement, so several browsers can share the frames.
// Units: the page is 1 wide; x runs to the right from the fold, y away from the reader, z up from the table.

// The states of a movement as they are kept in a file: every place in ten thousandths of a page's width, as whole numbers of two bytes.
const KEPT_STEP = 1e-4;
export function packStates(stateList) {
  const packed = new Int16Array(stateList.length * stateList[0].length);
  stateList.forEach((state, k) => packed.set(state.map((value) => Math.round(value / KEPT_STEP)), k * state.length));

  return packed;
}
export function unpackStates(packed, {columns, rows}) {
  const size = (columns + 1) * (rows + 1) * 3;

  return Array.from({length: packed.length / size}, (_, k) => Float32Array.from(packed.subarray(k * size, (k + 1) * size), (value) => value * KEPT_STEP));
}

export const PAGE = {width: 1, height: 1.6};
const THICK = {right: 0.105, left: 0.07};                   // the block of pages at each side of the fold
const FOLD_DEPTH = 0.022;                                   // how high the fold itself lies
const STEP_SECONDS = 1 / 300, KEPT_EVERY = 5;               // 60 kept states a second
const ROUNDS = 22;                                          // how often the distances are mended in each step
const GRAVITY = 60, AIR = 5, DRAG = 0.6;

const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
const ease = (value) => value * value * value * (value * (value * 6 - 15) + 10);

// How high the open book lies at `x`: steep out of the fold, a soft swell, then level to the edge.
export function bookHeight(x) {
  const thick = x >= 0 ? THICK.right : THICK.left, out = Math.abs(x);

  return FOLD_DEPTH + (thick - FOLD_DEPTH) * (1 - Math.exp(-out / 0.055)) + 0.03 * Math.exp(-(((out - 0.24) / 0.2) ** 2)) * (1 - Math.exp(-out / 0.05));
}
// The points of a sheet lying on the book, measured along the paper: `sideways` is 1 for the right-hand side and -1 for the left.
function layOnBook(count, from, to, sideways) {
  const list = [], small = 0.0005;
  let x = 0, z = bookHeight(0), walked = 0;
  for (let k = 0; k <= count; k += 1) {
    const wanted = from + (to - from) * k / count;
    while (walked < wanted) {
      const nextX = x + small * sideways, nextZ = bookHeight(nextX), part = Math.hypot(small, nextZ - z);
      walked += part;
      x = nextX;
      z = nextZ;
    }
    list.push([x, z]);
  }

  return list;
}
const OVER = 0.005;                                         // a sheet that moves lies this much over the page under it, so the two never cut into each other
export function flatSheet({columns, rows, from = 0, to = PAGE.width, sideways = 1, over = OVER}) {
  const points = new Float32Array((columns + 1) * (rows + 1) * 3), laid = layOnBook(columns, from, to, sideways);
  for (let row = 0; row <= rows; row += 1) {
    laid.forEach(([x, z], column) => points.set([x, PAGE.height * (0.5 - row / rows), z + over], (row * (columns + 1) + column) * 3));
  }

  return points;
}

function moveSheet({columns, rows, from, seconds, isPinned, grip}) {
  const place = flatSheet({columns, rows, from}), count = place.length / 3, wide = columns + 1;
  const last = place.slice(), start = place.slice(), bonds = [];
  const bond = (a, b, firm) => {
    if (a % wide >= 0 && b < count) {
      const flat = Math.hypot(((a % wide) - (b % wide)) * (PAGE.width - from) / columns, (Math.floor(a / wide) - Math.floor(b / wide)) * PAGE.height / rows);
      bonds.push([a * 3, b * 3, flat, firm]);
    }
  };
  for (let row = 0; row <= rows; row += 1) {
    for (let column = 0; column <= columns; column += 1) {
      const here = row * wide + column;
      if (column < columns) { bond(here, here + 1, 1); }
      if (row < rows) { bond(here, here + wide, 1); }
      if (column < columns && row < rows) { bond(here, here + wide + 1, 0.8); bond(here + 1, here + wide, 0.8); }
      // paper is stiff: points further apart keep their distance too, so it bends in wide curves and never crumples
      if (column + 2 <= columns) { bond(here, here + 2, 0.35); }
      if (row + 2 <= rows) { bond(here, here + 2 * wide, 0.5); }
      if (column + 5 <= columns) { bond(here, here + 5, 0.1); }
      if (row + 5 <= rows) { bond(here, here + 5 * wide, 0.35); }
      if (row + 12 <= rows) { bond(here, here + 12 * wide, 0.3); }
    }
  }
  const kept = [place.slice()], steps = Math.ceil(seconds / STEP_SECONDS), held = new Uint8Array(count);
  for (let step = 1; step <= steps; step += 1) {
    const time = step * STEP_SECONDS;
    held.fill(0);
    for (let k = 0; k < count; k += 1) {
      const row = Math.floor(k / wide), column = k % wide;
      if (isPinned(row / rows, column / columns, time)) {
        held[k] = 1;
        place.set(start.subarray(k * 3, k * 3 + 3), k * 3);
        last.set(start.subarray(k * 3, k * 3 + 3), k * 3);
        continue;
      }
      const at = k * 3, right = column < columns ? at + 3 : at, leftSide = column ? at - 3 : at, down = row < rows ? at + wide * 3 : at, up = row ? at - wide * 3 : at;
      const ax = place[right] - place[leftSide], ay = place[right + 1] - place[leftSide + 1], az = place[right + 2] - place[leftSide + 2];
      const bx = place[up] - place[down], by = place[up + 1] - place[down + 1], bz = place[up + 2] - place[down + 2];
      let nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;
      const long = Math.hypot(nx, ny, nz) || 1;
      nx /= long; ny /= long; nz /= long;
      let vx = place[at] - last[at], vy = place[at + 1] - last[at + 1], vz = place[at + 2] - last[at + 2];
      const through = (vx * nx + vy * ny + vz * nz) * clamp(AIR * STEP_SECONDS), slow = 1 - DRAG * STEP_SECONDS;
      vx = (vx - nx * through) * slow; vy = (vy - ny * through) * slow; vz = (vz - nz * through) * slow;
      last[at] = place[at]; last[at + 1] = place[at + 1]; last[at + 2] = place[at + 2];
      place[at] += vx; place[at + 1] += vy; place[at + 2] += vz - GRAVITY * STEP_SECONDS * STEP_SECONDS;
    }
    const pull = grip(time);
    for (let round = 0; round < ROUNDS; round += 1) {
      if (pull) {
        for (const {row, column, x, y, z} of pull) {
          const at = (Math.round(row * rows) * wide + Math.round(column * columns)) * 3;
          place[at] += (x - place[at]) * 0.6; place[at + 1] += (y - place[at + 1]) * 0.6; place[at + 2] += (z - place[at + 2]) * 0.6;
        }
      }
      for (const [a, b, flat, firm] of bonds) {
        const dx = place[b] - place[a], dy = place[b + 1] - place[a + 1], dz = place[b + 2] - place[a + 2], far = Math.hypot(dx, dy, dz) || 1e-6;
        const weightA = held[a / 3] ? 0 : 1, weightB = held[b / 3] ? 0 : 1, sum = weightA + weightB;
        if (!sum) { continue; }
        const mend = (far - flat) / far * firm / sum;
        place[a] += dx * mend * weightA; place[a + 1] += dy * mend * weightA; place[a + 2] += dz * mend * weightA;
        place[b] -= dx * mend * weightB; place[b + 1] -= dy * mend * weightB; place[b + 2] -= dz * mend * weightB;
      }
    }
    for (let k = 0; k < count; k += 1) {
      const ground = Math.abs(place[k * 3]) <= PAGE.width + 0.02 ? bookHeight(place[k * 3]) + OVER : 0;
      if (!held[k] && place[k * 3 + 2] < ground) {
        place[k * 3 + 2] = ground;
        last[k * 3] += (place[k * 3] - last[k * 3]) * 0.3;          // paper on paper slows down
        last[k * 3 + 1] += (place[k * 3 + 1] - last[k * 3 + 1]) * 0.3;
        last[k * 3 + 2] = ground;
      }
    }
    if (step % KEPT_EVERY === 0) {
      kept.push(place.slice());
    }
  }

  return kept;
}

// A way through points: [[second, x, y, z], ...], soft at every point.
function wayAt(way, time) {
  const next = way.findIndex(([at]) => at > time);
  if (next <= 0) {
    return way[next === 0 ? 0 : way.length - 1].slice(1);
  }
  const p = [way[Math.max(0, next - 2)], way[next - 1], way[next], way[Math.min(way.length - 1, next + 1)]], part = (time - p[1][0]) / (p[2][0] - p[1][0]);

  return [1, 2, 3].map((k) => 0.5 * (2 * p[1][k] + (p[2][k] - p[0][k]) * part + (2 * p[0][k] - 5 * p[1][k] + 4 * p[2][k] - p[3][k]) * part ** 2 + (3 * p[1][k] - p[0][k] - 3 * p[2][k] + p[3][k]) * part ** 3));
}

export const TURN_GRID = {columns: 34, rows: 26}, TURN_SECONDS = 1.75;
// A page is taken at its lower outer corner, drawn over the fold and let go; it falls the rest of the way on the air under it.
export function simulateTurn() {
  const edge = bookHeight(0.99), low = -PAGE.height / 2;
  const way = [[0, 0.96, low + 0.4, edge], [0.18, 0.9, low + 0.41, edge + 0.13], [0.48, 0.58, low + 0.43, 0.66], [0.78, 0.0, low + 0.44, 0.92], [1.04, -0.56, low + 0.43, 0.7], [1.2, -0.8, low + 0.42, 0.45]];
  const kept = moveSheet({...TURN_GRID, from: 0, seconds: TURN_SECONDS, isPinned: (row, column) => column < 0.01, grip: (time) => {
    if (time > 1.2) {
      return null;
    }
    const [x, y, z] = wayAt(way, time);

    return [{row: 0.75, column: 1, x, y, z}, {row: 0.85, column: 1, x: x - 0.012, y: y - 0.16, z: z + 0.012}];
  }});
  // the last quarter of a second brings it to rest exactly on the left-hand side
  const rest = flatSheet({...TURN_GRID, sideways: -1}), soft = 16;
  for (let k = 1; k <= soft; k += 1) {
    const one = kept[kept.length - 1 - soft + k], part = ease(k / soft);
    one.forEach((value, at) => { one[at] = value + (rest[at] - value) * part; });
  }

  return kept;
}

export const TEAR_GRID = {columns: 22, rows: 34}, TEAR_SECONDS = 1.7, TEAR_FROM = 0.44;
// The outer half of a page is torn off from the top to the foot: the paper holds where the tear has not come yet, and the hand takes the half away.
export function simulateTear() {
  const high = PAGE.height / 2, lying = bookHeight(0.8);
  const way = [[0, 0.8, high - 0.1, lying], [0.18, 0.82, high - 0.12, lying + 0.14], [0.5, 0.95, high - 0.3, 0.42], [0.86, 1.12, high - 0.72, 0.62], [1.15, 1.45, high - 0.86, 0.82], [1.7, 2.6, high - 0.7, 1.05]];

  return moveSheet({...TEAR_GRID, from: TEAR_FROM, seconds: TEAR_SECONDS, isPinned: (row, column, time) => column < 0.14 && row > clamp((time - 0.1) / 0.85) * 1.03, grip: (time) => {
    const [x, y, z] = wayAt(way, time);

    return [{row: 0.06, column: 0.62, x, y, z}, {row: 0.06, column: 0.8, x: x + 0.1, y: y - 0.01, z}];
  }});
}
