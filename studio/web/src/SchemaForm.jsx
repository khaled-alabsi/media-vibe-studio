// The content form of a scene: built from the tool's data schema (its contract), one field per value, so every tool
// gets its own form with no form written by hand. A value that is one of several kinds, a pair of numbers, a list that
// can be reordered and a map of names each get their own control; a part the form cannot draw is edited as JSON in place.
import {createContext, useContext, useEffect, useId, useMemo, useRef, useState} from "react";
import {Button, Checkbox, NativeSelect, Text, Textarea, TextInput} from "@mantine/core";
import {nameInput} from "./input_name.js";
import {NO_CHOICE_WORDS, NO_THING_WORDS, sayChoice} from "./menu_words.js";
import {MadePictureContext, PictureField} from "./PictureField.jsx";
import {PhotoPlaceField} from "./PhotoPlaceField.jsx";
import {PlaceNameField} from "./PlaceNameField.jsx";
import {canHaveFaces, readKnownFaces} from "./photo_faces.js";
import * as photoPlaces from "./photo_place.js";
import {findPictureAddress, followFileKind, sayPictureName} from "./picture_choice.js";
import {findListLimits, isNamedByItsWords, sayWhyStuck} from "./field_pick.js";
import {sayItemMoved, sayPlainItem} from "./undo_words.js";
import {followItemKeys} from "./item_keys.js";
import {useUndoMark} from "./undo_mark.js";
import {ItemIconButton, RemoveButton} from "./RemoveButton.jsx";
import {ColourControl, listColourOptions} from "./ColourControl.jsx";
import {SizedWordsBox} from "./SizedWords.jsx";
import {TextCount} from "./TextCount.jsx";
import {buildEmptyValue, buildListItem, findOneOfKeys, listFreeItemChoices, sayWhyFull} from "./new_item.js";
import {findStartBetween, listChoicesFrom, listHeldChoices, makeHintLine, sayIdWordOfKey, sayItemByChoices, sayKindName, sayNumberedItem} from "./project_model.js";
import {
  applyMatchingRules, changePairPlace, describeNumberRange, fillMatrix, findGridFill, findLoopFlows, findPlaceNames, findSharedPlaces, fitListsToRules, followPlaces, followItemPlace, followTypedNumbers, listItemChoices,
  findStrayKeys, followShownBoxes, isCopiedList, isNumberOrTextSchema, isNumberOutside, isOverFit, isPairSchema, isRecord, isJsonTextOutdated, isShownForRecord, isTakenOver, isTextOutsideSchema, isTypedDecimalStart, pickFieldsForValue,
  readDefaultOf, readHintOf, readJsonBoxText, readKnownNames, readNumberOrText, resolveNumberLimits,
} from "./schema_rules.js";
import {makeFieldLabel} from "./form_problem.js";
import {cleanDigits, sayCount} from "./counted_things.js";
import {isTimeBox, readTime, sayTime} from "./clock_times.js";
import {listShownFollowed, listUnfollowable} from "./followed_items.js";
import {carryKeyGroup} from "./kind_change.js";
import {carryNumbers, nameKind, nameTypeKind} from "./value_kinds.js";
import {dropStars} from "./word_sizes.js";

// Give me a field's name without the number a list adds to its items: "through 2" gives "through".
function findBaseLabel(label) {
  return label.replace(/ \d+$/, "");
}

// A part the form cannot draw, typed as JSON. A box that may be left out (`isRequired` false: the data sent with a request) starts empty when the
// part is missing, and emptying it takes the part out; a required box says it needs a value instead.
export function JsonField({label, value, isRequired = true, onChange}) {
  const [text, setText] = useState(value === undefined && !isRequired ? "" : JSON.stringify(value ?? null, null, 1));
  const [problem, setProblem] = useState("");
  // a change made elsewhere (a place dragged, added or removed on the picture) shows in the box, unless its text is half typed
  const shown = value === undefined && !isRequired ? "" : JSON.stringify(value ?? null, null, 1);
  if (problem === "" && isJsonTextOutdated(text, value)) {
    setText(shown);
  }
  const onInput = (event) => {
    const typed = event.currentTarget.value;
    setText(typed);
    const read = readJsonBoxText(typed, isRequired);
    setProblem(read.problem ?? "");
    if (read.problem === undefined) {
      onChange(read.isLeftOut ? undefined : read.value);
    }
  };
  return (
    <Textarea classNames={{input: "json-input"}} label={<>{label} <Text span size="xs" c="dimmed">JSON</Text></>}
              aria-label={`${label} as JSON`} name={nameInput(`${label} json`)} rows={6} value={text} onChange={onInput} error={problem || undefined} />
  );
}

// A number typed into a box: what is being typed stays as typed ("-", "2.") until it is a number, and the value only
// changes when it is one. A box with a least or a greatest number turns red outside them; `range` ("1 to 36") is the words
// for them, shown beside the label. `exclusiveMin` is a number the box's value must be more than, `isOver` that the value runs
// past the place it stands in (a task past the end of the timeline), `mayBeEmpty` that the number may be left out.
export function NumberBox({label, ariaLabel, value, step, min, max, exclusiveMin, isOver = false, mayBeEmpty = false, range = "", placeholder = "", onChange}) {
  const [typed, setTyped] = useState(value === undefined || value === null ? "" : String(value));
  const shown = value === undefined || value === null ? "" : String(value);
  const [lastValue, setLastValue] = useState(value);
  if (lastValue !== value) {      // the number changed: by this box, or from outside (Undo, a pull on the picture). A "0" on its way to "0.6" changes none
    setLastValue(value);
    if (shown === "" ? typed !== "" : Number(typed) !== value && typed !== shown) {
      setTyped(shown);
    }
  }
  const isNotNumber = shown !== "" && typeof value !== "number";     // a text where a number is wanted (a clock's "09:00" turned into a countdown)
  const isOutside = isNumberOutside({minimum: min, maximum: max, exclusiveMinimum: exclusiveMin}, value) || isNotNumber || isOver;
  const labelNode = range === "" ? label : (
    <span className="field-label-row">{label}
      <Text span size="xs" c={isOutside ? "red" : "dimmed"} fw={isOutside ? 700 : 400}>{range}</Text>
    </span>
  );
  return (
    <TextInput type="number" inputMode="decimal" label={labelNode} aria-label={ariaLabel} name={nameInput(ariaLabel)} value={typed} step={step} min={min} max={max}
               placeholder={placeholder === "" ? undefined : placeholder} error={isOutside ? true : undefined} data-may-be-empty={mayBeEmpty ? "yes" : undefined}
               onFocus={(event) => event.currentTarget.select()}    // a number typed replaces the old one ("-12" then 5.5 is 5.5, not -125.5)
               onChange={(event) => {
                 const text = event.currentTarget.value;
                 setTyped(text);
                 if (text === "" && event.currentTarget.validity.badInput) {
                   // a number half typed ("5." or "-") reads as empty: the value waits, so a pair does not refill its least number
                 } else if (text === "") {
                   onChange(undefined);
                 } else if (isTypedDecimalStart(text, {minimum: min, exclusiveMinimum: exclusiveMin})) {
                   // "0" of "0.6" in a box whose least is 0.05: the value waits for the next character
                 } else if (Number.isFinite(Number(text))) {
                   onChange(Number(text));
                 }
               }}
               onBlur={(event) => {
                 const text = event.currentTarget.value;
                 if (text !== "" && isTypedDecimalStart(text, {minimum: min, exclusiveMinimum: exclusiveMin})) {
                   onChange(Number(text));      // left as typed: the box shows red like any number outside
                 }
               }} />
  );
}

// The box of a time the picture writes as minutes and seconds: "5:00" typed there is 300 seconds, a bare "90" is 90. What is half typed ("5:") waits and shows
// red, and a text that is no time goes back to the time held once the box is left.
export function TimeBox({label, ariaLabel, value, placeholder = "", onChange}) {
  const shown = typeof value === "number" ? sayTime(value) : value === undefined || value === null ? "" : String(value);
  const [typed, setTyped] = useState(shown);
  const [lastValue, setLastValue] = useState(value);
  if (lastValue !== value) {      // changed by this box, or from outside (Undo, a pull on the picture)
    setLastValue(value);
    if (readTime(typed) !== (value ?? null)) {
      setTyped(shown);
    }
  }
  const [isFocused, setIsFocused] = useState(false);
  const isWrong = isFocused && typed.trim() !== "" && readTime(typed) === null;
  return (
    <TextInput label={label} aria-label={ariaLabel} name={nameInput(ariaLabel)} value={isFocused ? typed : shown} placeholder={placeholder === "" ? undefined : placeholder} autoComplete="off"
               error={isWrong || typeof value !== "number" ? true : undefined} data-takes-time="yes"
               onFocus={(event) => { setIsFocused(true); event.currentTarget.select(); }}
               onChange={(event) => {
                 const text = event.currentTarget.value;
                 setTyped(text);
                 const seconds = readTime(text);
                 if (seconds !== null || text.trim() === "") {
                   onChange(seconds ?? undefined);
                 }
               }}
               onBlur={() => { setIsFocused(false); setTyped(shown); }} />
  );
}

// The first sentence of a field's help in the contract, as one quiet line under its box; red while the box's text breaks
// what the line says.
export function FieldHint({description, isRed = false}) {
  const line = makeHintLine(description);
  return line ? <Text size="xs" c={isRed ? "red" : "dimmed"} className="field-hint">{line}</Text> : null;
}

// The whole content and the schema it is written to, for a box that must name another part of the content: an arrow's end is a
// box of the chart, a task's wait is another task, a number must fit inside the timeline.
// `animationList` is the scene's animations, which say what photo a spot stands on; `animationCount` how many there are, for a number that names one of
// them (`animation_number`).
// `frame` is the picture's size [width, height] (the project's resolution), for a number that must stay inside it (`frame_range`).
export const ContentContext = createContext({schema: undefined, data: undefined, animationCount: undefined, frame: undefined});

// The place of the field being drawn in the scene's data ("nodes.2.label"; "" for the whole content). Each item and box of the form is marked with
// it (`data-field-path`), so a tap on a thing a tool's page drew and marked with the same place opens that item and puts the cursor in its text.
const FieldPathContext = createContext("");
function joinFieldPath(path, key) {
  return path === "" ? String(key) : `${path}.${key}`;
}

// A box that names another part of the content (`choose_from: "nodes[].id"`): a choice of that list's ids, each shown by its
// text. The value stays the id. A value the list no longer holds stays chosen, marked red, so a change of the list does not
// change it unseen. A box that may be left empty offers "None".
function ChoiceField({label, name, schema, value, isRequired, onChange}) {
  const {schema: dataSchema, data} = useContext(ContentContext);
  const choiceList = listChoicesFrom(dataSchema, data, schema.choose_from);
  const isHeld = choiceList.some((choice) => choice.id === value);
  const isLost = !isHeld && value !== undefined && value !== "";
  const optionList = [...(isHeld ? [] : [{value: value ?? "", label: isLost ? `${value} (not in the list)` : "(choose)"}]),
                      ...(!isRequired && isHeld ? [{value: "", label: NO_THING_WORDS}] : []),
                      ...choiceList.filter((choice) => !(schema.exclude_choices || []).includes(String(choice.id))).map((choice) => ({value: choice.id, label: choice.label}))];
  return (
    <>
      <NativeSelect label={name} aria-label={label} name={nameInput(label)} value={value ?? ""} data={optionList} error={isLost ? true : undefined}
                    onChange={(event) => onChange(event.currentTarget.value)} />
      <FieldHint description={schema.hint ?? schema.description} isRed={isLost} />
    </>
  );
}

const NO_MADE_PICTURES = {folder: "", pictureList: []};

// `isStarred` (by default `isRequired`) puts the star on the label: a value of a list the content may leave out must hold a
// value while the list is there, yet is not starred (geometry's four numbers of the visible plane)
function PrimitiveField({label, shownLabel, fieldKey, schema, value, isRequired, isStarred = isRequired, record, onChange}) {
  const contentContext = useContext(ContentContext);
  const knownNames = useContext(KnownNamesContext);
  const name = `${shownLabel ?? label}${isStarred ? " *" : ""}`;
  if (schema.choose_from && schema.type === "string") {
    return <ChoiceField label={label} name={name} schema={schema} value={value} isRequired={isRequired} onChange={onChange} />;
  }
  if (Array.isArray(schema.prefix_choices) && schema.type === "string") {
    return <PictureField label={label} name={name} schema={schema} value={value} isRequired={isRequired} knownNames={knownNames}
                         hint={<FieldHint description={schema.hint ?? schema.description} />} onChange={onChange} />;
  }
  if (typeof schema.index_of === "string" && schema.type === "integer" && Array.isArray((record || {})[schema.index_of])) {
    return <ItemPlaceField label={label} name={name} schema={schema} value={value} itemList={record[schema.index_of]} onChange={onChange} />;
  }
  const isTextBad = schema.type === "string" && !schema.enum && isTextOutsideSchema(schema, value, isRequired);
  const isOver = isOverFit(schema, value, record, contentContext.data);
  const hint = <FieldHint description={readHintOf(schema, value, isRequired)} isRed={isTextBad || isOver} />;     // a choice with a sentence for each option shows the chosen one's
  if (schema.type === "string" && isRecord(schema.colour)) {      // a colour: a name the look has, or one of the teacher's own
    return (
      // with the look's colours, a row of swatches of the colours the drawing uses; an empty choice is the tool's own pick
      <ColourControl label={name} ariaLabel={label} value={value}
                     optionList={listColourOptions(schema, {isRequired})}
                     swatchDict={contentContext.lookColours || null} hint={hint} onChange={onChange} />
    );
  }
  if (schema.enum) {
    // `held_by` names a list of the content: a fixed choice is offered only while that list holds it (a hologram floats to a host
    // who is in the studio), beside the names no list holds (the middle, the camera) and the one chosen now
    const heldList = typeof schema.held_by === "string" ? listHeldChoices(contentContext.schema, contentContext.data, schema) : schema.enum;
    const offeredList = schema.enum.filter((option) => heldList.includes(option) || option === value);
    const optionList = offeredList.map((option) => ({value: String(option), label: sayChoice(schema, option)}));
    const hasStart = typeof schema.default === "string" && schema.enum.map(String).includes(schema.default);     // a choice with a start (a move) has no empty choice: it is always one of its kinds
    return (
      <>
        <NativeSelect label={name} aria-label={label} name={nameInput(label)} value={value ?? (hasStart ? schema.default : "")}
                      error={schema.without_piece?.includes(value) ? "The drawing has no such piece. Choose one of its pieces." : undefined}
                      onChange={(event) => onChange(event.currentTarget.value)}
                      data={isRequired || hasStart ? optionList : [{value: "", label: NO_CHOICE_WORDS}, ...optionList]} />
        {hint}
      </>
    );
  }
  if (schema.type === "boolean") {
    return (
      <>
        <Checkbox label={name} aria-label={label} name={nameInput(label)} checked={Boolean(value ?? schema.default ?? false)}
                  onChange={(event) => onChange(event.currentTarget.checked)} />
        {hint}
      </>
    );
  }
  if (isTimeBox(schema)) {
    return (
      <>
        <TimeBox label={name} ariaLabel={label} value={value} onChange={onChange} />
        {hint}
      </>
    );
  }
  if (schema.type === "number" || schema.type === "integer") {
    const limited = resolveNumberLimits(schema, contentContext.data, contentContext.animationCount, contentContext.frame, record);     // a bucket stays below the table's buckets, an animation is one of the scene's, a place stays inside the picture
    return (
      <>
        <NumberBox label={name} ariaLabel={label} value={value} step={schema.type === "integer" ? 1 : "any"}
                   min={limited.minimum} max={limited.maximum} exclusiveMin={limited.exclusiveMinimum} isOver={isOver} mayBeEmpty={!isRequired}
                   range={describeNumberRange(limited)} placeholder={readDefaultOf(schema)} onChange={onChange} />
        {hint}
      </>
    );
  }
  if (isRecord(schema.word_sizes)) {      // words the tool can draw large or small: chosen with buttons, never typed as stars
    return (
      <>
        <SizedWordsBox label={name} ariaLabel={label} name={nameInput(label)} value={value} sizeDict={schema.word_sizes} maxLength={schema.maxLength}
                       isBad={isTextBad} onChange={onChange} />
        {isTextBad && hint}
      </>
    );
  }
  // a box whose value starts with a word the code needs (`value_prefix`: `object:` before the words of a thing) shows and takes only the words
  // that follow; a value that does not start with it (an address typed before) is shown whole and stays as typed
  const prefix = typeof schema.value_prefix === "string" ? schema.value_prefix : "";
  const isPrefixed = prefix !== "" && (value === undefined || value === "" || String(value).startsWith(prefix));
  const shownText = isPrefixed ? String(value ?? "").slice(prefix.length) : value;
  const length = (shownText || "").length;
  const nameList = readKnownNames(knownNames, schema.names_from);
  const isUnknownName = nameList !== undefined && schema.names_from.is_checked === true && length > 0 && !nameList.hasName(shownText);
  const labelNode = (
    <span className="field-label-row">{name}
      <TextCount length={length} maxLength={schema.maxLength} />
    </span>
  );
  return (
    <>
      <SuggestedTextBox label={label} fieldKey={fieldKey} labelNode={labelNode} value={shownText} maxLength={schema.maxLength}
                        suggestionList={nameList === undefined ? undefined : nameList.names}
                        isBad={isTextBad || isUnknownName} onChange={(text) => onChange(isPrefixed && text !== "" ? `${prefix}${text}` : cleanDigits(schema, text))} />
      {isUnknownName ? <Text size="xs" c="red" className="field-hint">{schema.names_from.unknown}</Text> : hint}
    </>
  );
}

// A number that is the place of one of another list's items (`index_of`: a quiz's right answer is the answer's place, counted from 0): a choice of
// the items' own words, saved as the place. A place no item has (an answer removed by hand) shows as such and is red until one is chosen.
function ItemPlaceField({label, name, schema, value, itemList, onChange}) {
  const optionList = listItemChoices(itemList, "answer");
  const isOut = typeof value === "number" && (value < 0 || value >= itemList.length);
  const noneOption = value === undefined || isOut ? [{value: "", label: isOut ? "(not one of the answers)" : "(choose one)"}] : [];
  return (
    <>
      <NativeSelect label={name} aria-label={label} name={nameInput(label)} value={isOut || value === undefined ? "" : String(value)} error={isOut ? true : undefined}
                    data={[...noneOption, ...optionList]} onChange={(event) => onChange(event.currentTarget.value === "" ? undefined : Number(event.currentTarget.value))} />
      {isOut && <Text size="xs" c="red" className="field-hint">Choose which of the answers is right</Text>}
      {!isOut && typeof schema.description === "string" && <FieldHint description={schema.description} />}
    </>
  );
}

// What the page can suggest for a text box, by the box's name: {through: ["A", "B"]}. A box with suggestions lets the
// writer pick one from the browser's list or type another.
export const SuggestionContext = createContext({});

// The names the server knows for the boxes that take one of a long list (`names_from`): {countries: {names: [...], isCaseSensitive: true}}.
export const KnownNamesContext = createContext({});

// The word the tool's contract uses for what each list of the content holds, by the list's key ({phrases: "phrase"}):
// a new item of such a list gets a free id made from it.
export const ListIdWordContext = createContext({});

// The data of the tool's own example, which gives a new list item the text it starts with, by the list's key.
export const ExampleDataContext = createContext({});

// The suggestions are named by the field's key in the contract (`through`), not by the title the box shows.
function SuggestedTextBox({label, fieldKey, labelNode, value, maxLength, isBad, suggestionList: ownList, onChange}) {
  const suggestionDict = useContext(SuggestionContext);
  const suggestionList = ownList || suggestionDict[fieldKey] || suggestionDict[findBaseLabel(label)] || [];
  const listId = useId();
  return (
    <>
      <TextInput label={labelNode} aria-label={label} name={nameInput(label)} value={value ?? ""} maxLength={maxLength} list={suggestionList.length ? listId : undefined}
                 error={isBad ? true : undefined} onChange={(event) => onChange(event.currentTarget.value)} />
      {suggestionList.length > 0 && <datalist id={listId}>{suggestionList.map((name) => <option key={name} value={name} />)}</datalist>}
    </>
  );
}

// A field that may be left out (a range the board works out itself): a box to set it, and the field once it is set.
export function OptionalField({label, isSet, onToggle, children}) {
  const shownLabel = /^[A-Z][a-z]/.test(label) ? label.charAt(0).toLowerCase() + label.slice(1) : label;      // "Set part of the recording", one sentence
  return (
    <div className="optional-field">
      <Checkbox label={`Set ${shownLabel}`} aria-label={`Set ${label}`} name={nameInput(`set ${label}`)} checked={isSet} onChange={(event) => onToggle(event.currentTarget.checked)} />
      {isSet && children}
    </div>
  );
}

// A number or a word in one box (a cell holds 2, 2.5 or "x"): a number typed is kept as a number, a decimal too where the
// field takes numbers, not only whole ones. What is being typed stays as typed ("2.0" on the way to "2.05") while it reads as
// the value the field holds.
function NumberOrTextField({label, shownLabel, schema, value, onChange}) {
  const [typed, setTyped] = useState(null);
  const isDecimalAllowed = schema.type.includes("number");
  const isTypedCurrent = typed !== null && readNumberOrText(typed, isDecimalAllowed) === value;
  const shown = isRecord(value) ? "" : String(value ?? "");        // an object here is a leftover of an earlier fault: an empty box
  return (
    <TextInput label={shownLabel ?? label} aria-label={label} name={nameInput(label)} value={isTypedCurrent ? typed : shown}
               onChange={(event) => {
                 const text = event.currentTarget.value;
                 setTyped(text);
                 onChange(readNumberOrText(text, isDecimalAllowed));
               }} />
  );
}

// The names of the boxes of a short list of numbers, by what the list is.
const RANGE_NAME_SET = new Set(["x", "y", "z", "interval", "shade"]);
const RANGE_BOX_NAMES = ["from", "to"];
const COORDINATE_BOX_NAMES = ["x", "y", "z"];
const MAX_TUPLE_LENGTH = 3;

function isTupleSchema(schema) {
  const items = schema.items || {};
  return (items.type === "number" || items.type === "integer") && schema.minItems !== undefined
    && (schema.maxItems || 0) >= schema.minItems && (schema.maxItems || 0) <= MAX_TUPLE_LENGTH;
}

// A short list of numbers in one row of boxes: a point [x, y], a range [from, to]. A list that may hold a third number
// (z) offers it with a button.
function TupleField({label, schema, value, onChange}) {
  const markUndo = useUndoMark();
  const numberList = Array.isArray(value) ? value : [];
  const nameList = RANGE_NAME_SET.has(findBaseLabel(label)) && schema.maxItems === 2 ? RANGE_BOX_NAMES : COORDINATE_BOX_NAMES;
  const shownCount = Math.max(schema.minItems, numberList.length);
  const changeNumber = (index, number) => {
    const next = [...numberList];
    while (next.length < shownCount) {
      next.push(0);
    }
    next[index] = number ?? 0;
    onChange(next);
  };
  return (
    <fieldset className="field-tuple">
      <legend>{label}</legend>
      <div className="tuple-row">
        {Array.from({length: shownCount}, (_, index) => (
          <NumberBox key={index} label={nameList[index]} ariaLabel={`${label} ${nameList[index]}`} value={numberList[index] ?? 0}
                     step="any" onChange={(number) => changeNumber(index, number)} />
        ))}
        {shownCount < schema.maxItems && (
          <Button size="compact-sm" variant="default" aria-label={`Add ${nameList[shownCount]} to ${label}`}
                  onClick={() => { markUndo(`${nameList[shownCount]} added`); onChange([...numberList, 0]); }}>+ {nameList[shownCount]}</Button>
        )}
        {shownCount > schema.minItems && (
          <RemoveButton label={`Remove ${nameList[shownCount - 1]} from ${label}`}
                        onClick={() => { markUndo("Item removed"); onChange(numberList.slice(0, -1)); }} />
        )}
      </div>
    </fieldset>
  );
}

// A pair whose places each have their own kind (`prefixItems`: a key as text or a number, then the bucket as a whole number): one row of
// boxes, each named by its place's title and built from its own place's schema, so a number is a number and nothing swaps places.
// A pair the content may leave out (`isRequired` false) is left out once both its boxes are emptied.
function PairField({label, schema, value, isRequired, isStarred, onChange}) {
  const [emptiedList, setEmptiedList] = useState([]);
  const pairPath = useContext(FieldPathContext);
  const placeList = schema.prefixItems;
  const held = Array.isArray(value) ? value : [];
  const changePlace = (index, next) => {
    const emptyValueList = placeList.map(buildEmptyValue);
    const changed = changePairPlace({held, emptiedList, index, next, emptyValueList});
    setEmptiedList(changed.emptiedList);
    onChange(changed.value ?? (isRequired ? emptyValueList : undefined));
  };
  return (
    <fieldset className="field-tuple">
      <legend>{label}</legend>
      <div className="tuple-row">
        {placeList.map((place, index) => (
          <div className="field-slot" key={index} data-field-path={joinFieldPath(pairPath, String(index))}>
            <SchemaField label={`${label} ${place.title || index + 1}`} shownLabel={place.title || String(index + 1)} schema={place}
                         value={held[index]} isRequired={true} isStarred={isStarred} onChange={(next) => changePlace(index, next)} />
          </div>
        ))}
      </div>
      {typeof schema.hint === "string" && <FieldHint description={schema.hint} />}
    </fieldset>
  );
}

// A list of numbers that is a grid of two lists of the content (`grid_of: {rows: "rows", columns: "columns"}`): one group for each row,
// titled by the row's name, with one box for each column, named by the column's name. A cell the numbers lack shows empty and is filled
// by the first change with what an empty cell of this grid holds (`findGridFill`).
function GridField({label, schema, value, onChange}) {
  const {data} = useContext(ContentContext);
  const gridPath = useContext(FieldPathContext);
  const nameListOf = (key) => (Array.isArray((data || {})[key]) ? data[key] : []);
  const rowNameList = nameListOf(schema.grid_of.rows);
  const columnNameList = nameListOf(schema.grid_of.columns);
  const rowList = Array.isArray(value) ? value : [];
  const empty = findGridFill(schema);
  const changeCell = (rowIndex, columnIndex, number) => onChange(rowNameList.map((_, row) => columnNameList.map((__, column) => {
    const held = Array.isArray(rowList[row]) ? rowList[row][column] : undefined;
    return row === rowIndex && column === columnIndex ? number ?? empty : held ?? empty;
  })));
  return (
    <fieldset className="field-object">
      <legend>{label}</legend>
      {rowNameList.map((rowName, row) => (
        <fieldset className="field-tuple" key={row}>
          <legend>{String(rowName) || `Row ${row + 1}`}</legend>
          <div className="tuple-row">
            {columnNameList.map((columnName, column) => (
              <div className="field-slot" key={column} data-field-path={joinFieldPath(gridPath, `${row}.${column}`)}>
                <NumberBox label={String(columnName) || `Column ${column + 1}`} ariaLabel={`${label} ${rowName}, ${columnName}`}
                           value={Array.isArray(rowList[row]) ? rowList[row][column] ?? undefined : undefined} step="any" mayBeEmpty={empty === null}
                           onChange={(number) => changeCell(row, column, number)} />
              </div>
            ))}
          </div>
        </fieldset>
      ))}
    </fieldset>
  );
}

// A square matrix, a box for each number in rows as it is written; its size follows the kind of the content (`matrix_by: {"2d": 2, "3d": 3}`).
function MatrixField({label, schema, value, onChange}) {
  const {data, schema: contentSchema} = useContext(ContentContext);
  const matrixPath = useContext(FieldPathContext);
  const size = schema.matrix_by[(data || {})[contentSchema?.kind_field ?? "kind"]] ?? Object.values(schema.matrix_by)[0];
  const rowList = fillMatrix(value, size);
  const changeCell = (rowIndex, columnIndex, number) => onChange(rowList.map((row, r) => row.map((held, c) => (r === rowIndex && c === columnIndex ? number ?? 0 : held))));
  return (
    <fieldset className="field-tuple">
      <legend>{label}</legend>
      {rowList.map((row, r) => (
        <div className="matrix-row" key={r}>
          {row.map((held, c) => (
            <div className="field-slot" key={c} data-field-path={joinFieldPath(matrixPath, `${r}.${c}`)}>
              <NumberBox label={`Row ${r + 1}, column ${c + 1}`} ariaLabel={`${label}, row ${r + 1}, column ${c + 1}`} value={held} step="any"
                         onChange={(number) => changeCell(r, c, number)} />
            </div>
          ))}
        </div>
      ))}
    </fieldset>
  );
}

const NO_ITEMS = [];    // a list the scene leaves out: the same empty list at every drawing

function ListField({label, fieldKey, schema: listSchema, value, isRequired = true, onChange, newItem, idWord, exampleList, record}) {
  const markUndo = useUndoMark();
  const listPath = useContext(FieldPathContext);
  const contentContext = useContext(ContentContext);
  // what a commit follows is chosen from the ones before it, each once; its box shows every line the picture draws
  const followedIdList = useMemo(() => listShownFollowed(contentContext.schema, contentContext.data, listPath), [contentContext.schema, contentContext.data, listPath]);      // one list while the content stays, as the cards' keys follow it
  const lateIdList = listUnfollowable(contentContext.schema, contentContext.data, listPath);
  const schema = lateIdList === undefined ? listSchema : {...listSchema, uniqueItems: true, items: {...listSchema.items, exclude_choices: lateIdList}};
  const idWordByList = useContext(ListIdWordContext);
  const itemList = followedIdList ?? (Array.isArray(value) ? value : NO_ITEMS);
  const [heldKeys, setHeldKeys] = useState(null);
  const cardKeys = followItemKeys(heldKeys, itemList);
  if (cardKeys !== heldKeys) {
    setHeldKeys(cardKeys);
  }
  const itemSchema = schema.items || {};
  const freeChoiceList = listFreeItemChoices(schema, itemList, contentContext.schema, contentContext.data);      // the words or the ids a list that may not repeat does not hold yet
  // each item of such a list offers the choices it does not hold yet and its own, so no two items name the same one
  const itemSchemaAt = (index) => (freeChoiceList !== undefined && itemSchema.choose_from !== undefined
    ? {...itemSchema, exclude_choices: [...(itemSchema.exclude_choices || []), ...itemList.filter((_, place) => place !== index && itemList[place] !== itemList[index]).map(String)]} : itemSchema);
  const followableList = lateIdList === undefined ? undefined : freeChoiceList.filter((id) => !lateIdList.includes(String(id)));
  const buildNewItem = () => (newItem ? newItem()
    : followableList !== undefined ? followableList.at(-1)      // a merge brings in the commit made last before it
    : buildListItem({listSchema: schema, itemList, exampleList, idWord: idWord ?? idWordByList[fieldKey] ?? sayIdWordOfKey(fieldKey), record,
                     faceList: fieldKey === "faces" && canHaveFaces(contentContext.data?.src) ? readKnownFaces(contentContext.data.src, madeFolder) : undefined,
                     dataSchema: contentContext.schema, data: contentContext.data, frame: contentContext.frame}));
  const whyFull = followableList?.length === 0 ? "nothing else stands before it" : sayWhyFull(schema, itemList, contentContext.schema, contentContext.data);
  const canAdd = whyFull === "";
  const canRemove = itemList.length > (schema.minItems || 0) || Array.isArray(schema.takes_over);      // one photo left goes back to the box it came from
  // `edit` tells what the change was (an item added, removed, moved), for a list that other lists of the content follow (a grid's rows)
  const changeItem = (index, item) => onChange(itemList.map((old, place) => (place === index ? item : old)));
  const moveItem = (index, direction) => {
    const isPair = schema.minItems === 2 && schema.maxItems === 2;
    const limits = contentContext.schema ? findListLimits(contentContext.schema, contentContext.data, joinFieldPath(listPath, index), contentContext.frame) : {};
    markUndo(isPair ? `Swapped ${nameOfItem(0)} and ${nameOfItem(1)}` : sayItemMoved(nameOfItem(index), direction, limits));   // each move is a step of its own
    const moved = [...itemList];
    [moved[index], moved[index + direction]] = [moved[index + direction], moved[index]];
    onChange(moved, {kind: "move", index, direction});
  };
  const sharedList = isRecord(schema.distinct) ? findSharedPlaces(itemList, schema.distinct) : [];
  const shownKey = typeof schema.shown_text === "string" ? schema.shown_text : undefined;
  // an item's words: its own when the list shows its items by a text, else the words of the items it names ("Salary → Rent")
  // an item shown by its picture is called by the name the file had, never by the name it has in the project
  const {pictureList, folder: madeFolder} = useContext(MadePictureContext);
  const shownSchema = (itemSchema.properties || {})[shownKey];
  const sayShown = (shown) => (Array.isArray(shownSchema?.prefix_choices) ? sayPictureName(shownSchema, shown, pictureList) : dropStars(String(shown)));
  const wordsOfItem = (index) => (sayKindName(schema.kind_names, itemList[index]) ? sayKindName(schema.kind_names, itemList[index])
    : schema.item_name && isRecord(itemList[index]) ? sayNumberedItem(schema.item_name, itemList[index], index, itemList)
    : isRecord(itemList[index]) && shownKey && itemList[index][shownKey] ? sayShown(itemList[index][shownKey])
    :sayItemByChoices(itemList[index], itemSchema, contentContext.schema, contentContext.data));
  // the numbers of a bar chart's case are headed by their measures' names; once each measure has its number, the
  // measures alone add, move and remove them
  const placeNameList = findPlaceNames(schema, contentContext.schema, contentContext.data);
  const isPlaceList = isCopiedList(contentContext.schema, listPath) || (placeNameList !== undefined && placeNameList.length === itemList.length);
  const nameOfItem = (index) => (schema.counts ? sayCount(schema.counts, itemList[index], index) : wordsOfItem(index)) ?? sayPlainItem(itemList[index], itemSchema) ?? placeNameList?.[index] ?? `${label} ${index + 1}`;
  // an item is headed by its words ("Boxes of the chart: Create session", "Flows between boxes: Salary → Rent"), else by its place
  const headingOfItem = (index) => placeNameList?.[index] ?? (schema.counts ? `${schema.counts.box} ${index + 1}` : undefined)
    ?? (schema.item_name ? wordsOfItem(index) : wordsOfItem(index) !== undefined ? `${label}: ${wordsOfItem(index)}` : `${label} ${index + 1}`);
  // a new item takes the cursor in its first text box, its words selected, so typing replaces the example's words
  const fieldsetRef = useRef(null);
  const newItemPlaceRef = useRef(-1);
  useEffect(() => {
    const place = newItemPlaceRef.current;
    if (place < 0 || place >= itemList.length) {          // no item added, or the added one is not drawn yet
      return;
    }
    newItemPlaceRef.current = -1;
    const slot = fieldsetRef.current ? fieldsetRef.current.querySelector(`.list-item[data-field-path="${CSS.escape(joinFieldPath(listPath, place))}"]`) : null;
    const wordsSlot = slot && shownKey ? slot.querySelector(`[data-field-path="${CSS.escape(joinFieldPath(joinFieldPath(listPath, place), shownKey))}"]`) : null;
    const box = (wordsSlot || slot)?.querySelector("input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=number]):not([type=file]), textarea");
    if (box) {
      box.focus();
      box.select();
    } else {
      wordsSlot?.querySelector("button")?.focus();      // an item shown by its picture: its Upload
    }
  });
  // a list whose items may not lead back (`no_loops`: the sankey's flows): each item that closes a loop says so, by the two boxes it joins
  const loopList = isRecord(schema.no_loops) ? findLoopFlows(itemList, schema.no_loops) : [];
  const endLabelOf = (end, id) => {
    const choiceList = listChoicesFrom(contentContext.schema, contentContext.data, (itemSchema.properties || {})[schema.no_loops[end]]?.choose_from);
    return choiceList.find((choice) => choice.id === id)?.label ?? id;
  };
  const placeTitleText = isRecord(schema.distinct) ? schema.distinct.keys.map((key) => ((itemSchema.properties || {})[key] || {}).title || makeFieldLabel(key)).join(" or ") : "";
  return (
    <fieldset className="field-list" ref={fieldsetRef}>
      <legend>{label} <Text span size="xs" c="dimmed">{itemList.length}{schema.maxItems ? ` of at most ${schema.maxItems}` : ""}</Text>
        {schema.minItems !== undefined && itemList.length < schema.minItems && (isRequired || itemList.length > 0) && (
          <Text span size="xs" c="red"> needs at least {schema.minItems}</Text>
        )}</legend>
      {typeof schema.hint === "string" && <FieldHint description={schema.hint} />}
      {itemList.map((item, index) => (
        <div className="list-item" key={cardKeys.keyList[index]} data-field-path={joinFieldPath(listPath, index)}>
          <FieldPathContext.Provider value={joinFieldPath(listPath, index)}>
            <SchemaField label={headingOfItem(index)} fieldKey={fieldKey} schema={itemSchemaAt(index)} value={item} isRequired={true} isStarred={isRequired}
                         example={Array.isArray(exampleList) && exampleList.length > 0 ? exampleList[Math.min(index, exampleList.length - 1)] : undefined}
                         onChange={(next) => changeItem(index, next)} />
          </FieldPathContext.Provider>
          {sharedList.filter((shared) => shared.index === index).map((shared) => (
            <Text key="shared" size="xs" c="red">Same place as {nameOfItem(shared.otherIndex)}: change {placeTitleText}</Text>
          ))}
          {loopList.filter((loop) => loop.index === index).map((loop) => (
            <Text key="loop" size="xs" c="red">{endLabelOf("from", loop.fromId)} to {endLabelOf("to", loop.toId)} closes a loop: a flow cannot lead back to where it started.</Text>
          ))}
          {!isPlaceList && (
            <div className="item-buttons">
              {index > 0 && !schema.counts && (      /* a counted thing is known by its place: a shell never changes places with another */
                <ItemIconButton icon="up" label={`Move ${label} ${index + 1} up`} whyNot={sayWhyStuck(contentContext.schema, contentContext.data, joinFieldPath(listPath, index), joinFieldPath(listPath, index - 1))} onClick={() => moveItem(index, -1)} />
              )}
              {index < itemList.length - 1 && !schema.counts && (
                <ItemIconButton icon="down" label={`Move ${label} ${index + 1} down`} whyNot={sayWhyStuck(contentContext.schema, contentContext.data, joinFieldPath(listPath, index), joinFieldPath(listPath, index + 1))} onClick={() => moveItem(index, 1)} />
              )}
              {canRemove && (
                <RemoveButton label={`Remove ${label} ${index + 1}`}
                              onClick={() => { markUndo(`Removed ${nameOfItem(index)}`); onChange(itemList.filter((_, place) => place !== index), {kind: "remove", index}); }} />
              )}
            </div>
          )}
        </div>
      ))}
      {canAdd && !isPlaceList && (
        <Button size="compact-md" variant="default" aria-label={`Add ${label}`}
                onClick={() => {
                  markUndo(`Added to ${label}`);
                  newItemPlaceRef.current = itemList.length;
                  onChange([...itemList, buildNewItem()], {kind: "add", index: itemList.length});
                }}>+ Add</Button>
      )}
      {/* a full list keeps its Add in sight, greyed, and says why nothing more can be added */}
      {!canAdd && !isPlaceList && (
        <Button size="compact-md" variant="default" disabled aria-label={`${label}: no more can be added`}>
          {`+ Add (${whyFull === "list full" ? `${schema.maxItems} at most` : whyFull})`}
        </Button>
      )}
    </fieldset>
  );
}

// An object whose keys are the ids of a list of the content (`keys_from: "items[].id"`: a period's value of each thing that races): one number box
// for each thing the list holds now, named by the thing's own name, so a new thing has a box in every period and the writer never types an id.
// A box emptied holds 0, like a cell of a grid.
function MapKeysField({label, schema, value, onChange}) {
  const {schema: dataSchema, data} = useContext(ContentContext);
  const mapPath = useContext(FieldPathContext);
  const record = isRecord(value) ? value : {};
  const choiceList = listChoicesFrom(dataSchema, data, schema.keys_from);
  return (
    <fieldset className="field-tuple">
      <legend>{label}</legend>
      <div className="tuple-row">
        {choiceList.map((choice) => (
          <div className="field-slot" key={choice.id} data-field-path={joinFieldPath(mapPath, choice.id)}>
            <NumberBox label={choice.label} ariaLabel={`${label} ${choice.label}`} value={record[choice.id]} step="any"
                       onChange={(number) => onChange({...Object.fromEntries(choiceList.map((other) => [other.id, record[other.id] ?? 0])), [choice.id]: number ?? 0})} />
          </div>
        ))}
      </div>
    </fieldset>
  );
}

// An object whose keys are the writer's own (a heading for each part, a place for each name): one row for each key.
// The first `nameN` that no entry of the record has yet, so a new entry never replaces an existing one.
function firstFreeName(record) {
  let number = Object.keys(record).length + 1;
  while (Object.prototype.hasOwnProperty.call(record, `name${number}`)) {
    number += 1;
  }
  return `name${number}`;
}

function MapField({label, schema, value, onChange}) {
  const markUndo = useUndoMark();
  const record = value && typeof value === "object" && !Array.isArray(value) ? value : {};
  const keyList = Object.keys(record);
  const valueSchema = schema.additionalProperties;
  const canAdd = schema.maxProperties === undefined || keyList.length < schema.maxProperties;
  const renameKey = (oldKey, newKey) => {
    const next = {};
    for (const key of keyList) {
      next[key === oldKey ? newKey : key] = record[key];
    }
    onChange(next);
  };
  return (
    <fieldset className="field-list">
      <legend>{label} <Text span size="xs" c="dimmed">{keyList.length}{schema.maxProperties ? ` of at most ${schema.maxProperties}` : ""}</Text></legend>
      {keyList.map((key, index) => (
        <div className="list-item" key={index}>
          <TextInput label="name" aria-label={`${label} ${index + 1} name`} name={nameInput(`${label} ${index + 1} name`)} value={key}
                     onChange={(event) => renameKey(key, event.currentTarget.value)} />
          <SchemaField label={`${label} ${index + 1} value`} schema={valueSchema} value={record[key]} isRequired={true}
                       onChange={(next) => onChange({...record, [key]: next})} />
          <div className="item-buttons">
            <RemoveButton label={`Remove ${label} ${index + 1}`}
                          onClick={() => {
                            markUndo(`Removed ${key || `${label} ${index + 1}`}`);
                            onChange(Object.fromEntries(keyList.filter((other) => other !== key).map((other) => [other, record[other]])));
                          }} />
          </div>
        </div>
      ))}
      {canAdd && (
        <Button size="compact-md" variant="default" aria-label={`Add ${label}`}
                onClick={() => { markUndo(`Added to ${label}`); onChange({...record, [firstFreeName(record)]: buildEmptyValue(valueSchema)}); }}>+ Add</Button>
      )}
    </fieldset>
  );
}

// The groups of keys a schema's `anyOf` of `{title, required: [...]}` offers: two shapes of one content, each filling
// boxes of its own (a client with its server, or a list of parties); empty when the `anyOf` is something else.
function findKeyGroups(schema) {
  const alternativeList = schema.anyOf || [];
  const isGroupChoice = alternativeList.length > 1 && alternativeList.every((entry) => !entry.type && !entry.enum
    && typeof entry.title === "string" && Array.isArray(entry.required));
  return isGroupChoice ? alternativeList : [];
}

// Give me the place on a photo this object holds, {keySet, shown: {keys, photo, area, neighbourList}} for `PhotoPlaceField`; null when it holds none, when
// a choice hides its numbers (a clip has no point to keep), or when no photo to show is chosen yet: then its numbers stay number boxes.
function findPhotoPlace({schema, record, objectPath, shownEntryList, contentContext, project}) {
  const keys = photoPlaces.findPlaceKeys(schema);
  if (keys === null) {
    return null;
  }
  const keySet = new Set([keys.x, keys.y, keys.width, keys.height].filter((key) => key !== undefined));
  const photo = photoPlaces.findPlacePhoto(contentContext.data, objectPath, contentContext.animationList, schema);
  if (![...keySet].every((key) => shownEntryList.some(([shownKey]) => shownKey === key)) || findPictureAddress(photo, project.folder) === "") {
    return null;
  }
  return {keySet, shown: {keys, photo, second: photoPlaces.findPlaceSecond(contentContext.data, objectPath, contentContext.animationList, schema), area:photoPlaces.findPlaceArea(contentContext.data, objectPath),
                          neighbourList: photoPlaces.listNeighbourPlaces(schema, contentContext.data, objectPath, contentContext.animationList)}};
}

function ObjectField({label, schema, value, onChange, isTop, example}) {
  const markUndo = useUndoMark();
  const madePictures = useContext(MadePictureContext);
  const objectPath = useContext(FieldPathContext);
  const contentContext = useContext(ContentContext);
  const record = value && typeof value === "object" && !Array.isArray(value) ? value : {};
  const idWordByList = useContext(ListIdWordContext);
  const topExample = useContext(ExampleDataContext);
  const exampleData = isTop ? topExample : isRecord(example) ? example : {};     // the example's own part for this object: a new item of a list inside it starts from its text
  const picked = pickFieldsForValue(schema, record);
  const ruled = applyMatchingRules(schema, record);      // the fields as the record's own choices make them (a stack's cells stop at 10)
  const groupList = findKeyGroups(schema);
  const chosenGroup = groupList.find((group) => group.required.some((key) => record[key] !== undefined)) || groupList[0];
  const otherGroupKeys = new Set(groupList.filter((group) => group !== chosenGroup).flatMap((group) => group.required));
  const required = new Set([...(schema.required || []), ...picked.requiredKeySet, ...(chosenGroup?.required || [])]);
  const oneOfKeyList = findOneOfKeys(schema);
  const chosenKey = oneOfKeyList.find((key) => record[key] !== undefined) || oneOfKeyList[0];
  // `edit` is what a list's change was (an item added, removed or moved): the grids made of that list follow it, so a new row has its
  // numbers and a moved or removed row takes its numbers with it
  const changeKey = (key, next, edit) => {
    let updated = {...record};
    if (next === undefined || (next === "" && !required.has(key) && !oneOfKeyList.includes(key))) {
      delete updated[key];
    } else {
      updated[key] = next;
    }
    if (edit) {
      updated = followPlaces(schema, updated, key, edit);      // a case's numbers move and go with their measure, a grid's with their row or column
    }
    if (edit && Array.isArray(next)) {      // a number that is the place of one of this list's items (a quiz's right answer) follows the item
      for (const [placeKey, child] of Object.entries(schema.properties || {})) {
        if (child.index_of === key && typeof updated[placeKey] === "number") {
          const place = followItemPlace(updated[placeKey], edit, next.length);
          if (place === undefined) {
            delete updated[placeKey];
          } else {
            updated[placeKey] = place;
          }
        }
      }
    }
    updated = followTypedNumbers(schema, record, updated, key);              // a number typed into a duel side's words sets its bar
    const fitted = fitListsToRules(schema, updated, key, buildEmptyValue);   // a list a rule sizes by this box (two stacks need two names) follows it
    if (fitted.hasCut) {
      markUndo("Item removed");
    }
    const buildShown = (child, shownRecord) => (isRecord(child.start_between) ? findStartBetween(child.start_between, shownRecord, contentContext.data) : undefined) ?? buildEmptyValue(child);
    // a box that exists only while shown (a walk's place) starts or goes with the choice, also with one the chosen file sets (a clip becomes a photo)
    const withKind = followFileKind(schema, followShownBoxes(schema, fitted.record, key, buildShown), key);
    const kindKey = schema.properties?.[key]?.sets_kind?.field;
    onChange(kindKey ? followShownBoxes(schema, withKind, kindKey, buildShown) : withKind);
  };
  const chooseKey = (key) => {
    const updated = {...record};
    for (const other of oneOfKeyList) {
      delete updated[other];
    }
    updated[key] = buildEmptyValue(schema.properties[key]);
    onChange(updated);
  };
  // an item's hidden name (`id`) comes after its other boxes, so the first box a person reaches is the item's words
  // the numbers of a place on a photo wait for the photo: before it, nobody can say where on it the place is
  const waitingKeys = photoPlaces.isWaitingForPhoto(contentContext.data, objectPath, schema) ? Object.values(photoPlaces.findPlaceKeys(schema)) : [];
  const shownEntryList = Object.entries(ruled.properties || {})
    .filter(([key, child]) => !waitingKeys.includes(key) && (!oneOfKeyList.includes(key) || key === chosenKey) && !picked.hiddenKeySet.has(key)
                              && !otherGroupKeys.has(key) && isShownForRecord(child, schema, record) && !isTakenOver(schema, key, record)
                              && !(key === "id" && isNamedByItsWords(contentContext.schema, contentContext.data, objectPath))      // its words name it everywhere: no second name to ask for
                              && !(child.kept_for_old && record?.[key] === undefined))      // a part that moved to another tool: only a scene that has it shows it
    .sort(([first], [second]) => Number(first === "id") - Number(second === "id"));
  // an object the content may leave out whose parts are required (the table after a resize) is set by a box and starts as the example's
  const buildOptionalObject = (key, child) => (isRecord(exampleData[key]) ? JSON.parse(JSON.stringify(exampleData[key])) : buildEmptyValue(child));
  // What the form shows at once: what the tool needs, its lists, and what the scene already sets. A setting left alone waits
  // behind "More settings". The keys set when the form opened stay shown, so a box typed empty does not move away.
  const [firstKeys] = useState(() => new Set(Object.keys(record)));
  // a box that stood behind the fold stays there once it has a value: moved out, it would be built anew and the typing in it,
  // or on the picture into it, would stop after the first letter
  const [foldedKeys] = useState(() => new Set());
  const isKeyShownAtOnce = (key, child) => required.has(key) || oneOfKeyList.includes(key) || child.type === "array"
    || child.stands_open === true || firstKeys.has(key) || (record[key] !== undefined && !foldedKeys.has(key));
  // a place on a photo is one thing to the person, so its numbers stand together: before the fold when one of them does
  const photoPlace = findPhotoPlace({schema, record, objectPath, shownEntryList, contentContext, project: madePictures});
  const isPlaceShown = photoPlace !== null && shownEntryList.some(([key, child]) => photoPlace.keySet.has(key) && isKeyShownAtOnce(key, child));
  const isShownAtOnce = ([key, child]) => (photoPlace?.keySet.has(key) ? isPlaceShown : isKeyShownAtOnce(key, child));
  const restList = shownEntryList.filter((entry) => !isShownAtOnce(entry));
  // nothing to show at once (a group opened to be set), or one setting alone: no fold, which would save nothing
  const isFolded = restList.length > 1 && restList.length < shownEntryList.length;
  if (isFolded) {
    restList.forEach(([key]) => foldedKeys.add(key));
  }
  const makeSlot = ([key, child]) => {
    const isOptionalObject = child.type === "object" && Array.isArray(child.required) && child.required.length > 0 && !required.has(key)
      && !oneOfKeyList.includes(key);
    const field = child.finds_place ? (
      <PlaceNameField key={key} label={child.title || makeFieldLabel(key)} schema={{...child, name_key: key}} value={record[key]} record={record}
                      isRequired={required.has(key)} onChange={(next) => changeKey(key, next)} onRecord={onChange} />
    ) : (
      <SchemaField key={key} label={child.title || makeFieldLabel(key)} fieldKey={key} schema={child} value={record[key]} record={record}
                   idWord={idWordByList[key]} exampleList={Array.isArray(exampleData[key]) ? exampleData[key] : undefined}
                   example={exampleData[key]}
                   isRequired={required.has(key) || oneOfKeyList.includes(key)} onChange={(next, edit) => changeKey(key, next, edit)} />
    );
    const shown = isOptionalObject ? (
      <OptionalField key={key} label={child.title || makeFieldLabel(key)} isSet={record[key] !== undefined}
                     onToggle={(isOn) => changeKey(key, isOn ? buildOptionalObject(key, child) : undefined)}>{field}</OptionalField>
    ) : field;
    // a slot of no box of its own (`display: contents`) that carries the field's place in the data, for a tap on the live view;
    // an item's hidden name stands behind a closed "More" when the item has words of its own to show first
    const slot = (
      <div className="field-slot" key={key} data-field-path={joinFieldPath(objectPath, key)}
           data-words-path={typeof child.words_into === "string" ? joinFieldPath(objectPath, child.words_into) : undefined}
           data-words-set-it={schema.properties?.[child.words_into]?.sets_number === key ? "" : undefined}>
        <FieldPathContext.Provider value={joinFieldPath(objectPath, key)}>{shown}</FieldPathContext.Provider>
      </div>
    );
    return key === "id" && shownEntryList.length > 1 && !isFolded ? (
      <details className="field-more" key={key}><summary>More</summary>{slot}</details>
    ) : slot;
  };
  // an item's hidden name is not what the scene shows, so it goes behind the fold with the settings left alone
  const isBehindFold = (entry) => isFolded && (!isShownAtOnce(entry) || entry[0] === "id");
  // the boxes of these fields; the numbers of a place on a photo are the photo itself, with the numbers behind "Exact numbers"
  const makeSlotList = (entryList) => {
    const first = entryList.findIndex(([key]) => photoPlace?.keySet.has(key));
    if (first < 0) {
      return entryList.map(makeSlot);
    }
    const isPlaceEntry = ([key]) => photoPlace.keySet.has(key);
    return [
      ...entryList.slice(0, first).map(makeSlot),
      <PhotoPlaceField key="photo-place" label={label} schema={schema} record={record} folder={madePictures.folder} {...photoPlace.shown}
                       isFace={/(^|\.)(face|faces\.\d+)$/.test(objectPath)} onChange={onChange} />,
      <details className="field-more" key="exact-numbers"><summary>Exact numbers</summary>{entryList.filter(isPlaceEntry).map(makeSlot)}</details>,
      ...entryList.slice(first).filter((entry) => !isPlaceEntry(entry)).map(makeSlot),
    ];
  };
  const fieldList = [
    ...makeSlotList(shownEntryList.filter((entry) => !isBehindFold(entry))),
    ...(isFolded ? [<details className="field-more" key="more-settings"><summary>More settings</summary>
      {makeSlotList(shownEntryList.filter(isBehindFold))}</details>] : []),
  ];
  const chooser = oneOfKeyList.length > 0 && (
    // the choice is named by the object's own title when the contract gives one ("Where is it?" of a geometry point)
    <NativeSelect key="one-of" label={typeof schema.title === "string" && schema.title !== "" ? schema.title : "holds"} aria-label={`${label} holds`} name={nameInput(`${label} holds`)} value={chosenKey}
                  data={oneOfKeyList.map((key) => ({value: key, label: schema.properties[key].title || makeFieldLabel(key)}))}
                  onChange={(event) => chooseKey(event.currentTarget.value)} />
  );
  const chooseGroup = (title) => {
    const group = groupList.find((one) => one.title === title);
    const updated = {...record};
    for (const key of groupList.flatMap((one) => one.required)) {
      delete updated[key];
    }
    const carried = carryKeyGroup(record, group.required);      // the client and its server become the first two parties
    const placeKeys = photoPlaces.findPlaceKeys(schema);
    const startPlace = placeKeys === null ? {} : photoPlaces.buildStartPlace(schema, placeKeys);
    for (const key of group.required) {
      updated[key] = carried ? carried[key] : startPlace[key] ?? buildEmptyValue(schema.properties[key]);
    }
    markUndo("Content changed");
    onChange(updated);
  };
  const groupLabel = !isTop && typeof schema.title === "string" && schema.title !== "" ? schema.title : "Content holds";     // named by the object's own title, as the choice above
  const groupChooser = groupList.length > 0 && (
    <NativeSelect key="group-of" label={groupLabel} aria-label={groupLabel} name={nameInput(isTop ? groupLabel : `${label} ${groupLabel}`)} value={chosenGroup.title}
                  data={groupList.map((group) => group.title)} onChange={(event) => chooseGroup(event.currentTarget.value)} />
  );
  // a value the tool does not have any more would make the scene refused; it is listed here so a person can take it out
  const strayList = findStrayKeys(schema, record).map((key) => (
    <div className="field-stray" key={`stray-${key}`}>
      <Text size="sm" c="dimmed">The tool no longer has “{key}”; the scene is refused while it stays.</Text>
      <Button size="compact-sm" variant="default" aria-label={`Take out ${key}`} onClick={() => changeKey(key, undefined)}>Take it out</Button>
    </div>
  ));
  if (isTop) {
    return <div className="field-object">{groupChooser}{chooser}{fieldList}{strayList}</div>;
  }
  const waitingLine = waitingKeys.length > 0 && fieldList.length === 0 && <Text size="sm" c="dimmed">Choose the photo first, then point at the place on it.</Text>;
  return <fieldset className="field-object"><legend>{label}</legend>{groupChooser}{chooser}{fieldList}{waitingLine}{strayList}</fieldset>;
}

// Does a value fit one of the kinds a field may hold?
function isKindOf(value, schema) {
  if (schema.type === "array") {
    return Array.isArray(value);
  }
  if (schema.type === "object") {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }
  if (schema.type === "number" || schema.type === "integer") {
    return typeof value === "number";
  }
  return typeof value === schema.type;
}

// A field that may hold one of several kinds of value (a point's name or its coordinates): a choice of the kind, then
// the control of that kind.
function UnionField({label, fieldKey, schema, value, isRequired, onChange}) {
  const kindList = schema.anyOf || schema.oneOf || schema.type.map((type) => ({...schema, type}));
  const foundIndex = kindList.findIndex((kind) => isKindOf(value, kind));
  const chosenIndex = foundIndex >= 0 ? foundIndex : 0;
  const nameList = kindList.map(schema.anyOf || schema.oneOf ? nameKind : nameTypeKind);
  const optionList = kindList.map((kind, index) => ({value: String(index), label: nameList[index]}));
  const chooseKind = (kind) => onChange(carryNumbers(value, kind) ?? buildEmptyValue(kind));
  return (
    <fieldset className="field-union">
      <NativeSelect label={`${label} is`} aria-label={`${label} kind`} name={nameInput(`${label} kind`)} value={String(chosenIndex)} data={optionList}
                    onChange={(event) => chooseKind(kindList[Number(event.currentTarget.value)])} />
      <SchemaField label={label} fieldKey={fieldKey} schema={kindList[chosenIndex]} value={value} isRequired={isRequired} onChange={onChange} />
    </fieldset>
  );
}

// Does the value stand for this alternative of a `oneOf`: a word that is the alternative's `const`, or a value of its kind?
function isAlternativeHeld(value, alternative) {
  return "const" in alternative ? value === alternative.const : value !== undefined && isKindOf(value, alternative);
}

// A field that is one of several things the writer knows by a title (`kind_choices: {unset, kinds: [{title, start}]}`, one kind for each
// alternative of the `oneOf`): a choice by those titles, then the boxes of the chosen one. `unset` is the choice for leaving the field out,
// worded as what the picture then does ("Fit the places"); it is offered only when the field is not required. `start` is the value a kind
// begins with when it is chosen (a region of Europe); a kind with none begins as an empty value of its schema.
function KindChoiceField({label, schema, value, isRequired, onChange}) {
  const choice = schema.kind_choices;
  const alternativeList = schema.oneOf;
  const heldIndex = alternativeList.findIndex((alternative) => isAlternativeHeld(value, alternative));
  const hasUnset = typeof choice.unset === "string" && !isRequired;
  const optionList = [
    ...(hasUnset ? [{value: "unset", label: choice.unset}] : []),
    ...choice.kinds.map((kind, index) => ({value: String(index), label: kind.title})),
  ];
  const chosen = heldIndex >= 0 ? String(heldIndex) : hasUnset ? "unset" : "0";
  const chooseKind = (next) => {
    if (next === "unset") {
      onChange(undefined);
      return;
    }
    const kind = choice.kinds[Number(next)];
    onChange(kind.start !== undefined ? JSON.parse(JSON.stringify(kind.start)) : buildEmptyValue(alternativeList[Number(next)]));
  };
  const chosenAlternative = heldIndex >= 0 ? alternativeList[heldIndex] : undefined;
  return (
    <fieldset className="field-union">
      <NativeSelect label={label} aria-label={`${label} kind`} name={nameInput(`${label} kind`)} value={chosen} data={optionList}
                    onChange={(event) => chooseKind(event.currentTarget.value)} />
      {chosenAlternative !== undefined && !("const" in chosenAlternative) && (
        <SchemaField label={chosenAlternative.title || `${label} region`} schema={chosenAlternative} value={value} isRequired={true} onChange={onChange} />
      )}
    </fieldset>
  );
}

// A box of the form, with a red line under it when what it holds cannot be (`faultByPath` of the content: a part larger than its memory).
export function SchemaField(props) {
  const {faultByPath} = useContext(ContentContext);
  const fault = faultByPath?.[useContext(FieldPathContext)];
  return <><FieldBox {...props} />{fault && <Text size="xs" c="red" role="status" className="field-hint">{fault}</Text>}</>;
}

// `shownLabel` is the name a box shows when it differs from its accessible name `label` (a pair's "Key" in the row of "Keys 1").
function FieldBox({label, shownLabel, fieldKey, schema, value, isRequired, isStarred = isRequired, onChange, isTop = false, newItem, idWord, exampleList, example, record}) {
  if (!schema) {
    return <JsonField label={label} value={value} onChange={onChange} />;
  }
  if (isNumberOrTextSchema(schema)) {
    return <NumberOrTextField label={label} shownLabel={shownLabel} schema={schema} value={value} onChange={onChange} />;
  }
  if (isRecord(schema.kind_choices) && Array.isArray(schema.oneOf)) {
    return <KindChoiceField label={label} schema={schema} value={value} isRequired={isRequired} onChange={onChange} />;
  }
  if ((schema.anyOf || schema.oneOf) && findOneOfKeys(schema).length === 0 && findKeyGroups(schema).length === 0) {
    const alternativeList = schema.anyOf || schema.oneOf;
    return alternativeList.every((entry) => entry.type) ? <UnionField label={label} fieldKey={fieldKey} schema={schema} value={value} isRequired={isRequired} onChange={onChange} />
      : <JsonField label={label} value={value} onChange={onChange} />;
  }
  if (Array.isArray(schema.type)) {
    return <UnionField label={label} fieldKey={fieldKey} schema={schema} value={value} isRequired={isRequired} onChange={onChange} />;
  }
  if (schema.type === "object" && schema.properties) {
    return <ObjectField label={label} schema={schema} value={value} onChange={onChange} isTop={isTop} example={example} />;
  }
  if (schema.type === "array" && isPairSchema(schema)) {
    return <PairField label={label} schema={schema} value={value} isRequired={isRequired} isStarred={isStarred} onChange={onChange} />;
  }
  if (schema.type === "array" && isRecord(schema.grid_of)) {
    return <GridField label={label} schema={schema} value={value} onChange={onChange} />;
  }
  if (schema.type === "array" && isRecord(schema.matrix_by)) {
    return <MatrixField label={label} schema={schema} value={value} onChange={onChange} />;
  }
  if (schema.type === "array" && isTupleSchema(schema)) {
    return <TupleField label={label} schema={schema} value={value} onChange={onChange} />;
  }
  if (schema.type === "array") {
    return <ListField label={label} fieldKey={fieldKey} schema={schema} value={value} isRequired={isRequired} onChange={onChange} newItem={newItem} idWord={idWord}
                      exampleList={exampleList} record={record} />;
  }
  if (schema.type === "object" && typeof schema.keys_from === "string" && isRecord(schema.additionalProperties)) {
    return <MapKeysField label={label} schema={schema} value={value} onChange={onChange} />;
  }
  if (schema.type === "object" && schema.additionalProperties && typeof schema.additionalProperties === "object") {
    return <MapField label={label} schema={schema} value={value} onChange={onChange} />;
  }
  if (schema.type === "object") {
    return <JsonField label={label} value={value} isRequired={isRequired} onChange={onChange} />;
  }
  return <PrimitiveField label={label} shownLabel={shownLabel} fieldKey={fieldKey} schema={schema} value={value} isRequired={isRequired}
                         isStarred={isStarred} record={record} onChange={onChange} />;
}

// The scene's content: the form, or the whole data as JSON when the owner wants to type it. A tool with a form of its
// own gives it as `children` and the toggle shows it in place of the generic form.
// `lookColours` ({word: colour}, the scene's look) turns a colour box into a row of swatches of the colours the drawing uses.
export function ContentForm({schema, value, onChange, idWordByList = {}, exampleData = {}, knownNames = {}, lookColours = null, madePictures = NO_MADE_PICTURES, animationList = [], frame, faultByPath, children}) {
  const [isJson, setIsJson] = useState(false);
  return (
    <div className="content-form">
      <div className="row-end">
        <Button size="compact-sm" variant="subtle" aria-pressed={isJson} onClick={() => setIsJson(!isJson)}>
          {isJson ? "Show as form" : "Edit as JSON"}
        </Button>
      </div>
      {isJson ? <JsonField label="Content" value={value} onChange={onChange} />
        : children || (
          <ContentContext.Provider value={{schema, data: value, animationList, animationCount: animationList.length, frame, lookColours, faultByPath}}>
            <ListIdWordContext.Provider value={idWordByList}>
              <ExampleDataContext.Provider value={exampleData}>
                <KnownNamesContext.Provider value={knownNames}>
                  <MadePictureContext.Provider value={madePictures}>
                    <SchemaField label="Content" schema={schema} value={value} isRequired={true} onChange={onChange} isTop={true} />
                  </MadePictureContext.Provider>
                </KnownNamesContext.Provider>
              </ExampleDataContext.Provider>
            </ListIdWordContext.Provider>
          </ContentContext.Provider>
        )}
    </div>
  );
}
