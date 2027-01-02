// Finds in a row of pictures the parts in which a dancer is pushed over the ground (check_dancer_places.mjs draws the pictures).
const SLOWEST_PUSH = 0.015;  // of her height in a second: less than that nobody sees
const LEAST_WAY = 0.12;      // of her height, in one part
const SHORTEST = 0.25;       // seconds: a change of place within one or two pictures is no push, she appears there
const FASTEST_PUSH = 5;     // of her height in a second: more is no push, she appears in another place
const SMALLEST = 0.10;       // of the picture's height: the feet of a smaller dancer are only some points

const areFeetSeen = ({feet, size, whole}) => whole > 0.25 && Math.abs(feet[0]) < 1 && Math.abs(feet[1]) < 1 && feet[2] < 1 && size > SMALLEST;
const measureWay = (one, two) => Math.hypot(one.x - two.x, one.z - two.z);

// `pictureList`: [{t, dancers: [{clip, x, z, tall, whole, feet, size}]}]. `x`, `z`: the place she stands on; `tall`: her height in the world;
// `feet`: where they are in the picture, from -1 to 1; `size`: her height as a share of the picture's.
// Gives [{from, to, dancers, way, pace}]
export function findPushedParts(pictureList) {
  // 1. The parts of each dancer. A dancer is the nearest one of the same clip in the picture before, since a scene with several may number them anew
  const partList = [];
  let openMap = new Map();
  for (let number = 1; number < pictureList.length; number += 1) {
    const {t, dancers} = pictureList[number], before = pictureList[number - 1], leftList = [...before.dancers], stillOpenMap = new Map();
    for (const now of dancers) {
      const last = leftList.filter(({clip}) => clip === now.clip).sort((one, two) => measureWay(one, now) - measureWay(two, now))[0];
      if (!last) continue;
      leftList.splice(leftList.indexOf(last), 1);
      const way = measureWay(now, last) / now.tall, pace = way / (t - before.t);
      if (!areFeetSeen(now) || !areFeetSeen(last) || pace < SLOWEST_PUSH || pace > FASTEST_PUSH) continue;
      const part = openMap.get(last) ?? {from: before.t, to: t, way: 0, pace: 0};
      if (!openMap.has(last)) partList.push(part);
      stillOpenMap.set(now, Object.assign(part, {to: t, way: part.way + way, pace: Math.max(part.pace, pace)}));
    }
    openMap = stillOpenMap;
  }

  // 2. Dancers pushed at the same time are one part
  const joinedList = [];
  for (const part of partList.filter(({from, to, way}) => way >= LEAST_WAY && to - from > SHORTEST).sort((one, two) => one.from - two.from)) {
    const last = joinedList.at(-1);
    if (!last || part.from > last.to) { joinedList.push({...part, dancers: 1}); continue; }
    Object.assign(last, {to: Math.max(last.to, part.to), way: Math.max(last.way, part.way), pace: Math.max(last.pace, part.pace), dancers: last.dancers + 1});
  }

  return joinedList;
}

const STEEPEST = 52;         // degrees the camera may look down on her: she is a flat picture, and at 52 only 62 % of her height is left
const SHORTEST_FLAT = 0.8;   // seconds

// `pictureList`: as above, each dancer with `steep`, the angle in degrees at which the camera looks down on her. Gives [{from, to, steep}]: the parts in which a dancer
// looks pressed flat, `steep` the largest angle in it
export function findFlatParts(pictureList) {
  const partList = [];
  let part = null;
  for (const {t, isCovered, dancers} of pictureList) {
    const steep = Math.max(0, ...(isCovered ? [] : dancers).filter((dancer) => areFeetSeen(dancer) && dancer.steep > STEEPEST).map((dancer) => dancer.steep));
    if (!steep) { part = null; continue; }
    if (!part) partList.push(part = {from: t, to: t, steep});
    Object.assign(part, {to: t, steep: Math.max(part.steep, steep)});
  }

  return partList.filter(({from, to}) => to - from >= SHORTEST_FLAT);
}

const REACH = 0.9;           // of her height between two dancers: nearer ones can touch each other with their arms
const MOST_IN_ORDER = 3;     // dancers in one picture: a ring of copies changes its order whenever the camera goes round it, and that is right

// `pictureList`: as above, with `eye` {x, z} where the camera stands, each dancer with its `id` and `drawn`, its number in the order of drawing: who is drawn later lies in front. Gives [{at, from}]: the moments
// in a scene at which the one in front of two dancers who can touch each other changes, so that an arm jumps from behind the other dancer to before them
export function findSwappedDancers(pictureList) {
  const faultList = [];
  let frontMap = new Map(), from = 0;
  for (const [number, {t, eye, isCovered, dancers}] of pictureList.entries()) {
    const before = pictureList[number - 1];
    if (!before || isCovered || Math.hypot(eye.x - before.eye.x, eye.z - before.eye.z) > CUT) { frontMap = new Map(); from = t; }
    const seenList = isCovered ? [] : dancers.filter(({size, whole}) => whole > 0.25 && size > SMALLEST), stillFrontMap = new Map();
    if (seenList.length <= MOST_IN_ORDER) for (const one of seenList) for (const two of seenList) {
      if (!(one.id < two.id) || measureWay(one, two) > REACH * one.tall) continue;
      const pair = `${one.id} ${two.id}`, front = one.drawn > two.drawn ? one.id : two.id;
      if (frontMap.has(pair) && frontMap.get(pair) !== front) faultList.push({at: t, from});
      stillFrontMap.set(pair, front);
    }
    frontMap = stillFrontMap;
  }

  return faultList;
}

const SEEN_TURN = 0.15;     // seconds of a clip: less of the way back nobody sees

// `pictureList`: as above, each dancer with `second`, the second of its clip that is seen, when its dance may play only once in a scene. A scene ends where the camera
// jumps to another place or a filmed close view covers the picture. Gives [{at, from, dancers}]: the dances that end and start again in the same scene, `at` the
// moment one starts again or turns round and runs backwards, `from` the moment its scene began. Only once to its end is right
export function findRepeatedDances(pictureList) {
  const faultList = [];
  let openMap = new Map();
  for (const [number, {t, eye, isCovered, dancers}] of pictureList.entries()) {
    const before = pictureList[number - 1], isNewScene = !before || isCovered || Math.hypot(eye.x - before.eye.x, eye.z - before.eye.z) > CUT;
    const leftList = isNewScene ? [] : [...openMap.keys()], stillOpenMap = new Map();
    for (const now of isCovered ? [] : dancers) {
      if (now.second === undefined || now.whole < 0.25) continue;
      const last = leftList.filter(({clip}) => clip === now.clip).sort((one, two) => measureWay(one, now) - measureWay(two, now))[0];
      if (!last) { stillOpenMap.set(now, {from: t, furthest: now.second, isNamed: false}); continue; }
      leftList.splice(leftList.indexOf(last), 1);
      const run = openMap.get(last);
      run.furthest = Math.max(run.furthest, now.second);
      if (run.furthest - now.second > SEEN_TURN && !run.isNamed) { run.isNamed = true; faultList.push({at: t, from: run.from, dancers: 1}); }
      stillOpenMap.set(now, run);
    }
    openMap = stillOpenMap;
  }

  // several dancers who start again in the same scene are one fault
  const joinedList = [];
  for (const fault of faultList) {
    const last = joinedList.at(-1);
    if (last && Math.abs(last.from - fault.from) < 1) last.dancers += 1;
    else joinedList.push(fault);
  }

  return joinedList;
}

const SEEN_AGAIN = 0.6;      // seconds of a clip: copies of one dancer may start a little later than she does

// `pictureList`: as for `findRepeatedDances`, each dancer with the `name` of its clip. Gives [{name, at, first}]: the dances a later scene shows a second time, `at` the moment it does and `first` the moment the
// dance was seen first, each dance once. A dance that goes on after a close view, or whose later part comes in another scene, is right: nobody has seen that part
export function findDancesSeenTwice(pictureList) {
  const faultList = [], shownMap = new Map();
  for (const [number, {t, eye, isCovered, dancers}] of pictureList.entries()) {
    const before = pictureList[number - 1], isNewPicture = before && Math.hypot(eye.x - before.eye.x, eye.z - before.eye.z) > CUT;
    for (const {clip, name = clip, second, whole} of isCovered ? [] : dancers) {
      if (second === undefined || whole < 0.25) continue;
      const shown = shownMap.get(name) ?? {first: t, furthest: second, seenBefore: -Infinity, number, isNamed: false};
      shownMap.set(name, shown);
      if (shown.number < number && (isNewPicture || shown.number < number - 1)) shown.seenBefore = shown.furthest;
      if (second < shown.seenBefore - SEEN_AGAIN && !shown.isNamed) { shown.isNamed = true; faultList.push({name, at: t, first: shown.first}); }
      Object.assign(shown, {furthest: Math.max(shown.furthest, second), number});
    }
  }

  return faultList;
}

const BODY = 0.10;           // of her height: half as wide as she looks from the front, without her arms
const PLANT = 0.06;          // of the height of a plant's frame: half as wide as the middle of a plant
const LONGEST_BEHIND = 3;    // seconds: the camera may pass a plant behind her, but none stays there
const CUT = 1.5;             // units the camera moves from one picture to the next: more is a change of picture
const ROOM = 1.2;            // a new place leaves a little more air between them than the least

// `pictureList`: as above, with `eye` {x, z} where the camera stands, `isCovered` when a filmed close view hides the world, and
// `plants` [{clip, x, z, high}], the living plants that have grown. Gives [{clip, from, to, shot, freeX}]: the parts in which a plant stands behind a dancer,
// `shot` {from, to} from one change of picture to the next, and `freeX`, the `x` nearest to its own at which it is free of her through that whole shot, or null
export function findHiddenPlants(pictureList) {
  // `room`: how much wider than she and the plant are the gap must be
  const isBehind = (plant, {x, z, tall}, eye, room = 1) => {
    const near = Math.hypot(x - eye.x, z - eye.z), far = Math.hypot(plant.x - eye.x, plant.z - eye.z);
    const turn = Math.atan2(plant.x - eye.x, plant.z - eye.z) - Math.atan2(x - eye.x, z - eye.z), apart = Math.abs(Math.atan2(Math.sin(turn), Math.cos(turn)));
    return far > near && apart < room * (BODY * tall / near + PLANT * plant.high / far);
  };
  const listSeen = ({isCovered, dancers}) => isCovered ? [] : dancers.filter(({feet, size, whole}) => whole > 0.25 && Math.abs(feet[0]) < 1 && feet[2] < 1 && size > SMALLEST);
  const findShot = (at) => {
    const isCut = (number) => Math.hypot(pictureList[number].eye.x - pictureList[number - 1].eye.x, pictureList[number].eye.z - pictureList[number - 1].eye.z) > CUT;
    let first = at, last = at;
    while (first > 0 && !isCut(first)) first -= 1;
    while (last < pictureList.length - 1 && !isCut(last + 1)) last += 1;
    return pictureList.slice(first, last + 1);
  };
  const findFreePlace = (plant, shotList) => {
    const outward = plant.x < 0 ? -0.5 : 0.5;                       // of two places as near as each other the one further from the middle comes first
    for (let step = 1; step <= 40; step += 1) for (const x of [plant.x + outward * step, plant.x - outward * step]) {
      if (!shotList.some((picture) => listSeen(picture).some((dancer) => isBehind({...plant, x}, dancer, picture.eye, ROOM)))) return x;
    }
    return null;
  };

  const partList = [], openMap = new Map();
  for (const picture of pictureList) {
    const {t, eye, plants} = picture, seenList = listSeen(picture);
    const behindSet = new Set(plants.filter((plant) => seenList.some((dancer) => isBehind(plant, dancer, eye))).map(({clip}) => clip));
    for (const clip of openMap.keys()) if (!behindSet.has(clip)) openMap.delete(clip);
    for (const clip of behindSet) {
      if (!openMap.has(clip)) { const part = {clip, from: t, to: t}; openMap.set(clip, part); partList.push(part); }
      openMap.get(clip).to = t;
    }
  }

  return partList.filter(({from, to}) => to - from >= LONGEST_BEHIND).map((part) => {
    const at = pictureList.findIndex(({t}) => t >= (part.from + part.to) / 2), shotList = findShot(at), plant = pictureList[at].plants.find(({clip}) => clip === part.clip);
    return {...part, shot: {from: shotList[0].t, to: shotList.at(-1).t}, freeX: findFreePlace(plant, shotList)};
  });
}
