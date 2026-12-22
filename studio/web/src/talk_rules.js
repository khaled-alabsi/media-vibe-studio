// What follows a change in a talk: the bubbles are said in the order of their list, the voice says what a bubble reads, and a person keeps the
// look of the place it was drawn at. The contract names each: `said_by` on the list of lines, `speaks` on the action, `look_of_place` on the people.

const isRecord = (value) => typeof value === "object" && value !== null && !Array.isArray(value);
const listFields = (entry) => Object.entries(entry.dataSchema?.properties || {});
const byId = (list) => new Map((Array.isArray(list) ? list : []).map((item) => [item?.id, item]));

// Give me the scene with the actions that say a list's items (`said_by: "say"`) in the list's new order, when they followed its old one.
export function followSaidOrder(entry, oldScene, scene) {
  let animations = scene.animations;
  for (const [listKey, {said_by: action}] of listFields(entry)) {
    const [oldIds, newIds] = [oldScene.data, scene.data].map((data) => (Array.isArray(data?.[listKey]) ? data[listKey].map((item) => item.id) : []));
    if (!action || oldIds.length !== newIds.length || oldIds.join() === newIds.join() || oldIds.some((id) => !newIds.includes(id))) {
      continue;
    }
    const saidIds = [...new Set(animations.flatMap((animation) => (animation.events || []).filter((event) => event.action === action).flatMap((event) => event.targets || [])))];
    if (saidIds.some((id, at) => at > 0 && oldIds.indexOf(id) < oldIds.indexOf(saidIds[at - 1]))) {
      continue;                                                    // said in an order of the person's own
    }
    const inNewOrder = [...saidIds].sort((one, other) => newIds.indexOf(one) - newIds.indexOf(other));
    const takeTurn = (id) => inNewOrder[saidIds.indexOf(id)] ?? id;
    animations = animations.map((animation) => ({...animation, events: (animation.events || []).map((event) => (event.action === action ? {...event, targets: event.targets.map(takeTurn)} : event))}));
  }
  return animations === scene.animations ? scene : {...scene, animations};
}

// Give me the text of the thing the animation says (`speaks: {words: "text", silent_kind: "think"}`), and its id; an empty text when it says none.
function readSaid(entry, data, animation) {
  for (const event of animation?.events || []) {
    const speaks = entry.actions[event.action]?.speaks;
    const item = speaks && listFields(entry).map(([listKey]) => byId(data?.[listKey]).get(event.targets?.[0])).find(Boolean);
    if (item && (speaks.silent_kind === undefined || item.kind !== speaks.silent_kind)) {
      return {id: item.id, text: String(item[speaks.words] ?? "").trim()};
    }
  }
  return {id: undefined, text: ""};
}

// Give me the scene in which the voice says what each animation's bubble reads: while the animation has no words, or the ones its bubble had
// before the change. Words of the person's own stay, and a bubble nobody touched gives none.
export function followSaidWords(entry, oldScene, scene) {
  if (oldScene.animations.length !== scene.animations.length || !Object.values(entry.actions || {}).some((action) => action.speaks)) {
    return scene;                                                  // with another count, the same place is another animation
  }
  const oldSaidList = oldScene.animations.map((animation) => readSaid(entry, oldScene.data, animation));
  const oldWordsById = new Map(oldSaidList.map((said, at) => [said.id, (oldScene.animations[at].words || "").trim()]));
  const animations = scene.animations.map((animation, at) => {
    const [before, after] = [oldSaidList[at], readSaid(entry, scene.data, animation)];
    const words = (animation.words || "").trim();
    if ((before.id === after.id && before.text === after.text) || (words !== "" && words !== before.text)) {
      return animation;
    }
    // another bubble brings the words it had; one that had none stays unsaid until its text is typed
    const brought = before.id === after.id ? after.text : after.id !== undefined && oldWordsById.get(after.id) === after.text ? after.text : "";
    return brought === words ? animation : {...animation, words: brought};
  });
  return {...scene, animations};
}

// Give me the scene in which the one put in a speaker's place (`are_speakers`: the hosts' cast) says that one's animations, and the narrator those
// of a speaker who is gone.
export function followSpeakers(entry, oldScene, scene) {
  return listFields(entry).filter(([, field]) => field.are_speakers === true).reduce((followed, [listKey]) => {
    const [oldList, newList] = [oldScene.data?.[listKey] || [], scene.data?.[listKey] || []];
    const changedList = oldList.length === newList.length ? oldList.filter((name, at) => newList[at] !== name) : [];
    const goneSet = new Set(oldList.filter((name) => !newList.includes(name)));
    if (goneSet.size === 0) {
      return followed;
    }
    return {...followed, animations: followed.animations.map((animation) => {
      if (!goneSet.has(animation.speaker)) {
        return animation;
      }
      const {speaker, ...others} = animation;
      return changedList.length === 1 ? {...animation, speaker: newList[oldList.indexOf(speaker)]} : others;
    })};
  }, scene);
}

// Give me the content in which a person whose place in the list changed keeps what the place gave it (`look_of_place: {shirt: ["primary",
// "secondary"]}`: by turns), written into its own boxes, and a new one takes a look nobody has.
export function keepLookOfPlace(schema, before, data) {
  return Object.entries(schema?.properties || {}).reduce((kept, [listKey, {look_of_place: lookDict, type, properties}]) => {
    const [oldList, newList] = [before?.[listKey], kept?.[listKey]];
    if (type === "object" && properties && isRecord(newList)) {              // a list inside one thing (the branches of a map's main idea)
      const inner = keepLookOfPlace({properties}, oldList, newList);
      return inner === newList ? kept : {...kept, [listKey]: inner};
    }
    if (!isRecord(lookDict) || !Array.isArray(oldList) || !Array.isArray(newList) || oldList.map((item) => item.id).join() === newList.map((item) => item.id).join()) {
      return kept;
    }
    const oldPlaceOf = new Map(oldList.map((item, place) => [item.id, place]));
    if (oldList.length === newList.length && newList.some((item) => !oldPlaceOf.has(item.id))) {
      return kept;                                                 // a new id for the same person
    }
    const lookOf = (item, key, place) => item[key] ?? lookDict[key][place % lookDict[key].length];
    const looked = newList.map((item) => {
      const place = oldPlaceOf.get(item.id);
      return place === undefined ? item : {...item, ...Object.fromEntries(Object.keys(lookDict).map((key) => [key, lookOf(item, key, place)]))};
    });
    const isMoved = newList.some((item, place) => oldPlaceOf.has(item.id) && oldPlaceOf.get(item.id) !== place);
    const isTaken = oldList.some((item) => Object.keys(lookDict).some((key) => item[key] !== undefined));
    if (!isMoved && !isTaken) {
      return kept;                                                 // the places give the same looks as before
    }
    const withNew = looked.map((item) => (oldPlaceOf.has(item.id) ? item
      : {...item, ...Object.fromEntries(Object.keys(lookDict).filter((key) => item[key] === undefined).flatMap((key) => {
        const free = lookDict[key].find((look) => looked.every((other) => other[key] !== look));
        return free === undefined ? [] : [[key, free]];
      }))}));
    return {...kept, [listKey]: withNew};
  }, data);
}
