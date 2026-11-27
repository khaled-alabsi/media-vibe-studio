// A colour box: a choice among the colours the tool names (the look's own colours, or the chalks), and one more choice,
// "A colour of my own", that opens a colour picker with a box for the #rrggbb value. The value is the name, or the
// #rrggbb text; the pages read either. Every colour field of every tool and of the chalkboard's own form is this box.
import {useState} from "react";
import {ColorInput, NativeSelect} from "@mantine/core";
import {nameInput} from "./input_name.js";
import {PRIMARY_HUE, convertHslToHex} from "./theme.js";

export const OWN_COLOUR_PATTERN = /^#[0-9a-fA-F]{6}$/;
export const OWN_COLOUR_CHOICE = "__own__";
const OWN_COLOUR_LABEL = "A colour of my own";
const START_OWN_COLOUR = convertHslToHex(PRIMARY_HUE, 60, 44);   // the colour the picker starts on when "A colour of my own" is chosen: the studio's own teal

// Give me the choices of a colour field of a schema (`colour: {name: title}`, in the order the contract lists them), the
// first one "(none)" for a field that may be left empty.
export function listColourOptions(schema, {isRequired = false, emptyLabel = "(none)"} = {}) {
  const optionList = Object.entries(schema.colour || {}).map(([value, title]) => ({value, label: String(title)}));
  return isRequired ? optionList : [{value: "", label: emptyLabel}, ...optionList];
}

// `optionList` holds every named choice, the empty one included; `value` is a name, a #rrggbb text or empty.
export function ColourControl({label, ariaLabel, value, optionList, onChange, hint = null}) {
  const text = value ?? "";
  const isOwn = OWN_COLOUR_PATTERN.test(text);
  const [typed, setTyped] = useState(isOwn ? text : START_OWN_COLOUR);
  const [seen, setSeen] = useState(text);
  if (text !== seen) {                      // the value was changed from elsewhere (an undo, another scene): the box follows it
    setSeen(text);
    if (isOwn) {
      setTyped(text);
    }
  }
  const change = (next) => {
    setSeen(next);
    onChange(next);
  };
  return (
    <>
      <NativeSelect label={label} aria-label={ariaLabel} name={nameInput(ariaLabel)} value={isOwn ? OWN_COLOUR_CHOICE : text}
                    data={[...optionList, {value: OWN_COLOUR_CHOICE, label: OWN_COLOUR_LABEL}]}
                    onChange={(event) => {
                      const picked = event.currentTarget.value;
                      change(picked === OWN_COLOUR_CHOICE ? typed : picked);
                    }} />
      {hint}
      {isOwn && (
        <ColorInput label="My colour" aria-label={`${ariaLabel} own colour`} name={nameInput(`${ariaLabel} own colour`)} format="hex" value={typed}
                    onChange={(next) => {
                      setTyped(next);
                      if (OWN_COLOUR_PATTERN.test(next)) {
                        change(next.toLowerCase());
                      }
                    }} />
      )}
    </>
  );
}
