// The words of an Undo notice for a change to the things one action names, so "Undone: ..." says which action lost or
// regained a thing: `Pie chart chosen for "Points at" in animation 4`, never one wording ("added to") for every action.

export function sayTargetChange({addedName, takenName, actionWords, where}) {
  const action = actionWords ? ` "${actionWords}"` : " the action";
  if (addedName !== undefined) {
    return `${addedName} chosen for${action} in ${where}`;
  }
  if (takenName !== undefined) {
    return `${takenName} taken off${action} in ${where}`;
  }
  return `Action of ${where} changed`;
}
