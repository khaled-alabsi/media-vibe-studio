// The box for the name of a place on earth: it offers the places whose name starts with what is typed, each with its country, and the chosen one
// sets the pin. Typing a whole name does the same (`followPins` in place_names.js), so nobody looks up a latitude.
import {useEffect, useRef, useState} from "react";
import {Autocomplete, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {nameInput} from "./input_name.js";
import {findPlaceByName, findPlaces, hasPlaces, keepPlaces, putPlace} from "./place_names.js";

const MOST_OFFERED = 6;             // what fits under the box on a phone above the keyboard

let loading = null;                 // the one request of the list, shared by every box and the picture

// Fetch the list of places once; a name moves its pin only after it has come.
export function loadPlaces() {
  loading = loading ?? api.loadPlaceNames().then(keepPlaces).catch(() => { loading = null; });
  return loading;
}

const sayPlace = (place) => (place.country ? `${place.typedName}, ${place.country}` : place.typedName);

// `record` is the place the name belongs to; `onRecord` saves it whole when a place is chosen from the list.
export function PlaceNameField({label, schema, value, record, isRequired, onChange, onRecord}) {
  const [isLoaded, setIsLoaded] = useState(hasPlaces());
  useEffect(() => {
    loadPlaces().then(() => setIsLoaded(hasPlaces()));
  }, []);
  // the list stands open only while this box is typed in: a name typed on the picture changes the box too, and must open nothing over the form
  const [isOffering, setIsOffering] = useState(false);
  const inputRef = useRef(null);
  const text = value ?? "";
  const offeredList = findPlaces(text, MOST_OFFERED);
  const optionList = [...new Set(offeredList.map(sayPlace))];
  const [isTyped, setIsTyped] = useState(false);          // a name that was there already has its pin where it belongs
  const isUnknown = isTyped && isLoaded && text.trim() !== "" && findPlaceByName(text) === null && offeredList.length === 0;
  const choose = (words) => {
    const place = offeredList.find((one) => sayPlace(one) === words);
    if (place) {
      onRecord({...putPlace(record, place), [schema.name_key]: place.typedName.slice(0, schema.maxLength)});
    }
  };
  // Mantine tells of a choice by `onOptionSubmit` and then by `onChange` with the option's words: those are no name to save
  const change = (words) => {
    setIsOffering(document.activeElement === inputRef.current && !optionList.includes(words));
    if (!optionList.includes(words) || words === text) {
      setIsTyped(true);
      onChange(words === "" && !isRequired ? undefined : words);
    }
  };
  return (
    <>
      <Autocomplete label={isRequired ? `${label} *` : label} aria-label={label} name={nameInput(label)} value={text} data={optionList} filter={({options}) => options}
                    maxLength={schema.maxLength} error={isRequired && text === "" ? true : undefined} onChange={change} onOptionSubmit={choose} ref={inputRef}
                    onKeyDown={(event) => { if (event.key === "Enter") { setIsOffering(false); } }}
                    dropdownOpened={isOffering && optionList.length > 0} onDropdownClose={() => setIsOffering(false)} onBlur={() => setIsOffering(false)} />
      {isUnknown && <Text size="xs" c="dimmed" className="field-hint">No place of this name is known, so its pin stays where it is</Text>}
    </>
  );
}
