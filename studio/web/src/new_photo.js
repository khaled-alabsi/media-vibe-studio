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

// Give me every photo of the content, and every place on a photo as text (its box and its numbers), at any depth.
function listPhotosAndPlaces(schema, value, path = "") {
  if (Array.isArray(value)) {
    return value.flatMap((item) => listPhotosAndPlaces(schema?.items, item, path));
  }
  if (!isRecord(value) || !isRecord(schema?.properties)) {
    return [];
  }
  const keys = photoPlaces.findPlaceKeys(schema);
  const numberList = keys ? listNumberKeys(keys).map((key) => value[key]) : [];
  const photoList = photoPlaces.PHOTO_KEYS.filter((key) => typeof value[key] === "string").map((key) => ({photo: value[key]}));
  return [...photoList, ...(numberList.some((number) => number !== undefined) ? [{place: `${path} ${numberList.join(" ")}`}] : []),
          ...Object.entries(schema.properties).flatMap(([key, childSchema]) => listPhotosAndPlaces(childSchema, value[key], joinPath(path, key)))];
}

// Say whether a photo was changed for another one and a place on the old one went with it. A photo added or taken out is no such change.
export function isPlaceLeftWithOldPhoto(schema, before, after) {
  const [oldList, newList] = [before, after].map((data) => listPhotosAndPlaces(schema, data));
  const [oldPhotoList, newPhotoList] = [oldList, newList].map((list) => list.filter((entry) => entry.photo !== undefined).map((entry) => entry.photo));
  const countPlace = (list, place) => list.filter((entry) => entry.place === place).length;      // two photos can hold the same place, so each is counted
  return oldPhotoList.length === newPhotoList.length && oldPhotoList.some((photo, index) => photo !== newPhotoList[index])
    && oldList.some(({place}) => place !== undefined && countPlace(newList, place) < countPlace(oldList, place));
}

// Give me the content before the change with every list in the order the changed one has: an item stands where the changed list holds the item of its
// name, or the one equal to it, so a thing that only moved is compared with itself. A new item has nothing to be compared with.
function orderAs(before, after) {
  if (Array.isArray(before) && Array.isArray(after)) {
    const textList = before.map((item) => JSON.stringify(item));
    const isNamed = [...before, ...after].every((item) => isRecord(item) && item.id !== undefined);
    return after.map((item, index) => {
      const same = isNamed ? before.findIndex((old) => old.id === item.id) : textList.indexOf(JSON.stringify(item));
      return orderAs((same >= 0 ? before[same] : isNamed ? undefined : before[index]) ?? (isRecord(item) ? {} : undefined), item);
    });
  }
  return isRecord(before) && isRecord(after) ? Object.fromEntries(Object.entries(before).map(([key, value]) => [key, orderAs(value, after[key])])) : before;
}

// Give me the content with the example's places moved to the new photo. `before` and `after` are the content before and after the change, `animationList`
// the scene's animations (they say which photo a spot stands on), and `findFaces(photo)` gives the faces known of a photo, the largest first.
export function movePlacesToNewPhoto({schema, exampleData, before: contentBefore, after, animationList = [], findFaces = () => []}) {
  const before = orderAs(contentBefore, after);
  // 1. Is this place still the example's, on a photo that was changed? Where the face stands belongs to its photo, whoever set it.
  const isFacePlace = (path) => /(^|\.)(face|faces\.\d+)$/.test(path);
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
      && isSamePlace(readAt(before, path)) && (isFacePlace(path) || listExampleValues(exampleData, path.split(".")).some(isSamePlace));
  };
  const facesOf = (placeSchema, path) => findFaces(photoPlaces.findPlacePhoto(after, path, animationList, placeSchema));
  const putOn = (placeSchema, record, face) => {
    const keys = photoPlaces.findPlaceKeys(placeSchema);
    return face ? photoPlaces.putPlaceOnFace(placeSchema, record, keys, face) : {...record, ...photoPlaces.buildStartPlace(placeSchema, keys)};
  };

  // 2. A list of places: the example's ones go. A list that needs some (a tour's faces) gets one for each face found, from left to right as the old
  // ones stood, with the names the person typed. Where no face is found, only the person can say where their people stand: those stay.
  const visitPlaceList = (listSchema, list, path) => {
    const faceList = facesOf(listSchema.items, joinPath(path, 0));
    const isExampleWord = (key, value) => listExampleValues(exampleData, [...path.split("."), "0", key]).includes(value);
    const isTyped = (item) => typeof item?.name === "string" && !isExampleWord("name", item.name);
    const kept = list.filter((item, index) => !isLeftBehind(listSchema.items, item, joinPath(path, index)) || (faceList.length === 0 && isTyped(item)));
    const least = listSchema.minItems ?? 0;
    if (kept.length === list.length || kept.length >= least) {
      return kept;
    }
    const oldList = list.filter((item) => !kept.includes(item));
    const movedList = oldList.slice(0, Math.max(Math.min(faceList.length, oldList.length), least - kept.length));
    const fromLeft = [...movedList].sort((one, other) => one.x - other.x);
    const goalList = faceList.slice(0, movedList.length).sort((one, other) => one.x - other.x);
    const nameKey = listSchema.items.properties?.name?.type === "string" ? "name" : undefined;
    const made = movedList.map((item, index) => ({...putOn(listSchema.items, item, goalList[fromLeft.indexOf(item)]), ...(nameKey && !isTyped(item) ? {[nameKey]: `Name ${index + 1}`} : {})}));
    return [...kept, ...made.map((item) => dropWords(listSchema.items, item, nameKey, isExampleWord))];
  };
  // the words the example wrote for its own person (a role) go with them, where the tool can do without
  const dropWords = (itemSchema, item, nameKey, isExampleWord) => Object.fromEntries(Object.entries(item).filter(([key, value]) => (
    key === "id" || key === nameKey || (itemSchema.required || []).includes(key) || itemSchema.properties?.[key]?.type !== "string" || itemSchema.properties[key].enum || !isExampleWord(key, value))));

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
      const childPath = joinPath(path, key);
      const foundFace = isFacePlace(childPath) && photoPlaces.findPlaceKeys(childSchema) !== null ? facesOf(childSchema, childPath)[0] : undefined;
      if (next[key] === undefined) {
        const [photo, oldPhoto] = [after, before].map((data) => photoPlaces.findPlacePhoto(data, childPath, animationList, childSchema));
        if (foundFace && oldPhoto !== "" && photo !== oldPhoto) {      // the frame was left out on a photo without a face, and this one has a face
          next[key] = putOn(childSchema, {}, foundFace);
        }
        continue;
      }
      if (childSchema.made_from) {      // a picture made from the photo that was changed (its cut-out) goes with it; the program makes the new one's
        const old = readAt(before, path);
        if (isRecord(old) && old[childSchema.made_from] !== value[childSchema.made_from] && JSON.stringify(old[key]) === JSON.stringify(value[key])) {
          delete next[key];
          continue;
        }
      }
      if (!hasOwnPhotoBox(childSchema) && isLeftBehind(childSchema, next[key], childPath)) {
        if (required.has(key) || foundFace) {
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
