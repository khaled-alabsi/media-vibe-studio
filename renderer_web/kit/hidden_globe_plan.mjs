// What the hidden globe shows at each second: how far the closet's door is open, how many name flags have left their home on the globe, and
// where the camera is.

const listPictures = (kind, last, step) => Array.from({length: last / step + 1}, (_, index) => `${kind}-${String(index * step).padStart(3, "0")}`);

export const DOOR = {step: 4, pictures: listPictures("door", 100, 4)};               // how far the door is open, in percent
export const FLAGS = {step: 5, pictures: listPictures("flags", 400, 5)};             // the hundreds count the flags that have gone, the rest is the way of the next one

// Each set of pictures: how many seconds each of its flags needs, in the order they go.
export const SETS = {"mark-twain": {flagSeconds: [1.3, 1.3, 2.0, 1.2]}};

// How long each event of the closet takes, in seconds; and `near` on the table: the way down to the fallen flags, then the way along them.
export const SECONDS = {look: 0.5, open: 2.4, near: 2.6};
const TABLE_SECONDS = {down: 2.0, along: 3.4};

const DRIFT = 0.03;                                       // how much nearer the camera comes from the scene's first to its last second

const hold = (value) => Math.min(1, Math.max(0, value));
const ease = (value) => { const part = hold(value); return part * part * (3 - 2 * part); };

// Where the camera looks: the middle of its view as shares of the picture, and how near it is. The view never leaves the picture.
function keepInside({x, y, near}) {
  const half = 0.5 / near;
  return {x: Math.min(1 - half, Math.max(half, x)), y: Math.min(1 - half, Math.max(half, y)), near};
}

const WHOLE = {x: 0.5, y: 0.5, near: 1};
const BALL = {x: 0.485, y: 0.44, near: 1.38};             // the ball with its bow fills the frame's width
const FALLEN = {first: {x: 0.31, y: 0.7, near: 1.6}, last: {x: 0.69, y: 0.7, near: 1.6}};     // the flags on the table, from the left one to the right one

const mix = (from, to, share) => ({x: from.x + (to.x - from.x) * share, y: from.y + (to.y - from.y) * share, near: from.near + (to.near - from.near) * share});

// Give me the plan of one scene. An order the globe cannot follow, or an event with no time to be seen, is refused by name.
export function planGlobe({set, start, events, sceneEnd}) {
  const {flagSeconds} = SETS[set];
  const steps = [];
  let freeFrom = 0, gone = 0;
  for (const {action, start: begins} of events) {
    if (action === "look") continue;
    const before = steps.length ? steps[steps.length - 1] : null;
    if (start === "closet" && action === "next") throw new Error("`next` moves a name flag, and in the closet there is none: start the scene with `flags`");
    if (start === "flags" && action === "open") throw new Error(`\`${action}\` belongs to the closet: start the scene with \`closet\``);
    if (steps.some((step) => step.action === action) && action !== "next") throw new Error(`\`${action}\` comes twice: the door opens once, and the camera goes near once`);
    if (action === "near" && start === "closet" && !before) throw new Error("`near` goes to a globe nobody sees yet: put `open` before it");
    if (action === "next" && gone === flagSeconds.length) throw new Error(`there are ${flagSeconds.length} flags, and all of them have gone: take a \`next\` out`);
    if (action === "near" && start === "flags" && gone < flagSeconds.length) throw new Error("`near` goes to the flags on the table once all of them have left the globe: put it after the last `next`");
    const nearSeconds = start === "flags" ? TABLE_SECONDS.down + TABLE_SECONDS.along : SECONDS.near;
    const seconds = action === "next" ? flagSeconds[gone++] : action === "near" ? nearSeconds : SECONDS[action];
    if (begins < freeFrom) throw new Error(`\`${action}\` starts before the step ahead of it is over: put it at least ${before.seconds} seconds after it`);
    if (sceneEnd - begins < seconds) throw new Error(`the scene ends before \`${action}\` is over: put it at least ${seconds} seconds before the end`);
    steps.push({action, begins, seconds});
    freeFrom = begins + seconds;
  }

  return {
    seconds: steps.map((step) => step.seconds),
    find(time) {
      let done = 0, wide = WHOLE;
      for (const {action, begins, seconds} of steps) {
        const share = hold((time - begins) / seconds);
        if (action !== "near") done += 100 * share;
        else if (start === "closet") wide = mix(WHOLE, BALL, ease(share));
        else wide = mix(mix(WHOLE, FALLEN.first, ease((time - begins) / TABLE_SECONDS.down)), FALLEN.last, ease((time - begins - TABLE_SECONDS.down) / TABLE_SECONDS.along));
      }
      const {step, pictures} = start === "closet" ? DOOR : FLAGS;
      const place = done / step, picture = Math.min(pictures.length - 1, Math.floor(place + 1e-9));
      const camera = keepInside({...wide, near: wide.near * (1 + DRIFT * hold(time / sceneEnd))});
      return {camera, done, picture, next: Math.max(0, place - picture)};
    }
  };
}
