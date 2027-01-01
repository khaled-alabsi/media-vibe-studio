// Features: the tools an AI agent calls through WebMCP (webmcp_tools.js), against a fake page and a fake server.
// Run: node --test studio/tests/webmcp_tools.test.mjs
import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import * as model from "../web/src/project_model.js";
import {buildTools, findModelContext, registerTools} from "../web/src/webmcp_tools.js";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const TEMPLATES_DIR = path.resolve(HERE, "../../renderer_web/templates");
const GUIDE_TEXT = readFileSync(path.resolve(HERE, "../docs/agent-guide.md"), "utf8");

// Give me a tool as the studio's catalogue gives it, read from the tool's own contract file.
function readEntry(name) {
  const contract = JSON.parse(readFileSync(path.join(TEMPLATES_DIR, `${name}.contract.json`), "utf8"));
  return {name: contract.template, useFor: contract.use_for, hint: contract.hint || "", dataSchema: contract.data_schema,
          ids: contract.ids, actions: contract.actions, example: contract.example};
}

const CATALOGUE = {templates: [readEntry("text_card"), readEntry("pie")], moods: ["calm", "happy", "serious"], styles: ["clean", "sketch"],
                   faces: ["kenji", "maria"],
                   soundSets: [{id: "standard", title: "Soft dings and pin drops"}, {id: "arcade", title: "Retro arcade bleeps"}],
                   music: [{id: "calm-piano", title: "Calm piano", mood: "calm; soft"}, {id: "bright-pop", title: "Bright pop", mood: "happy; upbeat"}],
                   voiceEffects: [{id: "megaphone", title: "Megaphone"}, {id: "broadcast", title: "Broadcast"}],
                   personalities: [{id: "iri", title: "Iri", summary: "Level-headed and curious."},
                                   {id: "sunny", title: "Sunny", summary: "Warm and happy."}],
                   announcerStyles: [{id: "arena-model-showdown", title: "Arena model showdown", summary: "A boxing-ring announcer calls two models in.",
                                      kinds: [{id: "hush", title: "Hush", useFor: "The quiet first line."},
                                              {id: "rising", title: "Rising", useFor: "The line that builds."},
                                              {id: "name", title: "Name", useFor: "A name shouted."}]}]};
const ME = {user: "ahmed", otherUsers: []};

// A page: the project it holds, the undo steps the way the page keeps them (a labelled change keeps the project as it was), and the
// calls the tools made, in order.
function buildPage({isLoggedIn = true, isOpen = true} = {}) {
  const callList = [];
  const first = {...model.addScene({name: "Heart", folder: "heart", kind: "short", resolution: [1080, 1920], language: "en", face: "kenji",
                                    style: "clean", owner: "ahmed", scenes: [model.buildSceneFromTemplate(CATALOGUE.templates[0], "scene-1", "Opening", [1080, 1920])]},
                                   CATALOGUE.templates[1], 0).project};
  const page = {callList, refusedScenes: [], project: first, selectedIndex: 0, animationIndex: 0, undoStepList: [], watched: null, jobs: {preview: {status: "idle"}, full: {status: "idle"}}};
  const editor = {
    get project() { return page.project; },
    get selectedIndex() { return page.selectedIndex; },
    get animationIndex() { return page.animationIndex; },
    get undoCount() { return page.undoStepList.length; },
    saveProblem: "",
    change(label, next, index) {
      callList.push(`change:${label}`);
      page.undoStepList.push(page.project);
      page.project = next;
      page.selectedIndex = index;
    },
    select(index, animation) { page.selectedIndex = index; page.animationIndex = animation; },
    undo() { page.project = page.undoStepList.pop(); },
    saveNow: async () => { callList.push("saveNow"); },
    watch(address) { page.watched = address; },
  };
  const app = {me: ME, catalogue: CATALOGUE, openProject: (project, topic) => callList.push(`open:${project.folder}:${topic}`),
               closeProject: () => callList.push("close")};
  const api = {
    listProjects: async () => [{folder: "heart", name: "Heart", kind: "short", owner: "ahmed", sceneCount: 2, updatedAt: "2026-01-01T00:00:00Z"}],
    createProject: async (name, kind) => { callList.push(`create:${name}:${kind}`); return {...page.project, name, kind, folder: "new-one"}; },
    saveProject: async (project) => { page.savedProject = project; callList.push(`save:${project.folder}`); return {revision: 7}; },
    loadProject: async (folder) => ({...page.project, folder}),
    makeShort: async (folder, scenes, name) => {
      callList.push(`makeShort:${folder}:${scenes.join(",")}:${name}`);
      return {...page.project, kind: "short", resolution: [1080, 1920], folder: "heart-short", name: name || `${page.project.name} (Short)`,
              scenes: scenes.map((number) => page.project.scenes[number - 1])};
    },
    listSamples: async () => [{folder: "qwen-speed", title: "Qwen speed", kind: "long", sceneCount: 17, youtube: ""},
                              {folder: "qwen-speed-short", title: "Qwen speed (Short)", kind: "short", sceneCount: 6, youtube: "https://youtu.be/abc"}],
    startFromSample: async (folder) => { callList.push(`startFromSample:${folder}`); return {...page.project, folder: "qwen-speed-2", name: "Qwen speed 2", owner: "ahmed"}; },
    listVideoTemplates: async () => [{styleName: "who-is-actor", typeName: "", title: "Who is actor", kind: "short", sceneCount: 8, firstScene: {id: "s00"}, resolution: [1080, 1920]},
                                     {styleName: "who-is-place", typeName: "vacation", title: "Who is place, vacation", kind: "short", sceneCount: 6, firstScene: {id: "s00"}, resolution: [1080, 1920]}],
    startFromVideoTemplate: async (styleName, typeName) => {
      callList.push(`startFromVideoTemplate:${styleName}:${typeName}`);
      return {...page.project, folder: typeName ? "who-is-place-vacation" : "who-is-actor", name: typeName ? "Who is place, vacation" : "Who is actor", owner: "ahmed"};
    },
    keepAsSample: async (folder) => { callList.push(`keepAsSample:${folder}`); return {folder, title: "Heart", kind: "short", sceneCount: 2, youtube: ""}; },
    checkScene: async () => ({findings: [{code: "TEXT_TOO_LONG", detail: "too long"}]}),
    buildPreview: async (scene) => page.refusedScenes.includes(scene.id) ? {timeline: null, timing: null, findings: [{code: "SCHEMA", detail: "stages.1.name: too long"}]}
                                                                           : {timeline: {}, timing: {}, findings: []},
    startPreview: async (folder, sceneId) => { callList.push(`startPreview:${folder}:${sceneId}`); return {status: "running", done: 0, total: 3}; },
    readPreviewJob: async () => page.jobs.preview,
    startFullVideo: async () => { callList.push("startFull"); return {status: "running"}; },
    readFullVideoJob: async () => page.jobs.full,
    stopFullVideo: async () => ({status: "running", message: "Stopping"}),
    exportProject: async () => ({path: "/p/request", command: "mvs run --request /p/request", sceneCount: 2, missingPictures: []}),
  };
  const host = {getApp: () => (isLoggedIn ? app : null), getEditor: () => (isLoggedIn && isOpen ? editor : null)};
  api.keepOwnRecording = async (folder, name, data) => { callList.push(`keepRecording:${folder}:${name}:${data}`); return {file: "recording-abc.mp4", prompt: name}; };
  // the page's fetch: one film at a known address, every other address missing
  const fetchFilm = async (url) => (url === "http://127.0.0.1:9/walk.mp4"
    ? {ok: true, status: 200, arrayBuffer: async () => new Uint8Array([104, 105]).buffer} : {ok: false, status: 404});
  const toolList = buildTools({host, api, guideText: GUIDE_TEXT, deps: {now: () => 7, fetch: fetchFilm}});
  const byName = Object.fromEntries(toolList.map((tool) => [tool.name, tool]));
  // Call a tool the way an agent does and give back its answer as the value (JSON text parsed) or the problem's text.
  const call = async (name, args = {}) => {
    const answer = await byName[name].execute(args);
    const text = answer.content[0].text;
    if (answer.isError) {
      return {problem: text};
    }
    try {
      return JSON.parse(text);
    } catch (error) {
      return text;
    }
  };
  return {page, call, toolList, byName};
}

test("every tool has a plain description, an object schema and an execute function, and the names are unique", () => {
  const {toolList} = buildPage();
  assert.ok(toolList.length >= 30);
  assert.equal(new Set(toolList.map((tool) => tool.name)).size, toolList.length);
  for (const tool of toolList) {
    assert.match(tool.name, /^[a-z]+(_[a-z]+)*$/);
    assert.ok(tool.description.length > 20, tool.name);
    assert.equal(tool.inputSchema.type, "object", tool.name);
    assert.ok(Array.isArray(tool.inputSchema.required), tool.name);
    assert.equal(typeof tool.execute, "function", tool.name);
  }
});

test("the guide names every tool, and every tool the guide names exists", () => {
  const {toolList} = buildPage();
  // `undo` is the one tool with a one-word name; every other name has an underscore, which is how a tool name is told from other code words.
  const namedInGuide = new Set([...GUIDE_TEXT.matchAll(/`([a-z]+(?:_[a-z]+)*)`/g)].map((match) => match[1]));
  for (const tool of toolList) {
    assert.ok(namedInGuide.has(tool.name), `${tool.name} is not in the guide`);
  }
  const names = new Set(toolList.map((tool) => tool.name));
  for (const name of [...namedInGuide].filter((one) => one.includes("_"))) {
    assert.ok(names.has(name),`the guide names ${name}, which is no tool`);
  }
});

test("the tools register with registerTool and an abort signal, or with provideContext, and the page's own modelContext is found", () => {
  const {toolList} = buildPage();
  const registered = [];
  const withRegister = {registerTool: (tool, options) => registered.push([tool.name, options.signal])};
  const stop = registerTools(withRegister, toolList);
  assert.equal(registered.length, toolList.length);
  assert.ok(registered.every(([, signal]) => signal.aborted === false));
  stop();
  assert.ok(registered.every(([, signal]) => signal.aborted === true));
  const provided = [];
  registerTools({provideContext: (context) => provided.push(context.tools.length)}, toolList)();
  assert.deepEqual(provided, [toolList.length, 0]);
  assert.throws(() => registerTools({}, toolList), /neither registerTool nor provideContext/);
  const modern = {registerTool() {}};
  const older = {provideContext() {}};
  assert.equal(findModelContext({modelContext: modern}, {modelContext: older}), modern);
  assert.equal(findModelContext({}, {modelContext: older}), older);
  assert.equal(findModelContext({}, {}), null);
});

test("with nobody logged in or no project open, a tool says what to do instead of failing", async () => {
  const loggedOut = buildPage({isLoggedIn: false});
  assert.equal((await loggedOut.call("get_status")).screen, "login");
  assert.match((await loggedOut.call("get_project")).problem, /Nobody is logged in/);
  const noProject = buildPage({isOpen: false});
  assert.equal((await noProject.call("get_status")).screen, "projects");
  assert.match((await noProject.call("add_scene", {tool: "pie"})).problem, /No project is open/);
  assert.equal((await noProject.call("list_projects"))[0].folder, "heart");
});

test("an agent reads the guide, the tools' contracts and the open project", async () => {
  const {call} = buildPage();
  assert.equal(await call("get_studio_guide"), GUIDE_TEXT);
  const status = await call("get_status");
  assert.deepEqual([status.screen, status.chosenScene, status.sceneCount], ["editor", 1, 2]);
  assert.deepEqual((await call("list_tools")).map((one) => one.name), ["text_card", "pie"]);
  const pie = await call("get_tool", {tool: "pie"});
  assert.deepEqual(Object.keys(pie.actions), ["show", "highlight"]);
  assert.equal(pie.example.data.slices.length, 3);
  assert.match((await call("get_tool", {tool: "nope"})).problem, /no tool called "nope"/);
  const scene = await call("get_scene", {scene: 2});
  assert.equal(scene.tool, "pie");
  assert.equal(scene.content.slices[0].id, "search");
  assert.match((await call("get_scene", {scene: 9})).problem, /Scene 9 does not exist/);
});

test("a tool's change goes through the editor's labelled change, so the page shows it and Undo takes it back", async () => {
  const {page, call} = buildPage();
  const added = await call("add_scene", {tool: "text_card", title: "Why"});
  assert.deepEqual([added.scene, added.title, added.tool], [3, "Why", "text_card"]);
  assert.ok(page.callList.includes("change:Scene added"));
  assert.equal(page.selectedIndex, 2);
  assert.equal((await call("duplicate_scene", {scene: 2})).scene, 3);
  assert.equal(page.project.scenes.length, 4);
  await call("move_scene", {scene: 4, to: 1});
  assert.equal(page.project.scenes[0].title, "Why");
  await call("delete_scene", {scene: 1});
  assert.ok(page.callList.includes("change:Scene deleted"));
  const stepsBefore = page.undoStepList.length;
  const undone = await call("undo");
  assert.equal(undone.scenes.length, 4);
  assert.equal(page.undoStepList.length, stepsBefore - 1);
});

test("a scene's content is changed through the page's rename rule, so the actions that name an item follow it", async () => {
  const {page, call} = buildPage();
  const scene = (await call("get_scene", {scene: 2}));
  assert.deepEqual(scene.animations.map((animation) => animation.actions.map((action) => action.action)), [["show"], ["highlight"]]);
  const slices = scene.content.slices.map((slice) => (slice.id === "search" ? {...slice, id: "web"} : slice));
  await call("set_scene_content", {scene: 2, content: {slices}});
  const changed = page.project.scenes[1];
  assert.equal(changed.data.slices[0].id, "web");
  assert.deepEqual(changed.animations[1].events[0].targets, ["web"]);
  assert.equal(changed.data.donut, true);
  assert.match((await call("set_scene_content", {scene: 2, content: [1]})).problem, /object of fields/);
});

test("the animations take words, a mood and actions, and refuse a mood or an action the studio does not offer", async () => {
  const {page, call} = buildPage();
  const animation = await call("set_animation", {scene: 2, animation: 2, words: "Search is the biggest share.", mood: "serious",
                                         actions: [{action: "highlight", targets: ["direct"]}]});
  assert.deepEqual([animation.words, animation.mood, animation.actions[0].targets], ["Search is the biggest share.", "serious", ["direct"]]);
  assert.equal(page.project.scenes[1].animations[1].events[0].action, "highlight");
  assert.match((await call("set_animation", {scene: 2, animation: 1, mood: "furious"})).problem, /The mood is one of: calm, happy, serious/);
  assert.match((await call("set_animation", {scene: 2, animation: 1, actions: [{action: "explode"}]})).problem, /does not offer the action "explode".*show, highlight/);
  assert.match((await call("set_animation", {scene: 2, animation: 5, words: "x"})).problem, /Animation 5 does not exist.*add_animation/);
  const added = await call("add_animation", {scene: 2, words: "A third animation.", mood: "happy"});
  assert.deepEqual([added.animation, added.words], [3, "A third animation."]);
  await call("remove_animation", {scene: 2, animation: 3});
  assert.equal(page.project.scenes[1].animations.length, 2);
  while (page.project.scenes[0].animations.length > 1) {
    await call("remove_animation", {scene: 1, animation: 1});
  }
  assert.match((await call("remove_animation", {scene: 1, animation: 1})).problem, /last animation stays/);
});

test("a content field given as null is taken away, defect", async () => {
  // Defect: set_scene_content kept every field left out, so an agent moving a hardware stack from `file` to `parts` could
  // not take `file` away, and the scene was refused for holding both. Fix: a field given as null is removed.
  const {page, call} = buildPage();
  await call("set_scene_content", {scene: 2, content: {donut: true}});
  assert.equal(page.project.scenes[1].data.donut, true);
  await call("set_scene_content", {scene: 2, content: {donut: null}});
  assert.equal("donut" in page.project.scenes[1].data, false);
});

test("add_scene and set_scene_content name the content fields that still hold the tool's example, defect", async () => {
  // Defect: a scene added with add_scene starts with the tool's example; set_scene_content keeps every field left out, so
  // example chips and marks with made-up numbers stayed in a scene and no answer said so. Fix: both answers list the fields
  // still equal to the example in `example_left`, with a sentence saying how to set or take them away; nothing is refused.
  const {page, call} = buildPage();
  const added = await call("add_scene", {tool: "pie", title: "Traffic"});
  assert.deepEqual(added.example_left, ["donut", "centre", "slices"]);
  assert.match(added.note, /donut, centre and slices still hold the tool's example: set them, or give them as null to take them away\./);
  const slices = [{id: "a", label: "A", value: 60}, {id: "b", label: "B", value: 40}];
  const some = await call("set_scene_content", {scene: 3, content: {slices}});
  assert.deepEqual(some.example_left, ["donut", "centre"]);
  assert.match(some.note, /donut and centre still hold the tool's example.*Run check_scene/);
  const rest = await call("set_scene_content", {scene: 3, content: {donut: null, centre: {value: "100", caption: "visits"}}});
  assert.equal("example_left" in rest, false);
  assert.doesNotMatch(rest.note, /example/);
  assert.equal(page.project.scenes[2].data.slices[0].id, "a");
});

test("an agent sees and changes the line under a scene's title, defect", async () => {
  // Defect: the page's "Line under the title" was neither shown by get_scene nor settable by any tool, so an agent could
  // not see or take away a line ("Where HotRod runs") the owner never asked for. Fix: get_scene shows it as `line`, and
  // set_scene_title takes `line`, "" taking it away.
  const {page, call} = buildPage();
  await call("set_scene_title", {scene: 1, title: "My setup", line: "Where it runs"});
  assert.equal(page.project.scenes[0].titleLine, "Where it runs");
  assert.equal((await call("get_scene", {scene: 1})).line, "Where it runs");
  await call("set_scene_title", {scene: 1, title: "My setup"});
  assert.equal(page.project.scenes[0].titleLine, "Where it runs");
  await call("set_scene_title", {scene: 1, title: "My setup", line: ""});
  assert.equal(page.project.scenes[0].titleLine, "");
  assert.equal("line" in (await call("get_scene", {scene: 1})), false);
});

test("a new animation keeps the actions it is given, defect", async () => {
  // Defect: add_animation took only words and a mood; the actions an agent sent were dropped without a word, and the new
  // animation lit nothing. Fix: it takes actions as set_animation does, checked against the scene's tool.
  const {page, call} = buildPage();
  const added = await call("add_animation", {scene: 2, words: "Direct is the smallest.", actions: [{action: "highlight", targets: ["direct"]}]});
  assert.deepEqual(added.actions[0].targets, ["direct"]);
  assert.equal(page.project.scenes[1].animations[2].events[0].action, "highlight");
  assert.match((await call("add_animation", {scene: 2, actions: [{action: "explode"}]})).problem, /does not offer the action "explode"/);
});

test("the last scene stays, a long title is refused, and settings and the avatar are checked against the studio's choices", async () => {
  const {page, call} = buildPage();
  assert.match((await call("set_scene_title", {scene: 1, title: "x".repeat(60)})).problem, /at most 48 characters/);
  assert.equal(page.project.scenes[0].title, "Opening");
  await call("set_scene_title", {scene: 1, title: "How it starts"});
  assert.equal(page.project.scenes[0].title, "How it starts");
  assert.equal(page.project.scenes[0].titleIsDefault, undefined);
  assert.match((await call("set_project_settings", {language: "fr"})).problem, /language is one of: en, de, tr/);
  assert.match((await call("set_project_settings", {look: "neon"})).problem, /look is one of: clean, sketch/);
  const settings = await call("set_project_settings", {name: "The heart", language: "de", face: "maria", look: "sketch"});
  assert.deepEqual([settings.name, settings.language, settings.face, settings.look], ["The heart", "de", "maria", "sketch"]);
  // Defect: a one-word settings change answered with the whole project, every scene and its words, about 15,000
  // characters in a real project. Fix: the answer is the settings alone.
  assert.equal(settings.scenes, undefined, "the settings answer holds no scenes defect");
  const avatar = await call("set_avatar", {scene: 1, shape: "circle", corner: "bottom-left", size: "small"});
  assert.deepEqual(avatar, {shape: "circle", corner: "bottom-left", size: "small"});
  assert.match((await call("set_avatar", {scene: 1, face: "nobody"})).problem, /face is one of: kenji, maria/);
  await call("delete_scene", {scene: 2});
  assert.match((await call("delete_scene", {scene: 1})).problem, /last scene stays/);
});

test("a tool changes the tool of a scene and keeps its words; create and open show the project on the page", async () => {
  const {page, call} = buildPage();
  await call("set_animation", {scene: 1, animation: 1, words: "Hello."});
  const changed = await call("change_tool", {scene: 1, tool: "pie"});
  assert.equal(page.project.scenes[0].template, "pie");
  // Defect: changing a spoken scene to a tool whose example has more animations added silent ones and said nothing; the
  // project check later found them. Fix: the answer names every animation with no words.
  const silentList = page.project.scenes[0].animations.map((animation, at) => (animation.words ? 0 : at + 1)).filter(Boolean);
  assert.equal(Boolean(changed.note), silentList.length > 0, JSON.stringify(changed));
  if (silentList.length > 0) {
    assert.match(changed.note, new RegExp(`Animations? ${silentList.join(", ")} ha(s|ve) no words`));
  }
  assert.equal(page.project.scenes[0].animations[0].words, "Hello.");
  assert.ok(page.callList.includes("change:Tool changed"));
  assert.equal((await call("create_project", {name: " The heart ", kind: "long"})).folder, "new-one");
  assert.equal((await call("open_project", {folder: "heart"})).folder, "heart");
  await call("close_project");
  assert.deepEqual(page.callList.filter((line) => /^(create|open|close)/.test(line)), ["create:The heart:long", "open:new-one:", "open:heart:", "close"]);
});

test("add_recording keeps a fetched film in the project and gives its source for a scene defect", async () => {
  // Defect: an agent driving the page could add its own screen recordings only through the file chooser, which no page
  // tool reaches. Fix: add_recording fetches the film from an address and keeps it as the upload button does.
  const {page, call} = buildPage();
  const answer = await call("add_recording", {url: "http://127.0.0.1:9/walk.mp4", name: "walk.mp4", scene: 2});
  assert.deepEqual(answer, {source: "resource:recording-abc.mp4", scene: 2});
  assert.ok(page.callList.includes("keepRecording:heart:walk.mp4:aGk="), JSON.stringify(page.callList));
  assert.ok(page.project.pictures.some((picture) => picture.file === "recording-abc.mp4"));
  assert.ok(page.project.scenes[1].pictures.includes("recording-abc.mp4"));
  assert.match((await call("add_recording", {url: "http://127.0.0.1:9/none.mp4", name: "none.mp4"})).problem, /answered 404/);
  assert.match((await call("add_recording", {url: "http://127.0.0.1:9/walk.mp4", name: "walk.png"})).problem, /ends in \.mp4/);
});

test("create_project with presenter false opens a project whose every scene has no face defect", async () => {
  // Defect: an agent making a video with no presenter could not say so when it made the project, as the start screen's
  // Presenter choice can; every scene opened with a face it then had to take off one by one. Fix: `presenter: false`
  // saves the new project with no face in any scene before it opens.
  const {page, call, byName} = buildPage();
  assert.equal(byName.create_project.inputSchema.properties.presenter.type, "boolean");
  await call("create_project", {name: "Games", kind: "long", presenter: false});
  assert.ok(page.savedProject.scenes.every((scene) => scene.avatar && scene.avatar.shape === "none"), JSON.stringify(page.savedProject.scenes));
  assert.deepEqual(page.callList.filter((line) => /^(create|save|open)/.test(line)), ["create:Games:long", "save:new-one", "open:new-one:"]);
  page.callList.length = 0;
  await call("create_project", {name: "With face", kind: "long"});
  assert.deepEqual(page.callList.filter((line) => /^(create|save|open)/.test(line)), ["create:With face:long", "open:new-one:"]);
});

test("make_short_from_project saves the project, asks for the chosen scenes in order, opens the new Short and answers with its summary", async () => {
  const {page, call, byName} = buildPage();
  assert.deepEqual(byName.make_short_from_project.inputSchema.required, ["scenes"]);

  const summary = await call("make_short_from_project", {scenes: [2, 1]});
  assert.equal(summary.folder, "heart-short");
  assert.equal(summary.name, "Heart (Short)");
  assert.equal(summary.kind, "short");
  assert.deepEqual(summary.frame, [1080, 1920]);
  assert.deepEqual(summary.scenes.map((scene) => scene.scene), [1, 2]);
  assert.deepEqual(summary.scenes.map((scene) => scene.id), [page.project.scenes[1].id, page.project.scenes[0].id]);
  assert.ok(summary.estimatedSeconds > 0);
  assert.deepEqual(page.callList.filter((line) => /^(saveNow|makeShort|open)/.test(line)), ["saveNow", "makeShort:heart:2,1:", "open:heart-short:"]);

  assert.equal((await call("make_short_from_project", {scenes: [1], name: " Heart in 20 seconds "})).name, "Heart in 20 seconds");
  assert.ok(page.callList.includes("makeShort:heart:1:Heart in 20 seconds"));
  assert.equal(page.project.folder, "heart", "the open project is not replaced by the tool");
});

test("make_short_from_project says why when no project is open or the page is not logged in", async () => {
  assert.match((await buildPage({isOpen: false}).call("make_short_from_project", {scenes: [1]})).problem, /No project is open/);
  assert.match((await buildPage({isLoggedIn: false}).call("make_short_from_project", {scenes: [1]})).problem, /Nobody is logged in/);
});

test("list_samples gives each sample's folder, title, kind, scene count and its YouTube link only when it has one", async () => {
  const {call, byName} = buildPage({isOpen: false});
  assert.equal(byName.list_samples.annotations.readOnlyHint, true);

  const samples = await call("list_samples");

  assert.deepEqual(samples, [{folder: "qwen-speed", title: "Qwen speed", kind: "long", scenes: 17},
                             {folder: "qwen-speed-short", title: "Qwen speed (Short)", kind: "short", scenes: 6, youtube: "https://youtu.be/abc"}]);
  assert.match((await buildPage({isLoggedIn: false}).call("list_samples")).problem, /Nobody is logged in/);
});

test("start_from_sample asks for the named sample, opens the person's new project and answers with its summary", async () => {
  const {page, call, byName} = buildPage({isOpen: false});
  assert.deepEqual(byName.start_from_sample.inputSchema.required, ["sample"]);

  const summary = await call("start_from_sample", {sample: "qwen-speed"});

  assert.equal(summary.folder, "qwen-speed-2");
  assert.equal(summary.owner, "ahmed");
  assert.deepEqual(page.callList.filter((line) => /^(startFromSample|open)/.test(line)), ["startFromSample:qwen-speed", "open:qwen-speed-2:"]);
  assert.match((await buildPage({isLoggedIn: false}).call("start_from_sample", {sample: "qwen-speed"})).problem, /Nobody is logged in/);
});

test("list_video_templates names each template, and start_from_video_template opens the person's new project made from it", async () => {
  const {page, call, byName} = buildPage({isOpen: false});
  assert.equal(byName.list_video_templates.annotations.readOnlyHint, true);
  assert.deepEqual(byName.start_from_video_template.inputSchema.required, ["template"]);

  const templates = await call("list_video_templates");
  const summary = await call("start_from_video_template", {template: templates[0].template});
  const typeSummary = await call("start_from_video_template", {template: templates[1].template, videoType: templates[1].videoType});

  assert.deepEqual(templates, [{template: "who-is-actor", videoType: "", title: "Who is actor", kind: "short", scenes: 8},
                               {template: "who-is-place", videoType: "vacation", title: "Who is place, vacation", kind: "short", scenes: 6}]);
  assert.equal(summary.folder, "who-is-actor");
  assert.equal(typeSummary.folder, "who-is-place-vacation");
  assert.equal(byName.start_from_video_template.inputSchema.properties.videoType.type, "string");
  assert.deepEqual(page.callList.filter((line) => /^(startFromVideoTemplate|open)/.test(line)),
                   ["startFromVideoTemplate:who-is-actor:", "open:who-is-actor:", "startFromVideoTemplate:who-is-place:vacation", "open:who-is-place-vacation:"]);
  for (const [tool, input] of [["list_video_templates", {}], ["start_from_video_template", {template: "who-is-actor"}]]) {
    assert.match((await buildPage({isLoggedIn: false}).call(tool, input)).problem, /Nobody is logged in/);
  }
});

test("save_as_sample saves the open project, keeps it as a sample and leaves the page's project as it is", async () => {
  const {page, call} = buildPage();

  const kept = await call("save_as_sample");

  assert.deepEqual(kept, {sample: "heart", title: "Heart", kind: "short", scenes: 2});
  assert.deepEqual(page.callList.filter((line) => /^(saveNow|keepAsSample|open)/.test(line)), ["saveNow", "keepAsSample:heart"]);
  assert.equal(page.project.folder, "heart");
  assert.match((await buildPage({isOpen: false}).call("save_as_sample")).problem, /No project is open/);
  assert.match((await buildPage({isLoggedIn: false}).call("save_as_sample")).problem, /Nobody is logged in/);
});

test("the checks list what d2v refuses and what still looks unfinished", async () => {
  const {call} = buildPage();
  assert.equal((await call("check_scene", {scene: 1})).findings[0].code, "TEXT_TOO_LONG");
  const unfinished = await call("check_project");
  assert.ok(unfinished.some((line) => line.scene === 2 && /tool's example/.test(line.problem)));
  assert.ok(unfinished.some((line) => line.scene === 1 && /no words/.test(line.problem)));
});

test("the videos are started after the project is saved, their progress is read, and a finished one is shown on the stage", async () => {
  const {page, call} = buildPage();
  await call("start_fast_preview", {scene: 2});
  await call("start_full_video");
  assert.deepEqual(page.callList.filter((line) => /^(saveNow|start)/.test(line)), ["saveNow", "startPreview:heart:scene-2", "saveNow", "startFull"]);
  assert.match((await call("watch_video", {which: "preview"})).problem, /not done \(status idle\)/);
  page.jobs.preview = {status: "done", message: "ready"};
  assert.equal((await call("get_fast_preview_status")).address, "api/projects/heart/preview-video/file?v=7");
  await call("watch_video", {which: "preview"});
  assert.equal(page.watched, "api/projects/heart/preview-video/file?v=7");
  page.jobs.full = {status: "failed", message: "No machine answered"};
  assert.equal((await call("get_full_video_status")).message, "No machine answered");
  assert.equal((await call("stop_full_video")).message, "Stopping");
  const exported = await call("export_project");
  assert.equal(exported.sceneCount, 2);
  assert.equal(exported.zipAddress, "api/projects/heart/export/download");
});

test("check_scene reports a scene that d2v's compile checks refuse, never an empty list defect", async () => {
  // Defect: a cycle whose stage names were longer than 14 characters got an empty list from check_scene ("accepted") and then
  // failed the fast preview with "cannot be drawn yet". The fix asks the compile checks first, as the live view does.
  const {page, call} = buildPage();
  page.refusedScenes.push("scene-1");
  const answer = await call("check_scene", {scene: 1});
  assert.deepEqual(answer.findings, [{code: "SCHEMA", detail: "stages.1.name: too long"}]);
});

test("an agent chooses Pocket TTS's Jean or the voice that copies a recording as the narrator, and is never offered Alba or Marius", async () => {
  const {page, call} = buildPage();
  const voices = (await call("get_options")).voices;
  const pocket = voices.filter((choice) => choice.value.startsWith("pocket-"));
  assert.deepEqual(pocket, [{value: "pocket-jean", label: "Jean (Pocket TTS)"},
                            {value: "pocket-copy", label: "Your voice (female-me)"}]);
  assert.equal(voices.some((choice) => /alba|marius/i.test(choice.value + choice.label)), false, "a rejected voice is offered");
  const saved = await call("set_project_settings", {voice: "pocket-jean"});
  assert.equal(saved.voice, "pocket-jean");
  assert.equal(page.project.voice, "pocket-jean");
  assert.equal((await call("get_project")).voice, "pocket-jean");
  assert.match((await call("set_project_settings", {voice: "pocket-alba"})).problem, /voice is one of: .*pocket-jean/);
  assert.equal((await call("set_project_settings", {voice: ""})).voice, "");
});

test("the speed of a Pocket TTS voice lives inside the project's voice, and the owner's voice starts a bit faster", async () => {
  const {page, call} = buildPage();
  const choices = (await call("get_options")).voiceSpeeds;
  assert.deepEqual(choices.map((choice) => choice.value), [1, 1.15, 1.25]);
  assert.match((await call("set_project_settings", {voice_speed: 1.3})).problem, /choose one with `voice` first/);
  // Jean starts at the voice's own pace: no "@" and a reported speed of 1
  const jean = await call("set_project_settings", {voice: "pocket-jean"});
  assert.deepEqual([page.project.voice, jean.voiceSpeed], ["pocket-jean", 1]);
  // the owner's voice starts at 1.25 with no "@"; any other speed is written into the voice
  page.project = {...page.project, voiceEffect: "neon-radio"};
  const own = await call("set_project_settings", {voice: "pocket-copy"});
  assert.equal(page.project.voiceEffect, "broadcast",
               "choosing the owner's voice sets the broadcast polish he chose, in place of a character effect he rejected");
  assert.deepEqual([page.project.voice, own.voiceSpeed], ["pocket-copy", 1.25]);
  assert.equal((await call("set_project_settings", {voice_speed: 1.3})).voice, "pocket-copy@1.3");
  assert.equal((await call("set_project_settings", {voice_speed: 1})).voice, "pocket-copy@1");
  assert.equal((await call("set_project_settings", {voice_speed: 1.25})).voice, "pocket-copy");
});

test("an agent reading the project or changing its settings sees the voice's effect defect", async () => {
  // Defect: get_project and set_project_settings left out the voice effect, so an agent could not see that the owner's
  // voice had the Broadcast polish. Fix: both answers name it ("" when the voice has none)
  const {call} = buildPage();
  const own = await call("set_project_settings", {voice: "pocket-copy"});
  assert.equal(own.voiceEffect, "broadcast");
  assert.equal((await call("get_project")).voiceEffect, "broadcast");
});

test("an agent can set the voice's effect, as the page's menu does defect", async () => {
  // Defect: the page's "Sound of the voice" menu had no agent tool, so a narrator with the megaphone effect could not
  // be set through the agent tools. Fix: set_project_settings takes `voice_effect`, an effect id or "" for none
  const {page, call} = buildPage();
  const set = await call("set_project_settings", {voice: "bf_isabella", voice_effect: "megaphone"});
  assert.deepEqual([page.project.voice, page.project.voiceEffect, set.voiceEffect], ["bf_isabella", "megaphone", "megaphone"]);
  assert.match((await call("set_project_settings", {voice_effect: "robot"})).problem, /megaphone/);
  await call("set_project_settings", {voice_effect: ""});
  assert.equal(page.project.voiceEffect, "");
});

test("an agent chooses the project's sound effects and one scene's own look, and gives a scene back the project's look", async () => {
  const {page, call} = buildPage();
  assert.deepEqual((await call("get_options")).soundEffects.map((soundSet) => soundSet.id), ["standard", "arcade"]);
  await call("set_project_settings", {sound_effects: "arcade"});
  assert.equal(page.project.soundSet, "arcade");
  assert.match((await call("set_project_settings", {sound_effects: "loud"})).problem, /standard, arcade/);
  await call("set_scene_look", {scene: 1, look: "sketch"});
  assert.equal(page.project.scenes[0].style, "sketch");
  await call("set_scene_look", {scene: 1, look: ""});
  assert.equal(page.project.scenes[0].style, undefined);
  assert.match((await call("set_scene_look", {scene: 1, look: "neon"})).problem, /clean, sketch/);
});

test("an agent chooses the project's background music from the tracks get_options lists, or none, never a missing choice defect", async () => {
  // Defect: the page's Music menu under the voice had no agent tool, so an agent could not give a video background music.
  // Fix: get_options lists the music tracks, and set_project_settings takes `music`, a track id or "" for none.
  const {page, call} = buildPage();
  const trackList = (await call("get_options")).music;
  assert.deepEqual(trackList, CATALOGUE.music);
  const set = await call("set_project_settings", {music: "calm-piano"});
  assert.deepEqual([page.project.music, set.music], ["calm-piano", "calm-piano"]);
  assert.match((await call("set_project_settings", {music: "polka"})).problem, /calm-piano, bright-pop/);
  assert.equal(page.project.music, "calm-piano");
  const cleared = await call("set_project_settings", {music: ""});
  assert.deepEqual([page.project.music, cleared.music], ["", ""]);
  const untouched = await call("set_project_settings", {name: "Heart 2"});
  assert.equal(untouched.music, "");
});

test("an agent chooses the project's voice personality from the ones get_options lists, or Custom, and never one that is not there", async () => {
  const {page, call} = buildPage();
  const options = (await call("get_options")).personalities;
  assert.deepEqual(options.map((choice) => choice.id), ["iri", "sunny", "custom"], "each personality, then Custom last");
  assert.match(options[2].summary, /mood tags/, "Custom says the words carry the tags");
  assert.equal((await call("get_project")).personality, "custom", "a project that never chose is Custom: its tags speak");
  const set = await call("set_project_settings", {personality: "sunny"});
  assert.deepEqual([page.project.personality, set.personality], ["sunny", "sunny"]);
  assert.equal((await call("get_project")).personality, "sunny");
  assert.match((await call("set_project_settings", {personality: "grumpy"})).problem, /iri, sunny, custom/);
  assert.equal(page.project.personality, "sunny", "a refused choice changes nothing");
  const custom = await call("set_project_settings", {personality: "custom"});
  assert.deepEqual([page.project.personality, custom.personality], ["custom", "custom"]);
  const untouched = await call("set_project_settings", {name: "Heart 2"});
  assert.equal(untouched.personality, "custom");
});

test("a mood an agent gives an animation is set by hand and stays whatever the personality, and an empty mood hands it back", async () => {
  const {page, call} = buildPage();
  await call("set_project_settings", {personality: "iri"});
  const given = await call("set_animation", {scene: 2, animation: 1, mood: "serious"});
  assert.equal(given.moodByHand, true, "the answer says the mood is the agent's");
  assert.equal(page.project.scenes[1].animations[0].moodByHand, true);
  const handedBack = await call("set_animation", {scene: 2, animation: 1, mood: ""});
  assert.ok(!("moodByHand" in handedBack), "the personality gives this animation's mood again");
  assert.equal(page.project.scenes[1].animations[0].moodByHand, undefined);
  const added = await call("add_animation", {scene: 2, words: "A third one.", mood: "happy"});
  assert.equal(added.moodByHand, true);
  const plain = await call("add_animation", {scene: 2, words: "A fourth one."});
  assert.ok(!("moodByHand" in plain), "no mood given: the personality chooses");
});

test("an agent that writes a mood tag in the words has it counted as no word in the estimated length", async () => {
  const {call} = buildPage();
  await call("set_animation", {scene: 1, animation: 1, words: "[excited]Twelve of twelve! [calm]Here is how."});
  const withTags = (await call("get_project")).estimatedSeconds;
  await call("set_animation", {scene: 1, animation: 1, words: "Twelve of twelve! Here is how."});
  assert.equal(withTags, (await call("get_project")).estimatedSeconds);
});

test("an agent turns the old screen filter on for the project, keeps one scene plain, and turns it off again", async () => {
  const {page, call} = buildPage();
  await call("set_screen_filter", {filter: "old_screen"});
  assert.equal(page.project.screenFilter, "old_screen");
  await call("set_screen_filter", {scene: 1, filter: "off"});
  assert.equal(page.project.scenes[0].screenFilter, "off");
  await call("set_screen_filter", {scene: 1, filter: ""});
  assert.equal(page.project.scenes[0].screenFilter, undefined);
  await call("set_screen_filter", {scene: 1, filter: "old_screen"});
  assert.equal(page.project.scenes[0].screenFilter, "old_screen");
  await call("set_screen_filter", {filter: ""});
  assert.equal(page.project.screenFilter, undefined);
  assert.match((await call("set_screen_filter", {filter: "sepia"})).problem, /filter is one of/);
});

test("check_project lists every scene that d2v's compile checks refuse, never an empty list defect", async () => {
  // Defect: check_project answered [] for a project whose chapter title was over its 32-character limit, and the fast preview
  // then failed at that scene. The fix asks the compile checks for every scene, as check_scene does for one.
  const {page, call} = buildPage();
  page.refusedScenes.push("scene-1");
  const problemList = await call("check_project");
  assert.ok(problemList.some((line) => line.scene === 1 && line.problem === "SCHEMA: stages.1.name: too long"));
  assert.ok(!problemList.some((line) => line.scene === 2 && /SCHEMA/.test(line.problem)));
});

test("a tool called with a wrong argument name says which names it takes, never that the project is gone defect", async () => {
  // Defect: open_project called with {name} instead of {folder} reached the page with no folder and answered "This project
  // does not exist any more", so the agent went looking for a lost project. Now the call is refused with the names it takes.
  const {call} = buildPage();
  const answer = await call("open_project", {name: "heart"});
  assert.match(answer.problem, /open_project needs folder and does not take name: it takes folder\./);
  assert.match((await call("close_project", {folder: "x"})).problem, /does not take folder: it takes nothing/);
});

test("an agent sees the announcer styles in get_options, and a scene's style in get_scene", async () => {
  const {call} = buildPage();
  const options = (await call("get_options")).announcerStyles;
  assert.deepEqual(options.map((style) => style.id), ["arena-model-showdown"]);
  assert.deepEqual(options[0].kinds.map((kind) => kind.id), ["hush", "rising", "name"]);
  assert.equal(options[0].kinds[2].useFor, "A name shouted.");
  assert.equal((await call("get_scene", {scene: 1})).announcer, undefined, "a scene with no announcer shows none");
});

test("set_announcer gives a scene a style, each line a kind, and the lines a name to shout; Undo takes it back", async () => {
  const {page, call} = buildPage();
  await call("set_animation", {scene: 1, animation: 1, words: "Tonight, two models enter the ring."});
  await call("set_animation", {scene: 1, animation: 2, words: "In this corner, Claude Haiku!"});
  assert.equal(page.project.scenes[0].animations.length, 3, "the scene has three animations to start with");
  const set = await call("set_announcer", {scene: 1, style: "arena-model-showdown",
                                           lines: [{animation: 2, kind: "name", name: "Claude Haiku", spelling: "Cloud Haiku"}]});
  assert.equal(page.project.scenes[0].announcer, "arena-model-showdown", JSON.stringify(set));
  assert.deepEqual(page.project.scenes[0].animations.map((animation) => animation.announcerKind), ["hush", "name", "name"],
                   "the first animation got the style's first kind by its place, the second the kind the agent gave, the third the kind of its place");
  assert.deepEqual([page.project.scenes[0].animations[1].announcerName, page.project.scenes[0].animations[1].announcerSpelling],
                   ["Claude Haiku", "Cloud Haiku"]);
  assert.equal(set.announcer, "arena-model-showdown");
  assert.deepEqual(set.lines.map((line) => line.kind), ["hush", "name", "name"]);
  assert.equal((await call("get_scene", {scene: 1})).announcer, "arena-model-showdown");
  assert.equal((await call("get_scene", {scene: 1})).animations[1].announcerName, "Claude Haiku");
  await call("undo");
  assert.ok(!("announcer" in page.project.scenes[0]), "one Undo takes the whole announcer change back");
  assert.ok(!("announcerKind" in page.project.scenes[0].animations[0]));
});

test("set_announcer with an empty style takes the announcer and every line's kind and name away, and keeps the words", async () => {
  const {page, call} = buildPage();
  await call("set_animation", {scene: 1, animation: 1, words: "Tonight, two models enter the ring."});
  await call("set_announcer", {scene: 1, style: "arena-model-showdown"});
  const cleared = await call("set_announcer", {scene: 1, style: ""});
  assert.equal(cleared.announcer, "");
  assert.ok(!("announcer" in page.project.scenes[0]));
  assert.ok(!("announcerKind" in page.project.scenes[0].animations[0]));
  assert.ok(page.project.scenes[0].animations[0].words.length > 0, "the words stay");
});

test("set_announcer refuses a style, a kind, a line or a name the studio or the words do not have, and changes nothing", async () => {
  const {page, call} = buildPage();
  const before = page.project;
  assert.match((await call("set_announcer", {scene: 1, style: "no-such-style"})).problem, /no-such-style.*arena-model-showdown/);
  assert.match((await call("set_announcer", {scene: 1, style: "arena-model-showdown", lines: [{animation: 1, kind: "shout"}]})).problem,
               /"shout".*hush, rising, name/);
  assert.match((await call("set_announcer", {scene: 1, style: "arena-model-showdown", lines: [{animation: 5, kind: "name"}]})).problem,
               /Animation 5 does not exist/);
  assert.match((await call("set_announcer", {scene: 1, style: "arena-model-showdown", lines: [{animation: 1, kind: "name", name: "Qwen"}]})).problem,
               /"Qwen".*not in the words/);
  assert.match((await call("set_announcer", {scene: 9, style: ""})).problem, /Scene 9 does not exist/);
  assert.equal(page.project, before, "every refusal left the project as it was");
});

test("set_animation and add_animation give a silent animation its own length, and the answer shows it defect", async () => {
  // Defect: a silent animation always lasted 2 s and the tools took no length, so a scene could not hold a 4 s film with no voice.
  // Fix: both tools take `seconds` (0.5 to 15) for an animation with no words, sayAnimation shows it, and check_project no longer lists it.
  const {page, call} = buildPage();
  await call("set_animation", {scene: 2, animation: 1, words: "Here is the film."});
  const set = await call("set_animation", {scene: 2, animation: 2, words: "", seconds: 4});
  assert.equal(set.seconds, 4);
  assert.equal(page.project.scenes[1].animations[1].seconds, 4);
  const added = await call("add_animation", {scene: 2, seconds: 6.5});
  assert.deepEqual([added.animation, added.words, added.seconds], [3, "", 6.5]);
  assert.equal(page.project.scenes[1].animations[2].seconds, 6.5);
  assert.ok(!("seconds" in (await call("set_animation", {scene: 2, animation: 1, mood: "calm"}))), "an animation with no length of its own shows none");
  assert.match((await call("set_animation", {scene: 2, animation: 2, seconds: 0.2})).problem, /seconds.*0\.5 to 15/);
  assert.match((await call("add_animation", {scene: 2, seconds: 30})).problem, /seconds.*0\.5 to 15/);
  assert.match((await call("set_animation", {scene: 2, animation: 2, seconds: "long"})).problem, /seconds.*0\.5 to 15/);
  const lineList = (await call("check_project")).filter((line) => line.scene === 2 && /no words/.test(line.problem));
  assert.deepEqual(lineList, [], "a silent animation that has its own seconds was set on purpose");
  await call("add_animation", {scene: 2});
  const unsetList = (await call("check_project")).filter((line) => line.scene === 2 && /no words/.test(line.problem));
  assert.equal(unsetList.length, 1, "a silent animation with no seconds of its own is still listed");
});

test("set_animation and add_animation give an animation its own voice take, and the answer shows it defect", async () => {
  // Defect: every ZONOS3-Mini line was spoken in the program's one take, so a line that climbs in loudness could not be spoken again
  // from the page. Fix: both tools take `take` (a whole number from 1 to 999), the animation keeps it, sayAnimation shows it, and
  // null gives the usual take back.
  const {page, call} = buildPage();
  const set = await call("set_animation", {scene: 2, animation: 1, words: "Here comes Sock Panic!", take: 13});
  assert.equal(set.take, 13);
  assert.equal(page.project.scenes[1].animations[0].take, 13);
  const kept = await call("set_animation", {scene: 2, animation: 1, mood: "happy"});
  assert.equal(kept.take, 13, "a call that leaves the take out keeps it");
  const added = await call("add_animation", {scene: 2, words: "Another line.", take: 999});
  assert.deepEqual([added.animation, added.take], [3, 999]);
  assert.equal(page.project.scenes[1].animations[2].take, 999);
  const plain = await call("add_animation", {scene: 2, words: "A line with the usual take."});
  assert.ok(!("take" in plain), "an animation with no take of its own shows none");
  assert.ok(!("take" in page.project.scenes[1].animations[3]), "and keeps none");
  const given = await call("set_animation", {scene: 2, animation: 1, take: null});
  assert.ok(!("take" in given), "null gives the usual take back");
  assert.ok(!("take" in page.project.scenes[1].animations[0]), "and the animation holds none");
  for (const bad of [0, 1000, 5.5, "13", true, -2]) {
    assert.match((await call("set_animation", {scene: 2, animation: 2, take: bad})).problem, /take.*whole number from 1 to 999/, `a take of ${JSON.stringify(bad)} is refused`);
    assert.match((await call("add_animation", {scene: 2, take: bad})).problem, /take.*whole number from 1 to 999/);
  }
});
