// WebMCP: the tools an AI agent in the person's own browser can call to drive the studio page that is open.
// The page registers them with the browser's `modelContext` (the W3C WebMCP proposal; `document.modelContext` today,
// `navigator.modelContext` in earlier drafts). Every tool changes the project through the same functions the page's own
// buttons call (project_model.js, experience_model.js) and the editor's own change function, so what an agent does shows on
// the screen and the top bar's Undo takes it back. An agent acts as the logged-in person: it calls the same server routes the
// page calls, with the page's login cookie, so it can open exactly the projects the person can open and nothing else.
//
// The module has no page code. `buildTools` takes
//   - `host.getApp()`: null while nobody is logged in, else {me, catalogue, openProject(project, topic), closeProject()};
//   - `host.getEditor()`: null while no project is open, else {project, selectedIndex, animationIndex, undoCount, saveProblem,
//     change(label, nextProject, sceneIndex), select(sceneIndex, animationIndex), undo(), saveNow(), watch(address)};
//   - `api`: api_client.js (or a fake of it);
//   - `guideText`: the guide an agent reads before it drives the studio (studio/docs/agent-guide.md).
import * as model from "./project_model.js";
import {followRules} from "./tool_rules.js";
import * as experience from "./experience_model.js";
import {sayFrameNote} from "./frame_shape.js";
import {OWN_VOICE, OWN_VOICE_EFFECT, VOICE_SPEEDS, findVoiceModel, hasVoiceSpeed, joinVoiceSpeed, listModelVoices, listNarratorVoices, splitVoiceSpeed} from "./voice_choices.js";
import {BY_HAND_KEY, BY_PERSONALITY_MOOD, CUSTOM_PERSONALITY, changeAnimationMood} from "./personality_choices.js";
import * as announcer from "./announcer_choices.js";

// What get_options says Custom is: the choice with no personality, where the words carry the mood tags.
const CUSTOM_SUMMARY = "No personality: you write the mood tags, such as [excited], in the animation's words, and the voice speaks each part in that mood.";

export const GUIDE_TOOL_NAME = "get_studio_guide";
const LANGUAGE_LIST = ["en", "de", "tr", "ar"];                 // the languages d2v has voices for (SceneDetails.jsx)
const OLD_SCREEN = "old_screen";
const SCREEN_FILTER_LIST = ["", OLD_SCREEN, "off"];
const AVATAR_SHAPE_LIST = ["none", "circle"];
const AVATAR_CORNER_LIST = ["top-right", "top-left", "bottom-right", "bottom-left"];
const AVATAR_SIZE_LIST = ["small", "large"];
const GUIDE_WORDS = `Read ${GUIDE_TOOL_NAME} first if you have not.`;
const SILENT_SECONDS_PROPERTY = {type: "number", minimum: model.MIN_SILENT_SECONDS, maximum: model.MAX_SILENT_SECONDS,
                                 description: `The length in seconds (${model.MIN_SILENT_SECONDS} to ${model.MAX_SILENT_SECONDS}) of an animation with no words: a silent stretch, such as a game film playing between two spoken lines. Used only while the animation has no words; with words the voice decides the length. Left out: ${model.EMPTY_ANIMATION_SECONDS} s.`};
const TAKE_PROPERTY = {type: ["integer", "null"], minimum: model.MIN_TAKE, maximum: model.MAX_TAKE,
                       description: `The voice take of the line, a whole number from ${model.MIN_TAKE} to ${model.MAX_TAKE}: another number makes a ZONOS3-Mini or VelvetVoice voice speak the same words again in another way (a line that rises in loudness at one take may not at another). Left out: the usual take stays as it is. null gives the usual take back. Other voices ignore it.`};

// Give me a tool's answer as the WebMCP result: the value as indented JSON text.
function sayResult(value) {
  return {content: [{type: "text", text: typeof value === "string" ? value : JSON.stringify(value, null, 2)}]};
}

function sayProblem(message) {
  return {isError: true, content: [{type: "text", text: message}]};
}

// Give me a tool whose function's answer is sent as the result and whose thrown message is sent as the problem, in plain words.
function defineTool(name, description, properties, required, run, isReadOnly = false) {
  return {
    name,
    description,
    inputSchema: {type: "object", properties, required, additionalProperties: false},
    annotations: {readOnlyHint: isReadOnly},
    async execute(args = {}) {
      // a call with a wrong argument name ("name" for "folder") once reached the tool with no folder and was answered
      // "This project does not exist any more"; it is told the names the tool takes instead
      const given = args || {};
      const missing = required.filter((key) => given[key] === undefined);
      const unknown = Object.keys(given).filter((key) => !(key in properties));
      if (missing.length || unknown.length) {
        const takes = Object.keys(properties).length ? Object.keys(properties).join(", ") : "nothing";
        const parts = [missing.length ? `needs ${missing.join(", ")}` : "", unknown.length ? `does not take ${unknown.join(", ")}` : ""];
        return sayProblem(`${name} ${parts.filter(Boolean).join(" and ")}: it takes ${takes}.`);
      }
      try {
        return sayResult(await run(given));
      } catch (error) {
        return sayProblem(error.message);
      }
    },
  };
}

// Give me the scene number the page shows ("Scene 3") as a place: 1 gives 0. The number must name a scene of the project.
function readSceneIndex(project, number) {
  if (!Number.isInteger(number) || number < 1 || number > project.scenes.length) {
    throw new Error(`Scene ${number} does not exist: the project has ${project.scenes.length} scene(s), numbered 1 to ${project.scenes.length}.`);
  }
  return number - 1;
}

function readAnimationIndex(scene, number) {
  if (!Number.isInteger(number) || number < 1 || number > scene.animations.length) {
    throw new Error(`Animation ${number} does not exist: the scene has ${scene.animations.length} animation(s), numbered 1 to ${scene.animations.length}. `
                    + "Use add_animation to make a new one.");
  }
  return number - 1;
}

function findEntry(catalogue, toolName) {
  const entry = catalogue.templates.find((one) => one.name === toolName);
  if (!entry) {
    throw new Error(`The studio has no tool called "${toolName}". Use list_tools for the names.`);
  }
  return entry;
}

// Give me the tool a scene is to be drawn with; one made for the other frame is refused, as the page's picker does not offer it.
function findToolForScene(catalogue, toolName, resolution) {
  const entry = findEntry(catalogue, toolName);
  const frameNote = sayFrameNote(entry, resolution);
  if (frameNote) {
    throw new Error(`${toolName}: ${frameNote} Choose another tool from list_tools.`);
  }
  return entry;
}

// Give me the length an agent gave a silent animation, as a number from 0.5 to 15; the call is refused by name for any other value.
function readSilentSeconds(seconds) {
  if (typeof seconds !== "number" || !Number.isFinite(seconds) || seconds < model.MIN_SILENT_SECONDS || seconds > model.MAX_SILENT_SECONDS) {
    throw new Error(`The seconds are a number from ${model.MIN_SILENT_SECONDS} to ${model.MAX_SILENT_SECONDS}, the length of an animation with no words; you gave ${JSON.stringify(seconds)}.`);
  }
  return seconds;
}

// Give me the voice take an agent gave an animation, a whole number from 1 to 999; the call is refused by name for any other value.
function readTake(take) {
  if (!model.isTake(take)) {
    throw new Error(`The take is a whole number from ${model.MIN_TAKE} to ${model.MAX_TAKE}, or null to give the usual take back; you gave ${JSON.stringify(take)}.`);
  }
  return take;
}

// Give me the animation with the take an agent sent: left alone when none was sent, taken away for null, else set.
function writeTake(animation, take) {
  if (take === undefined) {
    return animation;
  }
  return model.changeAnimationTake(animation, take === null ? "" : readTake(take));
}

// Give me what one animation holds, in the words the page shows: its number, its words, its mood and its actions; `moodByHand` only
// when its mood was set by hand, so no personality changes it; `seconds` only when it was given a length of its own; `take` only when
// it was given a voice take of its own.
function sayAnimation(animation, index) {
  return {animation: index + 1, words: animation.words, mood: animation.mood, ...(animation[BY_HAND_KEY] ? {moodByHand: true} : {}),
          ...(model.hasOwnSeconds(animation) ? {seconds: animation.seconds} : {}),
          ...(model.hasOwnTake(animation) ? {take: animation.take} : {}),
          ...(animation.announcerKind ? {announcerKind: animation.announcerKind} : {}),
          ...(animation.announcerName ? {announcerName: animation.announcerName} : {}),
          ...(animation.announcerSpelling ? {announcerSpelling: animation.announcerSpelling} : {}),
          actions: animation.events || []};
}

// Give me a scene's announcer in the words the page shows: its style ("" for none) and each line's number, kind, name and spelling.
function sayAnnouncer(scene) {
  return {announcer: scene.announcer || "",
          lines: scene.animations.map((animation, at) => ({animation: at + 1, ...(animation.announcerKind ? {kind: animation.announcerKind} : {}),
                                                           ...(animation.announcerName ? {name: animation.announcerName} : {}),
                                                           ...(animation.announcerSpelling ? {spelling: animation.announcerSpelling} : {})}))};
}

function saySceneShort(scene, index) {
  return {scene: index + 1, id: scene.id, title: scene.title, ...(scene.titleLine ? {line: scene.titleLine} : {}),
          tool: scene.template, ...(scene.announcer ? {announcer: scene.announcer} : {}), animations: scene.animations.map(sayAnimation), avatar: scene.avatar,
          ...(scene.style ? {look: scene.style} : {})};
}

// Give me {fieldList, sentence} for the content fields of `scene` that still hold the tool's example, or null when none does.
function sayExampleLeft(scene, entry, resolution) {
  const fieldList = experience.listExampleFieldsLeft(scene, entry, resolution);
  if (fieldList.length === 0) {
    return null;
  }
  const isOne = fieldList.length === 1;
  const names = isOne ? fieldList[0] : `${fieldList.slice(0, -1).join(", ")} and ${fieldList[fieldList.length - 1]}`;
  const [verb, pronoun] = isOne ? ["holds", "it"] : ["hold", "them"];
  return {fieldList, sentence: `${names} still ${verb} the tool's example: set ${pronoun}, or give ${pronoun} as null to take ${pronoun} away.`};
}

function sayProject(project) {
  return {folder: project.folder, name: project.name, kind: project.kind, owner: project.owner, frame: project.resolution,
          language: project.language, voice: project.voice || "", voiceEffect: project.voiceEffect || "",
          personality: project.personality || CUSTOM_PERSONALITY, face: project.face, look: project.style, estimatedSeconds: Math.round(model.estimateProjectSeconds(project)),
          scenes: project.scenes.map(saySceneShort)};
}

// Give me the project as the editor holds it, or say why there is none.
function readEditor(host) {
  const app = host.getApp();
  if (!app) {
    throw new Error("Nobody is logged in on the studio page. Ask the person to log in on the page, then try again.");
  }
  const editor = host.getEditor();
  if (!editor) {
    throw new Error("No project is open. Use list_projects and open_project, or create_project.");
  }
  return {app, editor};
}

function readApp(host) {
  const app = host.getApp();
  if (!app) {
    throw new Error("Nobody is logged in on the studio page. Ask the person to log in on the page, then try again.");
  }
  return app;
}

// Give me the scene's events for the actions an agent wrote: each action must be one the tool offers for the scene's content, and
// each is completed the way the page completes a new action (a setting the action requires starts with a value that exists).
function buildEvents(entry, scene, actionList) {
  if (!Array.isArray(actionList)) {
    throw new Error("`actions` is a list of {action, targets} for the animation.");
  }
  const offered = model.listOfferedActions(entry, scene.data);
  const built = [];
  for (const wanted of actionList) {
    if (!wanted || typeof wanted.action !== "string" || !offered.includes(wanted.action)) {
      throw new Error(`The tool ${entry.name} does not offer the action "${wanted && wanted.action}" for this content. It offers: ${offered.join(", ")}.`);
    }
    built.push(model.completeEvent(entry, scene.data, {...wanted}, wanted.action, built));
  }
  return built;
}

// Give me a file's bytes as base64, as the server's own-recording route takes them; built in pieces, so a film of many
// megabytes does not overflow the call stack.
function encodeBytesAsBase64(byteArray) {
  const pieceList = [];
  for (let at = 0; at < byteArray.length; at += 0x8000) {
    pieceList.push(String.fromCharCode(...byteArray.subarray(at, at + 0x8000)));
  }

  return btoa(pieceList.join(""));
}

// Give me the tools. `deps.now` gives the time in milliseconds (a new video has a new address, so a browser does not show an old one).
export function buildTools({host, api, guideText, deps = {now: () => Date.now()}}) {
  const sceneNumber = {type: "integer", minimum: 1, description: "The scene's number as the scene list shows it (Scene 1, Scene 2, ...)."};
  const animationNumber = {type: "integer", minimum: 1, description: "The animation's number inside the scene (Animation 1, Animation 2, ...)."};
  const changeScene = (editor, index, next, label) => {
    const before = editor.project.scenes[index];
    const entry = readApp(host).catalogue.templates.find((one) => one.name === next.template);
    return editor.change(label, model.replaceScene(editor.project, index, followRules(entry, before, next)), index);
  };
  const folderOf = (editor) => editor.project.folder;
  const videoAddress = (editor, way) => `api/projects/${encodeURIComponent(folderOf(editor))}/${way === "preview" ? "preview-video" : "full-video"}/file?v=${deps.now()}`;

  const readTools = [
    defineTool(GUIDE_TOOL_NAME,
      "The guide to read before driving the studio: every screen, button and dialog, what each does, and the order to make a video.",
      {}, [], () => guideText, true),
    defineTool("get_status",
      `Say where the studio page is: who is logged in, whether a project is open and which scene and animation are chosen. ${GUIDE_WORDS}`,
      {}, [], () => {
        const app = host.getApp();
        if (!app) {
          return {screen: "login", message: "Nobody is logged in. Ask the person to log in on the page."};
        }
        const editor = host.getEditor();
        if (!editor) {
          return {screen: "projects", user: app.me.user};
        }
        return {screen: "editor", user: app.me.user, project: editor.project.name, folder: editor.project.folder,
                chosenScene: editor.selectedIndex + 1, chosenAnimation: editor.animationIndex + 1, sceneCount: editor.project.scenes.length,
                changesYouCanUndo: editor.undoCount, ...(editor.saveProblem ? {saveProblem: editor.saveProblem} : {})};
      }, true),
    defineTool("list_projects", "List the projects of the logged-in person (their own and the ones shared with them), the newest first.",
      {}, [], async () => {
        readApp(host);
        const summaryList = await api.listProjects();
        return summaryList.map((one) => ({folder: one.folder, name: one.name, kind: one.kind, owner: one.owner, scenes: one.sceneCount,
                                          changed: one.updatedAt}));
      }, true),
    defineTool("list_samples",
      "List the samples: finished videos kept for every user to start from (title, kind, number of scenes, and a YouTube link when there is one). `sample` for start_from_sample is the `folder`.",
      {}, [], async () => {
        readApp(host);
        const sampleList = await api.listSamples();
        return sampleList.map((one) => ({folder: one.folder, title: one.title, kind: one.kind, scenes: one.sceneCount, ...(one.youtube ? {youtube: one.youtube} : {})}));
      }, true),
    defineTool("list_video_templates",
      "List the templates the video styles and their types bring: a project with every scene of the style, grey cards where the pictures go and sentences that say what each line tells (title, kind, number of scenes). A type is a variant of its style (other colours, voice, music or scene designs); `videoType` is \"\" for the style's own template. `template` and `videoType` for start_from_video_template are the `template` and the `videoType`.",
      {}, [], async () => {
        readApp(host);
        const templateList = await api.listVideoTemplates();
        return templateList.map((one) => ({template: one.styleName, videoType: one.typeName, title: one.title, kind: one.kind, scenes: one.sceneCount}));
      }, true),
    defineTool("list_tools",
      "List the tools a scene can be drawn with (a pie chart, a flowchart, a chalkboard, ...), each with one line on what it is for. `onlyFor` says the one shape of video, tall or wide, a tool is made for. Use get_tool for one tool's content and actions.",
      {}, [], () => readApp(host).catalogue.templates.map((entry) => ({name: entry.name, useFor: entry.hint || entry.useFor,
                                                                       ...(entry.madeFor ? {onlyFor: entry.madeFor} : {})})), true),
    defineTool("get_tool",
      "Give one tool's contract: what its content looks like (a JSON schema), a working example, and the actions an animation can play on it.",
      {tool: {type: "string", description: "The tool's name from list_tools, such as pie_chart."}}, ["tool"], ({tool}) => {
        const entry = findEntry(readApp(host).catalogue, tool);
        return {name: entry.name, useFor: entry.hint || entry.useFor, contentSchema: entry.dataSchema, ids: entry.ids, actions: entry.actions,
                example: entry.example};
      }, true),
    defineTool("get_options",
      "List the choices the studio offers for moods, voice personalities, announcer styles (with each style's kinds of line), voice languages, looks, faces, sound effects, voice effects and background music.",
      {}, [], () => {
        const {catalogue} = readApp(host);
        return {moods: catalogue.moods, languages: LANGUAGE_LIST, looks: catalogue.styles, faces: catalogue.faces,
                // a personality gives every line its mood while the video is made, so no mood tag is written in the words;
                // `custom` is no personality: the words carry the tags
                personalities: [...(catalogue.personalities || []).map(({id, title, summary}) => ({id, title, summary})),
                                {id: CUSTOM_PERSONALITY, title: "Custom", summary: CUSTOM_SUMMARY}],
                // an announcer style speaks a scene's animations as an opening; each style lists the kinds of line its animations take
                announcerStyles: catalogue.announcerStyles || [],
                voiceSpeeds: VOICE_SPEEDS.map(([speed, label]) => ({value: speed, label})),
                voices: listNarratorVoices(host.getEditor() ? experience.isFaceInAnyScene(host.getEditor().project) : true),
                // the voices of the other speech models, each written with its model in front (`zonos3:...`); a sound saved to copy
                // a voice from is `<model>:clone:<name>`, for the models whose `copiesVoices` is true
                speechModels: catalogue.speechModels || [],
                modelVoices: Object.fromEntries((catalogue.speechModels || []).map((model) => [model.engine, listModelVoices(model.engine, catalogue.stockVoices, [])])),
                soundEffects: catalogue.soundSets || [], voiceEffects: catalogue.voiceEffects || [], music: catalogue.music || [],
                avatar: {shapes: AVATAR_SHAPE_LIST, corners: AVATAR_CORNER_LIST, sizes: AVATAR_SIZE_LIST}};
      }, true),
    defineTool("get_project", "Give the open project: its settings and every scene with its tool, animations, words and avatar (not the content; use get_scene).",
      {}, [], () => sayProject(readEditor(host).editor.project), true),
    defineTool("get_scene", "Give one scene in full: its tool, its content (data), its animations with words, mood and actions, and its avatar.",
      {scene: sceneNumber}, ["scene"], ({scene}) => {
        const {editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        return {...saySceneShort(editor.project.scenes[index], index), content: editor.project.scenes[index].data};
      }, true),
    defineTool("check_project",
      "List what stops the video or looks unfinished in it: a scene d2v cannot draw yet (a text over its tool's limit, a list too long), a scene still showing the tool's example, still named by the studio, or with animations that have no words (an animation with no words that was given its own `seconds` is a silent stretch set on purpose and is not listed).",
      {}, [], async () => {
        const {app, editor} = readEditor(host);
        const project = editor.project;
        const unfinishedList = experience.listUnfinishedScenes(project, app.catalogue.templates).map((line) => ({scene: line.index + 1, problem: line.text}));
        // the same compile checks check_scene and the fast preview ask, one scene after another
        const refusedList = [];
        for (const [index, scene] of project.scenes.entries()) {
          const preview = await api.buildPreview(scene, project.resolution, scene.style || project.style, project.styleColours, project.folder);
          for (const finding of preview.findings || []) {
            refusedList.push({scene: index + 1, problem: `${finding.code}: ${finding.detail}`});
          }
        }
        return [...refusedList, ...unfinishedList];
      }, true),
    defineTool("check_scene",
      "Ask d2v to draw one scene and say what it refuses (a text that does not fit, a picture that is missing). An empty list means the scene is accepted.",
      {scene: sceneNumber}, ["scene"], async ({scene}) => {
        const {editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        const chosen = editor.project.scenes[index];
        const look = chosen.style || editor.project.style;
        // d2v's compile checks come first, as in the live view: a scene they refuse has nothing to draw, so the drawing check would say nothing
        const preview = await api.buildPreview(chosen, editor.project.resolution, look, editor.project.styleColours,
                                               editor.project.folder);
        if (!preview.timeline) {
          return {scene, findings: preview.findings};
        }
        const answer = await api.checkScene(chosen, editor.project.resolution, look, editor.project.folder);
        return {scene, findings: answer.findings};
      }, true),
  ];

  const projectTools = [
    defineTool("create_project",
      "Make a new project and open it on the page. `kind` short is tall (1080 x 1920, for phones), long is wide (1920 x 1080). A new project has one opening scene. `presenter` false makes a video with no face in any scene, as the start screen's Presenter choice None does; left out, the scenes show the project's face. " + GUIDE_WORDS,
      {name: {type: "string", minLength: 1, description: "The project's name."}, kind: {type: "string", enum: ["short", "long"]},
       presenter: {type: "boolean", description: "false: no scene shows a face. Left out: the project's face shows."}},
      ["name", "kind"], async ({name, kind, presenter}) => {
        const app = readApp(host);
        let created = await api.createProject(String(name).trim(), kind);
        if (presenter === false) {
          // saved before it opens, so the editor counts its saves from this copy, as the start screen does
          const faceless = experience.takeFaceOffEveryScene(created);
          const saved = await api.saveProject(faceless);
          created = {...faceless, revision: saved.revision};
        }
        app.openProject(created, "");
        return sayProject(created);
      }),
    defineTool("make_short_from_project",
      "Make a new Short (tall, 1080 x 1920, for phones and YouTube Shorts) from the open project and open it on the page. `scenes` are the numbers of the scenes to keep, in the order the Short plays them; the Short gets their words, actions, content and looks, and every setting of the project. The open project is not changed. The answer says the Short's `estimatedSeconds`; a Short is at most 3 minutes (180 seconds) on YouTube, which the studio shows and never enforces. " + GUIDE_WORDS,
      {scenes: {type: "array", items: {type: "integer", minimum: 1}, minItems: 1, description: "The scene numbers to keep, as the page shows them (Scene 1), in playing order."},
       name: {type: "string", description: "The Short's name. Without one it is the project's name followed by (Short)."}},
      ["scenes"], async ({scenes, name}) => {
        const {app, editor} = readEditor(host);
        await editor.saveNow();
        const short = await api.makeShort(folderOf(editor), scenes, name === undefined ? "" : String(name).trim());
        app.openProject(short, "");
        return sayProject(short);
      }),
    defineTool("start_from_sample",
      "Make the person's own new project from a sample and open it on the page. `sample` is a sample's folder from list_samples. The project gets the sample's name (with a number after it when a project has that name already), scenes and settings; the sample is not changed. " + GUIDE_WORDS,
      {sample: {type: "string", minLength: 1, description: "The sample's folder from list_samples."}},
      ["sample"], async ({sample}) => {
        const app = readApp(host);
        const created = await api.startFromSample(String(sample));
        app.openProject(created, "");
        return sayProject(created);
      }),
    defineTool("start_from_video_template",
      "Make the person's own new project from a video style's template, or from one of its types' templates, and open it on the page. `template` and `videoType` come from list_video_templates. The project gets the template's title (with a number after it when a project has that name already), every scene, and names the style and the type; put the pictures and the words in afterwards. The template is not changed. " + GUIDE_WORDS,
      {template: {type: "string", minLength: 1, description: "The template's name from list_video_templates."},
       videoType: {type: "string", description: "The template's type from list_video_templates; leave it out, or give \"\", for the style's own template."}},
      ["template"], async ({template, videoType = ""}) => {
        const app = readApp(host);
        const created = await api.startFromVideoTemplate(String(template), String(videoType));
        app.openProject(created, "");
        return sayProject(created);
      }),
    defineTool("save_as_sample",
      "Keep the open project as a sample: every user then sees it on the start screen and can start a project from it. It keeps the project's scenes and settings and a picture of its newest finished full video, so the full video must be done (see get_full_video_status). Keeping the project again replaces its sample. The open project is not changed. " + GUIDE_WORDS,
      {}, [], async () => {
        const {editor} = readEditor(host);
        await editor.saveNow();
        const kept = await api.keepAsSample(folderOf(editor));
        return {sample: kept.folder, title: kept.title, kind: kept.kind, scenes: kept.sceneCount, ...(kept.youtube ? {youtube: kept.youtube} : {})};
      }),
    defineTool("open_project", "Open one of the person's projects on the page. The folder comes from list_projects.",
      {folder: {type: "string", description: "The project's folder name."}}, ["folder"], async ({folder}) => {
        const app = readApp(host);
        const opened = await api.loadProject(folder);
        app.openProject(opened, "");
        return sayProject(opened);
      }),
    defineTool("close_project", "Close the open project and show the list of projects. Changes are saved already.",
      {}, [], () => {
        readEditor(host).app.closeProject();
        return "The project is closed.";
      }),
    defineTool("set_project_settings",
      "Change the project's name, the voice's language, the narrator's voice (English only), the voice personality, the face used in every scene, the look of every scene, the sound effects laid on what moves, the voice's sound, or the music under the voice. Leave out what stays.",
      {name: {type: "string", minLength: 1}, language: {type: "string", enum: LANGUAGE_LIST},
       personality: {type: "string", description: "The voice personality, an id from get_options `personalities`. With one chosen, every line is given its mood while the video is made and a mood tag in the words is not spoken; `custom` is none: the words carry the mood tags, such as [excited]."},
       voice: {type: "string", description: "The narrator's voice, a value from get_options `voices`: pocket-jean is Jean (Pocket TTS), pocket-copy is the owner's own voice (female-me), chatterbox-copy the owner's own voice copied by Chatterbox. An empty text gives back the face's own voice, or the usual narrator."},
       voice_speed: {type: "number", exclusiveMinimum: 0, description: "How fast a Pocket TTS voice or chatterbox-copy speaks, the pitch kept: 1 is normal, 1.15 a bit faster, 1.25 faster (the default of pocket-copy and chatterbox-copy)."},
       face: {type: "string", description: "A face from get_options."}, look: {type: "string", description: "A look from get_options."},
       sound_effects: {type: "string", description: "A set of sound effects from get_options, such as arcade."},
       voice_effect: {type: "string", description: "The sound of the voice in every scene, an effect id from get_options `voiceEffects` (such as megaphone), or an empty text for the natural voice."},
       music: {type: "string", description: "The music under the voice in every scene, a track id from get_options `music`, or an empty text for no music."}},
      [], ({name, language, personality, voice, voice_speed, face, look, sound_effects, voice_effect, music}) => {
        const {app, editor} = readEditor(host);
        if (language !== undefined && !LANGUAGE_LIST.includes(language)) {
          throw new Error(`The language is one of: ${LANGUAGE_LIST.join(", ")}.`);
        }
        const personalityIdList = [...(app.catalogue.personalities || []).map((one) => one.id), CUSTOM_PERSONALITY];
        if (personality !== undefined && !personalityIdList.includes(personality)) {
          throw new Error(`The personality is one of: ${personalityIdList.join(", ")}.`);
        }
        const voiceList = listNarratorVoices(true).map((choice) => choice.value);
        if (voice !== undefined && !voiceList.includes(voice) && !findVoiceModel(voice, app.catalogue.speechModels)) {
          throw new Error(`The voice is one of: ${voiceList.filter(Boolean).join(", ")}, or an empty text.`);
        }
        // the speed lives inside the voice (`pocket-copy@1.3`); a voice given without a speed starts at its own default
        const voiceBase = voice !== undefined ? voice : splitVoiceSpeed(editor.project.voice).voice;
        if (voice_speed !== undefined && (!hasVoiceSpeed(voiceBase) || !(Number(voice_speed) > 0))) {
          throw new Error("The speed is a number above 0 and is for the voices that take a speed (pocket-jean, pocket-copy, chatterbox-copy): choose one with `voice` first.");
        }
        const nextVoice = voice_speed !== undefined ? joinVoiceSpeed(voiceBase, Number(voice_speed)) : voice;
        if (face !== undefined && !app.catalogue.faces.includes(face)) {
          throw new Error(`The face is one of: ${app.catalogue.faces.join(", ")}.`);
        }
        if (look !== undefined && !app.catalogue.styles.includes(look)) {
          throw new Error(`The look is one of: ${app.catalogue.styles.join(", ")}.`);
        }
        const soundSetIdList = (app.catalogue.soundSets || []).map((soundSet) => soundSet.id);
        if (sound_effects !== undefined && !soundSetIdList.includes(sound_effects)) {
          throw new Error(`The sound effects are one of: ${soundSetIdList.join(", ")}.`);
        }
        const voiceEffectIdList = (app.catalogue.voiceEffects || []).map((effect) => effect.id);
        if (voice_effect !== undefined && voice_effect !== "" && !voiceEffectIdList.includes(voice_effect)) {
          throw new Error(`The voice effect is one of: ${voiceEffectIdList.join(", ")}, or an empty text.`);
        }
        const musicIdList = (app.catalogue.music || []).map((track) => track.id);
        if (music !== undefined && music !== "" && !musicIdList.includes(music)) {
          throw new Error(`The music is one of: ${musicIdList.join(", ")}, or an empty text.`);
        }
        const next = {...editor.project, ...(name !== undefined ? {name: String(name)} : {}), ...(language !== undefined ? {language} : {}),
                      ...(personality !== undefined ? {personality} : {}), ...(nextVoice !== undefined ? {voice: nextVoice} : {}),
                      ...(voice === OWN_VOICE ? {voiceEffect: OWN_VOICE_EFFECT} : {}), ...(face !== undefined ? {face} : {}), ...(look !== undefined ? {style: look} : {}),
                      ...(sound_effects !== undefined ? {soundSet: sound_effects} : {}),
                      ...(voice_effect !== undefined ? {voiceEffect: voice_effect} : {}), ...(music !== undefined ? {music} : {})};
        editor.change("Project settings changed", next, editor.selectedIndex);
        // the settings alone: the whole project, scenes and words, is get_project's answer, and a one-word change needs none of it
        const saved = readEditor(host).editor.project;
        return {name: saved.name, language: saved.language, personality: saved.personality || CUSTOM_PERSONALITY, voice: saved.voice || "", voiceSpeed: splitVoiceSpeed(saved.voice).speed, voiceEffect: saved.voiceEffect || "", face: saved.face, look: saved.style, soundEffects: saved.soundSet || "", music: saved.music || ""};
      }),
  ];

  const sceneTools = [
    defineTool("add_scene",
      "Add a scene drawn with a tool, filled with the tool's own example so it shows something at once. It goes after scene `after` (default: the last scene). Then fill its content with set_scene_content. " + GUIDE_WORDS,
      {tool: {type: "string", description: "A tool's name from list_tools."}, after: {...sceneNumber, description: "The scene it goes after; default the last one."},
       title: {type: "string", maxLength: model.MAX_TITLE_CHARS, description: "The scene's title, printed in the video's corner."}},
      ["tool"], ({tool, after, title}) => {
        const {app, editor} = readEditor(host);
        const entry = findToolForScene(app.catalogue, tool, editor.project.resolution);
        const afterIndex = after === undefined ? editor.project.scenes.length - 1 : readSceneIndex(editor.project, after);
        const added = model.addScene(editor.project, entry, afterIndex);
        const named = title === undefined ? added.project
          : model.replaceScene(added.project, added.index, experience.renameScene(added.project.scenes[added.index], String(title)));
        editor.change("Scene added", named, added.index);
        const saved = readEditor(host).editor.project.scenes[added.index];
        const exampleLeft = sayExampleLeft(saved, entry, editor.project.resolution);
        return exampleLeft ? {...saySceneShort(saved, added.index), example_left: exampleLeft.fieldList, note: exampleLeft.sentence}
                           : saySceneShort(saved, added.index);
      }),
    defineTool("delete_scene", "Delete a scene. The last scene cannot be deleted. The person can undo it.",
      {scene: sceneNumber}, ["scene"], ({scene}) => {
        const {editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        if (editor.project.scenes.length === 1) {
          throw new Error("A video needs one scene, so the last scene stays.");
        }
        const deleted = model.deleteScene(editor.project, index);
        editor.change("Scene deleted", deleted.project, deleted.index);
        return `Scene ${scene} is deleted. The project has ${deleted.project.scenes.length} scenes.`;
      }),
    defineTool("duplicate_scene", "Add a copy of a scene right after it.",
      {scene: sceneNumber}, ["scene"], ({scene}) => {
        const {editor} = readEditor(host);
        const copied = model.duplicateScene(editor.project, readSceneIndex(editor.project, scene));
        editor.change("Scene copied", copied.project, copied.index);
        return saySceneShort(copied.project.scenes[copied.index], copied.index);
      }),
    defineTool("move_scene", "Move a scene to another place in the video; the others make room.",
      {scene: sceneNumber, to: {...sceneNumber, description: "The place the scene goes to."}}, ["scene", "to"], ({scene, to}) => {
        const {editor} = readEditor(host);
        const moved = experience.moveSceneTo(editor.project, readSceneIndex(editor.project, scene), readSceneIndex(editor.project, to));
        editor.change("Scene moved", moved.project, moved.index);
        return sayProject(moved.project);
      }),
    defineTool("select_scene", "Choose a scene (and an animation) on the page, as a click on the scene list does, so the person sees it in the live view.",
      {scene: sceneNumber, animation: animationNumber}, ["scene"], ({scene, animation}) => {
        const {editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        const animationIndex = animation === undefined ? 0 : readAnimationIndex(editor.project.scenes[index], animation);
        editor.select(index, animationIndex);
        return `Scene ${scene}, animation ${animationIndex + 1} is chosen.`;
      }),
    defineTool("change_tool",
      "Draw a scene with another tool. Its content and actions become the new tool's example; the words and moods stay.",
      {scene: sceneNumber, tool: {type: "string"}}, ["scene", "tool"], ({scene, tool}) => {
        const {app, editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        const entry = findToolForScene(app.catalogue, tool, editor.project.resolution);
        const changed = model.changeSceneTemplate(editor.project.scenes[index], entry, editor.project.resolution, editor.project);
        const oldCount = editor.project.scenes[index].animations.length;
        changeScene(editor, index, changed, "Tool changed");
        // the new tool's example can need more animations than the scene had words for: say so, or the video runs silent there
        const added = changed.animations.length - oldCount;
        const silentList = changed.animations.map((animation, at) => (animation.words.trim() || model.hasOwnSeconds(animation) ? 0 : at + 1)).filter(Boolean);
        const said = saySceneShort(readEditor(host).editor.project.scenes[index], index);
        return silentList.length === 0 ? said
          : {...said, note: `${silentList.length === 1 ? `Animation ${silentList[0]} has` : `Animations ${silentList.join(", ")} have`} no words`
                          + `${added > 0 ? ` (${added} added for the new tool's example)` : ""}: give them words with set_animation, or remove them with remove_animation.`};
      }),
    defineTool("set_scene_content",
      "Change a scene's content. `content` holds the fields to change, as get_tool's contentSchema describes; a field you leave out stays, a field you give is replaced whole (a list is replaced by your list), and a field you give as null is taken away. A renamed item is renamed in the actions that name it.",
      {scene: sceneNumber, content: {type: "object", description: "The content fields to set."}}, ["scene", "content"], ({scene, content}) => {
        const {app, editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        const chosen = editor.project.scenes[index];
        if (!content || typeof content !== "object" || Array.isArray(content)) {
          throw new Error("`content` is an object of fields, as in get_scene's content.");
        }
        const entry = findEntry(app.catalogue, chosen.template);
        const merged = Object.fromEntries(Object.entries({...chosen.data, ...content}).filter(([, value]) => value !== null));
        changeScene(editor, index, model.changeSceneContent(entry, chosen, merged), "Content changed");
        const saved = readEditor(host).editor.project.scenes[index];
        const exampleLeft = sayExampleLeft(saved, entry, editor.project.resolution);
        return {...saySceneShort(saved, index), ...(exampleLeft ? {example_left: exampleLeft.fieldList} : {}),
                note: `${exampleLeft ? `${exampleLeft.sentence} ` : ""}Run check_scene to see what d2v refuses.`};
      }),
    defineTool("set_scene_title",
      "Name a scene. The video prints the title in its top-left corner; a scene still named by the studio prints none. "
      + "`line` is the smaller line under the title (get_scene shows it as `line`); \"\" takes it away, and left out it stays.",
      {scene: sceneNumber, title: {type: "string", maxLength: model.MAX_TITLE_CHARS},
       line: {type: "string", maxLength: model.MAX_TITLE_LINE_CHARS}}, ["scene", "title"], ({scene, title, line}) => {
        const {editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        if (String(title).length > model.MAX_TITLE_CHARS) {
          throw new Error(`A title is at most ${model.MAX_TITLE_CHARS} characters, so it fits the corner.`);
        }
        if (line !== undefined && String(line).length > model.MAX_TITLE_LINE_CHARS) {
          throw new Error(`The line under the title is at most ${model.MAX_TITLE_LINE_CHARS} characters.`);
        }
        const renamed = experience.renameScene(editor.project.scenes[index], String(title));
        changeScene(editor, index, line === undefined ? renamed : {...renamed, titleLine: String(line)}, "Title changed");
        const lineSaid = line === undefined ? "" : line ? `, with the line "${line}" under it` : ", with no line under it";
        return `Scene ${scene} is called "${title}"${lineSaid}.`;
      }),
    defineTool("set_scene_look",
      "Give one scene its own look from get_options, or \"\" to draw it in the project's look again.",
      {scene: sceneNumber, look: {type: "string", description: "A look from get_options, or \"\" for the project's look."}},
      ["scene", "look"], ({scene, look}) => {
        const {app, editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        if (look !== "" && !app.catalogue.styles.includes(look)) {
          throw new Error(`The look is one of: ${app.catalogue.styles.join(", ")}, or "" for the project's look.`);
        }
        changeScene(editor, index, {...editor.project.scenes[index], style: look || undefined}, "Look changed");
        return look ? `Scene ${scene} is drawn in the look ${look}.` : `Scene ${scene} is drawn in the project's look (${editor.project.style}).`;
      }),
    defineTool("set_screen_filter",
      "Draw the scenes as an old tube television shows them (faint lines across the picture, colours that bleed a little, a fine grille, darker corners): the filter named \"old_screen\", for the whole project or, with `scene`, for one scene. For one scene, \"\" follows the project and \"off\" keeps it plain; for the project, \"\" or \"off\" turns it off. The live view shows the plain picture; the fast preview and the full video show the filter. Use it for a retro, arcade or old-game video, never for a lesson the viewer must read closely.",
      {filter: {type: "string", enum: SCREEN_FILTER_LIST}, scene: {...sceneNumber, description: "Leave out to set the whole project."}},
      ["filter"], ({filter, scene}) => {
        const {editor} = readEditor(host);
        if (!SCREEN_FILTER_LIST.includes(filter)) {
          throw new Error(`The filter is one of: ${SCREEN_FILTER_LIST.map((name) => `"${name}"`).join(", ")}.`);
        }
        if (scene === undefined) {
          editor.change("Screen filter changed", {...editor.project, screenFilter: filter === OLD_SCREEN ? OLD_SCREEN : undefined}, editor.selectedIndex);
          return filter === OLD_SCREEN ? "Every scene is drawn on an old screen, unless a scene says off." : "The project has no screen filter.";
        }
        const index = readSceneIndex(editor.project, scene);
        changeScene(editor, index, {...editor.project.scenes[index], screenFilter: filter || undefined}, "Screen filter changed");
        return filter === OLD_SCREEN ? `Scene ${scene} is drawn on an old screen.` : filter === "off" ? `Scene ${scene} stays plain.`
                                                                                                    : `Scene ${scene} follows the project's screen filter.`;
      }),
    defineTool("add_recording",
      "Add a screen recording (an .mp4) to the open project, as the Picture part's \"Add your own pictures and recordings\" button does, from an address the page can fetch (http or https, such as a file served on this computer). The answer's `source` goes in a tool's recording field (`src`). With `scene`, the recording also joins that scene's pictures.",
      {url: {type: "string", minLength: 1, description: "Where the page fetches the .mp4 from."},
       name: {type: "string", minLength: 1, description: "The file's name, ending in .mp4."}, scene: {...sceneNumber, description: "Leave out to add it to the project only."}},
      ["url", "name"], async ({url, name, scene}) => {
        const {editor} = readEditor(host);
        if (!/\.mp4$/i.test(String(name))) {
          throw new Error("A recording is an .mp4 file, so its name ends in .mp4.");
        }
        const index = scene === undefined ? -1 : readSceneIndex(editor.project, scene);
        const fetched = await (deps.fetch || globalThis.fetch)(String(url));
        if (!fetched.ok) {
          throw new Error(`The page could not fetch ${url}: the address answered ${fetched.status}.`);
        }
        const kept = await api.keepOwnRecording(folderOf(editor), String(name), encodeBytesAsBase64(new Uint8Array(await fetched.arrayBuffer())));
        const project = editor.project;
        const added = {...project, pictures: [...(project.pictures || []), {file: kept.file, prompt: kept.prompt}],
                       scenes: project.scenes.map((old, at) => (at === index ? {...old, pictures: [...(old.pictures || []), kept.file]} : old))};
        editor.change("Recording added", added, index === -1 ? editor.selectedIndex : index);
        return {source: `resource:${kept.file}`, ...(index === -1 ? {} : {scene})};
      }),
    defineTool("set_avatar",
      "Set the presenter's face in one scene: none, or a circle in a corner, small or large. Leave out what stays.",
      {scene: sceneNumber, shape: {type: "string", enum: AVATAR_SHAPE_LIST}, corner: {type: "string", enum: AVATAR_CORNER_LIST},
       size: {type: "string", enum: AVATAR_SIZE_LIST}, face: {type: "string", description: "A face from get_options; leave out for the project's face."}},
      ["scene"], ({scene, shape, corner, size, face}) => {
        const {app, editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        if (face !== undefined && !app.catalogue.faces.includes(face)) {
          throw new Error(`The face is one of: ${app.catalogue.faces.join(", ")}.`);
        }
        const chosen = editor.project.scenes[index];
        const part = {...(shape !== undefined ? {shape} : {}), ...(corner !== undefined ? {corner} : {}), ...(size !== undefined ? {size} : {}),
                      ...(face !== undefined ? {face} : {})};
        changeScene(editor, index, {...chosen, avatar: {...(chosen.avatar || {shape: "none"}), ...part}}, "Avatar changed");
        return readEditor(host).editor.project.scenes[index].avatar;
      }),
  ];

  const animationTools = [
    defineTool("set_animation",
      "Set what one animation holds: the sentence the voice says (leave it empty for a silent animation and give `seconds` for how long it lasts), its mood, its voice take (`take`, to speak the line again in another way), and the actions that play while it speaks (the picture changes when the next animation starts). Leave out what stays. `actions` replaces the animation's actions with the list you give; the action names and targets come from get_tool. " + GUIDE_WORDS,
      {scene: sceneNumber, animation: animationNumber, words: {type: "string"},
       mood: {type: "string", description: "A mood from get_options. It is set by hand: the project's personality never changes it. An empty text gives the animation's mood back to the personality."},
       seconds: SILENT_SECONDS_PROPERTY, take: TAKE_PROPERTY,
       actions: {type: "array", items: {type: "object", properties: {action: {type: "string"}, targets: {type: "array"}}, required: ["action"]}}},
      ["scene", "animation"], ({scene, animation, words, mood, seconds, take, actions}) => {
        const {app, editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        const chosen = editor.project.scenes[index];
        const animationIndex = readAnimationIndex(chosen, animation);
        if (mood !== undefined && mood !== "" && !app.catalogue.moods.includes(mood)) {
          throw new Error(`The mood is one of: ${app.catalogue.moods.join(", ")}, or an empty text to give it back to the personality.`);
        }
        const old = chosen.animations[animationIndex];
        const events = actions === undefined ? old.events : buildEvents(findEntry(app.catalogue, chosen.template), chosen, actions);
        const written = writeTake({...old, ...(words !== undefined ? {words: String(words)} : {}),
                                   ...(seconds !== undefined ? {seconds: readSilentSeconds(seconds)} : {}), events}, take);
        const next = mood === undefined ? written : changeAnimationMood(written, mood === "" ? BY_PERSONALITY_MOOD : mood);
        changeScene(editor, index, model.replaceAnimation(chosen, animationIndex, next), "Animation changed");
        return sayAnimation(readEditor(host).editor.project.scenes[index].animations[animationIndex], animationIndex);
      }),
    defineTool("add_animation", "Add an animation at the end of a scene, with its words, mood, length in seconds (when it has no words), voice take and actions when given.",
      {scene: sceneNumber, words: {type: "string"}, mood: {type: "string"}, seconds: SILENT_SECONDS_PROPERTY, take: TAKE_PROPERTY,
       actions: {type: "array", items: {type: "object", properties: {action: {type: "string"}, targets: {type: "array"}}, required: ["action"]}}},
      ["scene"], ({scene, words, mood, seconds, take, actions}) => {
        const {app, editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        if (mood !== undefined && !app.catalogue.moods.includes(mood)) {
          throw new Error(`The mood is one of: ${app.catalogue.moods.join(", ")}.`);
        }
        const chosen = editor.project.scenes[index];
        const events = actions === undefined ? undefined : buildEvents(findEntry(app.catalogue, chosen.template), chosen, actions);
        const grown = model.addAnimation(chosen);
        const last = grown.animations.length - 1;
        const written = writeTake({...grown.animations[last], ...(words !== undefined ? {words: String(words)} : {}),
                                   ...(seconds !== undefined ? {seconds: readSilentSeconds(seconds)} : {}),
                                   ...(events !== undefined ? {events} : {})}, take);
        const filled = model.replaceAnimation(grown, last, mood === undefined ? written : changeAnimationMood(written, mood));
        changeScene(editor, index, filled, "Animation added");
        return sayAnimation(filled.animations[last], last);
      }),
    defineTool("remove_animation", "Remove an animation. The last animation of a scene stays. The person can undo it.",
      {scene: sceneNumber, animation: animationNumber}, ["scene", "animation"], ({scene, animation}) => {
        const {editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        const chosen = editor.project.scenes[index];
        const animationIndex = readAnimationIndex(chosen, animation);
        if (chosen.animations.length === 1) {
          throw new Error("A scene needs one animation, so the last animation stays.");
        }
        changeScene(editor, index, model.removeAnimation(chosen, animationIndex), "Animation removed");
        return `Animation ${animation} of scene ${scene} is removed.`;
      }),
    defineTool("set_announcer",
      "Speak one scene as an opening by an announcer style (get_options `announcerStyles`): each animation is one line of the announcer, "
      + "of a kind the style has, and the style's own voice, sounds and music play under the scene. `style` \"\" takes the announcer away. "
      + "A name to shout (`name`) must be written in the animation's words; `spelling` is how the voice should say it. "
      + "Leave out what stays. " + GUIDE_WORDS,
      {scene: sceneNumber, style: {type: "string", description: "A style id from get_options `announcerStyles`, or \"\" for no announcer."},
       lines: {type: "array", description: "What to set on animations: each {animation, kind, name, spelling}. Leave out what stays; name \"\" takes a name away.",
               items: {type: "object", properties: {animation: animationNumber, kind: {type: "string"}, name: {type: "string"}, spelling: {type: "string"}},
                       required: ["animation"], additionalProperties: false}}},
      ["scene", "style"], ({scene, style, lines}) => {
        const {app, editor} = readEditor(host);
        const index = readSceneIndex(editor.project, scene);
        const styles = app.catalogue.announcerStyles || [];
        let next = announcer.setSceneAnnouncer(editor.project.scenes[index], style, styles);
        for (const line of style === announcer.NO_ANNOUNCER ? [] : lines || []) {
          const at = readAnimationIndex(next, line.animation);
          let animation = next.animations[at];
          animation = line.kind === undefined ? animation : announcer.changeLineKind(animation, line.kind);
          animation = line.name === undefined ? animation : announcer.changeLineName(animation, line.name);
          animation = line.spelling === undefined ? animation : announcer.changeLineSpelling(animation, line.spelling);
          next = model.replaceAnimation(next, at, animation);
        }
        const problems = announcer.listAnnouncerProblems(next, styles);
        if (problems.length) {
          throw new Error(problems.map((problem) => problem.text).join(" "));
        }
        changeScene(editor, index, next, "Announcer changed");
        return sayAnnouncer(readEditor(host).editor.project.scenes[index]);
      }),
    defineTool("undo", "Take back the last delete, tool change, removal, scene move, scene addition or other change made with these tools or the page's buttons, as the Undo button does.",
      {}, [], () => {
        const {editor} = readEditor(host);
        if (editor.undoCount === 0) {
          throw new Error("There is nothing to undo.");
        }
        editor.undo();
        return sayProject(readEditor(host).editor.project);
      }),
  ];

  const videoTools = [
    defineTool("start_fast_preview",
      "Start the Fast preview: a small video with the quick voice and no faces, made on the server in a few minutes. Read its progress with get_fast_preview_status. Give `scene` to preview that scene alone. " + GUIDE_WORDS,
      {scene: sceneNumber}, [], async ({scene}) => {
        const {editor} = readEditor(host);
        const sceneId = scene === undefined ? "" : editor.project.scenes[readSceneIndex(editor.project, scene)].id;
        await editor.saveNow();
        return api.startPreview(folderOf(editor), sceneId);
      }),
    defineTool("get_fast_preview_status",
      "Say how far the Fast preview is: status idle, running (with done of total and a message), done or failed. When done, `address` is the video.",
      {}, [], async () => {
        const {editor} = readEditor(host);
        const job = await api.readPreviewJob(folderOf(editor));
        return job.status === "done" ? {...job, address: videoAddress(editor, "preview")} : job;
      }, true),
    defineTool("start_full_video",
      "Start the Full video: the whole video at full size with the presenter's face talking, made on the server. It takes minutes to hours. Read its progress with get_full_video_status.",
      {}, [], async () => {
        const {editor} = readEditor(host);
        await editor.saveNow();
        return api.startFullVideo(folderOf(editor));
      }),
    defineTool("get_full_video_status",
      "Say how far the Full video is: status idle, running (with the phase, done of total and a message), done, stopped or failed with the reason. When done, `address` is the video.",
      {}, [], async () => {
        const {editor} = readEditor(host);
        const job = await api.readFullVideoJob(folderOf(editor));
        return job.status === "done" ? {...job, address: videoAddress(editor, "full")} : job;
      }, true),
    defineTool("stop_full_video", "Stop the Full video that is running. The next start goes on from what was already drawn and made.",
      {}, [], () => api.stopFullVideo(folderOf(readEditor(host).editor))),
    defineTool("watch_video", "Show a finished video on the page's stage, so the person sees it. `which` is preview or full; the video must be done.",
      {which: {type: "string", enum: ["preview", "full"]}}, ["which"], async ({which}) => {
        const {editor} = readEditor(host);
        const job = which === "preview" ? await api.readPreviewJob(folderOf(editor)) : await api.readFullVideoJob(folderOf(editor));
        if (job.status !== "done") {
          throw new Error(`The ${which} video is not done (status ${job.status}). Start it and wait for status done.`);
        }
        editor.watch(videoAddress(editor, which));
        return `The ${which} video plays on the stage.`;
      }),
    defineTool("export_project",
      "Export for the agent (way A): save the project as the request folder the media-vibe-studio skill makes a video from. Gives the folder on the studio's machine, the command that makes the video there, and the zip's address.",
      {}, [], async () => {
        const {editor} = readEditor(host);
        await editor.saveNow();
        const made = await api.exportProject(folderOf(editor));
        return {...made, zipAddress: `api/projects/${encodeURIComponent(folderOf(editor))}/export/download`};
      }),
  ];

  return [...readTools, ...projectTools, ...sceneTools, ...animationTools, ...videoTools];
}

// Give me the modelContext this browser has: the proposal's `document.modelContext`, or `navigator.modelContext` of the earlier drafts.
export function findModelContext(pageDocument, pageNavigator) {
  return (pageDocument && pageDocument.modelContext) || (pageNavigator && pageNavigator.modelContext) || null;
}

// Register the tools with the modelContext; give me a function that takes them away again. A modelContext with `registerTool` gets each
// tool with an abort signal (the proposal's way to unregister); one with only `provideContext` gets the whole list at once.
export function registerTools(modelContext, toolList) {
  if (typeof modelContext.registerTool === "function") {
    const controller = new AbortController();
    for (const tool of toolList) {
      modelContext.registerTool(tool, {signal: controller.signal});
    }
    return () => controller.abort();
  }
  if (typeof modelContext.provideContext === "function") {
    modelContext.provideContext({tools: toolList});
    return () => modelContext.provideContext({tools: []});
  }
  throw new Error("This browser's modelContext has neither registerTool nor provideContext.");
}
