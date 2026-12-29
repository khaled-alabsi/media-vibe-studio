// What the pub counter shows at each second: which of its pictures, and how near the camera is.

export const PICTURES = {
  hiding: ["hiding", "there"],
  leaving: ["side-there", "side-gone"]
};

// How long each event takes, in seconds.
export const SECONDS = {look: 0.5, served: 1.0, gone: 1.6};

const ALLOWED = {hiding: ["look", "served"], leaving: ["look", "gone"]};
const NEAREST = 1.10;                                     // how much larger the picture is at the scene's end
const TOWARDS = {hiding: [48, 72], leaving: [42, 58]};    // where the camera goes, in percent of the picture: the sunglasses, then the beer glass

const hold = (value) => Math.min(1, Math.max(0, value));
const ease = (value) => { const part = hold(value); return part * part * (3 - 2 * part); };

// Give me the plan of one scene. An event the view cannot show, or one with no time to be seen, is refused by name.
export function planCounter({view, events, sceneEnd}) {
  const change = ALLOWED[view][1];
  let changeStart = Infinity;
  for (const {action, start} of events) {
    if (!ALLOWED[view].includes(action)) throw new Error(`\`${action}\` belongs to the other view of the pub counter: \`${view}\` shows ${ALLOWED[view].join(", ")}`);
    if (action === "look") continue;
    if (changeStart < Infinity) throw new Error(`\`${action}\` comes twice in one scene of the pub counter: it can happen only once`);
    if (sceneEnd - start < SECONDS[action]) throw new Error(`the scene ends before \`${action}\` is over: put it at least ${SECONDS[action]} seconds before the end`);
    changeStart = start;
  }

  return {
    // The second picture lies on the first and comes in over it, so the counter never gets darker while it changes.
    find(time) {
      return {shown: [1, ease((time - changeStart) / SECONDS[change])], near: 1 + (NEAREST - 1) * hold(time / sceneEnd), towards: TOWARDS[view]};
    }
  };
}
