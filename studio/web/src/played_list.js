// A list of the content that changes while the scene plays: the nodes of a linked list, the cells of an array, a stack or a queue. Its actions name
// a thing by its place at that moment, so the page plays the list step by step to know what stands where.

const LIST_CHANGES = {
  insert: (values, [place, value]) => values.splice(place, 0, value),
  remove: (values, [place]) => values.splice(place, 1),
  swap: (values, [one, other]) => { [values[one], values[other]] = [values[other], values[one]]; },
  set: (values, [place, value]) => { values[place] = value; },
  push: (values, [value]) => values.push(value),
  enqueue: (values, [value]) => values.push(value),
  pop: (values) => values.pop(),
  dequeue: (values) => values.shift(),
};

// Give me the list as it stands after the events, in play order.
export function playList(values, events) {
  const played = [...values];
  for (const event of events) {
    LIST_CHANGES[event.action]?.(played, event.targets || []);
  }
  return played;
}

// The event as it moves things about: a thing it brings in is `token`, and a cell with a new value is still that cell.
function readMove(event, token) {
  const targets = event.targets || [];
  return event.action === "set" ? {action: ""} : event.action === "insert" ? {...event, targets: [targets[0], token]}
    : ["push", "enqueue"].includes(event.action) ? {...event, targets: [token]} : event;
}

// Give me where the thing that starts at `place` of a list of `count` things stands after the events, or -1 once it went.
export function findPlaceAtMoment(count, place, events) {
  return playList(Array.from({length: count}, (_, at) => at), events.map((event) => readMove(event, null))).indexOf(place);
}

// Give me the animations with every step that names a place naming the same thing after the list, or the steps before it, changed. `oldThings` and
// `newThings` are the list before and after, each thing by a name of its own; `newAnimations` hold the same step objects as `oldAnimations`, but
// for the ones taken out or put in. A step of a thing that went goes with it, a light on several keeps the others, an arrow goes to the thing beside.
export function followSteps(oldThings, newThings, oldAnimations, newAnimations = oldAnimations) {
  let [oldList, newList] = [oldThings, newThings];
  let madeCount = 0;
  const findPlace = (place) => (oldList[place] === undefined ? -1 : newList.indexOf(oldList[place]));
  const makeToken = () => { madeCount += 1; return `made ${madeCount}`; };
  const playOld = (event, token = makeToken()) => { oldList = playList(oldList, [readMove(event, token)]); };
  const playNew = (event, token = makeToken()) => { newList = playList(newList, [readMove(event, token)]); };
  const findTargets = (action, targets) => {
    if (action === "insert") {
      const later = oldList.slice(targets[0]).map((thing) => newList.indexOf(thing)).find((place) => place >= 0);
      return [later ?? newList.length, ...targets.slice(1)];
    }
    if (action === "point") {
      const place = typeof targets[1] === "number" ? findPlace(targets[1]) : targets[1];
      return [targets[0], place === -1 ? (newList.length > 0 ? Math.min(targets[1], newList.length - 1) : null) : place];
    }
    if (["remove", "set"].includes(action)) {
      return findPlace(targets[0]) < 0 ? null : [findPlace(targets[0]), ...targets.slice(1)];
    }
    if (action === "swap") {
      const placeList = targets.map(findPlace);
      return placeList.includes(-1) ? null : placeList;
    }
    if (["pop", "dequeue"].includes(action)) {
      return newList.length > 0 ? targets : null;
    }
    if (["highlight", "done", "cross_out", "compare"].includes(action) && targets.length > 0) {
      const placeList = targets.map(findPlace).filter((place) => place >= 0);
      return placeList.length > 0 ? placeList : null;
    }
    return targets;
  };
  const follow = (event) => {
    const targets = findTargets(event.action, event.targets || []);
    const followed = targets === null ? null : {...event, ...(event.targets ? {targets} : {})};
    const token = makeToken();
    playOld(event, token);
    if (followed) {
      playNew(followed, token);
    }
    return followed;
  };
  return newAnimations.map((animation, at) => {
    const oldEvents = [...(oldAnimations[at]?.events || [])];
    const events = (animation.events || []).map((event) => {
      if (!oldEvents.includes(event)) {
        playNew(event);
        return event;
      }
      while (oldEvents[0] !== event) {
        playOld(oldEvents.shift());
      }
      oldEvents.shift();
      return follow(event);
    }).filter((event) => event !== null);
    oldEvents.forEach((event) => playOld(event));
    return {...animation, events};
  });
}

// Give me the scene with its later steps naming the same things after a step was put in or taken out, for a tool whose list a step makes longer or
// shorter (`changed_by` of the contract's rules). `scene` holds the step objects of `before` that stayed.
export function followStepChange(entry, before, scene) {
  const ruleList = Object.values(entry?.actions || {}).flatMap((action) => [action.target_numbers, ...(action.target_slots || []).map((slot) => slot.positions)]);
  const listKey = ruleList.find((rule) => rule?.changed_by !== undefined)?.list;
  if (!Array.isArray(before.data?.[listKey]) || before.animations.length !== scene.animations.length) {
    return scene;
  }
  const things = before.data[listKey].map((_, place) => `thing ${place}`);
  return {...scene, animations: followSteps(things, things, before.animations, scene.animations)};
}
