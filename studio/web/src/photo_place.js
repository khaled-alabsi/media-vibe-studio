// A place on a photo or a recording, as a frame or a point a person pulls on the photo itself. In the content it is numbers from 0 to 1 (shares
// of the photo's width and height, from its left and its top edge), or a height or a point in percent.
import {isRecord} from "./schema_rules.js";

const SIZE_KEY_PAIRS = [["w", "h"], ["width", "height"]];
const SHARE_DECIMALS = 3;            // a thousandth of a 1920 px photo is 2 px: finer than a hand can pull
const PERCENT = 100;                 // the scale of a place kept in percent
const WHOLE_PHOTO = {x: 0, y: 0, width: 1, height: 1};

function isShare(field) {
  return isRecord(field) && field.type === "number" && (field.minimum ?? field.exclusiveMinimum ?? -1) >= 0 && (field.maximum ?? 2) <= 1;
}

const LEAST_SIZE = 0.01;             // a frame's least side where its box only says "more than 0": 19 px of a 1920 px photo, still seen and pulled
const readLeastSize = (field) => field.minimum ?? LEAST_SIZE;

function isPercent(field) {
  return isRecord(field) && field.type === "number" && field.minimum === 0 && field.maximum === PERCENT;
}

// Give me the keys of the place an object of the content holds: {x, y, width, height} for a frame, {x, y} for a point, and with `scale: 100` for a
// point ({x, y}) or a height ({y}) in percent; null for an object that holds none (a size in pixels is no share of a photo).
export function findPlaceKeys(schema) {
  const fields = schema?.properties || {};
  if (isShare(fields.x) && isShare(fields.y)) {
    const pair = SIZE_KEY_PAIRS.find(([width, height]) => isShare(fields[width]) && isShare(fields[height]));
    return pair ? {x: "x", y: "y", width: pair[0], height: pair[1]} : {x: "x", y: "y"};
  }
  if (isPercent(fields.focus_x) && isPercent(fields.focus_y)) {
    return {x: "focus_x", y: "focus_y", scale: PERCENT};
  }
  const heightKey = ["focus", "photo_focus"].find((key) => isPercent(fields[key]));      // a can's photo, the portrait over the shelf
  return heightKey ? {y: heightKey, scale: PERCENT} : null;
}

// Give me the content's records on the way down to `path` ("marks.0"), the place's own record last.
function listRecordsOnPath(data, path) {
  const recordList = [data];
  for (const part of path === "" ? [] : path.split(".")) {
    recordList.push(recordList.at(-1)?.[part]);
  }
  return recordList;
}

export const PHOTO_KEYS = ["src", "photo"];    // the names the contracts give the box of a photo or a recording
const readPhoto = (record) => PHOTO_KEYS.map((key) => (isRecord(record) ? record[key] : undefined)).find((value) => typeof value === "string" && value !== "") ?? "";
const hasPhoto = (record) => readPhoto(record) !== "";

// Give me the record whose photo the place at `path` stands on (see `findPlacePhoto`), undefined when there is none.
function findPhotoHolder(data, path, animationList, schema) {
  const recordList = listRecordsOnPath(data, path);
  const record = recordList.at(-1);
  if (PHOTO_KEYS.some((key) => schema?.properties?.[key]?.type === "string")) {     // a thing with a photo box of its own stands on no other photo
    return hasPhoto(record) ? record : undefined;
  }
  const holder = [...recordList].reverse().find(hasPhoto);
  if (holder) {
    return holder;
  }
  if (Array.isArray(data?.photos)) {
    const place = animationList.findIndex((animation) => (animation.events || []).some((event) => (event.targets || []).includes(record?.id)));
    return data.photos.filter((photo) => (photo.from_animation ?? 1) <= Math.max(place, 0) + 1).at(-1);
  }
  const partList = Object.entries(isRecord(data) ? data : {}).filter(([, part]) => hasPhoto(part));
  return (partList.find(([key]) => isRecord(record) && Object.values(record).includes(key)) || partList[0])?.[1];
}

// Give me the photo (the value of its box, "resource:rome.jpg") the place at `path` of the content stands on: its own, else the nearest one going up.
// Of several photos one after another with a list of spots beside them, it is the photo on screen at the first animation that names the spot; of
// the parts with a recording each (the arcade cabinet's screen and its phone), the one the place names, else the first. "" when there is none (a
// matrix's items stand on a drawing). `schema` is the place's own.
export function findPlacePhoto(data, path, animationList = [], schema = undefined) {
  return readPhoto(findPhotoHolder(data, path, animationList, schema));
}

// Does the place at `path` still wait for its photo? The thing it belongs to has a box for one, and the box is empty: nobody can say yet where on it the
// place is. A place that needs no photo (a matrix's item on its drawing) waits for none.
export function isWaitingForPhoto(data, path, schema) {
  if (findPlaceKeys(schema) === null) {
    return false;
  }
  if (PHOTO_KEYS.some((key) => schema.properties[key]?.type === "string")) {
    return !hasPhoto(listRecordsOnPath(data, path).at(-1));
  }
  const nearest = [...listRecordsOnPath(data, path)].reverse().find((record) => isRecord(record) && PHOTO_KEYS.some((key) => typeof record[key] === "string"));
  return nearest !== undefined && !hasPhoto(nearest);
}

// Give me the second of the recording the scene starts at, so the place is pulled on a picture the video shows; 0 for a photo.
export function findPlaceSecond(data, path, animationList = [], schema = undefined) {
  return findPhotoHolder(data, path, animationList, schema)?.clip_start ?? 0;
}

// Give me the part of the photo the place's numbers are shares of: the cropped part of a recording that is cut, else the whole.
export function findPlaceArea(data, path) {
  const recordList = listRecordsOnPath(data, path);
  const holder = [...recordList].reverse().find(hasPhoto);
  const isCropItself = holder !== undefined && holder.crop === recordList.at(-1);
  return holder && isRecord(holder.crop) && !isCropItself ? {...WHOLE_PHOTO, ...holder.crop} : WHOLE_PHOTO;
}

// Give me the other places of the same list that stand on the same photo, so a person sees what is marked already.
export function listNeighbourPlaces(schema, data, path, animationList = []) {
  const partList = path.split(".");
  const ownIndex = Number(partList.at(-1));
  const list = listRecordsOnPath(data, path).at(-2);
  const keys = findPlaceKeys(schema);
  if (!Array.isArray(list) || keys === null || hasPhoto(list[ownIndex])) {       // an item with a photo of its own has it for itself
    return [];
  }
  const photo = findPlacePhoto(data, path, animationList);
  const pathOf = (index) => [...partList.slice(0, -1), index].join(".");
  return list.filter((item, index) => index !== ownIndex && typeof item?.[keys.x] === "number" && typeof item?.[keys.y] === "number"
                                      && findPlacePhoto(data, pathOf(index), animationList) === photo)
    .map((item) => readPlace(schema, item, keys));
}

const limit = (value, least, greatest) => Math.min(Math.max(value, least), Math.max(least, greatest));

// Give me the record with a place ({x, y, width, height} in shares) written into its boxes, in the unit they take.
function writePlace(record, keys, place) {
  const written = {...record};
  for (const side of ["x", "y", "width", "height"]) {
    if (keys[side] !== undefined && place[side] !== undefined) {
      written[keys[side]] = keys.scale ? Math.round(place[side] * keys.scale) : Number(place[side].toFixed(SHARE_DECIMALS));
    }
  }
  return written;
}

// Give me the place a record's numbers stand for, {x, y, width, height} in shares; a number left out is its box's own start, else the middle of the photo.
export function readPlace(schema, record, keys) {
  const scale = keys.scale ?? 1;
  const read = (key, start) => {
    const value = key === undefined ? undefined : typeof record?.[key] === "number" ? record[key] : schema.properties[key].default;
    return value === undefined ? start : value / scale;
  };
  const isFrame = keys.width !== undefined;
  return {x: read(keys.x, isFrame ? 0.3 : 0.5), y: read(keys.y, isFrame ? 0.3 : 0.5), width: read(keys.width, isFrame ? 0.4 : 0), height: read(keys.height, isFrame ? 0.4 : 0)};
}

// Give me the numbers of a place nobody has set yet, as its boxes hold them: a frame large enough to see and pull.
export function buildStartPlace(schema, keys) {
  return writePlace({}, keys, readPlace(schema, {}, keys));
}

// Give me the record with its place moved by a share of the photo's width and height; it stays inside the photo.
export function movePlace(schema, record, keys, across, down) {
  const start = readPlace(schema, record, keys);
  const scale = keys.scale ?? 1;
  const move = (key, from, size, shift) => (key === undefined ? undefined
    : limit(from + shift, schema.properties[key].minimum / scale, Math.min(schema.properties[key].maximum / scale, 1 - size)));
  return writePlace(record, keys, {x: move(keys.x, start.x, start.width, across), y: move(keys.y, start.y, start.height, down)});
}

// Give me the record with the middle of its place on a point of the photo; it stays inside the photo.
export function centrePlace(schema, record, keys, x, y) {
  const start = readPlace(schema, record, keys);
  return movePlace(schema, record, keys, x - start.width / 2 - start.x, y - start.height / 2 - start.y);
}

// Give me the record with its frame round a face {x, y, w, h} of the photo, or its point in the face's middle; a box that says the place is a face
// (`on_face`) is ticked then.
export function putPlaceOnFace(schema, record, keys, face) {
  const tickKey = Object.keys(schema.properties).find((key) => schema.properties[key].on_face !== undefined);
  const placed = placeOnFace(schema, record, keys, face);
  return tickKey === undefined ? placed : {...placed, [tickKey]: true};
}

// Give me a new item of a tour's faces on the next face of the photo, from left to right, that no item stands on; the item as it is when none is free.
export function placeOnFreeFace(itemSchema, item, itemList, faceList) {
  const keys = findPlaceKeys(itemSchema);
  const isTaken = (face) => itemList.some((other) => {
    const [middleX, middleY] = [face.x + face.w / 2, face.y + face.h / 2];
    const box = readPlace(itemSchema, other, keys);
    return middleX >= box.x && middleX <= box.x + box.width && middleY >= box.y && middleY <= box.y + box.height;
  });
  const free = keys === null ? undefined : [...faceList].sort((one, other) => one.x - other.x).find((face) => !isTaken(face));
  return free === undefined ? item : putPlaceOnFace(itemSchema, item, keys, free);
}

function placeOnFace(schema, record, keys, face) {
  if (keys.width === undefined) {
    return centrePlace(schema, record, keys, face.x + face.w / 2, face.y + face.h / 2);
  }
  const fields = schema.properties;
  const [x, y] = [limit(face.x, 0, 1), limit(face.y, 0, 1)];         // a face at the edge is found a little outside the photo
  return writePlace(record, keys, {x, y, width: limit(face.w, readLeastSize(fields[keys.width]), 1 - x), height: limit(face.h, readLeastSize(fields[keys.height]), 1 - y)});
}

const LEAST_FACE_SHAPE = 0.5;        // a face frame's shorter side is at least this share of its longer one: a turned head is still wider

// Give me the record with one corner of its frame pulled: `corner` is "nw", "ne", "sw" or "se", the opposite one stays where it is.
// `photoShape` (the photo's width over its height) is given for the frame of a face, which is never pulled into a strip.
export function resizePlace(schema, record, keys, corner, across, down, photoShape = null) {
  const fields = schema.properties;
  const start = readPlace(schema, record, keys);
  const pull = (from, size, move, isStart, sizeField) => {
    const end = from + size;
    if (isStart) {
      const next = limit(from + move, Math.max(0, end - sizeField.maximum), end - readLeastSize(sizeField));
      return [next, end - next];
    }
    return [from, limit(size + move, readLeastSize(sizeField),Math.min(sizeField.maximum, 1 - from))];
  };
  const [x, width] = pull(start.x, start.width, across, corner.endsWith("w"), fields[keys.width]);
  const [y, height] = pull(start.y, start.height, down, corner.startsWith("n"), fields[keys.height]);
  if (photoShape !== null) {
    const faceWidth = Math.min(width, height / photoShape / LEAST_FACE_SHAPE);
    const faceHeight = Math.min(height, (width * photoShape) / LEAST_FACE_SHAPE);
    return writePlace(record, keys, {x: corner.endsWith("w") ? x + width - faceWidth : x, y: corner.startsWith("n") ? y + height - faceHeight : y, width: faceWidth, height: faceHeight});
  }
  return writePlace(record, keys, {x, y, width, height});
}
