// The studio server's API, one function per call; an answer that is not OK throws its message for the page to show.
import {upgradeRetiredNames} from "./retired_names.js";
import {DEFAULT_DRAFT_VOICE} from "./voice_choices.js";

async function callApi(method, path, body) {
  const response = await fetch(`api/${path}`, {   // relative: under a base path the call goes below it too
    method,
    headers: body === undefined ? {} : {"Content-Type": "application/json"},
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const answer = await response.json();
  if (!response.ok) {
    const error = new Error(answer.error || `${method} /api/${path} answered ${response.status}`);
    error.status = response.status;   // 401: nobody is logged in, so the page shows its login screen
    throw error;
  }
  return answer;
}

export const NOT_LOGGED_IN = 401;
export const logIn = (user, password) => callApi("POST", "login", {user, password});
export const logOut = () => callApi("POST", "logout", {});
export const whoAmI = () => callApi("GET", "me");
export const shareProject = (folder, sharedWith) => callApi("PUT", `projects/${encodeURIComponent(folder)}/sharing`, {sharedWith});

export const loadCatalogue = () => callApi("GET", "templates");
export const loadPlaceNames = () => callApi("GET", "place-names");      // the places a globe or a map finds by name, half a megabyte: asked for only by such a tool
// the ready-made scenes, the hottest first; using one copies its recordings into the project and gives the scene
export const listSceneTemplates = () => callApi("GET", "scene-templates");
export const saveSceneTemplate = (folder, scene, name, hint, style, accent, pictures, music = "") =>
  callApi("POST", "scene-templates/save", {folder, scene, name, hint, style, accent, pictures, music});
export const useSceneTemplate =(folder, template, sceneId) => callApi("POST", "scene-templates/use", {folder, template, sceneId});
export const listProjects = () => callApi("GET", "projects");
export const createProject = (name, kind) => callApi("POST", "projects", {name, kind});
// A new Short (tall) made from a project, keeping the scenes with these numbers (counted from 1) in this order; `name` is optional
export const makeShort = (folder, scenes, name = "") => callApi("POST", `projects/${encodeURIComponent(folder)}/short`, {scenes, ...(name ? {name} : {})});
// The samples: finished videos every user can start a project from. Keeping a project as a sample replaces its earlier sample;
// starting from one makes the user's own project and leaves the sample as it was.
export const keepAsSample = (folder) => callApi("POST", `projects/${encodeURIComponent(folder)}/sample`, {});
export const listSamples = () => callApi("GET", "samples");
export const startFromSample = (folder) => callApi("POST", `samples/${encodeURIComponent(folder)}/start`, {});
export const sampleThumbnailAddress = (folder) => `api/samples/${encodeURIComponent(folder)}/thumbnail.jpg`;
// The templates the video styles bring: a project with every scene of the style and grey cards where the pictures go.
export const listVideoTemplates = () => callApi("GET", "video-templates");
// `typeName` names one of the style's types whose own template it is, "" for the style's own template
export const startFromVideoTemplate = (styleName, typeName = "") => callApi("POST", `video-templates/${encodeURIComponent(styleName)}/start`, {videoType: typeName});
export const loadProject = async (folder) => upgradeRetiredNames(await callApi("GET", `projects/${encodeURIComponent(folder)}`));   // a project saved with an old name still opens
export const saveProject = (project) => callApi("PUT", `projects/${encodeURIComponent(project.folder)}`, project);
// `folder` is the scene's project, so a picture the project keeps (made or uploaded) is drawn in the scene
export const buildPreview = (scene, resolution, style, colours, folder) => callApi("POST", "preview", {scene, resolution, style, colours, folder});
// The small pictures of scenes: each item is {scene, resolution, style, colours}; the answer has one {key} or {error} each
export const makeThumbnails = (items) => callApi("POST", "thumbnails", {items});
// What d2v refuses only once it draws the scene: the page errors of the template and the layout check; `folder` is the scene's
// project, so a picture the project keeps (made or uploaded) is drawn, as in the live view
export const checkScene = (scene, resolution, style, folder) => callApi("POST", "check", {scene, resolution, style, folder});

// What the details panel makes: the words by a language model, the voice by Kokoro, a picture and a face by a picture model.
export const makeWords = (folder, scene, language) => callApi("POST", "make/words", {folder, scene, language});
// The scenes the language model drafts for a video about `topic` and `context`: {scenes: [{tool, title, words: [one sentence per animation],
// content?, actions?}]}. `sceneCount` is how many (0 for the whole video); `sceneTitles` and `afterIndex` tell where the new scenes go.
export const makePlan = (folder, topic, language, {context = "", sceneCount = 0, sceneTitles = [], afterIndex = 0, style = "", videoType = ""} = {}) =>
  callApi("POST", "make/plan", {folder, topic, language, context, sceneCount, sceneTitles, afterIndex, style, videoType});
// The words spoken in a recording the microphone button made (`audio` is the recording's Blob): {text}
export async function transcribeAudio(audio, language) {
  const response = await fetch(`api/transcribe/${encodeURIComponent(language)}`, {method: "POST", headers: {"Content-Type": audio.type || "application/octet-stream"}, body: audio});
  const answer = await response.json();
  if (!response.ok) {
    throw new Error(answer.error || `POST /api/transcribe answered ${response.status}`);
  }
  return answer;
}
export const makeVoice = (folder, text, face, language) => callApi("POST", "make/voice", {folder, text, face, language});
// the sounds saved to copy a voice from (kept by the voice server, listed again next time), and one more saved
export const listSavedVoices = () => callApi("GET", "voices");
export const saveVoiceSound = (name, fileName, data) => callApi("POST", "voices", {name, fileName, data});
// VelvetVoice makes a voice from a sentence describing it (about 2 minutes) and speaks a sample of it once into the project's media:
// {id, sample: {url, seconds} or null, sampleProblem}
export const describeVoice = (folder, name, description) => callApi("POST", "voices/describe", {folder, name, description});
export const makePicture =(folder, prompt) => callApi("POST", "make/picture", {folder, prompt});
export const makeFace = (folder, prompt) => callApi("POST", "make/face", {folder, prompt});
// a picture of the owner's own (a screenshot): `data` is the file's bytes in base64, `name` the file's name on their computer
export const keepOwnPicture = (folder, name, data) => callApi("POST", "make/own-picture", {folder, name, data});
// photos found on Wikimedia Commons for the words typed, and one of them kept in the project with its credit
export const checkFacts = (folder, sources) => callApi("POST", "make/fact-check", {folder, sources});
// the project's words read as a viewer hears them: {links, issues, thrownFacts, viewer}
export const checkStory = (folder) => callApi("POST", "make/story-check", {folder});
// one scene's pictures in the newest full video, each judged against its sentence: {video, scene, pictureCount, issues}
export const checkPictures = (folder, scene) => callApi("POST", "make/picture-check", {folder, scene});
export const readCredits = (folder) => callApi("GET", `projects/${encodeURIComponent(folder)}/credits`);
export const uploadToYouTube = (folder, request) => callApi("POST", `projects/${encodeURIComponent(folder)}/youtube`, request);
export const readYouTubeUpload = (folder) => callApi("GET", `projects/${encodeURIComponent(folder)}/youtube`);
export const findPhotos = (folder, query) => callApi("POST", "make/photo-search", {folder, query});
export const keepPhoto = (folder, photo) => callApi("POST", "make/photo", {folder, photo});
export const keepOwnRecording = (folder, name, data) => callApi("POST", "make/own-recording", {folder, name, data});
// a kept picture's subject on a clear background, kept as a new picture ({file, prompt, url}), and the places the words name on it
// ({words, points: [{number, x, y}]}, x and y as shares of the picture)
export const cutOutPicture = (folder, file, title) => callApi("POST", "make/cut-out", {folder, file, title});
// the faces of a kept picture, the largest first: {faces: [{x, y, w, h}]} in shares of the picture
export const findPictureFaces = (folder, file) => callApi("POST", "make/faces", {folder, file});
export const findPicturePoints = (folder, file, words) => callApi("POST", "make/points", {folder, file, words});

// The ways to make the video: the export for the agent (A) and the fast preview (B).
export const exportProject = (folder) => callApi("POST", `projects/${encodeURIComponent(folder)}/export`, {});
// `sceneId` makes the preview of that scene alone; without it the preview is the whole video. `draftVoice` is the engine that speaks
// the draft: "kokoro" or "velvet".
export const startPreview = (folder, sceneId = "", draftVoice = DEFAULT_DRAFT_VOICE) =>
  callApi("POST", `projects/${encodeURIComponent(folder)}/preview-video`, {...(sceneId ? {sceneId} : {}), draftVoice});
export const readPreviewJob = (folder) => callApi("GET", `projects/${encodeURIComponent(folder)}/preview-video`);

// The pre-video: every line spoken in the project's voice over its picture, one MP4, before anything is drawn.
export const startPreVideo = (folder) => callApi("POST", `projects/${encodeURIComponent(folder)}/pre-video`, {});
export const readPreVideoJob = (folder) => callApi("GET", `projects/${encodeURIComponent(folder)}/pre-video`);

// The music videos: a user's workspaces of files, the tools that make each file as jobs in the background, the scenes' spec, and the
// licence of each model. A file is named by its name in the music video, never by a path.
const encodeName = (name) => name.split("/").map(encodeURIComponent).join("/");
export const listMusicVideos = () => callApi("GET", "music-videos");
export const createMusicVideo = (name) => callApi("POST", "music-videos", {name});
export const readMusicVideo = (folder) => callApi("GET", `music-videos/${encodeURIComponent(folder)}`);
export const readMusicContract = () => callApi("GET", "music-videos/contract");
export const readMusicModels = () => callApi("GET", "music-videos/models");
// `request` is the tool's name as `action` and what it needs, such as {action: "beats", song: "night.mp3", drops: 5}
export const startMusicJob = (folder, request) => callApi("POST", `music-videos/${encodeURIComponent(folder)}/jobs`, request);
export const stopMusicJob = (folder, jobId) => callApi("POST", `music-videos/${encodeURIComponent(folder)}/jobs/${encodeURIComponent(jobId)}/stop`, {});
export const readMusicSpec = (folder, name) => callApi("GET", `music-videos/${encodeURIComponent(folder)}/spec/${encodeName(name)}`);
export const saveMusicSpec = (folder, name, spec) => callApi("PUT", `music-videos/${encodeURIComponent(folder)}/spec/${encodeName(name)}`, {spec});
export const checkMusicSpec = (folder, spec) => callApi("POST", `music-videos/${encodeURIComponent(folder)}/spec-check`, {spec});
// a file of the music video that holds JSON (the beats): its content
export async function readMusicJson(folder, name) {
  const response = await fetch(`api/music-videos/${encodeURIComponent(folder)}/files/${encodeName(name)}`);
  if (!response.ok) {
    throw new Error((await response.json()).error || `GET ${name} answered ${response.status}`);
  }
  return response.json();
}
// bring a file in: the file is the request's body, `kind` is what it is (song, picture, voice, singing-clip, listening-clip, shot)
export async function uploadMusicFile(folder, kind, file) {
  const response = await fetch(`api/music-videos/${encodeURIComponent(folder)}/upload/${encodeURIComponent(kind)}/${encodeURIComponent(file.name)}`,
                               {method: "POST", body: file});
  const answer = await response.json();
  if (!response.ok) {
    throw new Error(answer.error || `Uploading ${file.name} answered ${response.status}`);
  }
  return answer;
}

// The full video (C): the whole video with the presenter's face talking, made on the server.
export const startFullVideo = (folder) => callApi("POST", `projects/${encodeURIComponent(folder)}/full-video`, {});
export const readFullVideoJob = (folder) => callApi("GET", `projects/${encodeURIComponent(folder)}/full-video`);
export const stopFullVideo = (folder) => callApi("POST", `projects/${encodeURIComponent(folder)}/full-video/stop`, {});
