// Features: the Voice tab's Personality menu and the mood tags written in an animation's words (personality_choices.js,
// mood_tags.js), and the length the page estimates for words that hold tags.
// Run: node --test studio/tests/personality_choices.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {BY_PERSONALITY_MOOD, changeAnimationMood, CUSTOM_PERSONALITY, findMoodChoice, findPersonalityChoice, isPersonalityChosen,
  listMoodChoices, listPersonalities, sayPersonality} from "../web/src/personality_choices.js";
import {hasMoodTags, insertMoodTag, MOOD_NAMES, stripMoodTags} from "../web/src/mood_tags.js";
import {estimateAnimationSeconds, WORDS_PER_SECOND} from "../web/src/project_model.js";

const PERSONALITIES = [{id: "iri", title: "Iri", summary: "Level-headed and curious."}, {id: "sunny", title: "Sunny", summary: "Warm."}];

test("the menu lists each personality in the server's order and Custom last", () => {
  assert.deepEqual(listPersonalities(PERSONALITIES).map((choice) => choice.value), ["iri", "sunny", "custom"]);
  assert.deepEqual(listPersonalities(PERSONALITIES).map((choice) => choice.label), ["Iri", "Sunny", "Custom: I write the mood tags"]);
  assert.deepEqual(listPersonalities(undefined).map((choice) => choice.value), ["custom"], "a server that lists none still offers Custom");
});

test("a project that never chose shows Custom, and a name the server does not list shows Custom too", () => {
  assert.equal(findPersonalityChoice({}, PERSONALITIES), CUSTOM_PERSONALITY);
  assert.equal(findPersonalityChoice({personality: ""}, PERSONALITIES), CUSTOM_PERSONALITY);
  assert.equal(findPersonalityChoice({personality: "grumpy"}, PERSONALITIES), CUSTOM_PERSONALITY);
  assert.equal(findPersonalityChoice({personality: "sunny"}, PERSONALITIES), "sunny");
  assert.ok(isPersonalityChosen({personality: "iri"}, PERSONALITIES));
  assert.ok(!isPersonalityChosen({personality: "custom"}, PERSONALITIES) && !isPersonalityChosen({}, PERSONALITIES));
});

test("the line under the menu is the personality's sentence, and none for Custom", () => {
  assert.equal(sayPersonality({personality: "iri"}, PERSONALITIES), "Level-headed and curious.");
  assert.equal(sayPersonality({personality: "custom"}, PERSONALITIES), "");
});

test("with a personality an animation's mood menu starts with 'by the personality', and a mood nobody set by hand shows it", () => {
  const moods = ["calm", "happy"];
  assert.deepEqual(listMoodChoices(moods, true).map((choice) => choice.value), [BY_PERSONALITY_MOOD, "calm", "happy"]);
  assert.deepEqual(listMoodChoices(moods, false).map((choice) => choice.value), ["calm", "happy"], "Custom: the moods alone");
  assert.equal(findMoodChoice({mood: "calm"}, true), BY_PERSONALITY_MOOD);
  assert.equal(findMoodChoice({mood: "happy", moodByHand: true}, true), "happy", "a mood set by hand stays shown");
  assert.equal(findMoodChoice({mood: "happy"}, false), "happy", "Custom shows the mood the animation holds");
});

test("a mood picked by hand is marked so no personality changes it, and 'by the personality' hands it back", () => {
  const picked = changeAnimationMood({words: "Hi.", mood: "calm", events: []}, "excited");
  assert.deepEqual(picked, {words: "Hi.", mood: "excited", events: [], moodByHand: true});
  const handedBack = changeAnimationMood(picked, BY_PERSONALITY_MOOD);
  assert.deepEqual(handedBack, {words: "Hi.", mood: "excited", events: []});
  assert.ok(!("moodByHand" in handedBack));
});

test("the page's mood names are the ten the voice speaks", () => {
  assert.equal(MOOD_NAMES.length, 10);
  assert.ok(MOOD_NAMES.includes("excited") && MOOD_NAMES.includes("unsure"));
});

test("a tag goes in at the caret place, with a space in front when it would touch a word", () => {
  assert.deepEqual(insertMoodTag("Twelve of twelve! Here is how.", 0, "excited"), {text: "[excited]Twelve of twelve! Here is how.", caret: 9});
  assert.deepEqual(insertMoodTag("Twelve of twelve! Here is how.", 18, "calm"), {text: "Twelve of twelve! [calm]Here is how.", caret: 24},
                   "after a space no second space, and the tag stays in front of the words it moods");
  assert.deepEqual(insertMoodTag("Okay", 4, "calm"), {text: "Okay [calm]", caret: 11});
  assert.deepEqual(insertMoodTag("Twelve!", 6, "warm"), {text: "Twelve [warm]!", caret: 13});
  assert.deepEqual(insertMoodTag("", 0, "happy"), {text: "[happy]", caret: 7}, "an empty box takes the tag alone");
});

test("a caret that is missing or past the end puts the tag at the end of the words", () => {
  assert.deepEqual(insertMoodTag("Hello.", undefined, "happy"), {text: "Hello. [happy]", caret: 14});
  assert.deepEqual(insertMoodTag("Hello.", 99, "happy"), {text: "Hello. [happy]", caret: 14});
  assert.deepEqual(insertMoodTag("Hello.", -3, "happy"), {text: "[happy]Hello.", caret: 7});
});

test("a tag is a mood's name in brackets, in any case, and no other bracket is one", () => {
  assert.ok(hasMoodTags("Wow [Excited]that"));
  assert.ok(!hasMoodTags("Look at [1] and [a, b]"));
  assert.ok(!hasMoodTags("[nonsense] word"));
  assert.ok(!hasMoodTags(""));
});

test("stripping tags leaves the words as they are heard, and words with no tag come back as written", () => {
  assert.equal(stripMoodTags("[excited]Twelve of twelve! [calm]Here is how."), "Twelve of twelve! Here is how.");
  assert.equal(stripMoodTags("Twelve [warm]!"), "Twelve!", "no space is left before a mark");
  assert.equal(stripMoodTags("See [1] and  two   spaces."), "See [1] and  two   spaces.", "no tag: nothing is touched");
  assert.equal(stripMoodTags(undefined), "");
});

test("the length the page estimates counts the words that are heard, never the tags", () => {
  const withTags = estimateAnimationSeconds({words: "[excited]Twelve of twelve! [calm]Here is how."});
  const without = estimateAnimationSeconds({words: "Twelve of twelve! Here is how."});
  assert.equal(withTags, without);
  assert.equal(withTags, 6 / WORDS_PER_SECOND);
});
