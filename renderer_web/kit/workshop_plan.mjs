// What happens in a scene of `workshop_motorcycle`, worked out from the scene's events before anything is drawn: when the motorcycle falls into its parts,
// when a truck runs over the helmet, when the old parts are taken off and the new ones come, and where the viewer stands.

export const BEFORE = -9;                                                             // what is there as the scene opens
// The parts in the order they are put on the engine; they are taken off the other way round.
export const BUILD_ORDER = ["frame", "arm", "rear", "fork", "front", "pipes", "tank", "seat", "tail", "guard", "bars", "lamp"];
export const FALL_SECONDS = 2.1, CRUSH_SECONDS = 0.7;
const PART_SECONDS = 1.1, STRIP = {most: 4.5}, BUILD = {least: 3.5, rest: 0.6}, MOVE = {seconds: 1.4, lead: 0.3}, OPENING_REACH = 0.4, DRIFT = {least: 1.5, part: 0.93};

// Where the viewer stands and what they look at: x from the wall to the viewer, y up, z to the left.
export const VIEW_DICT = {
  whole: {eye: [8.1, 2.0, 5.6], look: [0, 0.56, 0.02]},
  fall: {eye: [11.2, 6.6, 1.0], look: [1.05, 0.1, -0.04]},
  helmet: {eye: [4.9, 2.2, 1.1], look: [1.72, 0.1, 0.06]},
  pieces: {eye: [9.6, 8.4, 0.5], look: [1.05, 0, -0.02]},
  engine: {eye: [7.9, 1.9, 5.2], look: [0, 0.55, 0.02]},
};
const VIEW_OF = {stand: "whole", crash: "fall", helmet: "helmet", crush: "helmet", pieces: "pieces", strip: "whole", build: "engine", done: "whole"};

const refuse = (reason) => { throw new Error(`workshop_motorcycle: ${reason}`); };

// eventList: [{action, start}] in the order of the words. Gives {crashAt, crushAt, stripDict, buildDict, isBare, viewList}: a time is Infinity when it never
// comes; stripDict and buildDict are {part: {from, seconds}}; `isBare` says the scene opens on the engine alone.
export function planWorkshop({eventList, sceneEnd}) {
  const plan = {crashAt: Infinity, crushAt: Infinity, stripDict: {}, buildDict: {}, isBare: false}, viewList = [];
  let state = "whole";

  const spread = (nameList, from, seconds) => Object.fromEntries(nameList.map((name, k) => [name, {from: from + k * Math.max(0, seconds - PART_SECONDS) / (nameList.length - 1), seconds: PART_SECONDS}]));
  const need = (action, stateList, reason) => {
    if (!stateList.includes(state)) {
      refuse(`"${action}" ${reason}`);
    }
  };
  const actionDict = {
    stand: () => need("stand", ["whole"], "shows the motorcycle whole: put it before the \"crash\" and before the \"strip\""),
    crash(start) {
      need("crash", ["whole"], "needs the motorcycle whole: one scene holds one crash");
      plan.crashAt = start;
      state = "pieces";
    },
    helmet: () => need("helmet", ["pieces"], "needs the helmet on the floor: put it after the \"crash\""),
    crush(start) {
      need("crush", ["pieces"], "needs the helmet on the floor: put it after the \"crash\"");
      if (plan.crushAt < Infinity) {
        refuse("the truck runs over the helmet once: take the second \"crush\" out");
      }
      if (start < plan.crashAt + FALL_SECONDS) {
        refuse(`"crush" comes ${(start - plan.crashAt).toFixed(1)} s after the "crash", while the parts still fall: leave at least ${FALL_SECONDS} s between them`);
      }
      plan.crushAt = start;
    },
    pieces: () => need("pieces", ["pieces"], "shows the parts on the floor: put it after the \"crash\""),
    strip(start, end) {
      need("strip", ["whole"], "needs the motorcycle whole: tell the crash in another scene");
      plan.stripDict = spread([...BUILD_ORDER].reverse(), start, Math.min(STRIP.most, end - start));
      state = "engine";
    },
    build(start, end, k) {
      if (k === 0) {
        plan.isBare = true;
        state = "engine";
      }
      need("build", ["engine"], "needs the engine alone: put it after the \"strip\", or first in the scene");
      if (end - start < BUILD.least) {
        refuse(`"build" has ${(end - start).toFixed(1)} s until the next event, too short to see twelve parts come: give it at least ${BUILD.least} s`);
      }
      plan.buildDict = spread(BUILD_ORDER, start, end - start - BUILD.rest);
      state = "new";
    },
    done: () => need("done", ["new"], "shows the new motorcycle: put it after the \"build\""),
  };

  eventList.forEach(({action, start}, k) => {
    actionDict[action](start, eventList[k + 1]?.start ?? sceneEnd, k);
    const name = VIEW_OF[action], view = {name, ...VIEW_DICT[name]}, last = viewList.at(-1);
    if (!last) {
      const opening = action === "crash" && start > OPENING_REACH ? {name: "whole", ...VIEW_DICT.whole} : view;
      viewList.push({...opening, from: BEFORE});
    }
    if (viewList.at(-1).name !== name) {
      drift(viewList, start - MOVE.lead);
      viewList.push({...view, from: Math.max(0, start - (action === "crash" ? 0 : MOVE.lead)), seconds: MOVE.seconds});
    }
  });
  if (!eventList.length) {
    refuse("nothing happens: give the scene a \"stand\", a \"crash\", a \"strip\" or a \"build\"");
  }
  drift(viewList, sceneEnd);

  return {...plan, viewList};
}

// While nothing new is looked at, the viewer comes slowly closer in one straight way.
function drift(viewList, to) {
  const last = viewList.at(-1), from = Math.max(0, last.from + (last.seconds || 0));
  if (to - from >= DRIFT.least) {
    viewList.push({...last, eye: last.eye.map((value, k) => last.look[k] + (value - last.look[k]) * DRIFT.part), from, seconds: to - from});
  }
}
