// What happens in a scene of `medal_case`, worked out from the scene's events before anything is drawn: when each medal is hung up, when they fall into
// the pot and melt, when the coins fall, and where the viewer stands.

export const BEFORE = -9, NEVER = 1e6;                                                // what hangs there as the scene opens, and what does not happen in it
const COLUMN_LIST = [-0.66, 0, 0.66], ROW_LIST = [3.2, 1.75];                         // the pins of the case, 3 beside each other in 2 rows
const HANG = {lead: 0.35, every: 0.35}, FALL = {seconds: 1.1, every: 0.15}, MELT = {seconds: 2.6, seen: 0.6}, COINS = {every: 0.22, soonest: 0.75}, POT = {x: 0, y: -1.35, lead: 1.5};
const COIN_PLACE_LIST = [[-0.35, -2.45, 0.2], [0.12, -2.6, -0.5], [0.5, -2.32, 0.7], [-0.12, -2.95, 1.1], [0.42, -2.88, -0.2], [-0.55, -2.8, 2.2]];
// Where the viewer stands: the place looked at, how far from it, how steep from above, and how far to the side.
const VIEW = {
  oneMedal: {y: 0.5, far: 5.2, up: 0.03, side: 0.05},
  whole: {x: 0, y: 0.5, z: 1.72, far: 8.5, up: 0.03, side: 0},
  potBefore: {x: 0, y: -0.2, z: 1.5, far: 8.1, up: 0.2, side: 0},
  pot: {x: 0, y: -1.35, z: 0.42, far: 4.7, up: 0.98, side: 0},
  coins: {x: 0, y: -2.02, z: 0.15, far: 5.6, up: 0.9, side: 0},
};
const TOWARDS_MEDAL = {across: 0.7, under: 0.62};                                      // a single medal: how far the look turns to its side, and how far it hangs under its pin
const DRIFT = {part: 0.95, least: 1.5}, OPENING_REACH = 1.2, WHOLE_LEAD = 0.7;

const refuse = (reason) => { throw new Error(`medal_case: ${reason}`); };

// medalList: [{id, sign, silk}]; eventList: [{action, targetList, start}] in the order of the words. A medal no `hang` names hangs there from the start.
// Gives {medalList: [{id, sign, silk, x, z, from, leaves}], pot: {x, y, from, melts, isMolten} or null, coinList: [{x, y, turn, from}], viewList: [{from, seconds?,
// x, y, z, far, up, side}]}.
export function planCase({medalList, eventList, sceneEnd}) {
  if (!eventList.length) {
    refuse("nothing happens in the case: give the scene a \"hang\" or a \"melt\"");
  }
  const find = (action) => eventList.filter((event) => event.action === action), [melt] = find("melt"), [coins] = find("coins"), hangList = find("hang"), fromDict = {};

  // 1. each medal goes up at its word
  hangList.forEach(({targetList, start}) => targetList.forEach((id, k) => {
    if (id in fromDict) {
      refuse(`the medal "${id}" hangs there already: name each medal in one "hang" only`);
    }
    if (melt && start > melt.start) {
      refuse(`the medal "${id}" is hung up after the medals are melted: put the "hang" before the "melt"`);
    }
    fromDict[id] = start + HANG.lead + k * HANG.every;
  }));

  // 2. they fall into the pot one after the other, and melt
  const melts = melt ? melt.start + FALL.every * (medalList.length - 1) + FALL.seconds : Infinity, isMolten = melts + MELT.seconds;
  const pot = melt ? {x: POT.x, y: POT.y, from: melt.start > POT.lead + 0.6 ? melt.start - POT.lead + 0.6 : BEFORE, melts, isMolten} : null;
  if (melt && isMolten + MELT.seen > sceneEnd) {
    refuse(`the medals need ${(isMolten + MELT.seen - melt.start).toFixed(1)} s to fall and melt, and the scene ends ${(sceneEnd - melt.start).toFixed(1)} s after the "melt": put it on an earlier word`);
  }
  const lateId = melt && Object.keys(fromDict).find((id) => fromDict[id] > melt.start);
  if (lateId) {
    refuse(`the medal "${lateId}" does not hang yet when the medals are melted: put the "melt" on a later word`);
  }

  // 3. the coins are what the gold brought, so they come when it has melted
  if (coins && !melt) {
    refuse("the \"coins\" come with no \"melt\" before them: melt the medals first, or leave the coins out");
  }
  const soonest = melts + COINS.soonest * MELT.seconds;
  if (coins && coins.start < soonest) {
    refuse(`the "coins" come ${(soonest - coins.start).toFixed(1)} s before the medals have melted: put them on a later word, or the "melt" on an earlier one`);
  }

  const hungList = medalList.map((medal, k) => ({...medal, x: COLUMN_LIST[k % COLUMN_LIST.length], z: ROW_LIST[Math.floor(k / COLUMN_LIST.length)], from: fromDict[medal.id] ?? BEFORE, leaves: melt ? melt.start + k * FALL.every : NEVER}));

  return {
    medalList: hungList,
    pot,
    coinList: coins ? COIN_PLACE_LIST.map(([x, y, turn], k) => ({x, y, turn, from: coins.start + k * COINS.every})) : [],
    viewList: planViews({hungList, hangList, melt, coins, sceneEnd}),
  };
}

// The viewer stands near to a medal that hangs there alone and goes back once for the whole case as the next ones come, so no medal hangs in the band a
// phone cuts off at each side. Then they follow the medals into the pot and look at the coins.
function planViews({hungList, hangList, melt, coins, sceneEnd}) {
  const isAlone = hangList[0]?.targetList.length === 1 && hungList.every(({from}) => from > BEFORE), first = isAlone && hungList.find(({id}) => id === hangList[0].targetList[0]);
  const viewList = [{...(first ? {...VIEW.oneMedal, x: first.x * TOWARDS_MEDAL.across, z: first.z - TOWARDS_MEDAL.under} : VIEW.whole), from: BEFORE}];
  const drift = (to) => {
    const last = viewList.at(-1), from = Math.max(0, last.from + (last.seconds || 0));
    if (to - from >= DRIFT.least) {
      viewList.push({...last, far: last.far * DRIFT.part, from, seconds: to - from});
    }
  };
  const goTo = (name, from, seconds) => {
    drift(from);
    viewList.push({...VIEW[name], from, seconds});
  };
  const wider = hangList[1];
  if (first && wider) {
    goTo("whole", wider.start - WHOLE_LEAD, 1.8);
  }
  if (melt) {
    if (melt.start <= OPENING_REACH) {
      viewList.splice(0, viewList.length, {...VIEW.potBefore, from: BEFORE});
    } else {
      goTo("potBefore", Math.max(0, melt.start - 1.7), 1.6);
    }
    viewList.push({...VIEW.pot, from: melt.start + 0.5, seconds: 1.7});
  }
  if (coins) {
    goTo("coins", coins.start - 0.7, 1.4);
  }
  drift(sceneEnd);

  return viewList;
}
