// What happens on the desk of the letters look (`letter_table`), worked out from the scene's events before anything is drawn: when each thing comes
// and goes, when the post falls, and how near the viewer stands.

export const OPEN_SECONDS = 2.0;                                                     // from a thing's coming until it lies open
const LEAD = 0.8, SCENE_START = -0.9, LEAST_STAY = 2.6, LEAST_CLOSE_LOOK = 4.4;      // a thing comes a little before its word; the scene's first one is on its way as the scene opens
const VIEW = {wide: {x: 0, y: 0, far: 6.1}, photo: {x: 0, y: 0.3, far: 5.3}, paper: {x: 0, y: 0, far: 5.8}, post: {x: 0, y: 0, far: 7.2}};
const POST = {lead: 0.2, seconds: 5, clear: 0.8, step: 0.03, wide: 2.2, high: 3.6, turn: 1.5};
const FOREVER = 1e6;

const spot = (k, n) => { const value = Math.sin(k * 91.7 + n * 47.3) * 4375.85; return value - Math.floor(value); };

// eventList: [{action: "open" | "post", target, start}] in the order of the words; thingDict: {id: kind}. Gives {thingList: [{id, from, to, turn, side}],
// postList: [{from, to, x, y, turn, side, level, isFront}], viewList: [{from, x, y, far}]}.
export function planLetters({eventList, thingDict, postCount, sceneEnd}) {
  if (!eventList.length) {
    throw new Error("letter_table: the scene begins with something on the desk: put an \"open\" with its first thing, or the \"post\", on the first word");
  }
  if (eventList.filter(({action}) => action === "post").length > 1) {
    throw new Error("letter_table: the post falls once in a scene: leave the second \"post\" out");
  }
  const stepList = eventList.map(({action, target, start}, k) => {
    const from = start - (action === "post" ? POST.lead : LEAD);
    return {action, target, from: k === 0 ? Math.min(from, SCENE_START) : from};
  });
  stepList.forEach(({action, target, from}, k) => {
    const next = stepList[k + 1], name = action === "post" ? "the post" : `"${target}"`;
    if (next && next.from - from < LEAST_STAY) {
      throw new Error(`letter_table: ${name} lies on the desk for ${Math.max(0, next.from - from).toFixed(1)} s before the next thing comes, and needs ${LEAST_STAY} s: put the next action on a later word, or leave one out`);
    }
    if (action === "open" && stepList.findIndex((one) => one.target === target) !== k) {
      throw new Error(`letter_table: ${name} is opened twice: an envelope is opened once, so give the second moment another thing`);
    }
  });

  const thingList = [], postList = [], viewList = [{from: -9, ...VIEW.wide}];
  stepList.forEach(({action, target, from}, k) => {
    const next = stepList[k + 1], until = next ? next.from : FOREVER;
    if (action === "post") {
      const seconds = Math.min(POST.seconds, (next ? until : sceneEnd) - from - 1.6);
      for (let n = 0; n < postCount; n += 1) {
        postList.push({from: from + seconds * (n / postCount) ** 0.7, to: next ? until - POST.clear + POST.step * (postCount - n) : FOREVER, x: (spot(n, 1) - 0.5) * POST.wide, y: (spot(n, 2) - 0.5) * POST.high,
                       turn: (spot(n, 3) - 0.5) * POST.turn, side: spot(n, 4) > 0.5 ? 1 : -1, level: 1 + n, isFront: n % 3 !== 0});
      }
      viewList.push({from, ...VIEW.post});
      return;
    }
    const side = k % 2 ? -1 : 1;
    thingList.push({id: target, from, to: next ? until - 0.1 : FOREVER, turn: -0.025 * side, side});
    // the viewer comes close once the thing lies open, and goes back before the next one comes
    if (k > 0) {
      viewList.push({from: Math.max(viewList.at(-1).from, from - 1), ...VIEW.wide});
    }
    if (until - from >= LEAST_CLOSE_LOOK) {
      viewList.push({from: from + OPEN_SECONDS - 0.3, ...VIEW[thingDict[target] === "photo" ? "photo" : "paper"]});
    }
  });

  return {thingList, postList, viewList};
}
