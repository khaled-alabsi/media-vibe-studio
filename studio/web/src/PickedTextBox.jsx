// The box under a phone's picture that writes the picked thing: it says when the words no longer fit, and gives a word its size where the tool
// draws words large and small.

import React, {useState} from "react";
import {TextInput} from "@mantine/core";

import {SizedWordsBox} from "./SizedWords.jsx";
import {TextCount} from "./TextCount.jsx";
import {isNewWord} from "./new_item.js";
import {fitTyped, sayCut} from "./word_sizes.js";

const BOX_LABEL = "Write the picked thing";
const BOX_NAME = "picked-thing-words";

export function PickedTextBox({pickedText, inputRef}) {
  const [isCut, setIsCut] = useState(false);
  const {value, title, maxLength, sizeDict, isFormula, isNew, isNumber, problem, onChange, beside} = pickedText;
  if (sizeDict) {
    return <SizedWordsBox className="stage-text-box" label={title} ariaLabel={BOX_LABEL} name={BOX_NAME} value={value} sizeDict={sizeDict} maxLength={maxLength} onChange={onChange} />;
  }
  const type = (typed) => {
    const fitted = fitTyped(value, typed, maxLength);
    setIsCut(fitted.isCut);
    onChange(fitted.text);
  };
  // the word a new thing starts with is typed over; a tap puts the cursor in it after the focus, so the click selects it again
  const selectNewWord = (event) => {
    if (isNewWord(event.currentTarget.value)) {
      event.currentTarget.select();
    }
  };
  // beside a second box the count stands in the label's line, so both boxes are one height
  const count = maxLength && <TextCount length={value.length} maxLength={maxLength} />;
  const box = (
    <TextInput ref={inputRef} className="stage-text-box" aria-label={BOX_LABEL} name={BOX_NAME}
               placeholder={isFormula ? "Write the formula here, or tap a key below" : "Write it here"}
               value={value} autoFocus={isNew} inputMode={isNumber ? "decimal" : undefined} label={beside ? <span className="field-label-row">{title}{count}</span> : title}
               description={beside ? undefined : count} error={isCut ? sayCut(maxLength) : problem || undefined}
               onFocus={selectNewWord} onClick={selectNewWord} onChange={(event) => type(event.currentTarget.value)} />
  );
  return !beside ? box : (
    <div className="stage-text-pair">
      {box}
      <TextInput className="stage-text-box" name="picked-thing-number" aria-label={beside.title} label={beside.title} inputMode="decimal" value={beside.value}
                 error={beside.problem || undefined} onChange={(event) => beside.onChange(event.currentTarget.value)} />
    </div>
  );
}
