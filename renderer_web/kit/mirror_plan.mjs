// What happens with the dressing room mirror (`mirror_table`), worked out from the scene's events before anything is drawn: when the mirror swings,
// what stands in its glass after each swing, when the bulbs come on or go out, and how near the viewer stands.

export const SWING_SECONDS = 1.15;
const SWING_LEAD = 0.55;                                                              // the new face stands about when its word is said
const VIEW = {near: {x: 0, y: 0.05, far: 9.4}, nearer: {x: 0, y: 0.12, far: 8.8}, bulbs: {x: 0, y: 0, far: 11.2}};   // the bulbs beside the mirror show only from farther away
const LIGHT = {lead: 0.5, seconds: 1.3}, DIM = {seconds: 5.5}, BULBS_VIEW_LEAD = 1.6;
const EMPTY = null;

// eventList: [{action, target, start}] in the order of the words; areBulbsLit: the bulbs burn from the scene's start.
// Gives {shownList: [photo id, or null for the empty glass], turnList: [second of each swing], viewList, bulbList}.
export function planMirror({eventList, areBulbsLit = false}) {
  const shownList = [], turnList = [], bulbList = [{from: -9, lit: areBulbsLit ? 1 : 0}];
  const swingList = eventList.filter(({action}) => action === "swing" || action === "empty"), lightList = eventList.filter(({action}) => action === "light" || action === "dim");
  if (!swingList.length || swingList[0].action === "empty") {
    throw new Error("mirror_table: the scene opens on a photo in the glass: put a \"swing\" with its first photo on the first word");
  }

  swingList.forEach(({action, target, start}, k) => {
    const shown = action === "empty" ? EMPTY : target, name = shown === EMPTY ? "the empty glass" : `the photo "${shown}"`;
    if (k > 0) {
      const from = start - SWING_LEAD, freeAt = turnList.length ? turnList.at(-1) + SWING_SECONDS : 0;
      if (shown === shownList.at(-1)) {
        throw new Error(`mirror_table: ${name} stands in the mirror already when the next swing brings it: name another photo`);
      }
      if (from < freeAt) {
        throw new Error(`mirror_table: the mirror still swings when it should bring ${name}, ${(freeAt - from).toFixed(1)} s too early: put that action on a later word, or leave the one before it out`);
      }
      turnList.push(from);
    }
    shownList.push(shown);
  });

  // the viewer comes a little nearer and goes back with the swings, and steps back once the bulbs matter
  const bulbsFrom = areBulbsLit ? -9 : lightList.length ? lightList[0].start - BULBS_VIEW_LEAD : Infinity;
  const viewList = [{from: -9, ...(areBulbsLit ? VIEW.bulbs : VIEW.near)}];
  turnList.filter((from) => from + SWING_SECONDS < bulbsFrom).forEach((from, k) => viewList.push({from, ...(k % 2 ? VIEW.near : VIEW.nearer)}));
  if (Number.isFinite(bulbsFrom) && bulbsFrom > 0) {
    viewList.push({from: bulbsFrom, seconds: 1.8, ...VIEW.bulbs});
  }

  lightList.forEach(({action, start}) => {
    const lit = action === "light" ? 1 : 0;
    if (lit === bulbList.at(-1).lit) {
      throw new Error(`mirror_table: "${action}" comes when the bulbs ${lit ? "burn already: leave it out, or say in \"bulbs_lit\" that they are dark at first" : "are dark already: \"light\" them first, or set \"bulbs_lit\""}`);
    }
    bulbList.push(lit ? {from: start - LIGHT.lead, lit, seconds: LIGHT.seconds} : {from: start, lit, seconds: DIM.seconds});
  });

  return {shownList, turnList, viewList, bulbList};
}
