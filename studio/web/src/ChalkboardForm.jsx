// The chalkboard's content form: every option of the tool as its own control. The board (title, line, wiped board,
// parts), the cells (a word, a formula, a ready-made or a drawn diagram, each with its frame, chalk, stage and part),
// the arrows between them, and the sentences. A new word, formula, diagram, arrow or sentence is added with the row under
// the board (LiveView.jsx), never here. Renaming or removing a cell, a sentence, an arrow or a part also changes the arrows
// and the animations' actions that name it, so no action is left pointing at nothing.
import {createContext, createElement, useContext, useRef, useState} from "react";
import {readFormulaTree} from "./formula_mathml.js";
import {Button, Checkbox, NativeSelect, Text, Textarea, TextInput} from "@mantine/core";
import {ChartEditor, PlotEditor} from "./ChalkboardDiagrams.jsx";
import {
  FORMULA_PIECE_LIST, MAX_FORMULA_CHARS, findMatrices, insertFormulaPiece, readMatrixGrid, resizeMatrixGrid, writeMatrixGrid,
} from "./chalk_formula.js";
import {
  CELL_KIND_LIST, CHALK_COLOUR_LIST, FRAME_LIST, MAX_PARTS, MAX_STAGE, addPart, canRemoveBoardItem, duplicateCell, findAppearingAnimation, findArrowId, findCellKind,
  listAppearances, moveAppearance, moveWritingTo, WRITTEN_KIND_LIST, isRingedAt, isUnderlined, listArrowEndChoices, listExampleThingsLeft, moveItem, toggleLaserAt, toggleRingAt, toggleUnderline, readBoardLimits, removeArrow, removeBoardItem, removeExampleThings, removeItem, removePart,
  renameItemId, renamePart, replaceArrow, sayBoardItem, sayCellName, sayCellPlace, shiftCellOrder, switchCellKind,
  readItemChalk, setItemChalk, listRingWords, findRingAnimation,
} from "./chalkboard_model.js";
import {copyExampleData} from "./project_model.js";
import {isMovableKind, readItemMove, readItemPlace, sayMove, setItemPlace} from "./board_move.js";
import {ColourControl} from "./ColourControl.jsx";
import {CHALK_SWATCH_COLOURS} from "./theme.js";
import {SchemaField} from "./SchemaForm.jsx";
import {Disclosure} from "./Disclosure.jsx";
import {nameInput} from "./input_name.js";
import {useUndoMark} from "./undo_mark.js";
import {ItemIconButton, RemoveButton} from "./RemoveButton.jsx";
import {Icon} from "./icons.jsx";
import {findFormBox, focusBox} from "./stage_text.js";

// The thing picked on the board, as its card's `data-board-item` ("cell:hallo"), or "": that card is tinted.
export const PickedItemContext = createContext("");

// Give me the attributes of a thing's card: its name for the board, and the mark of the picked one (`pickedKey` from PickedItemContext).
function markCard(pickedKey, itemKey) {
  return {"data-board-item": itemKey, "data-selected": pickedKey === itemKey ? "true" : undefined};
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

const FOLD_AFTER_CELLS = 3;       // a board with more words, formulas and diagrams than this folds each card's settings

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

// The maths keys of a formula's box: each shows the piece as it looks drawn, puts it where the cursor stands, and
// selects the letter it left (the `a` of a fraction), so the next typing replaces it. `boxRef` is the box they write in.
export function FormulaKeys({boxRef, ariaLabel, value, onChange}) {
  const markUndo = useUndoMark();
  const insert = (piece) => {
    const box = boxRef.current;
    const start = box ? box.selectionStart : (value || "").length;
    const end = box ? box.selectionEnd : start;
    const placed = insertFormulaPiece(value, start, end, piece);
    markUndo(`${piece.label} added`);
    onChange(placed.value);
    requestAnimationFrame(() => {      // after the box shows the new text
      if (boxRef.current) {
        boxRef.current.focus();
        boxRef.current.setSelectionRange(...placed.selection);
      }
    });
  };
  return (
    <div className="formula-keys" role="group" aria-label={`Maths keys of ${ariaLabel}`}>
      {FORMULA_PIECE_LIST.map((piece) => (
        <Button key={piece.label} size="compact-md" variant="default" className="formula-key" aria-label={`Add ${piece.label} to ${ariaLabel}`}
                title={piece.label} onMouseDown={(event) => event.preventDefault()} onClick={() => insert(piece)}>{piece.sign}</Button>
      ))}
    </div>
  );
}

// A formula in a textarea, with the maths keys under it, always open.
function FormulaBox({ariaLabel, value, onChange}) {
  const boxRef = useRef(null);
  const length = (value || "").length;
  const isTooLong = length > MAX_FORMULA_CHARS;
  return (
    <>
      <Textarea ref={boxRef} rows={2} aria-label={ariaLabel} name={nameInput(ariaLabel)} classNames={{input: "json-input"}} value={value ?? ""}
                label={<span className="field-label-row">Formula
                  <Text span size="xs" c={isTooLong ? "red" : "dimmed"} fw={isTooLong ? 700 : 400}>{length}/{MAX_FORMULA_CHARS}</Text></span>}
                onChange={(event) => onChange(event.currentTarget.value)} />
      <FormulaPreview value={value} label={`${ariaLabel} as it is drawn`} />
      <MatrixGrids ariaLabel={ariaLabel} value={value} onChange={onChange} />
      <FormulaKeys boxRef={boxRef} ariaLabel={ariaLabel} value={value} onChange={onChange} />
    </>
  );
}

// Each matrix of the formula as a grid of boxes, one per entry, with a row and a column to add or take off: the
// person changes an entry without finding it between `&` and `\\` in the LaTeX.
function MatrixGrids({ariaLabel, value, onChange}) {
  const markUndo = useUndoMark();
  const count = findMatrices(value).length;
  return Array.from({length: count}, (_, matrixIndex) => {
    const grid = readMatrixGrid(value, matrixIndex);
    const name = count > 1 ? `matrix ${matrixIndex + 1}` : "the matrix";
    const write = (next) => onChange(writeMatrixGrid(value, matrixIndex, next));
    const resize = (change, notice) => { markUndo(notice); write(resizeMatrixGrid(grid, change)); };
    return (
      <div key={matrixIndex} className="matrix-grid" role="group" aria-label={`${ariaLabel}, ${name}`}>
        <Text size="xs" fw={500}>Entries of {name}</Text>
        <div className="matrix-grid-cells" style={{gridTemplateColumns: `repeat(${grid[0].length}, minmax(3rem, 1fr))`}}>
          {grid.map((row, rowIndex) => row.map((entry, columnIndex) => (
            <TextInput key={`${rowIndex}-${columnIndex}`} size="xs" value={entry}
                       aria-label={`${ariaLabel}, ${name}, row ${rowIndex + 1} column ${columnIndex + 1}`}
                       onChange={(event) => write(grid.map((cells, at) => (at === rowIndex
                         ? cells.map((old, place) => (place === columnIndex ? event.currentTarget.value : old)) : cells)))} />
          )))}
        </div>
        <div className="matrix-grid-buttons">
          <Button size="compact-xs" variant="default" onClick={() => resize("row", `Row added to ${name}`)}>+ Row</Button>
          <Button size="compact-xs" variant="default" onClick={() => resize("column", `Column added to ${name}`)}>+ Column</Button>
          <Button size="compact-xs" variant="default" disabled={grid.length < 2}
                  onClick={() => resize("-row", `Last row of ${name} removed`)}>Remove the last row</Button>
          <Button size="compact-xs" variant="default" disabled={grid[0].length < 2}
                  onClick={() => resize("-column", `Last column of ${name} removed`)}>Remove the last column</Button>
        </div>
      </div>
    );
  });
}

// The formula drawn as the person types it, in the browser's own maths markup; nothing while the box is empty.
export function FormulaPreview({value, label}) {
  if (!String(value || "").trim()) {
    return null;
  }
  const draw = (node, key) => createElement(node.tag, {key}, node.text !== undefined ? node.text : node.children.map(draw));
  const tree = readFormulaTree(value);
  return (
    <div className="formula-preview" role="img" aria-label={label}>
      {createElement("math", {display: "block"}, tree.children.map(draw))}
    </div>
  );
}

// The buttons of a thing's card; `shownName` is what the thing shows ("Word: Haus"), so the Undo notice says what went.
function ItemButtons({name, shownName, index, count, onMove, onCopy, onRemove}) {
  const markUndo = useUndoMark();
  return (
    <div className="item-buttons">
      {index > 0 && <ItemIconButton icon="up" label={`Move ${name} earlier in the list`} onClick={() => onMove(-1)} />}
      {index < count - 1 && <ItemIconButton icon="down" label={`Move ${name} later in the list`} onClick={() => onMove(1)} />}
      {onCopy && <ItemIconButton icon="copy" label={`Copy ${name}`} onClick={onCopy} />}
      <RemoveButton label={`Remove ${name}`} onClick={() => { markUndo(`Removed ${shownName}`); onRemove(); }} />
    </div>
  );
}

function BoardGroup({data, onData}) {
  return (
    <Group title="The board">
      <Checkbox label="The teacher writes the title in this scene" aria-label="Title written" name="title-written" checked={Boolean(data.title_written)}
                onChange={(event) => onData({title_written: event.currentTarget.checked || undefined})} />
      <ColourControl label="Line under the title" ariaLabel="Line under the title" value={data.underline || ""} optionList={LINE_OPTIONS} swatchDict={CHALK_SWATCH_COLOURS}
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
  const markUndo = useUndoMark();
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
          <ItemButtons name={`part ${index + 1}`} shownName={sayBoardItem(data, {kind: "part", id: part})} index={index} count={partList.length}
                       onMove={(direction) => setData({parts: moveItem(partList, index, direction)})}
                       onRemove={() => onScene(removePart(scene, part))} />
        </div>
      ))}
      {partList.length < MAX_PARTS && (
        <Button size="compact-md" variant="default" aria-label="Add part"
                onClick={() => { markUndo(partList.length === 0 ? "Two parts added" : "Part added"); setData({parts: addPart(partList)}); }}>+ Part</Button>
      )}
      {partList.length > 1 && (
        <NativeSelect label="The camera starts on" aria-label="The camera starts on" name="camera-starts-on" value={data.starts_on || ""}
                      data={[{value: "", label: `${partList[0]} (the first)`}, ...toOptions(partList)]}
                      onChange={(event) => setData({starts_on: event.currentTarget.value || undefined})} />
      )}
    </Group>
  );
}

function CellCard({scene, cell, index, onScene, entry, limits}) {
  const markUndo = useUndoMark();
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
  // on a full board the cards' settings fold, so the list stays short; the picked thing's card opens
  const isPicked = pickedKey === `cell:${cell.id}`;
  const isSettingsOpen = isPicked || cellList.length <= FOLD_AFTER_CELLS;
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
      <Disclosure className="cell-more" title="Look and place on the board" isOpen={isSettingsOpen}>
      {isWritten && (
        <>
          <TextBox label="Meaning, written small under it" ariaLabel={`${place} meaning`} value={cell.note} maxLength={limits.noteChars}
                   onChange={(note) => setCell({note})} />
          <div className="field-row">
            <NativeSelect label="Frame" aria-label={`${place} frame`} name={nameInput(`${place} frame`)} value={cell.frame || "none"} data={toOptions(FRAME_LIST)}
                          onChange={(event) => setCell({frame: event.currentTarget.value === "none" ? undefined : event.currentTarget.value})} />
            <ColourControl label="Chalk" ariaLabel={`${place} chalk`} value={cell.colour || ""} optionList={COLOUR_OPTIONS} swatchDict={CHALK_SWATCH_COLOURS}
                           onChange={(value) => setCell({colour: value})} />
            {cell.underline ? (
              <ColourControl label="Line under it" ariaLabel={`${place} line`} value={cell.underline} optionList={LINE_OPTIONS} swatchDict={CHALK_SWATCH_COLOURS}
                             onChange={(value) => setCell({underline: value})} />
            ) : (
              <Button size="compact-sm" variant="default" aria-label={`Underline ${place}`}
                      onClick={() => { markUndo("Line added under it"); onScene({...scene, data: toggleUnderline(data, {kind: "cell", id: cell.id})}); }}>
                Underline it
              </Button>
            )}
            <ColourControl label="Colour of the ring the voice draws" ariaLabel={`${place} ring chalk`} value={cell.mark || ""} optionList={MARK_OPTIONS} swatchDict={CHALK_SWATCH_COLOURS}
                           onChange={(value) => setCell({mark: value})} />
          </div>
        </>
      )}
      <div className="field-row">
        {/* a word put somewhere by hand stands out of the rows: its card offers the way back instead of a row */}
        {cell.at ? (
          <Button size="compact-sm" variant="default" aria-label={`Put ${place} back in its row`}
                  onClick={() => { markUndo("Put back on the board"); onScene({...scene, data: setItemPlace(data, {kind: "cell", id: cell.id}, undefined)}); }}>
            Put it back in its row
          </Button>
        ) : (
          <NativeSelect label="Row on the board" aria-label={`${place} row`} name={nameInput(`${place} row`)} value={String(cell.stage ?? 1)}
                        data={Array.from({length: MAX_STAGE}, (_, number) => ({value: String(number + 1), label: number === 0 ? "1 (top)" : String(number + 1)}))}
                        onChange={(event) => setCell({stage: Number(event.currentTarget.value)})} />
        )}
        {partList.length === 0 && (
          <Button size="compact-sm" variant="default" aria-label={`Put ${place} on a part of its own`}
                  onClick={() => {
                    markUndo("Two parts added");
                    const parts = addPart(partList);
                    onScene({...scene, data: {...data, parts, cells: cellList.map((old, other) => (other === index ? {...old, part: parts[1]} : old))}});
                  }}>
            Put it on a part of its own
          </Button>
        )}
        {partList.length > 0 && (
          <NativeSelect label="Part of the board" aria-label={`${place} part`} name={nameInput(`${place} part`)} value={cell.part || ""}
                        data={[{value: "", label: `${partList[0]} (the first)`}, ...toOptions(partList)]}
                        onChange={(event) => {
                          markUndo(`Moved to ${event.currentTarget.value || partList[0]}`);
                          setCell({part: event.currentTarget.value});
                        }} />
        )}
      </div>
      <Text size="xs" c="dimmed" className="field-hint">
        Things with 1 stand first on the board (at the top of a tall board, on the left of a wide one), then 2, 3 and 4.
      </Text>
      </Disclosure>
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
      <ItemButtons name={place.toLowerCase()} shownName={sayCellName(cell)} index={index} count={cellList.length}
                   onMove={(direction) => onScene({...scene, data: {...data, cells: moveItem(cellList, index, direction)}})}
                   onCopy={() => onScene({...scene, data: {...data, cells: duplicateCell(cellList, index)}})}
                   onRemove={() => onScene(removeItem(scene, "cell", cell.id))} />
    </div>
  );
}

// The line and button that remove what is left of the tool's example (`exampleData`), with Undo.
function ExampleLine({scene, onScene, exampleData}) {
  const markUndo = useUndoMark();
  const leftCount = listExampleThingsLeft(scene.data, exampleData).length;
  if (leftCount === 0) {
    return null;
  }
  return (
    <div className="example-left">
      <Text size="xs" c="dimmed">{leftCount === 1 ? "1 thing of the example is still on the board." : `${leftCount} things of the example are still on the board.`}</Text>
      <Button size="compact-md" variant="default"
              onClick={() => { markUndo("Example removed"); onScene(removeExampleThings(scene, exampleData)); }}>Remove the example</Button>
    </div>
  );
}

function CellsGroup({scene, onScene, entry, limits}) {
  const cellList = scene.data.cells || [];
  return (
    <Group title="Words, formulas and diagrams" count={cellList.length}>
      {cellList.map((cell, index) => <CellCard key={index} scene={scene} cell={cell} index={index} onScene={onScene} entry={entry} limits={limits} />)}
      <Text size="xs" c="dimmed">Add a word, a formula or a diagram with the "+ Word", "+ Formula" and diagram buttons by the board.</Text>
      <LimitLine count={cellList.length} limit={limits.cellCount} what="words, formulas and diagrams" />
    </Group>
  );
}

// An arrow's end as a choice of the words, formulas and diagrams, named by what they show, and of the rows, columns and
// entries of their formulas' matrices.
function EndSelect({label, ariaLabel, value, ends, onChange}) {
  const isKnown = ends.thingList.some((thing) => thing.value === value) || ends.placeIdList.includes(value);
  const groupList = [
    {group: "Words, formulas and diagrams", items: ends.thingList},
    ...(ends.placeIdList.length ? [{group: "Rows, columns and entries of a matrix", items: ends.placeList}] : []),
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
  const ends = listArrowEndChoices(data);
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
            <ColourControl label="Chalk" ariaLabel={`Arrow ${index + 1} chalk`} value={arrow.colour || ""} optionList={COLOUR_OPTIONS} swatchDict={CHALK_SWATCH_COLOURS}
                           onChange={(value) => {
                             const {colour, ...rest} = arrow;
                             onScene(replaceArrow(scene, index, value ? {...rest, colour: value} : rest));
                           }} />
          </div>
          <Disclosure className="cell-more" title="More" isOpen={false}>
            <Text size="xs" c="dimmed">An action names it as {findArrowId(arrow)}</Text>
          </Disclosure>
          <ItemButtons name={`arrow ${index + 1}`} shownName={sayBoardItem(data, {kind: "arrow", id: findArrowId(arrow)})} index={index}
                       count={arrowList.length}
                       onMove={(direction) => onScene({...scene, data: {...data, arrows: moveItem(arrowList, index, direction)}})}
                       onRemove={() => onScene(removeArrow(scene, index))} />
        </div>
      ))}
      <Text size="xs" c="dimmed">Draw an arrow with the "Arrow" button by the board: drag from one word to another.</Text>
      <LimitLine count={arrowList.length} limit={limits.arrowCount} what="arrows" />
    </Group>
  );
}

function SentencesGroup({scene, onScene, limits}) {
  const markUndo = useUndoMark();
  const data = scene.data;
  const sentenceList = data.sentences || [];
  const partList = data.parts || [];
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
            <ColourControl label="Chalk" ariaLabel={`Sentence ${index + 1} chalk`} value={sentence.colour || ""} optionList={COLOUR_OPTIONS} swatchDict={CHALK_SWATCH_COLOURS}
                           onChange={(value) => setSentence(index, {colour: value})} />
            {/* the line's chalk shows once there is a line, so the card holds one row of swatches until then */}
            {sentence.underline ? (
              <ColourControl label="Line under it" ariaLabel={`Sentence ${index + 1} line`} value={sentence.underline} optionList={LINE_OPTIONS} swatchDict={CHALK_SWATCH_COLOURS}
                             onChange={(value) => setSentence(index, {underline: value})} />
            ) : (
              <Button size="compact-sm" variant="default" aria-label={`Underline Sentence ${index + 1}`}
                      onClick={() => { markUndo("Line added under it"); onScene({...scene, data: toggleUnderline(data, {kind: "sentence", id: sentence.id})}); }}>
                Underline it
              </Button>
            )}
            <ColourControl label="Colour of the line or ring the voice draws" ariaLabel={`Sentence ${index + 1} ring chalk`} value={sentence.mark || ""}
                           optionList={MARK_OPTIONS} swatchDict={CHALK_SWATCH_COLOURS} onChange={(value) => setSentence(index, {mark: value})} />
          </div>
          <RingWordChoice sentence={sentence} ariaLabel={`Sentence ${index + 1} word to ring`} maxChars={limits.markWordChars}
                          onChange={(word) => { markUndo(word ? `Ring on "${word}"` : "Ring on the whole sentence"); setSentence(index, {mark_word: word}); }} />
          {partList.length > 0 && (
            <NativeSelect label="Part of the board" aria-label={`Sentence ${index + 1} part`} name={`sentence-${index + 1}-part`} value={sentence.part || ""}
                          data={[{value: "", label: `${partList[0]} (the first)`}, ...toOptions(partList)]}
                          onChange={(event) => {
                            markUndo(`Moved to ${event.currentTarget.value || partList[0]}`);
                            setSentence(index, {part: event.currentTarget.value});
                          }} />
          )}
          <Disclosure className="cell-more" title="More" isOpen={false}>
            <IdBox label="Name the animations use for it" ariaLabel={`Sentence ${index + 1} name for the animations`} value={sentence.id}
                   takenList={sentenceList.filter((_, place) => place !== index).map((other) => other.id)}
                   onRename={(id) => onScene(renameItemId(scene, "sentence", sentence.id, id))} />
          </Disclosure>
          <ItemButtons name={`sentence ${index + 1}`} shownName={sayBoardItem(data, {kind: "sentence", id: sentence.id})} index={index}
                       count={sentenceList.length}
                       onMove={(direction) => onScene({...scene, data: {...data, sentences: moveItem(sentenceList, index, direction)}})}
                       onRemove={() => onScene(removeItem(scene, "sentence", sentence.id))} />
        </div>
      ))}
      <LimitLine count={sentenceList.length} limit={limits.sentenceCount} what="sentences" />
    </Group>
  );
}

// What a ring of the sentence goes round: the whole sentence, or one of its own words, each a button, so the word is
// chosen where it is read and never typed a second time. A word saved that the sentence no longer holds stays a button.
function RingWordChoice({sentence, ariaLabel, maxChars, onChange}) {
  const chosen = sentence.mark_word || "";
  const wordList = listRingWords(sentence.text, maxChars);
  const shownList = chosen && !wordList.includes(chosen) ? [...wordList, chosen] : wordList;
  return (
    <div className="ring-word-choice" role="group" aria-label={ariaLabel}>
      <Text size="sm" fw={500}>What the ring goes round</Text>
      <div className="chips">
        {["", ...shownList].map((word) => (
          <Button key={word || "whole"} size="compact-sm" variant={chosen === word ? "filled" : "default"} aria-pressed={chosen === word}
                  onClick={() => { if (chosen !== word) { onChange(word); } }}>
            {word || "The whole sentence"}
          </Button>
        ))}
      </div>
    </div>
  );
}

// The ring button of a picked word or sentence: it rings the thing in the animation the stage shows, or, when the thing is
// written later, in the animation that writes it, and says so.
function RingButton({scene, item, animationIndex, isFilled, isLong, onScene}) {
  const markUndo = useUndoMark();
  const animationList = scene.animations || [];
  const ringIndex = findRingAnimation(animationList, animationIndex, item.id, "write");
  const isRinged = isRingedAt(animationList, ringIndex, item.id);
  const after = ringIndex > animationIndex ? " (after it is written)" : "";
  return (
    <Button size="compact-sm" variant={isFilled && isRinged ? "filled" : "default"} aria-pressed={isRinged}
            onClick={() => {
              markUndo(isRinged ? "Ring taken away" : `Ring added in animation ${ringIndex + 1}`);
              onScene({...scene, animations: toggleRingAt(animationList, ringIndex, item.id)});
            }}>
      {isRinged ? `Ringed in animation ${ringIndex + 1}${isLong ? ": tap to take it away" : ""}` : `Ring it in animation ${ringIndex + 1}${after}`}
    </Button>
  );
}

// The laser button of a picked word, formula, diagram or sentence, beside the ring button: it makes the laser point at the thing
// in the animation the stage shows, or, when the thing is written later, in the animation that writes it, and says so.
function LaserButton({scene, item, animationIndex, isFilled, onScene}) {
  const markUndo = useUndoMark();
  const animationList = scene.animations || [];
  const laserIndex = findRingAnimation(animationList, animationIndex, item.id, "write");
  const isPointing = ((animationList[laserIndex] || {}).events || [])
    .some((event) => event.action === "point" && (event.targets || []).map(String).includes(String(item.id)));
  const after = laserIndex > animationIndex ? " (after it is written)" : "";
  const name = sayBoardItem(scene.data, item);
  return (
    <Button size="compact-sm" variant={isFilled && isPointing ? "filled" : "default"} aria-pressed={isPointing}
            onClick={() => {
              markUndo(isPointing ? `Laser stops pointing at ${name}` : `Laser points at ${name}`);
              onScene({...scene, animations: toggleLaserAt(animationList, laserIndex, item.id)});
            }}>
      {isPointing ? `Stop pointing at it in animation ${laserIndex + 1}` : `Point at it in animation ${laserIndex + 1}${after}`}
    </Button>
  );
}

// The card at the top of the form for the thing picked on the board: one line that stays in sight (its name and when it is
// written), and under it, scrolling with the form, a button to its own card further down, the buttons for its line, ring
// and laser, and, for a thing dragged from its place, how far and a button that puts it back.
function PickedCard({scene, animationIndex, onScene}) {
  const pickedKey = useContext(PickedItemContext);
  const markUndo = useUndoMark();
  if (!pickedKey) {
    return null;
  }
  const split = pickedKey.indexOf(":");
  const item = {kind: pickedKey.slice(0, split), id: pickedKey.slice(split + 1)};
  const name = sayBoardItem(scene.data, item);
  const moveWords = isMovableKind(item.kind) ? sayMove(readItemMove(scene.data, item)) : "";
  const place = isMovableKind(item.kind) ? readItemPlace(scene.data, item) : undefined;
  const cell = item.kind === "cell" ? (scene.data.cells || []).find((each) => each.id === item.id) : null;
  const order = cell ? (cell.stage ?? 1) : 0;
  const animationList = scene.animations || [];
  const appearAction = item.kind === "arrow" ? "arrow" : WRITTEN_KIND_LIST.includes(item.kind) ? "write" : null;
  const appearIndex = appearAction ? findAppearingAnimation(animationList, item.id, appearAction) : -1;
  const appearChoices = [{value: "-1", label: "On the board from the start"},
                         ...animationList.map((_, index) => ({value: String(index), label: `Animation ${index + 1}`}))];
  const moveAppearing = (index) => {
    markUndo(index < 0 ? `${name} on the board from the start` : `${name} ${appearAction === "arrow" ? "drawn" : "written"} in animation ${index + 1}`);
    onScene({...scene, animations: moveWritingTo(animationList, item.id, index, appearAction)});
  };
  const stepOrder = (step) => {
    markUndo(step < 0 ? "Moved to an earlier row" : "Moved to a later row");
    onScene({...scene, data: {...scene.data, cells: shiftCellOrder(scene.data.cells, item.id, step)}});
  };
  const goToCard = () => {
    const box = findFormBox(document, {item: pickedKey});
    if (box) {
      focusBox(box);
    }
  };
  return (
    // The region holds two blocks and takes no box of its own, so the first block can stay in sight while the form scrolls.
    <div role="region" aria-label="Picked on the board" style={{display: "contents"}}>
      <div className="picked-card" style={{marginBottom: 0, display: "flex", alignItems: "center", gap: 8}}>
        <Text size="sm" fw={600} truncate title={name} style={{flex: 1, minWidth: 0}}>{name}</Text>
        {appearAction && animationList.length > 0 && (
          <>
            <Text size="xs" c="dimmed" style={{flex: "none"}}>{appearAction === "arrow" ? "Drawn in" : "Written in"}</Text>
            <NativeSelect size="xs" w={130} style={{flex: "none"}} aria-label={`When ${name} appears`}
                          value={String(appearIndex)} data={appearChoices} onChange={(change) => moveAppearing(Number(change.currentTarget.value))} />
          </>
        )}
      </div>
      {moveWords && <Text size="xs" c="dimmed">Moved {moveWords}</Text>}
      {place && <Text size="xs" c="dimmed">Stands where you put it: {Math.round(place[0] * 100)}% across, {Math.round(place[1] * 100)}% down the frame</Text>}
      {cell && !place && <Text size="xs" c="dimmed">Row {order} of {MAX_STAGE}</Text>}
      <div className="picked-card-buttons">
        {cell && !place && (
          <>
            <Button size="compact-sm" variant="default" disabled={order <= 1} onClick={() => stepOrder(-1)}>Move up a row</Button>
            <Button size="compact-sm" variant="default" disabled={order >= MAX_STAGE} onClick={() => stepOrder(1)}>Move down a row</Button>
          </>
        )}
        <Button size="compact-sm" variant="default" onClick={goToCard}>Go to its card</Button>
        {(item.kind === "sentence" || (cell && (typeof cell.text === "string" || typeof cell.math === "string"))) && (
          <Button size="compact-sm" variant="default" aria-pressed={isUnderlined(scene.data, item)}
                  onClick={() => {
                    markUndo(isUnderlined(scene.data, item) ? "Line taken away" : "Line added under it");
                    onScene({...scene, data: toggleUnderline(scene.data, item)});
                  }}>
            {isUnderlined(scene.data, item) ? "Take the line away" : "Underline it"}
          </Button>
        )}
        {(item.kind === "cell" || item.kind === "sentence") && (scene.animations || []).length > 0 && (
          <RingButton scene={scene} item={item} animationIndex={animationIndex} isLong onScene={onScene} />
        )}
        {(item.kind === "cell" || item.kind === "sentence") && (scene.animations || []).length > 0 && (
          <LaserButton scene={scene} item={item} animationIndex={animationIndex} onScene={onScene} />
        )}
        {canRemoveBoardItem(item) && (
          <Button size="compact-sm" variant="default" color="red" leftSection={<Icon name="trash" size={14} />}
                  onClick={() => { markUndo(`Removed ${name}`); onScene(removeBoardItem(scene, item)); }}>Remove</Button>
        )}
        {(moveWords || place) && (
          <Button size="compact-sm" variant="default"
                  onClick={() => { markUndo("Put back on the board"); onScene({...scene, data: setItemPlace(scene.data, item, undefined)}); }}>
            Put it back
          </Button>
        )}
      </div>
    </div>
  );
}

// On a phone, the picked thing's few settings under the board, so the board stays in sight while they change: its chalk,
// the animation that brings it in, its ring in the animation the stage shows, and its line under it. `item` is {kind, id}.
export function PickSheet({scene, item, animationIndex, onScene, limits}) {
  const markUndo = useUndoMark();
  const name = sayBoardItem(scene.data, item);
  const chalk = readItemChalk(scene.data, item);
  const animationList = scene.animations || [];
  const appearAction = item.kind === "arrow" ? "arrow" : WRITTEN_KIND_LIST.includes(item.kind) ? "write" : null;
  const appearIndex = appearAction ? findAppearingAnimation(animationList, item.id, appearAction) : -1;
  const canRing = (item.kind === "cell" || item.kind === "sentence") && animationList.length > 0;
  const sentence = item.kind === "sentence" ? (scene.data.sentences || []).find((each) => each.id === item.id) : null;
  const cell = item.kind === "cell" ? (scene.data.cells || []).find((each) => each.id === item.id) : null;
  const canUnderline = item.kind === "sentence" || Boolean(cell && (typeof cell.text === "string" || typeof cell.math === "string"));
  const moveAppearing = (index) => {
    markUndo(index < 0 ? `${name} on the board from the start` : `${name} ${appearAction === "arrow" ? "drawn" : "written"} in animation ${index + 1}`);
    onScene({...scene, animations: moveWritingTo(animationList, item.id, index, appearAction)});
  };
  return (
    <div className="pick-sheet" role="group" aria-label={`Settings of ${name}`}>
      {chalk !== undefined && (
        <ColourControl label="Chalk" ariaLabel={`Chalk of ${name}`} value={chalk} optionList={COLOUR_OPTIONS} swatchDict={CHALK_SWATCH_COLOURS}
                       onChange={(value) => { markUndo("Chalk changed"); onScene({...scene, data: setItemChalk(scene.data, item, value)}); }} />
      )}
      {appearAction && animationList.length > 0 && (
        <div className="pick-sheet-row" role="group" aria-label={`When ${name} appears`}>
          <Text size="sm" fw={500}>{appearAction === "arrow" ? "Drawn in" : "Written in"}</Text>
          {[-1, ...animationList.map((_, index) => index)].map((index) => (
            <Button key={index} size="compact-sm" variant={appearIndex === index ? "filled" : "default"} aria-pressed={appearIndex === index}
                    aria-label={index < 0 ? "On the board from the start" : `Animation ${index + 1}`}
                    onClick={() => { if (appearIndex !== index) { moveAppearing(index); } }}>
              {index < 0 ? "Start" : index + 1}
            </Button>
          ))}
        </div>
      )}
      {(canRing || canUnderline) && (
        <div className="pick-sheet-row">
          {canRing && <RingButton scene={scene} item={item} animationIndex={animationIndex} isFilled onScene={onScene} />}
          {canRing && <LaserButton scene={scene} item={item} animationIndex={animationIndex} isFilled onScene={onScene} />}
          {canUnderline && (
            <Button size="compact-sm" variant={isUnderlined(scene.data, item) ? "filled" : "default"} aria-pressed={isUnderlined(scene.data, item)}
                    onClick={() => {
                      markUndo(isUnderlined(scene.data, item) ? "Line taken away" : "Line added under it");
                      onScene({...scene, data: toggleUnderline(scene.data, item)});
                    }}>
              Underline it
            </Button>
          )}
        </div>
      )}
      {sentence && (
        <RingWordChoice sentence={sentence} ariaLabel={`Word of ${name} to ring`} maxChars={limits.markWordChars}
                        onChange={(word) => {
                          markUndo(word ? `Ring on "${word}"` : "Ring on the whole sentence");
                          onScene({...scene, data: {...scene.data, sentences: scene.data.sentences.map((each) => (each.id === item.id ? {...each, mark_word: word} : each))}});
                        }} />
      )}
    </div>
  );
}

// Give me the name of one thing an animation brings in ({action, target} of listAppearances): "Word: Hallo", with the
// step of a diagram written in steps ("Diagram: ..., step 2").
function sayAppearance(data, {action, target}) {
  if (action === "arrow") {
    return sayBoardItem(data, {kind: "arrow", id: target});
  }
  const [id, step] = target.split(":");
  const kind = WRITTEN_KIND_LIST.find((each) => (data[`${each}s`] || []).some((thing) => String(thing.id) === id));
  const name = kind ? sayBoardItem(data, {kind, id}) : target === "title" ? "The board's title" : target;
  return step ? `${name}, step ${step}` : name;
}

// "When it appears": every animation with the things it brings onto the board, in the order the chalk writes them, each
// with buttons that move it one place earlier or later (into the animation before or after from the ends), one Undo
// step each; and the things no action names, which stand on the board from the first frame.
function AppearanceGroup({scene, onScene}) {
  const markUndo = useUndoMark();
  const animationList = scene.animations || [];
  if (animationList.length === 0) {
    return null;
  }
  const data = scene.data;
  const entryList = listAppearances(animationList);
  const namedSet = new Set(entryList.flatMap((entry) => entry.list.map((each) => (each.action === "arrow" ? each.target : each.target.split(":")[0]))));
  const startList = [...WRITTEN_KIND_LIST.flatMap((kind) => (data[`${kind}s`] || []).filter((thing) => !namedSet.has(String(thing.id)))
    .map((thing) => sayBoardItem(data, {kind, id: thing.id}))),
                     ...(data.arrows || []).filter((arrow) => !namedSet.has(findArrowId(arrow))).map((arrow) => sayBoardItem(data, {kind: "arrow", id: findArrowId(arrow)}))];
  const step = (index, each, by) => {
    markUndo(`${sayAppearance(data, each)} moved ${by < 0 ? "earlier" : "later"}`);
    onScene({...scene, animations: moveAppearance(animationList, index, each.action, each.target, by)});
  };
  return (
    <Group title="When it appears">
      {startList.length > 0 && <Text size="xs" c="dimmed">On the board from the start: {startList.join(", ")}</Text>}
      {entryList.map(({index, list}) => (
        <div key={index} className="appear-animation" role="group" aria-label={`Brought in by animation ${index + 1}`}>
          <Text size="xs" fw={600}>Animation {index + 1}</Text>
          {list.length === 0 && <Text size="xs" c="dimmed">Brings nothing new onto the board</Text>}
          {list.map((each, at) => {
            const name = sayAppearance(data, each);
            return (
              <div key={`${each.action}:${each.target}`} className="appear-row">
                <Text size="sm" className="appear-name">{at + 1}. {name}</Text>
                <Button size="compact-sm" variant="default" aria-label={`Earlier: ${name}`}
                        disabled={moveAppearance(animationList, index, each.action, each.target, -1) === animationList}
                        onClick={() => step(index, each, -1)}>Earlier</Button>
                <Button size="compact-sm" variant="default" aria-label={`Later: ${name}`}
                        disabled={moveAppearance(animationList, index, each.action, each.target, 1) === animationList}
                        onClick={() => step(index, each, 1)}>Later</Button>
              </div>
            );
          })}
        </div>
      ))}
    </Group>
  );
}

// `frame` is the project's size, which the tool's example is drawn at.
// `animationIndex` is the animation the stage shows, which the Picked card's ring is added to.
export function ChalkboardForm({scene, entry, frame, animationIndex = 0, onChange}) {
  const setData = (patch) => onChange({...scene, data: applyPatch(scene.data, patch)});
  const limits = readBoardLimits(entry.dataSchema);
  return (
    <div className="chalkboard-form">
      <PickedCard scene={scene} animationIndex={animationIndex} onScene={onChange} />
      <ExampleLine scene={scene} onScene={onChange} exampleData={copyExampleData(entry, frame)} />
      <BoardGroup data={scene.data} onData={setData} />
      <LookGroup data={scene.data} onData={setData} schema={entry.dataSchema} />
      <PartsGroup scene={scene} onScene={onChange} limits={limits} />
      <CellsGroup scene={scene} onScene={onChange} entry={entry} limits={limits} />
      <ArrowsGroup scene={scene} onScene={onChange} limits={limits} />
      <SentencesGroup scene={scene} onScene={onChange} limits={limits} />
      <AppearanceGroup scene={scene} onScene={onChange} />
    </div>
  );
}
