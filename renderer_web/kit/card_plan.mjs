// What happens on the card table (`card_table`), worked out from the scene's events before anything is drawn: where each card lies, when it moves,
// where the camera looks and when the daylight goes. No photo card ever lies on another: at most two lie on the cloth, one over the other in the
// picture, and a new one waits until its place is free.

export const MOVE_SECONDS = {deal: 0.85, turn: 0.75, take: 0.8, slide: 0.8};
const LEAD = {deal: 0.6, join: 0.6, leave: 0.2, turn: 0.35, look: 0.3, fan: 0.1, reveal: 0.3};     // a move starts this long before its word
const LEAVE_SECONDS = 1.7, LEAN_SECONDS = 1.6, DIM_SECONDS = 3, LIGHT_SECONDS = 1.6;
const FAN_STEP = 0.16, REVEAL_STEP = 0.13, SECOND_FAN_LATER = 0.25;                                 // seconds between two cards of a fan
const FAN_SIZE = 7, FAN_LEAN = 0.17, FAN_RADIUS = 1.3;
const DIM_LIGHT = 0.12;
const face = (isDown) => (isDown ? Math.PI : 0);
const lie = (x, y, turn, isDown = false, level = 0) => ({x, y, turn, over: face(isDown), level});

const LOWER = {x: -0.03, y: -0.45, turn: 0.025}, UPPER = {x: 0.1, y: 1.27, turn: -0.035}, LEANING = {x: 0.07, y: 1.012, turn: 0.13};
const FROM_BELOW = {x: 2.4, y: -4.6, turn: -2.6}, FROM_ABOVE = {x: 3.2, y: 4.4, turn: -2.2};
const OFF_LEFT = {x: -3.8, y: 0.6, turn: 0.9}, OFF_ABOVE = {x: 2.1, y: 4.6, turn: -0.5}, OFF_BELOW = {x: -2.6, y: -4.4, turn: 0.7};
const VIEW = {alone: {x: 0, y: -0.55, far: 4.6}, pair: {x: 0.03, y: 0.14, far: 7.7}, fan: {x: 0, y: -0.45, far: 10.8}};   // the cards end over the subtitles

// eventList: [{action, target, start}] in the order of the words; cardList: [{id, isFaceDown}]; fanCount: how many empty cards the fan holds.
// Gives {moveDict: {card id: [move]}, fanMoveList: [[move] of each empty card], viewList, dimList, firstShown: {card id: second}}.
export function planTable({eventList, cardList, fanCount = 0}) {
  const moveDict = Object.fromEntries(cardList.map((card) => [card.id, []])), isDown = Object.fromEntries(cardList.map((card) => [card.id, card.isFaceDown === true]));
  const viewList = [], dimList = [], firstShown = {};
  let fanMoveList = [], lower = null, upper = null, fanState = "none";

  const findPose = (id) => moveDict[id].at(-1).end;
  const freeAt = (id) => { const last = moveDict[id].at(-1); return last ? last.from + (last.seconds ?? MOVE_SECONDS[last.kind]) : -Infinity; };
  const move = (id, one, name) => {
    if (one.from < freeAt(id) - 0.01) {
      throw new Error(`card_table: the card "${id}" is still moving when its "${name}" comes, ${(freeAt(id) - one.from).toFixed(1)} s too early: put that action on a later word, or leave the one before it out`);
    }
    moveDict[id].push(one);
  };
  const look = (from, view) => viewList.push({from, ...view});
  const needLying = (id, action) => {
    if (id !== lower && id !== upper) {
      throw new Error(`card_table: "${action}" names the card "${id}", which does not lie on the table then: "deal" or "join" it first`);
    }
  };
  const take = (id, from, end) => move(id, {kind: "take", from: Math.max(from, freeAt(id)), start: findPose(id), end: {...end, over: face(isDown[id]), level: 0}}, "take");
  // The table is empty again a moment before `at`.
  const clear = (at) => {
    [upper, lower].filter(Boolean).forEach((id, k) => take(id, at - 0.45 + k * 0.1, OFF_LEFT));
    fanMoveList.forEach((moves, k) => { if (moves.at(-1).kind !== "take") { moves.push({kind: "take", from: at - 0.5 + (k % FAN_SIZE) * 0.02, start: moves.at(-1).end, end: {...OFF_LEFT, over: moves.at(-1).end.over, level: 0}}); } });
    upper = lower = null;
  };
  const land = (id, start, from, place, name) => {
    move(id, {kind: "deal", from: start, start: {...from, over: face(isDown[id]), level: 0}, end: lie(place.x, place.y, place.turn, isDown[id])}, name);
    firstShown[id] ??= start + MOVE_SECONDS.deal;
  };

  const doDict = {
    deal(id, start) {
      if (id === lower || id === upper) {
        throw new Error(`card_table: the card "${id}" lies on the table already: a "deal" clears the table for another card. To look at it alone use "look"`);
      }
      const isFirst = !viewList.length, from = isFirst ? Math.min(start, -0.3) : start - LEAD.deal;             // the scene opens on its first card
      clear(from + 0.1);
      land(id, from, FROM_BELOW, LOWER, "deal");
      look(from, VIEW.alone);
      lower = id;
    },
    join(id, start) {
      if (!lower || id === lower || id === upper) {
        throw new Error(`card_table: "join" lays the card "${id}" beside one that lies there: ${lower ? "it lies there itself already" : "\"deal\" a card first"}`);
      }
      const from = start - LEAD.join;
      if (upper) {
        take(upper, from - 0.25, OFF_LEFT);
      }
      land(id, from, FROM_ABOVE, UPPER, "join");
      look(from - 0.2, VIEW.pair);
      upper = id;
    },
    lean(id, start) {
      if (id !== upper) {
        throw new Error(`card_table: "lean" names the card "${id}": only the upper of two cards leans on the other, the one that came with "join"`);
      }
      move(id, {kind: "slide", from: start, seconds: LEAN_SECONDS, start: findPose(id), end: lie(LEANING.x, LEANING.y, LEANING.turn, isDown[id])}, "lean");
      look(start - 0.3, VIEW.pair);
    },
    leave(id, start, next) {
      needLying(id, "leave");
      const end = id === upper ? OFF_ABOVE : OFF_BELOW;
      move(id, {kind: "slide", from: start - LEAD.leave, seconds: LEAVE_SECONDS, start: findPose(id), end: {...end, over: face(isDown[id]), level: 0}}, "leave");
      if (id === upper) {
        upper = null;
        if (lower && next?.action !== "join") {
          look(start + 0.6, VIEW.alone);
        }
      } else {
        lower = upper;
        upper = null;
        if (lower) {
          look(start + 0.6, {...VIEW.alone, y: UPPER.y - 0.1});
        }
      }
    },
    turn(id, start) {
      needLying(id, "turn");
      const pose = findPose(id);
      isDown[id] = !isDown[id];
      move(id, {kind: "turn", from: start - LEAD.turn, seconds: isDown[id] ? 1.2 : MOVE_SECONDS.turn, start: pose, end: {...pose, over: face(isDown[id])}}, "turn");
      if (upper) {
        look(start - 0.7, VIEW.pair);
      }
    },
    look(id, start) {
      needLying(id, "look");
      const pose = findPose(id);
      look(start - LEAD.look, {x: pose.x + 0.03, y: pose.y - 0.1, far: VIEW.alone.far});
    },
    fan(_, start) {
      if (fanCount < 2 || fanState !== "none") {
        throw new Error(`card_table: ${fanState === "none" ? "\"fan\" needs `fan_count`, how many empty cards are dealt (2 to 14)" : "the fan is dealt once in a scene"}`);
      }
      const from = start - LEAD.fan, count = fanCount > FAN_SIZE ? 2 : 1;
      clear(from);
      fanMoveList = Array.from({length: fanCount}, (_unused, k) => {
        const row = Math.floor(k * count / fanCount), first = Math.ceil(row * fanCount / count), size = Math.ceil((row + 1) * fanCount / count) - first, place = k - first;
        const lean = ((size - 1) / 2 - place) * FAN_LEAN, middle = count === 1 ? -0.15 : row ? -1.33 : 0.97;
        const end = lie(-FAN_RADIUS * Math.sin(lean), middle + FAN_RADIUS * Math.cos(lean) - 1.1, lean, true, place);
        return [{kind: "deal", from: from + k * FAN_STEP, start: {...FROM_BELOW, over: Math.PI, level: place}, end, turnsAfter: (size - 1 - place) * REVEAL_STEP + row * SECOND_FAN_LATER}];
      });
      look(from - 0.1, count === 1 ? {...VIEW.fan, far: 8.8} : VIEW.fan);
      fanState = "dealt";
    },
    reveal(_, start) {
      if (fanState !== "dealt" || lower) {
        throw new Error("card_table: \"reveal\" turns the empty cards that \"fan\" dealt: put a \"fan\" before it, and no \"deal\" between them");
      }
      const from = start - LEAD.reveal, dealt = fanMoveList.at(-1)[0].from + MOVE_SECONDS.deal;
      if (from < dealt) {
        throw new Error(`card_table: the empty cards are still being dealt when "reveal" comes, ${(dealt - from).toFixed(1)} s too early: put it on a later word`);
      }
      // the uppermost card of a fan is turned first, so none passes through another
      fanMoveList.forEach((moves) => { const [{end, turnsAfter}] = moves; moves.push({kind: "turn", from: from + turnsAfter, start: end, end: {...end, over: 0}}); });
      fanState = "shown";
    },
    dim(_, start) { dimList.push({from: start, to: DIM_LIGHT, seconds: DIM_SECONDS}); },
    light(_, start) { dimList.push({from: start, to: 1, seconds: LIGHT_SECONDS}); },
  };
  eventList.forEach(({action, target, start}, k) => doDict[action](target, start, eventList[k + 1]));

  return {moveDict, fanMoveList, viewList, dimList, firstShown};
}
