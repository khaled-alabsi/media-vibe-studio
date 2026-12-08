// What the Picture part does with a kept picture beyond showing it: the scene it becomes as a drawing, and the places on it kept as
// marks of the scene's picture (`scene.picture = {file, marks: [{id, find, shape, label}]}`, the program's `picture.marks`).
import {addScene} from "./project_model.js";

export const MAX_PICTURE_MARKS = 4;      // the program's limit on the marks of one picture
const MAX_MARK_ID_CHARS = 24;            // the program's limit on a mark's id
const FALLBACK_MARK_ID = "mark";

// Give me the project with a new `svg_drawing` scene right after the scene at `afterIndex`, made from the kept picture `file`, and the
// new scene's place. The scene holds the picture and one action that builds the drawing part by part: the drawing names its own parts,
// so none of the tool's example parts are kept. The drawing is made when the video is built.
export function addDrawingScene(project, entry, afterIndex, file) {
  const added = addScene(project, entry, afterIndex);
  const scenes = added.project.scenes.map((scene, at) => (at === added.index
    ? {...scene, data: {src: `resource:${file}`}, animations: [{words: "", mood: "calm", events: [{action: "build"}]}]} : scene));
  return {project: {...added.project, scenes}, index: added.index};
}

// Give me the marks the scene keeps for its picture, none when it keeps no picture.
export function listPictureMarks(scene) {
  return scene.picture ? scene.picture.marks : [];
}

// Give me an id for a mark that names `words`: its letters and digits in lower case with dashes, at most 24 characters, numbered
// when `markList` holds the id already.
export function makeMarkId(markList, words) {
  const base = words.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, MAX_MARK_ID_CHARS - 3).replace(/-+$/, "") || FALLBACK_MARK_ID;
  const taken = new Set(markList.map((mark) => mark.id));
  let id = base;
  for (let number = 2; taken.has(id); number += 1) {
    id = `${base}-${number}`;
  }
  return id;
}

// Give me the scene with one more mark on the picture `file`. A mark of another picture is dropped, since a scene's marks name places
// of one picture; past four marks nothing is added.
export function addPictureMark(scene, file, mark) {
  const held = scene.picture && scene.picture.file === file ? scene.picture.marks : [];
  if (held.length >= MAX_PICTURE_MARKS) {
    return scene;
  }
  const kept = {id: makeMarkId(held, mark.find), find: mark.find.trim(), shape: mark.shape, label: (mark.label || "").trim().slice(0, 24)};
  return {...scene, picture: {file, marks: [...held, kept]}};
}

// Give me the scene without the mark `id`; a scene left with no marks holds no picture.
export function removePictureMark(scene, id) {
  const left = listPictureMarks(scene).filter((mark) => mark.id !== id);
  const {picture, ...rest} = scene;
  return left.length ? {...rest, picture: {file: picture.file, marks: left}} : rest;
}

// The line the stage says under the picture the pointing model answered for.
export function sayPointsOnStage(words, count) {
  return `${count} ${count === 1 ? "place" : "places"} found for "${words}".`;
}
