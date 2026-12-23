// The words of an Undo notice for a change to the things one action names, so "Undone: ..." says which action lost or
// regained a thing: `Pie chart chosen for "Points at" in animation 4`, never one wording ("added to") for every action.

import {readSlotKind} from "./project_model.js";
import {dropStars} from "./word_sizes.js";

// The words for a press of a tick box named `label`: one that puts a part in ("Set The photo at the end") says that the part came or went.
export function sayTick(label, isTicked) {
  const part = /^Set (.+)$/.exec(label ?? "")?.[1];
  return part ? `${part} ${isTicked ? "added" : "removed"}` : `${label || "Choice"} changed`;
}

// Give me the words of an item that is a plain value (a column's title, a cell's 12), undefined for any other: a number in a list of numbers alone names nothing.
export function sayPlainItem(item, itemSchema) {
  const isNamed = ["string", "number"].includes(typeof item) && [itemSchema?.type].flat().includes("string") && !itemSchema.enum && itemSchema.choose_from === undefined && itemSchema.colour === undefined;
  return isNamed && String(item).trim() !== "" ? dropStars(String(item).trim()) : undefined;
}

// Give me the note of an item that changed places with its neighbour, the way the picture shows; `limits` as `findListLimits` gives them.
export function sayItemMoved(name, direction, {isAcross = false, isUpwards = false} = {}) {
  const [back, on] = isAcross ? ["left", "right"] : isUpwards ? ["down", "up"] : ["up", "down"];
  return `Moved ${name} ${direction < 0 ? back : on}`;
}

const isNumber = (name) => /^-?\d+(\.\d+)?$/.test(name ?? "");

// Give me the name of the box a place of an action is typed in: its title for words, "Value" for the value of a cell; undefined for a place that is chosen.
export function nameTypedBox(slot) {
  const kind = slot && readSlotKind(slot);
  return kind === "text" ? slot.title : kind === "value" ? "Value" : undefined;
}

// `typedBox`: what `nameTypedBox` gives for the changed place.
export function sayTargetChange({addedName, takenName, actionWords, where, typedBox}) {
  const action = actionWords ? ` "${actionWords}"` : " the action";
  if (typedBox) {                                        // the note stands from the first letter on, so it cannot say the words
    return `${typedBox} of${action} in ${where} changed`;
  }
  if (isNumber(addedName) && isNumber(takenName)) {      // a number typed over another: the note stands from its first letter on, so it names no number
    return `Number of${action} in ${where} changed`;
  }
  if (addedName !== undefined) {
    return `${addedName} chosen for${action} in ${where}`;
  }
  if (takenName !== undefined) {
    return `${takenName} taken off${action} in ${where}`;
  }
  return `Action of ${where} changed`;
}
