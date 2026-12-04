// The first scene a new project starts on, when the person chose its tool on the start screen. The server makes every new
// project with a title card as scene 1; these functions swap that scene for one drawn with the chosen tool, so the project
// opens on it. Like project_model.js, every function takes a project and gives back a new one, never changing what it was given.
import {removeExampleThings} from "./chalkboard_model.js";
import {takeFaceOffEveryScene} from "./experience_model.js";
import {buildSceneFromTemplate, copyExampleData, makeDefaultSceneTitle} from "./project_model.js";

export const CHALKBOARD_TOOL = "chalkboard";    // the tool most videos start with: it is offered first on the start screen

// Give me the avatar of the first scene: the project's own presenter circle, small, so it stands in its corner and does not cover the
// tool's picture (the title card opens with it large). A project whose opening scene has no circle keeps none.
function readFirstAvatar(openingScene) {
  const avatar = openingScene && openingScene.avatar;
  if (avatar && avatar.shape === "circle") {
    return {...avatar, size: "small"};
  }
  return {shape: "none", corner: "top-right", size: "small"};
}

// Give me the scene drawn with the tool `entry` for a new project: the tool's own example, but a chalkboard comes empty with one
// animation waiting for its first word (the example's words, arrows and sentences are the tool's sample, not the person's board).
export function buildFirstScene(project, entry) {
  const opening = project.scenes[0];
  const title = makeDefaultSceneTitle(entry, []);
  const scene = {...buildSceneFromTemplate(entry, opening.id, title, project.resolution), titleIsDefault: true,
                 avatar: readFirstAvatar(opening)};
  if (entry.name !== CHALKBOARD_TOOL) {
    return scene;
  }
  const emptied = removeExampleThings(scene, copyExampleData(entry, project.resolution));
  return {...emptied, animations: [{words: "", mood: "calm", events: []}]};
}

// Give me the project with its first scene drawn with the tool `entry`; the other scenes stay as they are.
export function startWithTool(project, entry) {
  return {...project, scenes: [buildFirstScene(project, entry), ...project.scenes.slice(1)]};
}

// Give me a new project as the start screen opens it: its first scene drawn with the tool `entry` (null keeps the title card),
// and no face on any scene when `hasPresenter` is false; a scene added later copies the one before it, so it has none either.
export function startProject(project, entry, hasPresenter) {
  const started = entry ? startWithTool(project, entry) : project;
  return hasPresenter ? started : takeFaceOffEveryScene(started);
}
