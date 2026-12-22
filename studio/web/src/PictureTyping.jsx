// The box over the picture that a double-click on a text opens: it writes into that text's box of the form. Enter or a
// click elsewhere keeps what was typed, Escape puts the old words back.

import React, {useEffect, useLayoutEffect, useRef, useState} from "react";

import {writeTyped} from "./picture_typing.js";
import {readTextCount} from "./text_count.js";

const MOST_SCREEN_FONT_PX = 24;     // a title's own size would show a few letters at a time

// `onNote` gets why the words typed so far were not taken ("" when they were), for the line under the picture.
export function PictureTyping({target, onClose, onNote}) {
  const inputRef = useRef(null);
  const [firstValue] = useState(() => target.box.value);
  const [value, setValue] = useState(firstValue);
  const [height, setHeight] = useState(target.rect.height);
  useEffect(() => {
    inputRef.current.focus({preventScroll: true});
    inputRef.current.select();
  }, []);
  useLayoutEffect(() => {      // words that take a second line make the box taller; it never gets smaller than the text it covers
    const input = inputRef.current;
    input.style.height = "0px";
    input.style.height = `${Math.max(target.rect.height, input.scrollHeight + input.offsetHeight - input.clientHeight)}px`;
    setHeight(input.offsetHeight);
  }, [value, target]);
  const type = (typed) => {
    const next = typed.replace(/\n/g, " ");     // a pasted line break stays one run of words, as in the form's box
    setValue(next);
    onNote(writeTyped(target, next));
  };
  const onKeyDown = (event) => {
    event.stopPropagation();                 // the page's own keys (Delete, arrows, F) wait while words are typed
    if (event.key === "Escape") {
      type(firstValue);
      onClose();
    } else if (event.key === "Enter") {
      event.preventDefault();
      onClose();
    }
  };
  const {box, rect, fontSize} = target;
  const maxLength = box.maxLength > 0 ? box.maxLength : undefined;     // the form box's own limit holds here too
  const count = readTextCount(value.length, maxLength);
  return (
    <>
      <textarea ref={inputRef} className="picture-typing" aria-label="Type on the picture" name="picture-typing" value={value} rows={1}
             maxLength={maxLength} style={{left: rect.left, top: rect.top, width: rect.width,
                                           fontSize: `min(${fontSize}px, calc(${MOST_SCREEN_FONT_PX}px * var(--inverse-scale)))`}}
             onChange={(event) => type(event.currentTarget.value)} onKeyDown={onKeyDown} onBlur={onClose}
             onClick={(event) => event.stopPropagation()} onPointerDown={(event) => event.stopPropagation()} />
      {count && <span className={`picture-typing-count${count.isMarked ? " is-marked" : ""}`}
                      style={{left: rect.left, top: rect.top + height,
                              fontSize: `min(${fontSize * 0.6}px, calc(${MOST_SCREEN_FONT_PX * 0.75}px * var(--inverse-scale)))`}}>{count.text}</span>}
    </>
  );
}
