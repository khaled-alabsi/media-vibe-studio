// Asks the server for the small pictures of scenes. Every picture asked for within a moment goes in one call (the server
// draws a call's pictures in one browser), a scene already asked for is answered from memory, and the same scene asked
// for twice at once is one request.
import * as api from "./api_client.js";

const BATCH_WAIT_MS = 40;       // pictures asked for within this long share one call
const BATCH_SIZE = 6;           // and at most this many, so the first pictures appear before the last are drawn

// A server that is older than the pictures has no route for them, and every call would be a 404 in the console. The catalogue says whether
// the server draws pictures (`thumbnails: true`); a picture asked for before the catalogue came waits for it, and with no route it is never asked.
let isAvailable = null;         // null: not known yet; true or false: what the catalogue said
const knownWaiters = [];

export function setThumbnailsAvailable(flag) {
  isAvailable = flag;
  knownWaiters.splice(0).forEach((resolve) => resolve());
}

const waitUntilKnown = () => (isAvailable === null ? new Promise((resolve) => knownWaiters.push(resolve)) : Promise.resolve());

const promiseDict = new Map();  // a request's text -> the promise of its picture's address
const addressDict = new Map();  // a request's text -> the address, once the picture is drawn
let waitingList = [];           // {text, item, resolve, reject}
let flushTimer = null;          // set from the first picture asked for until every waiting one is answered

async function sendBatch(batch) {
  try {
    const answer = await api.makeThumbnails(batch.map((request) => request.item));
    batch.forEach((request, index) => {
      const picture = answer.pictures[index];
      if (picture && picture.key) {
        const address = `api/thumbnails/${picture.key}.jpg`;
        addressDict.set(request.text, address);
        request.resolve(address);
      } else {
        request.reject(new Error((picture && picture.error) || "the picture was not drawn"));
      }
    });
  } catch (error) {
    batch.forEach((request) => request.reject(error));
  }
}

// One call at a time: the server draws one call's pictures after the other anyway, and a browser keeps 6 connections to a server, so
// calls that wait there kept the scene's own picture and every save waiting until the tool list's pictures were drawn.
async function flush() {
  while (waitingList.length) {
    await sendBatch(waitingList.splice(0, BATCH_SIZE));
  }
  flushTimer = null;
}

// Give me the promise of the address of a scene's picture. `item` is {scene, resolution, style, colours}. A scene the
// tools cannot draw yet rejects with the reason, and is asked for again the next time.
export function requestThumbnail(item) {
  const text = JSON.stringify(item);
  if (promiseDict.has(text)) {
    return promiseDict.get(text);
  }
  const promise = waitUntilKnown().then(() => new Promise((resolve, reject) => {
    if (!isAvailable) {
      reject(new Error("this server draws no pictures of scenes"));
      return;
    }
    waitingList.push({text, item, resolve, reject});
    if (!flushTimer) {
      flushTimer = setTimeout(flush, BATCH_WAIT_MS);
    }
  }));
  promise.catch(() => promiseDict.delete(text));
  promiseDict.set(text, promise);
  return promise;
}

// Give me the address of a scene's picture when it was drawn before, else "".
export function readKnownThumbnail(item) {
  return addressDict.get(JSON.stringify(item)) || "";
}
