// What happens round the gramophone in a scene of `gramophone_table`, worked out from the scene's events before anything is drawn: when each thing is
// put down and taken away, when the needle goes down or is lifted, and where the viewer stands.

export const FOREVER = 1e6, BEFORE = -9;                                             // BEFORE: what stands there as the scene opens
const LEAD = {place: 0.5, play: 0.2, stop: 0.3}, OPENING_COMES = -0.35, OPENING_REACH = 0.8;   // a thing comes a little before its word; the scene's first one is on its way as the scene opens
const VIEW_LEAD = 0.7, GO_LEAD = 0.4, LEAST_STAY = 2, DRIFT = {after: 1.6, part: 0.94, least: 1.5};   // the viewer comes 6 parts of 100 closer while a view holds
export const VIEW = {
  machine: {x: 0.17, y: -0.25, z: 1.18, far: 8, low: 0.27, side: 0.26},
  record: {x: 0.12, y: -0.1, z: 0.64, far: 3.7, low: 0.62, side: -0.32},
  photo: {x: -0.4, y: -1.2, z: 0.75, far: 4.9, low: 0.13, side: -0.02},
  telegram: {x: -0.06, y: -0.3, z: 0.64, far: 5.4, low: 0.64, side: 0},
};
const VIEW_OF_ACTION = {show_machine: "machine", show_record: "record", play: "record", stop: "record"};

// eventList: [{action, target, start}] in the order of the words; kindDict: {id: "photo" | "telegram"}. Gives {thingList: [{id, from, to}],
// playList: [{from, on}], viewList: [{from, x, y, z, far, low, side, seconds?}]}.
export function planGramophone({eventList, kindDict, startsSilent, sceneEnd}) {
  if (!eventList.length) {
    throw new Error("gramophone_table: the scene shows nothing: put a \"place\", \"show_machine\" or \"show_record\" on the first word");
  }
  const thingList = [], playList = [{from: BEFORE, on: !startsSilent}], viewList = [];
  const drift = (to) => {
    const last = viewList.at(-1), driftFrom = last && Math.max(0, last.from + DRIFT.after);
    if (last && to - driftFrom >= DRIFT.least) {
      viewList.push({...last, from: driftFrom, far: last.far * DRIFT.part, seconds: to - driftFrom});
    }
  };
  const goTo = (view, from) => {
    drift(from);
    viewList.push({...VIEW[view], from});
  };
  const takeAway = (from) => {
    const last = thingList.at(-1);
    if (!last || last.to !== FOREVER) {
      return;
    }
    if (from - last.from < LEAST_STAY) {
      throw new Error(`gramophone_table: "${last.id}" is seen for ${Math.max(0, from - last.from).toFixed(1)} s before the next action takes it away, and needs ${LEAST_STAY} s: put the next action on a later word, or leave one out`);
    }
    last.to = from;
  };

  eventList.forEach(({action, target, start}, k) => {
    const isPlaying = playList.at(-1).on, isOpening = k === 0 && start <= OPENING_REACH, viewFrom = isOpening ? BEFORE : start - VIEW_LEAD;
    if (action === "place") {
      if (thingList.some(({id}) => id === target)) {
        throw new Error(`gramophone_table: "${target}" is placed twice: give the second moment another thing`);
      }
      if (kindDict[target] === "telegram" && isPlaying) {
        throw new Error(`gramophone_table: the telegram "${target}" lies down on the record, and the record still turns: put a "stop" before it`);
      }
      const from = isOpening ? OPENING_COMES : start - LEAD.place;
      takeAway(from - GO_LEAD);
      thingList.push({id: target, from, to: FOREVER});
      goTo(kindDict[target], viewFrom);
      return;
    }
    takeAway(start - VIEW_LEAD);
    if (action === "play" || action === "stop") {
      if ((action === "play") === isPlaying) {
        throw new Error(`gramophone_table: "${action}" finds the record ${isPlaying ? "turning" : "still"} already: leave it out, or set \`starts_silent\` to what the scene before ended on`);
      }
      playList.push({from: start - LEAD[action], on: action === "play"});
    }
    goTo(VIEW_OF_ACTION[action], viewFrom);
  });
  drift(sceneEnd);

  return {thingList, playList, viewList};
}
