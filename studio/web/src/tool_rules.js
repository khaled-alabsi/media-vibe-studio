// A tool that shows a rule at work follows the rule by itself: a hash table puts each key where its rule sends it, a graph search walks the
// graph from its start. The page calls `followRules` after every change of a scene, since a rule reads the content and the actions.
import {followDive, followPins, sayDiveChange} from "./place_names.js";
import {followWrittenWords} from "./written_words.js";

const isSame = (one, other) => JSON.stringify(one) === JSON.stringify(other);

// ---- the hash table: the rule picks each key's bucket ----

const MOST_BUCKETS = 8;             // the contract's largest table

const foldLetters = (key) => [...String(key).normalize("NFD").toLowerCase()].filter((letter) => !/\p{M}/u.test(letter));
// a is 1, b is 2 ... z is 26, a digit is itself; a letter of another alphabet is its number in the computer's list of letters
const LETTER_BEFORE_A = 96;         // the letter codes put a at 97
const numberLetter = (letter) => (/[a-z]/.test(letter) ? letter.charCodeAt(0) - LETTER_BEFORE_A : /\d/.test(letter) ? Number(letter) : /\p{L}/u.test(letter) ? letter.codePointAt(0) : 0);

// placed_by -> the number a key gives, before it is divided by the number of buckets, and the words of the rule
const KEY_RULES = {
  letters: {measure: (key) => [...String(key)].length, words: "len(key)"},
  letter_sum: {measure: (key) => foldLetters(key).reduce((sum, letter) => sum + numberLetter(letter), 0), words: "sum of letters"},
  number: {measure: (key) => (/^\s*\d+\s*$/.test(String(key)) ? Number(key) : null), words: "key"},
};

// Give me the words of a rule for `count` buckets: those the person wrote with the new number in them, or the rule's own when it changed.
function writeRuleWords(words, rule, count, isRuleChanged) {
  if (words === undefined) {
    return undefined;
  }
  return isRuleChanged && rule ? `${rule.words} % ${count}` : words.replace(/(%\s*|mod\s+)\d+(\s*)$/i, `$1${count}$2`);
}

// Is one key's bucket now another than the rule gave it, with nothing else about it changed? Then a person moved it.
function isMovedByHand(rule, before, after) {
  const isMoved = (oldPlace, newPlace, count) => {
    const number = rule.measure(newPlace[0]);
    return String(oldPlace[0]) === String(newPlace[0]) && oldPlace[1] !== newPlace[1] && number !== null && oldPlace[1] === number % count;
  };
  const listPlaces = (scene) => [...(scene.data.entries || []), ...scene.animations.flatMap((animation) => (animation.events || []))
    .filter((event) => event.action === "put" && event.targets?.length === 2).map((event) => event.targets)];
  const [oldList, newList] = [listPlaces(before), listPlaces(after)];
  return before.data.placed_by === after.data.placed_by && before.data.buckets === after.data.buckets && oldList.length === newList.length
    && newList.some((place, at) => isMoved(oldList[at], place, after.data.buckets));
}

// Give me the scene whose steps on a key of the table (it is looked up, it is taken out) follow that key: with a new name when it alone was
// renamed, gone when it was taken away, whether it is there from the start or an action puts it in.
function followKeys(before, scene) {
  const [oldKeys, newKeys] = [before, scene].map((one) => [...(one.data?.entries || []).map((entry) => String(entry[0])),
    ...one.animations.flatMap((animation) => (animation.events || []).filter((event) => event.action === "put").map((event) => String(event.targets?.[0])))]);
  const [lostList, foundList] = [oldKeys.filter((key) => !newKeys.includes(key)), newKeys.filter((key) => !oldKeys.includes(key))];
  const isRenamed = oldKeys.length === newKeys.length && lostList.length === 1 && foundList.length === 1;
  if (!isRenamed && newKeys.length >= oldKeys.length) {
    return scene;
  }
  const isOnLost = (event) => ["get", "remove"].includes(event.action) && event.targets?.length === 1 && lostList.includes(String(event.targets[0]));
  return {...scene, animations: scene.animations.map((animation) => ({...animation, events: (animation.events || []).flatMap((event) => (
    !isOnLost(event) ? [event] : isRenamed ? [{...event, targets: foundList}] : []))}))};
}

function placeKeys(before, changed) {
  const scene = followKeys(before, changed);
  let data = scene.data;
  if (!Number.isInteger(data.buckets) || data.buckets < 1) {
    return scene;
  }
  if (KEY_RULES[data.placed_by] && Array.isArray(before.data?.entries) && isMovedByHand(KEY_RULES[data.placed_by], before, scene)) {
    // the picture no longer writes a rule the moved key does not follow
    const {hash_rule: oldWords, resize: grownTable, ...others} = data;
    data = {...others, placed_by: "hand", ...(grownTable ? {resize: Object.fromEntries(Object.entries(grownTable).filter(([key]) => key !== "hash_rule"))} : {})};
  }
  const rule = KEY_RULES[data.placed_by];
  // a bucket set by hand moves only when the table gets another number of buckets; one typed past the table's end stays, and its box is red
  const isTableChanged = before.data?.buckets !== data.buckets || before.data?.resize?.buckets !== data.resize?.buckets;
  const place = (key, bucket, count) => {
    const number = rule ? rule.measure(key) : null;
    return number !== null ? number % count : isTableChanged && Number.isInteger(bucket) ? bucket % count : bucket;
  };
  // 1. the keys there from the start, and the ones the actions put in, look up and take out
  const entries = data.entries?.map((entry) => [entry[0], place(entry[0], entry[1], data.buckets)]);
  const held = new Map((entries || []).map((entry) => [String(entry[0]), entry]));
  const grown = data.resize && Number.isInteger(data.resize.buckets)
    ? {...data.resize, buckets: Math.max(data.resize.buckets, Math.min(MOST_BUCKETS, data.buckets + 1))} : data.resize;
  let count = data.buckets;
  let keysAtGrowth = null;
  const animations = scene.animations.map((animation) => ({...animation, events: (animation.events || []).map((event) => {
    const [key, bucket] = event.targets || [];
    if (event.action === "resize" && grown) {
      keysAtGrowth = keysAtGrowth ?? [...held.values()];
      count = grown.buckets;
    } else if (event.action === "put" && event.targets?.length === 2) {
      held.set(String(key), [key, place(key, bucket, count)]);
      return {...event, targets: [key, place(key, bucket, count)]};
    } else if (event.action === "remove") {
      held.delete(String(key));
    } else if (event.action === "get" && event.targets?.length === 2) {
      return {...event, targets: [key, place(key, bucket, count)]};
    }
    return event;
  })}));
  // 2. the grown table: the keys held when it grows
  const oldPlaces = new Map((data.resize?.entries || []).map((entry) => [String(entry[0]), entry[1]]));
  const resize = grown?.entries ? {...grown, entries: (keysAtGrowth ?? [...held.values()]).map(([key, bucket]) => [key, place(key, oldPlaces.get(String(key)) ?? bucket, grown.buckets)])} : grown;
  // 3. the words of the rule
  const isRuleChanged = before.data?.placed_by !== undefined && before.data.placed_by !== data.placed_by;
  const ruleWords = writeRuleWords(data.hash_rule, rule, data.buckets, isRuleChanged);
  const grownWords = writeRuleWords(resize?.hash_rule, rule, resize?.buckets, isRuleChanged);
  return {...scene, animations, data: {...data, ...(entries ? {entries} : {}), ...(ruleWords === undefined ? {} : {hash_rule: ruleWords}),
          ...(resize ? {resize: {...resize, ...(grownWords === undefined ? {} : {hash_rule: grownWords})}} : {})}};
}

// ---- the graph search: one animation for each step ----

const WALK_ACTIONS = ["visit", "explore", "frontier"];
const ARRIVAL_SHARE = 0.4;          // the dot has travelled its line by then (the page gives it 0.4 of the animation), and the node lights up

// Give me the search's steps, each the actions of one animation: a queue takes the node that waited longest, a stack the newest one.
function listSearchSteps(data) {
  const wayList = data.edges.flatMap((edge) => [{from: edge.from, to: edge.to, id: `${edge.from}->${edge.to}`},
                                                ...(data.directed === false ? [{from: edge.to, to: edge.from, id: null}] : [])]);
  const visited = new Set();
  const stepList = [];
  let waiting = [{node: data.start, by: null}];
  while (waiting.length > 0) {
    const [next, ...rest] = waiting;
    visited.add(next.node);
    const found = wayList.filter((way) => way.from === next.node && !visited.has(way.to)).map((way) => ({node: way.to, by: way.id}));
    const isIn = (list, entry) => list.some((other) => other.node === entry.node);
    const newOnes = found.filter((entry, at) => found.findIndex((other) => other.node === entry.node) === at);
    waiting = data.frontier === "stack" ? [...newOnes, ...rest.filter((entry) => !isIn(newOnes, entry))] : [...rest, ...newOnes.filter((entry) => !isIn(rest, entry))];
    const arrival = next.by ? {at: ARRIVAL_SHARE} : {};
    stepList.push([...(next.by ? [{action: "explore", targets: [next.by]}] : []),
                   {action: "visit", targets: [next.node], ...arrival}, {action: "frontier", targets: waiting.map((entry) => entry.node), ...arrival}]);
  }
  return stepList;
}

// Give me the ids of the nodes a search from the data's start visits.
const listReached = (data) => listSearchSteps(data).map((step) => step.find((event) => event.action === "visit").targets[0]);

// Give me the node from which a search reaches the most others, the first of the list when several reach as many.
function findWidestStart(data) {
  const countList = data.nodes.map((node) => listReached({...data, start: node.id}).length);
  return data.nodes[countList.indexOf(Math.max(...countList))].id;
}

// Give me the nodes the search does not reach, by the words the picture shows them with, in quotes.
function listUnreached(data) {
  if (data?.start === undefined || !Array.isArray(data.nodes) || !Array.isArray(data.edges) || !data.nodes.some((node) => node.id === data.start)) {
    return [];
  }
  const reachedSet = new Set(listReached(data));
  return data.nodes.filter((node) => !reachedSet.has(node.id)).map((node) => `“${node.label || node.id}”`);
}

// Give me what a change of a search's graph did that the person did not ask for, for the note: another start in place of a removed one, and the nodes the
// search now leaves out; "" when nothing did.
function sayWalkChange(before, scene) {
  const unreachedList = listUnreached(scene.data).filter((name) => !listUnreached(before.data).includes(name));
  const names = unreachedList.length < 2 ? unreachedList.join("") : `${unreachedList.slice(0, -1).join(", ")} and ${unreachedList.at(-1)}`;
  const isStartGone = before.data?.start !== undefined && !scene.data?.nodes?.some((node) => node.id === before.data.start);
  if (isStartGone && scene.data?.start !== undefined) {
    const start = scene.data.nodes.find((node) => node.id === scene.data.start);
    return `The search starts at “${start?.label || scene.data.start}” now${names && `. It does not reach ${names}`}`;
  }
  return names === "" ? "" : before.data?.start === scene.data?.start ? `The search does not reach ${names} now` : `It does not reach ${names}`;
}

const readWalk = (events) => (events || []).filter((event) => WALK_ACTIONS.includes(event.action)).map((event) => [event.action, ...(event.targets || [])]);

function walkGraph(before, scene) {
  const {data} = scene;
  if (data.start === undefined || !Array.isArray(data.nodes) || data.nodes.length === 0 || !Array.isArray(data.edges)) {
    return scene;
  }
  const start = data.nodes.some((node) => node.id === data.start) ? data.start : findWidestStart(data);
  const walked = {...data, start};
  const readGraph = (content) => [content.start, content.frontier ?? "queue", content.directed ?? true, content.nodes?.map((node) => node.id), content.edges?.map((edge) => [edge.from, edge.to])];
  const isAskedAnew = before.data?.start !== data.start || (before.data?.frontier ?? "queue") !== (data.frontier ?? "queue");
  if (isSame(readGraph(before.data || {}), readGraph(walked))) {
    return scene;
  }
  // a person who changed the steps keeps them while the graph changes, until they ask for another start or another kind of search
  if (!isAskedAnew && start === data.start) {
    const hasOwnSteps = !isSame(listSearchSteps(before.data).map(readWalk), before.animations.map((animation) => readWalk(animation.events)).filter((step) => step.length > 0));
    if (hasOwnSteps) {
      return scene;
    }
  }
  const stepList = [[], ...listSearchSteps(walked)];
  const animations = Array.from({length: Math.max(stepList.length, scene.animations.length)}, (_, place) => {
    const animation = scene.animations[place] ?? {words: "", mood: "calm", events: []};
    const step = stepList[place] ?? [];
    const others = (animation.events || []).filter((event) => !WALK_ACTIONS.includes(event.action));
    const opening = place === 0 && !scene.animations.some((one) => (one.events || []).some((event) => event.action === "show")) ? [{action: "show"}] : [];
    return {...animation, events: isSame(readWalk(animation.events), readWalk(step)) ? animation.events || [] : [...opening, ...others.filter((event) => event.action === "show"), ...step, ...others.filter((event) => event.action !== "show")]};
  });
  const isKept = (animation, place) => place < stepList.length || animation.events.length > 0 || String(animation.words || "").trim() !== "";
  return {...scene, data: walked, animations: animations.filter(isKept)};
}

// ---- the linked list: a step names a node, and its place is worked out again when the nodes change places ----

// Give me the new place of every value of a list, by its old place: -1 for one that went. Null when the lists are too different to tell.
function matchPlaces(oldList, newList) {
  const isPrefix = (count) => isSame(oldList.slice(0, count), newList.slice(0, count));
  let same = 0;
  while (same < Math.min(oldList.length, newList.length) && isPrefix(same + 1)) {
    same += 1;
  }
  const gap = newList.length - oldList.length;
  if (gap > 0) {
    return isSame(oldList.slice(same), newList.slice(same + gap)) ? oldList.map((_, place) => (place < same ? place : place + gap)) : null;
  }
  if (gap < 0) {
    return isSame(oldList.slice(same - gap), newList.slice(same)) ? oldList.map((_, place) => (place < same ? place : place < same - gap ? -1 : place + gap)) : null;
  }
  const byText = (value) => JSON.stringify(value);
  if (!isSame(oldList.map(byText).sort(), newList.map(byText).sort())) {
    return oldList.map((_, place) => place);           // values typed over: the nodes stand where they stood
  }
  const freeList = newList.map((value, place) => ({text: byText(value), place}));
  return oldList.map((value) => freeList.splice(freeList.findIndex((free) => free.text === byText(value)), 1)[0].place);
}

function followNodes(before, scene) {
  const [oldValues, newValues] = [before.data?.values, scene.data.values];
  if (!Array.isArray(oldValues) || !Array.isArray(newValues) || isSame(oldValues, newValues)) {
    return scene;
  }
  const newPlaces = matchPlaces(oldValues, newValues);
  if (!newPlaces) {
    return scene;
  }
  // both lists are played side by side, each node with a name of its own: the steps are read from the old one and written for the new one
  const oldNodes = oldValues.map((_, place) => `node ${place}`);
  const newNodes = newValues.map((_, place) => `node ${newPlaces.includes(place) ? newPlaces.indexOf(place) : `new ${place}`}`);
  const findPlace = (place) => newNodes.indexOf(oldNodes[place]);
  let insertCount = 0;
  const follow = (event) => {
    const targets = event.targets || [];
    if (event.action === "insert") {
      const found = targets[0] >= oldNodes.length ? newNodes.length : findPlace(targets[0]);
      const later = oldNodes.slice(targets[0]).map((node) => newNodes.indexOf(node)).find((place) => place >= 0);
      const place = found >= 0 ? found : later ?? newNodes.length;
      insertCount += 1;
      oldNodes.splice(targets[0], 0, `inserted ${insertCount}`);
      newNodes.splice(place, 0, `inserted ${insertCount}`);
      return {...event, targets: [place, ...targets.slice(1)]};
    }
    if (event.action === "remove") {
      const place = findPlace(targets[0]);
      oldNodes.splice(targets[0], 1);
      if (place < 0) {
        return null;
      }
      newNodes.splice(place, 1);
      return {...event, targets: [place]};
    }
    if (event.action === "point" && typeof targets[1] === "number") {
      const place = findPlace(targets[1]);
      return place < 0 ? {...event, targets: [targets[0], newNodes.length > 0 ? Math.min(targets[1], newNodes.length - 1) : null]} : {...event, targets: [targets[0], place]};
    }
    if (["highlight", "done"].includes(event.action) && targets.length > 0) {
      const placeList = targets.map(findPlace).filter((place) => place >= 0);
      return placeList.length > 0 ? {...event, targets: placeList} : null;
    }
    return event;
  };
  return {...scene, animations: scene.animations.map((animation) => ({...animation, events: (animation.events || []).map(follow).filter((event) => event !== null)}))};
}

// ---- the laptop: a speed is a new number on the screen that has one ----

const hasNumberScreen = (scene) => (scene.data?.screens || []).some((screen) => screen.number && (screen.kind ?? "text") === "text");

// Give me the scene in which a spill and a dial's position change no speed any more, once the last screen with a number went.
function followNumberScreen(before, scene) {
  if (!hasNumberScreen(before) || hasNumberScreen(scene)) {
    return scene;
  }
  const dropSpeed = (list) => list.map(({speed: _speed, ...rest}) => rest);
  const {spills, dials} = scene.data;
  return {...scene, data: {...scene.data, ...(Array.isArray(spills) ? {spills: dropSpeed(spills)} : {}),
          ...(Array.isArray(dials) ? {dials: dials.map((dial) => ({...dial, positions: dropSpeed(dial.positions || [])}))} : {})}};
}

// ---- the lobby wall: the viewer answers with a frame's number ----

// Give me the scene whose frames, numbered 1, 2, 3 in their order before the change, are so after a frame was moved, added or taken out. A wall
// with a number a person typed, or with none, keeps what it has.
function numberFrames(before, scene) {
  const [oldList, newList] = [before.data?.frames, scene.data.frames];
  if (!Array.isArray(oldList) || !Array.isArray(newList) || isSame(oldList.map(({id}) => id), newList.map(({id}) => id)) || oldList.some(({number}, at) => number !== at + 1)) {
    return scene;
  }
  return {...scene, data: {...scene.data, frames: newList.map((frame, at) => ({...frame, number: at + 1}))}};
}

export const PLACE_TOOLS = ["globe", "map", "place_dive"];      // the tools whose names find a place on earth

const RULES = {hash_table: placeKeys, graph_walk: walkGraph, linked_list: followNodes, globe: followPins, map: followPins, place_dive: followDive,
               laptop_xray: followNumberScreen, lobby_wall: numberFrames};

// Give me the words for a hash table whose rule went when a person moved a key against it, or "".
function sayKeysByHand(before, scene) {
  return KEY_RULES[before.data?.placed_by] && scene.data?.placed_by === "hand" && before.data.buckets === scene.data.buckets && before.data.hash_rule !== undefined && scene.data.hash_rule === undefined
    ? "You now pick each key's bucket yourself, so the rule is no longer written" : "";
}

const CHANGE_SAYERS = {graph_walk: sayWalkChange, place_dive: sayDiveChange, hash_table: sayKeysByHand};

// Give me the words for what the tool's rule changed by itself between the two versions of a scene, or "".
export function sayRuleChange(before, scene) {
  return before && before.template === scene?.template ? CHANGE_SAYERS[scene.template]?.(before, scene) ?? "" : "";
}

// Give me the scene in which new words of a thing that goes on in later animations (a packet's, `same_words` on the action's box) stand there too:
// each later action that said the old words says the new ones, up to the first that is about another thing.
function followSameWords(entry, before, scene) {
  const slotsOf = (event) => entry.actions?.[event?.action]?.target_slots || [];
  const hasWords = (event) => slotsOf(event)[0]?.same_words === true;
  const isSameShape = scene.animations?.length === before.animations?.length
    && scene.animations.every((animation, at) => (animation.events || []).map(({action}) => action).join() === (before.animations[at].events || []).map(({action}) => action).join());
  if (!isSameShape || !Object.keys(entry?.actions || {}).some((action) => hasWords({action}))) {
    return scene;
  }
  let change = null;                        // {from, to}: the words changed in an earlier action
  const animations = scene.animations.map((animation, at) => ({...animation, events: (animation.events || []).map((event, place) => {
    if (!hasWords(event)) {
      return event;
    }
    const [oldWords, words] = [before.animations[at].events[place].targets?.[0], event.targets?.[0]];
    if (words !== oldWords) {
      change = {from: oldWords, to: words};
      return event;
    }
    if (change === null || words !== change.from || change.to === undefined) {
      change = null;
      return event;
    }
    return {...event, targets: [change.to, ...event.targets.slice(1)]};
  })}));
  return {...scene, animations: scene.animations.map((animation, at) => (animation.events === undefined ? animation : animations[at]))};
}

// Give me the scene in which a thing just said to be a face has the action a face takes (`on_face: {"underline": "circle"}`: the brush rings a face, it
// draws no line across the neck).
function followFaceTick(entry, before, scene) {
  const listFaces = (data, listKey, key) => (Array.isArray(data?.[listKey]) ? data[listKey].filter((item) => item[key] === true).map((item) => item.id) : []);
  return Object.entries(entry.dataSchema?.properties || {}).reduce((followed, [listKey, field]) => {
    const [key, box] = Object.entries(field.items?.properties || {}).find(([, one]) => one.on_face !== undefined) ?? [];
    const oldFaceList = key ? listFaces(before.data, listKey, key) : [];
    const newFaceList = key ? listFaces(followed.data, listKey, key).filter((id) => !oldFaceList.includes(id) && (before.data?.[listKey] || []).some((item) => item.id === id)) : [];
    const exchange = (event) => (box.on_face[event.action] && event.targets?.length === 1 && newFaceList.includes(event.targets[0]) ? {...event, action: box.on_face[event.action]} : event);
    return newFaceList.length === 0 || Object.keys(box.on_face).length === 0 ? followed
      : {...followed, animations: followed.animations.map((animation) => ({...animation, events: (animation.events || []).map(exchange)}))};
  }, scene);
}

// Give me the changed scene with what its tool's rule decides worked out again; `before` is the scene before the change.
export function followRules(entry, before, scene) {
  if (!entry || !scene.data || !before || before.template !== scene.template) {
    return scene;
  }
  const rule = RULES[entry.name] ?? ((_, changed) => changed);
  const followed = followWrittenWords(entry, before, followFaceTick(entry, before, rule(before, followSameWords(entry, before, scene))));
  return isSame(followed, scene) ? scene : followed;
}
