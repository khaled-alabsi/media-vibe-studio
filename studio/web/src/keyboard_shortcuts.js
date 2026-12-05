// The editor's keyboard keys, as the WAI-ARIA Authoring Practices give them for a list and its items: Delete and
// Backspace remove the item the focus is on (a scene card in the scene list, or an item of the details: an animation, an
// action, a row of a list), and the arrow keys, Home and End move between the scene cards. A key never acts while the
// focus is in a box where it types, and never inside a dialog, a menu or a popover, which have keys of their own.

const REMOVE_BUTTON = "[aria-label^=\"Remove \"]";
// where an item of the details holds its own Remove button, directly under it (a button of an item nested inside it is not its own)
const OWN_REMOVE_SELECTORS = [`:scope > .item-buttons > ${REMOVE_BUTTON}`, `:scope > .animation-head > ${REMOVE_BUTTON}`,
                              `:scope > .event-head > ${REMOVE_BUTTON}`];
const OVERLAY_SELECTOR = "[role=dialog], [role=menu], [role=listbox], .mantine-Popover-dropdown";

// Give me the Remove button of the item the target is in, in the details panel: the nearest item round the target that has
// one, or null when the target is in no such item.
export function findItemRemoveButton(target) {
  const root = target && target.closest ? target.closest(".details") : null;
  for (let node = target; root && node && node !== root; node = node.parentElement) {
    for (const selector of OWN_REMOVE_SELECTORS) {
      const found = node.querySelector(selector);
      if (found) {
        return found;
      }
    }
  }
  return null;
}

// Give me what a Delete or Backspace key does, for a key press as {key, ctrl, meta, alt, shift}: "delete-scene" when the
// focus is on a scene card, "delete-item" when it is in an item of the details that has a Remove button, else "".
// `isTyping` says the focus is in a box where the key types; `isInOverlay` says it is in a dialog, a menu or a popover.
export function decideDeleteKey(press, {isTyping, isInOverlay, isOnSceneCard, hasRemovableItem}) {
  const isDeleteKey = press.key === "Delete" || press.key === "Backspace";
  if (!isDeleteKey || press.ctrl || press.meta || press.alt || press.shift || isTyping || isInOverlay) {
    return "";
  }
  if (isOnSceneCard) {
    return "delete-scene";
  }
  return hasRemovableItem ? "delete-item" : "";
}

// Give me the place a key press from this target belongs to, ready for decideDeleteKey.
export function readKeyPlace(target, isTypingIn) {
  const card = target && target.closest ? target.closest(".scene-card") : null;
  return {
    isTyping: isTypingIn(target),
    isInOverlay: Boolean(target && target.closest && target.closest(OVERLAY_SELECTOR)),
    isOnSceneCard: Boolean(card),
    sceneIndex: card && card.getAttribute("data-scene-index") !== null ? Number(card.getAttribute("data-scene-index")) : -1,
    removeButton: findItemRemoveButton(target),
  };
}

// Give me the index of the scene card the focus moves to for an arrow key, Home or End from the card at `index` in a
// list of `count` cards, or -1 when the key moves nothing. The list does not wrap, as a listbox does not.
export function findCardToFocus(key, index, count) {
  const target = {ArrowUp: index - 1, ArrowDown: index + 1, Home: 0, End: count - 1}[key];
  return target === undefined || target < 0 || target >= count || target === index ? -1 : target;
}
