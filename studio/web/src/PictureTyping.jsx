// The box over the picture that a double-click on a text opens: it writes into that text's box of the form. Enter or a
// click elsewhere keeps what was typed, Escape puts the old words back.

import React, {useEffect, useLayoutEffect, useRef, useState} from "react";

import {emptyTyped, writeTyped} from "./picture_typing.js";
import {SIZE_EVENT, WordSizeButtons, setStars} from "./SizedWords.jsx";
import {readTextCount} from "./text_count.js";
import {fitTyped, followTypedWords, sayCut} from "./word_sizes.js";

const SHORT_LETTERS = 7;            // a number and its point, never a word that may take a second line
const DIGIT_WIDTH_EM = 0.62;
const SIDE_PADDING_PX = 28;         // the box's own padding and border, both sides

// `onClose` gets the sentence that says words were left out, or "".
// `onNote` gets why the words typed so far were not taken ("" when they were), for the line under the picture.
export function PictureTyping({target, onClose, onNote}) {
  const {box, rect, fontSize, clickedWord} = target;
  const inputRef = useRef(null);
  const [firstValue] = useState(() => box.value);
  const [value, setValue] = useState(firstValue || target.ownWords || "");     // an empty box shows the words the tool draws there; they are kept only once typed on
  const [height, setHeight] = useState(rect.height);
  const [isCut, setIsCut] = useState(false);
  const cursorRef = useRef(null);            // where the cursor belongs after letters over the limit were left out
  const sizeDict = box.dataset?.wordSizes ? JSON.parse(box.dataset.wordSizes) : null;       // words this text can draw large or small
  const [starList, setStarList] = useState(() => (sizeDict ? JSON.parse(box.dataset.wordStars) : []));
  useEffect(() => {
    const input = inputRef.current;
    input.focus({preventScroll: true});
    const at = sizeDict && clickedWord ? firstValue.indexOf(clickedWord) : -1;      // the word pressed is the one the size buttons take first
    if (at >= 0) {
      input.setSelectionRange(at, at + clickedWord.length);
    } else {
      input.select();
    }
  }, []);
  useLayoutEffect(() => {      // words that take a second line make the box taller; it never gets smaller than the text it covers
    const input = inputRef.current;
    input.style.height = "0px";
    input.style.height = `${Math.max(rect.height, input.scrollHeight + input.offsetHeight - input.clientHeight)}px`;
    setHeight(input.offsetHeight);
    if (cursorRef.current !== null) {
      input.setSelectionRange(cursorRef.current, cursorRef.current);
      cursorRef.current = null;
    }
  }, [value, target]);
  // the form box's own limit holds here too; for words with sizes it says how many letters are left for the words themselves
  const maxLength = Number(box.dataset?.letters) || (box.maxLength > 0 ? box.maxLength : undefined);
  const type = (typed) => {
    const {text, isCut: isTooLong} = fitTyped(value, typed.replace(/\n/g, " "), maxLength);     // a pasted line break stays one run of words, as in the form's box
    if (isTooLong) {
      cursorRef.current = Math.max(0, (inputRef.current?.selectionEnd ?? typed.length) - (typed.length - text.length));
    }
    setIsCut(isTooLong);
    setStarList((held) => (sizeDict ? followTypedWords(value, held, text) : held));
    setValue(text);
    onNote(writeTyped(target, text));
  };
  const close = () => {
    emptyTyped(target, value);
    onClose(isCut ? sayCut(maxLength) : "");      // the words that were left out are said under the picture too: the box is gone
  };
  const onKeyDown = (event) => {
    event.stopPropagation();                 // the page's own keys (Delete, arrows, F) wait while words are typed
    if (event.key === "Escape") {
      type(firstValue);
      onClose("");
    } else if (event.key === "Enter") {
      event.preventDefault();
      close();
    }
  };
  const count = readTextCount(value.length, maxLength);
  // a number stands in one line: its box grows past the few signs it covers ("16" typed over with "15.9")
  const width = value.length <= SHORT_LETTERS ? Math.max(rect.width, (value.length + 1) * DIGIT_WIDTH_EM * fontSize + SIDE_PADDING_PX) : rect.width;
  return (
    <>
      <textarea ref={inputRef} className="picture-typing" aria-label="Type on the picture" name="picture-typing" value={value} rows={1} placeholder={box.labels?.[0]?.textContent.trim() || undefined}
             style={{left: rect.left, top: rect.top, width, fontSize: `${fontSize}px`}}
             onChange={(event) => type(event.currentTarget.value)} onKeyDown={onKeyDown} onBlur={close}
             onClick={(event) => event.stopPropagation()} onPointerDown={(event) => event.stopPropagation()} />
      {(count || sizeDict) && (
        <div className="picture-typing-foot" style={{left: rect.left, top: rect.top + height}} onClick={(event) => event.stopPropagation()}>
          {count && <span className={`picture-typing-count${count.isMarked ? " is-marked" : ""}`}>{isCut ? sayCut(maxLength) : count.text}</span>}
          {sizeDict && <WordSizeButtons inputRef={inputRef} plain={value} starList={starList} sizeDict={sizeDict}
                                        onSize={(range, stars) => {
                                          setStarList((held) => setStars(value, held, range, stars));
                                          box.dispatchEvent(new CustomEvent(SIZE_EVENT, {detail: {...range, stars}}));
                                        }} />}
        </div>
      )}
    </>
  );
}
