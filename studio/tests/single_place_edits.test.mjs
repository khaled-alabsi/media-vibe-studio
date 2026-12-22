// A retro talk and a chapter card in the Studio: what goes and comes with a removed line, a first badge and an emptied text of its own place.
// Run: node --test studio/tests/single_place_edits.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {removeFieldItem} from "../web/src/field_pick.js";
import {listImpossible} from "../web/src/impossible_values.js";
import {changeSceneContent, joinSentences, sayLostActions} from "../web/src/project_model.js";
import {listThingActions, toggleThingAction} from "../web/src/thing_actions.js";

const TEMPLATE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATE_DIR, `${name}.contract.json`), "utf8"));
  return {name, dataSchema: contract.data_schema, ids: contract.ids, actions: contract.actions, example: contract.example};
}

function makeScene(entry, wordList = []) {
  const {data, events} = structuredClone(entry.example);
  const count = Math.max(...events.map((event) => event.animation));
  return {id: "scene-1", template: entry.name, data, animations: Array.from({length: count}, (_, at) => ({words: wordList[at] ?? "",
    events: events.filter((event) => event.animation === at + 1).map(({animation, ...event}) => event)}))};
}

const talkEntry = readEntry("retro_dialogue");
const cardEntry = readEntry("chapter");
const listActions = (scene) => scene.animations.map((animation) => animation.events.map((event) => `${event.action} ${(event.targets || []).join()}`).join("; "));
const say = (entry, before, after) => sayLostActions({scenes: [before]}, {scenes: [after]}, [entry]);
const withoutKey = (data, gone) => Object.fromEntries(Object.entries(data).filter(([key]) => key !== gone));

test("the lines of a retro talk are said in the list's order defect", () => {
  // Defect: a new order of the lines changed nothing in the video. Fix: the actions that say them follow the list.
  const talk = makeScene(talkEntry);
  const moved = changeSceneContent(talkEntry, talk, {...talk.data, lines: [...talk.data.lines].reverse()});
  assert.deepEqual(listActions(moved), ["enter mia,sam", "say a", "say q"]);
});

test("the voice of a retro talk says the line that is typed defect", () => {
  // Defect: the line had to be typed a second time for the voice. Fix: an animation with no words of its own takes its line's.
  const talk = makeScene(talkEntry);
  const typed = changeSceneContent(talkEntry, talk, {...talk.data, lines: talk.data.lines.map((line, at) => (at === 0 ? {...line, text: "Who ate it?"} : line))});
  assert.deepEqual(typed.animations.map(({words}) => words), ["", "Who ate it?", ""]);
});

test("two people of a retro talk who change sides keep their colours defect", () => {
  // Defect: "Swap sides" gave each person the other one's colour. Fix: the colour their place gave them is written into their own box.
  const talk = makeScene(talkEntry);
  const swapped = changeSceneContent(talkEntry, talk, {...talk.data, characters: [...talk.data.characters].reverse()});
  assert.deepEqual(swapped.data.characters.map(({id, shirt}) => [id, shirt]), [["sam", "primary"], ["mia", "secondary"]]);
});

test("the first badge brings the action that shows the badges defect", () => {
  // Defect: an added badge never appeared, since no action named it. Fix: the first one comes in with the people, the next ones join it.
  const talk = makeScene(talkEntry);
  const first = changeSceneContent(talkEntry, talk, {...talk.data, badges: [{id: "b1", title: "Bakery"}]});
  assert.deepEqual(listActions(first), ["enter mia,sam; badge b1", "say q", "say a"]);
  const second = changeSceneContent(talkEntry, first, {...first.data, badges: [...first.data.badges, {id: "b2", title: "Mill"}]});
  assert.deepEqual(listActions(second), ["enter mia,sam; badge b1,b2", "say q", "say a"]);
});

test("an animation that only showed a removed thing goes with it defect", () => {
  // Defect: a deleted line left a silent animation of two seconds in which nothing happened. Fix: it goes too, and the note says so.
  const talk = makeScene(talkEntry);
  const shorter = changeSceneContent(talkEntry, talk, {...talk.data, lines: talk.data.lines.slice(1)});
  assert.deepEqual(listActions(shorter), ["enter mia,sam", "say a"]);
  assert.equal(say(talkEntry, talk, shorter), "Animation 2 went too, since it showed nothing else");
  const spoken = makeScene(talkEntry, ["", "Mia asks him.", ""]);
  assert.equal(changeSceneContent(talkEntry, spoken, {...spoken.data, lines: spoken.data.lines.slice(1)}).animations.length, 3, "words of the person's own keep it");
  const timed = {...talk, animations: talk.animations.map((animation, at) => (at === 1 ? {...animation, seconds: 4} : animation))};
  assert.equal(changeSceneContent(talkEntry, timed, {...timed.data, lines: timed.data.lines.slice(1)}).animations.length, 3, "a length of its own keeps it");
  const alone = {...talk, animations: [talk.animations[1]]};
  assert.equal(changeSceneContent(talkEntry, alone, {...alone.data, lines: alone.data.lines.slice(1)}).animations.length, 1, "a scene keeps one animation");
  assert.equal(say(talkEntry, talk, {...talk, animations: talk.animations.slice(1)}), "", "an animation deleted by its own button is said there");
});

test("a note about a removed question ends with one mark defect", () => {
  // Defect: the note read "Removed Why is the site slow on Mondays?. Animation 2 went too".
  assert.equal(joinSentences(["Removed Why?", "", "Animation 2 went too"]), "Removed Why? Animation 2 went too.");
  assert.equal(joinSentences(["Scene added"]), "Scene added.");
});

test("words typed again under a chapter's title come in where they did defect", () => {
  // Defect: with the line under the title emptied, its action was gone for good, and the line typed anew never got an animation again.
  const card = makeScene(cardEntry);
  const emptied = changeSceneContent(cardEntry, card, withoutKey(card.data, "subtitle"));
  assert.deepEqual(listActions(emptied), ["show card", ""], "while it is typed anew the animation stays");
  assert.deepEqual(listActions(changeSceneContent(cardEntry, emptied, {...emptied.data, subtitle: "f"})), ["show card", "show subtitle"]);
  const oneOnly = {...emptied, animations: [emptied.animations[0]]};
  assert.deepEqual(listActions(changeSceneContent(cardEntry, oneOnly, {...emptied.data, subtitle: "f"})), ["show card"], "with no free animation it comes with the card");
});

test("the bar of a chapter's line switches it on and off, and takes it away defect", () => {
  // Defect: the bar over the line under the title held "Done" only, and Delete did nothing.
  const card = makeScene(cardEntry);
  assert.deepEqual(listThingActions(cardEntry, card, 1, "subtitle").map(({action, isOn}) => [action, isOn]), [["show", true]]);
  assert.deepEqual(listThingActions(cardEntry, card, 0, "subtitle").map(({action, isOn}) => [action, isOn]), [["show", false]]);
  assert.deepEqual(listActions(toggleThingAction(cardEntry, card, 1, "subtitle", "show")), ["show card", ""]);
  assert.deepEqual(removeFieldItem(card.data, "subtitle", cardEntry.dataSchema), withoutKey(card.data, "subtitle"));
  assert.equal(removeFieldItem(card.data, "title", cardEntry.dataSchema), null, "a card keeps its title");
  const removed = changeSceneContent(cardEntry, card, withoutKey(card.data, "subtitle"), {isRemoval: true});
  assert.deepEqual(listActions(removed), ["show card"], "taken away with one press, its animation goes along");
  assert.equal(say(cardEntry, card, removed), "Animation 2 went too, since it showed nothing else");
});

test("a chapter with an empty title says so at its box defect", () => {
  // Defect: a card with no title was accepted without a word.
  assert.deepEqual(listImpossible("chapter", {label: "Part 2", title: " "}), {title: "The card has no title yet"});
  assert.deepEqual(listImpossible("chapter", cardEntry.example.data), {});
});
