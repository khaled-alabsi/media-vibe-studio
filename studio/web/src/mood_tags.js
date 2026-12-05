// Mood tags in an animation's words: `[excited]Twelve of twelve! [calm]Here is how.` is said in the mood excited, then in the mood
// calm. A tag is a mood's name in square brackets; any other bracket (`[1]`) is part of the words. The names are the ones the
// program reads tags by (src/schemas/script_record.py's AnimationMood, checked by studio/tests/test_voice_personality_studio.py).
export const MOOD_NAMES = ["calm", "happy", "surprised", "sad", "angry", "warm", "excited", "serious", "curious", "unsure"];
const MOOD_TAG = new RegExp(`\\[(${MOOD_NAMES.join("|")})\\]`, "gi");

// Give me whether `text` holds a mood tag.
export function hasMoodTags(text) {
  return new RegExp(MOOD_TAG.source, "i").test(text || "");
}

// Give me the words as they are heard: the mood tags taken out, the space before a mark closed up. Words with no tag come back as written.
export function stripMoodTags(text) {
  const words = text || "";
  if (!hasMoodTags(words)) {
    return words;
  }
  return words.replace(MOOD_TAG, " ").split(/\s+/).filter(Boolean).join(" ").replace(/\s+([.,!?;:…])/g, "$1");
}

// Give me `text` with the tag of `mood` put in at the caret place `caret`, as {text, caret}: the words and where the caret goes, right
// after the tag. A tag right behind a word gets a space in front, so `[calm]` never joins `okay` into one word.
export function insertMoodTag(text, caret, mood) {
  const words = text || "";
  const place = Math.min(Math.max(Number.isInteger(caret) ? caret : words.length, 0), words.length);
  const before = words.slice(0, place);
  const tag = `${before !== "" && !/\s$/.test(before) ? " " : ""}[${mood}]`;
  return {text: `${before}${tag}${words.slice(place)}`, caret: before.length + tag.length};
}
