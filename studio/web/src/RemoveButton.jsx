// The red trash button that removes one item (a beat, an action, an item of a list). It is a square as tall as the
// input beside it, so it takes less room than a word, and its `title` names what it removes when the mouse rests on it.
import {ActionIcon} from "@mantine/core";
import {Icon} from "./icons.jsx";

// `label` names what goes ("Remove beat 2"): the screen reader, the hover title and the keyboard's Delete key read it.
export function RemoveButton({label, onClick}) {
  return (
    <ActionIcon className="remove-button" size="input-sm" variant="subtle" color="red" aria-label={label} title={label}
                onClick={onClick}>
      <Icon name="trash" size={18} />
    </ActionIcon>
  );
}
