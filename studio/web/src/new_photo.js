// What happens to the places of a tool's example when the person puts a photo of their own in: they were set on the example's photo, so on the new
// one they would light a sleeve or circle the sea. A place the tool can do without goes, one it needs moves to a face of the new photo (or to the
// place a new one starts at), and a place the person set stays.
import * as photoPlaces from "./photo_place.js";
import {isRecord} from "./schema_rules.js";

const listNumberKeys = (keys) => [keys.x, keys.y, keys.width, keys.height].filter((key) => key !== undefined);

// Give me every value the example holds at `path`, with any item of a list for the item's number.
function listExampleValues(value, partList) {
  if (partList.length === 0) {
    return [value];
  }
  const [part, ...rest] = partList;
  if (Array.isArray(value)) {
    return value.flatMap((item) => listExampleValues(item, rest));
  }
  return isRecord(value) ? listExampleValues(value[part], rest) : [];
}

const readAt = (data, path) => (path === "" ? data : path.split(".").reduce((value, part) => value?.[part], data));
const joinPath = (path, key) => (path === "" ? String(key) : `${path}.${key}`);
const hasOwnPhotoBox = (schema) => photoPlaces.PHOTO_KEYS.some((key) => schema?.properties?.[key]?.type === "string");

// Give me the content with the example's places moved to the new photo. `before` and `after` are the content before and after the change, `animationList`
// the scene's animations (they say which photo a spot stands on), and `findFaces(photo)` gives the faces known of a photo, the largest first.
export function movePlacesToNewPhoto({schema, exampleData, before, after, animationList = [], findFaces = () => []}) {
  // 1. Is this place still the example's, on a photo that was changed?
  const isLeftBehind = (placeSchema, record, path) => {
    const keys = photoPlaces.findPlaceKeys(placeSchema);
    if (keys === null || !isRecord(record)) {
      return false;
    }
    const photo = photoPlaces.findPlacePhoto(after, path, animationList, placeSchema);
    const oldPhoto = photoPlaces.findPlacePhoto(before, path, animationList, placeSchema);
    const numberKeys = listNumberKeys(keys);
    const isSamePlace = (other) => isRecord(other) && numberKeys.every((key) => other[key] === record[key]);
    return photo !== "" && oldPhoto !== "" && photo !== oldPhoto && numberKeys.some((key) => record[key] !== undefined)
      && isSamePlace(readAt(before, path)) && listExampleValues(exampleData, path.split(".")).some(isSamePlace);
  };
  const facesOf = (placeSchema, path) => findFaces(photoPlaces.findPlacePhoto(after, path, animationList, placeSchema));
  const putOn = (placeSchema, record, face) => {
    const keys = photoPlaces.findPlaceKeys(placeSchema);
    return face ? photoPlaces.putPlaceOnFace(placeSchema, record, keys, face) : {...record, ...photoPlaces.buildStartPlace(placeSchema, keys)};
  };

  // 2. A list of places: the example's ones go. A list that needs some (a tour's faces) gets one for each face found, from left to right.
  const visitPlaceList = (listSchema, list, path) => {
    const kept = list.filter((item, index) => !isLeftBehind(listSchema.items, item, joinPath(path, index)));
    const least = listSchema.minItems ?? 0;
    if (kept.length === list.length || kept.length >= least) {
      return kept;
    }
    const oldList = list.filter((item) => !kept.includes(item));
    const faceList = facesOf(listSchema.items, joinPath(path, 0)).slice(0, oldList.length).sort((first, second) => first.x - second.x);
    const nameKey = listSchema.items.properties?.name?.type === "string" ? "name" : undefined;
    const made = oldList.slice(0, Math.max(faceList.length, least - kept.length))
      .map((item, index) => ({...putOn(listSchema.items, item, faceList[index]), ...(nameKey ? {[nameKey]: `Name ${index + 1}`} : {})}));
    return [...kept, ...made.map((item) => dropWords(listSchema.items, item, nameKey))];
  };
  // the words the example wrote for its own person (a role) go with them, where the tool can do without
  const dropWords = (itemSchema, item, nameKey) => Object.fromEntries(Object.entries(item).filter(([key]) => (
    key === "id" || key === nameKey || (itemSchema.required || []).includes(key) || itemSchema.properties?.[key]?.type !== "string" || itemSchema.properties[key].enum)));

  // 3. Every part of the content, at any depth.
  const visit = (partSchema, value, path) => {
    if (Array.isArray(value) && isRecord(partSchema?.items)) {
      const isPlaceList = photoPlaces.findPlaceKeys(partSchema.items) !== null && !hasOwnPhotoBox(partSchema.items);
      const list = isPlaceList ? visitPlaceList(partSchema, value, path) : value;
      return isPlaceList ? list : list.map((item, index) => visit(partSchema.items, item, joinPath(path, index)));
    }
    if (!isRecord(value) || !isRecord(partSchema?.properties)) {
      return value;
    }
    const next = {...value};
    const required = new Set(partSchema.required || []);
    if (hasOwnPhotoBox(partSchema) && isLeftBehind(partSchema, value, path)) {      // a point on the thing's own photo: its start, or no number at all
      const start = photoPlaces.buildStartPlace(partSchema, photoPlaces.findPlaceKeys(partSchema));
      for (const key of Object.keys(start)) {
        if (required.has(key)) {
          next[key] = start[key];
        } else {
          delete next[key];
        }
      }
    }
    for (const [key, childSchema] of Object.entries(partSchema.properties)) {
      if (next[key] === undefined) {
        continue;
      }
      const childPath = joinPath(path, key);
      if (!hasOwnPhotoBox(childSchema) && isLeftBehind(childSchema, next[key], childPath)) {
        if (required.has(key)) {
          next[key] = putOn(childSchema, next[key], facesOf(childSchema, childPath)[0]);
        } else {
          delete next[key];
        }
      } else {
        next[key] = visit(childSchema, next[key], childPath);
      }
    }
    return next;
  };
  return visit(schema, after, "");
}
