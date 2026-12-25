// The ride of one scene: when it is where, where its billboards and signs stand, and how the road bends. Metres and seconds; z runs along the
// road. `planRide` fills it once, before the world is built; every other part of the highway reads it.
export const EYE_HEIGHT = 2.2;
export const ROAD_HALF = 3.6;
export const BOARD = { width: 7.7, height: 9.4, foot: 1.3, stop: 11.7 };
export const FOCAL_PX = 1500;
export const REST_HORIZON = 1500;     // the horizon's row while the ride rests before a board
export const LANE = 1.6;              // the middle of the right lane; every board stands on the right, where the rider pulls over
export const MOST_BOARDS = 7;         // the road is built for a ride past this many
const ROLL_IN = { seconds: 1.1, metres: 22, speed: 25 };               // a scene that opens on the road comes up to its first board in this
const RIDE = { before: 0.9, after: 1.3, least: 1.5, usual: 2.2 };      // a ride starts this long before the word that names the next board and rests this long after it
const LEAST_REST = 0.6, BOARD_GAP = 110, FIRST_BOARD = 150, LAST_BOARD = 850;
const SIGN = { side: 5.9, gap: 16, seen: 12, stop: 8.6, horizon: 1250 };
const LEAVE_SECONDS = 2.6;            // the farewell's last seconds: the ride goes on and the other rider leaves

export let BOARDS = [], SIGNS = [], LENGTH = 1, LIGHT = ["morning", "noon"], LEAVE_AT = Infinity;
let KEYS = [], keptFree = [];

export const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
export const mix = (a, b, share) => a + (b - a) * share;
export const smooth = (share) => { const s = clamp(share, 0, 1); return s * s * (3 - 2 * s); };
export function makeRandom(seed) {
  let state = seed >>> 0;
  return () => { state = (state + 0x6d2b79f5) >>> 0; let v = Math.imul(state ^ (state >>> 15), 1 | state); v = (v + Math.imul(v ^ (v >>> 7), 61 | v)) ^ v; return ((v ^ (v >>> 14)) >>> 0) / 4294967296; };
}

// The times of a ride past boards named at the seconds `wordList` (the first is there or reached at once): each board's `at`, when the ride rests
// before it, and `until`, when it goes on.
export function planRests({ wordList, duration, isRollingIn = false }) {
  const restList = [{ at: isRollingIn ? ROLL_IN.seconds : 0, until: duration }];
  for (const word of wordList.slice(1)) {
    const last = restList.at(-1), leave = Math.max(last.at + LEAST_REST, word - RIDE.before);
    last.until = leave;
    restList.push({ at: Math.max(leave + RIDE.least, word + RIDE.after), until: duration });
  }
  return restList;
}

// `boardList`: each with `at` and `until`; `signList`: each with `thing` or `image`; `light`: the hours the scene goes from and to.
export function planRide({ boardList = [], signList = [], duration, light, isRollingIn = false, startSeed = 0, runSeconds = 4, isLeaving = false }) {
  LENGTH = duration; LIGHT = light; LEAVE_AT = isLeaving ? duration - LEAVE_SECONDS : Infinity;
  const spare = Math.floor((LAST_BOARD - FIRST_BOARD) / BOARD_GAP) + 1 - boardList.length;     // the ride starts further along the road from scene to scene
  const first = FIRST_BOARD + BOARD_GAP * (spare > 0 ? startSeed % (spare + 1) : 0);
  BOARDS = boardList.map((board, number) => Object.assign(board, { z: first + number * BOARD_GAP, x: 6.4 }));
  if (isLeaving) BOARDS.at(-1).until = LEAVE_AT;     // what stands on a board is read, and judged, only while the ride rests before it
  KEYS = []; SIGNS = [];
  BOARDS.forEach((board, number) => {
    const rest = board.z - BOARD.stop, { until } = board, creep = clamp(0.08 * (until - board.at), 0.1, 0.7);
    if (number === 0 && isRollingIn) KEYS.push({ t: 0, z: rest - ROLL_IN.metres, v: ROLL_IN.speed, x: LANE + 1.6, hor: 1010 });
    if (number > 0) {
      const last = KEYS.at(-1), long = board.at - last.t;
      KEYS.push({ t: last.t + 0.48 * long, z: last.z + 24, v: 46 * RIDE.usual / long, x: LANE, hor: 900 });
    }
    KEYS.push({ t: board.at, z: rest, v: 0, x: board.x, hor: REST_HORIZON }, { t: until, z: rest + creep, v: 0, x: board.x, hor: REST_HORIZON });
  });
  if (isLeaving) {
    const { z } = BOARDS.at(-1);
    KEYS.push({ t: LEAVE_AT + 1.1, z: z + 14, v: 14, x: LANE, hor: 1010 }, { t: duration, z: z + 26, v: 6, x: LANE, hor: 1010 });
  }
  if (signList.length) planSigns(signList, runSeconds);
  keptFree = [...BOARDS.map(({ z, x }) => ({ z, x })), ...SIGNS.slice(-1).map(({ z, x }) => ({ z, x }))];
}
export const isEvening = () => ["sunset", "evening", "night"].includes(LIGHT[0]);     // the lamps burn and the prints glow
// The run past the signs: every sign but the last goes by at an even pace, left and right in turn; the ride stops before the last one.
function planSigns(signList, runSeconds) {
  const count = signList.length, step = 0.75 * runSeconds / (count - 1), speed = SIGN.gap / step;
  const braking = 0.7 * runSeconds, slow = braking * speed, rest = slow + speed * 0.2 * runSeconds * 0.55;
  SIGNS = signList.map((sign, number) => {
    const isLast = number === count - 1;
    return { ...sign, number, z: isLast ? rest + SIGN.stop : SIGN.gap * (number + 0.6) + SIGN.seen, x: ((count - 1 - number) % 2 ? -1 : 1) * SIGN.side, seenAt: isLast ? 0.9 * runSeconds : step * (number + 0.6) };
  });
  KEYS = [{ t: 0, z: 0, v: speed, x: LANE, hor: 860 }, { t: braking, z: slow, v: speed, x: LANE, hor: 880 }, { t: 0.9 * runSeconds, z: rest, v: 0, x: SIGN.side, hor: SIGN.horizon },
          { t: Math.max(LENGTH, 0.9 * runSeconds + 0.1), z: rest + 0.3, v: 0, x: SIGN.side, hor: SIGN.horizon }];
}
// Does nothing stand between the ride's rests and their boards? Asked before a plant or a stone is set at `side`, `z`.
export const isKeptFree = (side, z) => keptFree.some((one) => z > one.z - 17 && z < one.z + 4 && Math.abs(side - one.x) < 6.5);

export function findRide(time) {
  const found = KEYS.findIndex((key) => key.t > time), after = clamp(found < 0 ? KEYS.length - 1 : found, 1, KEYS.length - 1), a = KEYS[after - 1], b = KEYS[after];
  const long = b.t - a.t || 1, s = clamp((time - a.t) / long, 0, 1), s2 = s * s, s3 = s2 * s;
  const z = (2 * s3 - 3 * s2 + 1) * a.z + (s3 - 2 * s2 + s) * long * a.v + (-2 * s3 + 3 * s2) * b.z + (s3 - s2) * long * b.v;
  // steering follows the way ridden: out of a rest the rider is back in the lane before the board, into a rest he pulls over late
  const way = b.z > a.z ? (z - a.z) / (b.z - a.z) : 0, share = b.x < a.x ? smooth((z - a.z) / 12) : smooth((way - 0.4) / 0.6);
  return { z, x: mix(a.x, b.x, share), hor: mix(a.hor, b.hor, smooth(s)) };
}
export const findSpeed = (time) => (findRide(time + 0.05).z - findRide(Math.max(0, time - 0.05)).z) / (time < 0.05 ? 0.05 + time : 0.1);

// Where a place on a board (metres right of its middle, metres above the ground, metres before its face) stands in the frame while the ride rests there.
export function findFramePlace(board, time, right, up, before = 0) {
  const zoom = FOCAL_PX / (board.z - findRide(time).z - before);
  return { x: 540 + right * zoom, y: findRide(time).hor - (up - EYE_HEIGHT) * zoom, zoom };
}

// the middle of the road: a slow bend. In the 3D world the ride goes towards -Z.
export const bendAt = (z) => 11 * Math.sin(z / 105) + 3 * Math.sin(z / 47 + 1);
export const slopeAt = (z) => (bendAt(z + 0.5) - bendAt(z - 0.5));
export function findSpot(z, side) {     // the point `side` metres right of the road's middle, and the road's heading there
  const heading = Math.atan(slopeAt(z));
  return { x: bendAt(z) + side * Math.cos(heading), z: -(z - side * Math.sin(heading)), heading };
}
// a board stands straight before the eye at the place where the ride rests
export function findBoardSpot(board, ahead = BOARD.stop) {
  const eye = findSpot(board.z - BOARD.stop, board.x);
  return { x: eye.x + Math.sin(eye.heading) * ahead, z: eye.z - Math.cos(eye.heading) * ahead, heading: eye.heading };
}
