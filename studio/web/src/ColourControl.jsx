// A colour box: a choice among the colours the tool names (the look's own colours, or the chalks), and one more choice,
// "A colour of my own", that opens a colour picker with a box for the #rrggbb value. The value is the name, or the
// #rrggbb text; the pages read either. Every colour field of every tool and of the chalkboard's own form is this box.
import {useRef, useState} from "react";
import {ColorInput, ColorSwatch, NativeSelect, Text} from "@mantine/core";
import {Icon} from "./icons.jsx";
import {nameInput} from "./input_name.js";
import {PRIMARY_HUE, convertHslToHex} from "./theme.js";
import {useUndoMark} from "./undo_mark.js";

export const OWN_COLOUR_PATTERN = /^#[0-9a-fA-F]{6}$/;
export const OWN_COLOUR_CHOICE = "__own__";
const OWN_COLOUR_LABEL = "A colour of my own";
// a swatch's see-through checker pattern is a gradient, and every chalk is opaque, so that part is not drawn
const SWATCH_PARTS = {alphaOverlay: "swatch-alpha"};
const START_OWN_COLOUR = convertHslToHex(PRIMARY_HUE, 60, 44);   // the colour the picker starts on when "A colour of my own" is chosen: the studio's own teal

// Give me the choices of a colour field of a schema (`colour: {name: title}`, in the order the contract lists them), the
// first one "Automatic" (the tool's own pick) for a field that may be left empty.
export function listColourOptions(schema, {isRequired = false, emptyLabel = "Automatic"} = {}) {
  const optionList = Object.entries(schema.colour || {}).map(([value, title]) => ({value, label: String(title)}));
  return isRequired ? optionList : [{value: "", label: emptyLabel}, ...optionList];
}

// `optionList` holds every named choice, the empty one included; `value` is a name, a #rrggbb text or empty. With
// `swatchDict` ({name: colour}, the chalkboard's chalks) the choices are a row of round swatches, the chosen one ringed,
// "A colour of my own" last; an empty choice is a swatch of the colour its label names in brackets ("(white)"), or a
// crossed-out swatch for "Automatic" and "No line".
export function ColourControl({label, ariaLabel, value, optionList, onChange, hint = null, swatchDict = null}) {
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
  // each colour chosen is a step for Undo, and so is one pull in the picker, from its first colour to its last
  const markUndo = useUndoMark();
  const isPullingRef = useRef(false);
  const change = (next) => {
    if (!isPullingRef.current) {
      markUndo(`${String(label).replace(/ \*$/, "")} changed`);
    }
    setSeen(next);
    onChange(next);
  };
  const changeOwn = (next) => {
    setTyped(next);
    if (OWN_COLOUR_PATTERN.test(next)) {
      change(next.toLowerCase());
      isPullingRef.current = true;
    }
  };
  const endOwn = () => { isPullingRef.current = false; };
  if (swatchDict) {
    const chosen = isOwn ? OWN_COLOUR_CHOICE : text;
    const colourOf = (option) => swatchDict[option.value || String(option.label).replace(/[()]/g, "")];
    return (
      <>
        <div className="swatch-field">
          <Text size="sm" fw={500} id={`${nameInput(ariaLabel)}-label`}>{label}</Text>
          <div className="swatch-row" role="radiogroup" aria-label={ariaLabel}>
            {optionList.map((option) => {
              const colour = colourOf(option);
              const name = option.value ? option.label : `${option.label.replace(/[()]/g, "")} (the default)`;
              return (
                <ColorSwatch key={option.value || "default"} component="button" type="button" role="radio" aria-checked={chosen === option.value}
                             aria-label={name} title={name} color={colour || "transparent"} radius="xl" classNames={SWATCH_PARTS}
                             className={colour ? "swatch" : "swatch swatch-none"} data-chosen={chosen === option.value}
                             onClick={() => change(option.value)} />
              );
            })}
            <ColorSwatch component="button" type="button" role="radio" aria-checked={isOwn} aria-label={OWN_COLOUR_LABEL} title={OWN_COLOUR_LABEL}
                         color={isOwn ? text : typed} radius="xl" classNames={SWATCH_PARTS} className="swatch swatch-own" data-chosen={isOwn}
                         onClick={() => change(OWN_COLOUR_PATTERN.test(typed) ? typed : START_OWN_COLOUR)}>
              <Icon name="plus" size={14} />
            </ColorSwatch>
          </div>
        </div>
        {hint}
        {isOwn && (
          <ColorInput label="My colour" aria-label={`${ariaLabel} own colour`} name={nameInput(`${ariaLabel} own colour`)} format="hex" value={typed}
                      onChange={changeOwn} onChangeEnd={endOwn} />
        )}
      </>
    );
  }
  return (
    <>
      <NativeSelect label={label} aria-label={ariaLabel} name={nameInput(ariaLabel)} value={isOwn ? OWN_COLOUR_CHOICE : text}
                    data={[...optionList, {value: OWN_COLOUR_CHOICE, label: OWN_COLOUR_LABEL}]}
                    onChange={(event) => {
                      const picked = event.currentTarget.value;
                      change(picked === OWN_COLOUR_CHOICE ? (OWN_COLOUR_PATTERN.test(typed) ? typed : START_OWN_COLOUR) : picked);
                    }} />
      {hint}
      {isOwn && (
        <ColorInput label="My colour" aria-label={`${ariaLabel} own colour`} name={nameInput(`${ariaLabel} own colour`)} format="hex" value={typed}
                    onChange={changeOwn} onChangeEnd={endOwn} />
      )}
    </>
  );
}
