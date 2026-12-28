// What the hidden globe shows at each second: how far the closet's door is open, how many name flags have left their home on the globe, and
// where the camera is.

const listPictures = (kind, last, step) => Array.from({length: last / step + 1}, (_, index) => `${kind}-${String(index * step).padStart(3, "0")}`);

export const DOOR = {step: 4, pictures: listPictures("door", 100, 4)};               // how far the door is open, in percent
export const FLAGS = {step: 5, pictures: listPictures("flags", 400, 5)};             // the hundreds count the flags that have gone, the rest is the way of the next one

// Each set of pictures: how many seconds each of its flags needs, in the order they go.
export const SETS = {"mark-twain": {flagSeconds: [1.3, 1.3, 2.0, 1.2]}};

// How long each event of the closet takes, in seconds.
export const SECONDS = {look: 0.5, open: 2.4, near: 2.6};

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

// Give me the plan of one scene. An order the globe cannot follow, or an event with no time to be seen, is refused by name.
export function planGlobe({set, start, events, sceneEnd}) {
  const {flagSeconds} = SETS[set];
  const steps = [];
  let freeFrom = 0, gone = 0;
  for (const {action, start: begins} of events) {
    if (action === "look") continue;
    const before = steps.length ? steps[steps.length - 1] : null;
    if (start === "closet" && action === "next") throw new Error("`next` moves a name flag, and in the closet there is none: start the scene with `flags`");
    if (start === "flags" && action !== "next") throw new Error(`\`${action}\` belongs to the closet: start the scene with \`closet\``);
    if (steps.some((step) => step.action === action) && action !== "next") throw new Error(`\`${action}\` comes twice: the door opens once, and the camera goes near once`);
    if (action === "near" && !before) throw new Error("`near` goes to a globe nobody sees yet: put `open` before it");
    if (action === "next" && gone === flagSeconds.length) throw new Error(`there are ${flagSeconds.length} flags, and all of them have gone: take a \`next\` out`);
    const seconds = action === "next" ? flagSeconds[gone++] : SECONDS[action];
    if (begins < freeFrom) throw new Error(`\`${action}\` starts before the step ahead of it is over: put it at least ${before.seconds} seconds after it`);
    if (sceneEnd - begins < seconds) throw new Error(`the scene ends before \`${action}\` is over: put it at least ${seconds} seconds before the end`);
    steps.push({action, begins, seconds});
    freeFrom = begins + seconds;
  }

  return {
    seconds: steps.map((step) => step.seconds),
    find(time) {
      let done = 0, near = 0;
      for (const {action, begins, seconds} of steps) {
        const share = hold((time - begins) / seconds);
        if (action === "near") near = ease(share);
        else done += 100 * share;
      }
      const {step, pictures} = start === "closet" ? DOOR : FLAGS;
      const place = done / step, picture = Math.min(pictures.length - 1, Math.floor(place + 1e-9));
      const wide = {x: WHOLE.x + (BALL.x - WHOLE.x) * near, y: WHOLE.y + (BALL.y - WHOLE.y) * near, near: WHOLE.near + (BALL.near - WHOLE.near) * near};
      const camera = keepInside({...wide, near: wide.near * (1 + DRIFT * hold(time / sceneEnd))});
      return {camera, done, picture, next: Math.max(0, place - picture)};
    }
  };
}
