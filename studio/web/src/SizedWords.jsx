// A box for words a tool can draw large or small: it shows the words alone, and the buttons under it give the word at the cursor, or the chosen
// words, their size. The content keeps the sizes as stars round the words (word_sizes.js), which nobody sees.

import React, {useEffect, useRef, useState} from "react";
import {Button, Text, TextInput} from "@mantine/core";

import {TextCount} from "./TextCount.jsx";
import {useUndoMark} from "./undo_mark.js";
import {fitTyped, followTypedWords, listChosenWords, readStarred, sayCut, writeStarred} from "./word_sizes.js";

const MOST_NAME_CHARS = 18;                 // so much of the chosen words stands before the buttons
export const SIZE_EVENT = "wordsize";       // the box over the picture asks the form's box for a size: {start, end, stars}

// The words' stars after the chosen ones got `stars`.
export const setStars = (plain, starList, {start, end}, stars) => {
  const chosen = new Set(listChosenWords(plain, start, end));
  return starList.map((held, place) => (chosen.has(place) ? stars : held));
};

// `inputRef` is the box the cursor is in; `onSize({start, end}, stars)` gives the chosen words their size.
export function WordSizeButtons({inputRef, plain, starList, sizeDict, onSize}) {
  const [range, setRange] = useState({start: 0, end: 0});
  useEffect(() => {
    const follow = () => {
      const input = inputRef.current;
      if (input && document.activeElement === input) {
        setRange({start: input.selectionStart ?? 0, end: input.selectionEnd ?? 0});
      }
    };
    follow();
    document.addEventListener("selectionchange", follow);
    return () => document.removeEventListener("selectionchange", follow);
  }, [inputRef, plain]);
  const chosen = listChosenWords(plain, range.start, range.end);
  const wordList = plain.split(/\s+/);
  const name = chosen.map((place) => wordList[place]).join(" ");
  const shownName = name.length > MOST_NAME_CHARS ? `${name.slice(0, MOST_NAME_CHARS)}…` : name;
  const heldSet = new Set(chosen.map((place) => starList[place] ?? ""));
  return (
    <div className="word-sizes" role="group" aria-label="Size of the chosen words" onPointerDown={(event) => event.preventDefault()} onMouseDown={(event) => event.preventDefault()}>
      <span className="word-sizes-name">{name ? `“${shownName}”` : "Put the cursor in a word"}</span>
      {[...Object.entries(sizeDict), ["", "Normal"]].map(([stars, title]) => (
        <Button key={title} size="compact-sm" variant={name && heldSet.size === 1 && heldSet.has(stars) ? "light" : "default"} aria-pressed={Boolean(name) && heldSet.size === 1 && heldSet.has(stars)}
                disabled={!name} onClick={(event) => { event.stopPropagation(); onSize(range, stars); }}>{title}</Button>
      ))}
    </div>
  );
}

// `value` is the text with its stars, as the content holds it; `onChange` gets it back so. `sizeDict` names the stars: {"**": "Large", "*": "Small"}.
export function SizedWordsBox({label, ariaLabel, name, value, sizeDict, maxLength, className, isBad = false, onChange}) {
  const markUndo = useUndoMark();
  const inputRef = useRef(null);
  const [isCut, setIsCut] = useState(false);
  const {plain, starList} = readStarred(String(value ?? ""));
  const room = maxLength > 0 ? maxLength - (String(value ?? "").length - plain.length) : undefined;       // the stars take letters of the content's limit
  const type = (typed) => {
    const fitted = fitTyped(plain, typed, room);
    setIsCut(fitted.isCut);
    onChange(writeStarred(fitted.text, followTypedWords(plain, starList, fitted.text)));
  };
  const size = (range, stars) => {
    const next = writeStarred(plain, setStars(plain, starList, range, stars));
    if (next === value) {
      return;
    }
    if (maxLength > 0 && next.length > maxLength) {
      setIsCut(true);
      return;
    }
    markUndo(`“${listChosenWords(plain, range.start, range.end).map((place) => plain.split(/\s+/)[place]).join(" ")}” made ${(sizeDict[stars] ?? "Normal").toLowerCase()}`);
    onChange(next);
  };
  const sizeRef = useRef(size);
  sizeRef.current = size;
  useEffect(() => {                         // asked for by the box over the picture, which types into this one
    const input = inputRef.current;
    const answer = (event) => sizeRef.current(event.detail, event.detail.stars);
    input.addEventListener(SIZE_EVENT, answer);
    return () => input.removeEventListener(SIZE_EVENT, answer);
  }, []);
  return (
    <div className={className}>
      <TextInput ref={inputRef} label={<span className="field-label-row">{label}<TextCount length={plain.length} maxLength={room} /></span>} aria-label={ariaLabel} name={name} value={plain}
                 error={isBad ? true : undefined} data-word-sizes={JSON.stringify(sizeDict)} data-word-stars={JSON.stringify(starList)} data-letters={room}
                 onChange={(event) => type(event.currentTarget.value)} />
      {isCut && <Text size="xs" c="red" className="field-hint">{sayCut(room)}</Text>}
      <WordSizeButtons inputRef={inputRef} plain={plain} starList={starList} sizeDict={sizeDict} onSize={size} />
    </div>
  );
}
