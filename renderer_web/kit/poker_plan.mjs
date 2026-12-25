// The poker table's measures, the way of the eye over it and the strength of its lamp. One unit is 10 cm; y points up, the viewer sits at +z.
export const CARD = { width: 0.635, height: 0.889 };
export const LARGE_CARD = { width: 0.84, height: 1.176 };     // a photo that stands alone, on chips or before the player
export const FELT = 0.012;                                    // a card lies this high over the cloth
export const FOCAL_PX = 1500;
const LONG_WAY = 1.6;                                         // from this distance on the eye rises over what stands on the table

export const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
export const mix = (a, b, share) => a + (b - a) * share;
export const smooth = (share) => { const s = clamp(share, 0, 1); return s * s * (3 - 2 * s); };
export const between = (time, from, until) => clamp((time - from) / (until - from), 0, 1);

export function makeRandom(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let v = Math.imul(state ^ (state >>> 15), 1 | state);
    v = (v + Math.imul(v ^ (v >>> 7), 61 | v)) ^ v;
    return ((v ^ (v >>> 14)) >>> 0) / 4294967296;
  };
}

// The eye above a point of the table, and the eye before something that stands there.
export const lookDown = (x, z, high, back = 0.42) => ({ eye: [x, high, z + back * high], look: [x, 0, z] });
export const lookAt = (x, z, far, high = 0.62, look = 0.5) => ({ eye: [x, high, z + far], look: [x, look, z] });

// The eye at any second, from keys {t, eye, look} in time order. It starts and stops softly on a long way, and goes over the table between two far places.
export function makeEyePath(keyList) {
  return (time) => {
    const after = keyList.findIndex((key) => key.t > time);
    if (after === 0) return keyList[0];
    if (after < 0) return keyList.at(-1);
    const a = keyList[after - 1], b = keyList[after], plain = between(time, a.t, b.t), way = Math.hypot(...a.eye.map((value, n) => b.eye[n] - value));
    const share = way < 0.3 ? plain : smooth(plain), lift = way > LONG_WAY ? 0.35 * Math.min(3, way) * Math.sin(Math.PI * share) : 0;
    const eye = a.eye.map((value, n) => mix(value, b.eye[n], share));
    eye[1] += lift;
    return { eye, look: a.look.map((value, n) => mix(value, b.look[n], share)) };
  };
}

// A thing's place at any second, from keys [time, x, z, turn]: slow at both ends of each part.
export function followPath(keyList, time) {
  const after = keyList.findIndex(([t]) => t > time);
  if (after === 0) return keyList[0].slice(1);
  if (after < 0) return keyList.at(-1).slice(1);
  const a = keyList[after - 1], b = keyList[after], share = smooth(between(time, a[0], b[0]));
  return [1, 2, 3].map((n) => mix(a[n], b[n], share));
}

// The lamp and the room behind the table; from `dimAt` on only a small pool of light is left, on `x`, `z`.
export const DAY_LIGHT = { lamp: 1, room: 1, wide: 1, spot: null };
export function dimLight(time, { dimAt, x, z }) {
  const evening = smooth(between(time, dimAt, dimAt + 3.5));
  return { lamp: mix(1, 0.92, evening), room: mix(1, 0.05, evening), wide: mix(1, 0.26, evening), spot: { x, z, share: evening } };
}

// Where a stack's chips lie after it has fallen: each lands on the cloth or on the ones already there. `way` is the direction of the fall.
export function scatterChips({ count, seed, radius, thick, way, spread = 1 }) {
  const random = makeRandom(seed), lyingList = [];
  for (let n = 0; n < count; n += 1) {
    const high = n / Math.max(1, count - 1), angle = Math.atan2(way.z, way.x) + (random() - 0.5) * 1.5, far = (0.18 + 0.95 * high * (0.65 + 0.7 * random())) * spread;
    const x = Math.cos(angle) * far, z = Math.sin(angle) * far;
    const under = lyingList.filter((one) => Math.hypot(one.x - x, one.z - z) < radius * 1.9), y = Math.max(0, ...under.map((one) => one.y + thick));
    // a chip that rests half on another leans off it
    const lowest = under.reduce((best, one) => (best === null || one.y > best.y ? one : best), null), away = lowest ? Math.hypot(x - lowest.x, z - lowest.z) : 0;
    const tilt = lowest && away > radius * 0.8 ? Math.min(0.2, thick / (away + 0.01)) : 0;
    lyingList.push({ x, z, y, tilt, tiltTo: lowest ? Math.atan2(z - lowest.z, x - lowest.x) : 0, turn: random() * 6.3 });
  }
  return lyingList;
}
