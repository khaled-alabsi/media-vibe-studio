// The project's scenes and animations changed by the editor's buttons. Every function takes a project or a scene and gives
// back a new one, never changing what it was given, so the page can save and show each version.
import {collectAnimationNumbers, isLoopWith, isRecord, isShownForRecord, pickFieldsForValue, readChoicePaths, readDataNumber, scaleToFrame} from "./schema_rules.js";
import {stripMoodTags} from "./mood_tags.js";
import {hasDataStep, listLostDataSteps} from "./data_steps.js";
import {carryContent} from "./look_content.js";
import {carryKind, keepHeldTimes} from "./kind_change.js";
import {findNextTime} from "./clock_times.js";
import {keepFollowed} from "./followed_items.js";
import {followJoinedLinks, replaceLinkTargets, sayRejoined} from "./joined_links.js";
import {isNamedLink, makeLink} from "./links.js";
import {followScores} from "./score_follow.js";
import {fitNumbers} from "./fit_numbers.js";
import {sayAction, sayChoice} from "./menu_words.js";
import {isPlaceLeftWithOldPhoto, movePlacesToNewPhoto} from "./new_photo.js";
import {playList} from "./played_list.js";
import {followRemovedPlaces} from "./removed_places.js";
import {followSaidOrder, followSaidWords, followSpeakers, keepLookOfPlace} from "./talk_rules.js";
import {dropWritingActions} from "./written_words.js";
import {dropStars} from "./word_sizes.js";
import {sayCount} from "./counted_things.js";

export const WORDS_PER_SECOND = 3.1;     // copy of studio/server/animation_timing_service.py: the voice's median pace
export const ANIMATION_GAP_SECONDS = 0.63;    // copy of the same file: the pause between two animations
export const EMPTY_ANIMATION_SECONDS = 2.0;   // copy of the same file: an animation with no words yet
export const MIN_SILENT_SECONDS = 0.5;        // copy of the same file: the shortest own length a silent animation can be given
export const MAX_SILENT_SECONDS = 15.0;       // copy of the same file: the longest
export const MIN_TAKE = 1;                    // copy of src/services/studio_project_service.py: an animation's voice take is a whole number from this ...
export const MAX_TAKE = 999;                  // ... to this
export const MAX_TITLE_CHARS = 48;       // d2v's MAX_HEADER_CHARS: a scene's title fits the top-left corner
export const MAX_TITLE_LINE_CHARS = 60;  // d2v's MAX_HEADER_LINE_CHARS: the smaller line under the title

export function countWords(text) {
  const trimmed = (text || "").trim();
  return trimmed ? trimmed.split(/\s+/).length : 0;
}

// Give me whether an animation was given a length of its own in seconds.
export function hasOwnSeconds(animation) {
  return typeof animation.seconds === "number" && Number.isFinite(animation.seconds);
}

// Give me whether `take` is a voice take: a whole number from 1 to 999.
export function isTake(take) {
  return Number.isInteger(take) && take >= MIN_TAKE && take <= MAX_TAKE;
}

// Give me whether an animation was given a voice take of its own.
export function hasOwnTake(animation) {
  return isTake(animation.take);
}

// Give me the animation with the voice take the take box now holds: a whole number from 1 to 999 (a number, or the text of one), or an
// empty box, which gives the usual take back. Text that is no take yet (half typed, or too large) changes nothing.
export function changeAnimationTake(animation, value) {
  if (value === "" || value === null || value === undefined) {
    const {take: ignored, ...rest} = animation;
    return rest;
  }
  const take = typeof value === "string" && /^\d+$/.test(value.trim()) ? Number(value) : value;
  return isTake(take) ? {...animation, take} : animation;
}

// The actions of every tool by the tool's name, kept once the catalogue is loaded, so a scene's length can be read from the scene alone.
let actionsByTool = {};
export function keepToolActions(templateList) {
  actionsByTool = Object.fromEntries((templateList || []).map((entry) => [entry.name, entry.actions || {}]));
}

// Give me how long one action needs to end, as its contract says (`silent_seconds`), 0 when it says nothing. Copy of `_find_action_seconds` in
// studio/server/animation_timing_service.py, which says what each part of the rule means.
export function findNeededSeconds(event, action, data) {
  const rule = action?.silent_seconds;
  if (!isRecord(rule)) {
    return 0;
  }
  const own = event.seconds ?? action.event_fields?.seconds?.default ?? 0;
  let needed = (rule.rest ?? 0) + (typeof own === "number" ? own : 0);
  if (rule.each !== undefined) {
    const thingList = event.targets?.length ? event.targets : data?.[rule.each_of] || [];
    needed += rule.each * thingList.length;
  }
  if (rule.sum_of !== undefined) {
    const [listKey, numberKey] = rule.sum_of.split("[].");
    needed += (data?.[listKey] || []).reduce((sum, item) => sum + (typeof item?.[numberKey] === "number" ? item[numberKey] : 0), 0);
  }
  return needed;
}

// Give me how long an animation with no words holds: its own `seconds` kept between 0.5 and 15, or, when it has none, as long as the actions
// of its `scene`'s tool need to end, 2 s at least.
export function findSilentSeconds(animation, scene) {
  if (hasOwnSeconds(animation)) {
    return Math.min(MAX_SILENT_SECONDS, Math.max(MIN_SILENT_SECONDS, animation.seconds));
  }
  const actions = actionsByTool[scene?.template] || {};
  const neededList = (animation.events || []).map((event) => findNeededSeconds(event, actions[event.action], scene?.data));
  return Math.min(MAX_SILENT_SECONDS, Math.max(EMPTY_ANIMATION_SECONDS, ...neededList));
}

// Give me an animation's spoken seconds, at the pace the voice speaks; a mood tag in its words is not spoken, so it is not counted.
// An animation with no words lasts as findSilentSeconds says.
export function estimateAnimationSeconds(animation, scene) {
  const wordCount = countWords(stripMoodTags(animation.words));
  return wordCount ? wordCount / WORDS_PER_SECOND : findSilentSeconds(animation, scene);
}

// Give me a scene's length in seconds: its animations and the pause after each.
export function estimateSceneSeconds(scene) {
  let seconds = 0;
  for (const animation of scene.animations) {
    seconds += estimateAnimationSeconds(animation, scene) +ANIMATION_GAP_SECONDS;
  }
  return scene.animations.length ? seconds : EMPTY_ANIMATION_SECONDS;
}

// Give me the whole video's length in seconds.
export function estimateProjectSeconds(project) {
  return project.scenes.reduce((total, scene) => total + estimateSceneSeconds(scene), 0);
}

// a tool the page calls otherwise than its code does
const TOOL_NAMES = {
  text_card: "word card", gantt: "schedule", matrix: "four corners", venn: "what they share", memory: "stack and heap", isometric: "devices in 3D",
  board_mock: "task board", transform_plane: "matrix moves the grid", svg_drawing: "drawing that moves", chalk_drawing: "chalk pictures", stage_3d: "3D models", pixel_fx: "game effects", unit_chart: "counted things",
};

// Give me a tool's name as the page shows it: "scene 3d" for "scene_3d".
export function sayToolName(name) {
  return TOOL_NAMES[name] || String(name).replace(/_/g, " ");
}

// a tool that draws two different things is called by the one its content draws, as on that thing's card
const sayCountedThings = (data) => (data?.icon === "coin" ? "tossed coins" : "counted dots");
const TOOL_NAMES_BY_CONTENT = {unit_chart: (data) => ((data?.items || []).length > 0 ? "room for things" : sayCountedThings(data))};

// Give me the name of the tool of a scene as its card, its form and the scene list show it.
export function saySceneTool(scene) {
  return TOOL_NAMES_BY_CONTENT[scene.template]?.(scene.data) ?? sayToolName(scene.template);
}

export const SHORT_TEXT_CHARS = 120;    // a tool's help is shown this long before its More button

// Give me the text without the backticks the tool contracts put round code words.
export function removeBackticks(text) {
  return String(text).replace(/`/g, "");
}

// Give me a help text in two parts, {short, rest}: the words up to its first ";" or its first 120 characters (cut at a
// word), without backticks, and the rest after them; `rest` is empty when the whole text is short.
export function splitShortText(text) {
  const plain = removeBackticks(text).trim();
  const semicolon = plain.indexOf(";");
  let end = semicolon >= 0 ? semicolon : plain.length;
  if (end > SHORT_TEXT_CHARS) {
    const lastSpace = plain.lastIndexOf(" ", SHORT_TEXT_CHARS);
    end = lastSpace > 0 ? lastSpace : SHORT_TEXT_CHARS;
  }
  if (end >= plain.length) {
    return {short: plain, rest: ""};
  }
  return {short: plain.slice(0, end).replace(/[\s,;:]+$/, ""), rest: plain.slice(end).replace(/^[\s;]+/, "")};
}

// Give me a file name's words with a capital first letter: "Young man kenji" for "young-man-kenji".
export function sayFileName(name) {
  const words = String(name).replace(/[-_]/g, " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

// Give me "1:05" for 65 seconds.
export function formatSeconds(seconds) {
  const whole = Math.round(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

export function makeSceneId(project) {
  const numberList = project.scenes.map((scene) => Number((scene.id.match(/^scene-(\d+)$/) || [])[1] || 0));
  return `scene-${Math.max(0, ...numberList) + 1}`;
}

function deepCopy(value) {
  return JSON.parse(JSON.stringify(value));
}

// Give me the animations' events of a template's example, animation by animation: [[events of animation 1], [events of animation 2], ...]. The animations of the
// example's own data count too (a move or a scenery whose field is a `animation_number`): a scene starts with every animation its data names.
export function groupExampleEvents(entry) {
  const eventsByAnimation = [];
  const starting = entry.example.starts_with;    // the actions that show the content; a tool that names none keeps them all
  for (const event of entry.example.events || []) {
    const {animation, ...rest} = event;
    // an effect written for the example's content would state something false about the person's own, so it is added on request
    if (starting && !starting.includes(rest.action)) {
      continue;
    }
    while (eventsByAnimation.length < animation) {
      eventsByAnimation.push([]);
    }
    eventsByAnimation[animation - 1].push(rest);
  }
  // an animation whose only actions were effects would stand there doing nothing
  if (starting) {
    eventsByAnimation.splice(0, eventsByAnimation.length, ...eventsByAnimation.filter((events) => events.length > 0));
  }
  const namedAnimationCount = Math.max(0, ...collectAnimationNumbers(entry.dataSchema, entry.example.data));
  while (eventsByAnimation.length < namedAnimationCount) {
    eventsByAnimation.push([]);
  }
  return eventsByAnimation.length ? eventsByAnimation : [[]];
}

// Give me a tool's example data for the project's frame (`resolution`, [width, height]): the places the tool writes for the wide frame
// are scaled to it (scaleToFrame), so a new scene in a tall project stands inside its frame.
export function copyExampleData(entry, resolution) {
  const leftOutList = entry.example.starts_with ? entry.example.starts_without || [] : [];      // a part only an action left out of the start shows (a theatre sign): it would stay unseen
  const startData = Object.fromEntries(Object.entries(entry.example.data).filter(([key]) => !leftOutList.includes(key)));
  return scaleToFrame(entry.dataSchema, deepCopy(startData), resolution);
}

// Give me a new scene drawn with one tool, filled with the tool's own example, so it shows something at once.
export function buildSceneFromTemplate(entry, sceneId, title, resolution) {
  const animations = groupExampleEvents(entry).map((events) => ({words: "", mood: "calm", events}));
  return {id: sceneId, title, template: entry.name, data: copyExampleData(entry, resolution), animations,
          avatar: {shape: "none", corner: "top-right", size: "small"}};
}

// Give me a tool's name as a scene's title: "Pie chart" for "pie_chart".
function capitaliseToolName(toolName) {
  const words = sayToolName(toolName);
  return words.charAt(0).toUpperCase() + words.slice(1);
}

// Give me the title a new scene of `entry` starts with: the tool's own name, numbered ("Pie 2") when another scene already holds it.
// The scene is marked `titleIsDefault` until the person changes the title, and the video prints no headline for it.
export function makeDefaultSceneTitle(entry, sceneList) {
  const base = entry.sceneName || (entry.example?.other_cards && entry.example.card_name) || capitaliseToolName(entry.name);
  const takenList = sceneList.map((scene) => scene.title);
  let title = base;
  for (let number = 2; takenList.includes(title); number += 1) {
    title = `${base} ${number}`;
  }
  return title;
}

// Give me the avatar a scene added after `scene` starts with: the same small circle in the same corner when `scene` has one, else none.
// A large face is the opening's: it is not carried over.
export function carryAvatar(scene) {
  const avatar = scene && scene.avatar;
  if (avatar && avatar.shape === "circle" && avatar.size !== "large") {
    return {shape: "circle", corner: avatar.corner || "top-right", size: avatar.size || "small"};
  }
  return {shape: "none", corner: "top-right", size: "small"};
}

// Give me the scene drawn with another tool: the tool's example data and actions, the scene's words and moods kept. A scene still
// named by its first tool takes the new tool's name (numbered among the scenes of `project` when it is given). With
// `keepsContent` the names and numbers go over to a tool of the same job (`look_content.js`) instead of the example; `onCarried` is told
// what went over, or null.
export function changeSceneTemplate(scene, entry, resolution, project = null, {keepsContent = false, onCarried = () => {}} = {}) {
  const exampleData = copyExampleData(entry, resolution);
  const exampleEvents = groupExampleEvents(entry);
  const carried = keepsContent ? carryContent(scene, entry, exampleData, exampleEvents) : null;
  onCarried(carried);
  const eventsByAnimation = carried ? carried.eventsByAnimation : exampleEvents;
  const lastSpokenAnimationCount = scene.animations.reduce((found, animation, at) => (animation.words.trim() !== "" ? at : found), -1) + 1;   // an old empty animation past the new tool's animations is dropped
  const animationCount = Math.max(lastSpokenAnimationCount, eventsByAnimation.length);
  const animations = [];
  for (let index = 0; index < animationCount; index += 1) {
    const oldAnimation = scene.animations[index] || {words: "", mood: "calm"};
    animations.push({words: oldAnimation.words, mood: oldAnimation.mood, events: deepCopy(eventsByAnimation[index] || [])});
  }
  const title = scene.titleIsDefault
    ? makeDefaultSceneTitle(entry, project ? project.scenes.filter((other) => other.id !== scene.id) : [])
    : scene.title;
  // a large face is the opening's: on another tool it would cover the content, so it becomes a small circle in its corner
  const avatar = scene.avatar && scene.avatar.size === "large" ? {...scene.avatar, size: "small"} : scene.avatar;
  return {...scene, title, template: entry.name, data: carried ? carried.data : exampleData, animations, ...(avatar ? {avatar} : {})};
}

// Add a scene after the one at `afterIndex`; give me the project and the new scene's place. The scene is named by its tool, takes the
// small avatar circle of the scene before it, and holds the tool's example.
export function addScene(project, entry, afterIndex) {
  const title = makeDefaultSceneTitle(entry, project.scenes);
  const scene = {...buildSceneFromTemplate(entry, makeSceneId(project), title, project.resolution), titleIsDefault: true,
                 avatar: carryAvatar(project.scenes[afterIndex])};
  const scenes = [...project.scenes];
  scenes.splice(afterIndex + 1, 0, scene);
  return {project: {...project, scenes}, index: afterIndex + 1};
}

// Add a ready-made scene (with the pictures and recordings it keeps) right after the scene at `afterIndex`; give me the
// project and the new scene's place. A file the project holds already is not listed twice. A ready-made scene that comes with
// an accent colour gives it to a project that has none; a colour the person chose is never replaced.
export function addReadyScene(project, scene, pictures, afterIndex, accent = "", music = "") {
  const held = new Set((project.pictures || []).map((picture) => picture.file));
  const scenes = [...project.scenes];
  scenes.splice(afterIndex + 1, 0, {...scene, avatar: carryAvatar(project.scenes[afterIndex])});
  const gotAccent = accent && !(project.styleColours && project.styleColours.accent);
  const colours = gotAccent ? {...(project.styleColours || {}), accent} : project.styleColours;

  const gotMusic = music && !project.music;                // a project's own music choice is never replaced

  return {project: {...project, scenes, ...(colours ? {styleColours: colours} : {}), ...(gotMusic ? {music} : {}),
                    pictures: [...(project.pictures || []), ...pictures.filter((picture) => !held.has(picture.file))]},
          index: afterIndex + 1};
}

// Add a copy of the scene at `index` right after it; give me the project and the copy's place.
export function duplicateScene(project, index) {
  const copy = {...deepCopy(project.scenes[index]), id: makeSceneId(project)};
  const scenes = [...project.scenes];
  scenes.splice(index + 1, 0, copy);
  return {project: {...project, scenes}, index: index + 1};
}

// Remove the scene at `index`; the last scene stays, a video needs one. Give me the project and the place to select.
export function deleteScene(project, index) {
  if (project.scenes.length === 1) {
    return {project, index: 0};
  }
  const scenes = project.scenes.filter((_, place) => place !== index);
  return {project: {...project, scenes}, index: Math.min(index, scenes.length - 1)};
}

// Move the scene at `index` one place up (-1) or down (+1); give me the project and the scene's new place.
export function moveScene(project, index, direction) {
  const target = index + direction;
  if (target < 0 || target >= project.scenes.length) {
    return {project, index};
  }
  const scenes = [...project.scenes];
  [scenes[index], scenes[target]] = [scenes[target], scenes[index]];
  return {project: {...project, scenes}, index: target};
}

// Move the action at `index` of an animation one place up (-1) or down (+1). The actions of one animation start one after
// another in their written order, so this is how a pause is put before the play that follows it.
export function moveEvent(animation, index, direction) {
  const target = index + direction;
  const events = animation.events || [];
  if (target < 0 || target >= events.length) {
    return animation;
  }
  const moved = [...events];
  [moved[index], moved[target]] = [moved[target], moved[index]];
  return {...animation, events: moved};
}

export const MAX_UNDO_STEPS = 30;       // how many deletes, tool changes and removes the page keeps to take back; the owner asked for at least the last one

// Give me the undo steps with `step` added last; only the newest MAX_UNDO_STEPS stay.
export function addUndoStep(stepList, step) {
  return [...stepList, step].slice(-MAX_UNDO_STEPS);
}

// Is the key pressed in a box where Ctrl+Z takes back the typing: a text box, a text area, a choice list, editable text?
export function isTypingIn(target) {
  if (!target) {
    return false;
  }
  const tag = String(target.tagName || "").toUpperCase();
  const isButtonLike = ["checkbox", "radio", "button", "submit", "range"].includes(String(target.type || "").toLowerCase());
  return Boolean(target.isContentEditable) || tag === "TEXTAREA" || tag === "SELECT" || (tag === "INPUT" && !isButtonLike);
}

// Is the project after a change the same as before it? A button that finds nothing to change gives back what it got.
export function isSameProject(before, after) {
  return JSON.stringify(before) === JSON.stringify(after);
}

// Give me the changed scene called by the kind it has now ("Quiz"), numbered among the scenes of `sceneList`, when its tool names a scene by its kind,
// the kind changed and the person gave the scene no name; else the scene as it is.
export function followKindTitle(entry, sceneList, before, changed) {
  const kind = changed.data?.kind;
  if (!changed.titleIsDefault || !entry?.example?.by_kind?.[kind] || before.data?.kind === kind || before.template !== changed.template) {
    return changed;
  }
  const kindEntry = {...entry, sceneName: entry.dataSchema.properties.kind.enum_titles[kind]};
  return {...changed, title: makeDefaultSceneTitle(kindEntry, sceneList.filter((scene) => scene.id !== changed.id))};
}

export function replaceScene(project, index, scene) {
  const scenes = [...project.scenes];
  scenes[index] = scene;
  return {...project, scenes};
}

export function addAnimation(scene) {
  return {...scene, animations: [...scene.animations, {words: "", mood: "calm", events: []}]};
}

export function removeAnimation(scene, animationIndex) {
  if (scene.animations.length === 1) {
    return scene;
  }
  return {...scene, animations: scene.animations.filter((_, place) => place !== animationIndex)};
}

export function replaceAnimation(scene, animationIndex, animation) {
  const animations = [...scene.animations];
  animations[animationIndex] = animation;
  return {...scene, animations};
}

// Give me the scene with the model's draft sentences put into its animations, one each; a sentence whose animation is gone (the
// owner removed it after the draft was written) is left out, so no animation appears with no mood and no actions.
export function applyDraftWords(scene, draft) {
  return {...scene, animations: scene.animations.map((animation, index) => (index < draft.length ? {...animation, words: draft[index]} : animation))};
}

const PLAIN_ID_PATH =/^[A-Za-z_]\w*(\[\]|\{\})?(\.{1,2}[A-Za-z_]\w*(\[\]|\{\})?)*$/;

// Is the id path one this page can read from the data? The tools' contracts also describe some ids in words ("stop
// numbers, 1 to the number of stops"), which no data holds.
export function isReadableIdPath(idPath) {
  const path = idPath.split(":")[0];
  const [pairPath, ...pairRest] = path.split("->");
  if (pairRest.length > 0) {
    return pairRest.length === 1 && PLAIN_ID_PATH.test(pairPath) && /^[A-Za-z_]\w*$/.test(pairRest[0]);
  }
  return PLAIN_ID_PATH.test(path.split("|")[0]) && (path.split("|").length < 2 || /^[A-Za-z_]\w*$/.test(path.split("|")[1]));
}

// Give me the ids an id path names in a scene's data: "slices[].id" gives every slice's id, "edges[].from->to" every
// edge as "from->to", "exchanges[].id.request|response" each id with ".request" and ".response", "cells[].id:chart|plot"
// the cells' ids (a later step is named `<id>:2`), "root..id" every id below the root at any depth and "quadrants{}"
// the names of an object's entries.
export function collectIds(data, idPath) {
  const path = idPath.split(":")[0];
  if (path.includes("->")) {
    const [parentPath, ends] = [path.slice(0, path.lastIndexOf(".")), path.slice(path.lastIndexOf(".") + 1)];
    const [fromKey, toKey] = ends.split("->");
    return collectValues(data, parentPath).map((edge) => `${edge[fromKey]}->${edge[toKey]}`);
  }
  if (path.includes("|")) {
    const cut = path.lastIndexOf(".");
    const suffixList = path.slice(cut + 1).split("|");
    return collectIds(data, path.slice(0, cut)).flatMap((id) => suffixList.map((suffix) => `${id}.${suffix}`));
  }
  return collectValues(data, path).filter((value) => typeof value === "string" || typeof value === "number");
}

// Give me the values at a path of the data: "a[].b" every b of every entry of the list a.
function collectValues(data, path) {
  if (path.includes("..")) {
    const [startPath, key] = path.split("..");
    const found = [];
    const walk = (value) => {
      if (value && typeof value === "object") {
        if (Array.isArray(value)) {
          value.forEach(walk);
        } else {
          Object.entries(value).forEach(([name, child]) => (name === key ? found.push(child) : walk(child)));
        }
      }
    };
    walk(collectValues(data, startPath)[0]);
    return found;
  }
  let valueList = [data];
  for (const part of path.split(".")) {
    if (part.endsWith("{}")) {
      valueList = valueList.flatMap((value) => {
        const child = value && typeof value === "object" ? value[part.slice(0, -2)] : undefined;
        return child && typeof child === "object" ? Object.keys(child) : [];
      });
      continue;
    }
    const isList = part.endsWith("[]");
    const key = isList ? part.slice(0, -2) : part;
    const nextList = [];
    for (const value of valueList) {
      const child = value && typeof value === "object" ? value[key] : undefined;
      if (child === undefined) {
        continue;
      }
      if (isList && Array.isArray(child)) {
        nextList.push(...child);
      } else if (!isList) {
        nextList.push(child);
      }
    }
    valueList = nextList;
  }
  return valueList;
}

// Give me the targets a typed line holds: a number stays a number, `null` stays null, anything else stays text.
export function parseTargetText(text) {
  return text.split(",").map((part) => part.trim()).filter(Boolean).map((part) => {
    if (part === "null") {
      return null;
    }
    return /^-?\d+(\.\d+)?$/.test(part) ? Number(part) : part;
  });
}

// Give me the targets as the typed line shows them, a null as the word null.
export function formatTargetText(value) {
  return (value || []).map((part) => (part === null ? "null" : String(part))).join(", ");
}

// Give me every id the scene's data holds that an action can name, each with the kind of thing it names.
export function collectSceneTargets(entry, data) {
  const targetList = [];
  for (const [kind, idPath] of Object.entries(entry.ids || {})) {
    if (!isReadableIdPath(idPath)) {
      continue;
    }
    for (const id of collectIds(data, idPath)) {
      targetList.push({id: String(id), kind});
    }
  }
  return targetList;
}

// Give me `base` when no id in the list uses it, else `base2`, `base3`, and so on.
export function makeFreeId(usedIdList, base) {
  const usedSet = new Set(usedIdList.map(String));
  if (!usedSet.has(base)) {
    return base;
  }
  let number = 2;
  while (usedSet.has(`${base}${number}`)) {
    number += 1;
  }
  return `${base}${number}`;
}

// Give me the scene's events with `change` applied to each target of every event `isAffected` accepts (every event when
// it is left out); an event left with no target is dropped, one that named none stays.
export function changeEventTargets(scene, change, isAffected = () => true) {
  const animationList = scene.animations.map((animation) => {
    const eventList = [];
    for (const event of animation.events || []) {
      if (!Array.isArray(event.targets) || !isAffected(event)) {
        eventList.push(event);
        continue;
      }
      const targetList = event.targets.map(change).filter((target) => target !== undefined);
      if (targetList.length > 0 || event.targets.length === 0) {
        eventList.push({...event, targets: targetList});
      }
    }
    return {...animation, events: eventList};
  });
  return {...scene, animations: animationList};
}

// What a tool's form reads from the tool's contract: the actions of the card's kind, the list ids a rename must follow,
// what an action's targets text asks for, and a field's help.

const KIND_IN_TEXT = /^(\w+):/;                // a contract writes `quote: the author appears` for an action of the quote kind
const LIST_ID_PATH = /^(\w+)\[\]\.(\w+)$/;     // `phrases[].id`: the `id` of every item of the list `phrases`
const PLAIN_LIST_PATH = /^(\w+)\[\]$/;         // `branches[]`: every value of the list `branches`, a list of plain texts

// Give me {listKey, idKey} for an id path that names the ids of a list's items: `phrases[].id` has the key `id`, `branches[]` (a list
// of plain values, each its own id) has none (`idKey` is null); null for any other path.
function readListIdPath(idPath) {
  const keyed = LIST_ID_PATH.exec(String(idPath));
  if (keyed) {
    return {listKey: keyed[1], idKey: keyed[2]};
  }
  const plain = PLAIN_LIST_PATH.exec(String(idPath));
  return plain ? {listKey: plain[1], idKey: null} : null;
}

// Give me the id an item of such a list holds: the item itself for a plain list, the value of its key for a record, nothing for any
// other item (a missing value, a pair).
function readItemId(item, idKey) {
  if (idKey === null) {
    return item;
  }
  return isPlainRecord(item) ? item[idKey] : undefined;
}

// Does some box of the schema, at any depth, choose from the list at `idPath`?
// Does the box hold an id of the list at `idPath`: chosen from it, or a fixed name offered while the list holds it (`held_by`: a host of the cast)?
function namesList(box, idPath) {
  return readChoicePaths(box).includes(idPath) || box?.held_by === idPath;
}

function isChosenFrom(schema, idPath) {
  if (Array.isArray(schema)) {
    return schema.some((part) => isChosenFrom(part, idPath));
  }
  if (!isPlainRecord(schema)) {
    return false;
  }
  return namesList(schema, idPath) || Object.values(schema).some((part) => isChosenFrom(part, idPath));
}

// Does the content hold what an action's `needs_data` asks for? A text names a part the content must hold (the hash table's `resize`);
// a record names parts that must have one value (the layer stack's `send` needs `{"pair": true}`: two stacks). With no content yet, or
// no such key, it does.
function isNeededDataHeld(needed, data) {
  if (data === undefined) {
    return true;
  }
  if (typeof needed === "string") {
    return (data || {})[needed] !== undefined;
  }
  return !isPlainRecord(needed) || Object.entries(needed).every(([key, value]) => (data || {})[key] === value);
}

// Does the scene play the tool's only action already, one that names no thing (a memorial's "remember")? A second one would do the same again.
export function isOnlyActionTaken(entry, data, animationList) {
  const [onlyName, ...otherList] = listOfferedActions(entry, data);
  return onlyName !== undefined && otherList.length === 0 && describeTargetNeed(entry.actions[onlyName].targets) === "none"
    && animationList.some((animation) => (animation.events || []).some((event) => event.action === onlyName));
}

// Give me the action "+ Action" adds, {action, target?}, or null when the scene plays all there is. A tool whose actions are steps done once
// (`plays_once`: a dive's fall) gives its next step that is not there yet, a step on a thing once for each thing; a step that is played
// "alone" (the dive's rise) is never added beside others. Any other tool gives its first action, but one that names nothing (Show the list) only once.
export function findNextAction(entry, data, animationList) {
  const nameList = listOfferedActions(entry, data);
  if (!nameList.some((name) => entry.actions[name].plays_once)) {
    const isPlayed = (name) => describeTargetNeed(entry.actions[name].targets) === "none" && animationList.some((animation) => (animation.events || []).some((event) => event.action === name));
    return nameList.length === 0 || isOnlyActionTaken(entry, data, animationList) ? null : {action: nameList.find((name) => !isPlayed(name)) ?? nameList[0]};
  }
  const isAlone = (name) => entry.actions[name]?.plays_once === "alone";
  const eventList = animationList.flatMap((animation) => animation.events || []);
  if (eventList.some((event) => isAlone(event.action))) {
    return null;
  }
  for (const action of nameList.filter((name) => !isAlone(name))) {
    const playedList = eventList.filter((event) => event.action === action);
    if (describeTargetNeed(entry.actions[action].targets) === "none") {
      if (playedList.length === 0) {
        return {action};
      }
      continue;
    }
    const playedSet = new Set(playedList.flatMap((event) => (event.targets || []).map(String)));
    const target = listActionTargetIds(entry, action, data).find((id) => !playedSet.has(String(id)));
    if (target !== undefined) {
      return {action, target};
    }
  }
  return null;
}

// Give me the names of the actions the tool offers for its content: an action whose `needs_data` names a part of the content (the hash
// table's `resize`) or a value of one (the layer stack's `send`, only for two stacks) only while the content holds it; and, with a
// `kind` in the content (or the field the content's `kind_field` names: a funnel's `shape`) whose values the contract's action texts
// name (`quote:`) or whose own `for_kinds` list names (`["stack"]`), the actions of that kind and the ones that name no kind; otherwise
// every action. With no content yet, every action.
export function listOfferedActions(entry, data) {
  const nameList = Object.keys(entry.actions || {}).filter((name) => isNeededDataHeld(entry.actions[name].needs_data, data));
  const kindKey = (entry.dataSchema || {}).kind_field || "kind";
  const kindList = (((entry.dataSchema || {}).properties || {})[kindKey] || {}).enum || [];
  const isKindNeeded = ((entry.dataSchema || {}).required || []).includes(kindKey);
  const chosenKind = (data || {})[kindKey] ?? (data === undefined || isKindNeeded ? undefined : kindList[0]);     // a kind that may be left out is then the first (a plane)
  if (!kindList.includes(chosenKind)) {
    return nameList;
  }
  return nameList.filter((name) => {
    const forKindList = entry.actions[name].for_kinds;
    if (Array.isArray(forKindList) && !forKindList.includes(chosenKind)) {
      return false;
    }
    const named = KIND_IN_TEXT.exec(String(entry.actions[name].does || ""));
    return !named || !kindList.includes(named[1]) || named[1] === chosenKind;
  });
}

// Give me the scene without the events whose action its content's kind does not offer.
export function dropUnofferedEvents(entry, scene) {
  const offeredSet = new Set(listOfferedActions(entry, scene.data));
  const isUnoffered = (event) => Object.hasOwn(entry.actions || {}, event.action) && !offeredSet.has(event.action);
  if (!scene.animations.some((animation) => (animation.events || []).some(isUnoffered))) {
    return scene;
  }
  return {...scene, animations: scene.animations.map((animation) => ({...animation, events: (animation.events || []).filter((event) => !isUnoffered(event))}))};
}

// Does some action's choice of cells (`target_cells`) take its rows or its columns from the list at `idPath`?
function isChosenByCells(entry, idPath) {
  return Object.keys(entry.actions || {}).some((name) => {
    const cells = findTargetCells(entry, name);
    return cells !== null && (cells.rows === idPath || cells.columns === idPath);
  });
}

// Give me the {oldId, newId, idPath} of the one id that differs between the old and the new data when the tool names its ids by a path
// through lists inside lists (`frames[].slots[].id`) or at any depth below a part (`centre..id`): the ids read from the same path
// are the same number, exactly one differs and neither the old id nor the new one is held twice; else null. A path that names ids by
// their ends (`a->b`), their steps (`:`), their suffixes (`|`) or the names of an object's entries (`{}`) names no id typed in a box.
function findRenamedNestedId(idPath, oldData, newData) {
  if (!isReadableIdPath(idPath) || /->|\||:|\{\}/.test(idPath)) {
    return null;
  }
  const oldList = collectIds(oldData, idPath);
  const newList = collectIds(newData, idPath);
  const changedList = oldList.map((_, place) => place).filter((place) => oldList[place] !== newList[place]);
  if (oldList.length !== newList.length || changedList.length !== 1) {
    return null;
  }
  const oldId = oldList[changedList[0]];
  const newId = newList[changedList[0]];
  const isOnceHeld = typeof oldId === "string" && typeof newId === "string"
    && oldList.filter((id) => id === oldId).length === 1 && newList.filter((id) => id === newId).length === 1;
  return isOnceHeld ? {oldId, newId, idPath} : null;
}

// Is the value one an id can be: a text, or a number (a period named 2020)?
function isIdValue(value) {
  return typeof value === "string" || typeof value === "number";
}

// Does the box that holds the ids of a list's items take a number as well as a text (a period's name: 2000 or "Start")? Only then is a number an id.
function isNumberIdBox(entry, named) {
  const field = ((((entry.dataSchema || {}).properties || {})[named.listKey] || {}).items || {}).properties?.[named.idKey];
  return isPlainRecord(field) && [field.type].flat().includes("number");
}

// Give me the {oldId, newId} of the one list item whose id differs between the old and the new data, when the tool
// names its ids as `list[].id` (or `list[]` for a list of plain values, only when some box names its values: a list no box
// names holds no id of the content), no other item changed, no other item held the old id and none holds
// the new one; else null.
function findRenamedId(entry, oldData, newData) {
  for (const idPath of Object.values(entry.ids || {})) {
    const named = readListIdPath(idPath);
    if (!named) {
      const renamedInside = findRenamedNestedId(idPath, oldData, newData);
      if (renamedInside) {
        return renamedInside;
      }
      continue;
    }
    if (named.idKey === null && !isChosenFrom(entry.dataSchema, idPath) && !isChosenByCells(entry, idPath)) {
      continue;
    }
    const {listKey, idKey} = named;
    const oldList = (oldData || {})[listKey];
    const newList = (newData || {})[listKey];
    if (!Array.isArray(oldList) || !Array.isArray(newList) || oldList.length !== newList.length) {
      continue;
    }
    const idOf = (item) => readItemId(item, idKey);
    const changedList = oldList.map((_, place) => place).filter((place) => idOf(oldList[place]) !== idOf(newList[place]));
    if (changedList.length !== 1) {
      continue;
    }
    const oldId = idOf(oldList[changedList[0]]);
    const newId = idOf(newList[changedList[0]]);
    const isId = (id) => typeof id === "string" || (typeof id === "number" && isNumberIdBox(entry, named));
    const isOnceHeld = isId(oldId) && isId(newId)
      && oldList.filter((item) => idOf(item) === oldId).length === 1 && newList.filter((item) => idOf(item) === newId).length === 1;
    if (isOnceHeld) {
      return {oldId, newId, idPath};
    }
  }
  return null;
}

// Give me the data with the renamed id put in every box that is a choice from the renamed list (a box whose `choose_from` is
// the list's id path: an arrow's ends, a line's speaker, a task's waits), found at any depth by the schema.
function followRenamedChoice(schema, value, renamed) {
  if (!schema) {
    return value;
  }
  if (Array.isArray(value) && isPlainRecord(schema.items)) {            // a list of choices (a move's objects), or a list of boxes
    return value.map((item) => followRenamedChoice(schema.items, item, renamed));
  }
  if (namesList(schema, renamed.idPath)) {
    return isIdValue(value) && String(value) === String(renamed.oldId) ? renamed.newId : value;
  }
  if (schema.keys_from === renamed.idPath && isPlainRecord(value)) {     // a map whose keys are the list's ids (a period's values): the renamed id's number keeps its place
    const [oldKey, newKey] = [String(renamed.oldId), String(renamed.newId)];
    return Object.hasOwn(value, oldKey) && !Object.hasOwn(value, newKey)
      ? Object.fromEntries(Object.entries(value).map(([key, number]) => [key === oldKey ? newKey : key, number])) : value;
  }
  if (schema.type === "object" && isPlainRecord(value)) {
    const followed = {...value};
    for (const [key, child] of Object.entries(schema.properties || {})) {
      if (followed[key] !== undefined) {
        followed[key] = followRenamedChoice(child, followed[key], renamed);
      }
    }
    return followed;
  }
  return value;
}

function isPlainRecord(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

// Give me the name of an arrow's parts with the renamed id put in its ends: "start->check" renamed check to decide is
// "start->decide". A tool names its arrows so when an id path is `list[].from->to` and both ends are choices from the renamed
// list; any other target is left as it is.
function findArrowRenamer(entry, renamed) {
  const pairPath = Object.values(entry.ids || {}).map((path) => /^(\w+)\[\]\.(\w+)->(\w+)$/.exec(path)).find(Boolean);
  const endSchemaList = pairPath ? [pairPath[2], pairPath[3]].map((key) => ((((entry.dataSchema || {}).properties || {})[pairPath[1]] || {}).items || {}).properties?.[key]) : [];
  if (endSchemaList.length === 0 || !endSchemaList.every((end) => end && readChoicePaths(end).includes(renamed.idPath))) {
    return (target) => target;
  }
  return (target) => {
    const parts = typeof target === "string" ? target.split("->") : [];
    return parts.length === 2 ? parts.map((part) => (part === String(renamed.oldId) ? renamed.newId : part)).join("->") : target;
  };
}

// Give me the function that puts the renamed id in a card's name ("order.request" renamed order to buy is "buy.request"): a tool names its
// cards so when an id path is the renamed list's id path and a dot and the suffixes (`exchanges[].id.request|response`); any other target,
// another exchange's card or another suffix included, is left as it is.
function findSuffixRenamer(entry, renamed) {
  const suffixList = Object.values(entry.ids || {}).filter((path) => path.includes("|") && path.slice(0, path.lastIndexOf(".")) === renamed.idPath)
    .flatMap((path) => path.slice(path.lastIndexOf(".") + 1).split("|"));
  return (target) => {
    const suffix = suffixList.find((word) => target === `${renamed.oldId}.${word}`);
    return suffix === undefined ? target : `${renamed.newId}.${suffix}`;
  };
}

// Does some box of the schema, at any depth, hold a map whose keys follow a list (`keys_from`)?
function holdsMapKeys(schema) {
  if (Array.isArray(schema)) {
    return schema.some(holdsMapKeys);
  }
  return isPlainRecord(schema) && (typeof schema.keys_from === "string" || Object.values(schema).some(holdsMapKeys));
}

// Give me the map at a box that follows a list (`keys_from: "items[].id"`): one number for each id the list holds now, in the list's order, a
// number already there kept and a new id given 0; an id the list no longer holds loses its number. A list the content does not hold (not
// yet) leaves the map as it is.
function fitMapOf(schema, map, root) {
  const named = readListIdPath(schema.keys_from);
  const list = named ? (root || {})[named.listKey] : undefined;
  if (!Array.isArray(list)) {
    return map;
  }
  const idList = list.map((item) => readItemId(item, named.idKey)).filter(isIdValue).map(String);
  return Object.fromEntries(idList.map((id) => [id, Object.hasOwn(map, id) ? map[id] : 0]));
}

function fitMapKeysAt(schema, value, root) {
  if (!isPlainRecord(schema)) {
    return value;
  }
  if (Array.isArray(value) && isPlainRecord(schema.items)) {
    return value.map((item) => fitMapKeysAt(schema.items, item, root));
  }
  if (!isPlainRecord(value) || schema.type !== "object") {
    return value;
  }
  if (typeof schema.keys_from === "string") {
    return fitMapOf(schema, value, root);
  }
  const fitted = {...value};
  for (const [key, child] of Object.entries(schema.properties || {})) {
    if (fitted[key] !== undefined) {
      fitted[key] = fitMapKeysAt(child, fitted[key], root);
    }
  }
  return fitted;
}

// Give me the content with every map that follows a list (`keys_from`: a racing period's values, one number for each thing that races) fitted to
// that list: a new thing has a 0 in each period, a removed one loses its numbers. A schema with no such map gives the content back as it is.
export function fitMapKeys(schema, data) {
  return holdsMapKeys(schema) ? fitMapKeysAt(schema, data, data) : data;
}

// Give me the content after a list that another list copies (`copies_into: "resize.entries"`: the keys of a hash table, copied into the
// table it grows to) was changed: a key the list gained is added to the other list, in the same bucket or the last one the other table
// has, a key it lost is removed from it, and one key renamed is renamed there too, so the grown table never lacks a key the table has.
// A content whose copying list was not changed, or whose other list is not there (a table that does not grow), is given back as it is.
function followCopiedLists(schema, oldData, newData) {
  if (!isPlainRecord(schema) || !isPlainRecord(oldData) || !isPlainRecord(newData)) {
    return newData;
  }
  let followed = newData;
  for (const [key, field] of Object.entries(schema.properties || {})) {
    const [containerKey, listKey] = typeof field.copies_into === "string" ? field.copies_into.split(".") : [];
    const container = containerKey === undefined ? undefined : followed[containerKey];
    if (!Array.isArray(oldData[key]) || !Array.isArray(followed[key]) || !isPlainRecord(container) || !Array.isArray(container[listKey])) {
      continue;
    }
    const keyOf = (pair) => String(Array.isArray(pair) ? pair[0] : pair);
    const oldKeyList = oldData[key].map(keyOf);
    const newKeyList = followed[key].map(keyOf);
    const lostList = oldKeyList.filter((name) => !newKeyList.includes(name));
    const gainedList = followed[key].filter((pair) => !oldKeyList.includes(keyOf(pair)));
    if (lostList.length === 0 && gainedList.length === 0) {
      continue;
    }
    const isRename = lostList.length === 1 && gainedList.length === 1;
    const lastBucket = typeof container.buckets === "number" ? container.buckets - 1 : undefined;
    let copy = container[listKey];
    if (isRename) {
      copy = copy.map((pair) => (keyOf(pair) === lostList[0] ? [gainedList[0][0], ...pair.slice(1)] : pair));
    } else {
      copy = copy.filter((pair) => !lostList.includes(keyOf(pair)));
    }
    for (const pair of gainedList) {
      if (!copy.some((held) => keyOf(held) === keyOf(pair))) {
        const bucket = Array.isArray(pair) && typeof pair[1] === "number" ? Math.min(pair[1], lastBucket ?? pair[1]) : 0;
        copy = [...copy, [pair[0], bucket]];
      }
    }
    followed = {...followed, [containerKey]: {...container, [listKey]: copy}};
  }
  return followed;
}

// Give me the id paths of the tool a removed or added item can be told by: the readable ones that name ids by their own values (not a
// step `:`, which no data holds).
function listPlainIdPaths(entry) {
  return Object.values(entry.ids || {}).filter((path) => isReadableIdPath(path) && !path.includes(":"));
}

// Give me every id path the schema's boxes choose from, at any depth.
function collectChoicePaths(schema, found = new Set()) {
  if (Array.isArray(schema)) {
    schema.forEach((part) => collectChoicePaths(part, found));
  } else if (isPlainRecord(schema)) {
    readChoicePaths(schema).forEach((path) => found.add(path));
    Object.values(schema).forEach((part) => collectChoicePaths(part, found));
  }
  return found;
}

// Give me the ids, by id path, that the old content held and the new one lost: a path counts only when its new content holds fewer
// ids than the old (an item was removed; a rename that made two ids equal removed nothing).
function findRemovedIds(entry, oldData, data) {
  const removedMap = new Map();
  const pathList = new Set([...listPlainIdPaths(entry), ...[...collectChoicePaths(entry.dataSchema)].filter(isReadableIdPath)]);
  for (const idPath of pathList) {
    const [oldList, newList] = [oldData, data].map((content) => collectIds(content, idPath).map(String));
    const newSet = new Set(newList);
    const lostList = oldList.filter((id) => !newSet.has(id));
    // a shorter list lost its missing ids; so did a longer list none of whose ids is left (the tool's example replaced
    // by the person's own boxes: its actions kept naming "start (missing)"). A list of the same length whose ids all
    // changed may be renames in progress, so its names stay in the actions
    const isReplacedByLonger = newList.length > oldList.length && lostList.length === oldList.length;
    if ((newList.length < oldList.length || isReplacedByLonger) && lostList.length > 0) {
      removedMap.set(idPath, new Set(lostList));
    }
  }
  return removedMap;
}

// Give me the names of the content's own parts (the game cabinet's `phone`) that the old content held, the new one lost and an action
// names by that very name (`fixed_targets`).
function findRemovedParts(entry, oldData, data) {
  const nameList = Object.keys(entry.actions || {}).flatMap((name) => listFixedTargets(entry, name)).map(String);
  const isPart = (name) => Object.hasOwn(entry.dataSchema?.properties || {}, name);
  return new Set(nameList.filter((name) => isPart(name) && oldData?.[name] !== undefined && data?.[name] === undefined));
}

// Does a box name something that was removed: an id it chooses from a list (`choose_from`, or `held_by` for fixed names a list holds: a
// host of the cast), or a part of the content by its name (a mark on the phone)?
function isRemovedChoice(field, value, removedMap, partSet) {
  if (!isIdValue(value) || !isPlainRecord(field)) {
    return false;
  }
  return [...readChoicePaths(field), field.held_by].some((path) => removedMap.get(path)?.has(String(value)))
    || (Array.isArray(field.enum) && field.enum.includes(value) && partSet.has(String(value)));
}

// Give me the content without the list items (at any depth, found by the schema) whose box names something removed: a route whose end was
// removed, a plain list's value that names a removed id, a step of a host who left. A box of fixed names that may be left out (where
// another host looks) only loses its value.
function dropRemovedChoosers(schema, value, removedMap, partSet) {
  if (Array.isArray(value) && isPlainRecord(schema?.items)) {
    const itemSchema = schema.items;
    const isNeeded = (key, item) => (itemSchema.required || []).includes(key) || pickFieldsForValue(itemSchema, item).requiredKeySet.has(key);     // a close shot needs its host
    const listGoneFields = (item) => (isPlainRecord(item)
      ? Object.entries(itemSchema.properties || {}).filter(([key, field]) => isRemovedChoice(field, item[key], removedMap, partSet)) : []);
    const isLeftWhole = (item) => listGoneFields(item).every(([key, field]) => typeof field.held_by === "string" && !isNeeded(key, item));
    // an item that needs a number of chosen ids at least (a thing's circles, a triangle's three corners) goes when a removal leaves it fewer
    const isEmptied = (item, before) => isPlainRecord(before) && Object.keys(before).some((key) => Array.isArray(before[key]) && item[key]?.length < before[key].length
      && item[key].length < (itemSchema.properties?.[key]?.minItems ?? 0) && (isNeeded(key, before) || item[key].length > 0));
    return value.filter((item) => !isRemovedChoice(itemSchema, item, removedMap, partSet) && isLeftWhole(item))
      .flatMap((item) => {
        const goneKeyList = listGoneFields(item).map(([key]) => key);
        const kept = goneKeyList.length === 0 ? item : Object.fromEntries(Object.entries(item).filter(([key]) => !goneKeyList.includes(key)));
        const left = dropRemovedChoosers(itemSchema, kept, removedMap, partSet);
        return isEmptied(left, item) ? [] : [left];
      });
  }
  if (isPlainRecord(schema) && isPlainRecord(value)) {
    const kept = {...value};
    for (const [key, field] of Object.entries(schema.properties || {})) {
      if (kept[key] !== undefined) {
        kept[key] = dropRemovedChoosers(field, kept[key], removedMap, partSet);
      }
    }
    return kept;
  }
  return value;
}

// Give me the event with each of its settings that names something removed (the host who raises a hologram) set to what the setting starts
// with, or taken away when it may be left out.
function followRemovedSettings(entry, event, data, removedMap, partSet) {
  const goneList = listEventFields(entry, event.action).filter(({key, schema}) => isRemovedChoice(schema, event[key], removedMap, partSet));
  const followed = {...event};
  for (const {key, schema} of goneList) {
    if (schema.required === true) {
      followed[key] = startEventField(entry, data, schema);
    } else {
      delete followed[key];
    }
  }
  return goneList.length === 0 ? event : followed;
}

// Give me, for each lost id, the id of the thing that stands in its place: the next one of its list that is still there, else the one before it.
function findHeirs(oldData, data, removedMap) {
  return new Map([...removedMap].flatMap(([idPath, lostSet]) => {
    const oldList = collectIds(oldData, idPath);
    const heldSet = new Set(collectIds(data, idPath).map(String));
    return [...lostSet].flatMap((id) => {
      const at = oldList.findIndex((one) => String(one) === id);
      const heir = [...oldList.slice(at + 1), ...oldList.slice(0, at).reverse()].find((one) => heldSet.has(String(one)));
      return heir === undefined ? [] : [[id, heir]];
    });
  }));
}

// Give me the content in which a list that may not be so short (a flow picture needs one flow) has its lost items back, each with the thing that
// stands in the removed one's place; `full` is the content before they went. What would then join a thing to itself, or two things twice, stays away.
function refillNeededLists(schema, full, data, removedMap) {
  const heirMap = findHeirs(full.before, data, removedMap);
  return Object.entries(schema?.properties || {}).reduce((filled, [listKey, field]) => {
    const [oldList, list] = [full.after?.[listKey], filled?.[listKey]];
    if (!Array.isArray(oldList) || !Array.isArray(list) || oldList.length < (field.minItems ?? 0) || list.length >= (field.minItems ?? 0)) {
      return filled;
    }
    const boxList = Object.entries(field.items?.properties || {}).filter(([, box]) => readChoicePaths(box).length > 0);
    const seenSet = new Set();
    const isNew = (item) => {
      const chosenList = boxList.map(([key]) => String(item[key]));
      const isOwn = new Set(chosenList).size === chosenList.length && !seenSet.has(chosenList.join("->"));
      seenSet.add(chosenList.join("->"));
      return isOwn;
    };
    const refilled = boxList.length === 0 ? [] : oldList.map((item) => boxList.reduce((held, [key, box]) => (
      isRemovedChoice(box, item[key], removedMap, new Set()) && heirMap.has(String(item[key])) ? {...held, [key]: heirMap.get(String(item[key]))} : held), item)).filter(isNew);
    return refilled.length < field.minItems ? filled : {...filled, [listKey]: refilled};
  }, data);
}

const countEvents = (animationList) => animationList.reduce((count, animation) => count + (animation.events || []).length, 0);

// Give me the scene with the ids its old content held and the new one lost taken out of every action's targets (an action left with no
// target is removed), and the content without the items that chose a lost id (a route whose end is gone, and what chose that route).
// A scene that would then do nothing at all does what it did with the thing that stands in the removed one's place.
function followRemovedIds(entry, scene, data) {
  if (scene.data === undefined || scene.data === null) {
    return {...scene, data};
  }
  let current = data;
  const partSet = findRemovedParts(entry, scene.data, data);
  for (let round = 0; round < 8; round += 1) {
    const removedMap = findRemovedIds(entry, scene.data, current);
    const next = removedMap.size === 0 && partSet.size === 0 ? current : dropRemovedChoosers(entry.dataSchema, current, removedMap, partSet);
    if (JSON.stringify(next) === JSON.stringify(current)) {
      break;
    }
    current = next;
  }
  current = refillNeededLists(entry.dataSchema, {before: scene.data, after: data}, current, findRemovedIds(entry, scene.data, current));
  const lostMap = findRemovedIds(entry, scene.data, current);
  const lostSet = new Set([...partSet, ...[...lostMap.values()].flatMap((idSet) => [...idSet])]);
  if (lostSet.size === 0) {
    return {...scene, data: current};
  }
  const heldSet = new Set(Object.values(entry.ids || {}).filter(isReadableIdPath).flatMap((idPath) => collectIds(current, idPath).map(String)));
  const isGone = (id) => lostSet.has(String(id)) && !heldSet.has(String(id));
  // an action whose box for a removed name may not be left empty (a bar to set, a task to delay) goes whole: its other values
  // (the 35, the 2 days) mean nothing without the name
  const needsGone = (event) => Array.isArray(event.targets) && listTargetSlots(entry, event.action, current)
    .some((slot, place) => readSlotKind(slot) === "ids" && slot.optional === undefined && isGone(event.targets[place]));
  // a place on the way that went (the layer a packet stops at, `goes_beside`) is the one beside it now: left empty, the packet ran on to the bottom
  const besideMap = findHeirs(scene.data, current, lostMap);
  const goBeside = (event) => {
    const slotList = entry.actions?.[event.action]?.target_slots || [];
    const targets = (event.targets || []).map((target, place) => (slotList[place]?.goes_beside && isGone(target) ? besideMap.get(String(target)) ?? target : target));
    return targets.some((target, place) => target !== event.targets[place]) ? {...event, targets} : event;
  };
  const kept = {...scene, data: current,
                animations: scene.animations.map((animation) => (animation.events === undefined ? animation
                  : {...animation, events: animation.events.map(goBeside).filter((event) => !needsGone(event))
                    .map((event) => followRemovedSettings(entry, event, current, lostMap, partSet))}))};
  const followed = changeEventTargets(kept, (target) => (isGone(target) ? undefined : target));
  // an action the removal left with fewer targets than it needs (a compare of two points, now one) goes too
  const untouchedSet = new Set(scene.animations.flatMap((animation) => animation.events || []));
  const isTooFew = (event) => !untouchedSet.has(event) && Array.isArray(event.targets)
    && event.targets.length < (entry.actions?.[event.action]?.min_targets ?? 0);
  const left = {...followed, animations: followed.animations.map((animation) => ({...animation, events: (animation.events || []).filter((event) => !isTooFew(event))}))};
  if (countEvents(left.animations) > 0 || countEvents(scene.animations) === 0) {
    return left;
  }
  const heirMap = findHeirs(scene.data, current, lostMap);
  return changeEventTargets({...scene, data: current}, (target) => (isGone(target) ? heirMap.get(String(target)) : target));
}

// Give me the scene with a changed arrow named in every action by its new ends: an id path `edges[].from->to` names each arrow by the two
// boxes it joins, so changing an end of one arrow (the list keeps its length) changes its id, and the actions that named it follow.
function followChangedArrowIds(entry, scene, data) {
  const renameMap = new Map();
  for (const idPath of Object.values(entry.ids || {})) {
    const named = /^(\w+)\[\]\.(\w+)->(\w+)$/.exec(idPath);
    const [oldList, newList] = named ? [scene.data, data].map((content) => (content || {})[named[1]]) : [];
    if (!named || !Array.isArray(oldList) || !Array.isArray(newList) || oldList.length !== newList.length) {
      continue;
    }
    const idOf = (item) => (isPlainRecord(item) && isIdValue(item[named[2]]) && isIdValue(item[named[3]]) ? `${item[named[2]]}->${item[named[3]]}` : undefined);
    const oldIdList = oldList.map(idOf);
    oldIdList.forEach((oldId, place) => {
      const newId = idOf(newList[place]);
      const isElsewhere = newList.some((item) => idOf(item) === oldId);      // the arrow is there still, at another place of the list
      if (oldId !== undefined && newId !== undefined && newId !== oldId && !isElsewhere && oldIdList.filter((id) => id === oldId).length === 1) {
        renameMap.set(oldId, newId);
      }
    });
  }
  return renameMap.size === 0 ? scene : changeEventTargets(scene, (target) => renameMap.get(String(target)) ?? target);
}

// Give me the ids a nested list's first items appear beside: the old items as deep as its own (its cousins), or, when there
// is none, the id of the item that holds the list.
// The lists of an id path with two levels ("columns[].cards[].id": the cards of a column) go by the holder first: a column's first card comes in with it.
function listNestedAnchors(data, idPath, itemList, oldSet) {
  const twoLevels = /^(\w+)\[\]\.(\w+)\[\]\.(\w+)$/.exec(idPath);
  if (twoLevels) {
    const [, outerKey, innerKey, idKey] = twoLevels;
    const holder = (data?.[outerKey] || []).find((item) => item?.[innerKey] === itemList);
    return isIdValue(holder?.id) ? [String(holder.id)] : (data?.[outerKey] || []).flatMap((item) => (item?.[innerKey] || []).map((inner) => String(inner?.[idKey]))).filter((id) => oldSet.has(id));
  }
  const [startPath, key] = idPath.split("..");
  const found = [];     // {list, holder, depth}
  const walk = (value, holder, depth) => {
    if (Array.isArray(value)) {
      found.push({list: value, holder, depth});
      value.forEach((item) => walk(item, holder, depth));
    } else if (isPlainRecord(value)) {
      Object.values(value).forEach((part) => walk(part, value, depth + 1));
    }
  };
  walk(collectValues(data, startPath)[0], null, 0);
  const own = found.find((entry) => entry.list === itemList);
  if (!own) {
    return [];
  }
  const cousinList = found.filter((entry) => entry.depth === own.depth).flatMap((entry) => entry.list.map((item) => String(item?.[key])))
    .filter((id) => oldSet.has(id));
  return cousinList.length > 0 ? cousinList : own.holder && isIdValue(own.holder[key]) ? [String(own.holder[key])] : [];
}

// Give me the lists of the content that hold the items of an id path, each as {key, itemList}: `places[].id` the one list `places`,
// `frames[].slots[].id` each frame's `slots`, `centre..id` every list of branches below the centre. `key` is the box that holds the
// item's id (null for a plain list whose values are the ids).
function listIdLists(data, idPath) {
  if (idPath.includes("..")) {
    const [startPath, key] = idPath.split("..");
    const found = [];
    const walk = (value) => {
      if (Array.isArray(value)) {
        found.push({key, itemList: value});
        value.forEach(walk);
      } else if (isPlainRecord(value)) {
        Object.values(value).forEach(walk);
      }
    };
    walk(collectValues(data, startPath)[0]);
    return found;
  }
  const partList = idPath.split(".");
  const key = partList[partList.length - 1].endsWith("[]") ? null : partList.pop();
  let currentList = [data];
  let found = [];
  partList.forEach((part, place) => {
    const name = part.replace(/\[\]$/, "");
    const childList = currentList.map((value) => (isPlainRecord(value) ? value[name] : undefined)).filter((child) => child !== undefined);
    if (!part.endsWith("[]")) {
      currentList = childList;
    } else if (place === partList.length - 1) {
      found = childList.filter(Array.isArray).map((itemList) => ({key, itemList}));
    } else {
      currentList = childList.filter(Array.isArray).flat();
    }
  });
  return found;
}

// Give me the actions that bring a new item of a list in, one list of names for each animation it gets: the contract's `comes_with`, "roll,
// caption" for one animation with both, "send; reply" for two animations. None for a list whose items come together, or by no action ("").
function readComingActions(field) {
  return !field.comes_with ? [] : field.comes_with.split(";").map((part) => part.split(",").map((name) => name.trim()));
}

// Give me the content with every number that names an animation from `place` on (`animation_number`: the animation a photo comes in) raised by `count`.
function moveAnimationNumbers(schema, value, place, count) {
  if (Array.isArray(value)) {
    return value.map((item) => moveAnimationNumbers(schema?.items, item, place, count));
  }
  if (isPlainRecord(value) && isPlainRecord(schema)) {
    return Object.fromEntries(Object.entries(value).map(([key, child]) => [key, moveAnimationNumbers((schema.properties || {})[key], child, place, count)]));
  }
  return schema?.animation_number === true && typeof value === "number" && value > place ? value + count : value;
}

// Give me the place among the animations where a new item comes in: right after the last animation that names the item beside it (by the last
// of the actions that bring items in one after another (`comingList`), else by the first of them, else by any),else after the last one that brings an item in, else at the end; before a closing animation (an action with
// `comes_last`: the camera goes back to the whole photo) that ends the scene.
// `saidBy`: the list's actions that go together ("send, reply"): the new item waits for the last of them that the item beside it has.
function findComingPlace(animationList, comingList, besideTarget, actionDict = {}, saidBy = "") {
  const actionName = comingList[0][0];
  const togetherList = saidBy.includes(",") ? saidBy.split(",").map((name) => name.trim()) : comingList.length > 1 ? comingList.at(-1) : [];
  const names = (event) => besideTarget !== undefined && (event.targets || []).map(String).includes(String(besideTarget));
  const findLast = (isWanted) => animationList.reduce((found, animation, at) => ((animation.events || []).some(isWanted) ? at : found), -1);
  const isLastStep = (event) => togetherList.includes(event.action) && names(event);     // a second request waits for the first one's answer
  const place = [isLastStep, (event) => event.action === actionName && names(event), names,(event) => event.action === actionName].map(findLast).find((at) => at >= 0);
  const isClosing = (animationList.at(-1)?.events || []).some((event) => actionDict[event.action]?.comes_last === true) && animationList.length > 1;
  return Math.min(place === undefined ? animationList.length : place + 1, isClosing ? animationList.length - 1 : animationList.length);
}

// Give me {scene, handledSet}: the scene with an animation of its own for every new item of a list whose items come in one by one (`comes_with`),
// right after the item it stands beside, so the ones before are seen first; `handledSet` holds those lists' id paths. A list whose actions
// count its items (an agenda's stops: `light [2]`) has the later numbers raised, so each action keeps its stop.
function followOneByOne(entry, scene, oldData) {
  let current = scene;
  const handledSet = new Set();
  for (const [listKey, field] of Object.entries(entry.dataSchema?.properties || {})) {
    const comingList = readComingActions(field);
    const [oldList, newList] = [oldData, scene.data].map((content) => (Array.isArray(content?.[listKey]) ? content[listKey] : []));
    const idPath = Object.values(entry.ids || {}).find((path) => readListIdPath(path)?.listKey === listKey);
    if (field.comes_with === "" && idPath) {
      handledSet.add(idPath);            // a drawing's part is there already: the person names it first, then moves it
    }
    if (comingList.length === 0 || newList.length <= oldList.length) {
      continue;
    }
    const actionName = comingList[0][0];
    const idKey = idPath && readListIdPath(idPath).idKey;
    const rule = entry.actions?.[actionName]?.target_numbers;
    const readTarget = (place) => (idPath ? readItemId(newList[place], idKey) : place + (rule?.from ?? 0));
    const oldIdSet = new Set(idPath ? oldList.map((item) => String(readItemId(item, idKey))) : []);
    const firstChanged = newList.findIndex((item, place) => JSON.stringify(item) !== JSON.stringify(oldList[place]));
    const isNew = (_, place) => (idPath ? !oldIdSet.has(String(readTarget(place))) : place >= firstChanged && place < firstChanged + newList.length - oldList.length);
    const placeList = newList.map((_, place) => place).filter((place) => isNew(newList[place], place));
    for (const place of placeList) {
      const target = readTarget(place);
      if (!idPath) {
        const isCounted = (event) => entry.actions?.[event.action]?.target_numbers?.list === listKey;
        current = changeEventTargets(current, (number) => (typeof number === "number" && number >= target ? number + 1 : number), isCounted);
      } else if (current.animations.some((animation) => (animation.events || []).some((event) => (event.targets || []).map(String).includes(String(target))))) {
        continue;                       // an action is there already (the same request, now a message between two parties; the ring of a mark drawn on the photo)
      }
      const at = findComingPlace(current.animations, comingList, place > 0 ? readTarget(place - 1) : undefined, entry.actions, field.said_by);
      const added = comingList.map((nameList) => ({words: "", mood: current.animations[at - 1]?.mood ?? "calm",
                                                   events: nameList.map((action) => completeEvent(entry, current.data, {action, targets: [target]}))}));
      current = {...current, data: moveAnimationNumbers(entry.dataSchema, current.data, at, added.length),
                 animations: [...current.animations.slice(0, at), ...added, ...current.animations.slice(at)]};
    }
    if (idPath) {
      handledSet.add(idPath);
    }
  }
  return {scene: current, handledSet};
}

// Give me {data, animations} after a change of a list that stands in place of boxes beside it (`takes_over: ["src"]`: several photos, one after
// another, in place of the one photo). The first item added makes the one photo the list's first; every item added at the end comes in with an
// animation of its own at the scene's end; an item removed takes that animation along while it is empty; a list with one item left gives it back to the boxes.
function followTakenOver(schema, scene, changedData) {
  let [data, animations] = [changedData, scene.animations];
  for (const [listKey, field] of Object.entries(schema?.properties || {})) {
    const takenKeyList = field.takes_over;
    const [oldList, newList] = [scene.data, data].map((content) => (Array.isArray(content?.[listKey]) ? content[listKey] : []));
    if (!Array.isArray(takenKeyList) || newList.length === oldList.length) {
      continue;
    }
    const itemProperties = field.items?.properties || {};
    const placeKey = Object.keys(itemProperties).find((key) => itemProperties[key].animation_number === true);
    const others = Object.fromEntries(Object.entries(data).filter(([key]) => key !== listKey && !takenKeyList.includes(key)));
    if (newList.length > oldList.length) {
      const taken = Object.fromEntries(takenKeyList.filter((key) => data[key] !== undefined).map((key) => [key, data[key]]));
      const before = oldList.length === 0 ? [{...taken, [placeKey]: 1}] : newList.slice(0, -1);
      animations = [...animations, {words: "", mood: animations[animations.length - 1]?.mood ?? "calm", events: []}];
      data = {...others, [listKey]: [...before, {...newList[newList.length - 1], [placeKey]: animations.length}]};
    } else {
      ({data, animations} = dropComingAnimations({schema, data, animations, listKey, placeKey, oldList}));
      const [left] = data[listKey] || [];
      if (newList.length === 1) {
        data = {...others, ...Object.fromEntries(takenKeyList.filter((key) => left[key] !== undefined).map((key) => [key, left[key]]))};
      }
    }
  }
  return {data, animations};
}

// Give me {data, animations} after items were removed from a list whose items come in one after another, each at the animation its `placeKey` names:
// the first item left starts the scene, and an animation that only brought an item in (no words, no action, no length of its own) goes when no item
// comes in there any more, with every later number one lower.
function dropComingAnimations({schema, data, animations, listKey, placeKey, oldList}) {
  const itemList = (data[listKey] || []).map((item, place) => (place === 0 ? {...item, [placeKey]: 1} : item));
  const startSet = new Set(itemList.map((item) => item[placeKey]));
  const isEmpty = (animation) => animation && countWords(animation.words) === 0 && (animation.events || []).length === 0 && !hasOwnSeconds(animation);
  const goneList = oldList.map((item) => item[placeKey]).filter((number) => number > 1 && !startSet.has(number) && isEmpty(animations[number - 1]));
  return goneList.sort((one, other) => other - one).reduce((left, number) => ({
    data: moveAnimationNumbers(schema, left.data, number, -1),
    animations: left.animations.filter((_, at) => at !== number - 1),
  }), {data: {...data, [listKey]: itemList}, animations});
}

// Give me the content with room for every item of a list that must fit a number beside it (`makes_room: "total"`: the things in a room of 4).
function followRoom(schema, data) {
  const roomList = Object.entries(schema?.properties || {}).filter(([key, field]) => typeof field.makes_room === "string" && Array.isArray(data?.[key]));
  return roomList.reduce((roomy, [key, field]) => {
    const most = schema.properties[field.makes_room]?.maximum ?? Infinity;
    return typeof roomy[field.makes_room] === "number" && roomy[key].length > roomy[field.makes_room]
      ? {...roomy, [field.makes_room]: Math.min(most, roomy[key].length)} : roomy;
  }, data);
}

// Give me the content with room for an item added to a list whose numbers share one total (`fits_in: {sum_of: "groups[].count", inside: "total"}`):
// a full chart grows by what the new group needs. A number typed too high is left to the person: the red line offers the larger total.
function followFullTotal(schema, before, data) {
  return Object.entries(schema?.properties || {}).reduce((roomy, [listKey, {items}]) => {
    const isAdded = Array.isArray(before?.[listKey]) && Array.isArray(roomy?.[listKey]) && roomy[listKey].length > before[listKey].length;
    const [countKey, fit] = Object.entries(items?.properties || {}).map(([key, field]) => [key, field.fits_in]).find(([, each]) => each?.sum_of !== undefined) ?? [];
    if (!isAdded || !fit || typeof roomy[fit.inside] !== "number") {
      return roomy;
    }
    const sum = roomy[listKey].reduce((total, item) => total + (typeof item?.[countKey] === "number" ? item[countKey] : 0), 0);
    return sum > roomy[fit.inside] ? {...roomy, [fit.inside]: Math.min(schema.properties[fit.inside]?.maximum ?? Infinity, sum)} : roomy;
  }, data);
}

// Give me the content with a width for a new item of a list whose items run one after another, each to its own end (`splits_beside: {end: "to",
// from: "min"}`: the zones of a dial, the first from the dial's lowest value). An item that ends where the one before it ends has no width, so the
// one before it ends half way and the new one takes the second half, in a colour none of the others has.
function followSplitEnds(schema, before, data) {
  const recolour = (item, field, list) => {
    const colourKey = Object.keys(field.items?.properties || {}).find((key) => isRecord(field.items.properties[key].colour));
    const freeColour = colourKey && Object.keys(field.items.properties[colourKey].colour).find((name) => list.every((other) => other[colourKey] !== name));
    return freeColour ? {...item, [colourKey]: freeColour} : item;
  };
  // the same items in another order: each keeps its width, so the ends still rise from the first to the last
  const orderList = Object.entries(schema?.properties || {}).filter(([key, field]) => {
    const [oldTexts, newTexts] = [before?.[key], data?.[key]].map((list) => (Array.isArray(list) ? list.map((item) => JSON.stringify(item)) : []));
    return isRecord(field.splits_beside) && oldTexts.length === newTexts.length && JSON.stringify(oldTexts) !== JSON.stringify(newTexts)
      && JSON.stringify([...oldTexts].sort()) === JSON.stringify([...newTexts].sort());
  });
  if (orderList.length > 0) {
    return orderList.reduce((ordered, [key, field]) => {
      const {end, from} = field.splits_beside;
      const start = before[from] ?? 0;
      const widthOf = new Map(before[key].map((item, place) => [JSON.stringify(item), item[end] - (place === 0 ? start : before[key][place - 1][end])]));
      let reached = start;
      return {...ordered, [key]: data[key].map((item) => {
        reached += widthOf.get(JSON.stringify(item));
        return {...item, [end]: Number(reached.toFixed(4))};
      })};
    }, data);
  }
  const splitList = Object.entries(schema?.properties || {})
    .filter(([key, field]) => isRecord(field.splits_beside) && Array.isArray(data?.[key]) && data[key].length > (before?.[key]?.length ?? 0));
  return splitList.reduce((split, [key, field]) => ({...split, [key]: split[key].map((item, place, list) => {
    const {end, from} = field.splits_beside;
    if (typeof item[end] !== "number" || list[place + 1]?.[end] !== item[end]) {
      return typeof item[end] === "number" && list[place - 1]?.[end] === item[end] ? recolour(item, field, list) : item;
    }
    const start = place === 0 ? split[from] ?? 0 : list[place - 1][end];
    return {...item, [end]: Number(((start + item[end]) / 2).toFixed(4))};
  })}), data);
}

// Give me the scene with every new item of the content added to the action that shows the item's siblings: the other ids of the same list
// (under the same parent, for a list inside a list). The first action whose targets hold every sibling and which takes one more target
// gets the new id; when no action holds them all (a flowchart names its boxes in groups), the latest `show` that names a sibling gets it,
// so the new item appears at the end. An item with no sibling, or whose siblings no `show` names, changes nothing.
// `handledSet` holds the id paths whose new items have an animation already (followOneByOne).
function followAddedIds(entry, scene, oldData, handledSet = new Set()) {
  let animationList = scene.animations;
  for (const idPath of listPlainIdPaths(entry).filter((path) => !/\||\{\}/.test(path) && !handledSet.has(path))) {
    const [oldList, newList] = [oldData, scene.data].map((content) => collectIds(content, idPath).map(String));
    if (newList.length <= oldList.length) {
      continue;
    }
    const oldSet = new Set(oldList);
    for (const {key, itemList} of listIdLists(scene.data, idPath)) {
      const readId = (item) => {
        if (key === null || !isPlainRecord(item)) {
          return key === null ? item : undefined;
        }
        const partList = key.split("->").map((name) => item[name]);
        return partList.every(isIdValue) ? partList.join("->") : undefined;
      };
      const idList = itemList.map(readId).filter(isIdValue).map(String);
      const addedList = idList.filter((id) => !oldSet.has(id));
      const siblingList = idList.filter((id) => oldSet.has(id));
      // the first items of a nested list have no sibling: they go where its cousins appear, or else its parent
      const isNestedPath = idPath.includes("..") || (idPath.match(/\[\]\./g) || []).length > 1;
      const anchorList = siblingList.length > 0 || addedList.length === 0 || !isNestedPath
        ? siblingList : listNestedAnchors(scene.data, idPath, itemList, oldSet);
      const isFirstLine = siblingList.length === 0 && Boolean(key?.includes("->"));
      if (addedList.length === 0 || (anchorList.length === 0 && !isFirstLine)) {
        continue;
      }
      // an action that picks out items already on the screen (a highlight, a dim, a laser pen's point, a zoom) never takes a
      // new item: it shows nothing new, and a point added for a new place took the place of the one the words were about
      const isLightOnly = (action) => /^(highlight|dim|unhighlight|focus|point|zoom)$/.test(action);
      // `next` plays its clips one after another, each replacing the one before (the catalogue marks no such action by a field),
      // so a new clip is no sibling of the line's clips: the person gives it its line themselves
      const isOneAfterAnother = (action) => action === "next";
      const spotList = animationList.flatMap((animation, animationPlace) => (animation.events || []).map((event, eventPlace) => ({event, animationPlace, eventPlace})))
        .filter(({event}) => {
          const maxTargets = findMostTargets(entry.actions?.[event.action]);
          return Array.isArray(event.targets) && !isLightOnly(event.action) && !isOneAfterAnother(event.action) && !addedList.some((id) => event.targets.map(String).includes(id))
            && !(typeof maxTargets === "number" && event.targets.length + addedList.length > maxTargets);
        });
      const namesAll = ({event}) => siblingList.length > 0 && siblingList.every((id) => event.targets.map(String).includes(id));
      // an action that makes things appear (show, draw, place, enter) takes a new sibling of a thing it names
      const namesOne = ({event}) => /^(show|draw|place|enter|appear)$/.test(event.action) && anchorList.some((id) => event.targets.map(String).includes(id));
      // an action that plays the list's items in the order they stand (`said_by`: a terminal's lines) takes a new one at its place among them, in the
      // animation of the item before it, else of the one after it
      const saidList = (entry.dataSchema?.properties?.[readListIdPath(idPath)?.listKey]?.said_by ?? "").split(/[,|]/).map((name) => name.trim());
      const orderedSpots = spotList.filter(({event}) => saidList.includes(event.action) && entry.actions[event.action].ordered_targets === true);
      const firstPlace = idList.indexOf(addedList[0]);
      const orderList = [...idList.slice(0, firstPlace).reverse(), ...idList.slice(firstPlace + 1)].filter((id) => oldSet.has(id));
      const saidSpot = orderList.map((id) => orderedSpots.find(({event}) => event.targets.map(String).includes(id))).find(Boolean);
      if (saidSpot) {
        const targets = saidSpot.event.targets.map(String);
        const beside = targets.findLastIndex((id) => idList.indexOf(id) >= 0 && idList.indexOf(id) < firstPlace);
        const withNew = [...targets.slice(0, beside + 1), ...addedList, ...targets.slice(beside + 1)];
        animationList = animationList.map((animation, animationPlace) => (animationPlace !== saidSpot.animationPlace ? animation : {...animation,
          events: animation.events.map((event, eventPlace) => (eventPlace === saidSpot.eventPlace ? {...event, targets: withNew} : event))}));
        continue;
      }
      // the first line between two things is drawn by the action that brings in the later one of its ends
      const endSet = new Set(isFirstLine ? addedList.flatMap((id) => id.split("->")) : []);
      const takesLines = ({action}) => {
        const kindList = [entry.actions?.[action]?.target_ids ?? []].flat();
        return kindList.length === 0 || kindList.some((kind) => entry.ids[kind] === idPath);
      };
      const namesEnd = ({event}) => /^(show|draw|place|enter|appear)$/.test(event.action) && takesLines(event) && event.targets.some((id) => endSet.has(String(id)));
      // a new thing beside a shown one (a second button of a form) comes in with it, not with whatever comes last
      const before = idList.slice(0, idList.indexOf(addedList[0])).reverse().find((id) => oldSet.has(id));
      const namesNeighbour = (spot) => before !== undefined && namesOne(spot) && spot.event.targets.map(String).includes(before);
      const spot = spotList.find(namesAll) || spotList.find(namesNeighbour) || spotList.filter(namesOne).pop() || spotList.filter(namesEnd).pop();
      if (spot) {
        animationList = animationList.map((animation, animationPlace) => (animationPlace !== spot.animationPlace ? animation : {...animation,
          events: animation.events.map((event, eventPlace) => (eventPlace === spot.eventPlace ? {...event, targets: [...event.targets, ...addedList]} : event))}));
        continue;
      }
      // an action that names one item at a time and names every sibling so (a dialogue's say, one per line): each new item
      // gets an event of its own right after the last one
      const soloList = animationList.flatMap((animation, animationPlace) => (animation.events || []).map((event, eventPlace) => ({event, animationPlace, eventPlace})))
        .filter(({event}) => Array.isArray(event.targets) && event.targets.length === 1 && !isLightOnly(event.action) && !isOneAfterAnother(event.action)
                             && siblingList.includes(String(event.targets[0])));
      const soloAction = [...new Set(soloList.map(({event}) => event.action))]
        .find((action) => siblingList.every((id) => soloList.some(({event}) => event.action === action && String(event.targets[0]) === id)));
      const last = soloList.filter(({event}) => event.action === soloAction).pop();
      if (last) {
        const addedEvents = addedList.map((id) => ({action: soloAction, targets: [id]}));
        animationList = animationList.map((animation, animationPlace) => (animationPlace !== last.animationPlace ? animation : {...animation,
          events: [...animation.events.slice(0, last.eventPlace + 1), ...addedEvents, ...animation.events.slice(last.eventPlace + 1)]}));
      }
    }
  }
  return {...scene, animations: animationList};
}

// Give me the scene with a value for every new item of a list whose items get theirs from an action (`valued_by: "set"`: the bars of a gauge):
// the action of the item before it is copied for the new one, right after it, so the new bar stands as full as its neighbour and is pulled from there.
function giveValues(entry, scene, oldData) {
  let animations = scene.animations;
  for (const [listKey, field] of Object.entries(entry.dataSchema?.properties || {})) {
    const [oldList, newList] = [oldData, scene.data].map((content) => (Array.isArray(content?.[listKey]) ? content[listKey] : []));
    if (typeof field.valued_by !== "string" || newList.length <= oldList.length) {
      continue;
    }
    const oldIdSet = new Set(oldList.map((item) => item.id));
    const isValueOf = (id) => (event) => event.action === field.valued_by && event.targets?.[0] === id;
    for (const [place, {id}] of newList.entries()) {
      if (oldIdSet.has(id) || animations.some((animation) => (animation.events || []).some(isValueOf(id)))) {
        continue;
      }
      const neighbour = [...newList.slice(0, place).reverse(), ...newList.slice(place + 1)].find((item) => animations.some((animation) => (animation.events || []).some(isValueOf(item.id))));
      if (neighbour) {
        animations = animations.map((animation) => ({...animation, events: (animation.events || []).flatMap((event) => (isValueOf(neighbour.id)(event)
          ? [event, {...event, targets: [id, ...event.targets.slice(1)]}] : [event]))}));
      } else {
        const last = animations.length - 1;
        animations = animations.map((animation, at) => (at === last ? {...animation, events: [...(animation.events || []), completeEvent(entry, scene.data, {action: field.valued_by, targets: [id]})]} : animation));
      }
    }
  }
  return animations === scene.animations ? scene : {...scene, animations};
}

const isAppearing = (action) => /^(show|draw|place|enter|appear)$/.test(action);

// Give me the scene with the action that shows a list's items (`first_comes_with: "badge"`: they come in together) in its first animation, once the
// list has its first item and no action shows it. The items added later join that action (followAddedIds).
function followFirstItem(entry, scene, oldData) {
  return Object.entries(entry.dataSchema?.properties || {}).reduce((followed, [listKey, {first_comes_with: action}]) => {
    const [oldList, newList] = [oldData, scene.data].map((content) => (Array.isArray(content?.[listKey]) ? content[listKey] : []));
    if (!action || oldList.length > 0 || newList.length === 0 || followed.animations.some((animation) => (animation.events || []).some((event) => event.action === action))) {
      return followed;
    }
    const added = completeEvent(entry, followed.data, {action, targets: newList.map((item) => item.id)});
    return {...followed, animations: followed.animations.map((animation, at) => (at === 0 ? {...animation, events: [...(animation.events || []), added]} : animation))};
  }, scene);
}

const isWritten = (value) => value !== undefined && value !== null && value !== "";

// Give me the scene in which a part with a place of its own (a chapter's `subtitle`, named by an action's `fixed_targets`) that was empty and is written
// now comes in at the first animation that does nothing: the one it left when it was emptied. With none, the page shows it as it does by itself.
function followWrittenParts(entry, scene, oldData) {
  return Object.keys(entry.actions || {}).filter(isAppearing).reduce((followed, action) => listFixedTargets(entry, action).reduce((filled, name) => {
    const isNamedAlready = filled.animations.some((animation) => (animation.events || []).some((event) => (event.targets || []).includes(name)));
    const free = filled.animations.findIndex((animation) => (animation.events || []).length === 0);
    if (!Object.hasOwn(entry.dataSchema?.properties || {}, name) || isWritten(oldData?.[name]) || !isWritten(filled.data?.[name]) || isNamedAlready || free < 0) {
      return filled;
    }
    const added = completeEvent(entry, filled.data, {action, targets: [name]});
    return {...filled, animations: filled.animations.map((animation, at) => (at === free ? {...animation, events: [added]} : animation))};
  }, followed), scene);
}

// Does some list of the content, at any depth, hold fewer items than before?
function hasShorterList(before, after) {
  if (Array.isArray(before) && Array.isArray(after)) {
    return after.length < before.length || before.some((item, place) => hasShorterList(item, after[place]));
  }
  return isRecord(before) && isRecord(after) && Object.keys(before).some((key) => hasShorterList(before[key], after[key]));
}

// Can what begins with animation 1 (a backdrop) begin with animation 2 instead? Not when a list has things for both: two photos cannot begin together.
function canStartWithNext(schema, data) {
  return Object.entries(schema?.properties || {}).every(([key, field]) => {
    const numberSet = new Set(collectAnimationNumbers(field, data?.[key]));
    return !(numberSet.has(1) && numberSet.has(2));
  });
}

// Give me the scene without the animations a removal left with nothing: actions before and none now, no words, no length of their own, and no number of
// the content that names them. The later numbers in the content follow. A scene keeps at least one animation. The first one may not show nothing, so it
// goes though the content names it: what began there begins with the next one.
function dropEmptiedAnimations(entry, oldScene, scene) {
  if (scene.animations.length !== oldScene.animations.length) {
    return scene;
  }
  const namedSet = new Set(collectAnimationNumbers(entry.dataSchema, scene.data));
  const isHeld = (at) => namedSet.has(at + 1) && !(at === 0 && canStartWithNext(entry.dataSchema, scene.data));
  const isLeftEmpty = (animation, at) => (animation.events || []).length === 0 && (oldScene.animations[at].events || []).length > 0
    && countWords(animation.words) === 0 && !hasOwnSeconds(animation) && !isHeld(at);
  const goneList = scene.animations.map((animation, at) => (isLeftEmpty(animation, at) ? at + 1 : 0)).filter((number) => number > 0);
  if (goneList.length === 0 || goneList.length === scene.animations.length) {
    return scene;
  }
  return {...scene, animations: scene.animations.filter((_, at) => !goneList.includes(at + 1)),
          data: [...goneList].reverse().reduce((data, number) => moveAnimationNumbers(entry.dataSchema, data, number, -1), scene.data)};
}

// Give me the scene with its content changed to `data`: a list item whose id was renamed is renamed in every box that is a
// choice from its list and in every action that names it (an arrow by its ends and a card by its suffix too), the maps that follow a list
// follow its change, and an action the new kind of content lacks is dropped. An item removed from a list is taken out of every action
// (an action left with no target is removed) together with the items that chose it (a route cannot lose an end); an item added to a list
// is added to the action that shows its siblings.
// With a photo of the person's own in the place of the example's, the example's places on it go or move first (`new_photo.js`): `findFaces(photo)` gives
// the faces known of a photo. An animation with no words that only spoke of those places goes with them, and so does one that only showed a removed item.
// `isRemoval`: a part with a place of its own was taken away with one press; one emptied while it is typed anew keeps its animation.
export function changeSceneContent(entry, oldScene, changedData, {findFaces, isRemoval = false} = {}) {
  const before = oldScene.data;
  const data = isRecord(before) && isRecord(changedData)
    ? movePlacesToNewPhoto({schema: entry.dataSchema, exampleData: entry.example?.data, before, after: changedData, animationList: oldScene.animations, findFaces}) : changedData;
  const followed = fitNumbers(entry, oldScene, followScores(entry, oldScene, dropUnfitTargets(entry, oldScene, followSceneContent(entry, oldScene, data))));
  const spoken = followSpeakers(entry, oldScene, followSaidWords(entry, oldScene, followed));
  const changed = isRemoval ? dropWritingActions(entry, oldScene, spoken) : spoken;      // the brush's word goes with the action that writes it
  const isPlaceMoved = JSON.stringify(data) !== JSON.stringify(changedData);
  const settled = isRemoval || isPlaceMoved || hasShorterList(before, changed.data) ? dropEmptiedAnimations(entry, oldScene, changed) : changed;
  keepHeldTimes(entry, oldScene, settled);
  return settled;
}

// Give me the scene without the targets an action could name before and cannot any more, since the thing is of another kind now (`target_kinds`: the
// press on a button that became a text); an action left with none goes, as it does with a deleted thing.
function dropUnfitTargets(entry, oldScene, scene) {
  const kindDict = Object.fromEntries(Object.entries(entry.actions || {}).filter(([, action]) => action.target_kinds?.length > 0).map(([name, action]) => [name, action.target_kinds]));
  if (Object.keys(kindDict).length === 0 || !isPlainRecord(oldScene.data) || !isPlainRecord(scene.data)) {
    return scene;
  }
  const [oldKindMap, kindMap] = [oldScene.data, scene.data].map((data) => new Map(collectTargetChoices(entry, data).map(({id, itemKind}) => [String(id), itemKind])));
  const isUnfit = (action, target) => kindMap.has(String(target)) && !kindDict[action].includes(kindMap.get(String(target))) && kindDict[action].includes(oldKindMap.get(String(target)));
  const animations = scene.animations.map((animation) => {
    if (!(animation.events || []).some(({action, targets = []}) => kindDict[action] && targets.some((target) => isUnfit(action, target)))) {
      return animation;
    }
    const events = animation.events.map((event) => (kindDict[event.action] && event.targets ? {...event, targets: event.targets.filter((target) => !isUnfit(event.action, target))} : event));
    return {...animation, events: events.filter((event, place) => event.targets?.length !== 0 || animation.events[place].targets?.length === 0)};
  });
  return {...scene, animations};
}

// Give me the id paths of the boxes and of the arrows of every list whose items arrows join.
function listJoinedIdPaths(entry) {
  const keyList = Object.entries(entry.dataSchema?.properties || {}).filter(([, field]) => typeof field.joined_by === "string").flatMap(([listKey, field]) => [listKey, field.joined_by]);
  return Object.values(entry.ids || {}).filter((idPath) => keyList.some((key) => idPath.startsWith(`${key}[]`)));
}

// Give me what `replaceLinkTargets` asks of an action: whether it may name a box besides arrows, and how many things it takes at most.
function makeLinkRules(entry) {
  const readAction = (name) => entry.actions?.[name] || {};
  return {
    takesBoxes: (name) => readAction(name).target_ids === undefined || [readAction(name).target_ids].flat().some((kind) => !String(entry.ids?.[kind]).includes("->")),
    mostOf: (name) => findMostTargets(readAction(name)) ?? Infinity,
  };
}

// Give me the scene without the actions that took away a thing the content lost. Such an action names nothing: it takes the last thing of its list that
// has come in (`takes_last: "frames"`: a return takes the newest function), so once that thing is gone it would take another one.
function dropTakingOfLost(entry, scene, data) {
  const listIds = (content, listKey) => (content?.[listKey] || []).map((item) => item.id);
  const isShorter = (listKey) => listIds(data, listKey).length < listIds(scene.data, listKey).length;      // a renamed thing is not lost
  const takerDict = Object.fromEntries(Object.entries(entry.actions || {}).filter(([, action]) => typeof action.takes_last === "string" && isShorter(action.takes_last))
    .map(([name, action]) => [name, action.takes_last]));
  if (Object.keys(takerDict).length === 0) {
    return scene;
  }
  const inDict = Object.fromEntries(Object.values(takerDict).map((listKey) => [listKey, new Set()]));
  const isKept = (event) => {
    const listKey = takerDict[event.action];
    if (listKey === undefined) {
      const targets = event.targets || [];
      for (const [key, inSet] of Object.entries(inDict)) {
        const idList = listIds(scene.data, key);
        const isAll = event.action === "show" && targets.length === 0;
        idList.filter((id) => isAll || (["show", entry.dataSchema.properties[key].comes_with].includes(event.action) && targets.includes(id))).forEach((id) => inSet.add(id));
      }
      return true;
    }
    const takenId = listIds(scene.data, listKey).filter((id) => inDict[listKey].has(id)).at(-1);
    inDict[listKey].delete(takenId);
    return takenId === undefined || listIds(data, listKey).includes(takenId);
  };
  return {...scene, animations: scene.animations.map((animation) => (animation.events === undefined ? animation : {...animation, events: animation.events.filter(isKept)}))};
}

function followSceneContent(entry, sceneBefore, changedData) {
  const oldScene = dropTakingOfLost(entry, sceneBefore, changedData);
  const taken = followTakenOver(entry.dataSchema, oldScene, changedData);
  const withLines = keepFollowed(entry.dataSchema, oldScene.data, taken.data);
  const {data: joined, replacedDict} = followJoinedLinks(entry.dataSchema, oldScene.data, followJoinedItems(entry.dataSchema, oldScene.data, followCopiedLists(entry.dataSchema, oldScene.data, withLines)));
  const scene = taken.animations === oldScene.animations && Object.keys(replacedDict).length === 0 ? oldScene
    : {...oldScene, animations: replaceLinkTargets(taken.animations, replacedDict, makeLinkRules(entry))};
  const isLinkNamed = taken.animations.some((animation) => (animation.events || []).some((event) => (event.targets || []).some((target) => replacedDict[target] !== undefined)));
  const linked = followLinkedItems(entry.dataSchema, scene.data, joined);
  const data = keepLookOfPlace(entry.dataSchema, scene.data, followSplitEnds(entry.dataSchema, scene.data,
                               followFullTotal(entry.dataSchema, scene.data, followRoom(entry.dataSchema, linked))));
  const carried = carryKind(entry, scene, data);        // another kind of the same content (a dial, bars): its values and its actions read in that kind
  if (carried) {
    return dropUnofferedEvents(entry, carried);
  }
  const kindActions = entry.example?.starts_by_kind?.[data?.kind];
  if (kindActions && data.kind !== scene.data?.kind) {
    return {...scene, data: fitMapKeys(entry.dataSchema, fillEmptyKind(entry, data)), animations: buildKindAnimations(scene.animations, kindActions)};
  }
  const renamed = findRenamedId(entry, scene.data, data);
  if (!renamed) {
    const removed = followRemovedIds(entry, followRemovedPlaces(entry, followChangedArrowIds(entry, scene, data), data), data);
    const withoutRemoved = {...removed, data: keepLookOfPlace(entry.dataSchema, scene.data, removed.data)};      // what went along with the removed thing moved places too
    const oneByOne = followOneByOne(entry, withoutRemoved, scene.data);
    const linkedPaths = isLinkNamed ? listJoinedIdPaths(entry) : [];      // the actions name the new box and its arrows already, in the old arrow's place
    const withAdded = giveValues(entry, followAddedIds(entry, oneByOne.scene, scene.data, new Set([...oneByOne.handledSet, ...linkedPaths])), scene.data);
    const withParts = followWrittenParts(entry, followFirstItem(entry, withAdded, scene.data), scene.data);
    const inOrder = followSaidOrder(entry, scene, withParts);
    return dropUnofferedEvents(entry, {...inOrder, data: fitMapKeys(entry.dataSchema, inOrder.data)});
  }
  const changed = {...scene, data: fitMapKeys(entry.dataSchema, followRenamedChoice(entry.dataSchema, data, renamed))};
  const renameArrow = findArrowRenamer(entry, renamed);
  const renameCard = findSuffixRenamer(entry, renamed);
  const renamedTargets = changeEventTargets(changed, (target) => (String(target) === String(renamed.oldId) ? renamed.newId : renameCard(renameArrow(target))));
  const isCellAction = (event) => {
    const cells = findTargetCells(entry, event.action);
    return cells !== null && (cells.rows === renamed.idPath || cells.columns === renamed.idPath);
  };
  const followed = changeEventTargets(renamedTargets, (target) => renameCellPart(entry, renamed, target), isCellAction);
  // an action's own box that names the item (the host who raises a picture)
  const animations = followed.animations.map((animation) => ({...animation, events: (animation.events || []).map((event) => listEventFields(entry, event.action)
    .filter(({key, schema}) => namesList(schema, renamed.idPath) && String(event[key]) === String(renamed.oldId))
    .reduce((named, {key}) => ({...named, [key]: renamed.newId}), event))}));
  return dropUnofferedEvents(entry, {...followed, animations});
}

// A list whose items are joined by another ("joined_by": a flowchart's boxes by its arrows) joins one added item that
// nothing joins yet after the item before it, so the chart stays one chart that fits the frame. Links with names of their own (the
// messages between parties) are things to say, not lines: a new party starts without one.
function followJoinedItems(schema, oldData, data) {
  let joined = data;
  for (const [listKey, field] of Object.entries(schema?.properties || {})) {
    const linkKey = field.joined_by;
    const list = joined?.[listKey];
    if (!linkKey || isNamedLink(schema.properties[linkKey]?.items) || !Array.isArray(list) || list.length !== (oldData?.[listKey]?.length ?? 0) + 1) {
      continue;
    }
    const oldIdSet = new Set((oldData[listKey] || []).map((item) => item.id));
    const place = list.findIndex((item) => !oldIdSet.has(item.id));
    const links = joined[linkKey] || [];
    const id = list[place]?.id;
    const most = schema.properties[linkKey]?.maxItems ?? Infinity;
    if (place > 0 && id !== undefined && links.length < most && !links.some((link) => link.from === id || link.to === id)) {
      joined = {...joined, [linkKey]: [...links, makeLink(links, list[place - 1], id, schema.properties[linkKey]?.items)]};
    }
  }
  return joined;
}

// A list whose items are nothing without a link that carries an amount (`linked_like_beside: "links"`: the boxes of a flow, as thick as what flows)
// gives one added item a link like that of the item before it: from where the first link into that one comes, else out of that one, as large.
function followLinkedItems(schema, oldData, data) {
  return Object.entries(schema?.properties || {}).reduce((linked, [listKey, {linked_like_beside: linkKey}]) => {
    const [oldList, newList, links] = [oldData?.[listKey], linked?.[listKey], linked?.[linkKey]];
    if (!linkKey || !Array.isArray(oldList) || !Array.isArray(newList) || !Array.isArray(links) || newList.length !== oldList.length + 1) {
      return linked;
    }
    const place = newList.findIndex((item) => !oldList.some((old) => old.id === item.id));
    const [id, besideId] = [newList[place]?.id, newList[place - 1]?.id];
    const isLinked = links.some((link) => link.from === id || link.to === id);
    const model = links.find((link) => link.to === besideId) ?? links.find((link) => link.from === besideId);
    if (id === undefined || !model || isLinked || links.length >= (schema.properties[linkKey]?.maxItems ?? Infinity)) {
      return linked;
    }
    return {...linked, [linkKey]: [...links, {...model, to: id}]};
  }, data);
}

// Give me the words for the animations that had actions before a change and have none after it ("Animation 2 now does
// nothing"), or "" for none. A removal takes the actions that named what went, which would otherwise pass unsaid. A tool may keep its steps in
// its content (a picture's hop in animation 2): such an animation does something as long as one of them is left.
export function sayEmptiedAnimations(before, after) {
  const doesSomething = (scene, at) => (scene.animations[at]?.events || []).length > 0 || hasDataStep(scene.data, at + 1);
  const oldScenes = new Map(before.scenes.map((scene) => [scene.id, scene]));
  const places = [];
  for (const scene of after.scenes) {
    const old = oldScenes.get(scene.id);
    if (old && old.template === scene.template && old.animations.length === scene.animations.length) {     // with another count, the same place is another animation
      scene.animations.forEach((_, at) => {
        if (doesSomething(old, at) && !doesSomething(scene, at)) {
          places.push(at + 1);
        }
      });
    }
  }
  if (places.length === 0) {
    return "";
  }
  return places.length === 1 ? `Animation ${places[0]} now does nothing` : `Animations ${joinWords(places)} now do nothing`;
}

// Give me the words for the animations that went with something removed from the content ("Animation 2 went too, since it showed nothing else"), or "".
// An animation is still there when a later one has its words and only actions it had, each on things it named.
function sayGoneAnimations(old, scene) {
  const isPartGone = isRecord(old.data) && Object.keys(old.data).some((key) => scene.data?.[key] === undefined);
  if (scene.animations.length >= old.animations.length || !(isPartGone || hasShorterList(old.data, scene.data))) {
    return "";
  }
  const isLeftOf = (animation, before) => animation !== undefined && animation.words === before.words && (animation.events || []).length <= (before.events || []).length
    && (animation.events || []).every((event) => (before.events || []).some((each) => each.action === event.action && (event.targets || []).every((id) => (each.targets || []).includes(id))))
    && ((animation.events || []).length > 0 || (before.events || []).length === 0 || countWords(animation.words) > 0);
  let place = 0;
  const goneList = old.animations.flatMap((animation, at) => {
    if (isLeftOf(scene.animations[place], animation)) {
      place += 1;
      return [];
    }
    return [at + 1];
  });
  if (goneList.length !== old.animations.length - scene.animations.length) {
    return "";
  }
  return goneList.length === 1 ? `Animation ${goneList[0]} went too, since it showed nothing else` : `Animations ${joinWords(goneList)} went too, since they showed nothing else`;
}

// Give me the parts of a note as sentences, each with one mark at its end: a removed line that asks something keeps its question mark.
export function joinSentences(partList) {
  return partList.filter(Boolean).map((part) => (/[.?!]$/.test(part) ? part : `${part}.`)).join(" ");
}

// "2", "2 and 3", "2, 3 and 4".
export function joinWords(wordList) {
  return wordList.length < 2 ? wordList.join("") : `${wordList.slice(0, -1).join(", ")} and ${wordList[wordList.length - 1]}`;
}

const MOST_NAMED_ACTIONS = 3;     // the note stands for 8 seconds: three actions are read in that time, more are counted

// Give me the names of the actions an animation held before and lost, in order; none when it now holds an action it did not have (it was
// moved, or its content starts afresh in another kind), since then nothing was only taken away.
function listLostActions(oldEventList, eventList) {
  const lostList = [];
  let place = 0;
  for (const event of oldEventList) {
    if (eventList[place]?.action === event.action) {
      place += 1;
    } else {
      lostList.push(event.action);
    }
  }
  return place === eventList.length ? lostList : [];
}

// Give me the shown texts of the items that went because the item they chose went (the lines of a deleted person: `by` chooses from the people), in quotes.
function listItemsGoneAlong(schema, before, data) {
  const readIds = (content, listKey) => (Array.isArray(content?.[listKey]) ? content[listKey].map((item) => item?.id) : []);
  return Object.entries(schema?.properties || {}).flatMap(([listKey, field]) => {
    const keptSet = new Set(readIds(data, listKey));
    // a box that chooses one id, or a list of them (the circles a thing is in), of which every one went
    const choiceList = Object.entries(field.items?.properties || {}).map(([key, box]) => [key, box.choose_from ?? box.items?.choose_from])
      .filter(([, idPath]) => typeof idPath === "string" && /^\w+\[\]\.id$/.test(idPath));
    const hasLostChoice = (item) => choiceList.some(([key, idPath]) => {
      const chosenList = idPath.split("[]")[0];
      const idList = [item[key] ?? []].flat();
      return chosenList !== listKey && idList.length > 0 && idList.every((id) => readIds(before, chosenList).includes(id) && !readIds(data, chosenList).includes(id));
    });
    const oldItemList = Array.isArray(before?.[listKey]) && Array.isArray(data?.[listKey]) ? before[listKey] : [];
    const sayItem = (item) => item[field.shown_text] || sayEndsOf(item, schema, before, listKey);
    return oldItemList.filter((item) => item?.id !== undefined && !keptSet.has(item.id) && sayItem(item) && hasLostChoice(item)).map((item) => `"${sayItem(item)}"`);
  });
}

// Give me, for each action whose box named an item that was removed and now names another one, the words that say so
// ('"Raised by" is now Milo in animation 2': a deleted host's picture stands over the other one's hand).
function listTakenOver(entry, old, scene) {
  const readIds = (data, idPath) => listChoicesFrom(entry.dataSchema, data, idPath).map(({id}) => id);
  return old.animations.flatMap((animation, at) => {
    const eventList = scene.animations[at]?.events || [];
    if ((animation.events || []).length !== eventList.length) {
      return [];
    }
    // an action that must hold one thing went over to another one (the sketch a strip stops on)
    const readNames = (data) => new Map(collectTargetChoices(entry, data).map(({id, label}) => [String(id), label]));
    const [oldNames, names] = [readNames(old.data), readNames(scene.data)];
    const heirWords = eventList.flatMap((event, place) => {
      const [oldId, id] = [animation.events[place].targets, event.targets].map((targets) => (targets?.length === 1 ? String(targets[0]) : ""));
      return animation.events[place].action === event.action && names.size < oldNames.size && oldNames.has(oldId) && !names.has(oldId) && names.has(id)
        ? [`"${sayAction(entry.name, event.action, entry.actions?.[event.action])}" is now on ${names.get(id)} in animation ${at + 1}`] : [];
    });
    return [...heirWords, ...eventList.flatMap((event, place) => listEventFields(entry, event.action).flatMap(({key, schema}) => {
      const oldValue = animation.events[place][key];
      const isLeft = [...readChoicePaths(schema), schema.held_by].filter(Boolean)
        .some((idPath) => readIds(old.data, idPath).includes(String(oldValue)) && !readIds(scene.data, idPath).includes(String(oldValue)) && readIds(scene.data, idPath).length < readIds(old.data, idPath).length);
      return isLeft && animation.events[place].action === event.action && event[key] !== undefined && event[key] !== oldValue
        ? [`"${schema.title}" is now ${sayChoice(schema, event[key])} in animation ${at + 1}`] : [];
    }))];
  });
}

// Give me the words for the cards of a tour of faces that went over to the faces of a new photo, with the names no face was found for; "" for any other content.
function sayMovedFaces(before, data) {
  const [oldList, list] = [before?.faces, data?.faces];
  if (!Array.isArray(oldList) || !Array.isArray(list) || list.length === 0) {
    return "";
  }
  const lostList = oldList.filter((item) => !list.some((other) => other.id === item.id)).map((item) => item.name);
  return `The cards went to the faces of the new photo${lostList.length > 0 ? `; no face was found for ${joinWords(lostList)}` : ""}`;
}

// Give me the words for the one face frame of a tool that went over to a new photo, or went because the photo has no face; "" when another marked place went too.
function sayMovedFace(schema, before, data) {
  const isFrame = (face) => face !== null && typeof face === "object";
  if (!isFrame(before?.face) || isPlaceLeftWithOldPhoto(schema, {...before, face: undefined}, {...data, face: undefined})) {
    return "";
  }
  return isFrame(data?.face) ? "The frame round the face moved to the new photo" : "No face was found on the new photo, so no room is kept clear for one";
}

// Give me the words for the actions a change of the content took along ('Also gone: "Swap two cells" in animation 2'), then for the animations left
// with none, or "" when it took none. Before them it says when a new photo took the example's places along. `templateList` is the catalogue, for the names the menu gives the actions. The chalkboard's own
// buttons take one action each and say so themselves.
export function sayLostActions(before, after, templateList = []) {
  const oldScenes = new Map(before.scenes.map((scene) => [scene.id, scene]));
  const lostList = [];
  const goneList = [];
  const takenList = [];
  const joinedList = [];
  let placeWords = "";
  let goneWords = "";
  for (const scene of after.scenes) {
    const old = oldScenes.get(scene.id);
    if (!old || old === scene || old.template !== scene.template || scene.template === "chalkboard") {
      continue;
    }
    const entry = templateList.find((one) => one.name === scene.template);
    if (entry?.dataSchema && isPlaceLeftWithOldPhoto(entry.dataSchema, old.data, scene.data)) {
      placeWords = sayMovedFaces(old.data, scene.data) || sayMovedFace(entry.dataSchema, old.data, scene.data) || (JSON.stringify(old.data) === JSON.stringify(entry.example?.data) ? "The places marked on the example's photo are gone" : "The places marked on the old photo are gone");
    }
    goneList.push(...listItemsGoneAlong(entry?.dataSchema, old.data, scene.data));
    joinedList.push(...sayRejoined(entry?.dataSchema, old.data, scene.data));
    lostList.push(...listLostDataSteps(entry?.dataSchema, old.data, scene.data).map(({label, animation}) => `"${label}" in animation ${animation}`));
    if (old.animations.length !== scene.animations.length) {
      goneWords = sayGoneAnimations(old, scene);
      continue;
    }
    const actions = entry?.actions || {};
    takenList.push(...(entry ? listTakenOver(entry, old, scene) : []));
    scene.animations.forEach((animation, at) => {
      listLostActions(old.animations[at].events || [], animation.events || [])
        .forEach((name) => lostList.push(`"${sayAction(entry?.name, name, actions[name])}" in animation ${at + 1}`));
    });
  }
  const nameFirst = (wordList, more) => joinWords(wordList.length > MOST_NAMED_ACTIONS + 1
    ? [...wordList.slice(0, MOST_NAMED_ACTIONS), `${wordList.length - MOST_NAMED_ACTIONS} more${more}`] : wordList);
  return [placeWords, ...joinedList, goneList.length > 0 ? `Gone with it: ${nameFirst(goneList, "")}` : "", lostList.length > 0 ? `Also gone: ${nameFirst(lostList, " actions")}` : "",
          joinWords(takenList), goneWords, sayEmptiedAnimations(before, after)].filter(Boolean).join(". ");
}

// A kind of content the person has written nothing of yet starts from the contract's example of it (`example.by_kind`),
// so the picture shows a card to change rather than an error. A kind that holds words of theirs keeps them as they are.
function fillEmptyKind(entry, data) {
  const example = entry.example?.by_kind?.[data.kind];
  const hasOwn = Object.keys(example || {}).some((key) => key !== "kind" && data[key] !== undefined && data[key] !== "");
  return !example || hasOwn ? data : {...data, ...structuredClone(example)};
}

// Give me the animations of a content whose kind changed: the new kind's own actions, one to an animation, with the words and
// moods the scene had. An old empty animation past them is dropped.
function buildKindAnimations(animationList, actionList) {
  const spokenCount = animationList.reduce((found, animation, at) => (animation.words.trim() !== "" ? at : found), -1) + 1;
  return Array.from({length: Math.max(spokenCount, actionList.length)}, (_, at) => {
    const old = animationList[at] || {words: "", mood: "calm"};
    return {...old, events: at < actionList.length ? [{action: actionList[at]}] : []};
  });
}

// Give me a cell's target ("South|Jul") with the renamed row or column put in it: the target's part that stands where the renamed
// list's ids stand (the first part for the rows, the second for the columns). Any other target is left as it is.
function renameCellPart(entry, renamed, target) {
  const cells = Object.keys(entry.actions || {}).map((name) => findTargetCells(entry, name))
    .find((rule) => rule !== null && (rule.rows === renamed.idPath || rule.columns === renamed.idPath));
  const partList = typeof target === "string" && cells ? target.split(cells.join) : [];
  const place = cells && cells.rows === renamed.idPath ? 0 : 1;
  if (partList.length !== 2 || partList[place] !== renamed.oldId) {
    return target;
  }
  partList[place] = renamed.newId;
  return partList.join(cells.join);
}

const LAST_LIST_ID_PATH = /^(?:\w+\[\]\.)*(\w+)\[\]\.id$/;     // `phrases[].id`, or `frames[].slots[].id`: the `id` of every item of the last list
const DEEP_ID_PATH = /^(\w+)\.\.id$/;                          // `centre..id`: the `id` of every part below `centre`, at any depth

// Give me the keys of the lists, at any depth of a schema, whose items need an `id` of their own.
function listKeysOfListsWithIds(schema) {
  if (!isPlainRecord(schema)) {
    return [];
  }
  const isListWithIds = (child) => isPlainRecord(child) && child.type === "array" && isPlainRecord(child.items)
    && Array.isArray(child.items.required) && child.items.required.includes("id");
  const ownKeyList = Object.entries(schema.properties || {}).filter(([, child]) => isListWithIds(child)).map(([key]) => key);
  return [...ownKeyList, ...[schema.items, ...Object.values(schema.properties || {})].flatMap(listKeysOfListsWithIds)];
}

// Give me the word the contract uses for what each list of the content holds, by the list's key: {phrases: "phrase"}. A list inside
// a list (`frames[].slots[].id` names the `slots`) and every list below a part (`centre..id`: the branches) is named too.
export function listIdWordByList(entry) {
  const wordDict = {};
  for (const [kind, idPath] of Object.entries(entry.ids || {})) {
    const named = LAST_LIST_ID_PATH.exec(idPath);
    if (named) {
      wordDict[named[1]] = kind;
    }
    const deep = DEEP_ID_PATH.exec(idPath);
    if (deep) {
      listKeysOfListsWithIds((((entry.dataSchema || {}).properties) || {})[deep[1]]).forEach((key) => { wordDict[key] = kind; });
    }
  }
  return wordDict;
}

// Give me the word a list's new item's id starts from when the contract names none for its list: the list's key without its plural
// ("pendulums" gives "pendulum", "children" "child").
export function sayIdWordOfKey(key) {
  const word = String(key ?? "item");
  if (word === "children") {
    return "child";
  }
  if (/ies$/.test(word)) {
    return `${word.slice(0, -3)}y`;
  }
  return /[^s]s$/.test(word) ? word.slice(0, -1) : word;
}

// Add to `knownIds` every value of an `id` field found anywhere in the data, however deep (a memory frame's slot).
export function collectIdFields(value, knownIds) {
  if (Array.isArray(value)) {
    value.forEach((item) => collectIdFields(item, knownIds));
  } else if (value && typeof value === "object") {
    Object.entries(value).forEach(([name, child]) => {
      if (name === "id" && (typeof child === "string" || typeof child === "number")) {
        knownIds.add(String(child));
      } else {
        collectIdFields(child, knownIds);
      }
    });
  }
}

// Give me what an action's targets text asks for: "none" (it takes no target), "optional" (a target or none, and none
// means all), "values" (a typed list of numbers and words), or "required" (at least one id).
export function describeTargetNeed(targetsText) {
  const text = String(targetsText || "").trim();
  if (/^none\b/.test(text)) {
    return "none";
  }
  if (text.startsWith("[")) {
    return "values";
  }
  return /^anything\b/.test(text) || /(\bor|[;,]) none\b/.test(text) ? "optional" : "required";
}

// Give me what an action with no target chosen does, in the contract's own words: "or none for the critical path" gives
// "the critical path", "or none (back to the whole recording)" gives "back to the whole recording"; without such words, "all".
// A zoom with no place read "none chosen: all" where it goes back to the whole recording.
export function sayNoneMeaning(targetsText) {
  const found = /(?:\bor|[;,]) none (?:for (.+)|\((.+)\))$/.exec(String(targetsText || "").trim());
  return found ? (found[1] ?? found[2]).trim() : "all";
}

// Give me a new event of an action: an action that needs a target (one that takes ids, or numbers the content counts:
// `isNumbered`) starts with the first one the tool offers for it.
export function buildNewAction(actionName, targetsText, offeredIdList, isNumbered = false) {
  const needsTarget = describeTargetNeed(targetsText) === "required" || isNumbered;
  return {action: actionName, targets: needsTarget && offeredIdList.length > 0 ? [offeredIdList[0]] : []};
}

// Give me the event changed to another action: the targets the new action offers stay, the others go; an action that
// takes none holds none, and typed values, or an action with no ids to pick from, keep what was typed.
export function changeEventAction(event, actionName, targetsText, offeredIdList) {
  const need = describeTargetNeed(targetsText);
  if (!Array.isArray(event.targets)) {
    return {...event, action: actionName};
  }
  if (need === "none") {
    return {...event, action: actionName, targets: []};
  }
  if (need === "values" || offeredIdList.length === 0) {
    return {...event, action: actionName};
  }
  const offeredSet = new Set(offeredIdList.map(String));
  return {...event, action: actionName, targets: event.targets.filter((target) => offeredSet.has(String(target)))};
}

// Give me the targets the contract names for an action as the only ones it takes (the chapter's `card` and `subtitle`).
export function listFixedTargets(entry, actionName) {
  const action = (entry.actions || {})[actionName];
  return action && Array.isArray(action.fixed_targets) ? action.fixed_targets : [];
}

// Give me the contract's `target_numbers` of an action when it holds for the scene's content, else null. The key is
// `{list: "stops", from: 1}` (one number for each item of a list) or `{chars_of: "bits", from: 0}` (one for each character
// of a text); its own `shown_for` (`{"kind": ["array"]}`) limits it to the kinds of content whose count stays as written
// (the cells of a stack change with each push and pop, so a stack has no numbers to count).
export function findTargetNumberRule(entry, actionName, data) {
  const rule = ((entry.actions || {})[actionName] || {}).target_numbers;
  return rule && isShownForRecord(rule, entry.dataSchema || {}, data) ? rule : null;
}

// Give me the numbers a contract's `target_numbers` names for an action, counted from the scene's content: the stops 1 to 4
// of an agenda, the bits 0 to 7 of a row, the cells 0 to 5 of an array, the buckets 0 to 3 of a table (`count_of`: the number the
// content holds at a path, or the largest of several paths: a table's buckets, and the buckets it has after it grows). A rule with
// `changed_by` (`{"insert": 1, "remove": -1}`: the linked list's nodes) counts what the list holds at that moment: the events played
// before it (`priorEvents`, in play order) that grow or shrink it are counted. None when the action has no such key.
export function listTargetNumbers(entry, actionName, data, priorEvents = []) {
  const rule = findTargetNumberRule(entry, actionName, data);
  if (!rule) {
    return [];
  }
  if (rule.count_of !== undefined) {
    const countList = [rule.count_of].flat().map((path) => readDataNumber(data, path)).filter((count) => count !== undefined);
    return Array.from({length: countList.length > 0 ? Math.max(...countList) : 0}, (_, place) => rule.from + place);
  }
  return orderPlaces(rule, Array.from({length: countListAtMoment(rule, data, priorEvents)}, (_, place) => rule.from + place));
}

// Give me the places in the order the picture shows them: digits counted from the right (`place_values: 2`, the base they count in) stand from the
// highest to the lowest.
const orderPlaces = (rule, numberList) => (rule.place_values === undefined ? numberList : [...numberList].reverse());

// Give me the offered targets with the one a new action starts with in front: the lowest digit of a row (`place_values`), or the last thing of the list
// that still holds one of what is counted there (`starts_at: "last"` with `changes_count: {"add": 1, "remove": -1}`: the outermost shell with an electron).
export function startWithOwn(entry, actionName, offeredIdList, data, priorEvents = []) {
  const rule = findTargetNumberRule(entry, actionName, data);
  const countAt = (number) => priorEvents.filter((event) => event.targets?.[0] === number)
    .reduce((count, event) => count + (rule.changes_count?.[event.action] ?? 0), data[rule.list][number - rule.from]);
  const start = rule?.place_values !== undefined ? offeredIdList.at(-1) : rule?.starts_at === "last" ? offeredIdList.findLast((number) => countAt(number) > 0) : undefined;
  return start === undefined ? offeredIdList : [start, ...offeredIdList.filter((id) => id !== start)];
}

// Give me how many items a rule's list (`list`) or text (`chars_of`) of the content holds at the moment after `priorEvents`: its length,
// plus the change each earlier event of an action the rule's `changed_by` names brings (an insert adds one, a remove takes one), never
// below none.
function countListAtMoment(rule, data, priorEvents) {
  const source = (data || {})[rule.list ?? rule.chars_of];
  let count = Array.isArray(source) || typeof source === "string" ? source.length : 0;
  for (const event of priorEvents) {
    const change = isPlainRecord(rule.changed_by) ? rule.changed_by[event.action] : undefined;
    if (typeof change === "number") {
      count = Math.max(0, count + change);
    }
  }
  return count;
}

// Give me the most targets an action takes: the contract's `max_targets`, or 1 for an action whose words say it takes one thing
// ("one box id"), so a click on another thing changes over to it instead of naming two; undefined for no limit.
function findMostTargets(action) {
  return action?.max_targets ?? (/^one\b/.test(String(action?.targets || "").trim()) ? 1 : undefined);
}

// Give me what the page needs to know of an action's targets: what they need (`need`), the words shown under the typed box
// (`hint`: the contract's own `targets` words, or its `target_hint` where those are written for the models), how many it takes
// (`maxTargets`, `findMostTargets`), whether `anything` is all it says (the page then reads no particular
// target), whether at least one is needed (an action that takes ids, or numbers) and whether the order of the targets is the order
// the page plays them in (`ordered_targets`: a packet's links), so the buttons show it.
export function describeTargetRule(entry, actionName, data) {
  const action = (entry.actions || {})[actionName] || {};
  const words = String(action.targets || "").trim();
  const need = describeTargetNeed(words);
  const startId = findPathStartId(entry, actionName, data);
  return {need, ...(need === "optional" ? {noneMeaning: sayNoneMeaning(words)} : {}),
          hint: typeof action.target_hint === "string" ? action.target_hint : words, maxTargets: findMostTargets(action),
          isOrdered: action.ordered_targets === true, ...(action.min_targets === undefined ? {} : {minTargets: action.min_targets}),
          ...(startId === undefined ? {} : {startId}),
          isAnything: /^anything\b/.test(words),
          isOfIds: action.target_ids !== undefined || listTargetSlots(entry, actionName, data).length > 0,
          isRequired: need === "required" || findTargetNumberRule(entry, actionName, data) !== null};
}

// Give me the steps of a path an action plays that no flow of the content follows, as [{fromId, toId, fromLabel, toLabel}]: the action's
// `path_through` (`{list: "links", from: "from", to: "to"}`) names the list whose flows join the boxes, and each two targets next to each other
// are a step that needs a flow from the first to the second (the way back is no flow). A tree names its top node instead (`{tree: "root",
// children: "children", id: "id"}`): each step needs the second node to be a child of the first. Labels are the words the form shows the
// boxes by. An action with no such key has no path to break.
export function listBrokenPathSteps(entry, actionName, data, targets) {
  const rule = ((entry.actions || {})[actionName] || {}).path_through;
  if (!isPlainRecord(rule) || !Array.isArray(targets)) {
    return [];
  }
  const flowSet = new Set();
  if (typeof rule.tree === "string") {
    const addBranches = (node) => {
      for (const child of (isPlainRecord(node) && Array.isArray(node[rule.children]) ? node[rule.children] : []).filter(isPlainRecord)) {
        flowSet.add(`${node[rule.id]}>${child[rule.id]}`);
        addBranches(child);
      }
    };
    addBranches((data || {})[rule.tree]);
  } else {
    ((data || {})[rule.list] || []).filter(isPlainRecord).forEach((flow) => flowSet.add(`${flow[rule.from]}>${flow[rule.to]}`));
  }
  const labelOf = (id) => collectTargetChoices(entry, data).find((choice) => choice.id === id)?.label ?? id;
  const idList = targets.map(String);
  return idList.slice(1).map((toId, place) => ({fromId: idList[place], toId})).filter((step) => !flowSet.has(`${step.fromId}>${step.toId}`))
    .map((step) => ({...step, fromLabel: labelOf(step.fromId), toLabel: labelOf(step.toId), ...(typeof rule.tree === "string" ? {isBranch: true} : {})}));
}

// Give me the kind of a place of an action's `target_slots`, by the key that names it: `ids` (a choice of the ids of one kind, a branch
// and then a commit; with `optional` it may be left out: the layer a packet stops at), `names` (a choice of fixed words: an arrow's
// name), `text` (a text of at most that many characters: a packet's words), `value` (a number or a word: a node's value), `number` (a
// number inside the range the key gives: a matrix item's place) or `positions` (a choice of the places of a list at that moment: a
// node of the linked list; with `or_null` it may be "none", saved as null). Nothing for a place with none of these.
export function readSlotKind(slot) {
  if (typeof slot.ids === "string" && slot.ids !== "") {
    return "ids";
  }
  if (Array.isArray(slot.names) && slot.names.length > 0) {
    return "names";
  }
  if (Number.isInteger(slot.text) && slot.text > 0) {
    return "text";
  }
  if (slot.value === true) {
    return "value";
  }
  if (isPlainRecord(slot.number)) {
    return "number";
  }
  const rule = slot.positions;      // the places of a list (`list`), of a text's characters (`chars_of`: a row of bits) or up to a number the content holds (`count_of`: the buckets)
  return isPlainRecord(rule) && (typeof rule.list === "string" || typeof rule.chars_of === "string" || rule.count_of !== undefined) ? "positions" : null;
}

// Give me the places of an action whose targets are an ordered list of different kinds of value, as [{title, ...the kind's key}]: the
// contract's `target_slots` (git history `branch`: "Branch" of kind of id `branch`, then "Starts on" of kind `commit`; the layer stack's
// `down`: a packet's text, then the layer it stops at), each place with its title and the key of its kind (readSlotKind). None for an
// action with no such key, or one whose key holds a place that names no title or no kind (a half-written key shows nothing, not half of
// a list). A place with a `shown_for` ({"kind": ["bars"]}: the gauge's bar, which only a gauge of bars has) belongs to the action only while the
// scene's content (`data`) is of that kind; without `data` every place is given.
export function listTargetSlots(entry, actionName, data) {
  const slotList = ((entry.actions || {})[actionName] || {}).target_slots;
  const isWhole = Array.isArray(slotList) && slotList.length > 0
    && slotList.every((slot) => isPlainRecord(slot) && typeof slot.title === "string" && slot.title !== "" && readSlotKind(slot) !== null);
  const shown = isWhole && data !== undefined ? slotList.filter((slot) => isShownForRecord(slot, entry.dataSchema || {}, data)) : slotList;
  return isWhole ? shown.map((slot) => ({...slot})) : [];
}

// Give me the places a `positions` place of an action chooses from, as numbers: from its `from` (0) one for each item its list holds at
// that moment (`priorEvents` are the events played before it, `changed_by` counts the ones that add or take an item), and one more at
// the end when `past_end` is true (an insert may go after the last node).
function listSlotPositions(slot, data, priorEvents) {
  const rule = slot.positions;
  const from = typeof rule.from === "number" ? rule.from : 0;
  if (rule.count_of !== undefined) {      // the places up to the number the content holds (a table's buckets, and the buckets it has after it grows: the largest)
    const countList = [rule.count_of].flat().map((path) => readDataNumber(data, path)).filter((count) => count !== undefined);
    return Array.from({length: countList.length > 0 ? Math.max(...countList) : 0}, (_, place) => from + place);
  }
  return orderPlaces(rule, Array.from({length: countListAtMoment(rule, data, priorEvents) + (rule.past_end === true ? 1 : 0)}, (_, place) => from + place));
}

// Give me, for each place of an action's `target_slots`, the numbers a `positions` place chooses from (an empty list for any other kind).
export function listSlotPositionLists(entry, actionName, data, priorEvents = []) {
  return listTargetSlots(entry, actionName, data).map((slot) => (readSlotKind(slot) === "positions" ? listSlotPositions(slot, data, priorEvents) : []));
}

// Give me the words for the places an action chooses from, by place: what stands there at that moment ("Ben (1)"), and for a place a new thing
// goes to what it comes before ("before Ben (1)", "at the end (4)"). `slotPlace` is the place in the action's `target_slots`, null for an action
// whose targets are all places. Nothing for places of a text, of a count, or of things that have no words.
export function listPlaceLabels(entry, actionName, slotPlace, data, priorEvents = []) {
  const rule = slotPlace === null ? findTargetNumberRule(entry, actionName, data) : listTargetSlots(entry, actionName, data)[slotPlace]?.positions;
  if (rule?.place_values !== undefined) {      // a digit is known by what it is worth: 128, 64 ... 1
    return Object.fromEntries(Array.from(String(data?.[rule.chars_of] ?? ""), (_, place) => [(rule.from ?? 0) + place, String(rule.place_values ** place)]));
  }
  const source = data?.[rule?.list];
  const countRule = entry.dataSchema?.properties?.[rule?.list]?.counts;
  if (countRule && Array.isArray(source)) {
    return Object.fromEntries(source.map((count, place) => [(rule.from ?? 0) + place, sayCount(countRule, count, place)]));
  }
  if (!Array.isArray(source)) {
    return {};
  }
  const shownKey = entry.dataSchema?.properties?.[rule.list]?.shown_text;
  const values = playList(source.map((item) => (isPlainRecord(item) ? item[shownKey] : item)), shownKey ? [] : priorEvents);
  const from = typeof rule.from === "number" ? rule.from : 0;
  const isNamed = (value) => ["string", "number"].includes(typeof value) && String(value) !== "";
  const labelList = values.map((value, place) => [from + place, isNamed(value) ? `${rule.past_end ? "before " : ""}${value} (${from + place})` : String(from + place)]);
  return Object.fromEntries([...labelList, ...(rule.past_end ? [[from + values.length, `at the end (${from + values.length})`]] : [])]);
}

// Give me the ids of one kind (`idKind`) that the scene's parts hold, in the order the parts come.
function listIdsOfKind(choiceList, idKind) {
  return choiceList.filter((choice) => choice.idKind === idKind).map((choice) => choice.id);
}

// Does a place of an action's `target_slots` hold a value of its kind that the content has: an id of its kind, one of its fixed names,
// a text or a value that is not empty, a number inside its range, a position the list holds at that moment (`positionList`, null when
// the place may be `or_null`)?
export function isSlotValueHeld(slot, value, choiceList, positionList = []) {
  switch (readSlotKind(slot)) {
    case "ids":
      return value === null ? slot.or_null !== undefined : listIdsOfKind(choiceList, slot.ids).includes(String(value));     // `or_null`: the place may be none (a cut arrow)
    case "names":
      return slot.names.includes(value);
    case "text":
    case "value":
      return (typeof value === "string" || typeof value === "number") && String(value) !== "";
    case "number":
      return typeof value === "number" && !Number.isNaN(value) && value >= (slot.number.minimum ?? -Infinity) && value <= (slot.number.maximum ?? Infinity);
    case "positions":
      return value === null ? slot.or_null !== undefined : positionList.includes(value);
    default:
      return false;
  }
}

// Give me the value a new action starts a place of its `target_slots` with, for any kind but an id: its `default`, else the first of its
// fixed names, the least of its range, the first position (the last one for a place that may go past the end), or null for a position
// the list has none of when the place may be none. A place whose value goes on from the one shown (`goes_on`: a clock's next time) starts there: `context`
// holds the content and the targets of the last such action before it.
function startSlotValue(slot, positionList, {data, lastValue} = {}) {
  const next = slot.goes_on && data ? findNextTime(slot.goes_on, data[slot.goes_on.from], lastValue) : undefined;
  if (next !== undefined) {
    return next;
  }
  switch (readSlotKind(slot)) {
    case "names":
      return slot.names[0];
    case "text":
    case "value":
      return slot.default ?? "";
    case "number":
      return slot.default ?? slot.number.minimum ?? 0;
    case "positions":
      if (positionList.length === 0) {
        return slot.or_null !== undefined ? null : "";
      }
      return slot.positions.past_end === true || slot.positions.place_values !== undefined ? positionList[positionList.length - 1] : positionList[0];
    default:
      return "";
  }
}

// Give me the targets of an action put in the order of its places. A place of ids takes the first target that is an id of its kind and
// is not yet in a place before it, else the first id of its kind the earlier places do not hold (else the first); a target that is no
// id of any place (a number, a missing value) is dropped; an action with a place whose kind the content holds no id of arranges
// nothing: an empty list. A place of ids that may be left out (`optional`) keeps only the id the same place of the earlier action held,
// else it and the places after it are left out. Any other place keeps the value the same place of the earlier action held when it is of
// the same kind and fits (`context.previousSlotList`, the earlier action's places), else starts as startSlotValue says
// (`context.positionLists` are the numbers each place of positions chooses from).
export function arrangeTargetsInSlots(slotList, choiceList, targets, context = {}) {
  const heldList = Array.isArray(targets) ? targets : [];
  const given = heldList.filter((target) => target !== null && target !== undefined).map(String);
  const used = [];
  const arranged = [];
  for (const [place, slot] of slotList.entries()) {
    const kind = readSlotKind(slot);
    const positionList = (context.positionLists || [])[place] || [];
    const previousSlot = context.previousSlotList?.[place];
    // a number goes along only into a box of the same name: a matrix's first number is no angle
    const isSameKind = previousSlot !== undefined && readSlotKind(previousSlot) === kind && (kind !== "number" || previousSlot === slot || previousSlot.title === slot.title);
    const carried = isSameKind ? heldList[place] : undefined;
    if (kind === "ids" && slot.optional === undefined) {
      const idList = listIdsOfKind(choiceList, slot.ids);
      if (slot.or_null !== undefined && (carried === null || idList.length === 0)) {     // a place that may be none (a cut arrow) keeps none, and is none when the content holds nothing to choose
        arranged.push(null);
      } else if (idList.length === 0) {
        return [];
      } else {
        const found = given.find((target) => idList.includes(target) && !used.includes(target)) ?? idList.find((id) => !used.includes(id)) ?? idList[0];
        used.push(found);
        arranged.push(found);
      }
    } else if (kind === "ids") {
      if (carried === undefined || carried === null || !isSlotValueHeld(slot, carried, choiceList)) {
        break;
      }
      arranged.push(String(carried));
    } else if (slot.optional !== undefined) {      // a place that may be left out (a second cell, a bucket) keeps what the earlier action held there, else it and the ones after it are left out
      if (carried === undefined || carried === null || !isSlotValueHeld(slot, carried, choiceList, positionList)) {
        break;
      }
      arranged.push(carried);
    } else {
      const isTaken = (position) => kind === "positions" && slotList.some((other, at) => at < place && other.positions?.list === slot.positions.list && arranged[at] === position);
      const freeList = positionList.filter((position) => !isTaken(position));      // two places of one list start as two different things (the cells of a swap)
      arranged.push(carried !== undefined && isSlotValueHeld(slot, carried, choiceList, positionList) ? carried
        : startSlotValue(slot, freeList.length > 0 ? freeList : positionList, {data: context.data, lastValue: context.lastTargets?.[place]}));
    }
  }
  return arranged;
}

// Give me the targets with the value at one place changed to `value`: the other places keep what they hold, even a wrong one (it stays
// marked until it is chosen again), and a place the targets lack gets the first id of its kind, or what startSlotValue gives. An empty
// value at a place of ids that may be left out leaves it out, and the places after it too (a range with no start has no end).
export function changeSlotTarget(slotList, choiceList, targets, slotIndex, value, context = {}) {
  const held = Array.isArray(targets) ? targets : [];
  const isLeftOut = value === "" && slotList[slotIndex].optional !== undefined;
  const changed = slotList.map((slot, place) => {
    if (place > slotIndex && isLeftOut && slot.optional !== undefined) {
      return undefined;
    }
    if (place === slotIndex) {
      if (value === "" && readSlotKind(slot) === "ids" && slot.optional === undefined && slot.or_null !== undefined) {
        return null;                                    // a choice of ids that may be none: none is saved as null
      }
      return value === "" && slot.optional !== undefined ? undefined : value;
    }
    if (held[place] !== undefined && (held[place] !== null || slot.or_null !== undefined)) {
      return held[place];
    }
    if (slot.optional !== undefined) {
      return undefined;                                  // a place that may be left out stays left out until it is chosen
    }
    if (readSlotKind(slot) === "ids") {
      return listIdsOfKind(choiceList, slot.ids)[0] ?? "";
    }
    return startSlotValue(slot, (context.positionLists || [])[place] || []);
  });
  while (changed.length > 0 && changed[changed.length - 1] === undefined) {
    changed.pop();
  }
  return changed;
}

// Give me the event with the targets of an action put in the order of its places (the action's `target_slots`); an event of any other
// action is given back as it is. `priorEvents` are the events played before it (the nodes of a list at that moment), `previousAction` the
// action the event had before it changed to this one.
export function arrangeEventTargets(entry, data, event, priorEvents = [], previousAction = event.action) {
  const slotList = listTargetSlots(entry, event.action, data);
  if (slotList.length === 0) {
    return event;
  }
  const context = {positionLists: listSlotPositionLists(entry, event.action, data, priorEvents),
                   data, lastTargets: priorEvents.findLast((prior) => prior.action === event.action)?.targets,
                   previousSlotList: previousAction === event.action ? slotList : listTargetSlots(entry, previousAction, data)};
  return {...event, targets: arrangeTargetsInSlots(slotList, collectTargetChoices(entry, data), event.targets, context)};
}

// Give me the contract's `target_cells` of an action when it is whole, else null: `{rows: "rows[]", columns: "columns[]", join: "|"}`
// says an action may name one cell of a grid by a row's id and a column's id joined by `|` ("South|Jul"), the ids being the values of
// the two lists of the content.
export function findTargetCells(entry, actionName) {
  const rule = ((entry.actions || {})[actionName] || {}).target_cells;
  const isWhole = isPlainRecord(rule) && [rule.rows, rule.columns, rule.join].every((part) => typeof part === "string" && part !== "");
  return isWhole ? rule : null;
}

// Give me the rows and the columns the content holds for an action's cells, as {rowList, columnList, join} (each part {id, label}), or
// null when the action names no cells.
export function listTargetCells(entry, actionName, data) {
  const rule = findTargetCells(entry, actionName);
  if (!rule) {
    return null;
  }
  return {rowList: listChoicesFrom(entry.dataSchema, data, rule.rows), columnList: listChoicesFrom(entry.dataSchema, data, rule.columns), join: rule.join};
}

// Give me {rowId, columnId} when the target names a cell the content holds (a row and a column joined by the rule's `join`); null for any
// other target, a cell whose row or column the content no longer holds included.
export function readCellTarget(cells, target) {
  const partList = String(target).split(cells.join);
  if (partList.length !== 2) {
    return null;
  }
  const isHeld = cells.rowList.some((row) => row.id === partList[0]) && cells.columnList.some((column) => column.id === partList[1]);
  return isHeld ? {rowId: partList[0], columnId: partList[1]} : null;
}

// Give me the buttons' sections of an action whose contract titles them (`target_group_titles`: `{tile: "Tiles", link: "Links"}`, the kind
// of id and the title over its buttons), as [{title, idList}] in the contract's order, a kind the content holds no id of left out; none
// (undefined) for an action with no such key.
export function listTargetGroups(entry, actionName, data) {
  const titleDict = ((entry.actions || {})[actionName] || {}).target_group_titles;
  if (!isPlainRecord(titleDict)) {
    return undefined;
  }
  const choiceList = collectTargetChoices(entry, data);
  const offeredSet = new Set(listActionTargetIds(entry, actionName, data));
  return Object.entries(titleDict)
    .map(([idKind, title]) => ({title, idList: choiceList.filter((choice) => choice.idKind === idKind && offeredSet.has(choice.id)).map((choice) => choice.id)}))
    .filter((section) => section.idList.length > 0);
}

// Give me the settings of an action besides its targets that the contract describes (`event_fields`: the host that raises a hologram,
// the label under it), as [{key, schema}] with each field's schema like a data field's (`title`, `type`, `enum`, `choose_from`, `default`)
// and `required: true` where the page needs it.
export function listEventFields(entry, actionName) {
  const fieldDict = ((entry.actions || {})[actionName] || {}).event_fields;
  return isPlainRecord(fieldDict) ? Object.entries(fieldDict).filter(([, schema]) => isPlainRecord(schema)).map(([key, schema]) => ({key, schema})) : [];
}

// Give me the choices of a box of fixed names whose contract says which list holds them (`held_by`: a host is chosen only while the cast
// holds them): a name the list can hold is offered while it does; a name of another kind (the camera, the middle) always is.
export function listHeldChoices(dataSchema, data, schema) {
  const named = readListIdPath(schema.held_by);
  const itemSchema = named ? dataSchema?.properties?.[named.listKey]?.items : undefined;
  const nameList = (named?.idKey === null ? itemSchema?.enum : itemSchema?.properties?.[named?.idKey]?.enum) || [];
  const heldList = listChoicesFrom(dataSchema, data, schema.held_by).map((choice) => String(choice.id));
  return schema.enum.filter((option) => !nameList.includes(option) || heldList.includes(String(option)));
}

// Give me the value a new event starts with for one setting the contract's `event_fields` makes required: its `default`, else the first
// id of the list it chooses from, else the first of its choices, else an empty text.
function startEventField(entry, data, schema) {
  if (schema.default !== undefined) {
    return schema.default;
  }
  if (schema.choose_from) {
    return listChoicesFrom(entry.dataSchema, data, schema.choose_from)[0]?.id ?? "";
  }
  return Array.isArray(schema.enum) ? schema.enum[0] : schema.type === "string" ? "New" : "";      // words the action needs: seen at once, and typed over
}

// Give me the event after a new action or a change of action: its targets in the order of the action's places (arrangeEventTargets),
// each setting the action requires started with a value that exists (a hologram opens from a host of the cast), and the settings of
// the action it came from (`previousAction`) that the new one lacks taken away. `priorEvents` are the events played before it (the nodes a
// list holds at that moment).
export function completeEvent(entry, data, event, previousAction = event.action, priorEvents = []) {
  const arranged = arrangeEventTargets(entry, data, event, priorEvents, previousAction);
  const keptKeySet = new Set(listEventFields(entry, event.action).map((field) => field.key));
  const completed = {...arranged};
  if (previousAction !== event.action) {
    for (const {key} of listEventFields(entry, previousAction)) {
      if (!keptKeySet.has(key)) {
        delete completed[key];
      }
    }
  }
  for (const {key, schema} of listEventFields(entry, event.action)) {
    if (schema.required === true && completed[key] === undefined) {
      completed[key] = startEventField(entry, data, schema);
    }
  }
  const startId = findPathStartId(entry, event.action, data);
  if (startId !== undefined && Array.isArray(completed.targets) && String(completed.targets[0]) !== startId) {
    completed.targets = [startId, ...completed.targets];      // a walk down a tree starts at the top node, whatever the action was before
  }
  return completed;
}

const heldActionDict = new WeakMap();      // what an event held under each action it had before, kept beside the event and never saved with the scene

// Give me the event that was changed (`next`), knowing the actions the old one had before, so a change of action still finds its way back.
export function keepHeldActions(old, next) {
  if (next !== old && heldActionDict.has(old)) {
    heldActionDict.set(next, heldActionDict.get(old));
  }
  return next;
}

// Give me the event changed to another action by the person: with the targets and settings it had when it last was that action, else as a new
// action starts. `offeredIdList` are the ids the new action offers, `priorEvents` the events played before it.
export function switchEventAction(entry, data, event, actionName, offeredIdList, priorEvents = []) {
  const heldDict = heldActionDict.get(event) || {};
  const held = heldDict[actionName];
  const targetsText = (entry.actions[actionName] || {}).targets;
  const back = held && {...held, ...(event.at === undefined ? {} : {at: event.at})};      // the moment it plays at is the event's, whatever it does
  const switched = back ? completeEvent(entry, data, dropLostTargets(entry, data, back), actionName, priorEvents)
    : completeEvent(entry, data, changeEventAction(dropOwnWords(entry, event), actionName, targetsText, offeredIdList), event.action, priorEvents);
  // an action on one of the counted things (a shell) names one at once: with none the picture is refused
  const isUnnamed = findTargetNumberRule(entry, actionName, data)?.starts_at !== undefined && (switched.targets || []).length === 0;
  const named = isUnnamed ? {...switched, targets: offeredIdList.slice(0, 1)} : switched;
  heldActionDict.set(named, {...heldDict, [event.action]: event});
  return named;
}

const LEAST_WORDS_LETTERS = 10;      // a box this long takes a sentence about its action; a shorter one a letter or a sign

// Give me the event without the free words typed for its action ("Apply the matrix A" over a move): they say nothing true of another one.
function dropOwnWords(entry, event) {
  const wordKeys = listEventFields(entry, event.action)
    .filter(({schema}) => schema.type === "string" && schema.maxLength >= LEAST_WORDS_LETTERS && !schema.enum && schema.choose_from === undefined && schema.pattern === undefined)
    .map(({key}) => key);
  return Object.fromEntries(Object.entries(event).filter(([key]) => !wordKeys.includes(key)));
}

// Give me the event without the targets that name a thing the content no longer holds; an action of typed values keeps them all.
function dropLostTargets(entry, data, event) {
  const {need} = describeTargetRule(entry, event.action, data);
  const isNamed = Array.isArray(event.targets) && need !== "values" && need !== "none" && listTargetSlots(entry, event.action, data).length === 0;
  const offeredSet = new Set(listActionTargetIds(entry, event.action, data).map(String));
  return isNamed && offeredSet.size > 0 ? {...event, targets: event.targets.filter((target) => offeredSet.has(String(target)))} : event;
}

// Give me the id of the top node of the tree an action walks down (`path_through: {tree: "root", ...}`), or undefined for an action that
// walks no tree or a content with no top node. A walk starts there: the first step of a path is the one from the top node.
export function findPathStartId(entry, actionName, data) {
  const rule = ((entry.actions || {})[actionName] || {}).path_through;
  const top = isPlainRecord(rule) && typeof rule.tree === "string" && isPlainRecord(data) ? data[rule.tree] : undefined;
  return isPlainRecord(top) && ["string", "number"].includes(typeof top[rule.id]) ? String(top[rule.id]) : undefined;
}

export const TARGET_LABEL_CHARS = 24;     // a target button's text is cut at a word before this many characters: the details panel's width holds about three such buttons in a row

// Give me a text of a part as short as a button holds: cut at a word, with "…" at the cut.
function shortenTargetText(text) {
  if (text.length <= TARGET_LABEL_CHARS) {
    return text;
  }
  const lastSpace = text.lastIndexOf(" ", TARGET_LABEL_CHARS);
  return `${text.slice(0, lastSpace > 0 ? lastSpace : TARGET_LABEL_CHARS)}…`;
}

// Give me one target a list's item offers: its id, its kind when it has one, and the button's text. When the contract names
// the field that holds the item's shown text (`shown_text` on the list: "name"), the button shows that text, with the item's
// kind in brackets only when it has one; without it, an item with a kind and a text (or the hint in an empty box) is shown as
// "Sign in (button)". The id is in the tooltip beside any text; an item with no text is shown by its id.
function describeItemChoice(item, idKey, shownKey) {
  const id = String(item[idKey]);
  const itemKind = typeof item.kind === "string" ? item.kind : undefined;
  const drawnText = shownKey ? readShownText(item, shownKey) : item.placeholder || item.text;
  const shownText = typeof drawnText === "string" ? dropStars(drawnText) : drawnText;
  const isTextShown = typeof shownText === "string" && shownText !== "" && (Boolean(shownKey) || Boolean(itemKind));
  if (isTextShown) {
    // a cut text keeps its whole words in the tooltip: "Delivered, in parts or…" and its id alone told two buttons apart badly
    const title = shownText.length > TARGET_LABEL_CHARS ? `${shownText} (${id})` : id;
    const isKindSaid = itemKind === undefined || itemKind.toLowerCase() === shownText.trim().toLowerCase();      // "Model (model)" says it twice
    return {id, itemKind, label: isKindSaid ? shortenTargetText(shownText) : `${shortenTargetText(shownText)} (${itemKind})`, title};
  }
  return {id, itemKind, label: id, title: undefined};
}

// Give me the name of an item that has no words of its own, by its list's `item_name` ({"word": "Event", "boxes": ["year", "caption"]}): what stands in those
// boxes ("1958, Lisbon"), else the word with its place in the list ("Event 2"). `word_by` gives each choice of a box a word of its own ({"shape": {"box": "Box"}}).
// `counts_alike`: only things of one word are counted, so the one bench of a park is "Bench", and two are "Bench 1" and "Bench 2".
// A box may lie in a part of the item ("request.path"); `between` stands between the boxes in place of the comma ("POST /orders").
export function sayNumberedItem({word, boxes = [], between = ", ", word_by: wordBy = {}, counts_alike: isCountedAlike = false}, item, place, itemList = []) {
  const readWord = (one) => Object.entries(wordBy).map(([key, wordDict]) => wordDict[one?.[key]]).find((found) => found !== undefined) ?? word;
  const readBox = (one, path) => path.split(".").reduce((held, key) => held?.[key], one);
  const readBoxes = (one) => boxes.map((path) => String(readBox(one, path) ?? "").trim()).filter(Boolean).join(between);
  const isAlike = (one) => readBoxes(one) === "" && readWord(one) === readWord(item);
  const [count, number] = isCountedAlike ? [itemList.filter(isAlike).length, itemList.slice(0, place).filter(isAlike).length + 1] : [Infinity, place + 1];
  return readBoxes(item) || (count < 2 ? readWord(item) : `${readWord(item)} ${number}`);
}

// Give me the name of an item by what it is and where, from its list's `kind_names` ({"angle": ["Angle at {at}"], "polygon": ["Triangle {points:3}", "Shape
// {points}"]}): the first of its kind's names whose boxes are filled ("Triangle ABC"; `:3`, with that many things), else that name's first words; "" for no name.
export function sayKindName(nameDict, item) {
  const wordsList = nameDict?.[item?.kind] ?? [];
  const readBox = (key, count) => {
    const held = [item[key]].flat().filter((part) => part !== undefined && part !== null && part !== "");
    return held.length === 0 || (count !== undefined && held.length !== Number(count)) ? undefined : held.join("");
  };
  const isFilled = (words) => [...words.matchAll(/\{(\w+)(?::(\d+))?\}/g)].every(([, key, count]) => readBox(key, count) !== undefined);
  const chosen = wordsList.find(isFilled);
  return chosen === undefined ? (wordsList[0] ?? "").replace(/( (at|round|through|on|from|of|and))? ?\{.*$/, "") : chosen.replace(/\{(\w+)(?::(\d+))?\}/g, (_, key, count) => readBox(key, count));
}

// Give me the words for an item of a list that joins two others and has no words of its own ("Frankfurt → New York" for a route), or "".
function sayEndsOf(item, dataSchema, data, listKey) {
  return item?.from !== undefined && item?.to !== undefined ? sayItemByChoices(item, dataSchema?.properties?.[listKey]?.items, dataSchema, data) ?? "" : "";
}

// Give me the choice of an item under the words of its two ends, where only its id would name it.
function nameByTwoEnds(choice, item, dataSchema, data, listKey) {
  const words = choice.label === choice.id ? sayEndsOf(item, dataSchema, data, listKey) : "";
  return words === "" ? choice : {...choice, label: words, title: choice.id};
}

// Give me the parts of the data that hold an id at a path through lists inside lists (`frames[].slots[].id`) or below a part
// (`centre..id`), as {ownerList, idKey}: the parts themselves, in the order collectIds reads their ids, and the key their id is under.
function collectIdOwners(data, idPath) {
  if (idPath.includes("..")) {
    const [startPath, idKey] = idPath.split("..");
    const ownerList = [];
    const walk = (value) => {
      if (Array.isArray(value)) {
        value.forEach(walk);
      } else if (isPlainRecord(value)) {
        if (["string", "number"].includes(typeof value[idKey])) {
          ownerList.push(value);
        }
        Object.values(value).forEach(walk);
      }
    };
    walk(collectValues(data, startPath)[0]);
    return {ownerList, idKey};
  }
  const cut = idPath.lastIndexOf(".");
  return {ownerList: collectValues(data, idPath.slice(0, cut)).filter(isPlainRecord), idKey: idPath.slice(cut + 1)};
}

// Give me the text an item shows under its list's `shown_text`: a field ("name"), or a place in a list field ("cells[0]", a
// table row's first cell, which was shown as its id "board" where the row said "Board").
function readShownText(item, shownKey) {
  const place = /^(\w+)\[(\d+)\]$/.exec(shownKey);
  return place ? (Array.isArray(item[place[1]]) ? item[place[1]][Number(place[2])] : undefined) : item[shownKey];
}

// Give me the first `shown_text` a schema holds at any depth: the field of a list's items that its buttons show.
function findDeepShownText(schema) {
  if (!isPlainRecord(schema)) {
    return undefined;
  }
  if (typeof schema.shown_text === "string") {
    return schema.shown_text;
  }
  return [schema.items, ...Object.values(schema.properties || {})].map(findDeepShownText).find((found) => found !== undefined);
}

// Give me the field that holds the text a nested id path's items show (`shown_text` of the list that holds them): the last list of
// `frames[].slots[].id` is `slots`; for `centre..id` the lists below `centre` name it, and `centre` itself is shown by the same field.
function findShownTextKey(dataSchema, idPath) {
  const isDeep = idPath.includes("..");
  const startPath = isDeep ? idPath.split("..")[0] : idPath.slice(0, idPath.lastIndexOf("."));
  let schema = dataSchema;
  let listSchema;
  for (const part of startPath.split(".")) {
    schema = ((schema || {}).properties || {})[part.replace(/\[\]$/, "")];
    if (part.endsWith("[]")) {
      listSchema = schema;
      schema = (schema || {}).items;
    }
  }
  return isDeep ? findDeepShownText(schema) : (listSchema || schema || {}).shown_text;      // a single thing (`whole.id`) says it itself
}

// Give me every id the scene's content holds that an action can name, as {id, idKind, itemKind, label, title}: `idKind` is the
// contract's word for what the id names (`node`, `edge`), `itemKind` the kind the item itself has.
export function collectTargetChoices(entry, data) {
  const choiceList = [];
  for (const [idKind, idPath] of Object.entries(entry.ids || {})) {
    if (!isReadableIdPath(idPath)) {
      continue;
    }
    const named = LIST_ID_PATH.exec(idPath);
    const itemList = named ? (data || {})[named[1]] : undefined;
    if (Array.isArray(itemList)) {
      const {shown_text: shownKey, item_name: itemName, kind_names: kindNames} = (((entry.dataSchema || {}).properties || {})[named[1]]) || {};
      const describe = (item) => (sayKindName(kindNames, item) ? {id: String(item[named[2]]), itemKind: item.kind, label: sayKindName(kindNames, item), title: String(item[named[2]])} : itemName ? {id: String(item[named[2]]), itemKind: undefined, label: shortenTargetText(sayNumberedItem(itemName, item, itemList.indexOf(item), itemList)), title: undefined}
        : nameByTwoEnds(describeItemChoice(item, named[2], shownKey), item, entry.dataSchema, data, named[1]));
      itemList.filter((item) => item && ["string", "number"].includes(typeof item[named[2]])).forEach((item) => choiceList.push({...describe(item), idKind, photo: readPhotoOf(item)}));
    } else if (/\.\w+$/.test(idPath) && !/->|\||:|\{\}/.test(idPath)) {      // ids of the items of lists inside lists, or of every part below one: each by its own text
      const {ownerList, idKey} = collectIdOwners(data, idPath);
      const shownKey = findShownTextKey(entry.dataSchema, idPath);
      ownerList.forEach((owner) => choiceList.push({...describeItemChoice(owner, idKey, shownKey), idKind}));
    } else {
      const labelOf = KEY_ID_PATH.test(idPath) ? makeKeyLabeler(entry.dataSchema, data, idPath) : PART_ID_PATH.test(idPath) ? makePartLabeler(entry.dataSchema, data, idPath)
        : makeLinkLabeler(entry.dataSchema, data, idPath);
      collectIds(data, idPath).forEach((id) => choiceList.push({id: String(id), idKind, itemKind: undefined, label: labelOf(String(id)),
                                                                 title: labelOf(String(id)) === String(id) ? undefined : String(id)}));
    }
  }
  return choiceList.map((choice) => (isLabelShared(choiceList, choice) ? {...choice, label: `${choice.label} (${choice.id})`} : choice));
}

// Give me the photo or recording an item holds ("resource:rome.jpg"), so a button that names the item can show it; undefined for one without.
const readPhotoOf = (item) => [item.src, item.photo].find((value) => typeof value === "string" && /^(resource|sample):./.test(value));

// Do two parts of one kind show the same words (two balls of "1 kg"), so a button has to say its name too?
function isLabelShared(choiceList, {id, idKind, label}) {
  return label !== id && choiceList.some((other) => other.id !== id && other.idKind === idKind && other.label === label);
}

const KEY_ID_PATH = /^(\w+)\{\}$/;     // `quadrants{}`: every name an object's entries have

// Give me the function that says an entry's name of an object of the content (`quadrants{}`: "top_left") in the words of the form: the
// text the entry holds with the entry's own title after it ("Quick wins (top left corner)"), or the title alone when it holds no text; an
// entry the schema gives no title is said as its name.
function makeKeyLabeler(dataSchema, data, idPath) {
  const objectKey = KEY_ID_PATH.exec(idPath)[1];
  const entrySchemaDict = ((((dataSchema || {}).properties || {})[objectKey] || {}).properties) || {};
  const held = (data || {})[objectKey];
  return (id) => {
    const title = (entrySchemaDict[id] || {}).title;
    if (typeof title !== "string") {
      return id;
    }
    const text = isPlainRecord(held) ? held[id] : undefined;
    return typeof text === "string" && text !== "" ? `${text} (${title.toLowerCase()})` : title;
  };
}

const PART_ID_PATH = /^(\w+)\[\]\.(\w+)\.[\w|]+\|\w+$/;     // `exchanges[].id.request|response`: two parts of every item of a list

// Give me the function that says a part of an item ("order.response") in the words of its own boxes, with the item it belongs to where those are not the
// item's name: "201 Created (POST /orders)". For a list whose items are named by their boxes (`item_name`); any other id is said as it is.
function makePartLabeler(dataSchema, data, idPath) {
  const [, listKey, idKey] = PART_ID_PATH.exec(idPath);
  const itemName = dataSchema?.properties?.[listKey]?.item_name;
  const itemList = Array.isArray(data?.[listKey]) ? data[listKey] : [];
  return (id) => {
    const partKey = id.slice(id.lastIndexOf(".") + 1);
    const place = itemList.findIndex((item) => String(item?.[idKey]) === id.slice(0, id.lastIndexOf(".")));
    const part = itemList[place]?.[partKey];
    const words = isPlainRecord(part) ? Object.values(part).filter((value) => ["string", "number"].includes(typeof value)).join(" ").trim() : "";
    const owner = itemName ? sayNumberedItem(itemName, itemList[place], place, itemList) : "";
    return !itemName || words === "" ? id : words === owner ? words : `${words} (${owner})`;
  };
}

const PAIR_ID_PATH =/^(\w+)\[\]\.(\w+)->(\w+)$/;     // `links[].from->to`: every item of the list `links` as "from->to"

// Give me the function that says a link's id ("laptop->server") in the words of the two parts it joins ("Your laptop → Web server"):
// for ids written `list[].from->to` whose two ends are choices from a list of the content (`choose_from`), each end by the text its
// list shows its items by. Any other id, or a link whose end names no part, is said as it is.
function makeLinkLabeler(dataSchema, data, idPath) {
  const named = PAIR_ID_PATH.exec(idPath);
  const endSchemaOf = (key) => ((((dataSchema || {}).properties || {})[named?.[1]] || {}).items || {}).properties?.[key] || {};
  if (!named || typeof endSchemaOf(named[2]).choose_from !== "string" || typeof endSchemaOf(named[3]).choose_from !== "string") {
    return (id) => id;
  }
  const textOf = (path) => new Map(listChoicesFrom(dataSchema, data, path).map((choice) => [choice.id, choice.label]));
  const fromTextDict = textOf(endSchemaOf(named[2]).choose_from);
  const toTextDict = textOf(endSchemaOf(named[3]).choose_from);
  return (id) => {
    const endList = id.split("->");
    if (endList.length !== 2 || !fromTextDict.has(endList[0]) || !toTextDict.has(endList[1])) {
      return id;
    }
    return `${fromTextDict.get(endList[0])} → ${toTextDict.get(endList[1])}`;
  };
}

// Give me the ids an action can name in the scene's content: the contract's fixed ones, else the numbers it counts, else the
// content's ids of the kinds the contract's `target_kinds` allows (every kind when it has none) and of the kind of id its
// `target_ids` names (flowchart `send`: `edge`; every kind of id when it has none). An action with both lists (the transform plane's
// `show`: its parts, then the shapes of the scene) offers its fixed names first and then the ids of the kinds `target_ids` names.
export function listActionTargetIds(entry, actionName, data, priorEvents = []) {
  // a fixed name that is a part of the content (the cabinet's phone) is offered only while the content holds that part
  const isPartHeld = (name) => !Object.hasOwn(entry.dataSchema?.properties || {}, name) || data === undefined || data?.[name] !== undefined;
  const fixedList = listFixedTargets(entry, actionName).filter(isPartHeld);
  if (fixedList.length > 0) {
    const idKindList = ((entry.actions || {})[actionName] || {}).target_ids;
    if (idKindList === undefined) {
      return fixedList;
    }
    const kindList = [idKindList].flat();
    return [...fixedList, ...collectTargetChoices(entry, data).filter((choice) => kindList.includes(choice.idKind)).map((choice) => choice.id)];
  }
  const numberList = listTargetNumbers(entry, actionName, data, priorEvents);
  if (numberList.length > 0) {
    return numberList;
  }
  const action = (entry.actions || {})[actionName] || {};
  const idKindList = action.target_ids === undefined ? undefined : [action.target_ids].flat();
  return collectTargetChoices(entry, data)
    .filter((choice) => !Array.isArray(action.target_kinds) || action.target_kinds.includes(choice.itemKind))
    .filter((choice) => idKindList === undefined || idKindList.includes(choice.idKind))
    .map((choice) => choice.id);
}

// Give me the name of an item that has no words of its own, from the words of the items its boxes name, in the order of its
// boxes ("Salary → Rent" for a flow from the box "Salary" to the box "Rent"); an id that names no item is said as it is.
// Nothing for an item none of whose boxes names another item, or whose such boxes are all empty.
export function sayItemByChoices(item, itemSchema, dataSchema, data) {
  if (item === null || typeof item !== "object") {
    return undefined;
  }
  const wordList = Object.entries((itemSchema || {}).properties || {})
    .filter(([key, fieldSchema]) => fieldSchema && fieldSchema.choose_from !== undefined && ["string", "number"].includes(typeof item[key]) && item[key] !== "")
    .map(([key, fieldSchema]) => {
      const found = listChoicesFrom(dataSchema, data, fieldSchema.choose_from).find((choice) => choice.id === String(item[key]));
      return found ? found.label : String(item[key]);
    });
  return wordList.length > 0 ? wordList.join(" → ") : undefined;
}

// Give me the choices a box that names another item of the content takes, as {id, label}: the ids the list at `idPath`
// ("nodes[].id") holds, each shown by the text its list's `shown_text` names, or by the id when the item has none; two items
// with one text are told apart by their ids ("Same (a)", "Same (b)"). None for a path that names no list of the content.
export function listChoicesFrom(dataSchema, data, idPath) {
  // `idPath` is one id path, or a list of them for a box that names a person or a thing (the people first, then the things)
  const choiceList = [idPath].flat().flatMap((path) => {
    const named = readListIdPath(path);
    const itemList = named ? (data || {})[named.listKey] : undefined;
    if (!Array.isArray(itemList)) {
      return [];
    }
    const shownKey = (((dataSchema || {}).properties || {})[named.listKey] || {}).shown_text;
    return itemList.filter((item) => ["string", "number"].includes(typeof readItemId(item, named.idKey))).map((item) => {
      const id = String(readItemId(item, named.idKey));
      const text = shownKey && named.idKey !== null ? item[shownKey] : undefined;
      return {id, label: typeof text === "string" && text !== "" ? text : id, hasText: typeof text === "string" && text !== ""};
    });
  });
  return choiceList.map(({id, label, hasText}) => ({
    id, label: hasText && choiceList.filter((other) => other.label === label).length > 1 ? `${label} (${id})` : label,
  }));
}

// Give me a new list item whose boxes that must name another item (`choose_from`) start with ids that exist: the first id for
// an empty box, and a different one for each other such box of the same list (an arrow's two ends), in a set that no other
// item of `takenList` (the list's items) holds together; for a plain text, the first id `takenList` (the values the list holds)
// lacks, else the first. An item with no such box, a number or a pair is given back as it is, so is one whose list holds no
// item yet.
export function chooseNewItemIds(item, itemSchema, dataSchema, data, takenList, loopRule) {
  if (typeof item === "string" && itemSchema.choose_from) {
    const idList = listChoicesFrom(dataSchema, data, itemSchema.choose_from).map((choice) => choice.id);
    return idList.find((id) => !takenList.includes(id)) ?? idList[0] ?? item;
  }
  if (!isPlainRecord(item) || !itemSchema.properties) {
    return item;
  }
  const chosen = {...item};
  const usedByPath = {};
  const emptyKeyList = [];
  for (const [key, field] of Object.entries(itemSchema.properties)) {
    // a list of chosen ids that must hold one (a venn item's circles) starts with the first one, so the page can draw it
    if (field.type === "array" && field.items?.choose_from && (field.minItems || 0) > 0 && Array.isArray(chosen[key]) && chosen[key].length === 0) {
      const firstId = listChoicesFrom(dataSchema, data, field.items.choose_from).map((choice) => choice.id)[0];
      chosen[key] = firstId === undefined ? [] : [firstId];
      continue;
    }
    if (!field.choose_from) {
      continue;
    }
    const usedList = usedByPath[field.choose_from] || (usedByPath[field.choose_from] = []);
    if (chosen[key] === "") {
      const idList = listChoicesFrom(dataSchema, data, field.choose_from).map((choice) => choice.id);
      chosen[key] = idList.find((id) => !usedList.includes(id)) ?? idList[0] ?? "";
      emptyKeyList.push(key);
    }
    if (typeof chosen[key] === "string" && chosen[key] !== "") {
      usedList.push(chosen[key]);
    }
  }
  return emptyKeyList.length > 0 ? avoidTakenCombination(chosen, emptyKeyList, itemSchema, dataSchema, data, takenList, loopRule) : chosen;
}

// Give me the item whose boxes in `keyList` hold ids the other items of the list do not hold together: an arrow joining two
// boxes that another arrow already joins would be a second arrow of the same name, which the scene refuses. The ids are tried
// in the order of the list, the first box changing last; when every combination is taken the item is given back as it is. A list
// that may not lead back (`loopRule`: the sankey's flows) also never starts on a pair that closes a loop with the flows it holds.
function avoidTakenCombination(item, keyList, itemSchema, dataSchema, data, takenList, loopRule) {
  const pathKeyList = Object.entries(itemSchema.properties).filter(([, field]) => field.choose_from).map(([key]) => key);
  const isTaken = (candidate) => takenList.some((other) => isPlainRecord(other) && pathKeyList.every((key) => other[key] === candidate[key]))
    || isLoopWith(takenList, candidate, loopRule);
  if (pathKeyList.length < 2 || !isTaken(item)) {      // one box alone (a line's speaker) may repeat; only a set of boxes names a part (an arrow)
    return item;
  }
  const idListByKey = Object.fromEntries(keyList.map((key) => [key, listChoicesFrom(dataSchema, data, itemSchema.properties[key].choose_from).map((choice) => choice.id)]));
  const tryFrom = (place, candidate) => {
    if (place === keyList.length) {
      const isSameEnds = new Set(pathKeyList.map((key) => candidate[key])).size < pathKeyList.length;
      return !isTaken(candidate) && !isSameEnds ? candidate : null;
    }
    for (const id of idListByKey[keyList[place]]) {
      const found = tryFrom(place + 1, {...candidate, [keyList[place]]: id});
      if (found) {
        return found;
      }
    }
    return null;
  };
  return tryFrom(0, item) ?? item;
}

// Give me the word a new list item's id starts from: its kind when the item has one (`button`, `input2`), else the contract's
// word for what the list holds.
export function chooseNewItemIdBase(item, idWord) {
  return typeof item.kind === "string" && item.kind !== "" ? item.kind : idWord;
}

// Give me the new item of a list that shows its items by a text (`shown_text` names the field) with a text of its own: the example's text
// stays when no other item shows it and the example item is of the same kind (the first required field of the item that is a choice of
// words: a tile's device); otherwise the item's kind in words ("Laptop"), or the example's text when it has no kind, with a number after it
// ("Laptop 2") until no other item shows it, cut to the field's longest length. A text the item may leave out (not required) but never empty (`minLength` 1:
// a person's name above the head) starts as the example's text too, so the item has a name to show. An item with no such text is given back as it is.
export function chooseNewShownText(listItem, listSchema, itemSchema, exampleItem, siblingList) {
  const textKey = listSchema.shown_text;
  const isLeftOutNonEmpty = isPlainRecord(listItem) && typeof textKey === "string" && listItem[textKey] === undefined
    && !(itemSchema.required || []).includes(textKey) && ((itemSchema.properties || {})[textKey] || {}).minLength >= 1 && typeof (exampleItem || {})[textKey] === "string" && exampleItem[textKey] !== "";
  const item = isLeftOutNonEmpty ? {...listItem, [textKey]: exampleItem[textKey]} : listItem;
  if (typeof textKey !== "string" || !isPlainRecord(item) || typeof item[textKey] !== "string" || item[textKey] === "") {
    return item;
  }
  const kindKey = Object.entries(itemSchema.properties || {}).find(([key, field]) => Array.isArray(field.enum) && typeof item[key] === "string")?.[0];
  const isHeld = (text) => siblingList.some((other) => isPlainRecord(other) && other[textKey] === text);
  const isOtherKind = kindKey !== undefined && isPlainRecord(exampleItem) && exampleItem[kindKey] !== item[kindKey];
  if (!isHeld(item[textKey]) && !isOtherKind) {
    return item;
  }
  const base = kindKey === undefined ? item[textKey] : item[kindKey].charAt(0).toUpperCase() + item[kindKey].slice(1);
  const longest = ((itemSchema.properties || {})[textKey] || {}).maxLength ?? Infinity;
  for (let number = 1; ; number += 1) {
    const suffix = number === 1 ? "" : ` ${number}`;
    const text = `${base.slice(0, Math.max(1, longest - suffix.length))}${suffix}`;
    if (!isHeld(text) || number > siblingList.length + 1) {
      return {...item, [textKey]: text};
    }
  }
}

// Give me a new pair (a key and its bucket: a list's `prefixItems`) whose empty text starts as a free word made from the place's title
// ("key", then "key2"), so a new entry has a key no other entry has. A place that is no text, one with no title or one with a value stays.
export function fillNewPairText(item, itemSchema, siblingList) {
  if (!Array.isArray(item) || !Array.isArray(itemSchema.prefixItems)) {
    return item;
  }
  return item.map((value, place) => {
    const placeSchema = itemSchema.prefixItems[place] || {};
    const isText = [placeSchema.type ?? []].flat().includes("string") && !placeSchema.enum;
    if (value !== "" || !isText || typeof placeSchema.title !== "string" || placeSchema.title === "") {
      return value;
    }
    const heldList = siblingList.filter((other) => Array.isArray(other) && ["string", "number"].includes(typeof other[place])).map((other) => other[place]);
    return makeFreeId(heldList, placeSchema.title.toLowerCase());
  });
}

// Give me a new plain text of a list (a heat map's row) that the schema needs non-empty (`minLength`) as the item's title ("Row", then
// "Row 2") that no sibling holds, so the scene never stops on an empty name. A value that is no empty text, an item with no title or
// one that may be empty stays as it is.
export function fillNewPlainText(item, itemSchema, siblingList) {
  const isText = [itemSchema.type ?? []].flat().includes("string") && !itemSchema.enum;
  if (item !== "" || !isText || !(itemSchema.minLength >= 1) || typeof itemSchema.title !== "string" || itemSchema.title === "") {
    return item;
  }
  for (let number = 1; ; number += 1) {
    const text = number === 1 ? itemSchema.title : `${itemSchema.title} ${number}`;
    if (!siblingList.includes(text)) {
      return text;
    }
  }
}

// Give me the start of a new item that lies half way between two other parts of the content, as a list of numbers, or undefined when a
// part is missing. `rule` is a list's `start_between: {keys, list, id, at}`: `keys` are the two boxes of the record the list is in that
// name a part ("from", "to"), `list` the content's list that holds those parts ("places"), `id` the box of a part that the names are
// compared with, `at` the boxes of a part that hold its numbers (["lon", "lat"]). A route's new bend starts so in the middle of the
// route's two places, not at 0, 0 (a point in the sea off Africa). The middle is rounded to 2 decimals. `keys` may hold one name (a 3D
// move's `who`), `list` may be the names of several lists (people and things), and `step` (a number for each of `at`) is added to the
// middle, so a place starts a step from the one part it belongs to, not on it.
export function findStartBetween(rule, record, data) {
  const listNameList = isRecord(rule) ? (Array.isArray(rule.list) ? rule.list : [rule.list]) : [];
  if (!isRecord(rule) || !Array.isArray(rule.keys) || !Array.isArray(rule.at) || !isRecord(record) || !isRecord(data) || !listNameList.some((name) => Array.isArray(data[name]))) {
    return undefined;
  }
  const holderList = listNameList.flatMap((name) => (Array.isArray(data[name]) ? data[name] : []));
  const partList = rule.keys.map((key) => holderList.find((part) => isRecord(part) && part[rule.id] === record[key]));
  if (partList.some((part) => part === undefined) || partList.some((part) => rule.at.some((name) => typeof part[name] !== "number"))) {
    return undefined;
  }
  const stepList = Array.isArray(rule.step) ? rule.step : [];
  return rule.at.map((name, place) => Math.round((partList.reduce((sum, part) => sum + part[name], 0) / partList.length + (stepList[place] ?? 0)) * 100) / 100);
}

export const HINT_CHARS = 120;    // a field's help line is cut at a word before this many characters

// Give me a field's help as one line: its first sentence without backticks and with a capital first letter, cut at a
// word with "…" when it is longer than 120 characters; empty when the field has no help.
export function makeHintLine(description) {
  if (typeof description !== "string") {
    return "";
  }
  const plain = removeBackticks(description).trim();
  const stop = plain.search(/;|\.(\s|$)/);
  let line = (stop >= 0 ? plain.slice(0, stop) : plain).trim();
  if (line.length > HINT_CHARS) {
    const lastSpace = line.lastIndexOf(" ", HINT_CHARS);
    line = `${line.slice(0, lastSpace > 0 ? lastSpace : HINT_CHARS).replace(/[\s,:]+$/, "")}…`;
  }
  return line.charAt(0).toUpperCase() + line.slice(1);
}
