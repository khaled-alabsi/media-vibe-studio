// The box over the picture that a double-click on a text opens: it writes into that text's box of the form. Enter or a
// click elsewhere keeps what was typed, Escape puts the old words back.

import React, {useEffect, useRef, useState} from "react";

import {writeIntoBox} from "./picture_typing.js";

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
  const {rect, fontSize} = target;
  return (
    <input ref={inputRef} className="picture-typing" aria-label="Type on the picture" name="picture-typing" value={value}
           style={{left: rect.left, top: rect.top, width: rect.width, height: rect.height, fontSize}}
           onChange={(event) => type(event.currentTarget.value)} onKeyDown={onKeyDown} onBlur={onClose}
           onClick={(event) => event.stopPropagation()} onPointerDown={(event) => event.stopPropagation()} />
  );
}
