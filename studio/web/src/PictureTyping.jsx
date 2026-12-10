// The box over the picture that a double-click on a text opens: it writes into that text's box of the form. Enter or a
// click elsewhere keeps what was typed, Escape puts the old words back.

import React, {useEffect, useRef, useState} from "react";

import {writeIntoBox} from "./picture_typing.js";
import {readTextCount} from "./text_count.js";

export function PictureTyping({target, onClose}) {
  const inputRef = useRef(null);
  const [firstValue] = useState(() => target.box.value);
  const [value, setValue] = useState(firstValue);
  useEffect(() => {
    inputRef.current.focus({preventScroll: true});
    inputRef.current.select();
  }, []);
  const type = (next) => {
    setValue(next);
    writeIntoBox(target.box, next);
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
      <input ref={inputRef} className="picture-typing" aria-label="Type on the picture" name="picture-typing" value={value}
             maxLength={maxLength} style={{left: rect.left, top: rect.top, width: rect.width, height: rect.height, fontSize}}
             onChange={(event) => type(event.currentTarget.value)} onKeyDown={onKeyDown} onBlur={onClose}
             onClick={(event) => event.stopPropagation()} onPointerDown={(event) => event.stopPropagation()} />
      {count && <span className={`picture-typing-count${count.isMarked ? " is-marked" : ""}`}
                      style={{left: rect.left, top: rect.top + rect.height, fontSize: fontSize * 0.6}}>{count.text}</span>}
    </>
  );
}
