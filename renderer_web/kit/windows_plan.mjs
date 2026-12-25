// The brick house of the lit windows look: where each window is, how a lamp goes on and off behind its blind, and the way of the eye along the
// front. One unit is 10 cm; the front of the wall is z = 0, the pavement y = 0, and the eye stands in the street at +z.
import { between, clamp, mix, smooth } from "./poker_plan.mjs";

export const FOCAL_PX = 1500;
export const WINDOW = { wide: 13, high: 20 };
export const PANE_PX = 80;                                                         // a blind is painted with 80 points to the unit
export const BLIND = { wide: WINDOW.wide * PANE_PX, high: WINDOW.high * PANE_PX };
export const DOOR = { x: -10, low: 13, high: 38, wide: 13 };
// the windows' lower middles; `home` is the window above the door, `own` the one of the video's person, at the top
export const SPOTS = { low: [10, 17], first: [10, 47], home: [-10, 47], second: [-10, 77], third: [10, 77], fourth: [-10, 107], own: [10, 107] };
export const ROLE_SPOTS = ["low", "first", "second", "third", "fourth"];           // from the street up, in the order they light up
export const LAMP_ON = 0.55, LAMP_OFF = 0.35;                                      // the seconds a lamp takes

// A lamp flickers once as it goes on and dies in a moment: its light at a second, from its `burns` [[from, until], ...].
export function findLamp(burns, time) {
  for (const [from, until] of burns) if (time >= from && time < until + LAMP_OFF) {
    const since = time - from, on = since < 0.1 ? 7 * since : since < 0.2 ? 0.35 : 0.35 + 0.65 * smooth((since - 0.2) / (LAMP_ON - 0.2));
    return on * (1 - smooth((time - until) / LAMP_OFF));
  }
  return 0;
}

// The eye before one window, so the brass plate above it and the subtitles below it have room; `far` is its distance.
export const lookAtWindow = (name, far) => { const [x, y] = SPOTS[name]; return { eye: [x, y + 11.6, far], look: [x, y + 11.6, 0] }; };
export const lookAtHouse = (far) => ({ eye: [0, 70, far], look: [0, 71, 0] });

// The eye at any second, from keys {t, eye, look} in time order; it starts and stops softly at each.
export function makeWay(keyList) {
  return (time) => {
    const after = keyList.findIndex((key) => key.t > time);
    if (after === 0) return keyList[0];
    if (after < 0) return keyList.at(-1);
    const a = keyList[after - 1], b = keyList[after], share = smooth(between(time, a.t, b.t));
    return { eye: a.eye.map((value, n) => mix(value, b.eye[n], share)), look: a.look.map((value, n) => mix(value, b.look[n], share)) };
  };
}
// The lens is opened wider before one window than before the whole front, where everything stays sharp.
export const findLens = ([, , far]) => mix(0.12, 0.2, clamp((far - 30) / 12, 0, 1));
