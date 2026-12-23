// A list whose things follow one another, as the commits of a git history follow their parents. The contract says it on the list:
// `follows: {"box": "parents", "else_last_of": "branch"}`: `box` holds the ids a thing follows, and a thing with
// no such box follows the last one before it with the same `else_last_of`. A line is drawn from each followed thing to its follower, so a thing never
// stands before one it follows, and none loses its line when another one is moved, removed or added.

const readRule = (schema, listKey) => schema?.properties?.[listKey]?.follows;

// Give me what each thing of the list follows, as a Map from its id to the ids.
export function listFollowedIds(rule, itemList) {
  const lastDict = new Map();
  return new Map(itemList.map((item) => {
    const last = lastDict.get(item[rule.else_last_of]);
    lastDict.set(item[rule.else_last_of], item.id);
    return [item.id, Array.isArray(item[rule.box]) ? item[rule.box] : last === undefined ? [] : [last]];
  }));
}

// Give me the first thing that would stand before one it follows in `newList`, as {place, followedPlace} of the old list, or null.
export function findOrderBreak(schema, listKey, oldList, newList) {
  const rule = readRule(schema, listKey);
  if (!rule) {
    return null;
  }
  const placeOf = (list, id) => list.findIndex((item) => item.id === id);
  for (const [id, followedList] of listFollowedIds(rule, oldList)) {
    const followedId = followedList.find((followed) => placeOf(newList, followed) > placeOf(newList, id));
    if (followedId !== undefined) {
      return {place: placeOf(oldList, id), followedPlace: placeOf(oldList, followedId)};
    }
  }
  return null;
}

// Does the thing follow `goalId`, directly or through others? `seenList` ends the walk where two things were made to follow each other.
function isBehind(followedMap, id, goalId, seenList = []) {
  return !seenList.includes(id) && (followedMap.get(id) || []).some((followed) => followed === goalId || isBehind(followedMap, followed, goalId, [...seenList, id]));
}

// Give me the content after a change with every line of such a list kept: the followers of a removed thing follow what it followed, a thing moved or put on
// another branch keeps its own unless the new branch has one before it, and a new thing that would follow none follows the one it stands behind. A line the
// person changed stays as they made it.
export function keepFollowed(schema, before, data) {
  const listKeyList = Object.keys(schema?.properties || {}).filter((key) => readRule(schema, key) && Array.isArray(before?.[key]) && Array.isArray(data?.[key]) && before[key] !== data[key]);
  return listKeyList.reduce((kept, listKey) => {
    const rule = readRule(schema, listKey);
    const most = schema.properties[listKey].items.properties[rule.box].maxItems;
    const [oldList, newList] = [before[listKey], data[listKey]];
    const [oldDict, newSet] = [new Map(oldList.map((item) => [item.id, item])), new Set(newList.map((item) => item.id))];
    if (oldList.length === newList.length && newList.some((item) => !oldDict.has(item.id))) {      // a thing got another id: what names it follows elsewhere
      return kept;
    }
    const [oldMap, newMap] = [oldList, newList].map((list) => listFollowedIds(rule, list));
    const isGrown = newList.some((item) => !oldDict.has(item.id));
    const findHeirs = (id, seenList) => (newSet.has(id) ? [id] : seenList.includes(id) ? [] : (oldMap.get(id) || []).flatMap((followed) => findHeirs(followed, [...seenList, id])));
    const followedAfter = (id) => {
      const heirList = [...new Set(oldMap.get(id).flatMap((followed) => findHeirs(followed, [])))];
      // one that another followed thing leads to already needs no line of its own
      return heirList.filter((heir) => oldMap.get(id).includes(heir) || !heirList.some((other) => other !== heir && isBehind(oldMap, other, heir))).slice(0, most);
    };
    const items = newList.map((item, place) => {
      const old = oldDict.get(item.id);
      const own = item[rule.box];
      if (old === undefined) {
        return place > 0 && !Array.isArray(own) && newMap.get(item.id).length === 0 ? {...item, [rule.box]: [newList[place - 1].id]} : item;
      }
      if (JSON.stringify(own) !== JSON.stringify(old[rule.box])) {
        return item;
      }
      const [wanted, found] = [followedAfter(item.id), newMap.get(item.id)];
      const isMeant = !Array.isArray(own) && found.length > 0 && (isGrown || item[rule.else_last_of] !== old[rule.else_last_of]);
      return wanted.length === 0 || isMeant || JSON.stringify(wanted) === JSON.stringify(found) ? item : {...item, [rule.box]: wanted};
    });
    return {...kept, [listKey]: items};
  }, data);
}

// Give me the place and the box of a thing's list of followed ones, from its path ("commits.3.parents"), or null for any other list.
function readFollowPath(schema, path) {
  const [, listKey, place, box] = /^(\w+)\.(\d+)\.(\w+)$/.exec(path || "") || [];
  const rule = readRule(schema, listKey);
  return rule?.box === box && box !== undefined ? {listKey, place: Number(place), rule} : null;
}

// Give me the ids the thing whose followed ones stand at the path may not follow: itself and every later one. undefined for any other list.
export function listUnfollowable(schema, data, path) {
  const found = readFollowPath(schema, path);
  return found ? data[found.listKey].slice(found.place).map((item) => String(item.id)) : undefined;
}

// Give me what the box of a thing's followed ones shows: every line the picture draws, the one it draws without a choice included. undefined for any other list.
export function listShownFollowed(schema, data, path) {
  const found = readFollowPath(schema, path);
  const item = found && data[found.listKey]?.[found.place];
  return item ? listFollowedIds(found.rule, data[found.listKey]).get(item.id) : undefined;
}
