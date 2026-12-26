// What happens on the board in a scene of `boardgame_trip`, worked out from the scene's events before anything is drawn: when each piece hops to which
// field, when the storm rages, and where the viewer stands.

export const BEFORE = -9;                                                             // what stands there as the scene opens
const HOP_SECONDS = {slow: 0.46, run: 0.34}, RUN_FROM = 5, HOP_LEAD = 0.15, VIEW_LEAD = 0.7, OPENING_REACH = 0.8;
const STORM_LEAD = 0.25, LEAST_STORM = 2.5, WHOLE_SECONDS = 1.6, DRIFT = {after: 1.7, part: 0.92, least: 1.5};   // the viewer comes 8 parts of 100 closer while a view holds
// `isFollowing`: x and y are counted from the figure, which the viewer follows from field to field; without it they are a place of the board.
export const VIEW = {
  beside: {isFollowing: true, x: 0.12, y: 0.12, far: 2.9, low: 0.72, up: 0.12},
  run: {isFollowing: true, x: 0.08, y: 0.1, far: 3.3, low: 0.72, up: 0.12},
  storm: {isFollowing: true, x: 0, y: 0.1, far: 3, low: 0.6, up: 0.22},
  near: {isFollowing: true, x: 0.04, y: 0.1, far: 1.95, low: 0.42, up: 0.28},
  whole: {isFollowing: false, x: 0, y: 0, far: 14.2, low: 1.2, up: 0},
};

// eventList: [{action, targetList, start}] in the order of the words. Gives {hopList, rivalList: [{from, seconds, field}], stormList: [{from, to}],
// viewList: [{from, seconds?, isFollowing, x, y, far, low, up}]}; the first hop of `hopList` is where the figure stands.
export function planTrip({eventList, startsOn, sceneEnd}) {
  if (!eventList.length) {
    throw new Error("boardgame_trip: nothing happens on the board: give the scene a \"hop\", \"storm\" or \"show_board\"");
  }
  const hopList = [{from: BEFORE, seconds: HOP_SECONDS.slow, field: startsOn}], rivalList = [], stormList = [], viewList = [{...VIEW.beside, from: BEFORE}];
  const drift = (to) => {
    const last = viewList.at(-1), from = Math.max(0, last.from + DRIFT.after);
    if (to - from >= DRIFT.least) {
      viewList.push({...last, from, far: last.far * DRIFT.part, seconds: to - from});
    }
  };
  const goTo = (name, start) => {
    if (start <= OPENING_REACH) {                                                     // the scene opens there
      viewList[0] = {...VIEW[name], from: BEFORE};
      return;
    }
    drift(start - VIEW_LEAD);
    viewList.push({...VIEW[name], from: start - VIEW_LEAD, ...(name === "whole" ? {seconds: WHOLE_SECONDS} : {})});
  };
  const addHops = (list, who, targetList, start) => {
    const seconds = targetList.length >= RUN_FROM ? HOP_SECONDS.run : HOP_SECONDS.slow, last = list.at(-1), from = start - HOP_LEAD;
    if (last && from < last.from + last.seconds) {
      throw new Error(`boardgame_trip: ${who} is still hopping when the next hop starts, ${(last.from + last.seconds - from).toFixed(1)} s too early: put that action on a later word, or give it fewer fields`);
    }
    if (last && last.field === targetList[0]) {
      throw new Error(`boardgame_trip: ${who} stands on "${last.field}" already: name the next field first`);
    }
    targetList.forEach((field, k) => list.push({from: from + k * seconds, seconds, field}));
  };
  let isFar = false;

  eventList.forEach(({action, targetList, start}) => {
    const storm = stormList.at(-1), isStormy = storm?.to === Infinity;
    if (action === "hop") {
      addHops(hopList, "the figure", targetList, start);
      if (!isFar && !isStormy) {
        goTo(targetList.length >= RUN_FROM ? "run" : "beside", start);
      }
    } else if (action === "rival") {
      addHops(rivalList, "the other player", targetList, start);
    } else if (action === "storm") {
      if (isStormy) {
        throw new Error("boardgame_trip: a \"storm\" comes while one rages: leave it out, or put a \"calm\" before it");
      }
      stormList.push({from: start - STORM_LEAD, to: Infinity});
      isFar = false;
      goTo("storm", start);
    } else if (action === "calm") {
      if (!isStormy || start - storm.from < LEAST_STORM) {
        throw new Error(`boardgame_trip: ${isStormy ? `the storm rages for ${(start - storm.from).toFixed(1)} s and needs ${LEAST_STORM} s to be seen: put the "calm" on a later word` : "a \"calm\" comes with no storm before it: leave it out"}`);
      }
      storm.to = start;
      goTo("beside", start);
    } else {
      isFar = action === "show_board";
      goTo(isFar ? "whole" : "near", start);
    }
  });
  drift(sceneEnd);

  return {hopList, rivalList, stormList, viewList};
}
