// The chalkboard's content form: every option of the tool as its own control. The board (title, line, wiped board,
// parts), the cells (a word, a formula, a ready-made or a drawn diagram, each with its frame, chalk, stage and part),
// the arrows between them, and the sentences. Renaming or removing a cell, a sentence, an arrow or a part also changes the
// arrows and the animations' actions that name it, so no action is left pointing at nothing.
import {createContext, useContext, useEffect, useRef, useState} from "react";
import {Button, Checkbox, NativeSelect, Text, Textarea, TextInput} from "@mantine/core";
import {ChartEditor, PlotEditor} from "./ChalkboardDiagrams.jsx";
import {FORMULA_PIECE_LIST, MAX_FORMULA_CHARS} from "./chalk_formula.js";
import {
  CELL_KIND_LIST, CHALK_COLOUR_LIST, FRAME_LIST, MAX_PARTS, MAX_STAGE, buildEmptyCell, duplicateCell, findArrowId, findCellKind,
  listArrowEnds, moveItem, readBoardLimits, removeArrow, removeItem, removePart, renameItemId, renamePart, replaceArrow,
  sayBoardItem, sayCellName, sayCellPlace, switchCellKind,
} from "./chalkboard_model.js";
import {makeFreeId} from "./project_model.js";
import {isMovableKind, readItemMove, sayMove, setItemMove} from "./board_move.js";
import {ColourControl} from "./ColourControl.jsx";
import {SchemaField} from "./SchemaForm.jsx";
import {Disclosure} from "./Disclosure.jsx";
import {nameInput} from "./input_name.js";
import {useUndoMark} from "./undo_mark.js";
import {ItemIconButton, RemoveButton} from "./RemoveButton.jsx";
import {findFormBox, focusBox} from "./stage_text.js";

const ADDED_FOCUS_TRIES = 12;   // frames the cursor waits for a card just added to be drawn

// The thing picked on the board, as its card's `data-board-item` ("cell:hallo"), or "": that card is tinted.
export const PickedItemContext = createContext("");

// Give me the attributes of a thing's card: its name for the board, and the mark of the picked one (`pickedKey` from PickedItemContext).
function markCard(pickedKey, itemKey) {
  return {"data-board-item": itemKey, "data-selected": pickedKey === itemKey ? "true" : undefined};
}

// Give me a function that puts the cursor in the card of a thing just added (`cell:word2`), once the card is drawn, so
// the person types into it at once instead of scrolling to find it.
function useFocusAdded() {
  const [wanted, setWanted] = useState(null);
  useEffect(() => {
    if (!wanted) {
      return undefined;
    }
    let tries = 0;
    let frame = 0;
    const attempt = () => {
      const box = findFormBox(document, {item: wanted});
      if (box) {
        focusBox(box);
        setWanted(null);
      } else if (tries < ADDED_FOCUS_TRIES) {
        tries += 1;
        frame = requestAnimationFrame(attempt);
      }
    };
    attempt();
    return () => cancelAnimationFrame(frame);
  }, [wanted]);
  return setWanted;
}

const toOptions = (valueList) => valueList.map((value) => ({value, label: value}));
const CONTENT_KEY_SET = new Set(CELL_KIND_LIST.map((kind) => kind.key));   // text, math, chart, plot: a cell keeps its own

// Give me the record with each key of `patch` set, and a key whose value is undefined removed.
function applyPatch(record, patch) {
  const next = {...record};
  for (const [key, value] of Object.entries(patch)) {
    if (value === undefined) {
      delete next[key];
    } else {
      next[key] = value;
    }
  }
  return next;
}
const COLOUR_OPTIONS = [{value: "", label: "(white)"}, ...toOptions(CHALK_COLOUR_LIST.filter((colour) => colour !== "white"))];
const MARK_OPTIONS = [{value: "", label: "(yellow)"}, ...toOptions(CHALK_COLOUR_LIST.filter((colour) => colour !== "yellow"))];
const LINE_OPTIONS = [{value: "", label: "(none)"}, ...toOptions(CHALK_COLOUR_LIST)];

function Group({title, count, children, isOpen = true}) {
  return (
    <Disclosure className="board-group" isOpen={isOpen}
                title={<>{title}{count !== undefined && <Text span size="xs" c="dimmed"> {count}</Text>}</>}>
      {children}
    </Disclosure>
  );
}

// An id or a name typed into a box: it is applied once it is not empty and no other item has it, and what is typed
// stays as typed meanwhile, with the reason it is not applied shown under the box.
function IdBox({label, ariaLabel, value, takenList, maxLength, onRename}) {
  const [typed, setTyped] = useState(value);
  const [seen, setSeen] = useState(value);
  if (value !== seen) {                 // another item now stands here (a move), or the id was changed from elsewhere
    setSeen(value);
    setTyped(value);
  }
  const problem = typed === "" ? "needs a name" : takenList.includes(typed) ? "another one already has this name" : undefined;
  return (
    <TextInput label={label} aria-label={ariaLabel} name={nameInput(ariaLabel)} value={typed} maxLength={maxLength} error={problem}
               onChange={(event) => {
                 const text = event.currentTarget.value;
                 setTyped(text);
                 if (text !== "" && !takenList.includes(text) && text !== value) {
                   onRename(text);
                 }
               }} />
  );
}

function TextBox({label, ariaLabel, value, maxLength, onChange}) {
  const length = (value || "").length;
  const isTooLong = maxLength && length > maxLength;
  return (
    <TextInput aria-label={ariaLabel} name={nameInput(ariaLabel)} value={value ?? ""} maxLength={maxLength}
               label={<span className="field-label-row">{label}
                 {maxLength && <Text span size="xs" c={isTooLong ? "red" : "dimmed"} fw={isTooLong ? 700 : 400}>{length}/{maxLength}</Text>}</span>}
               onChange={(event) => onChange(event.currentTarget.value)} />
  );
}

// A formula in a textarea, with the pieces of LaTeX the board knows to add where the cursor stands.
function FormulaBox({ariaLabel, value, onChange}) {
  const boxRef = useRef(null);
  const length = (value || "").length;
  const isTooLong = length > MAX_FORMULA_CHARS;
  const insert = (text) => {
    const box = boxRef.current;
    const start = box ? box.selectionStart : (value || "").length;
    const end = box ? box.selectionEnd : start;
    onChange(`${(value || "").slice(0, start)}${text}${(value || "").slice(end)}`);
  };
  return (
    <>
      <Textarea ref={boxRef} rows={2} aria-label={ariaLabel} name={nameInput(ariaLabel)} classNames={{input: "json-input"}} value={value ?? ""}
                label={<span className="field-label-row">Formula
                  <Text span size="xs" c={isTooLong ? "red" : "dimmed"} fw={isTooLong ? 700 : 400}>{length}/{MAX_FORMULA_CHARS}</Text></span>}
                onChange={(event) => onChange(event.currentTarget.value)} />
      <Disclosure className="formula-pieces" title="Add a piece to the formula" isOpen={false}>
        <div className="chips">
          {FORMULA_PIECE_LIST.map((piece) => (
            <Button key={piece.label} size="compact-sm" variant="default" aria-label={`Add ${piece.label} to ${ariaLabel}`}
                    onClick={() => insert(piece.text)}>{piece.label}</Button>
          ))}
        </div>
      </Disclosure>
    </>
  );
}

function ItemButtons({name, index, count, onMove, onCopy, onRemove}) {
  const markUndo = useUndoMark();
  return (
    <div className="item-buttons">
      {index > 0 && <ItemIconButton icon="up" label={`Move ${name} up`} onClick={() => onMove(-1)} />}
      {index < count - 1 && <ItemIconButton icon="down" label={`Move ${name} down`} onClick={() => onMove(1)} />}
      {onCopy && <ItemIconButton icon="copy" label={`Copy ${name}`} onClick={onCopy} />}
      <RemoveButton label={`Remove ${name}`} onClick={() => { markUndo("Item removed"); onRemove(); }} />
    </div>
  );
}

function BoardGroup({data, onData}) {
  return (
    <Group title="The board">
      <Checkbox label="The teacher writes the title in this scene" aria-label="Title written" name="title-written" checked={Boolean(data.title_written)}
                onChange={(event) => onData({title_written: event.currentTarget.checked || undefined})} />
      <ColourControl label="Line under the title" ariaLabel="Line under the title" value={data.underline || ""} optionList={LINE_OPTIONS}
                     onChange={(value) => onData({underline: value || undefined})} />
      <Checkbox label="Start on a wiped board" aria-label="Clean board" name="clean-board" checked={Boolean(data.clean_board)}
                onChange={(event) => onData({clean_board: event.currentTarget.checked || undefined})} />
    </Group>
  );
}

// How the chalk writes and how the board looks: each box is the contract's own field (its title, its hint, its start), so a
// setting added to the contract shows here by naming its key.
const LOOK_KEY_LIST = ["board_colour", "text_size", "pointer_colour"];
const WRITING_KEY_LIST = ["writing_speed", "chalk_width", "camera_glide_seconds", "chalk_dust"];

function LookGroup({data, onData, schema}) {
  const propertyDict = (schema || {}).properties || {};
  const renderKey = (key) => propertyDict[key] && (
    <SchemaField key={key} label={propertyDict[key].title} fieldKey={key} schema={propertyDict[key]} value={data[key]} isRequired={false}
                 onChange={(next) => onData({[key]: next === "" ? undefined : next})} />
  );
  return (
    <Group title="The chalk and the look of the board" isOpen={false}>
      {LOOK_KEY_LIST.map(renderKey)}
      {WRITING_KEY_LIST.map(renderKey)}
    </Group>
  );
}

// The line a group shows once it holds as many as a board may.
function LimitLine({count, limit, what}) {
  return count >= limit ? <Text size="xs" c="dimmed">{`A board holds at most ${limit} ${what}.`}</Text> : null;
}

function PartsGroup({scene, onScene, limits}) {
  const data = scene.data;
  const partList = data.parts || [];
  const pickedKey = useContext(PickedItemContext);
  const setData = (patch) => onScene({...scene, data: applyPatch(data, patch)});
  const changeHeading = (part, text) => {
    const headings = {...(data.part_titles || {})};
    if (text === "") {
      delete headings[part];
    } else {
      headings[part] = text;
    }
    setData({part_titles: Object.keys(headings).length ? headings : undefined});
  };
  return (
    <Group title="Parts of the board" count={partList.length}>
      <Text size="xs" c="dimmed">A board wider than the screen has parts, left to right, each one screen wide. The camera moves from one to the next.</Text>
      {partList.map((part, index) => (
        <div className="list-item" key={index} {...markCard(pickedKey, `part:${part}`)}>
          <div className="card-head"><strong>{sayBoardItem(data, {kind: "part", id: part})}</strong></div>
          {index > 0 && (
            <TextBox label="Heading written at the top of this part" ariaLabel={`Part ${index + 1} heading`} maxLength={limits.headingChars}
                     value={(data.part_titles || {})[part] ?? ""} onChange={(text) => changeHeading(part, text)} />
          )}
          <IdBox label="Name" ariaLabel={`Part ${index + 1} name`} value={part} maxLength={limits.partChars}
                 takenList={partList.filter((other) => other !== part)} onRename={(name) => onScene(renamePart(scene, part, name))} />
          <ItemButtons name={`part ${index + 1}`} index={index} count={partList.length}
                       onMove={(direction) => setData({parts: moveItem(partList, index, direction)})}
                       onRemove={() => onScene(removePart(scene, part))} />
        </div>
      ))}
      {partList.length < MAX_PARTS && (
        <Button size="compact-md" variant="default" aria-label="Add part"
                onClick={() => setData({parts: [...partList, makeFreeId(partList, "part")]})}>+ Part</Button>
      )}
      {partList.length > 1 && (
        <NativeSelect label="The camera starts on" aria-label="The camera starts on" name="camera-starts-on" value={data.starts_on || ""}
                      data={[{value: "", label: `(${partList[0]}, the first)`}, ...toOptions(partList)]}
                      onChange={(event) => setData({starts_on: event.currentTarget.value || undefined})} />
      )}
    </Group>
  );
}

function CellCard({scene, cell, index, onScene, entry, limits}) {
  const data = scene.data;
  const cellList = data.cells;
  const partList = data.parts || [];
  const kind = findCellKind(cell);
  const place = sayCellPlace(cellList, index);     // "Word 2": the name of its boxes
  const pickedKey = useContext(PickedItemContext);
  const cellSchema = entry.dataSchema.properties.cells.items.properties;
  const setCell = (patch) => {         // a box left empty removes its setting, except the cell's own content
    const next = {...cell};
    for (const [key, value] of Object.entries(patch)) {
      if (value === undefined || (value === "" && !CONTENT_KEY_SET.has(key))) {
        delete next[key];
      } else {
        next[key] = value;
      }
    }
    onScene({...scene, data: {...data, cells: cellList.map((old, place) => (place === index ? next : old))}});
  };
  const isWritten = kind === "text" || kind === "math";
  return (
    <div className="cell-card" {...markCard(pickedKey, `cell:${cell.id}`)}>
      <div className="card-head">
        <strong tabIndex={-1} data-pick-focus={isWritten ? undefined : ""}>{sayCellName(cell)}</strong>   {/* a tapped diagram's card takes the cursor on its title */}
      </div>
      {kind === "text" && <TextBox label="Word" ariaLabel={place} value={cell.text} maxLength={limits.wordChars}
                                  onChange={(text) => setCell({text: text === "" ? "" : text})} />}
      {kind === "math" && <FormulaBox ariaLabel={place} value={cell.math} onChange={(math) => setCell({math: math === "" ? "" : math})} />}
      {kind === "chart" && <ChartEditor label={place} cellId={cell.id} chart={cell.chart} chartSchema={cellSchema.chart}
                                       onChange={(chart) => setCell({chart})} />}
      {kind === "plot" && <PlotEditor label={place} cellId={cell.id} plot={cell.plot} plotSchema={cellSchema.plot}
                                     onChange={(plot) => setCell({plot})} />}
      {isWritten && (
        <>
          <TextBox label="Meaning, written small under it" ariaLabel={`${place} meaning`} value={cell.note} maxLength={limits.noteChars}
                   onChange={(note) => setCell({note})} />
          <div className="field-row">
            <NativeSelect label="Frame" aria-label={`${place} frame`} name={nameInput(`${place} frame`)} value={cell.frame || "none"} data={toOptions(FRAME_LIST)}
                          onChange={(event) => setCell({frame: event.currentTarget.value === "none" ? undefined : event.currentTarget.value})} />
            <ColourControl label="Chalk" ariaLabel={`${place} chalk`} value={cell.colour || ""} optionList={COLOUR_OPTIONS}
                           onChange={(value) => setCell({colour: value})} />
            <ColourControl label="Chalk of the ring round it" ariaLabel={`${place} ring chalk`} value={cell.mark || ""} optionList={MARK_OPTIONS}
                           onChange={(value) => setCell({mark: value})} />
          </div>
        </>
      )}
      <div className="field-row">
        <NativeSelect label="Order on the board" aria-label={`${place} stage`} name={nameInput(`${place} stage`)} value={String(cell.stage ?? 1)}
                      data={Array.from({length: MAX_STAGE}, (_, number) => ({value: String(number + 1), label: number === 0 ? "1 (first)" : String(number + 1)}))}
                      onChange={(event) => setCell({stage: Number(event.currentTarget.value)})} />
        {partList.length > 0 && (
          <NativeSelect label="Part of the board" aria-label={`${place} part`} name={nameInput(`${place} part`)} value={cell.part || ""}
                        data={[{value: "", label: `(${partList[0]}, the first)`}, ...toOptions(partList)]}
                        onChange={(event) => setCell({part: event.currentTarget.value})} />
        )}
      </div>
      <Text size="xs" c="dimmed" className="field-hint">
        Things with 1 stand first on the board (at the top of a tall board, on the left of a wide one), then 2, 3 and 4.
      </Text>
      <Disclosure className="cell-more" title="More" isOpen={false}>
        <div className="field-row">
          <IdBox label="Name the animations use for it" ariaLabel={`${place} name for the animations`} value={cell.id}
                 takenList={cellList.filter((_, other) => other !== index).map((other) => other.id)}
                 onRename={(id) => onScene(renameItemId(scene, "cell", cell.id, id))} />
          <NativeSelect label="Holds" aria-label={`${place} holds`} name={nameInput(`${place} holds`)} value={kind}
                        data={CELL_KIND_LIST.map((item) => ({value: item.key, label: item.label}))}
                        onChange={(event) => onScene({...scene, data: {...data, cells: cellList.map((old, other) => (other === index ? switchCellKind(cell, event.currentTarget.value) : old))}})} />
        </div>
      </Disclosure>
      <ItemButtons name={place.toLowerCase()} index={index} count={cellList.length}
                   onMove={(direction) => onScene({...scene, data: {...data, cells: moveItem(cellList, index, direction)}})}
                   onCopy={() => onScene({...scene, data: {...data, cells: duplicateCell(cellList, index)}})}
                   onRemove={() => onScene(removeItem(scene, "cell", cell.id))} />
    </div>
  );
}

function CellsGroup({scene, onScene, entry, limits}) {
  const data = scene.data;
  const cellList = data.cells || [];
  const focusAdded = useFocusAdded();
  const addCell = (kind) => {
    const cell = buildEmptyCell(kind, cellList);
    onScene({...scene, data: {...data, cells: [...cellList, cell]}});
    focusAdded(`cell:${cell.id}`);
  };
  return (
    <Group title="Words, formulas and diagrams" count={cellList.length}>
      {cellList.map((cell, index) => <CellCard key={index} scene={scene} cell={cell} index={index} onScene={onScene} entry={entry} limits={limits} />)}
      {cellList.length < limits.cellCount && (
        <div className="chips">
          {CELL_KIND_LIST.map((kind) => (
            <Button key={kind.key} size="compact-md" variant="default" aria-label={`Add ${kind.label.toLowerCase()}`}
                    onClick={() => addCell(kind.key)}>+ {kind.label}</Button>
          ))}
        </div>
      )}
      <LimitLine count={cellList.length} limit={limits.cellCount} what="words, formulas and diagrams" />
    </Group>
  );
}

// An arrow's end as a choice of the cells, and of the rows, columns and entries of their formulas' matrices.
function EndSelect({label, ariaLabel, value, ends, onChange}) {
  const isKnown = ends.cellIdList.includes(value) || ends.placeIdList.includes(value);
  const groupList = [
    {group: "Cells", items: ends.cellIdList},
    ...(ends.placeIdList.length ? [{group: "Places in a formula's matrix", items: ends.placeIdList}] : []),
    ...(isKnown || value === "" ? [] : [{group: "Not on the board", items: [value]}]),
  ];
  return (
    <NativeSelect label={label} aria-label={ariaLabel} name={nameInput(ariaLabel)} value={value} data={[{value: "", label: "(choose)"}, ...groupList]}
                  onChange={(event) => onChange(event.currentTarget.value)} />
  );
}

function ArrowsGroup({scene, onScene, limits}) {
  const data = scene.data;
  const arrowList = data.arrows || [];
  const ends = listArrowEnds(data);
  const focusAdded = useFocusAdded();
  const pickedKey = useContext(PickedItemContext);
  return (
    <Group title="Arrows" count={arrowList.length}>
      {arrowList.map((arrow, index) => (
        <div className="list-item" key={index} {...markCard(pickedKey, `arrow:${findArrowId(arrow)}`)}>
          <div className="card-head">
            <strong tabIndex={-1} data-pick-focus="">{sayBoardItem(data, {kind: "arrow", id: findArrowId(arrow)})}</strong>
          </div>
          <div className="field-row">
            <EndSelect label="From" ariaLabel={`Arrow ${index + 1} from`} value={arrow.from} ends={ends}
                       onChange={(from) => onScene(replaceArrow(scene, index, {...arrow, from}))} />
            <EndSelect label="To" ariaLabel={`Arrow ${index + 1} to`} value={arrow.to} ends={ends}
                       onChange={(to) => onScene(replaceArrow(scene, index, {...arrow, to}))} />
            <ColourControl label="Chalk" ariaLabel={`Arrow ${index + 1} chalk`} value={arrow.colour || ""} optionList={COLOUR_OPTIONS}
                           onChange={(value) => {
                             const {colour, ...rest} = arrow;
                             onScene(replaceArrow(scene, index, value ? {...rest, colour: value} : rest));
                           }} />
          </div>
          <Disclosure className="cell-more" title="More" isOpen={false}>
            <Text size="xs" c="dimmed">An action names it as {findArrowId(arrow)}</Text>
          </Disclosure>
          <ItemButtons name={`arrow ${index + 1}`} index={index} count={arrowList.length}
                       onMove={(direction) => onScene({...scene, data: {...data, arrows: moveItem(arrowList, index, direction)}})}
                       onRemove={() => onScene(removeArrow(scene, index))} />
        </div>
      ))}
      {arrowList.length < limits.arrowCount && (
        <Button size="compact-md" variant="default" aria-label="Add arrow" disabled={ends.cellIdList.length < 2}
                onClick={() => {
                  const arrow = {from: ends.cellIdList[0], to: ends.cellIdList[1]};
                  onScene({...scene, data: {...data, arrows: [...arrowList, arrow]}});
                  focusAdded(`arrow:${findArrowId(arrow)}`);
                }}>+ Arrow</Button>
      )}
      <LimitLine count={arrowList.length} limit={limits.arrowCount} what="arrows" />
      {ends.cellIdList.length < 2 && <Text size="xs" c="dimmed">An arrow joins two cells: add a second cell first.</Text>}
    </Group>
  );
}

function SentencesGroup({scene, onScene, limits}) {
  const data = scene.data;
  const sentenceList = data.sentences || [];
  const partList = data.parts || [];
  const focusAdded = useFocusAdded();
  const pickedKey = useContext(PickedItemContext);
  const setSentence = (index, patch) => {      // a box left empty removes its setting, except the sentence's own words
    const next = {...sentenceList[index]};
    for (const [key, value] of Object.entries(patch)) {
      if (value === undefined || (value === "" && key !== "text")) {
        delete next[key];
      } else {
        next[key] = value;
      }
    }
    onScene({...scene, data: {...data, sentences: sentenceList.map((old, place) => (place === index ? next : old))}});
  };
  return (
    <Group title="Sentences" count={sentenceList.length}>
      {sentenceList.map((sentence, index) => (
        <div className="list-item" key={index} {...markCard(pickedKey, `sentence:${sentence.id}`)}>
          <div className="card-head"><strong className="card-note">{sayBoardItem(data, {kind: "sentence", id: sentence.id})}</strong></div>
          <TextBox label="Sentence" ariaLabel={`Sentence ${index + 1} text`} value={sentence.text} maxLength={limits.sentenceChars}
                   onChange={(text) => setSentence(index, {text: text === "" ? "" : text})} />
          <div className="field-row">
            <ColourControl label="Chalk" ariaLabel={`Sentence ${index + 1} chalk`} value={sentence.colour || ""} optionList={COLOUR_OPTIONS}
                           onChange={(value) => setSentence(index, {colour: value})} />
            <ColourControl label="Line under it" ariaLabel={`Sentence ${index + 1} line`} value={sentence.underline || ""} optionList={LINE_OPTIONS}
                           onChange={(value) => setSentence(index, {underline: value})} />
            <ColourControl label="Chalk of the second line or ring" ariaLabel={`Sentence ${index + 1} ring chalk`} value={sentence.mark || ""}
                           optionList={MARK_OPTIONS} onChange={(value) => setSentence(index, {mark: value})} />
          </div>
          <TextBox label="One word to ring instead of the whole sentence" ariaLabel={`Sentence ${index + 1} word to ring`}
                   value={sentence.mark_word} maxLength={limits.markWordChars} onChange={(word) => setSentence(index, {mark_word: word})} />
          {partList.length > 0 && (
            <NativeSelect label="Part of the board" aria-label={`Sentence ${index + 1} part`} name={`sentence-${index + 1}-part`} value={sentence.part || ""}
                          data={[{value: "", label: `(${partList[0]}, the first)`}, ...toOptions(partList)]}
                          onChange={(event) => setSentence(index, {part: event.currentTarget.value})} />
          )}
          <Disclosure className="cell-more" title="More" isOpen={false}>
            <IdBox label="Name the animations use for it" ariaLabel={`Sentence ${index + 1} name for the animations`} value={sentence.id}
                   takenList={sentenceList.filter((_, place) => place !== index).map((other) => other.id)}
                   onRename={(id) => onScene(renameItemId(scene, "sentence", sentence.id, id))} />
          </Disclosure>
          <ItemButtons name={`sentence ${index + 1}`} index={index} count={sentenceList.length}
                       onMove={(direction) => onScene({...scene, data: {...data, sentences: moveItem(sentenceList, index, direction)}})}
                       onRemove={() => onScene(removeItem(scene, "sentence", sentence.id))} />
        </div>
      ))}
      {sentenceList.length < limits.sentenceCount && (
        <Button size="compact-md" variant="default" aria-label="Add sentence"
                onClick={() => {
                  const id = makeFreeId(sentenceList.map((entry) => entry.id), "sentence");
                  onScene({...scene, data: {...data, sentences: [...sentenceList, {id, text: ""}]}});
                  focusAdded(`sentence:${id}`);
                }}>+ Sentence</Button>
      )}
      <LimitLine count={sentenceList.length} limit={limits.sentenceCount} what="sentences" />
    </Group>
  );
}

// The card at the top of the form for the thing picked on the board: its name, a button to its own card further down,
// and, for a thing dragged from its place, how far and a button that puts it back.
function PickedCard({scene, onScene}) {
  const pickedKey = useContext(PickedItemContext);
  const markUndo = useUndoMark();
  if (!pickedKey) {
    return null;
  }
  const split = pickedKey.indexOf(":");
  const item = {kind: pickedKey.slice(0, split), id: pickedKey.slice(split + 1)};
  const name = sayBoardItem(scene.data, item);
  const moveWords = isMovableKind(item.kind) ? sayMove(readItemMove(scene.data, item)) : "";
  const goToCard = () => {
    const box = findFormBox(document, {item: pickedKey});
    if (box) {
      focusBox(box);
    }
  };
  return (
    <div className="picked-card" role="region" aria-label="Picked on the board">
      <Text size="xs" c="dimmed">Picked on the board</Text>
      <Text size="sm" fw={600}>{name}</Text>
      {moveWords && <Text size="xs" c="dimmed">Moved {moveWords}</Text>}
      <div className="picked-card-buttons">
        <Button size="compact-sm" variant="default" onClick={goToCard}>Go to its card</Button>
        {moveWords && (
          <Button size="compact-sm" variant="default"
                  onClick={() => { markUndo("Put back on the board"); onScene({...scene, data: setItemMove(scene.data, item, undefined)}); }}>
            Put it back
          </Button>
        )}
      </div>
    </div>
  );
}

export function ChalkboardForm({scene, entry, onChange}) {
  const setData = (patch) => onChange({...scene, data: applyPatch(scene.data, patch)});
  const limits = readBoardLimits(entry.dataSchema);
  return (
    <div className="chalkboard-form">
      <PickedCard scene={scene} onScene={onChange} />
      <BoardGroup data={scene.data} onData={setData} />
      <LookGroup data={scene.data} onData={setData} schema={entry.dataSchema} />
      <PartsGroup scene={scene} onScene={onChange} limits={limits} />
      <CellsGroup scene={scene} onScene={onChange} entry={entry} limits={limits} />
      <ArrowsGroup scene={scene} onScene={onChange} limits={limits} />
      <SentencesGroup scene={scene} onScene={onChange} limits={limits} />
    </div>
  );
}
