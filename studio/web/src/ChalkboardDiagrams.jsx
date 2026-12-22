// The two kinds of diagram a chalkboard cell can hold, each with a form of its own: the ready-made diagram (a bar chart, a
// pie, a network ... each with the numbers it needs) and the drawn one (axes, then points, lines, curves, areas, bars,
// circles, arcs, angles, words and rings, each in its own step).
import {useEffect, useRef} from "react";
import {Button, Checkbox, NativeSelect, Text, TextInput} from "@mantine/core";
import {buildEmptyValue} from "./new_item.js";
import {NumberBox, OptionalField, SchemaField, SuggestionContext} from "./SchemaForm.jsx";
import {PAIR_WORD_DICT, addShare, changeShareName, changeShareNumber, isPairedKind, listShareRows, moveShare, removeShare} from "./diagram_pairs.js";
import {CHART_FIELD_DICT, PLOT_PIECE_LIST, countDiagramSteps, startPieceNear, switchChartKind} from "./chalkboard_model.js";
import {ChartKindPicker} from "./ChartKindPicker.jsx";
import {Disclosure} from "./Disclosure.jsx";
import {ColourControl, listColourOptions} from "./ColourControl.jsx";
import {CHALK_SWATCH_COLOURS} from "./theme.js";
import {nameInput} from "./input_name.js";
import {useUndoMark} from "./undo_mark.js";
import {ItemIconButton, RemoveButton} from "./RemoveButton.jsx";

const PAIR = {type: "array", items: {type: "number"}, minItems: 2, maxItems: 2};          // a point [x, y], a range [from, to]
const TRIPLE = {type: "array", items: {type: "number"}, minItems: 3, maxItems: 3};
const PAIR_LIST = {type: "array", items: PAIR};
const NUMBER_OR_MARK = {anyOf: [{type: "number"}, {type: "object", required: ["at"], properties: {
  at: {type: "number"}, name: {type: "string", maxLength: 12}, open: {type: "boolean"}}}]};

// The settings whose shape the contract leaves open, as the board reads them for each kind of ready-made diagram.
const CHART_SHAPE_DICT = {
  regression: {points: PAIR_LIST},
  classes: {a: PAIR_LIST, b: PAIR_LIST, boundary: {type: "array", minItems: 2, maxItems: 2, items: PAIR}},
  vectors: {a: PAIR, b: PAIR},
  scatter_clusters: {groups: {type: "array", items: PAIR_LIST}},
  triangle: {at: {type: "array", minItems: 3, maxItems: 3, items: PAIR}},
  point_3d: {at: TRIPLE},
  network: {at: {type: "object", additionalProperties: PAIR}},
  number_line: {points: {type: "array", items: NUMBER_OR_MARK}, interval: PAIR},
  normal_curve: {shade: PAIR},
};
const CHART_RANGE_SET = new Set(["x", "y"]);
// The settings a ready-made diagram works out for itself when they are left out.
const CHART_OPTIONAL_SET = new Set(["labels", "x", "y", "boundary", "shade", "interval", "open", "angles", "sides"]);
const AXES_OPTIONS = [["2d", "2d: an x axis and a y axis"], ["3d", "3d: x, y and z"], ["1d", "1d: a number line"],
                      ["none", "none: no axes"]];

// A ready-made diagram's settings in a teacher's words; a setting not named here shows its own name.
const CHART_FIELD_NAMES = {names: "Names", values: "Numbers", labels: "Names of the axes"};

function makeLabel(key) {
  return String(key).replace(/_/g, " ");
}

function findChartFieldSchema(chartSchema, kind, field) {
  if (CHART_RANGE_SET.has(field)) {
    return PAIR;
  }
  return (CHART_SHAPE_DICT[kind] || {})[field] || (chartSchema.properties || {})[field];
}

// The edges of a network: each joins two nodes by their names, with a weight when it has one.
function EdgesField({label, nameList, value, onChange}) {
  const markUndo = useUndoMark();
  const edgeList = Array.isArray(value) ? value : [];
  const changeEdge = (index, edge) => onChange(edgeList.map((old, place) => (place === index ? edge : old)));
  const optionList = nameList.map((name) => ({value: name, label: name}));
  return (
    <fieldset className="field-list">
      <legend>{label} <Text span size="xs" c="dimmed">{edgeList.length}</Text></legend>
      {edgeList.map((edge, index) => (
        <div className="list-item" key={index}>
          <div className="field-row">
            <NativeSelect label="from" aria-label={`${label} ${index + 1} from`} name={nameInput(`${label} ${index + 1} from`)} value={String(edge[0] ?? "")}
                          data={[{value: "", label: "(choose)"}, ...optionList]}
                          onChange={(event) => changeEdge(index, [event.currentTarget.value, edge[1], ...edge.slice(2)])} />
            <NativeSelect label="to" aria-label={`${label} ${index + 1} to`} name={nameInput(`${label} ${index + 1} to`)} value={String(edge[1] ?? "")}
                          data={[{value: "", label: "(choose)"}, ...optionList]}
                          onChange={(event) => changeEdge(index, [edge[0], event.currentTarget.value, ...edge.slice(2)])} />
            <NumberBox label="weight" ariaLabel={`${label} ${index + 1} weight`} value={edge[2]} step="any"
                       onChange={(weight) => changeEdge(index, weight === undefined ? edge.slice(0, 2) : [edge[0], edge[1], weight])} />
          </div>
          <div className="item-buttons">
            <RemoveButton label={`Remove ${label} ${index + 1}`}
                          onClick={() => { markUndo("Item removed"); onChange(edgeList.filter((_, place) => place !== index)); }} />
          </div>
        </div>
      ))}
      <Button size="compact-md" variant="default" aria-label={`Add ${label}`}
              onClick={() => { markUndo("Line added"); onChange([...edgeList, [nameList[0] ?? "", nameList[1] ?? nameList[0] ?? ""]]); }}>+ Add</Button>
    </fieldset>
  );
}

// A diagram whose names and numbers go together (a pie's shares, a bar chart's bars): one row for each, its name box, its number
// box and its buttons side by side, and one "+ Add" for a new row. The project still keeps the names and the numbers as two lists.
// The rows share three columns (name, number, buttons), the buttons' column as wide as the widest row's buttons, so every box lines up.
const SHARE_GRID_STYLE = {display: "grid", gridTemplateColumns: "minmax(0, 1fr) 4.5rem max-content", columnGap: 4, rowGap: 6, alignItems: "center"};
const SHARE_ROW_STYLE = {display: "contents"};
const SHARE_BUTTONS_STYLE = {display: "flex", justifyContent: "flex-end", gap: 4};

function SharesField({kind, nameList, valueList, maxRows, nameMaxLength, onChange}) {
  const markUndo = useUndoMark();
  const word = PAIR_WORD_DICT[kind];
  const rowList = listShareRows(nameList, valueList);
  const fieldsetRef = useRef(null);
  const newRowRef = useRef(-1);
  const change = (pair) => onChange(pair.names, pair.values);
  // a new row takes the cursor in its name box, the name selected, so typing replaces it
  useEffect(() => {
    const place = newRowRef.current;
    if (place < 0 || place >= rowList.length) {
      return;
    }
    newRowRef.current = -1;
    const box = fieldsetRef.current?.querySelector(`[data-share-row="${place}"] input`);
    if (box) {
      box.focus();
      box.select();
    }
  });
  return (
    <fieldset className="field-list" ref={fieldsetRef}>
      <legend>{word.many} <Text span size="xs" c="dimmed">{rowList.length}{maxRows ? ` of at most ${maxRows}` : ""}</Text></legend>
      <div style={SHARE_GRID_STYLE}>
      {rowList.length > 0 && (
        <div style={SHARE_ROW_STYLE}>
          <Text size="xs" c="dimmed">Name</Text>
          <Text size="xs" c="dimmed">Number</Text>
          <span />
        </div>
      )}
      {rowList.map((row, index) => (
        <div key={index} style={SHARE_ROW_STYLE} data-share-row={index}>
          <TextInput aria-label={`Names ${index + 1}`} name={nameInput(`Names ${index + 1}`)} value={row.name} maxLength={nameMaxLength}
                     onChange={(event) => change(changeShareName(nameList, valueList, index, event.currentTarget.value))} />
          <NumberBox ariaLabel={`Numbers ${index + 1}`} value={row.number} step="any"
                     onChange={(number) => change(changeShareNumber(nameList, valueList, index, number ?? 0))} />
          <div style={SHARE_BUTTONS_STYLE}>
            {index > 0 && (
              <ItemIconButton icon="up" label={`Move ${word.one} ${index + 1} up`}
                              onClick={() => { markUndo(`Moved ${word.one} ${index + 1} up`); change(moveShare(nameList, valueList, index, -1)); }} />
            )}
            {index < rowList.length - 1 && (
              <ItemIconButton icon="down" label={`Move ${word.one} ${index + 1} down`}
                              onClick={() => { markUndo(`Moved ${word.one} ${index + 1} down`); change(moveShare(nameList, valueList, index, 1)); }} />
            )}
            <RemoveButton label={`Remove ${word.one} ${index + 1}`}
                          onClick={() => { markUndo(`${word.one.charAt(0).toUpperCase()}${word.one.slice(1)} removed`); change(removeShare(nameList, valueList, index)); }} />
          </div>
        </div>
      ))}
      </div>
      {(!maxRows || rowList.length < maxRows) && (
        <Button size="compact-md" variant="default" aria-label={`Add ${word.one}`}
                onClick={() => { markUndo(`Added a ${word.one}`); newRowRef.current = rowList.length; change(addShare(nameList, valueList, word.one)); }}>+ Add</Button>
      )}
    </fieldset>
  );
}

// Whether each end of a number line's interval is left out (a ring), as two boxes.
function OpenEndsField({label, value, onChange}) {
  const ends = Array.isArray(value) ? value : [false, false];
  return (
    <fieldset className="field-tuple">
      <legend>{label}</legend>
      <div className="tuple-row">
        {["left end", "right end"].map((name, index) => (
          <Checkbox key={name} label={`${name} left out`} aria-label={`${label} ${name}`} name={nameInput(`${label} ${name}`)} checked={Boolean(ends[index])}
                    onChange={(event) => onChange(index === 0 ? [event.currentTarget.checked, Boolean(ends[1])] : [Boolean(ends[0]), event.currentTarget.checked])} />
        ))}
      </div>
    </fieldset>
  );
}

// The form of a ready-made diagram: its kind, then only the settings that kind reads.
export function ChartEditor({label, cellId, chart, chartSchema, onChange}) {
  const kindList = chartSchema.properties.kind.enum;
  const fieldList = CHART_FIELD_DICT[chart.kind] || [];
  const changeField = (field, value) => {
    const next = {...chart};
    if (value === undefined || value === "") {
      delete next[field];
    } else {
      next[field] = value;
    }
    onChange(next);
  };
  const stepCount = countDiagramSteps({id: cellId, chart});
  return (
    <div className="diagram-editor">
      <ChartKindPicker label="Kind of diagram" ariaLabel={`${label} kind`} value={chart.kind} kindList={kindList}
                       onPick={(kind) => onChange(switchChartKind(chart, kind))} />
      <Text size="xs" c="dimmed">
        {stepCount === 1 ? "Drawn in one step." : `Drawn in ${stepCount} steps. To bring them in one by one, pick "step 2" and the later steps in an animation's "Writes".`}
      </Text>
      {fieldList.map((field) => {
        const schema = findChartFieldSchema(chartSchema, chart.kind, field);
        const fieldLabel = CHART_FIELD_NAMES[field] || makeLabel(field);
        let control;
        if (chart.kind === "network" && field === "edges") {
          control = <EdgesField label="edges" nameList={(chart.names || []).map(String)} value={chart.edges} onChange={(next) => changeField("edges", next)} />;
        } else if (isPairedKind(chart.kind) && field === "values") {      // the numbers stand beside the names, in one row for each
          return null;
        } else if (isPairedKind(chart.kind) && field === "names") {
          control = <SharesField kind={chart.kind} nameList={chart.names || []} valueList={chart.values || []}
                                 maxRows={chartSchema.properties.names.maxItems} nameMaxLength={chartSchema.properties.names.items.maxLength}
                                 onChange={(names, values) => onChange({...chart, names, values})} />;
        } else if (field === "open") {
          control = <OpenEndsField label="open" value={chart.open} onChange={(next) => changeField("open", next)} />;
        } else if (field === "colour") {     // the diagram's chalk: the same round swatches as a word's
          control = <ColourControl label="Chalk" ariaLabel={`${label} chalk`} value={chart.colour || ""} swatchDict={CHALK_SWATCH_COLOURS}
                                   optionList={listColourOptions(schema, {isRequired: false})} onChange={(next) => changeField("colour", next || undefined)} />;
        } else {
          control = <SchemaField label={fieldLabel} schema={schema} value={chart[field]} isRequired={false}
                                 onChange={(next) => changeField(field, next)} />;
        }
        if (CHART_OPTIONAL_SET.has(field) || (chart.kind === "network" && field === "at")) {
          return (
            <OptionalField key={field} label={fieldLabel} isSet={chart[field] !== undefined}
                           onToggle={(isOn) => changeField(field, isOn ? (field === "open" ? [false, false] : buildEmptyValue(schema)) : undefined)}>
              {control}
            </OptionalField>
          );
        }
        return <div key={field}>{control}</div>;
      })}
    </div>
  );
}

// Give me the schema with a point's name offered before its coordinates wherever a field may hold either: a new entry
// then starts as coordinates, which is what most of them are.
function preferCoordinates(schema) {
  if (Array.isArray(schema)) {
    return schema.map(preferCoordinates);
  }
  if (!schema || typeof schema !== "object") {
    return schema;
  }
  const changed = Object.fromEntries(Object.entries(schema).map(([key, value]) => [key, preferCoordinates(value)]));
  if (changed.anyOf && changed.anyOf.length === 2 && changed.anyOf[0].type === "string" && changed.anyOf[1].type === "array") {
    changed.anyOf = [changed.anyOf[1], changed.anyOf[0]];
  }
  return changed;
}

// The form of a drawn diagram: its axes and ranges, then each kind of piece in its own list.
export function PlotEditor({label, cellId, plot, plotSchema, onChange}) {
  const axes = plot.axes ?? "2d";
  const properties = plotSchema.properties;
  const change = (key, value) => {
    const next = {...plot};
    if (value === undefined || (Array.isArray(value) && value.length === 0 && key !== "x" && key !== "y" && key !== "z")) {
      delete next[key];
    } else {
      next[key] = value;
    }
    onChange(next);
  };
  const pointNameList = (plot.points || []).map((point) => point.name).filter(Boolean);
  const groupNameList = [...new Set((plot.points || []).map((point) => point.group).filter(Boolean))];
  const stepCount = countDiagramSteps({id: cellId, plot});
  const rangeList = axes === "none" || axes === "1d" ? ["x"] : axes === "3d" ? ["x", "y", "z"] : ["x", "y"];
  return (
    <SuggestionContext.Provider value={{through: pointNameList, at: pointNameList, from: pointNameList, to: pointNameList, group: groupNameList}}>
      <div className="diagram-editor">
        <NativeSelect label="Axes" aria-label={`${label} axes`} name={nameInput(`${label} axes`)} value={axes}
                      data={AXES_OPTIONS.map(([value, text]) => ({value, label: text}))}
                      onChange={(event) => change("axes", event.currentTarget.value)} />
        <Checkbox label="One unit as long on x as on y" aria-label={`${label} equal units`} name={nameInput(`${label} equal units`)} checked={plot.equal ?? axes === "none"}
                  onChange={(event) => change("equal", event.currentTarget.checked)} />
        {rangeList.map((axis) => (
          <OptionalField key={axis} label={`${axis} range`} isSet={plot[axis] !== undefined}
                         onToggle={(isOn) => change(axis, isOn ? [-1, 5] : undefined)}>
            <SchemaField label={axis} schema={PAIR} value={plot[axis]} isRequired={false} onChange={(next) => change(axis, next)} />
          </OptionalField>
        ))}
        <SchemaField label="labels" schema={properties.labels} value={plot.labels} isRequired={false}
                     onChange={(next) => change("labels", next)} />
        <OptionalField label="ticks" isSet={plot.ticks !== undefined}
                       onToggle={(isOn) => change("ticks", isOn ? true : undefined)}>
          <SchemaField label="ticks" schema={properties.ticks} value={plot.ticks} isRequired={false} onChange={(next) => change("ticks", next)} />
        </OptionalField>
        {axes === "3d" && (
          <Checkbox label="Thin guide lines from each point to the floor" aria-label={`${label} guides`} name={nameInput(`${label} guides`)} checked={plot.guides ?? true}
                    onChange={(event) => change("guides", event.currentTarget.checked)} />
        )}
        <Text size="xs" c="dimmed">
          {stepCount === 1 ? "Every piece can name its step: the whole diagram is drawn at once now."
            : `Every piece can name its step, 1 to ${stepCount}; an animation's "Writes" brings in step 2 and the later ones.`}
        </Text>
        {PLOT_PIECE_LIST.map((piece) => (
          <Disclosure key={piece.key} className="piece-group" isOpen={(plot[piece.key] || []).length > 0}
                      title={<>{piece.label} <Text span size="xs" c="dimmed">{(plot[piece.key] || []).length}</Text></>}>
            <SchemaField label={piece.key} schema={preferCoordinates(properties[piece.key])} value={plot[piece.key]} isRequired={false}
                         newItem={() => startPieceNear(piece, plot[piece.key] || [])} onChange={(next) => change(piece.key, next)} />
          </Disclosure>
        ))}
      </div>
    </SuggestionContext.Provider>
  );
}
