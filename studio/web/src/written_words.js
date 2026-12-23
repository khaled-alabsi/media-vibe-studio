// Words of a thing that an action writes on the picture. The contract names their box on the action (`writes: "note"`: the brush's hand-written word, the
// card beside a part of a photo). Words without the action show nowhere, and the action without words has nothing to write, so each brings the other.
import {writeFieldValue} from "./field_pick.js";

const NEW_WORDS = "New";             // what a thing without words gets, to type over

const hasWords = (value) => typeof value === "string" && value.trim() !== "";
const listWriters = (entry) => Object.entries(entry?.actions || {}).filter(([, action]) => typeof action.writes === "string").map(([name, action]) => ({name, key: action.writes}));

// Give me every thing an action can write the words of, as {id, path, words}: the items of each list that has the box `key`.
function listWritten(entry, data, key) {
  return Object.entries(entry.dataSchema?.properties || {}).filter(([, field]) => field.items?.properties?.[key])
    .flatMap(([listKey]) => (data?.[listKey] || []).map((item, at) => ({id: item.id, path: `${listKey}.${at}.${key}`, words: item[key]})));
}

const isNaming = (event, name, id) => (name === undefined || event.action === name) && (event.targets || []).includes(id);
const countWriting = (scene, name, id) => scene.animations.flatMap((animation) => animation.events || []).filter((event) => isNaming(event, name, id)).length;

// Give me the changed scene in which words typed for a thing have the action that writes them, in the animation that is about the thing (the last one
// when none is), and an action switched on for a thing without words has "New" to write.
export function followWrittenWords(entry, before, scene) {
  return listWriters(entry).reduce((followed, {name, key}) => {
    const oldWordsById = new Map(listWritten(entry, before.data, key).map(({id, words}) => [id, words]));
    return listWritten(entry, followed.data, key).reduce((kept, {id, path, words}) => {
      const writingCount = countWriting(kept, name, id);
      if (hasWords(words) && writingCount === 0 && oldWordsById.has(id) && oldWordsById.get(id) !== words) {
        const ownPlace = kept.animations.findIndex((animation) => (animation.events || []).some((event) => isNaming(event, undefined, id)));
        const place = ownPlace < 0 ? kept.animations.length - 1 : ownPlace;
        return {...kept, animations: kept.animations.map((animation, at) => (at === place ? {...animation, events: [...(animation.events || []), {action: name, targets: [id]}]} : animation))};
      }
      if (!hasWords(words) && writingCount > countWriting(before, name, id)) {
        return {...kept, data: writeFieldValue(kept.data, path, NEW_WORDS)};
      }
      return kept;
    }, followed);
  }, scene);
}

// Give me the scene, after its words were taken away from a thing with the bin, without the actions that wrote them.
export function dropWritingActions(entry, before, scene) {
  return listWriters(entry).reduce((dropped, {name, key}) => {
    const wordsById = new Map(listWritten(entry, dropped.data, key).map(({id, words}) => [id, words]));
    const goneList = listWritten(entry, before.data, key).filter(({id, words}) => hasWords(words) && wordsById.has(id) && !hasWords(wordsById.get(id))).map(({id}) => id);
    const isWriting = (event) => goneList.some((id) => isNaming(event, name, id));
    return goneList.length === 0 ? dropped
      : {...dropped, animations: dropped.animations.map((animation) => ({...animation, events: (animation.events || []).filter((event) => !isWriting(event))}))};
  }, scene);
}

// Give me the box of the words the action writes for the thing at `field` ("spots.1.note"), or undefined for an action that writes none.
export function findWrittenPath(entry, action, field) {
  const key = entry?.actions?.[action]?.writes;
  return key === undefined ? undefined : `${field}.${key}`;
}
