// A box to type in, laid over a picked word, formula or sentence on the chalkboard, so the teacher fixes "wir" where it
// stands instead of looking for its card (round 21's B11). It lives in the stage's tool layer, which is drawn in frame
// pixels and scaled to the screen by `scale`, so its size and its letters are divided by `scale` to stay readable.
// Enter or a tap elsewhere keeps what was typed; Escape puts the words back as they were.
import {useEffect, useRef} from "react";

const MIN_SCREEN_WIDTH_PX = 220;   // narrow words still get room to type in
const SCREEN_FONT_PX = 16;          // 16 px keeps a phone's browser from zooming in on the box
const SCREEN_HEIGHT_PX = 40;        // a finger's target

// `box` is the picked thing's box in frame pixels on a frame `frameWidth` wide; `value` its words; `onChange(text)` saves
// each change; `firstLetter` is the key that opened the box, which replaces the words; `onStart()` is called once before the first change, to mark one Undo step; `onClose()` ends the editing.
export function BoardTextBox({box, scale, frameWidth, value, name, isFormula, maxLength, firstLetter = "", onStart, onChange, onClose}) {
  const inputRef = useRef(null);
  const firstValueRef = useRef(value);
  const hasStartedRef = useRef(false);
  useEffect(() => {
    inputRef.current?.focus();
    if (firstLetter) {
      write(firstLetter);
    } else {
      inputRef.current?.select();
    }
  }, []);
  const width = Math.min(frameWidth, Math.max(box.width, MIN_SCREEN_WIDTH_PX / scale));
  const left = Math.max(0, Math.min(frameWidth - width, box.left + box.width / 2 - width / 2));
  const height = SCREEN_HEIGHT_PX / scale;
  const top = box.top + box.height / 2 - height / 2;
  const write = (text) => {
    if (!hasStartedRef.current) {
      hasStartedRef.current = true;
      onStart();
    }
    onChange(text);
  };
  const onKeyDown = (event) => {
    event.stopPropagation();   // the stage's own keys (arrows, Delete) stay out of the typing
    if (event.key === "Enter") {
      event.preventDefault();
      onClose();
    } else if (event.key === "Escape") {
      event.preventDefault();
      if (hasStartedRef.current) {
        onChange(firstValueRef.current);
      }
      onClose();
    }
  };
  return (
    <input ref={inputRef} className="board-text-box" data-testid="board-text-box" value={value} maxLength={maxLength}
           aria-label={isFormula ? `Write the formula ${name} on the board` : `Write ${name} on the board`}
           style={{position: "absolute", zIndex: 3, left, top, width, height, fontSize: SCREEN_FONT_PX / scale,
                   padding: `0 ${8 / scale}px`, borderWidth: 2 / scale, borderRadius: 6 / scale, boxSizing: "border-box"}}
           onChange={(event) => write(event.currentTarget.value)} onKeyDown={onKeyDown} onBlur={onClose}
           onPointerDown={(event) => event.stopPropagation()} onTouchStart={(event) => event.stopPropagation()} />
  );
}
