// What the mushroom under the paving stone shows at each second: how far it has grown, how much of the meadow is there, and how near the camera is.

export const STEP = 5;                                    // a picture for every 5 percent of the growth, from yard-000 to yard-100
export const YARD = Array.from({length: 100 / STEP + 1}, (_, index) => `yard-${String(index * STEP).padStart(3, "0")}`);

// How far the mushroom has grown when the scene starts, and after each event, in percent.
const START = {closed: 0, stirred: 20};
const GROWN = {stir: 20, rise: 60, open: 100};

// How long each event takes, in seconds.
export const SECONDS = {look: 0.5, stir: 2.6, rise: 3.4, open: 3.0, meadow: 2.2};

const ORDER = ["stir", "rise", "open", "meadow"];
const NEAREST = 1.08;                                     // how much larger the picture is at the scene's end

const hold = (value) => Math.min(1, Math.max(0, value));
const ease = (value) => { const part = hold(value); return part * part * (3 - 2 * part); };

// Give me the plan of one scene. An order the mushroom cannot follow, or an event with no time to be seen, is refused by name.
export function planGrowth({start, events, sceneEnd}) {
  const steps = [];
  let grown = START[start], freeFrom = 0;
  for (const {action, start: begins} of events) {
    if (action === "look") continue;
    const before = steps.length ? steps[steps.length - 1].action : null;
    if (before && ORDER.indexOf(action) <= ORDER.indexOf(before)) throw new Error(`\`${action}\` comes after \`${before}\`: the mushroom only grows, in the order ${ORDER.join(", ")}`);
    if (action === "stir" && start === "stirred") throw new Error("`stir` is over when the scene starts `stirred`: begin with `rise`, or start it `closed`");
    if (action === "meadow" && before !== "open") throw new Error("`meadow` follows the open mushroom: put `open` before it");
    if (begins < freeFrom) throw new Error(`\`${action}\` starts before \`${before}\` is over: put it at least ${SECONDS[before]} seconds after it`);
    if (sceneEnd - begins < SECONDS[action]) throw new Error(`the scene ends before \`${action}\` is over: put it at least ${SECONDS[action]} seconds before the end`);
    const to = GROWN[action] ?? grown;
    steps.push({action, begins, from: grown, to});
    grown = to;
    freeFrom = begins + SECONDS[action];
  }

  return {
    find(time) {
      let now = START[start], meadow = 0;
      for (const {action, begins, from, to} of steps) {
        if (time < begins) break;
        const share = ease((time - begins) / SECONDS[action]);
        if (action === "meadow") meadow = share;
        else now = from + (to - from) * share;
      }
      const place = now / STEP, picture = Math.min(YARD.length - 1, Math.floor(place));
      return {grown: now, picture, next: place - picture, meadow, near: 1 + (NEAREST - 1) * hold(time / sceneEnd)};
    }
  };
}
