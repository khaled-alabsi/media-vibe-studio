// A scene's announcer: a saved announcer style speaks the scene's animations as an opening (each animation one line of a kind the
// style has, with a name to shout when it has one) and lays the style's sounds and music under them. A scene keeps its choice in
// `announcer` (the style's id; absent for no announcer) and each animation in `announcerKind`, `announcerName` and
// `announcerSpelling` (how the voice should spell the name; absent when the name is spoken as written).
import {stripMoodTags} from "./mood_tags.js";

export const NO_ANNOUNCER = "";
export const NO_ANNOUNCER_LABEL = "None: the narrator speaks";
const LINE_KEYS = ["announcerKind", "announcerName", "announcerSpelling"];

// Give me the choices of the Announcer style menu, as {value, label}: None, then each style the server lists, in its order.
export function listAnnouncerStyles(styles) {
  return [{value: NO_ANNOUNCER, label: NO_ANNOUNCER_LABEL}, ...(styles || []).map((style) => ({value: style.id, label: style.title}))];
}

// Give me the menu's choice for a scene: the style it names when the server lists it, else None.
export function findAnnouncerChoice(scene, styles) {
  return (styles || []).some((style) => style.id === scene.announcer) ? scene.announcer : NO_ANNOUNCER;
}

// Give me the style's one-sentence summary for the line under the menu, or "" for None.
export function sayAnnouncerStyle(scene, styles) {
  return (styles || []).find((style) => style.id === scene.announcer)?.summary || "";
}

// Give me the choices of an animation's Kind of line menu, as {value, label, hint}: the scene's style's kinds, none without a style.
export function listKindChoices(scene, styles) {
  const style = (styles || []).find((one) => one.id === scene.announcer);
  return (style?.kinds || []).map((kind) => ({value: kind.id, label: kind.title, hint: kind.useFor}));
}

// Give me what an animation's boxes show: its kind, the name to shout and its spelling, each "" when the animation has none.
export function findLineChoice(animation) {
  return {kind: animation.announcerKind || "", name: animation.announcerName || "", spelling: animation.announcerSpelling || ""};
}

function takeLineKeysAway(animation) {
  return Object.fromEntries(Object.entries(animation).filter(([key]) => !LINE_KEYS.includes(key)));
}

// Give me the scene after its Announcer style menu was changed to `styleId`. A style gives each animation that has no kind the next
// kind of the style (the last kind for the animations after it); None takes the style and every line's kind, name and spelling away.
export function setSceneAnnouncer(scene, styleId, styles) {
  if (styleId === NO_ANNOUNCER) {
    const {announcer, ...rest} = scene;
    return {...rest, animations: scene.animations.map(takeLineKeysAway)};
  }
  const style = (styles || []).find((one) => one.id === styleId);
  if (!style) {
    throw new Error(`The announcer style "${styleId}" is not offered: it is one of ${(styles || []).map((one) => one.id).join(", ") || "none"}.`);
  }
  const lastKind = style.kinds.length - 1;
  return {...scene, announcer: styleId,
          animations: scene.animations.map((animation, at) => (animation.announcerKind ? animation
            : {...animation, announcerKind: style.kinds[Math.min(at, lastKind)].id}))};
}

export function changeLineKind(animation, kind) {
  return {...animation, announcerKind: kind};
}

// Give me the animation with the name to shout; an empty name takes the name and its spelling away.
export function changeLineName(animation, name) {
  if (!String(name).trim()) {
    const {announcerName, announcerSpelling, ...rest} = animation;
    return rest;
  }
  return {...animation, announcerName: name};
}

// Give me the animation with the spelling the voice should use for the name; an empty spelling takes it away.
export function changeLineSpelling(animation, spelling) {
  if (!String(spelling).trim()) {
    const {announcerSpelling, ...rest} = animation;
    return rest;
  }
  return {...animation, announcerSpelling: spelling};
}

// Give me what the server would refuse in an announcer scene, as {animation, text} (the animation's number, from 1): no kind of line, a
// kind the style does not have, or a name to shout that is not among the words (a mood tag in the words is not a word).
export function listAnnouncerProblems(scene, styles) {
  const style = (styles || []).find((one) => one.id === scene.announcer);
  if (!style) {
    return [];
  }
  const kindIds = style.kinds.map((kind) => kind.id);
  const problems = [];
  scene.animations.forEach((animation, at) => {
    const number = at + 1;
    if (!animation.announcerKind) {
      problems.push({animation: number, text: `Animation ${number} has no kind of line: choose ${kindIds.join(", ")}.`});
    } else if (!kindIds.includes(animation.announcerKind)) {
      problems.push({animation: number, text: `Animation ${number} has the kind "${animation.announcerKind}", which the style does not have: it has ${kindIds.join(", ")}.`});
    }
    const name = String(animation.announcerName || "").trim();
    if (name && !stripMoodTags(String(animation.words || "")).toLowerCase().includes(name.toLowerCase())) {
      problems.push({animation: number, text: `Animation ${number}: the name "${name}" is not in the words. Write it in the words, as it should be spoken.`});
    }
  });
  return problems;
}
