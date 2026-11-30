// The kind of a ready-made diagram, chosen from a grid of buttons: each shows a small drawing of the kind and its plain name under
// it, so a teacher sees what a "Network of dots and lines" looks like before choosing it. It is a radio group: the chosen
// kind is ringed and carries a tick, an arrow key moves from one kind to the next without changing the diagram (a new kind starts
// the diagram's numbers again, so only a click, a tap, Space or Enter picks), and Home and End reach the first and the last kind.
import {createElement, useRef} from "react";
import {Text, UnstyledButton} from "@mantine/core";
import {DRAWING_HEIGHT, DRAWING_WIDTH, listKindChoices} from "./chart_kind_drawings.js";
import {nameInput} from "./input_name.js";
import {useUndoMark} from "./undo_mark.js";

// Give me the small drawing of one kind, drawn in the colour of the text around it.
function KindDrawing({shapes}) {
  return (
    <svg className="kind-drawing" viewBox={`0 0 ${DRAWING_WIDTH} ${DRAWING_HEIGHT}`} aria-hidden="true" focusable="false">
      {shapes.map(([tag, attributes], place) => createElement(tag, {key: place, ...attributes}))}
    </svg>
  );
}

// `kindList` is the contract's list of kinds, `value` the chosen one and `onPick(kind)` changes the diagram. `ariaLabel` names the
// group for a screen reader and for the tests ("Ready-made diagram 1 kind").
export function ChartKindPicker({label, ariaLabel, value, kindList, onPick}) {
  const markUndo = useUndoMark();
  const buttonRefs = useRef([]);
  const choiceList = listKindChoices(kindList);
  const chosenIndex = Math.max(0, choiceList.findIndex((choice) => choice.kind === value));
  const moveFocus = (index) => buttonRefs.current[(index + choiceList.length) % choiceList.length]?.focus();
  const handleKey = (event, index) => {
    const step = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1}[event.key];
    if (step !== undefined) {
      event.preventDefault();
      moveFocus(index + step);
    } else if (event.key === "Home" || event.key === "End") {
      event.preventDefault();
      moveFocus(event.key === "Home" ? 0 : choiceList.length - 1);
    }
  };
  const pick = (kind) => {
    if (kind !== value) {
      markUndo(`${ariaLabel} changed`);
      onPick(kind);
    }
  };
  const labelId = `${nameInput(ariaLabel)}-label`;
  return (
    <div className="kind-picker">
      <Text size="sm" fw={500} id={labelId}>{label}</Text>
      <div className="kind-picker-grid" role="radiogroup" aria-label={ariaLabel}>
        {choiceList.map((choice, index) => {
          const isChosen = index === chosenIndex;
          return (
            <UnstyledButton key={choice.kind} type="button" role="radio" aria-checked={isChosen} tabIndex={isChosen ? 0 : -1}
                            ref={(element) => { buttonRefs.current[index] = element; }} className="kind-choice" data-chosen={isChosen}
                            onClick={() => pick(choice.kind)} onKeyDown={(event) => handleKey(event, index)}>
              <KindDrawing shapes={choice.shapes} />
              <span className="kind-name">{choice.name}</span>
              {isChosen && (
                <svg className="kind-mark" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false" fill="none"
                     stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M5 12.5l4.5 4.5L19 7.5" />
                </svg>
              )}
            </UnstyledButton>
          );
        })}
      </div>
    </div>
  );
}
