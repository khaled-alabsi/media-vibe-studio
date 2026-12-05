// The Voice tab's Personality menu: a voice personality gives each line the mood it is said in, so the person writes no mood tags;
// Custom is no personality, and the person writes the tags in the words themselves. A project keeps its choice in `personality`:
// the name of a personality (`iri`), `custom`, or "" for a project that never chose (it shows as Custom: its tags speak).
export const CUSTOM_PERSONALITY = "custom";
export const CUSTOM_LABEL = "Custom: I write the mood tags";

// What the mood menu of an animation shows for a mood nobody set by hand while a personality gives the moods.
export const BY_PERSONALITY_MOOD = "by-personality";
export const BY_PERSONALITY_LABEL = "Mood: by the personality";
export const BY_HAND_KEY = "moodByHand";

// Give me the choices of the Personality menu, as {value, label}: each personality the server lists, in its order, then Custom.
export function listPersonalities(personalities) {
  return [...(personalities || []).map((personality) => ({value: personality.id, label: personality.title})),
    {value: CUSTOM_PERSONALITY, label: CUSTOM_LABEL}];
}

// Give me the menu's choice for a project: the personality it names when the server lists it, else Custom.
export function findPersonalityChoice(project, personalities) {
  const named = String(project.personality || "");
  return (personalities || []).some((personality) => personality.id === named) ? named : CUSTOM_PERSONALITY;
}

// Give me whether a personality gives the moods (any choice but Custom): then mood tags in the words are not spoken.
export function isPersonalityChosen(project, personalities) {
  return findPersonalityChoice(project, personalities) !== CUSTOM_PERSONALITY;
}

// Give me the personality's one-sentence summary for the line under the menu, or "" for Custom.
export function sayPersonality(project, personalities) {
  const named = findPersonalityChoice(project, personalities);
  return (personalities || []).find((personality) => personality.id === named)?.summary || "";
}

// Give me the choices of an animation's mood menu: with a personality giving the moods, a first choice that says so; the moods after it.
export function listMoodChoices(moods, isPersonalityGiving) {
  const moodChoices = (moods || []).map((mood) => ({value: mood, label: mood}));
  return isPersonalityGiving ? [{value: BY_PERSONALITY_MOOD, label: BY_PERSONALITY_LABEL}, ...moodChoices] : moodChoices;
}

// Give me what the animation's mood menu shows: "by the personality" for a mood nobody set by hand, else the mood.
export function findMoodChoice(animation, isPersonalityGiving) {
  return isPersonalityGiving && !animation[BY_HAND_KEY] ? BY_PERSONALITY_MOOD : animation.mood;
}

// Give me the animation after its mood menu was changed to `choice`: a mood is set by hand and stays whatever the personality;
// "by the personality" hands the mood back (the mood it had is kept, the personality chooses over it).
export function changeAnimationMood(animation, choice) {
  if (choice === BY_PERSONALITY_MOOD) {
    const {[BY_HAND_KEY]: ignored, ...rest} = animation;
    return rest;
  }
  return {...animation, mood: choice, [BY_HAND_KEY]: true};
}
