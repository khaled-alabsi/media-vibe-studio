// What happens in a scene of `hands_wall`, worked out from the scene's events before anything is drawn: which photo the viewer stands at, what the
// shadows of the hands do under it, and how bright the sun is.

export const BEFORE = -9;                                                             // what is there as the scene opens
export const PHOTO = {gap: 2.3, y: 0.72, wide: 1.45, high: 1.9, rim: 0.085};         // the photos hang in one row; their frame's rim stands round them
export const HAND = {out: -4.3, up: -1.85, reach: 1.2, small: 0.72};                 // the wrist's height when nobody sees the hand and when it is up, and how far its fingers reach over it
const ACROSS = {right: 0.5, left: -0.48, alone: 0.3};                                 // where the wrists stand beside the photo's middle
const ALPHABET = {A: "A", B: "B", C: "C", D: "D", F: "F", I: "I", L: "L", N: "N", O: "O", S: "S", U: "U", V: "V", W: "W", Y: "Y"};
const SIDEWAYS = {C: 0.75, O: 0.75};                                                  // letters one reads from the side
const LETTER = {seconds: 0.57, slip: 0.2, pause: 1.3}, FLAP = {seconds: 0.42, up: 0.5}, HIDDEN = {seconds: 0.01, before: 0.03};
// Where the viewer stands: how high they look, and how far from the wall.
const VIEW = {near: {y: 0.62, far: 7.9}, hands: {y: -0.15, far: 9.6}, low: {y: -0.34, far: 9.3}}, DRIFT = {part: 0.955, least: 1.5}, WALK = {lead: 0.5, seconds: 1.3}, OPENING_REACH = 0.4;
const SUN = {full: 1, ill: 0.72, dusk: 0.62};

const refuse = (reason) => { throw new Error(`hands_wall: ${reason}`); };

// photoList: [{id}]; spell: the letters the talking hand spells; eventList: [{action, targetList, start}] in the order of the words. The scene opens at
// the first photo. Gives {placeDict: {id: x}, handList: [{name, side, size, stepList: [{from, seconds, pose, x, y, turn, lean, still}]}],
// viewList: [{from, seconds?, x, y, far}], sunList: [{from, seconds?, lit}]}.
export function planWall({photoList, spell = "", eventList, sceneEnd}) {
  const placeDict = Object.fromEntries(photoList.map(({id}, k) => [id, k * PHOTO.gap])), viewList = [{from: BEFORE, x: 0, ...VIEW.near}], sunList = [{from: BEFORE, lit: SUN.full}];
  const handDict = {right: {side: "right", size: 1}, left: {side: "left", size: 1}, small_right: {side: "right", size: HAND.small}, small_left: {side: "left", size: HAND.small}};
  Object.values(handDict).forEach((hand) => { hand.stepList = [{from: BEFORE, pose: "rest", x: 0, y: HAND.out}]; });
  const seenSet = new Set([photoList[0].id]);
  let x = 0, state = "none";

  const lastOf = (name) => handDict[name].stepList.at(-1), isUp = (name) => lastOf(name).y > HAND.out;
  const move = (name, from, pose, across, y, more = {}) => {
    if (!isUp(name)) {                                                                // a hand nobody sees goes to its new place first
      handDict[name].stepList.push({from: from - HIDDEN.before, seconds: HIDDEN.seconds, pose: "rest", x: x + across, y: HAND.out});
    }
    handDict[name].stepList.push({from, pose, x: x + across, y, seconds: 0.5, ...more});
  };
  const sink = (nameList, from, seconds = 0.7) => nameList.filter(isUp).forEach((name) => handDict[name].stepList.push({...lastOf(name), from, seconds, y: HAND.out}));
  const others = (...keptList) => Object.keys(handDict).filter((name) => !keptList.includes(name));
  const drift = (to) => {
    const last = viewList.at(-1), from = Math.max(0, last.from + (last.seconds || 0));
    if (to - from >= DRIFT.least) {
      viewList.push({...last, far: last.far * DRIFT.part, from, seconds: to - from});
    }
  };
  const look = (view, from, seconds) => {
    if (viewList.at(-1).x !== x || viewList.at(-1).name !== view) {
      drift(from);
      viewList.push({x, name: view, ...VIEW[view], from, seconds});
    }
  };
  const light = (lit, from, seconds) => {
    if (sunList.at(-1).lit !== lit) {
      sunList.push({lit, from, seconds});
    }
  };
  const need = (action, stateList, reason) => {
    if (!stateList.includes(state)) {
      refuse(`"${action}" ${reason}`);
    }
  };

  const actionDict = {
    show(start, _, [id]) {
      if (!(id in placeDict)) {
        refuse(`no photo is named "${id}"`);
      }
      const isOpening = placeDict[id] === 0 && viewList.length === 1 && start <= OPENING_REACH;
      if (seenSet.has(id) && !isOpening) {
        refuse(`the viewer stood at the photo "${id}" before: show each photo once, and the first one hangs there from the scene's start`);
      }
      if (isOpening) {
        return;
      }
      const from = Math.max(0, start - WALK.lead);
      seenSet.add(id);
      sink(Object.keys(handDict), from);
      x = placeDict[id];
      state = "none";
      if (start <= OPENING_REACH && viewList.length === 1) {
        viewList.splice(0, 1, {from: BEFORE, x, ...VIEW.near});
      } else {
        look("near", from, WALK.seconds);
      }
      light(SUN.full, from, WALK.seconds);
    },
    raise_hands(start) {
      need("raise_hands", ["none"], "comes while other hands are up: put it after a \"show\" or a \"sink\"");
      look("hands", Math.max(0, start - 0.2), 1.4);
      move("right", start, "rest", ACROSS.right, HAND.up - 0.05, {seconds: 0.9});
      move("left", start + 0.2, "rest", ACROSS.left, HAND.up - 0.3, {seconds: 0.9});
      state = "two";
    },
    talk(start, end) {
      const speaks = state === "none" ? start + 0.9 : start + 0.1;                    // no letter before the hand is up
      if (state === "none") {
        actionDict.raise_hands(start);
      }
      need("talk", ["two"], "needs the two hands of somebody who speaks: put it after \"raise_hands\"");
      const poseList = spell ? [...spell].map((letter) => ALPHABET[letter]) : ["open", "flat", "cup"], round = poseList.length * LETTER.seconds + LETTER.pause;
      for (let from = speaks; from + LETTER.slip < end; from += round) {
        poseList.forEach((pose, k) => {
          const at = from + k * LETTER.seconds;
          if (at + LETTER.slip < end) {
            move("right", at, pose, ACROSS.right, HAND.up + 0.04 * (k % 3), {seconds: LETTER.slip, lean: SIDEWAYS[pose] || 0});
          }
        });
      }
      ["open", "cup"].flatMap((pose, k) => Array.from({length: 40}, (_, turn) => ({pose, at: speaks + (turn * 2 + k) * 1.05}))).sort((one, other) => one.at - other.at).filter(({at}) => at + 0.5 < end)
        .forEach(({pose, at}) => move("left", at, pose, ACROSS.left, HAND.up - (pose === "open" ? 0.05 : 0.2)));
    },
    stiffen(start) {
      need("stiffen", ["two"], "needs two hands that moved before: put it after \"raise_hands\" or \"talk\"");
      const still = {still: 1, lean: 0.05};
      look("low", start, 3);
      light(SUN.ill, start, 3);
      move("right", start, "locked", ACROSS.right, HAND.up - 0.05, {...still, seconds: 1.6, lean: 0.75});
      move("right", start + 1.6, "locked", ACROSS.right + 0.05, HAND.up - 0.5, {...still, seconds: 2.4, lean: 0.75, turn: -0.3});
      move("left", start + 0.2, "locked", ACROSS.left, HAND.up - 0.15, {...still, seconds: 1.7});
      move("left", start + 1.9, "locked", ACROSS.left - 0.03, HAND.up - 0.4, {...still, seconds: 2.3, turn: 0.15});
      state = "stiff";
    },
    help(start) {
      need("help", ["stiff"], "needs hands that cannot move: put it after \"stiffen\"");
      sink(["right"], start, 0.8);
      light(SUN.full, start, 2.5);
      move("small_right", start + 0.3, "cup", 0.62, HAND.up - 0.25, {seconds: 0.9, turn: 0.35});
      move("small_right", start + 1.3, "rest", 0.2, HAND.up, {seconds: 1, turn: 0.55});
      state = "helped";
    },
    bird(start, end) {
      need("bird", ["stiff", "helped", "none"], "comes while other hands speak: put it after \"help\", \"sink\" or a \"show\"");
      look("low", Math.max(0, start - 0.3), 1.4);
      light(SUN.full, start, 1.5);
      sink(others("small_right", "small_left"), start - 0.4, 0.7);
      for (let k = 0; start + k * FLAP.seconds < Math.max(end, start + 1); k += 1) {
        const from = start + k * FLAP.seconds, up = HAND.up - 0.2 + FLAP.up * Math.min(1, k / 9), aside = 0.16 * Math.sin(k * 0.55), isDown = k % 2 === 1;
        const wing = (turn) => ({seconds: k ? FLAP.seconds : 0.7, turn: turn * (isDown ? 0.6 : 1.12), lean: isDown ? 0.45 : 0});
        move("small_right", from, "flat", 0.12 + aside, up, wing(-1));
        move("small_left", from, "flat", -0.06 + aside, up, wing(1));
      }
      state = "bird";
    },
    raise_hand(start) {
      need("raise_hand", ["none"], "comes while another hand is up: put it after a \"show\" or a \"sink\"");
      look("low", Math.max(0, start - 0.2), 1.6);
      move("right", start, "rest", ACROSS.alone, HAND.up - 0.35, {seconds: 1.3});
      state = "one";
    },
    one_finger: (start) => signWith("one", start),
    two_fingers: (start) => signWith("two", start),
    lower(start) {
      need("lower", ["one"], "needs one hand that is up: put it after \"raise_hand\", \"one_finger\" or \"two_fingers\"");
      move("right", start, "rest", ACROSS.alone, HAND.up - 0.45, {seconds: 0.8});
    },
    sink(start) {
      if (!Object.keys(handDict).some(isUp)) {
        refuse("\"sink\" finds no hand that is up");
      }
      sink(Object.keys(handDict), start, 2.4);
      light(SUN.dusk, start, 2.4);
      state = "none";
    },
    both_one(start) {
      need("both_one", ["none"], "comes while another hand is up: put a \"sink\" or a \"show\" before it");
      look("low", Math.max(0, start - 0.2), 1.4);
      light(SUN.full, start, 1.6);
      move("left", start, "one", ACROSS.left, HAND.up - 0.1, {seconds: 1.1});
      move("right", start + 0.5, "one", ACROSS.right, HAND.up, {seconds: 1.1});
      state = "both";
    },
  };
  function signWith(pose, start) {
    sink(others("right"), start - 0.3);
    look("low", Math.max(0, start - 0.2), 1.6);
    move("right", start, pose, ACROSS.alone, HAND.up + (pose === "two" ? 0.03 : 0));
    state = "one";
  }

  eventList.forEach(({action, targetList, start}, k) => actionDict[action](start, eventList[k + 1]?.start ?? sceneEnd, targetList));
  if (viewList.length === 1 && x === 0) {
    refuse("nothing happens on the wall: give the scene a \"show\" of another photo or a hand");
  }
  drift(sceneEnd);

  return {
    placeDict,
    handList: Object.entries(handDict).filter(([, {stepList}]) => stepList.length > 1)
      .map(([name, {side, size, stepList}]) => ({name, side, size, stepList: stepList.map((step) => ({turn: 0, lean: 0, still: 0, seconds: 0.5, ...step}))})),
    viewList,
    sunList,
  };
}
