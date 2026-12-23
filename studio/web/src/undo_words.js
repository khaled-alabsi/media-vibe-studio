// The words of an Undo notice for a change to the things one action names, so "Undone: ..." says which action lost or
// regained a thing: `Pie chart chosen for "Points at" in animation 4`, never one wording ("added to") for every action.

import {readSlotKind} from "./project_model.js";

// The words for a press of a tick box named `label`: one that puts a part in ("Set The photo at the end") says that the part came or went.
export function sayTick(label, isTicked) {
  const part = /^Set (.+)$/.exec(label ?? "")?.[1];
  return part ? `${part} ${isTicked ? "added" : "removed"}` : `${label || "Choice"} changed`;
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
