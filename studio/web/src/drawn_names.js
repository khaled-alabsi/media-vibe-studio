// The names a tool's drawing gives its own pieces (a drawn animal's "curled-tail"), offered as the choices of the box that names one of them
// (`choices_drawn: "part_order"` on the box: the key of the drawn scene's data that lists them). The scene's preview brings them.
import {isRecord} from "./schema_rules.js";

const splitWords = (name) => String(name).trim().toLowerCase().split(/[-_\s]+/).filter(Boolean);

// Give me the piece that words typed before name, as the program matches them: the piece of that very name, else the one piece whose name holds every
// word ("tail" for "curled-tail"), else undefined.
export function findDrawnName(words, nameList) {
  const wanted = splitWords(words);
  const same = nameList.find((name) => splitWords(name).join() === wanted.join());
  const holdingList = nameList.filter((name) => wanted.length > 0 && wanted.every((word) => splitWords(name).includes(word)));
  return same ?? (holdingList.length === 1 ? holdingList[0] : undefined);
}

const sayName = (name) => {
  const words = splitWords(name).join(" ");
  return words.charAt(0).toUpperCase() + words.slice(1);
};

// Give me the box with the pieces as its choices. A piece already named in other words ("tail") is offered under those, so the box shows it; a name with no
// piece stays a choice too, listed in `without_piece`, since the person has to see it to change it.
function offerNames(box, heldList, nameList) {
  const heldByName = new Map(heldList.map((held) => [findDrawnName(held, nameList), held]).filter(([name]) => name !== undefined));
  const lostList = [...new Set(heldList.filter((held) => held !== "" && findDrawnName(held, nameList) === undefined))];
  const choiceList = nameList.map((name) => [heldByName.get(name) ?? splitWords(name).join(" "), sayName(name)]);
  const {minLength, maxLength, ...others} = box;
  return {...others, enum: [...choiceList.map(([value]) => value), ...lostList], without_piece: lostList,
          enum_titles: Object.fromEntries([...choiceList, ...lostList.map((lost) => [lost, `“${lost}” (no such piece)`])])};
}

// Give me the tool with the names its drawing gives (`drawn`: the data of the drawn scene) as choices; the very same tool where it draws no names of its own
// or they are not known yet.
export function offerDrawnNames(entry, data, drawn) {
  const listDict = entry?.dataSchema?.properties || {};
  const offered = Object.entries(listDict).flatMap(([listKey, list]) => Object.entries(list.items?.properties || {})
    .filter(([, box]) => isRecord(box) && Array.isArray(drawn?.[box.choices_drawn]) && drawn[box.choices_drawn].length > 0)
    .map(([key, box]) => {
      const heldList = (Array.isArray(data?.[listKey]) ? data[listKey] : []).map((item) => String(item?.[key] ?? ""));
      return [listKey, {...list, items: {...list.items, properties: {...list.items.properties, [key]: offerNames(box, heldList, drawn[box.choices_drawn])}}}];
    }));
  return offered.length === 0 ? entry : {...entry, dataSchema: {...entry.dataSchema, properties: {...listDict, ...Object.fromEntries(offered)}}};
}
