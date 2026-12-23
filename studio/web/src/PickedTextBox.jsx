// The box under a phone's picture that writes the picked thing: it says when the words no longer fit, and gives a word its size where the tool
// draws words large and small.

import React, {useState} from "react";
import {TextInput} from "@mantine/core";

import {SizedWordsBox} from "./SizedWords.jsx";
import {TextCount} from "./TextCount.jsx";
import {fitTyped, sayCut} from "./word_sizes.js";

const BOX_LABEL = "Write the picked thing";
const BOX_NAME = "picked-thing-words";

export function PickedTextBox({pickedText, inputRef}) {
  const [isCut, setIsCut] = useState(false);
  const {value, title, maxLength, sizeDict, isFormula, isNew, isNumber, problem, onChange} = pickedText;
  if (sizeDict) {
    return <SizedWordsBox className="stage-text-box" label={title} ariaLabel={BOX_LABEL} name={BOX_NAME} value={value} sizeDict={sizeDict} maxLength={maxLength} onChange={onChange} />;
  }
  const type = (typed) => {
    const fitted = fitTyped(value, typed, maxLength);
    setIsCut(fitted.isCut);
    onChange(fitted.text);
  };
  return (
    <TextInput ref={inputRef} className="stage-text-box" aria-label={BOX_LABEL} name={BOX_NAME}
               placeholder={isFormula ? "Write the formula here, or tap a key below" : "Write it here"}
               value={value} autoFocus={isNew} inputMode={isNumber ? "decimal" : undefined} label={title}
               description={maxLength && <TextCount length={value.length} maxLength={maxLength} />} error={isCut ? sayCut(maxLength) : problem || undefined}
               onChange={(event) => type(event.currentTarget.value)} />
  );
}
