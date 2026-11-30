// A thing a tool's page drew and marked with the path of its item in the scene's data ("nodes.2", "centre.children.1"):
// read its words, write them, or remove the item, each giving new data and leaving the old as it was.

// Give me the parts of a dotted path, list places as numbers: "nodes.2.label" is ["nodes", 2, "label"].
function splitPath(path) {
  return String(path).split(".").filter((part) => part !== "").map((part) => (/^\d+$/.test(part) ? Number(part) : part));
}

// Give me the value the data holds at the path, or undefined when it holds none there.
export function readFieldValue(data, path) {
  let value = data;
  for (const part of splitPath(path)) {
    if (value === null || typeof value !== "object") {
      return undefined;
    }
    value = value[part];
  }
  return value;
}

// Give me a copy of `node` with `change` applied to what it holds at the parts; the parts it does not reach stay the same objects.
function changeAt(node, partList, change) {
  if (partList.length === 0) {
    return change(node);
  }
  const [part, ...restList] = partList;
  const holder = Array.isArray(node) ? [...node] : {...(node || {})};
  holder[part] = changeAt(holder[part], restList, change);
  return holder;
}

// Give me the data with the value at the path set to `value`.
export function writeFieldValue(data, path, value) {
  return changeAt(data, splitPath(path), () => value);
}

// Give me the data without the list item at the path ("centre.children.0"), or null when the path names no item of a list.
export function removeFieldItem(data, path) {
  const partList = splitPath(path);
  const place = partList[partList.length - 1];
  const list = readFieldValue(data, partList.slice(0, -1).join("."));
  if (typeof place !== "number" || !Array.isArray(list) || place >= list.length) {
    return null;
  }
  return changeAt(data, partList.slice(0, -1), (held) => held.filter((_, at) => at !== place));
}
