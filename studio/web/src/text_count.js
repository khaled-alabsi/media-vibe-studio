// The count beside a box that holds a limited number of letters: what it reads and how it is coloured. A box stops taking
// letters at its limit, so at the limit the count says "full"; null for a box with no limit.

export function readTextCount(length, maxLength) {
  if (!maxLength || maxLength < 0) {
    return null;
  }
  if (length > maxLength) {
    return {text: `${length}/${maxLength}`, colour: "red", isMarked: true};
  }
  if (length === maxLength) {
    return {text: `${length}/${maxLength} full`, colour: "orange", isMarked: true};
  }
  return {text: `${length}/${maxLength}`, colour: "dimmed", isMarked: false};
}
