// What a photo box or a recording box of the form holds and offers. A value names where the file comes from by its start: `resource:<file>`
// is a file of the project, `sample:<file>` the tool's example, and other starts (`photo:`, `object:`) are followed by words.
import {isRecordingFile} from "./own_files.js";

export const PROJECT_PREFIX = "resource:";
export const SAMPLE_PREFIX = "sample:";
const SAMPLE_FOLDER = "media-vibe-studio/assets/samples";      // the server hands the program's sample files out here

// Say whether the box takes a recording (`media: "recording"`); `takes_pictures` beside it says that a photo does too.
export function isRecordingBox(schema) {
  return schema.media === "recording";
}

// Give me the project's files ({file, prompt}) such a box can hold.
export function listBoxFiles(schema, pictureList) {
  return pictureList.filter((picture) => (isRecordingBox(schema) ? isRecordingFile(picture.file) || schema.takes_pictures === true : !isRecordingFile(picture.file)));
}

// Give me the file types the box's Upload takes, as the browser's file window reads them.
export function listBoxFileTypes(schema) {
  const pictureTypes = "image/png,image/jpeg";
  return isRecordingBox(schema) ? `video/mp4${schema.takes_pictures === true ? `,${pictureTypes}` : ""}` : pictureTypes;
}

// Give me the words for what the box takes: "picture", "recording", or "clip or photo".
export function sayBoxKind(schema) {
  return isRecordingBox(schema) ? (schema.takes_pictures === true ? "clip or photo" : "recording") : "picture";
}

// Give me the kinds whose value is words a person types (a photo to search for, a thing of the library), as the contract lists them.
export function listWordKinds(schema) {
  return (schema.prefix_choices || []).filter((kind) => kind.value !== PROJECT_PREFIX && kind.value !== SAMPLE_PREFIX);
}

// Say where a value comes from: "project" (its files, the example's file, or nothing chosen yet) or the start of its word kind; "typed" for a text
// with none of the starts (an address typed before).
export function readPictureKind(schema, value) {
  if (!value) {
    return (schema.prefix_choices || []).some((kind) => kind.value === PROJECT_PREFIX) ? "project" : (listWordKinds(schema)[0]?.value ?? "typed");
  }
  if (value.startsWith(PROJECT_PREFIX) || value.startsWith(SAMPLE_PREFIX)) {
    return "project";
  }
  return listWordKinds(schema).find((kind) => value.startsWith(kind.value))?.value ?? "typed";
}

// Give me the name a person knows a value by: the name the file had on their computer or the words that made it, the example's
// file, or the typed words; "" when nothing is chosen.
export function sayPictureName(schema, value, pictureList) {
  if (!value) {
    return "";
  }
  if (value.startsWith(SAMPLE_PREFIX)) {
    return `The example's ${isRecordingFile(value) ? "recording" : "picture"}`;
  }
  if (value.startsWith(PROJECT_PREFIX)) {
    const file = value.slice(PROJECT_PREFIX.length);
    const kept = pictureList.find((picture) => picture.file === file);
    return kept ? kept.prompt || file : `${file} (not in this project)`;
  }
  const kind = readPictureKind(schema, value);
  return kind === "typed" ? value : value.slice(kind.length);
}

// Give me the address the page shows a value's file from, "" for a value that is no file.
export function findPictureAddress(value, folder) {
  if (value?.startsWith(PROJECT_PREFIX)) {
    return `api/projects/${encodeURIComponent(folder)}/media/${encodeURIComponent(value.slice(PROJECT_PREFIX.length))}`;
  }
  return value?.startsWith(SAMPLE_PREFIX) ? `${SAMPLE_FOLDER}/${encodeURIComponent(value.slice(SAMPLE_PREFIX.length))}` : "";
}

// Give me the value after the kind is changed: the words go along from one word kind to another. Between words and a file nothing goes along, so the
// value stays until a file is chosen or words are typed (undefined: nothing to write yet).
export function changePictureKind(schema, value, nextKind) {
  const kind = readPictureKind(schema, value);
  if (!value || kind === nextKind || nextKind === "project" || kind === "project" || kind === "typed") {
    return undefined;
  }
  return `${nextKind}${value.slice(kind.length)}`;
}

// Give me a record after its box `key` changed, with the choice the box's `sets_kind` names set by the file chosen: {field: "kind", recording: "clip",
// picture: "photo"} makes an item a clip with an .mp4 and a photo with a .jpg. A box with no such key, or no file in it, changes nothing.
export function followFileKind(schema, record, key) {
  const rule = schema?.properties?.[key]?.sets_kind;
  if (!rule || typeof record[key] !== "string" || !/^(resource|sample):./.test(record[key])) {
    return record;
  }
  const kind = isRecordingFile(record[key]) ? rule.recording : rule.picture;
  return record[rule.field] === kind ? record : {...record, [rule.field]: kind};
}

// Give me the project after files were kept in it ({file, prompt, credit}): each stands once in the project's list and in the scene's, also when the
// same file was added before.
export function joinKeptFiles(project, sceneId, keptList) {
  const pictureList = [...(project.pictures || [])];
  for (const {file, prompt, credit} of keptList) {
    if (!pictureList.some((picture) => picture.file === file)) {
      pictureList.push({file, prompt, ...(credit === undefined ? {} : {credit})});
    }
  }
  const joinScene = (scene) => ({...scene, pictures: [...new Set([...(scene.pictures || []), ...keptList.map((kept) => kept.file)])]});
  return {...project, pictures: pictureList, scenes: project.scenes.map((scene) => (scene.id === sceneId ? joinScene(scene) : scene))};
}
