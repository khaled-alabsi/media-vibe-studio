// What a thing picked on the picture does in one animation: the actions of the tool that can name it, each with whether it names it
// there, and the scene after one is switched on or off. The bar over the picture offers them; the form's buttons do the same.

import {readFieldValue} from "./field_pick.js";
import {sayAction} from "./menu_words.js";
import {buildNewAction, collectTargetChoices, completeEvent, describeTargetRule, findTargetNumberRule, listActionTargetIds, listFixedTargets,
        listOfferedActions, listTargetSlots} from "./project_model.js";
import {followSaidWords, moveCompanions} from "./talk_rules.js";
import {dropStars} from "./word_sizes.js";

const MARK = "\u0001";                                            // stands round a word of the picked thing, so an id made from it is known again
const LIST_ITEM_PATH = /^(?!animations\.)(.+)\.(\d+)$/;            // an item of a list of the content, never a step of an animation

// Give me a copy of the content in which every word of the thing at `field` is replaced by its own mark, and the way back from a mark.
function markThing(data, field) {
  const marked = structuredClone(data);
  const partList = field.split(".");
  const key = partList.pop();
  const holder = readFieldValue(marked, partList.join("."));
  const thing = holder?.[key];
  if (typeof thing === "string") {
    holder[key] = `${MARK}${MARK}`;
    return {marked, unmark: (id) => id.replaceAll(`${MARK}${MARK}`, thing)};
  }
  const wordDict = {};
  for (const [name, value] of Object.entries(thing || {})) {
    if (typeof value === "string") {
      wordDict[name] = value;
      thing[name] = `${MARK}${name}${MARK}`;
    }
  }
  return {marked, unmark: (id) => Object.entries(wordDict).reduce((words, [name, value]) => words.replaceAll(`${MARK}${name}${MARK}`, value), id)};
}

// Give me the targets that name the thing at `field`, as {id, idKind}: the ids the content's id paths make of it ("cook", "start->check").
function listThingIds(entry, data, field) {
  const {marked, unmark} = markThing(data, field);
  const ownList = collectTargetChoices(entry, marked).filter((choice) => choice.id.includes(MARK));
  // an arrow that starts at a picked box is a thing of its own: only an id made of the picked thing's words alone is its name
  return ownList.filter((choice) => isWholeName(entry, choice, field)).map((choice) => ({id: unmark(choice.id), idKind: choice.idKind}));
}

// Does the id path of this kind of id read the list the thing at `field` stands in? ("nodes[].id" for "nodes.2", "root..id" for "root.children.1")
function isWholeName(entry, choice, field) {
  const idPath = String(entry.ids?.[choice.idKind] || "").split(":")[0];
  const deepStart = idPath.includes("..") ? idPath.slice(0, idPath.indexOf("..")) : null;
  if (deepStart !== null) {
    return field === deepStart || field.startsWith(`${deepStart}.`);
  }
  if (!/\.\d+$/.test(field)) {                                       // a thing that stands alone ("model.id" for "model")
    return idPath.startsWith(`${field}.`);
  }
  const listPath = field.replace(/\.\d+$/, "").replace(/\.\d+\./g, "[].");
  return idPath === `${listPath}[]` || idPath.startsWith(`${listPath}[].`);
}

// Give me the targets by which the action can name the thing at `field`: its number in the list the action counts, its place's fixed name, or its ids.
function findThingTarget(entry, scene, actionName, field, thingIdList, priorEvents) {
  const {data} = scene;
  const offeredList = listActionTargetIds(entry, actionName, data, priorEvents);
  const numberRule = findTargetNumberRule(entry, actionName, data);
  const item = LIST_ITEM_PATH.exec(field);
  if (numberRule) {
    const number = item && numberRule.list === item[1] ? numberRule.from + Number(item[2]) : undefined;
    return offeredList.find((id) => id === number);
  }
  if (listFixedTargets(entry, actionName).includes(field)) {
    return offeredList.find((id) => id === field);
  }
  // an action with no `target_ids` says the kinds it takes in its words ("block ids or the model's id": never a part's)
  const {target_ids: kinds, targets: words} = entry.actions[actionName];
  const isSaid = (idKind) => Object.keys(entry.ids || {}).length === 1 || new RegExp(`\\b${idKind.replace(/_/g, " ")}`).test(String(words));
  const nameList = thingIdList.filter(({idKind}) => (kinds === undefined ? isSaid(idKind) : [kinds].flat().includes(idKind))).map(({id}) => id);
  return nameList.length === 1 ? offeredList.find((id) => String(id) === nameList[0]) : undefined;      // two names for one thing (a request and its answer): the form asks which
}

// Can one thing alone be the target of this action? Not of one that takes typed values, two different things ("a card, then a column"),
// at least two, or the steps of a way.
function takesOneThing(entry, actionName, data) {
  const action = entry.actions[actionName];
  const {need, isAnything} = describeTargetRule(entry, actionName, data);
  const isTyped = need === "values" && findTargetNumberRule(entry, actionName, data) === null;
  const isUnnamed = isAnything && listFixedTargets(entry, actionName).length === 0;      // "anything" with names of its own (a chapter's line) takes those
  return need !== "none" && !isTyped && !isUnnamed &&listTargetSlots(entry, actionName, data).length === 0
    && !/\bthen\b/.test(String(action.targets || "")) && !(action.min_targets > 1) && action.path_through === undefined;
}

// Give me the events played before the ones of the animation at `place`.
const listEarlierEvents = (scene, place) => scene.animations.slice(0, place).flatMap((animation) => animation.events || []);

// Does the event name the target? An action that may be left without one then means all of them.
function isNamed(entry, data, event, target) {
  const targetList = event.targets || [];
  return targetList.length === 0 ? describeTargetRule(entry, event.action, data).need === "optional" : targetList.some((id) => String(id) === String(target));
}

// Give me what the thing at `field` can do in the animation at `place`, in the order of the tool's menu, as {action, label, target, isOn}.
export function listThingActions(entry, scene, place, field) {
  const events = scene.animations[place]?.events;
  if (/^animations\./.test(field) || readFieldValue(scene.data, field) === undefined || scene.animations[place] === undefined) {
    return [];
  }
  const thingIdList = listThingIds(entry, scene.data, field);
  const priorEvents = [...listEarlierEvents(scene, place), ...(events || [])];
  // an action on something the thing may lack (`needs_box: "src"`: play a side's recording) is offered while the thing holds it
  const holdsNeededBox = (action) => entry.actions[action].needs_box === undefined || readFieldValue(scene.data, `${field}.${entry.actions[action].needs_box}`) !== undefined;
  return listOfferedActions(entry, scene.data).filter((action) => takesOneThing(entry, action, scene.data) && holdsNeededBox(action)).flatMap((action) => {
    const target = findThingTarget(entry, scene, action, field, thingIdList, priorEvents);
    const label = action === "show" ? "Show it" : sayAction(entry.name, action, entry.actions[action]);      // the menu's own words say several ("Show boxes and arrows")
    return target === undefined ? [] : [{action, label, target,
                                         isOn: (events || []).some((event) => event.action === action && isNamed(entry, scene.data, event, target))}];
  });
}

// Give me the other animations the picked thing can be moved to from the one at `place`, as {action, placeList}: the one action that names it there,
// and every animation where that action does not name it yet. null when none or several name it there, since then it is not clear what moves.
export function listOtherAnimations(entry, scene, place, field) {
  const onList = listThingActions(entry, scene, place, field)
    .filter(({action, target}) => (scene.animations[place].events || []).some((event) => event.action === action && (event.targets || []).some((id) => String(id) === String(target))));
  if (onList.length !== 1) {
    return null;
  }
  const [{action, target}] = onList;
  const isThere = (animation) => (animation.events || []).some((event) => event.action === action && (event.targets || []).some((id) => String(id) === String(target)));
  const placeList = scene.animations.flatMap((animation, at) => (at === place || isThere(animation) ? [] : [at]));
  return placeList.length > 0 ? {action, placeList} : null;
}

// Give me where the thing at `field` comes in, as {action, place, placeList}: the first animation with an action that names it (or all things of its
// kind), and the animations it can be moved to from there. null for a thing no action names.
export function findComingIn(entry, scene, field) {
  for (const [place, animation] of scene.animations.entries()) {
    const found = (animation.events || []).length > 0 && listThingActions(entry, scene, place, field).find((each) => each.isOn);
    if (found) {
      const other = listOtherAnimations(entry, scene, place, field);
      return {action: found.action, place, placeList: other?.action === found.action ? other.placeList : []};
    }
  }
  return null;
}

// Give me the animation in which a thing moved in its list from `field` to `newField` comes in now, or null when the move left its turn where it was.
export function findMovedTurn(entry, before, after, field, newField) {
  const place = findComingIn(entry, after, newField)?.place ?? null;
  return place === (findComingIn(entry, before, field)?.place ?? null) ? null : place;
}

// Give me the words of the bar's button for what a thing does: in the animation on the screen (`number`), or that it is there since an earlier one or
// comes in with a later one (`comesIn`, null when no action names it). A thing that stands on the picture from the start (`isThereFromStart`: a box on a
// shelf) comes in with no animation: it has its turn in one, or none yet.
export function sayMoment({number, comesIn, doesSomething, isThereFromStart}) {
  if (doesSomething) {
    return `In animation ${number}`;
  }
  if (isThereFromStart) {
    return comesIn ? `Its turn: animation ${comesIn}` : "No turn yet";
  }
  if (!comesIn || comesIn === number) {
    return `In animation ${number}`;
  }
  return comesIn < number ? `Here since animation ${comesIn}` : `Comes in animation ${comesIn}`;
}

// Do the things of the list the path belongs to stand on the picture without an action of their own: from the start (`there_from_start` on the
// list), or since the one `show` that brings everything in (a flow's boxes, the bars of a race)?
export function isThereFromStart(entry, field) {
  const listKey = LIST_ITEM_PATH.exec(field)?.[1];
  return entry.dataSchema?.properties?.[listKey]?.there_from_start === true || (listKey !== undefined && entry.actions?.show?.targets === "none");
}

// Give me the event of the animation at `to` whose one thing is given back in exchange when another is moved there; undefined when nothing is.
function findExchangedEvent(entry, scene, action, to) {
  const goal = (scene.animations[to].events || []).findLast((event) => event.action === action);
  return goal !== undefined && describeTargetRule(entry, action, scene.data).maxTargets === 1 ? goal : undefined;
}

// Give me the name of the thing that comes back from the animation at `to` when another is moved there by the action, "" when none does.
export function findExchangedName(entry, scene, action, to) {
  const id = findExchangedEvent(entry, scene, action, to)?.targets?.[0];
  const rule = findTargetNumberRule(entry, action, scene.data);
  const counted = id !== undefined && rule?.list ? scene.data[rule.list]?.[id - (rule.from ?? 0)] : undefined;      // a stop named by its number
  const countedName = typeof counted === "object" ? counted?.[entry.dataSchema.properties[rule.list].shown_text] : counted;
  const partTitle = entry.dataSchema?.properties?.[id]?.title;      // a part of the content named by its key ("photo") is said by its box
  return id === undefined ? "" : partTitle ? partTitle : countedName !== undefined ? dropStars(String(countedName)) : dropStars(collectTargetChoices(entry, scene.data).find((choice) => String(choice.id) === String(id))?.label ?? id);
}

// Give me the scene with the thing at `field` named by the action in the animation at `to` and no longer in the one at `from`. An action that holds
// one thing gives the one it holds there back in exchange; the voice's words go along with a bubble they read.
export function moveThingAction(entry, scene, field, action, from, to) {
  const target = listThingActions(entry, scene, from, field).find((each) => each.action === action)?.target;
  const isMoved = (event) => event.action === action && (event.targets || []).some((id) => String(id) === String(target));
  const source = (scene.animations[from]?.events || []).find(isMoved);
  if (target === undefined || !source || !scene.animations[to] || to === from) {
    return scene;
  }
  const goalList = scene.animations[to].events || [];
  const goalPlace = goalList.findLastIndex((event) => event.action === action);
  const goal = goalList[goalPlace];
  const {maxTargets} = describeTargetRule(entry, action, scene.data);
  const isExchange = findExchangedEvent(entry, scene, action, to) !== undefined;
  const keptTargets = isExchange ? goal.targets : source.targets.filter((id) => String(id) !== String(target));
  const leftList = scene.animations[from].events.flatMap((event) => (event !== source ? [event] : keptTargets.length > 0 ? [{...event, targets: keptTargets}] : []));
  const isJoined = goal !== undefined && !isExchange && (maxTargets === undefined || goal.targets.length < maxTargets);
  const takenList = isExchange || isJoined
    ? goalList.map((event, at) => (at === goalPlace ? {...event, targets: isExchange ? [target] : [...event.targets, target]} : event)) : [...goalList, {...source, targets: [target]}];
  const movedList = scene.animations.map((animation, at) => (at === from ? {...animation, events: leftList} : at === to ? {...animation, events: takenList} : animation));
  return followSaidWords(entry, scene, {...scene, animations: moveCompanions(entry, scene.animations, movedList)});
}

// Give me the note for `toggleThingAction`: the action came to the thing (`name`), left it, or went over to it from the one thing it held before.
export function sayToggled(entry, scene, place, field, action, name) {
  const {label, isOn} = listThingActions(entry, scene, place, field).find((each) => each.action === action);
  const heldName = isOn ? "" : findExchangedName(entry, scene, action, place);
  const where = isOn ? `taken out of animation ${place + 1}` : heldName ? `in animation ${place + 1}, in place of ${heldName}` : `added to animation ${place + 1}`;
  return `${name}: "${label}" ${where}`;
}

// Give me the scene with the action switched on for the thing at `field` in the animation at `place`, or off when it names it there. On: it
// joins the last action of that name, takes the place of the one thing an action holds, or gets an action of its own. Off: an action left
// with nothing goes, and one that stood for all keeps all the others.
export function toggleThingAction(entry, scene, place, field, action) {
  const found = listThingActions(entry, scene, place, field).find((each) => each.action === action);
  if (!found) {
    return scene;
  }
  const {data} = scene;
  const {target, isOn} = found;
  const events = scene.animations[place].events || [];
  const writeEvents = (next) => ({...scene, animations: scene.animations.map((animation, at) => (at === place ? {...animation, events: next} : animation))});
  if (isOn) {
    return writeEvents(events.flatMap((event) => {
      if (event.action !== action || !isNamed(entry, data, event, target)) {
        return [event];
      }
      const heldList = (event.targets || []).length > 0 ? event.targets : listActionTargetIds(entry, action, data, listEarlierEvents(scene, place));
      const keptList = heldList.filter((id) => String(id) !== String(target));
      return keptList.length > 0 ? [{...event, targets: keptList}] : [];
    }));
  }
  const {maxTargets} = describeTargetRule(entry, action, data);
  const lastPlace = events.findLastIndex((event) => event.action === action);
  const last = events[lastPlace];
  if (last && (maxTargets === undefined || last.targets.length < maxTargets || maxTargets === 1)) {
    const targets = maxTargets === 1 ? [target] : [...last.targets, target];
    return writeEvents(events.map((event, at) => (at === lastPlace ? {...event, targets} : event)));
  }
  const priorEvents = [...listEarlierEvents(scene, place), ...events];
  const made = {...buildNewAction(action, entry.actions[action].targets, [target], true), targets: [target]};
  return writeEvents([...events, completeEvent(entry, data, made, undefined, priorEvents)]);
}
