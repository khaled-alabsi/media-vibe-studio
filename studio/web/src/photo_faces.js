// The faces the program finds on the project's photos, each photo asked for once while the page is open.
import * as api from "./api_client.js";
import {isRecordingFile} from "./own_files.js";
import {PROJECT_PREFIX, findPictureAddress} from "./picture_choice.js";

const askedByAddress = new Map();      // address of a photo: the promise of its faces
const facesByAddress = new Map();      // address of a photo: its faces, once they came

// Say whether faces can be looked for: on a photo of the project, never on a recording or the example's photo.
export function canHaveFaces(photo) {
  return typeof photo === "string" && photo.startsWith(PROJECT_PREFIX) && !isRecordingFile(photo);
}

// Give me the faces of the photo in a box's value, the largest first, each {x, y, w, h} in shares of the photo; none when the server cannot look (it is
// asked again the next time).
export function askFaces(photo, folder) {
  if (!canHaveFaces(photo)) {
    return Promise.resolve([]);
  }
  const address = findPictureAddress(photo, folder);
  if (!askedByAddress.has(address)) {
    askedByAddress.set(address, api.findPictureFaces(folder, photo.slice(PROJECT_PREFIX.length)).then(({faces}) => {
      facesByAddress.set(address, faces);
      return faces;
    }, () => {
      askedByAddress.delete(address);
      return [];
    }));
  }
  return askedByAddress.get(address);
}

// Give me the faces of the photo known by now, without asking.
export function readKnownFaces(photo, folder) {
  return facesByAddress.get(findPictureAddress(photo, folder)) ?? [];
}
