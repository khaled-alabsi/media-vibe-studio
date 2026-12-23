// What makes a first video easy to make (round 16): a scene's default name, whether it still holds the tool's example, the
// list of what still looks unfinished before the video is made, a scene moved to a place, one face for every scene, and the
// scenes a plan from a topic builds. Every function takes a project or a scene and gives back a new one, never changing what it
// was given, like project_model.js.
import {
  EMPTY_ANIMATION_SECONDS, MAX_TITLE_CHARS, buildSceneFromTemplate, carryAvatar, completeEvent, copyExampleData, groupExampleEvents,
  hasOwnSeconds, listOfferedActions, listTargetSlots, makeDefaultSceneTitle, makeSceneId, readSlotKind,
} from "./project_model.js";
import {listExampleThingsLeft} from "./chalkboard_model.js";
import {dropStars} from "./word_sizes.js";

// Is the scene's content still the tool's own example, as it was when the scene was made? A chalkboard is, while any of the
// example's words, formulas, arrows or sentences stands on it unchanged: one added word leaves "ich, du, wir" in the video.
export function isExampleContent(scene, entry, resolution) {
  const exampleData = copyExampleData(entry, resolution);
  if (entry.name === "chalkboard") {
    return listExampleThingsLeft(scene.data || {}, exampleData).length > 0;
  }
  // a tool of several kinds or cards has an example for each
  const {by_kind: kindDict = {}, other_cards: cardList = []} = entry.example || {};
  const sceneText = JSON.stringify(scene.data);
  return [exampleData, ...Object.values(kindDict), ...cardList.map((card) => card.data)].some((data) => JSON.stringify(data) === sceneText);
}

// Give me every text of the content a person writes (never an id, a colour, a choice or a file), as [the box's key, the text], in the content's order.
function listWrittenTexts(schema, node, key = "") {
  if (typeof node === "string") {
    const isWritten = schema?.type === "string" && key !== "id" && !["enum", "pattern", "colour", "choose_from", "media", "prefix_choices", "names_from"].some((name) => schema[name] !== undefined);
    return isWritten && node.trim() !== "" ? [[key, node]] : [];
  }
  if (Array.isArray(node)) {
    return node.flatMap((item) => listWrittenTexts(schema?.items, item, key));
  }
  return Object.entries(node || {}).flatMap(([name, value]) => listWrittenTexts(schema?.properties?.[name], value, name));
}

// Give me the texts a person writes into the actions (a clock's label, a packet's words), as [the action and its box, the text].
function listActionTexts(entry, eventList, data) {
  return eventList.flatMap((event) => {
    const slotTexts = listTargetSlots(entry, event.action, data).flatMap((slot, place) => (readSlotKind(slot) === "text" && typeof event.targets?.[place] === "string" ? [[`${event.action} ${slot.title}`, event.targets[place]]] : []));
    const fieldTexts = listWrittenTexts({properties: entry.actions?.[event.action]?.event_fields}, Object.fromEntries(Object.keys(entry.actions?.[event.action]?.event_fields || {}).map((key) => [key, event[key]])));
    return [...slotTexts, ...fieldTexts.map(([key, text]) => [`${event.action} ${key}`, text])];
  });
}

const holdsLetters = (text) => /[\p{L}\d]/u.test(text);      // a terminal's `$` is a sign, no example content

// Give me the words of the tool's example that still stand in the scene's content or in its actions as they were, each once. The chalkboard has a list
// of its own.
export function listExampleWordsLeft(scene, entry, resolution) {
  if (entry.name === "chalkboard") {
    return [];
  }
  const exampleData = copyExampleData(entry, resolution);
  const listAll = (data, eventList) => [...listWrittenTexts(entry.dataSchema, data), ...listActionTexts(entry, eventList, data)];
  const held = new Set(listAll(scene.data, (scene.animations || []).flatMap((animation) => animation.events || [])).map((each) => each.join("\n")));
  return [...new Set(listAll(exampleData, entry.example?.events || []).filter((each) => held.has(each.join("\n"))).map(([, text]) => dropStars(text)).filter(holdsLetters))];
}

// Give me the names of the content fields of the scene that still hold exactly the tool's example value, in the example's order. A
// chalkboard gives none: it has its own list of example things left (listExampleThingsLeft).
export function listExampleFieldsLeft(scene, entry, resolution) {
  if (entry.name === "chalkboard") {
    return [];
  }
  const exampleData = copyExampleData(entry, resolution);
  const data = scene.data || {};
  return Object.keys(exampleData).filter((field) => field in data && JSON.stringify(data[field]) === JSON.stringify(exampleData[field]));
}

// Give me the scene with its name changed by the person: it is theirs now, so the video prints it.
export function renameScene(scene, title) {
  const {titleIsDefault, ...rest} = scene;
  return {...rest, title};
}

// Give me the lines that say what will look unfinished in the video, in the scene list's order: [{index, sceneId, kind, text}], `index`
// the scene's place (0 for the first). `entryList` are the tools of the catalogue; a scene whose tool is not in it is not asked about
// its content. A scene is named by its place and its title.
export function listUnfinishedScenes(project, entryList) {
  const lineList = [];
  project.scenes.forEach((scene, index) => {
    const name = `Scene ${index + 1} (${scene.title})`;
    const add = (kind, text) => lineList.push({index, sceneId: scene.id, kind, text});
    if (scene.titleIsDefault) {
      add("title", `${name} still has the name the studio gave it: the video prints no headline for it.`);
    }
    const entry = entryList.find((one) => one.name === scene.template);
    if (entry && isExampleContent(scene, entry, project.resolution)) {
      add("example", `${name} still shows the tool's example, not your own content.`);
    }
    // an animation with no words that was given its own seconds is a silent stretch set on purpose, so it is not listed
    const silentCount = scene.animations.filter((animation) => (animation.words || "").trim() === "" && !hasOwnSeconds(animation)).length;
    if (silentCount > 0) {
      add("words", `${name} has ${silentCount} of its ${scene.animations.length} animations with no words: the voice is silent for ${EMPTY_ANIMATION_SECONDS} s in each.`);
    }
  });
  return lineList;
}

// Move the scene at `from` to the place `to`, the others making room; give me the project and the scene's new place.
export function moveSceneTo(project, from, to) {
  const last = project.scenes.length - 1;
  if (from === to || from < 0 || from > last || to < 0 || to > last) {
    return {project, index: from};
  }
  const scenes = [...project.scenes];
  const [moved] = scenes.splice(from, 1);
  scenes.splice(to, 0, moved);
  return {project: {...project, scenes}, index: to};
}

// Give me the project with one face for every scene: the project's face is `face`, and no scene keeps a face of its own.
export function useFaceInEveryScene(project, face) {
  const scenes = project.scenes.map((scene) => {
    if (!scene.avatar || scene.avatar.face === undefined) {
      return scene;
    }
    const {face: ignored, ...avatar} = scene.avatar;
    return {...scene, avatar};
  });
  return {...project, face, scenes};
}

// No face in any scene: every scene's avatar becomes "none", its size and corner kept for a face put back later.
// A scene added afterwards copies the scene before it, so it comes without a face too.
export function takeFaceOffEveryScene(project) {
  const scenes = project.scenes.map((scene) => (
    scene.avatar && scene.avatar.shape === "none" ? scene : {...scene, avatar: {...(scene.avatar || {}), shape: "none"}}
  ));
  return {...project, scenes};
}

// Does any scene show a face? A project whose every scene has no avatar is spoken by the narrator's usual voice.
export function isFaceInAnyScene(project) {
  return project.scenes.some((scene) => scene.avatar && scene.avatar.shape !== "none");
}

export const MAX_PLAN_ANIMATIONS = 8;     // the animations of one planned scene that are kept

// Give me the events of a planned scene's animations when the model wrote the scene's own content: for each animation the action it named, if the
// content's kind offers it (the first animation shows the content when it named none), so the scene plays its own content and never the example's.
function buildPlannedEvents(entry, data, wordCount, actionList) {
  const offeredList = listOfferedActions(entry, data);
  const events = [];
  for (let place = 0; place < Math.max(wordCount, 1); place += 1) {
    const named = typeof actionList[place] === "string" ? actionList[place] : "";
    const action = offeredList.includes(named) ? named : place === 0 && offeredList.includes("show") ? "show" : "";
    events.push(action ? [completeEvent(entry, data, {action})] : []);
  }
  return events;
}

// Give me the scenes a plan builds: `plan` is [{tool, title, words: [one sentence per animation], content?, actions?}], `entryList` the
// catalogue's tools. A scene holds its tool's example content and example actions, or the content and the actions the plan wrote for it;
// its animations start with the planned words, and its title is the planned one, so it is the person's own and is printed. A tool the
// catalogue lacks is left out. `previousScene` is the scene the first new one follows: its small face is carried on.
export function buildScenesFromPlan(project, entryList, plan, previousScene = project.scenes[project.scenes.length - 1]) {
  const sceneList = [];
  for (const planned of plan) {
    const entry = entryList.find((one) => one.name === planned.tool);
    if (!entry) {
      continue;
    }
    const idProject = {...project, scenes: [...project.scenes, ...sceneList]};
    const plannedTitle = String(planned.title || "").trim().slice(0, MAX_TITLE_CHARS);
    const title = plannedTitle || makeDefaultSceneTitle(entry, idProject.scenes);
    const base = {...buildSceneFromTemplate(entry, makeSceneId(idProject), title, project.resolution), ...(plannedTitle ? {} : {titleIsDefault: true})};
    const wordList = (planned.words || []).slice(0, MAX_PLAN_ANIMATIONS);
    const hasContent = planned.content !== undefined && planned.content !== null && typeof planned.content === "object";
    const data = hasContent ? JSON.parse(JSON.stringify(planned.content)) : base.data;
    const exampleAnimations = hasContent ? buildPlannedEvents(entry, data, wordList.length, planned.actions || []) : groupExampleEvents(entry);
    const animationCount = Math.max(wordList.length, exampleAnimations.length);
    const animations = [];
    for (let place = 0; place < animationCount; place += 1) {
      animations.push({words: wordList[place] || "", mood: "calm", events: JSON.parse(JSON.stringify(exampleAnimations[place] || []))});
    }
    sceneList.push({...base, data, animations, avatar: carryAvatar(sceneList.length > 0 ? sceneList[sceneList.length - 1] : previousScene)});
  }
  return sceneList;
}

// Give me the project with the planned scenes after the scene at `afterIndex` (the last scene when it is not given); the new scenes' first
// place is given with it.
export function addPlannedScenes(project, entryList, plan, afterIndex = project.scenes.length - 1) {
  const place = Math.min(Math.max(afterIndex, -1), project.scenes.length - 1);
  const sceneList = buildScenesFromPlan(project, entryList, plan, project.scenes[place]);
  const scenes = [...project.scenes.slice(0, place + 1), ...sceneList, ...project.scenes.slice(place + 1)];
  return {project: {...project, scenes}, index: place + 1, count: sceneList.length};
}
