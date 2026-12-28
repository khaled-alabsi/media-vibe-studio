// What the note in braille shows at each second: where the camera is, how far the light has sunk and the dots have come up, and whether the lamp burns.

export const STEP = 5;                                    // a picture for every 5 percent of the sinking light, from note-000 to note-100
export const NOTE = Array.from({length: 100 / STEP + 1}, (_, index) => `note-${String(index * STEP).padStart(3, "0")}`);

// Each set of pictures: where the news item lies on the whole picture (left, top, width and height, as shares of it).
export const SETS = {"helen-keller": {item: {x: 0.222, y: 0.226, w: 0.53, h: 0.104}}};

// How long each event takes, in seconds.
export const SECONDS = {look: 0.5, read: 1.8, blank: 2.0, feel: 4.2, lamp: 2.8};

const ORDER = ["read", "blank", "feel", "lamp"];
const DRIFT = 0.035;                                      // how much nearer the camera comes from the scene's first to its last second

const hold = (value) => Math.min(1, Math.max(0, value));
const ease = (value) => { const part = hold(value); return part * part * (3 - 2 * part); };

// Where the camera looks: the middle of its view as shares of the picture, and how near it is. The view never leaves the picture.
function keepInside({x, y, near}) {
  const half = 0.5 / near;
  return {x: Math.min(1 - half, Math.max(half, x)), y: Math.min(1 - half, Math.max(half, y)), near};
}

const WHOLE = {x: 0.5, y: 0.5, near: 1};
const SHEET = keepInside({x: 0.52, y: 0.52, near: 1.2});

// Give me the plan of one scene. An order the note cannot follow, or an event with no time to be seen, is refused by name.
export function planNote({set, start, events, sceneEnd}) {
  const {item} = SETS[set];
  const viewDict = {read: keepInside({x: item.x + item.w / 2, y: item.y + item.h / 2, near: 1.6}), blank: SHEET, feel: SHEET, lamp: WHOLE};
  const steps = [];
  let view = WHOLE, freeFrom = 0;
  for (const {action, start: begins} of events) {
    if (action === "look") continue;
    const before = steps.length ? steps[steps.length - 1].action : null;
    if (before && ORDER.indexOf(action) <= ORDER.indexOf(before)) throw new Error(`\`${action}\` comes after \`${before}\`: the scene goes one way, in the order ${ORDER.join(", ")}`);
    if (start === "risen" && action !== "lamp") throw new Error(`\`${action}\` is over when the scene starts \`risen\`: only \`lamp\` follows, or start it by \`day\``);
    if (start === "day" && action === "lamp" && before !== "feel") throw new Error("`lamp` shines on dots that have come up: put `feel` before it, or start the scene `risen`");
    if (begins < freeFrom) throw new Error(`\`${action}\` starts before \`${before}\` is over: put it at least ${SECONDS[before]} seconds after it`);
    if (sceneEnd - begins < SECONDS[action]) throw new Error(`the scene ends before \`${action}\` is over: put it at least ${SECONDS[action]} seconds before the end`);
    steps.push({action, begins, from: view, to: viewDict[action]});
    view = viewDict[action];
    freeFrom = begins + SECONDS[action];
  }

  return {
    find(time) {
      let now = WHOLE, risen = start === "risen" ? 100 : 0, lamp = 0, lit = 0;
      for (const {action, begins, from, to} of steps) {
        if (time < begins) break;
        const share = ease((time - begins) / SECONDS[action]);
        now = {x: from.x + (to.x - from.x) * share, y: from.y + (to.y - from.y) * share, near: from.near + (to.near - from.near) * share};
        if (action === "read") lit = share;
        else lit *= 1 - share;
        if (action === "feel") risen = 100 * share;
        if (action === "lamp") lamp = share;
      }
      const near = now.near * (1 + DRIFT * hold(time / sceneEnd)), camera = keepInside({x: now.x, y: now.y, near});
      const place = risen / STEP, picture = Math.min(NOTE.length - 1, Math.floor(place));
      return {camera, risen, picture, next: place - picture, lamp, lit};
    }
  };
}
