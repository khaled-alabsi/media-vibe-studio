// The bar on the picture for the item a click picked on a desktop: move it, add another beside or under it, remove it.
// Moving presses the item's own buttons in the details, so their rules and Undo are the same; adding makes a new thing
// beside the picked one, unless the list's own Add says it is full.

import React, {useLayoutEffect, useRef, useState} from "react";
import {ActionIcon, Button, Menu, NativeSelect} from "@mantine/core";

import {placeBar} from "./bar_place.js";
import {Icon} from "./icons.jsx";
import {MOTION_MS} from "./theme.js";
import {sayMenuTitle, sayMoment} from "./thing_actions.js";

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

// What the picked thing does in the animation on the screen: a menu of the tool's actions, each with a tick while it names the thing.
// A thing that does nothing in it is there since an earlier one, or comes in with a later one: the button says so.
// `level`: how little room the bar has (see MOST_TIGHT); its label always says the whole sentence.
function HereMenu({name, here, level}) {
  const doesSomething = here.actionList.some((each) => each.isOn) || here.speaker?.isOn || here.stepList.some((each) => each.value !== "");
  const words = sayMoment({...here, doesSomething});
  const shortWords = level < 2 ? words : words.replace("Here since", "Since").replace(" animation", level < MOST_TIGHT ? " animation" : "");
  return (
    <Menu position="bottom" withinPortal transitionProps={{duration: MOTION_MS}} classNames={{dropdown: "item-menu"}}>
      <Menu.Target>
        <Button size="compact-md" variant={doesSomething ? "light" : "default"} leftSection={<Icon name="animation" />}
                aria-label={shortWords === words ? undefined : words} title={`What ${name} does in animation ${here.number}`}>{shortWords}</Button>
      </Menu.Target>
      <Menu.Dropdown onClick={(event) => event.stopPropagation()}>
        <Menu.Label>{sayMenuTitle(name, {...here, doesSomething})}</Menu.Label>
        {here.actionList.map(({action, label, isOn}) => (
          <Menu.Item key={action} aria-label={isOn ? `${label} (on)` : label} leftSection={isOn ? <Icon name="check" /> : <span className="menu-no-tick" />}
                     onClick={() => here.onToggle(action)}>{label}</Menu.Item>
        ))}
        {here.speaker && (
          <Menu.Item aria-label={here.speaker.isOn ? "Says this animation's words (on)" : "Says this animation's words"} leftSection={here.speaker.isOn ? <Icon name="check" /> : <span className="menu-no-tick" />}
                     onClick={here.speaker.onToggle}>Says this animation's words</Menu.Item>
        )}
        {here.stepList.map(({key, title, value, optionList}) => (
          <NativeSelect key={key} className="item-menu-step" label={title} name={`here-${key}`} value={value} onChange={(event) => here.onStep(key, event.currentTarget.value)}
                        data={[{value: "", label: "As before"}, ...optionList]} />
        ))}
        {here.otherList.length > 0 && <Menu.Divider />}
        {here.otherList.length > 0 && <Menu.Label>{here.movedFrom === here.number ? "Move it to" : `Move it from animation ${here.movedFrom} to`}</Menu.Label>}
        {here.otherList.map(({place, words, exchanged}) => (
          <Menu.Item key={place} aria-label={`Move to animation ${place + 1}`} leftSection={<span className="menu-no-tick" />}
                     onClick={() => here.onMoveTo(place)}>Animation {place + 1}{words && <span className="item-menu-words">{words}</span>}
            {exchanged && <span className="item-menu-words">Changes places with “{exchanged}”</span>}</Menu.Item>
        ))}
      </Menu.Dropdown>
    </Menu>
  );
}

// The picked thing changed to another of a list: who stands there, who says the bubble.
// `isAlone`: no name stands before it (a phone's row under the picture), so a colour that is the picked thing itself says whose it is.
// A choice of several (`isMany`: the tasks a task waits for) ticks each one it holds, and a press puts one in or takes it out.
function ChoiceMenu({choice, isAlone}) {
  const isChosen = (option) => (choice.isMany ? choice.value.includes(option.value) : option.value === choice.value);
  const chosenList = choice.optionList.filter(isChosen);
  const [chosen] = choice.isMany ? [{label: chosenList.map(({label}) => label).join(", ") || "nothing"}] : chosenList;
  const shownWords = choice.isMany ? `${choice.title}${chosenList.length === 0 ? "…" : ` ${chosenList.length === 1 ? chosen.label : chosenList.length}`}` : choice.isColour ? `${isAlone ? choice.title : "Colour"}${choice.value === "" ? "" : `: ${chosen?.label ?? choice.value}`}`
    : chosen?.label ?? String(choice.value ?? (isAlone ? choice.title : choice.title.replace(/ of the .+$/, "")));      // the thing's name stands beside it
  return (
    <Menu position="bottom" withinPortal transitionProps={{duration: MOTION_MS}} classNames={{dropdown: "item-menu"}}>
      <Menu.Target>
        <Button size="compact-md" variant="default" aria-label={`${choice.title}: ${chosen?.label ?? choice.value ?? "not chosen"}`} title={choice.title}
                rightSection={<Icon name="choose" />}>{shownWords}</Button>
      </Menu.Target>
      <Menu.Dropdown onClick={(event) => event.stopPropagation()}>
        <Menu.Label>{choice.title}</Menu.Label>
        {choice.optionList.length === 0 && <Menu.Label>There is nothing to choose yet</Menu.Label>}
        {choice.optionList.map(({value, label}) => (
          <Menu.Item key={value} leftSection={isChosen({value}) ? <Icon name="check" /> : <span className="menu-no-tick" />} onClick={() => choice.onChoose(value, label)}>{label}</Menu.Item>
        ))}
      </Menu.Dropdown>
    </Menu>
  );
}

// What can be drawn from the picked thing to the others of its list: a line to another point, a circle through it.
function JoinMenu({name, joins}) {
  return (
    <Menu position="bottom" withinPortal transitionProps={{duration: MOTION_MS}} classNames={{dropdown: "item-menu"}}>
      <Menu.Target>
        <Button size="compact-md" variant="default" title={`Draw something from ${name} to another one`} rightSection={<Icon name="choose" />}>Join</Button>
      </Menu.Target>
      <Menu.Dropdown onClick={(event) => event.stopPropagation()}>
        <Menu.Label>Draw from {name}</Menu.Label>
        {joins.optionList.map(({value, label}) => <Menu.Item key={value} onClick={() => joins.onChoose(value)}>{label}</Menu.Item>)}
      </Menu.Dropdown>
    </Menu>
  );
}

// `whyNot`: why it is off here (a commit follows the one before it); a press says so in the note, as a finger rests on no title.
function MoveButton({icon, words, isIconOnly, isDisabled, whyNot, onStopped, onMove}) {
  const stopped = whyNot ? {"data-disabled": "true", "aria-disabled": "true", title: whyNot, onClick: () => onStopped(whyNot)} : {title: words, onClick: onMove};
  return isIconOnly
    ? <ActionIcon size={30} variant="default" aria-label={words} disabled={isDisabled} {...stopped}><Icon name={icon} /></ActionIcon>
    : <Button size="compact-md" variant="default" leftSection={<Icon name={icon} />} disabled={isDisabled} {...stopped}>{words}</Button>;
}

// One less and one more of what the picked thing counts (an electron of a shell, a bit of a number).
function CountButtons({count}) {
  return [["minus", count.less], ["plus", count.more]].map(([icon, step]) => (
    <ActionIcon key={icon} size={30} variant="default" aria-label={step.words} title={step.whyNot === "" ? step.words : `${step.words}: not possible. ${step.whyNot}`}
                data-disabled={step.whyNot === "" ? undefined : "true"} aria-disabled={step.whyNot === "" ? undefined : "true"} onClick={step.onPress}><Icon name={icon} /></ActionIcon>
  ));
}

// The words of a button in a bar with little room: "Slowest" for "Mark as the slowest", "Picture" for "Change picture".
function sayLastWords(words) {
  const short = words.replace(/^(Mark as|Change)( the)? /, "");
  return short.charAt(0).toUpperCase() + short.slice(1);
}

const STAGE_EDGE_PX = 16;    // the bar keeps 8 px from each side of the stage; the name gives way first
const ONE_ROW_PX = 48;      // the bar's height with its buttons in one row
const MOST_TIGHT = 3;       // 1: the move buttons are arrows and the name is short; 2: "Done" is a tick, and the words are shorter; 3: the animation is its number alone, and a mark its last words
const LEAST_NAME_LETTERS = 11;   // of a long name: "The Capta…" still says which of them is picked, "The…" did not
const ROOM_AROUND_PX = 16;   // above and below the bar together

// On a phone (`isUnder`) the picture is too small to hold it, so it stands as a row under the picture. `roomWidth` is the stage's width on the screen,
// `pixelSize` how many of the frame's pixels one pixel of the screen is.
export function ItemBar({fieldPick, onMoved, titleBottom = 0, itemTop, itemBottom, pixelSize = 0, frameHeight, roomBelow = 0, drawnList = [], isFootTaken = false, roomWidth = Infinity, isUnder = false}) {
  const barRef = useRef(null);
  const [ownHeight, setOwnHeight] = useState(ONE_ROW_PX);
  // the bar covers as little of the drawing as it can: as long as its buttons do not fit into one row, it takes shorter ones (before anything is painted),
  // and only what finds no room then goes on in a second row. Another picked thing, or another width, starts with the words again.
  const contentKey = JSON.stringify([fieldPick.field, fieldPick.name, roomWidth, fieldPick.here?.number, fieldPick.here?.comesIn, fieldPick.choiceList.map((choice) => choice.value), fieldPick.isFull]);
  const [tightness, setTightness] = useState({key: "", level: 0});
  const level = tightness.key === contentKey ? tightness.level : 0;
  useLayoutEffect(() => {
    const height = barRef.current.offsetHeight;
    setOwnHeight(height);
    if (!isUnder && height > ONE_ROW_PX * 1.5 && level < MOST_TIGHT) {
      setTightness({key: contentKey, level: level + 1});
    }
  });
  const barHeight = (ownHeight + ROOM_AROUND_PX) * pixelSize;
  const isNarrow = level > 0;
  const isNameChosen = fieldPick.choiceList.some((choice) => (choice.path === fieldPick.field && !choice.isNamed)
    || choice.optionList.some(({value, label}) => value === choice.value && label === fieldPick.name));      // a host's list says its name already, and so does the kind of a bench
  const [backWords, onWords] = fieldPick.isAcross ? ["Move left", "Move right"] : fieldPick.isUpwards ? ["Move down", "Move up"]
    : fieldPick.isDownwards ? ["Move up", "Move down"] : ["Move earlier", "Move later"];
  const [backIcon, onIcon] = fieldPick.isAcross ? ["left", "right"] : fieldPick.isUpwards ? ["down", "up"] : ["up", "down"];
  const spot = placeBar({titleBottom, itemTop, itemBottom, barHeight, frameHeight, roomBelow, drawnList, isFootTaken});
  const place = fieldPick.isAlone ? null : findPlace(fieldPick.field);
  const canMove = place && !fieldPick.isPair && !fieldPick.orderUnseen;      // where the order is not seen, a move would change nothing on the picture
  const move = (direction) => {
    const goal = direction < 0 ? fieldPick.backPlace : fieldPick.onPlace;
    if (goal !== undefined && goal !== place.index + direction) {      // arrows out of one box that are no neighbours in the list
      fieldPick.onMoveTo(goal);
      return;
    }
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
    fieldPick.under.onAdd();
    takeKeys();
  };
  const addButton = place && !fieldPick.isPair && !fieldPick.isMadeByJoining && <Button key="add" size="compact-md" variant="default" disabled={fieldPick.isFull} title={fieldPick.isFull ? `No more can be added: ${fieldPick.whyFull}` : undefined} onClick={add}>{fieldPick.isFull && level < 2 ? `Add (${fieldPick.whyFull})` : "Add"}</Button>;
  const moveButtons = canMove && [
    <MoveButton key="back" icon={backIcon} words={backWords} isIconOnly={isNarrow} isDisabled={fieldPick.isFirst} whyNot={fieldPick.whyNotBack} onStopped={fieldPick.onStopped} onMove={() => move(-1)} />,
    <MoveButton key="on" icon={onIcon} words={onWords} isIconOnly={isNarrow} isDisabled={fieldPick.isLast} whyNot={fieldPick.whyNotOn} onStopped={fieldPick.onStopped} onMove={() => move(1)} />,
  ];
  return (
    <div ref={barRef} className={isUnder ?"under-item-bar" : "picture-item-bar"} data-narrow={isNarrow ? "true" : undefined} role="toolbar" aria-label={`${fieldPick.name} picked`}
         onClick={(event) => event.stopPropagation()}
         style={isUnder ? undefined
                        : {maxWidth: Number.isFinite(roomWidth) ? roomWidth - STAGE_EDGE_PX : undefined,
                           ...(spot.top === undefined ? {top: "auto", bottom: "calc(8px * var(--inverse-scale))", transformOrigin: "bottom center"}
                                                      : {top: `calc(${spot.top}px + 8px * var(--inverse-scale))`})}}>
      {!isUnder && !isNameChosen && <span className="picture-item-name" style={{minWidth: `max(40px, ${Math.min(fieldPick.name.length, LEAST_NAME_LETTERS) * 0.8}ch)`}} title={fieldPick.name}>{fieldPick.name}</span>}
      {fieldPick.here && (fieldPick.here.actionList.length > 0 || fieldPick.here.speaker || fieldPick.here.stepList.length > 0) && <HereMenu name={fieldPick.name} here={fieldPick.here} level={level} />}
      {place && fieldPick.isPair && <Button size="compact-md" variant="default" onClick={() => move(fieldPick.isFirst ? 1 : -1)}>Swap sides</Button>}
      {fieldPick.count && <CountButtons count={fieldPick.count} />}
      {fieldPick.choiceList.map((choice) => <ChoiceMenu key={choice.path} choice={choice} isAlone={isUnder && choice.path === fieldPick.field} />)}
      {fieldPick.picture && <Button size="compact-md" variant="default" aria-label={fieldPick.picture.words} title={`${fieldPick.picture.words}, also by a double-click on it`}
                                    onClick={fieldPick.picture.onChoose}>{level < 2 ? fieldPick.picture.words : sayLastWords(fieldPick.picture.words)}</Button>}
      {/* the row under a phone's picture scrolls: what is pressed most stands before its edge */}
      {isUnder ? [addButton, moveButtons] : moveButtons}
      {fieldPick.joins && <JoinMenu name={fieldPick.name} joins={fieldPick.joins} />}
      {!isUnder && addButton}
      {fieldPick.mark && (
        <Button size="compact-md" variant={fieldPick.mark.isMarked ? "light" : "default"} disabled={fieldPick.mark.isMarked} title={fieldPick.mark.title} aria-label={fieldPick.mark.words}
                leftSection={fieldPick.mark.isMarked ? <Icon name="check" /> : undefined} onClick={fieldPick.mark.onMark}>{level < MOST_TIGHT ? fieldPick.mark.words : sayLastWords(fieldPick.mark.words)}</Button>
      )}
      {fieldPick.under && <Button size="compact-md" variant="default" disabled={fieldPick.under.isFull} title={fieldPick.under.isFull ? "It holds as many as fit" : undefined} onClick={addUnder}>{fieldPick.under.words}</Button>}
      {fieldPick.onRemove && !fieldPick.isPair && !isUnder && (      /* under a phone's picture, the line above has remove and Done */
        <ActionIcon size={36} variant="default" color="red" aria-label={`Remove ${fieldPick.name}`}
                    title={fieldPick.fewest ? `The list keeps at least ${fieldPick.fewest}` : `Remove ${fieldPick.name}`}
                    data-disabled={fieldPick.fewest ? "true" : undefined} aria-disabled={fieldPick.fewest ? "true" : undefined}
                    onClick={fieldPick.fewest ? fieldPick.onKeptRemove : fieldPick.onRemove}><Icon name="trash" size={20} /></ActionIcon>
      )}
      {fieldPick.fewest > 0 && fieldPick.onRemove && !fieldPick.isPair && !isUnder && <span className="picture-item-least">{fieldPick.fewest} at least</span>}
      {!isUnder && (level < 2 ? <Button size="compact-md" variant="subtle" onClick={fieldPick.onClear}>Done</Button>
        : <ActionIcon size={30} variant="subtle" aria-label="Done" title="Done" onClick={fieldPick.onClear}><Icon name="check" /></ActionIcon>)}
    </div>
  );
}
