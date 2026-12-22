// A place on a photo, as a frame or a point a person pulls on the photo itself. In the content it is numbers from 0 to 1: shares of the photo's
// width and height, from its left and its top edge.
import {isRecord} from "./schema_rules.js";

const SIZE_KEY_PAIRS = [["w", "h"], ["width", "height"]];
const PLACE_DECIMALS = 3;            // a thousandth of a 1920 px photo is 2 px: finer than a hand can pull

function isShare(field) {
  return isRecord(field) && field.type === "number" && (field.minimum ?? -1) >= 0 && (field.maximum ?? 2) <= 1;
}

// Give me the keys of the place an object of the content holds: {x, y, width, height} for a frame, {x, y} for a point, null for an object that
// holds none (a size in pixels is no share of a photo).
export function findPlaceKeys(schema) {
  const fields = schema?.properties || {};
  if (!isShare(fields.x) || !isShare(fields.y)) {
    return null;
  }
  const pair = SIZE_KEY_PAIRS.find(([width, height]) => isShare(fields[width]) && isShare(fields[height]));
  return pair ? {x: "x", y: "y", width: pair[0], height: pair[1]} : {x: "x", y: "y"};
}

// Give me the photo (the value of its box, "resource:rome.jpg") the place at `path` of the content stands on: the nearest `src` going up from the place.
// In a content with several photos one after another and a list of spots beside them, it is the photo on screen at the first animation that
// names the spot. "" when there is none (a matrix's items stand on a drawing).
export function findPlacePhoto(data, path, animationList = []) {
  const partList = path === "" ? [] : path.split(".");
  const recordList = [data];
  for (const part of partList) {
    recordList.push(recordList.at(-1)?.[part]);
  }
  const holder = [...recordList].reverse().find((record) => isRecord(record) && typeof record.src === "string" && record.src !== "");
  if (holder) {
    return holder.src;
  }
  const photoList = Array.isArray(data?.photos) ? data.photos : [];
  const id = recordList.at(-1)?.id;
  const place = animationList.findIndex((animation) => (animation.events || []).some((event) => (event.targets || []).includes(id)));
  const shown = photoList.filter((photo) => (photo.from_animation ?? 1) <= Math.max(place, 0) + 1).at(-1);
  return shown?.src || "";
}

const limit = (value, least, greatest) => Math.min(Math.max(value, least), Math.max(least, greatest));
const round = (value) => Number(value.toFixed(PLACE_DECIMALS));

// Give me the record with its place moved by a share of the photo's width and height; it stays inside the photo.
export function movePlace(schema, record, keys, across, down) {
  const fields = schema.properties;
  const start = readPlace(schema, record, keys);
  return {...record,
          [keys.x]: round(limit(start.x + across, fields[keys.x].minimum, Math.min(fields[keys.x].maximum, 1 - start.width))),
          [keys.y]: round(limit(start.y + down, fields[keys.y].minimum, Math.min(fields[keys.y].maximum, 1 - start.height)))};
}

// Give me the record with one corner of its frame pulled: `corner` is "nw", "ne", "sw" or "se", the opposite one stays where it is.
export function resizePlace(schema, record, keys, corner, across, down) {
  const fields = schema.properties;
  const start = readPlace(schema, record, keys);
  const pull = (from, size, move, isStart, sizeField) => {
    const end = from + size;
    if (isStart) {
      const next = limit(from + move, Math.max(0, end - sizeField.maximum), end - sizeField.minimum);
      return [next, end - next];
    }
    return [from, limit(size + move, sizeField.minimum, Math.min(sizeField.maximum, 1 - from))];
  };
  const [x, width] = pull(start.x, start.width, across, corner.endsWith("w"), fields[keys.width]);
  const [y, height] = pull(start.y, start.height, down, corner.startsWith("n"), fields[keys.height]);
  return {...record, [keys.x]: round(x), [keys.y]: round(y), [keys.width]: round(width), [keys.height]: round(height)};
}

// Give me the place a record's numbers stand for, {x, y, width, height}; a number left out is its box's own start, else the middle of the photo.
export function readPlace(schema, record, keys) {
  const read = (key, start) => (key === undefined ? 0 : typeof record?.[key] === "number" ? record[key] : schema.properties[key].default ?? start);
  return {x: read(keys.x, keys.width ? 0.3 : 0.5), y: read(keys.y, keys.width ? 0.3 : 0.5), width: read(keys.width, 0.4), height: read(keys.height, 0.4)};
}
