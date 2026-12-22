// What every look needs when a scene's content goes over to it: its list filled from the items carried, its actions placed on the
// animations, and texts that fit the look's boxes.

// Give me the record without the boxes that hold nothing; an empty `src` stays, it is a picture still to choose.
export const withoutEmpty = (record) => Object.fromEntries(Object.entries(record).filter(([key, value]) => value !== undefined && (value !== "" || key === "src")));

// Give me the items' own ids where every one has another, made of the letters every tool takes; else new ones.
export function nameItems(items) {
  const isUsable = (id) => /^[a-z0-9_-]{1,24}$/.test(String(id ?? ""));
  const isOwn = items.every((item) => isUsable(item.id)) && new Set(items.map((item) => String(item.id))).size === items.length;
  return items.map((item, at) => (isOwn ? String(item.id) : `item-${at + 1}`));
}

// Give me the new look's list: one entry for each item it has room for, with `makeFields(item, at)` beside its id, and `makeSpare(at)` for
// each place the look needs and no item fills. `limits` is the list's part of the look's schema.
export function writeItems(limits, items, makeFields, makeSpare = null) {
  const keptList = items.slice(0, limits?.maxItems ?? items.length);
  const idList = nameItems(keptList);
  const list = keptList.map((item, at) => withoutEmpty({id: idList[at], ...makeFields(item, at)}));
  while (makeSpare && list.length < (limits?.minItems ?? 0)) {
    list.push({id: `new-${list.length + 1}`, ...makeSpare(list.length)});
  }
  return list;
}

// Give me each item with `at`, the animation (from 0) whose actions first name it, so the new look shows it at the same words. When one
// animation brings all of them at once, no item has a moment of its own.
export function markMoments(items, animationList) {
  const momentList = items.map((item) => animationList.findIndex((animation) => (animation.events || []).some((event) => (event.targets || []).includes(item.id))));
  const isAllAtOnce = items.length > 1 && new Set(momentList).size === 1;
  return items.map((item, at) => (momentList[at] < 0 || isAllAtOnce ? item : {...item, at: momentList[at]}));
}

// Give me the actions by animation: each entry of `list` gets `makeEvents(entry, at)` at the moment of its item, never before the entry
// ahead of it, or in the animation after that entry when its item has no moment. The first `opening` ([[event]]) animations come before; `isAfterOpening`
// keeps the entries out of them.
export function placeOneByOne(list, items, makeEvents, {opening = [], isAfterOpening = false} = {}) {
  const eventsByAnimation = opening.map((events) => [...events]);
  const first = isAfterOpening ? opening.length : 0;
  let last = first - 1;
  list.forEach((entry, at) => {
    const moment = items[at]?.at;
    last = at === 0 && !isAfterOpening ? 0 : moment === undefined ? last + 1 : Math.max(moment, last, first);
    while (eventsByAnimation.length <= last) {
      eventsByAnimation.push([]);
    }
    eventsByAnimation[last].push(...makeEvents(entry, at));
  });
  return eventsByAnimation;
}

const NAMING_KEYS = new Set(["id", "src", "photo", "from", "to", "by", "who", "block", "part", "country"]);      // boxes that name a thing or a file: never shortened

// Give me the text shortened to whole words that fit the box, or to its first letters when its first word alone is too long.
function shortenText(text, maxLength) {
  const cut = text.slice(0, maxLength + 1);
  const end = cut.lastIndexOf(" ");
  return (end > 0 ? cut.slice(0, end) : text.slice(0, maxLength)).trim();
}

// Give me {value, shortCount}: the content with every text that is longer than its box shortened, and how many there were.
export function fitTexts(value, schema, key = "") {
  if (typeof value === "string") {
    const isTooLong = schema?.maxLength !== undefined && value.length > schema.maxLength && !NAMING_KEYS.has(key);
    return isTooLong ? {value: shortenText(value, schema.maxLength), shortCount: 1} : {value, shortCount: 0};
  }
  if (value === null || typeof value !== "object") {
    return {value, shortCount: 0};
  }
  let shortCount = 0;
  const fitChild = (child, childSchema, childKey) => {
    const fitted = fitTexts(child, childSchema, childKey);
    shortCount += fitted.shortCount;
    return fitted.value;
  };
  const fitted = Array.isArray(value) ? value.map((child) => fitChild(child, schema?.items, key))
    : Object.fromEntries(Object.entries(value).map(([childKey, child]) => [childKey, fitChild(child, schema?.properties?.[childKey], childKey)]));
  return {value: fitted, shortCount};
}
