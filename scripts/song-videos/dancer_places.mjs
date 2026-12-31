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
