// The square icon buttons of a list item: move up, move down, copy and the red trash that removes it. Each is as tall
// as an input, so a row of them lines up with the fields beside it, and its `title` names what it does when the mouse
// rests on it.
import {ActionIcon} from "@mantine/core";
import {Icon} from "./icons.jsx";

// `label` names what the button does ("Move animation 2 up"): the screen reader, the hover title and the keyboard read it. `whyNot`: why it is off here
// ("“add search box” follows “first page”, so it stays after it"), read from the mouse resting on it.
export function ItemIconButton({icon, label, color, whyNot = "", onClick}) {
  const isOff = whyNot !== "";
  return (
    <ActionIcon className="item-icon-button" size="input-sm" variant="subtle" color={color} aria-label={label} title={isOff ? whyNot : label}
                data-disabled={isOff ? "true" : undefined} aria-disabled={isOff ? "true" : undefined} onClick={isOff ? undefined : onClick}>
      <Icon name={icon} size={18} />
    </ActionIcon>
  );
}

// The red trash button that removes one item (an animation, an action, an item of a list).
export function RemoveButton({label, onClick}) {
  return <ItemIconButton icon="trash" label={label} color="red" onClick={onClick} />;
}
