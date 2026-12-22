// A talk in the Studio: its bubbles are said in the list's order, spoken as they read, moved to another animation, and each person keeps their look.
// Run: node --test studio/tests/talk_rules.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {changeSceneContent, sayLostActions} from "../web/src/project_model.js";
import {listOtherAnimations, moveThingAction} from "../web/src/thing_actions.js";

const TEMPLATE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../renderer_web/templates");

function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATE_DIR, `${name}.contract.json`), "utf8"));
  return {name, dataSchema: contract.data_schema, ids: contract.ids, actions: contract.actions, example: contract.example};
}

const entry = readEntry("dialogue");
const say = (id) => [{action: "say", targets: [id]}];
const makeTalk = (wordList = ["", "", ""]) => ({id: "scene-1", template: "dialogue", data: structuredClone(entry.example.data),
  animations: [[{action: "enter", targets: ["mia", "sam"]}], say("q"), say("a")].map((events, at) => ({words: wordList[at], events}))});
const saidOf = (scene) => scene.animations.map((animation) => animation.events.filter((event) => event.action === "say").flatMap((event) => event.targets).join());
const wordsOf = (scene) => scene.animations.map((animation) => animation.words);

test("a bubble moved earlier in the list is said earlier defect", () => {
  // Defect: "Move earlier" on a bubble changed the form's list and nothing in the video. Fix: while the lines are said in the list's order, a new order of the list is the order they are said in.
  const talk = makeTalk();
  const [question, answer] = talk.data.lines;
  assert.deepEqual(saidOf(changeSceneContent(entry, talk, {...talk.data, lines: [answer, question]})), ["", "a", "q"]);
  const ownOrder = {...talk, animations: [talk.animations[0], talk.animations[2], talk.animations[1]]};
  assert.deepEqual(saidOf(changeSceneContent(entry, ownOrder, {...talk.data, lines: [answer, question]})), ["", "a", "q"], "an order of the person's own, which the list now has, stays");
});

test("a phrase moved earlier in the list comes earlier in the video defect", () => {
  // Defect: "Move earlier" on a phrase of the moving words changed the form's list and nothing in the video. Fix: the phrases are said in the list's order.
  const words = readEntry("kinetic_text");
  const [first, second] = words.example.data.phrases;
  const scene = {id: "scene-1", template: "kinetic_text", data: words.example.data, animations: [say(first.id), say(second.id)].map((events) => ({words: "", events}))};
  assert.deepEqual(saidOf(changeSceneContent(words, scene, {phrases: [second, first]})), [second.id, first.id]);
});

test("the voice says what a bubble reads until somebody writes other words defect", () => {
  // Defect: the words of a bubble had to be typed again for the voice. Fix: an animation with no words of its own takes its bubble's.
  const talk = makeTalk();
  const typeText = (scene, at, text) => changeSceneContent(entry, scene, {...scene.data, lines: scene.data.lines.map((line, place) => (place === at ? {...line, text} : line))});
  const typed = typeText(talk, 0, "Why does bread rise?");
  assert.deepEqual(wordsOf(typed), ["", "Why does bread rise?", ""]);
  assert.deepEqual(wordsOf(typeText(typed, 0, "Why does bread rise")), ["", "Why does bread rise", ""], "a letter taken away goes from the voice too");
  assert.deepEqual(wordsOf(typeText(makeTalk(["", "Mia asks him.", ""]), 0, "Why?")), ["", "Mia asks him.", ""], "words of the person's own stay");
  const thought = {...talk, data: {...talk.data, lines: talk.data.lines.map((line) => ({...line, kind: "think"}))}};
  assert.deepEqual(wordsOf(typeText(thought, 0, "Hm")), ["", "", ""], "a thought is not said");
  const [question, answer] = typed.data.lines;
  assert.deepEqual(wordsOf(changeSceneContent(entry, typed, {...typed.data, lines: [answer, question]})), ["", "", "Why does bread rise?"], "the words go along with their bubble");
});

test("a person keeps the look of the place it was drawn at defect", () => {
  // Defect: with the left person deleted, the other one's shirt turned to the deleted one's blue. Fix: the look its place gave it is written into its own boxes.
  const talk = makeTalk();
  const alone = changeSceneContent(entry, talk, {...talk.data, characters: [talk.data.characters[1]], lines: [talk.data.lines[1]]}).data.characters[0];
  assert.deepEqual({shirt: alone.shirt, hair: alone.hair, skin: alone.skin}, {shirt: "secondary", hair: "long", skin: "brown"});
  const swapped = changeSceneContent(entry, talk, {...talk.data, characters: [talk.data.characters[1], talk.data.characters[0]]}).data.characters;
  assert.deepEqual(swapped.map((person) => person.shirt), ["secondary", "primary"]);
  const added = changeSceneContent(entry, {...talk, data: {...talk.data, characters: [alone], lines: []}}, {...talk.data, characters: [alone, {id: "new", name: "New", side: "left"}], lines: []}).data.characters;
  assert.equal(added[1].shirt, "primary", "a new person takes the look nobody has");
  const same = changeSceneContent(entry, talk, {...talk.data, characters: talk.data.characters.map((person) => ({...person, name: `${person.name}!`}))}).data.characters;
  assert.equal(same[0].shirt, undefined, "nothing is written while everyone stays in place");
});

test("the note after a person is deleted names the lines that went along defect", () => {
  // Defect: the note named the lost actions only, not the two bubbles of the deleted person.
  const talk = makeTalk();
  const after = changeSceneContent(entry, talk, {...talk.data, characters: [talk.data.characters[1]], lines: [talk.data.lines[1]]});
  assert.match(sayLostActions({scenes: [talk]}, {scenes: [after]}, [entry]), /^Gone with it: "Why is the site slow on Mondays\?"/);
});

test("a thing one animation shows is moved to another one, and two that are said alone change places defect", () => {
  // Defect: "In animation 3" on a bubble offered only the actions of that animation, so a bubble could not be said earlier. Fix: the same menu lists the other animations.
  const talk = makeTalk(["", "Why is the site slow on Mondays?", ""]);
  assert.deepEqual(listOtherAnimations(entry, talk, 1, "lines.0"), {action: "say", placeList: [0, 2]});
  assert.equal(listOtherAnimations(entry, talk, 0, "lines.0"), null, "it is not in this animation");
  const swapped = moveThingAction(entry, talk, "lines.0", "say", 1, 2);
  assert.deepEqual(saidOf(swapped), ["", "a", "q"]);
  assert.deepEqual(wordsOf(swapped), ["", "", "Why is the site slow on Mondays?"]);
  const first = moveThingAction(entry, talk, "lines.0", "say", 1, 0);
  assert.deepEqual(saidOf(first), ["q", "", "a"]);
  const flow = readEntry("flowchart");
  const [start, check] = flow.example.data.nodes;
  const chart = {template: "flowchart", data: structuredClone(flow.example.data), animations: [{words: "", events: [{action: "show", targets: [start.id, check.id]}]}, {words: "", events: []}]};
  assert.deepEqual(moveThingAction(flow, chart, "nodes.1", "show", 0, 1).animations.map((animation) => animation.events), [[{action: "show", targets: [start.id]}], [{action: "show", targets: [check.id]}]]);
});
