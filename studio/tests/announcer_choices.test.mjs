// Features: a scene's Announcer style menu and each line's Kind of line, Name to shout and spelling boxes (announcer_choices.js).
// Run: node --test studio/tests/announcer_choices.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {changeLineKind, changeLineName, changeLineSpelling, findAnnouncerChoice, findLineChoice, listAnnouncerProblems,
  listAnnouncerStyles, listKindChoices, NO_ANNOUNCER, sayAnnouncerStyle, setSceneAnnouncer} from "../web/src/announcer_choices.js";

const STYLES = [{id: "arena-model-showdown", title: "Arena model showdown", summary: "A boxing-ring announcer calls two models in.",
                 kinds: [{id: "hush", title: "Hush", useFor: "The quiet first line."}, {id: "rising", title: "Rising", useFor: "The line that builds."},
                         {id: "name", title: "Name", useFor: "A name shouted."}]}];
const scene = (announcer, kinds = []) => ({id: "s1", template: "kinetic_text", ...(announcer ? {announcer} : {}),
  animations: kinds.map((kind, at) => ({words: `Line ${at + 1}`, mood: "calm", ...(kind ? {announcerKind: kind} : {})}))});

test("the menu starts with None and lists each style the server lists, in its order", () => {
  assert.deepEqual(listAnnouncerStyles(STYLES).map((choice) => choice.value), [NO_ANNOUNCER, "arena-model-showdown"]);
  assert.equal(listAnnouncerStyles(STYLES)[1].label, "Arena model showdown");
  assert.deepEqual(listAnnouncerStyles(undefined).map((choice) => choice.value), [NO_ANNOUNCER], "a server that lists none still offers None");
});

test("a scene shows None unless it names a style the server lists, and the sentence under the menu is the style's summary", () => {
  assert.equal(findAnnouncerChoice(scene(), STYLES), NO_ANNOUNCER);
  assert.equal(findAnnouncerChoice(scene("old-style"), STYLES), NO_ANNOUNCER, "a name the server does not list shows None");
  assert.equal(findAnnouncerChoice(scene("arena-model-showdown"), STYLES), "arena-model-showdown");
  assert.equal(sayAnnouncerStyle(scene("arena-model-showdown"), STYLES), "A boxing-ring announcer calls two models in.");
  assert.equal(sayAnnouncerStyle(scene(), STYLES), "");
});

test("a scene's animations are offered the style's kinds, and none without a style", () => {
  assert.deepEqual(listKindChoices(scene("arena-model-showdown"), STYLES).map((choice) => choice.value), ["hush", "rising", "name"]);
  assert.deepEqual(listKindChoices(scene(), STYLES), []);
});

test("choosing a style gives each animation that has no kind the next kind of the style, the last kind repeating", () => {
  const chosen = setSceneAnnouncer(scene("", [undefined, undefined, undefined, undefined, "name"]), "arena-model-showdown", STYLES);
  assert.equal(chosen.announcer, "arena-model-showdown");
  assert.deepEqual(chosen.animations.map((animation) => animation.announcerKind), ["hush", "rising", "name", "name", "name"],
                   "the fifth animation already had the kind name and keeps it");
});

test("choosing None takes the style and every line's kind, name and spelling away, and keeps the words", () => {
  const written = {...scene("arena-model-showdown", ["hush", "name"])};
  written.animations[1] = {...written.animations[1], announcerName: "Qwen", announcerSpelling: "Kwen"};
  const cleared = setSceneAnnouncer(written, NO_ANNOUNCER, STYLES);
  assert.ok(!("announcer" in cleared));
  for (const animation of cleared.animations) {
    assert.ok(!("announcerKind" in animation) && !("announcerName" in animation) && !("announcerSpelling" in animation));
  }
  assert.deepEqual(cleared.animations.map((animation) => animation.words), ["Line 1", "Line 2"]);
});

test("a style the server does not list is refused by name", () => {
  assert.throws(() => setSceneAnnouncer(scene(), "no-such-style", STYLES), /no-such-style.*arena-model-showdown/);
});

test("a line's kind, name and spelling change on their own; an empty name takes the spelling away too", () => {
  const line = {words: "Qwen!", mood: "calm", announcerKind: "name"};
  const named = changeLineName(line, "Qwen");
  assert.equal(named.announcerName, "Qwen");
  const spelled = changeLineSpelling(named, "Kwen");
  assert.equal(spelled.announcerSpelling, "Kwen");
  assert.equal(changeLineKind(spelled, "hush").announcerKind, "hush");
  const emptied = changeLineName(spelled, "");
  assert.ok(!("announcerName" in emptied) && !("announcerSpelling" in emptied), "no name, so no spelling of it");
  assert.ok(!("announcerSpelling" in changeLineSpelling(named, "")), "an empty spelling is taken away");
});

test("a line shows its kind, name and spelling, or empty text", () => {
  assert.deepEqual(findLineChoice({words: "x"}), {kind: "", name: "", spelling: ""});
  assert.deepEqual(findLineChoice({announcerKind: "name", announcerName: "Qwen", announcerSpelling: "Kwen"}), {kind: "name", name: "Qwen", spelling: "Kwen"});
});

test("the problems name the animation: no kind, a kind the style does not have, a name that is not in the words", () => {
  const written = scene("arena-model-showdown", ["hush", undefined, "shout", "name"]);
  written.animations[3] = {...written.animations[3], words: "Here comes Claude Haiku!", announcerName: "Qwen"};
  const problems = listAnnouncerProblems(written, STYLES);
  assert.deepEqual(problems.map((problem) => problem.animation), [2, 3, 4]);
  assert.match(problems[0].text, /no kind of line/);
  assert.match(problems[1].text, /"shout".*hush, rising, name/);
  assert.match(problems[2].text, /"Qwen".*not in the words/);
  assert.deepEqual(listAnnouncerProblems(scene(), STYLES), [], "a scene with no style has no announcer problem");
  const fine = scene("arena-model-showdown", ["name"]);
  fine.animations[0] = {...fine.animations[0], words: "Welcome qwen", announcerName: "Qwen"};
  assert.deepEqual(listAnnouncerProblems(fine, STYLES), [], "a name is found in the words whatever its case");
});
