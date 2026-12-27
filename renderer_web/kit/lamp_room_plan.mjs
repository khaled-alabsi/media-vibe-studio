// What the lamp room shows at each second: which of its pictures, how near the camera is, and how far the waking child's eyes are open.

export const PICTURES = {
  day: ["home", "chairs", "table", "empty"],
  bed: ["night", "first", "morning"]
};

// How long each event takes, in seconds.
export const SECONDS = {look: 0.5, taken: 2.4, wake: 1.9, first: 1.2, morning: 2.4};

const ALLOWED = {day: ["look", "taken"], bed: ["wake", "look", "first", "morning"]};
const NEAREST = 1.07;                                     // how much larger the picture is at the scene's end
const TOWARDS = {day: [48, 62], bed: [52, 50]};           // where the camera goes, in percent of the picture: the lamp

const hold = (value) => Math.min(1, Math.max(0, value));
const ease = (value) => { const part = hold(value); return part * part * (3 - 2 * part); };

// Give me how far the eyes are open, `time` seconds after they start to: half open, nearly shut again, then open.
function openEyes(time) {
  if (time <= 0) return 0;
  if (time < 0.5) return 0.45 * ease(time / 0.5);
  if (time < 0.8) return 0.45 - 0.33 * ease((time - 0.5) / 0.3);
  return 0.12 + 0.88 * ease((time - 0.8) / (SECONDS.wake - 0.8));
}

// Give me the plan of one scene. An event the view cannot show, or one with no time to be seen, is refused by name.
export function planRoom({view, events, sceneEnd}) {
  const startOf = {};
  for (const {action, start} of events) {
    if (!ALLOWED[view].includes(action)) throw new Error(`\`${action}\` belongs to the other view of the lamp room: \`${view}\` shows ${ALLOWED[view].join(", ")}`);
    if (action === "look") continue;
    if (action in startOf) throw new Error(`\`${action}\` comes twice in one scene of the lamp room: it can happen only once`);
    if (sceneEnd - start < SECONDS[action]) throw new Error(`the scene ends before \`${action}\` is over: put it at least ${SECONDS[action]} seconds before the end`);
    startOf[action] = start;
  }
  if ("wake" in startOf && startOf.wake > 0.6) throw new Error("`wake` opens the scene: put it on the scene's first word, since the picture is dark before it");
  if ("morning" in startOf && !("first" in startOf)) throw new Error("`morning` shows two dresses: put `first` before it, so the first one is seen on its own");
  if ("morning" in startOf && startOf.morning < startOf.first + SECONDS.first) throw new Error("`morning` comes before the first dress hangs there: put it at least 1.2 seconds after `first`");

  // Each picture lies on the one before it and comes in over it, so nothing of the room gets darker while it changes.
  const steps = view === "day"
    ? [0.0, 0.8, 1.6].map((after) => ({start: startOf.taken === undefined ? Infinity : startOf.taken + after, lasts: 0.7}))
    : ["first", "morning"].map((action) => ({start: startOf[action] ?? Infinity, lasts: SECONDS[action]}));

  return {
    find(time) {
      return {
        shown: [1, ...steps.map(({start, lasts}) => ease((time - start) / lasts))],
        open: "wake" in startOf ? openEyes(time - startOf.wake) : 1,
        near: 1 + (NEAREST - 1) * hold(time / sceneEnd),
        towards: TOWARDS[view]
      };
    }
  };
}
