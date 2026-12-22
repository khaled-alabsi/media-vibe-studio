// Which card of a list's form belongs to which item, over every change of the list: a card keeps what it holds of its own (a number half
// typed, a part that is folded open), so it must follow its item when another one is added, removed or moved before it.

const readId = (item) => (item !== null && typeof item === "object" && item.id !== undefined && item.id !== "" ? String(item.id) : undefined);

// Give me the keys of the cards for `itemList`, as {itemList, keyList, nextKey}, from the ones of the list before the change (`before`, null at
// first). An item keeps the key of the same item before: the same object, else the same id, else, in a list as long as before, the same
// place. A new item gets a key no card had.
export function followItemKeys(before, itemList) {
  if (before !== null && before.itemList === itemList) {
    return before;
  }
  const oldList = before?.itemList ?? [];
  const freeSet = new Set(oldList.keys());
  const keyList = itemList.map(() => undefined);
  let nextKey = before?.nextKey ?? 0;
  const take = (place, oldPlace) => {
    keyList[place] = before.keyList[oldPlace];
    freeSet.delete(oldPlace);
  };
  const isSameObject = (item, old) => item !== null && typeof item === "object" && item === old;
  const isSameId = (item, old) => readId(item) !== undefined && readId(item) === readId(old);
  for (const isSame of [isSameObject, isSameId]) {
    itemList.forEach((item, place) => {
      const found = keyList[place] === undefined ? [...freeSet].find((oldPlace) => isSame(item, oldList[oldPlace])) : undefined;
      if (found !== undefined) {
        take(place, found);
      }
    });
  }
  itemList.forEach((_, place) => {
    if (keyList[place] === undefined && itemList.length === oldList.length && freeSet.has(place)) {      // the item was changed: a word of its id was typed
      take(place, place);
    }
  });
  return {itemList, nextKey: nextKey + keyList.filter((key) => key === undefined).length,
          keyList: keyList.map((key) => (key === undefined ? nextKey++ : key))};
}
