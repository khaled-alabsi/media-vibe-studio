// Features: "Draft for me" on the page: drafted scenes go after the chosen scene (one Undo step is the caller's), a drafted card of words
// plays the content and the actions the model wrote and never the tool's example, the Taste menu offers the chosen kind of video's tastes,
// and the microphone's problems are told in plain words.
// Run: node --test studio/tests/draft_for_me.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import * as model from "../web/src/project_model.js";
import * as experience from "../web/src/experience_model.js";
import {sayMicrophoneProblem} from "../web/src/microphone_words.js";
import * as styleChoices from "../web/src/video_style_choices.js";

const CARD = {
  name: "text_card", useFor: "a card", ids: {},
  actions: {show: {targets: "none", does: "the card"}, author: {targets: "none", does: "quote: the author appears"},
            meaning: {targets: "none", does: "definition: the meaning appears"}},
  dataSchema: {type: "object", required: ["kind"], properties: {kind: {enum: ["quote", "definition"]}, text: {type: "string"}, author: {type: "string"},
                                                                  term: {type: "string"}, meaning: {type: "string"}}},
  example: {data: {kind: "quote", text: "Example quote", author: "Example"}, events: [{animation: 1, action: "show"}]},
};
const PIE = {name: "pie", useFor: "shares", ids: {slice: "slices[].id"}, actions: {show: {targets: "none"}},
             dataSchema: {type: "object", properties: {slices: {type: "array"}}}, example: {data: {slices: []}, events: [{animation: 1, action: "show"}]}};
const RESOLUTION = [1920, 1080];

function buildProject() {
  const sceneOf = (id, title, avatar) => ({...model.buildSceneFromTemplate(CARD, id, title, RESOLUTION), avatar});
  return {name: "P", resolution: RESOLUTION, scenes: [
    sceneOf("scene-1", "Intro", {shape: "circle", corner: "top-left", size: "small"}),
    sceneOf("scene-2", "Second", {shape: "none", corner: "top-right", size: "small"}),
    sceneOf("scene-3", "Third", {shape: "none", corner: "top-right", size: "small"})]};
}

test("drafted scenes come after the chosen scene, the scenes after it keep their order, and the first new scene is chosen", () => {
  const plan = [{tool: "pie", title: "A", words: ["One."]}, {tool: "pie", title: "B", words: ["Two."]}];
  const built = experience.addPlannedScenes(buildProject(), [CARD, PIE], plan, 0);

  assert.deepEqual(built.project.scenes.map((scene) => scene.title), ["Intro", "A", "B", "Second", "Third"]);
  assert.equal(built.index, 1);
  assert.equal(built.count, 2);
  assert.deepEqual(built.project.scenes.map((scene) => scene.id), [...new Set(built.project.scenes.map((scene) => scene.id))], "every scene has its own id");
  assert.equal(built.project.scenes[1].avatar.shape, "circle", "the small face of the scene it follows is carried on");
  assert.equal(built.project.scenes[2].avatar.corner, "top-left");
});

test("with no place given the scenes come after the last scene, as before", () => {
  const built = experience.addPlannedScenes(buildProject(), [CARD, PIE], [{tool: "pie", title: "A", words: ["One."]}]);

  assert.deepEqual(built.project.scenes.map((scene) => scene.title), ["Intro", "Second", "Third", "A"]);
  assert.equal(built.index, 3);
});

test("a drafted card plays its own content and the actions the model named, not the example", () => {
  const plan = [{tool: "text_card", title: "A quote", words: ["Hear this.", "It was said by a teacher.", "Think about it."],
                 content: {kind: "quote", text: "Be curious.", author: "A teacher"}, actions: ["show", "author"]}];
  const built = experience.addPlannedScenes(buildProject(), [CARD, PIE], plan, 2);
  const card = built.project.scenes[3];

  assert.deepEqual(card.data, {kind: "quote", text: "Be curious.", author: "A teacher"});
  assert.deepEqual(card.animations.map((animation) => animation.events.map((event) => event.action)), [["show"], ["author"], []],
                   "an animation the model named no action for plays none, and the first animation shows the card");
  assert.deepEqual(card.animations.map((animation) => animation.words), ["Hear this.", "It was said by a teacher.", "Think about it."]);
});

test("an action the content's kind does not offer is left out, and a card with no action named still shows at its first animation", () => {
  const plan = [{tool: "text_card", title: "A word", words: ["A word.", "Its meaning."],
                 content: {kind: "definition", term: "Heart", meaning: "A pump"}, actions: ["author", "meaning"]}];
  const card = experience.addPlannedScenes(buildProject(), [CARD], plan, 0).project.scenes[1];

  assert.deepEqual(card.animations.map((animation) => animation.events.map((event) => event.action)), [["show"], ["meaning"]],
                   "author is a quote's action, so the first animation shows the card instead");
});

test("a scene of a tool that takes no written content keeps the tool's example and example actions", () => {
  const plan = [{tool: "pie", title: "Shares", words: ["Look."], content: {slices: [1]}, actions: ["show"]}];
  const pie = experience.addPlannedScenes(buildProject(), [CARD, PIE], plan, 0).project.scenes[1];

  assert.deepEqual(pie.animations.map((animation) => animation.events.map((event) => event.action)), [["show"]]);
});

const STYLE_LIST = [
  {name: "large-language-model", fits: "a ranking of models", tastes: [
    {name: "cyber-retro", changes: "the look, colour, music and voice of the video; the flow of the scenes stays the style's."},
    {name: "dual-retro", changes: "the colours, the opening scene and the setup scene; the flow of the scenes stays the style's."}]},
  {name: "news", fits: "a breaking story", tastes: []},
];

test("the Taste menu offers the style as it is first, then each taste of the chosen kind of video by its name in words", () => {
  const optionList = styleChoices.buildTasteOptions(STYLE_LIST, "large-language-model");

  assert.deepEqual(optionList, [{value: "", label: "The style as it is"}, {value: "cyber-retro", label: "Cyber retro"},
                                {value: "dual-retro", label: "Dual retro"}]);
  assert.equal(styleChoices.sayTasteHelp(STYLE_LIST, "large-language-model", "dual-retro"),
               "Changes the colours, the opening scene and the setup scene; the flow of the scenes stays the style's.");
  assert.match(styleChoices.sayTasteHelp(STYLE_LIST, "large-language-model", ""), /as it is written/);
});

test("a kind of video with a default taste starts on it, and the Taste menu names it the default", () => {
  const styleList = [{name: "who-is-actor", fits: "an actor's life", defaultTaste: "film-set", tastes: [
    {name: "film-reel", changes: "nothing."}, {name: "film-set", changes: "the look and the tools of five scenes."}]}];

  assert.equal(styleChoices.findDefaultTaste(styleList, "who-is-actor"), "film-set");
  assert.equal(styleChoices.findDefaultTaste(STYLE_LIST, "large-language-model"), "", "a style with no default starts as it is");
  assert.equal(styleChoices.findDefaultTaste(STYLE_LIST, ""), "");
  assert.deepEqual(styleChoices.buildTasteOptions(styleList, "who-is-actor"),
                   [{value: "", label: "The style as it is"}, {value: "film-reel", label: "Film reel"},
                    {value: "film-set", label: "Film set (the default)"}]);
});

test("a kind of video with no tastes, and no kind of video, offer no Taste menu", () => {
  assert.deepEqual(styleChoices.buildTasteOptions(STYLE_LIST, "news"), []);
  assert.deepEqual(styleChoices.buildTasteOptions(STYLE_LIST, ""), []);
  assert.deepEqual(styleChoices.buildTasteOptions([{name: "news", fits: ""}], "news"), [], "a catalogue that lists no tastes offers none");
});

test("the microphone's problems are told in plain words, each with what to do", () => {
  assert.match(sayMicrophoneProblem(null, false, false), /secure page \(https, or localhost\)/);
  assert.match(sayMicrophoneProblem(null, true, false), /secure page/);
  assert.match(sayMicrophoneProblem({name: "NotAllowedError"}, true, true), /did not allow the microphone.*address bar/);
  assert.match(sayMicrophoneProblem({name: "NotFoundError"}, true, true), /No microphone was found/);
  assert.match(sayMicrophoneProblem({name: "NotReadableError"}, true, true), /in use by another program/);
  assert.match(sayMicrophoneProblem({name: "Odd", message: "strange"}, true, true), /could not start \(strange\)/);
});
