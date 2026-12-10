// A box with a length limit cuts a longer paste without a word. This says how much it left out.

// Give me the notice for a paste of `pasted` into `box` (an input or textarea), or "" when all of it fits. The box's
// selected letters make room, as the paste takes their place.
export function sayCutPaste(box, pasted) {
  const limit = box?.maxLength;
  if (!(limit > 0) || typeof box.value !== "string") {
    return "";
  }
  const selected = (box.selectionEnd ?? 0) - (box.selectionStart ?? 0);
  const lost = box.value.length - selected + pasted.length - limit;
  return lost > 0 ? `${Math.min(lost, pasted.length)} characters of what you pasted did not fit: this box takes ${limit}` : "";
}
