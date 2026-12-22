// The bar on the picture for the item a click picked on a desktop: move it, add another beside or under it, remove it.
// Moving presses the item's own buttons in the details, so their rules and Undo are the same; adding makes a new thing
// beside the picked one, unless the list's own Add says it is full.

import React from "react";
import {ActionIcon, Button} from "@mantine/core";

import {Icon} from "./icons.jsx";

// An item of a list ("slices.2") has its list ("slices") and its place in it.
function findPlace(field) {
  const parts = field.split(".");
  const index = Number(parts.pop());
  return Number.isInteger(index) ? {list: parts.join("."), index} : null;
}

function findButton(field, ending) {
  const item = document.querySelector(`.panel-details .list-item[data-field-path="${CSS.escape(field)}"]`);
  return item ? item.querySelector(`:scope > .item-buttons button[aria-label$="${ending}"]`) : null;
}

function findAddButton(list) {
  const slot = document.querySelector(`.panel-details [data-field-path="${CSS.escape(list)}"] > * > fieldset, .panel-details [data-field-path="${CSS.escape(list)}"] > fieldset`);
  return slot ? [...slot.querySelectorAll(":scope > button")].find((button) => !button.disabled && button.textContent.trim() === "+ Add") : null;
}

// On a phone (`isUnder`) the picture is too small to hold it, so it stands as a row under the picture.
export function ItemBar({fieldPick, onMoved, titleBottom = 0, itemTop, barHeight = 0, isUnder = false}) {
  const isAtBottom = itemTop !== undefined && itemTop < titleBottom + barHeight;     // under the title it would hide the picked thing
  const place = fieldPick.isAlone ? null : findPlace(fieldPick.field);
  const move = (direction) => {
    const button = findButton(fieldPick.field, direction < 0 ? " up" : " down");
    if (button) {
      button.click();
      onMoved(`${place.list}.${place.index + direction}`);
    }
  };
  const takeKeys = () => document.querySelector(".tool-layer")?.focus({preventScroll: true});     // typing names the new thing
  const add = () => {
    if (findAddButton(place.list)) {      // a full list takes no more, as its own button says
      fieldPick.onAdd();
      takeKeys();
    }
  };
  const addUnder = () => {
    fieldPick.onAddUnder();
    takeKeys();
  };
  return (
    <div className={isUnder ? "under-item-bar" : "picture-item-bar"} role="toolbar" aria-label={`${fieldPick.name} picked`}
         onClick={(event) => event.stopPropagation()}
         style={isUnder ? undefined
                        : isAtBottom ? {top: "auto", bottom: "calc(8px * var(--inverse-scale))", transformOrigin: "bottom center"}
                                     : {top: `calc(${titleBottom}px + 8px * var(--inverse-scale))`}}>
      {!isUnder && <span className="picture-item-name">{fieldPick.name}</span>}
      {place && <Button size="compact-md" variant="default" leftSection={<Icon name="up" />} disabled={fieldPick.isFirst} onClick={() => move(-1)}>Move earlier</Button>}
      {place && <Button size="compact-md" variant="default" leftSection={<Icon name="down" />} disabled={fieldPick.isLast} onClick={() => move(1)}>Move later</Button>}
      {place && <Button size="compact-md" variant="default" disabled={fieldPick.isFull} title={fieldPick.isFull ? "The list is full" : undefined} onClick={add}>{fieldPick.isFull ? "Add (list full)" : "Add"}</Button>}
      {fieldPick.mark && (
        <Button size="compact-md" variant={fieldPick.mark.isMarked ? "light" : "default"} disabled={fieldPick.mark.isMarked} onClick={fieldPick.mark.onMark}>
          {fieldPick.mark.isMarked ? `This is the ${fieldPick.mark.title}` : `Mark as the ${fieldPick.mark.title}`}
        </Button>
      )}
      {fieldPick.onAddUnder && <Button size="compact-md" variant="default" onClick={addUnder}>Add under</Button>}
      {fieldPick.onRemove && !isUnder && (      /* under a phone's picture, the line above has remove and Done */
        <ActionIcon size={36} variant="default" color="red" aria-label={`Remove ${fieldPick.name}`}
                    title={fieldPick.fewest ? `The list keeps at least ${fieldPick.fewest}` : `Remove ${fieldPick.name}`}
                    data-disabled={fieldPick.fewest ? "true" : undefined} aria-disabled={fieldPick.fewest ? "true" : undefined}
                    onClick={fieldPick.fewest ? fieldPick.onKeptRemove : fieldPick.onRemove}><Icon name="trash" size={20} /></ActionIcon>
      )}
      {!isUnder && <Button size="compact-md" variant="subtle" onClick={fieldPick.onClear}>Done</Button>}
    </div>
  );
}
