// The arrows of a list whose items they join (`joined_by`: a flowchart's boxes), after a box went out of them or came into the middle of one:
// which arrows the content then holds, and which of them the actions name in place of the old ones.
import {makeLink} from "./links.js";
import {isRecord} from "./schema_rules.js";

const makeLinkId = (link) => `${link.from}->${link.to}`;

// Give me the two lists of every pair "boxes joined by arrows" of the content, before and now, as [{listKey, linkKey, field, oldItems, items, oldLinks, links}].
function listJoinedLists(schema, before, data) {
  const readList = (content, key) => (Array.isArray(content?.[key]) ? content[key] : []);
  return Object.entries(schema?.properties || {}).filter(([, field]) => typeof field.joined_by === "string").map(([listKey, {joined_by: linkKey}]) => ({
    listKey, linkKey, field: schema.properties[linkKey] || {}, oldItems: readList(before, listKey), items: readList(data, listKey), oldLinks: readList(before, linkKey), links: readList(data, linkKey)}));
}

// Give me the id of the one item that is in `longer` and not in `shorter`, or undefined when that is not the only difference.
function findOneMore(longer, shorter) {
  const idSet = new Set(shorter.map((item) => item.id));
  const moreList = longer.filter((item) => !idSet.has(item.id));
  return longer.length === shorter.length + 1 && moreList.length === 1 ? moreList[0].id : undefined;
}

// Give me the arrows with each one into the removed box led on to every box an arrow out of it reached: the arrow in keeps its word and its colour, the
// words of the arrows out (the answers of a decision that is gone) go. `replacedDict` ({old arrow's id: [new ids]}) says what stands for an arrow out.
function joinRound(oldLinks, goneId, maxItems = Infinity) {
  const outList = oldLinks.filter((link) => link.from === goneId && link.to !== goneId);
  const inList = oldLinks.filter((link) => link.to === goneId && link.from !== goneId);
  const isKept = (link) => link.from !== goneId && link.to !== goneId;
  const heldSet = new Set(oldLinks.filter(isKept).map(makeLinkId));
  let room = maxItems - heldSet.size;
  const replacedDict = Object.fromEntries([...inList, ...outList].map((link) => [makeLinkId(link), []]));
  const links = oldLinks.flatMap((link) => {
    if (isKept(link)) {
      return [link];
    }
    return !inList.includes(link) ? [] : outList.flatMap((out) => {
      const made = {...link, to: out.to};
      if (made.from === made.to || heldSet.has(makeLinkId(made)) || room <= 0) {
        return [];
      }
      heldSet.add(makeLinkId(made));
      room -= 1;
      replacedDict[makeLinkId(out)].push(makeLinkId(made));
      return [made];
    });
  });
  return {links, replacedDict};
}

// Give me the arrow a new box was put into, as {[its id]: [the first half, the box, the second half]}, or {} when the new box stands in no old arrow.
function findSplitLink({oldLinks, links}, newId) {
  const idSet = new Set(links.map(makeLinkId));
  const split = oldLinks.find((link) => !idSet.has(makeLinkId(link)) && idSet.has(`${link.from}->${newId}`) && idSet.has(`${newId}->${link.to}`));
  return split ? {[makeLinkId(split)]: [`${split.from}->${newId}`, newId, `${newId}->${split.to}`]} : {};
}

// Give me {data, replacedDict} after a change of the content: the arrows round a removed box joined up (`rejoins`), and what the actions name in
// place of an arrow that is no more ({"check->yes": ["start->yes"]}, or an arrow's two halves with the box between them).
export function followJoinedLinks(schema, before, data) {
  return listJoinedLists(schema, before, data).reduce((followed, lists) => {
    const goneId = lists.field.rejoins === true ? findOneMore(lists.oldItems, lists.items) : undefined;
    if (goneId !== undefined) {
      const {links, replacedDict} = joinRound(lists.oldLinks, goneId, lists.field.maxItems);
      return {data: {...followed.data, [lists.linkKey]: links}, replacedDict: {...followed.replacedDict, ...replacedDict}};
    }
    const newId = findOneMore(lists.items, lists.oldItems);
    return newId === undefined ? followed : {...followed, replacedDict: {...followed.replacedDict, ...findSplitLink(lists, newId)}};
  }, {data, replacedDict: {}});
}

// Give me the scene's animations with every action naming what stands in place of the arrows that are no more. `takesBoxes(action)`: may the action name
// a box too; `mostOf(action)`: how many things it takes at most. An action left with nothing goes.
export function replaceLinkTargets(animations, replacedDict, {takesBoxes, mostOf}) {
  if (Object.keys(replacedDict).length === 0) {
    return animations;
  }
  return animations.map((animation) => ({...animation, events: (animation.events || []).flatMap((event) => {
    if (!(event.targets || []).some((target) => replacedDict[target] !== undefined)) {
      return [event];
    }
    const targets = event.targets.flatMap((target) => (replacedDict[target] ?? [target]).filter((id) => id === target || String(id).includes("->") || takesBoxes(event.action)));
    const kept = [...new Set(targets)].slice(0, mostOf(event.action));
    return kept.length > 0 ? [{...event, targets: kept}] : [];
  })}));
}

// Give me what the arrows round a removed box lead to now, for the note ("“Order” now leads to “Ship” and “Remind”"), or [] when none was joined anew.
export function sayRejoined(schema, before, data) {
  return listJoinedLists(schema, before, data).flatMap(({listKey, field, oldItems, items, oldLinks, links}) => {
    if (field.rejoins !== true || findOneMore(oldItems, items) === undefined) {
      return [];
    }
    const oldSet = new Set(oldLinks.map(makeLinkId));
    const madeList = links.filter((link) => !oldSet.has(makeLinkId(link)));
    const shownKey = schema.properties[listKey].shown_text;
    const nameOf = (id) => `“${items.find((item) => item.id === id)?.[shownKey] || id}”`;
    return [...new Set(madeList.map((link) => link.from))].map((from) => {
      const nameList = madeList.filter((link) => link.from === from).map((link) => nameOf(link.to));
      return `${nameOf(from)} now leads to ${nameList.length > 1 ? `${nameList.slice(0, -1).join(", ")} and ${nameList.at(-1)}` : nameList[0]}`;
    });
  });
}

// Give me the content with a new box in the middle of the arrow at `place` of the list `linkKey`, as {data, place: the box's}: the first half keeps the
// arrow's word and look. `makeItem(besideIndex)` gives the new box, made beside the one the arrow comes from; `linkSchema` the rules of one arrow.
export function splitLink({data, linkKey, listKey, place, makeItem, linkSchema}) {
  const link = data[linkKey][place];
  const fromPlace = data[listKey].findIndex((item) => isRecord(item) && item.id === link.from);
  const besideIndex = fromPlace < 0 ? data[listKey].length - 1 : fromPlace;
  const item = makeItem(besideIndex);
  const insert = (list, at, ...added) => [...list.slice(0, at), ...added, ...list.slice(at)];
  return {place: besideIndex + 1, data: {...data, [listKey]: insert(data[listKey], besideIndex + 1, item),
                                         [linkKey]: [...data[linkKey].slice(0, place), {...link, to: item.id}, makeLink(data[linkKey], {id: item.id}, link.to, linkSchema),
                                                     ...data[linkKey].slice(place + 1)]}};
}
