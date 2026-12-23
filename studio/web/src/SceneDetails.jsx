// The details panel on the right: the settings of the one part of the scene that is chosen. The tool (its title,
// content and the actions on each animation), the words (what the voice says in each animation, and its mood), the avatar, or
// the scene itself (its look and the problems d2v's checks found).
import {Fragment, createContext, useContext, useLayoutEffect, useRef, useState} from "react";
import {Button, NativeSelect, NumberInput, Tabs, Text, Textarea, TextInput} from "@mantine/core";
import {ContentContext, ContentForm, SchemaField} from "./SchemaForm.jsx";
import {MadePictureContext, SmallPicture} from "./PictureField.jsx";
import {findPictureAddress} from "./picture_choice.js";
import {makeFieldLabel} from "./form_problem.js";
import {ChalkboardForm} from "./ChalkboardForm.jsx";
import {Disclosure} from "./Disclosure.jsx";
import {nameInput} from "./input_name.js";
import {LASER_TRACES, groupActionTargets, listBoardTargetChoices, setChalkTargets, setLaserTrace} from "./chalkboard_model.js";
import {findMissingTargets, sayMissingTarget} from "./target_check.js";
import {LookCards} from "./LookCards.jsx";
import {ToolLooks} from "./ToolLooks.jsx";
import {shortUse} from "./ToolPicker.jsx";
import {isExampleContent, isFaceInAnyScene, listExampleWordsLeft, renameScene, takeFaceOffEveryScene, useFaceInEveryScene} from "./experience_model.js";
import {sayAction, sayPart} from "./menu_words.js";
import {listSpeakers} from "./thing_steps.js";
import {readKnownFaces} from "./photo_faces.js";
import {useUndoMark} from "./undo_mark.js";
import {OWN_VOICE, OWN_VOICE_EFFECT, findVoiceModel, hasVoiceSpeed, joinVoiceSpeed, listNarratorVoices, listVoiceSpeeds, splitVoiceSpeed} from "./voice_choices.js";
import {VoiceModelPicker} from "./VoiceModelPicker.jsx";
import {InfoButton} from "./InfoButton.jsx";
import {MOOD_NAMES, hasMoodTags, insertMoodTag} from "./mood_tags.js";
import {changeAnimationMood, findMoodChoice, findPersonalityChoice, isPersonalityChosen, listMoodChoices, listPersonalities, sayPersonality} from "./personality_choices.js";
import {NO_ANNOUNCER, changeLineKind, changeLineName, changeLineSpelling, findAnnouncerChoice, findLineChoice, listAnnouncerProblems, listAnnouncerStyles,
  listKindChoices, sayAnnouncerStyle, setSceneAnnouncer} from "./announcer_choices.js";
import {ItemIconButton, RemoveButton} from "./RemoveButton.jsx";
import {TextCount} from "./TextCount.jsx";
import {isSectionOpen, writeSectionState} from "./section_memory.js";
import {nameTypedBox, sayTargetChange} from "./undo_words.js";
import {listImpossible} from "./impossible_values.js";
import * as api from "./api_client.js";
import {FaceMaker, PictureMaker, VoiceMaker, WordsMaker, buildPictureSource, findFaceUrl, listMadeFaceOptions, sayFace} from "./MakerParts.jsx";
import {
  MAX_TAKE, MAX_TITLE_CHARS, MAX_TITLE_LINE_CHARS, MIN_TAKE, addAnimation, buildNewAction, changeSceneContent, keepHeldActions, switchEventAction, changeSlotTarget, collectTargetChoices,
  changeAnimationTake, completeEvent, describeTargetRule, estimateAnimationSeconds, findTargetNumberRule, formatTargetText, hasOwnTake, listActionTargetIds,
  findNextAction, listBrokenPathSteps, listEventFields, listIdWordByList, listOfferedActions, moveEvent, listPlaceLabels, listSlotPositionLists, listTargetCells, listTargetGroups, listTargetSlots,
  parseTargetText, readCellTarget, readSlotKind, removeBackticks, removeAnimation, replaceAnimation, sayFileName, saySceneTool, splitShortText,
  MAX_SILENT_SECONDS, MIN_SILENT_SECONDS, findSilentSeconds, startWithOwn,
} from "./project_model.js";

const AVATAR_SHAPES = [["none", "None"], ["circle", "Circle"]];
const AVATAR_CORNERS = [["top-right", "Top right"], ["top-left", "Top left"], ["bottom-right", "Bottom right"],
                        ["bottom-left", "Bottom left"]];
const AVATAR_SIZES = [["small", "Small"], ["large", "Large"]];
const LANGUAGES = [["en", "English"], ["de", "German"], ["tr", "Turkish"], ["ar", "Arabic"]];   // the languages d2v has voices for
const PERSONALITY_HELP = "A personality gives every line the mood it is said in, and how strong each mood sounds, with any voice or speech "
  + "model. You write no mood tags: a mood you pick for one animation stays. Choose Custom to write the mood tags yourself, such as "
  + "[excited], or put them in with the buttons under the words.";
const ANNOUNCER_HELP = "An announcer style speaks this scene as an opening: each animation is one line of the announcer, in the style's own "
  + "voice, with its sounds and music under it. Choose a kind for each line, and write a name to shout in the words, such as a model's "
  + "name. The finished sound is made when you make the Full video; the Fast preview speaks the draft voice.";
const TAKE_HELP = "Another number speaks the line again in another way; leave empty for the usual one.";
export const COMPONENT_TABS =[["tool", "Tool"], ["words", "Voice"], ["picture", "Picture"], ["avatar", "Avatar"],
                               ["scene", "Scene"]];

const toOptions = (pairList) => pairList.map(([value, label]) => ({value, label}));
const toNames = (nameList) => nameList.map((name) => ({value: name, label: name}));
// each action in the words of its tool's menu ("Cross out" for cross_out)
const toActionOptions = (nameList, entry) => nameList.map((name) => ({value: name, label: sayAction(entry.name, name, entry.actions?.[name])}));

// A tool's or an action's help text: its sentence in everyday words (`hint`) when the contract has one, else the first
// part of its text without the backticks round code words, and a button for the rest.
function ShortText({text, hint = ""}) {
  const [isOpen, setIsOpen] = useState(false);
  const hasMore = !hint && splitShortText(text).rest !== "";
  return (
    <div className="short-text">
      <Text size="sm" c="dimmed" className="short-text-body">
        {hint || (isOpen ? removeBackticks(text).trim() : shortUse(text))}
      </Text>
      {hasMore && (
        <Button size="compact-xs" variant="subtle" aria-expanded={isOpen} onClick={() => setIsOpen(!isOpen)}>
          {isOpen ? "Less" : "More"}
        </Button>
      )}
    </div>
  );
}

// The targets as a typed line: for an action whose targets are not ids of the content (a cell number, a count, a
// word, a key and a bucket). It keeps what is being typed, and shows the list again when a button changes it.
function TargetText({value, onChange}) {
  const [typed, setTyped] = useState(formatTargetText(value));
  if (formatTargetText(value) !== formatTargetText(parseTargetText(typed))) {
    setTyped(formatTargetText(value));
  }
  return (
    <TextInput label="Targets, typed" name="targets-typed" placeholder="comma separated, or none" value={typed}
               onChange={(event) => {
                 setTyped(event.currentTarget.value);
                 onChange(parseTargetText(event.currentTarget.value));
               }} />
  );
}

const NUMBER_WORDS = {2: "two", 3: "three", 4: "four"};

// What the line under the target buttons says while none is chosen: an action that needs a target (ids, or numbers the
// content counts) says so in red; one that takes any number of targets (none means all of them) says so; one that takes
// typed values says nothing.
function NoTargetLine({need, isRequired, isChosen, minTargets, count = 0, noneMeaning = "all"}) {
  if (isRequired && minTargets > 1 && count < minTargets) {       // a path needs two boxes: one chosen is still short
    return <Text size="xs" c="red">Choose at least {NUMBER_WORDS[minTargets] ?? minTargets}.</Text>;
  }
  if (isChosen) {
    return null;
  }
  if (isRequired) {
    return <Text size="xs" c="red">Choose at least one.</Text>;
  }
  return need === "optional" ? <Text size="xs" c="dimmed">none chosen: {noneMeaning}</Text> : null;
}

// A target in words: the text of the content's part, a number as it is, or the name of a fixed part of the tool ("The grid that stays").
const sayTarget = (id, choice) => (choice ? choice.label : /^[a-z]/.test(id) ? sayPart(id) : id);

// What a target button shows: the part's text and kind when the content has them ("Sign in (button)", its id in the
// tooltip), else the id or number.
// An action whose targets are played in order (`place` is the button's number in that order, 0 while it is not chosen) shows the number
// before the text ("1 Your laptop").
function TargetButton({id, choice, isChosen, place = 0, onToggle}) {
  const text = sayTarget(id, choice);
  const {folder} = useContext(MadePictureContext);
  const address = findPictureAddress(choice?.photo, folder);      // a photo with no words of its own is known by its small picture
  return (
    <Button size={address ? "md" : "compact-sm"} variant={isChosen ? "filled" : "default"} aria-pressed={isChosen} className={address ? "target-photo" : undefined}
            leftSection={address ? <SmallPicture address={address} name="" /> : undefined}
            title={choice ? choice.title : undefined} onClick={() => onToggle(id)}>{place > 0 ? `${place} ${text}` : text}</Button>
  );
}

// One cell of a grid chosen by its row and its column (a heat map's "South" row and "Jul" column), added to the action's targets as the
// two ids joined by the contract's sign. `cells` is {rowList, columnList, join} (listTargetCells); `labelEnd` says whose choice it is.
function CellPicker({cells, labelEnd, onAdd}) {
  const [rowId, setRowId] = useState("");
  const [columnId, setColumnId] = useState("");
  const chosenRow = cells.rowList.some((row) => row.id === rowId) ? rowId : cells.rowList[0].id;
  const chosenColumn = cells.columnList.some((column) => column.id === columnId) ? columnId : cells.columnList[0].id;
  const optionsOf = (partList) => partList.map((part) => ({value: part.id, label: part.label}));
  return (
    <div className="target-slots" role="group" aria-label={`Cell of ${labelEnd}`}>
      <NativeSelect label="Row of a cell" aria-label={`Row of the cell of ${labelEnd}`} name={nameInput(`row of the cell of ${labelEnd}`)} value={chosenRow} data={optionsOf(cells.rowList)}
                    className="target-slot" onChange={(change) => setRowId(change.currentTarget.value)} />
      <NativeSelect label="Column of a cell" aria-label={`Column of the cell of ${labelEnd}`} name={nameInput(`column of the cell of ${labelEnd}`)} value={chosenColumn} data={optionsOf(cells.columnList)}
                    className="target-slot" onChange={(change) => setColumnId(change.currentTarget.value)} />
      <Button size="compact-sm" variant="default" className="target-slot-add" aria-label={`Add the cell of ${labelEnd}`}
              onClick={() => onAdd(`${chosenRow}${cells.join}${chosenColumn}`)}>Add cell</Button>
    </div>
  );
}

// A choice of one value for one place of an action: the ids of a kind (a branch, a layer), fixed words (an arrow's name) or the
// positions of a list at that moment (a node), each as its option; a place that may be left out (`optional`) or hold none (`or_null`)
// starts with an option that says so. A value the options lack stays shown, marked, until another is chosen.
// `placeLabels` says what stands at each position ("Ben (1)").
function SlotChoice({slot, kind, current, choiceList, positionList, placeLabels = {}, labelEnd, onChange}) {
  let optionList;
  if (kind === "ids") {
    const partList = choiceList.filter((choice) => choice.idKind === slot.ids);
    optionList = partList.map((part) => ({
      value: part.id, label: partList.filter((other) => other.label === part.label).length > 1 ? `${part.label} (${part.id})` : part.label,
    }));
  } else if (kind === "names") {
    optionList = slot.names.map((name) => ({value: name, label: sayPart(name)}));
  } else {
    optionList = positionList.map((position) => ({value: String(position), label: placeLabels[position] ?? String(position)}));
  }
  const noneWords = slot.optional ?? slot.or_null;
  const isNone = current === "" && noneWords !== undefined;
  const isKnown = isNone || optionList.some((option) => option.value === current);
  const noneList = noneWords === undefined ? [] : [{value: "", label: noneWords}];
  const shownList = isKnown ? [...noneList, ...optionList]
    : [{value: current, label: current === "" ? "Choose" : `${current} (not in the list)`}, ...noneList, ...optionList];
  return (
    <NativeSelect label={slot.title} aria-label={`${slot.title} of ${labelEnd}`} name={nameInput(`${slot.title} of ${labelEnd}`)} value={current} data={shownList} error={!isKnown}
                  className="target-slot" onChange={(change) => onChange(change.currentTarget.value)} />
  );
}

// The targets of an action whose places each have their own kind (a branch and the commit it starts from, a packet's text and the layer
// it stops at, an arrow and the node it points at, an item and its two places on a matrix): one box for each place, under the title the
// contract gives it, so the targets are saved in the order the page reads them, never in the order of the clicks. A place that takes
// words, a value or a number is a box of its own kind (a text with its length, a number with its range) and a place that takes ids, fixed
// words or the positions of a list is a choice. A value the place does not take, or none, stays shown as such (marked) until another is
// chosen. `choiceList` is every part the content holds (collectTargetChoices), `positionLists` the numbers each place of positions
// chooses from, `hint` the contract's line under the boxes (its `target_hint`, empty when it has none), `labelEnd` says whose boxes they
// are ("action 2 of animation 1").
// `fieldPath` is the action's place in the scene, so each box is found by the thing on the picture it moves (a gauge's reading).
function SlotPicker({slotList, choiceList, positionLists, placeLabelLists = [], value, hint, labelEnd, fieldPath, onChange}) {
  const held = Array.isArray(value) ? value : [];
  const context = {positionLists};
  const changeAt = (place, next) => onChange(changeSlotTarget(slotList, choiceList, value, place, next, context));
  // a place that may be left out and is empty ends the row: the places after it (a range's end) show once it is chosen
  const lastShown = slotList.findIndex((slot, place) => slot.optional !== undefined && (held[place] === undefined || held[place] === null || held[place] === ""));
  const boxOf = (slot, place, schema, shown, onBox) => (
    <div className="target-slot" key={slot.title} data-field-path={`${fieldPath}.targets.${place}`}>
      <SchemaField label={`${slot.title} of ${labelEnd}`} shownLabel={slot.title} schema={schema} value={shown} isRequired={true} onChange={onBox} />
    </div>
  );
  return (
    <>
      <div className="target-slots" role="group" aria-label="Targets">
        {slotList.map((slot, place) => {
          if (lastShown >= 0 && place > lastShown) {
            return null;
          }
          const kind = readSlotKind(slot);
          const current = held[place] === undefined || held[place] === null ? "" : String(held[place]);
          if (kind === "text") {
            return boxOf(slot, place, {type: "string", minLength: 1, maxLength: slot.text, word_sizes: slot.word_sizes}, current, (next) => changeAt(place, next ?? ""));
          }
          if (kind === "value") {
            return boxOf(slot, place, {type: ["string", "number"]}, held[place] ?? "", (next) => changeAt(place, next ?? ""));
          }
          if (kind === "number") {
            const emptied = slot.optional !== undefined ? "" : null;      // a place that may be left out is left out; any other is empty (red), not a number made up
            return boxOf(slot, place, {type: "number", minimum: slot.number.minimum, maximum: slot.number.maximum, shown_as: slot.shown_as, ...(slot.default === undefined ? {} : {default: slot.default})},
                         held[place], (next) => changeAt(place, next === undefined ? emptied : next));
          }
          const isPosition = kind === "positions";
          const noPosition = slot.optional !== undefined ? "" : null;
          return <SlotChoice key={slot.title} slot={slot} kind={kind} current={current} choiceList={choiceList} positionList={positionLists[place] || []} placeLabels={placeLabelLists[place]}
                             labelEnd={labelEnd} onChange={(next) => changeAt(place, isPosition ? (next === "" ? noPosition : Number(next)) : next)} />;
        })}
      </div>
      {hint !== "" && <Text size="xs" c="dimmed" className="field-hint">{hint}</Text>}
    </>
  );
}

// The ids of a tool's content that an action can name, as buttons: in groups when the tool lists them in groups (the
// chalkboard: cells, later steps, sentences, arrows, places, parts), each under its own title, so an action offers only
// the kind of id it can name; else in one row. A typed box stands beside them only for values a button cannot hold, and
// under it the contract's own words for the targets; an action whose targets are a pair of ids (`slotList`) shows one choice for
// each place instead. `rule` is what the contract says of the targets (describeTargetRule),
// `choiceById` the text and kind of the parts the buttons stand for, `hasNumbers` that the buttons are numbers the content
// counts (the stops of an agenda). `cells` (listTargetCells) is the rows and columns of an action that may name one cell of a grid: its
// chosen cells are buttons too, and a choice of a row and a column adds one. An action whose targets are played in order
// (`rule.isOrdered`) numbers its chosen buttons in that order.
function TargetPicker({rule, idList, groupList, choiceById, hasNumbers, slotList, positionLists, placeLabelLists, slotHint, choiceList, cells, brokenStepList = [], labelEnd, fieldPath, value, onChange}) {
  const {need, noneMeaning, hint, maxTargets, minTargets, isAnything, isOfIds, isRequired, isOrdered, startId} = rule;
  if (slotList.length > 0) {
    return <SlotPicker slotList={slotList} choiceList={choiceList} positionLists={positionLists} placeLabelLists={placeLabelLists} value={value} hint={slotHint} labelEnd={labelEnd}
                       fieldPath={fieldPath} onChange={onChange} />;
  }
  const chosen = new Set((value || []).map(String));
  if (need === "none" && chosen.size === 0) {
    return null;                                 // the action takes no target: there is nothing to choose
  }
  const rawById = new Map(idList.map((id) => [String(id), id]));    // a number stays a number in the saved scene
  const toggle = (id) => {
    if (chosen.has(id)) {
      onChange((value || []).filter((old) => String(old) !== id));
    } else {
      const picked = rawById.has(id) ? rawById.get(id) : id;
      const isFirstStep = startId !== undefined && (value || []).length === 0 && id !== startId;     // a walk down a tree starts at its top node
      onChange(maxTargets === 1 ? [picked] : [...(isFirstStep ? [rawById.get(startId) ?? startId] : value || []), picked]);
    }
  };
  const sectionList = groupList || (idList.length > 0 ? [{title: "", idList: idList.map(String)}] : []);
  const knownIds = new Set(sectionList.flatMap((section) => section.idList));
  // named by the action, no longer in the content; an action of typed values (a count, a name and a place) holds words and
  // numbers that are no ids, so none of them is missing
  const chosenCellList = cells ? [...chosen].filter((id) => !knownIds.has(id) && readCellTarget(cells, id) !== null) : [];
  const missingIds = need === "values" ? [] : [...chosen].filter((id) => !knownIds.has(id) && !chosenCellList.includes(id));
  const hasButtons = sectionList.length > 0;
  // an action that names a kind of id, or things by their number, has a button for each it can take: a typed box beside them adds nothing
  const hasTypedBox = ((need === "values" && !((isOfIds || hasNumbers) && hasButtons)) || !hasButtons) && !(isAnything && !hasButtons && chosen.size === 0);
  const missingButtons = missingIds.map((id) => (
    <Button key={`missing-${id}`} size="compact-sm" color="red" variant="outline" aria-pressed={true}
            title="The content has no such id for this action: tap to remove it" onClick={() => toggle(id)}>{id} (missing)</Button>
  ));
  const placeOf = (id) => (isOrdered ? [...chosen].indexOf(id) + 1 : 0);
  const buttonOf = (id) => <TargetButton key={id} id={id} choice={choiceById.get(id)} isChosen={chosen.has(id)} place={placeOf(id)} onToggle={toggle} />;
  const cellButtons = chosenCellList.map((id) => {
    const {rowId, columnId} = readCellTarget(cells, id);
    return <TargetButton key={`cell-${id}`} id={id} choice={{label: `${rowId} | ${columnId}`, title: id}} isChosen={true} place={placeOf(id)} onToggle={toggle} />;
  });
  const tooMany = maxTargets !== undefined && chosen.size > maxTargets;
  const hasCellChoice = cells !== null && cells !== undefined && cells.rowList.length > 0 && cells.columnList.length > 0;
  return (
    <>
      {hasButtons && groupList && (
        <div className="target-groups" role="group" aria-label="Targets">
          {sectionList.map((section) => (
            <div key={section.title} className="target-group" role="group" aria-label={section.title}>
              <Text size="xs" c="dimmed">{section.title}</Text>
              <div className="chips">{section.idList.map(buttonOf)}</div>
            </div>
          ))}
          {(missingIds.length > 0 || cellButtons.length > 0) && <div className="chips">{cellButtons}{missingButtons}</div>}
          <NoTargetLine need={need} isRequired={isRequired} isChosen={chosen.size > 0} minTargets={minTargets} count={chosen.size} noneMeaning={noneMeaning} />
        </div>
      )}
      {hasButtons && !groupList && (
        <div className="chips" role="group" aria-label="Targets">
          {sectionList[0].idList.map(buttonOf)}
          {cellButtons}
          {missingButtons}
          <NoTargetLine need={need} isRequired={isRequired} isChosen={chosen.size > 0} minTargets={minTargets} count={chosen.size} noneMeaning={noneMeaning} />
        </div>
      )}
      {hasCellChoice && <CellPicker cells={cells} labelEnd={labelEnd} onAdd={(cellId) => { if (!chosen.has(cellId)) { toggle(cellId); } }} />}
      {hasTypedBox && <TargetText value={value} onChange={onChange} />}
      {hasTypedBox && !hasButtons && <NoTargetLine need="values" isRequired={isRequired} isChosen={chosen.size > 0} />}
      {(hasTypedBox || hasNumbers) && hint !== "" && !(hasButtons && hint.startsWith("[")) &&<Text size="xs" c="dimmed" className="field-hint">{hint}</Text>}
      {tooMany && (
        <Text size="xs" c="red">{maxTargets === 1 ? "This action takes one target only." : `This action takes at most ${maxTargets} targets.`}</Text>
      )}
      {brokenStepList.map((step) => (
        <Text key={`${step.fromId}>${step.toId}`} size="xs" c="red">
          {step.isBranch ? `${step.toLabel} is not directly below ${step.fromLabel}, so the walk cannot go from one to the other.`
            : `No flow runs from ${step.fromLabel} to ${step.toLabel}, so the path does not light it.`}
        </Text>
      ))}
    </>
  );
}

// Give me the typed JSON object as the compact text the page shows it in, or the empty text when it is not an object.
function formatOptionsText(text) {
  try {
    return JSON.stringify(JSON.parse(text));
  } catch (error) {
    return "";
  }
}

// The settings of an action that its contract describes (`event_fields`: the host that raises a hologram, the label under it, where it
// floats to), each in a box of its own kind: a choice of the hosts of the cast, a text with its length, a choice of words. A setting
// the action does not require is taken out of the action when its box is emptied. `labelEnd` says whose settings they are.
// Each box carries its place in the scene (`fieldPath` "animations.1.events.0", then the setting's key), so a tap on the point a
// tool's page drew for it ("At x" of a trace) puts the cursor there.
function EventFields({fieldList, event, entry, data, animationCount, animationNumber, labelEnd, fieldPath, onChange}) {
  if (fieldList.length === 0) {
    return null;
  }
  const changeField = (key, schema, next) => {
    const updated = {...event};
    if (next === undefined || (next === "" && schema.required !== true)) {
      delete updated[key];
    } else {
      updated[key] = next;
    }
    onChange(updated);
  };
  return (
    <ContentContext.Provider value={{schema: entry.dataSchema, data, animationCount}}>
      <div className="event-fields">
        {fieldList.map(({key, schema}) => (schema.animation_number === true ? (
          // a setting that names an animation (when a ring is wiped off) is a choice of this animation and the later ones
          <NativeSelect key={key} label={schema.title || makeFieldLabel(key)} aria-label={`${schema.title || makeFieldLabel(key)} of ${labelEnd}`}
                        name={`${labelEnd.replaceAll(" ", "-")}-${key}`} value={event[key] === undefined ? "" : String(event[key])}
                        description={schema.hint}
                        data={[{value: "", label: "Never: it stays to the end"},
                               ...Array.from({length: Math.max(0, animationCount - animationNumber + 1)}, (_, step) => String(animationNumber + step))]}
                        onChange={(change) => changeField(key, schema, change.currentTarget.value === "" ? undefined : Number(change.currentTarget.value))} />
        ) : (
          <div key={key} className="event-field" data-field-path={`${fieldPath}.${key}`}>
            <SchemaField label={`${schema.title || makeFieldLabel(key)} of ${labelEnd}`} shownLabel={schema.title || makeFieldLabel(key)}
                         fieldKey={key} schema={schema.animation_number === true ? {...schema, minimum: animationNumber} : schema} value={event[key]} isRequired={schema.required === true}
                         onChange={(next) => changeField(key, schema, next)} />
          </div>
        )))}
      </div>
    </ContentContext.Provider>
  );
}

// The settings of an action besides its targets (the host that raises the hologram, the label under it, when in the
// animation it happens): typed as a JSON object. `hiddenKeys` are settings a control above already sets: they are left out
// of the box and kept in the action.
function ActionOptions({event, hiddenKeys, onChange}) {
  const {action, targets, ...allOptions} = event;
  const options = Object.fromEntries(Object.entries(allOptions).filter(([key]) => !hiddenKeys.includes(key)));
  const kept = Object.fromEntries(Object.entries(allOptions).filter(([key]) => hiddenKeys.includes(key)));
  const optionsText = Object.keys(options).length ? JSON.stringify(options) : "";
  const [typed, setTyped] = useState(optionsText);
  const [isBad, setIsBad] = useState(false);
  if (!isBad && optionsText !== typed.trim() && optionsText !== formatOptionsText(typed)) {
    setTyped(optionsText);
  }
  const [isOpen, setIsOpen] = useState(optionsText !== "");
  return (
    <Disclosure className="more-settings" title="More settings" isOpen={isOpen} onToggle={setIsOpen}>
      <TextInput label="Other settings" name="action-other-settings" placeholder="{}"
                 value={typed} error={isBad ? "Not a JSON object" : undefined}
                 onChange={(change) => {
                   const text = change.currentTarget.value;
                   setTyped(text);
                   if (text.trim() === "") {
                     setIsBad(false);
                     onChange({...kept, action, targets});
                     return;
                   }
                   try {
                     const parsed = JSON.parse(text);
                     const isObject = parsed !== null && typeof parsed === "object" && !Array.isArray(parsed);
                     setIsBad(!isObject);
                     if (isObject) {
                       onChange({...parsed, ...kept, action, targets});
                     }
                   } catch (error) {
                     setIsBad(true);
                   }
                 }} />
    </Disclosure>
  );
}

// The actions the tool plays while one animation is said. Every change of an action is one Undo step. A chalkboard's chip
// changes the scene's animations as a whole (`onAnimationsChange`): a written thing moves out of the other animations.
function AnimationActions({animation, animationIndex, animationCount, animationList, entry, data, earlierEvents, isSelected, onSelect, onAnimationsChange, onChange}) {
  const markUndo = useUndoMark();
  const actionNames = listOfferedActions(entry, data);
  const nextAction = findNextAction(entry, data, animationList);
  const events = animation.events || [];
  // `earlierEvents` are the events of the animations before this one; the ones of this animation before an action are added: a list the actions
  // change (the linked list's nodes) holds what they left, so each action chooses from the nodes at its own moment.
  const playedBefore = (eventIndex) => [...earlierEvents, ...events.slice(0, eventIndex)];
  // The ids an action can name: the chalkboard's by group, else the contract's fixed ones, the numbers it counts, or the
  // ids of the content of the kinds it takes.
  const groupsFor = (action) => (entry.name === "chalkboard" ? groupActionTargets(action, data) : listTargetGroups(entry, action, data));
  const idsFor = (action, eventIndex = events.length) => {
    if (entry.name === "chalkboard") {
      return groupsFor(action).flatMap((group) => group.idList);
    }
    return listActionTargetIds(entry, action, data, playedBefore(eventIndex));
  };
  // the same with the one a new action starts with in front (the outermost shell with an electron, the lowest bit)
  const startIdsFor = (action, eventIndex = events.length) => (entry.name === "chalkboard" ? idsFor(action, eventIndex)
    : startWithOwn(entry, action, idsFor(action, eventIndex), data, playedBefore(eventIndex)));
  const targetsTextOf = (action) => (entry.actions[action] || {}).targets;
  const isNumberedAction = (action) => findTargetNumberRule(entry, action, data) !== null;
  const choiceList = entry.name === "chalkboard" ? listBoardTargetChoices(data) : collectTargetChoices(entry, data);   // "Word: Haus", not its id
  const choiceById = new Map(choiceList.map((choice) => [choice.id, choice]));
  // the buttons of an action that takes places of a list, each with what stands there at that moment
  const placeChoicesFor = (action, eventIndex) => new Map([...choiceById, ...Object.entries(listPlaceLabels(entry, action, null, data, playedBefore(eventIndex))).map(([place, label]) => [place, {label}])]);
  const changeEvent = (eventIndex, event) => onChange({...animation, events: events.map((old, place) => (place === eventIndex ? keepHeldActions(old, event) : old))});
  const where = `animation ${animationIndex + 1}`;
  const changeTargets = (eventIndex, targets) => {
    const oldSet = new Set((events[eventIndex].targets || []).map(String));
    const addedId = targets.map(String).find((id) => !oldSet.has(id));
    const takenId = [...oldSet].find((id) => !targets.map(String).includes(id));
    const nameOf = (id) => sayTarget(id, choiceById.get(id));
    const actionWords = toActionOptions([events[eventIndex].action], entry)[0].label;
    const oldTargets = events[eventIndex].targets || [];
    const changedSlot = entry.name === "chalkboard" ? undefined
      : listTargetSlots(entry, events[eventIndex].action, data).find((_, place) => String(targets[place] ?? "") !== String(oldTargets[place] ?? ""));
    markUndo(sayTargetChange({typedBox: nameTypedBox(changedSlot),
                              addedName: addedId === undefined ? undefined : nameOf(addedId),
                              takenName: takenId === undefined ? undefined : nameOf(takenId), actionWords, where}));
    if (entry.name === "chalkboard") {
      onAnimationsChange(setChalkTargets(animationList, animationIndex, eventIndex, targets));
      return;
    }
    changeEvent(eventIndex, {...events[eventIndex], targets});
  };
  return (
    <div className={isSelected ? "animation selected" : "animation"} onFocus={onSelect}>
      <div className="animation-head"><strong>Animation {animationIndex + 1}</strong>
        <Text size="sm" c="dimmed" className="animation-words">{animation.words || "(no words yet)"}</Text></div>
      {events.map((event, eventIndex) => (
        <div className="event" key={eventIndex} data-field-path={`animations.${animationIndex}.events.${eventIndex}`}>
          <div className="event-head">
            <NativeSelect value={event.action} aria-label={`Action ${eventIndex + 1} of animation ${animationIndex + 1}`} name={`animation-${animationIndex + 1}-action-${eventIndex + 1}`}
                          data={toActionOptions(actionNames.includes(event.action) ? actionNames : [event.action, ...actionNames], entry)} className="event-select"
                          onChange={(change) => {
                            const next = change.currentTarget.value;
                            markUndo(`Action of ${where} changed`);
                            changeEvent(eventIndex, switchEventAction(entry, data, event, next, startIdsFor(next, eventIndex), playedBefore(eventIndex)));
                          }} />
            {eventIndex > 0 && (
              <ItemIconButton icon="up" label={`Move action ${eventIndex + 1} of animation ${animationIndex + 1} up`}
                              onClick={() => { markUndo(`Action of ${where} moved`); onChange(moveEvent(animation, eventIndex, -1)); }} />
            )}
            {eventIndex < events.length - 1 && (
              <ItemIconButton icon="down" label={`Move action ${eventIndex + 1} of animation ${animationIndex + 1} down`}
                              onClick={() => { markUndo(`Action of ${where} moved`); onChange(moveEvent(animation, eventIndex, 1)); }} />
            )}
            <RemoveButton label={`Remove action ${eventIndex + 1} of animation ${animationIndex + 1}`}
                          onClick={() => {
                            markUndo("Action removed");
                            onChange({...animation, events: events.filter((_, place) => place !== eventIndex)});
                          }} />
          </div>
          <ShortText text={(entry.actions[event.action] || {}).does || "not an action of this tool"} hint={(entry.actions[event.action] || {}).hint} />
          <TargetPicker rule={describeTargetRule(entry, event.action, data)} idList={idsFor(event.action, eventIndex)}
                        groupList={groupsFor(event.action)} choiceById={isNumberedAction(event.action) ? placeChoicesFor(event.action, eventIndex) : choiceById} hasNumbers={isNumberedAction(event.action)}
                        slotList={listTargetSlots(entry, event.action, data)} choiceList={choiceList} cells={listTargetCells(entry, event.action, data)}
                        brokenStepList={listBrokenPathSteps(entry, event.action, data, event.targets)}
                        positionLists={listSlotPositionLists(entry, event.action, data, playedBefore(eventIndex))}
                        placeLabelLists={listTargetSlots(entry, event.action, data).map((_, place) => listPlaceLabels(entry, event.action, place, data, playedBefore(eventIndex)))}
                        slotHint={typeof (entry.actions[event.action] || {}).target_hint === "string" ? entry.actions[event.action].target_hint : ""}
                        labelEnd={`action ${eventIndex + 1} of animation ${animationIndex + 1}`} fieldPath={`animations.${animationIndex}.events.${eventIndex}`}
                        value={event.targets} onChange={(targets) => changeTargets(eventIndex, targets)} />
          <EventFields fieldList={listEventFields(entry, event.action)} event={event} entry={entry} data={data} animationCount={animationCount} animationNumber={animationIndex + 1}
                       labelEnd={`action ${eventIndex + 1} of animation ${animationIndex + 1}`} fieldPath={`animations.${animationIndex}.events.${eventIndex}`}
                       onChange={(next) => { markUndo(`Setting of ${where} changed`); changeEvent(eventIndex, next); }} />
          {entry.name === "chalkboard" && event.action === "point" && (
            <NativeSelect label="Laser" aria-label={`Laser of action ${eventIndex + 1} of animation ${animationIndex + 1}`} name={`animation-${animationIndex + 1}-action-${eventIndex + 1}-laser`}
                          value={event.trace || ""} data={LASER_TRACES.map(([value, label]) => ({value, label}))}
                          onChange={(change) => { markUndo(`Laser of ${where} changed`); changeEvent(eventIndex, setLaserTrace(event, change.currentTarget.value)); }} />
          )}
          <ActionOptions event={event} hiddenKeys={[...(entry.name === "chalkboard" && event.action === "point" ? ["trace"] : []),
                                                    ...listEventFields(entry, event.action).map((field) => field.key)]}
                         onChange={(next) => changeEvent(eventIndex, next)} />
        </div>
      ))}
      {events.length === 0 && <Text size="sm" c="dimmed">Nothing new here: the picture stays as it is.</Text>}
      {nextAction && <Button size="compact-md" variant="default" aria-label={`Add action to animation ${animationIndex + 1}`}
              onClick={() => {
                const {action, target} = nextAction;
                markUndo(`Action added to ${where}`);
                onChange({...animation, events: [...events, completeEvent(entry, data, buildNewAction(action, targetsTextOf(action), target === undefined ? startIdsFor(action) : [target], isNumberedAction(action)),
                                                                        undefined, playedBefore(events.length))]});
              }}>+ Action</Button>}
    </div>
  );
}

// What the voice says in one animation, and its mood. With a personality chosen, the personality gives the mood and tags in the words are
// not spoken; with Custom, the buttons under the words put a mood tag in at the caret place.
function AnimationWords({project, scene, sceneSpeakers, animation, animationIndex, animationCount, moods, personalityList, announcerStyles, isSelected, isJustAdded, onCursorIn, onSelect, onChange, onRemove}) {
  const wordsRef = useRef(null);
  const caretAfterTagRef = useRef(null);
  useLayoutEffect(() => {     // the animation was just added: what is typed next is its sentence
    if (isJustAdded) {
      wordsRef.current?.focus();
      onCursorIn();
    }
  }, [isJustAdded]);
  const isAnnouncer = findAnnouncerChoice(scene, announcerStyles) !== NO_ANNOUNCER;
  const isPersonalityGiving = isPersonalityChosen(project, personalityList);
  const line = findLineChoice(animation);
  const kindChoices = listKindChoices(scene, announcerStyles);
  const problemList = isAnnouncer ? listAnnouncerProblems(scene, announcerStyles).filter((problem) => problem.animation === animationIndex + 1) : [];
  useLayoutEffect(() => {     // a tag was inserted: the words box gets the focus back, with the caret right after the tag
    if (caretAfterTagRef.current !== null && wordsRef.current) {
      wordsRef.current.focus();
      wordsRef.current.setSelectionRange(caretAfterTagRef.current, caretAfterTagRef.current);
      caretAfterTagRef.current = null;
    }
  }, [animation.words]);
  const insertTag = (mood) => {
    const inserted = insertMoodTag(animation.words, wordsRef.current ? wordsRef.current.selectionStart : null, mood);
    caretAfterTagRef.current = inserted.caret;
    onChange({...animation, words: inserted.text});
  };
  return (
    <div className={isSelected ? "animation selected" : "animation"} onFocus={onSelect}>
      <div className="animation-head">
        <strong>Animation {animationIndex + 1}</strong>
        <Text size="sm" c="dimmed">{estimateAnimationSeconds(animation, scene).toFixed(1)} s{animation.words.trim() === "" ? " (empty: a pause)" : ""}</Text>
        {isAnnouncer ? (
          <NativeSelect className="mood-select" value={line.kind} aria-label={`Kind of line of animation ${animationIndex + 1}`}
                        name={`animation-${animationIndex + 1}-kind`} data={[{value: "", label: "Choose a kind of line"}, ...kindChoices]}
                        onChange={(event) => onChange(changeLineKind(animation, event.currentTarget.value))} />
        ) : (
          <>
            <NativeSelect className="mood-select" value={animation.speaker || "narrator"} aria-label={`Who speaks animation ${animationIndex + 1}`} name={`animation-${animationIndex + 1}-speaker`}
                          data={[{value: "narrator", label: "Narrator"}, ...sceneSpeakers, {value: "woman", label: "Woman"}, {value: "man", label: "Man"}]}
                          onChange={(event) => onChange({...animation, speaker: event.currentTarget.value})} />
            <NativeSelect className="mood-select" value={findMoodChoice(animation, isPersonalityGiving)} aria-label={`Mood of animation ${animationIndex + 1}`}
                          name={`animation-${animationIndex + 1}-mood`} data={listMoodChoices(moods, isPersonalityGiving)}
                          onChange={(event) => onChange(changeAnimationMood(animation, event.currentTarget.value))} />
          </>
        )}
        {animationCount > 1 && (
          <RemoveButton label={`Remove animation ${animationIndex + 1}`} onClick={onRemove} />
        )}
      </div>
      <Textarea ref={wordsRef} autosize minRows={2} maxRows={6} placeholder="What the voice says in this animation, one sentence" value={animation.words}
                aria-label={`What the voice says in animation ${animationIndex + 1}`} name={`animation-${animationIndex + 1}-words`}
                onChange={(event) => onChange({...animation, words: event.currentTarget.value})} />
      {animation.words.trim() === "" && (
        <NumberInput label={`How long this pause lasts, in seconds (${MIN_SILENT_SECONDS} to ${MAX_SILENT_SECONDS})`}
                     description="Such as a clip that plays with its own sound between two spoken lines"
                     aria-label={`Seconds of animation ${animationIndex + 1}`} name={`animation-${animationIndex + 1}-seconds`}
                     min={MIN_SILENT_SECONDS} max={MAX_SILENT_SECONDS} step={0.1} decimalScale={1} clampBehavior="blur"
                     value={findSilentSeconds(animation, scene)}
                     onChange={(value) => (typeof value === "number" ? onChange({...animation, seconds: value}) : null)} />
      )}
      {!isAnnouncer && (
        <div className="take-row">
          <NumberInput label={<span>Voice take <InfoButton name="Voice take">{TAKE_HELP}</InfoButton></span>} placeholder="The usual one"
                       aria-label={`Voice take of animation ${animationIndex + 1}`} name={`animation-${animationIndex + 1}-take`}
                       min={MIN_TAKE} max={MAX_TAKE} clampBehavior="strict" allowDecimal={false} allowNegative={false} hideControls
                       value={hasOwnTake(animation) ? animation.take : ""}
                       onChange={(value) => onChange(changeAnimationTake(animation, value))} />
        </div>
      )}
      {isAnnouncer && (
        <div className="announcer-line-row">
          <TextInput label="Name to shout" placeholder="A name written in the words" value={line.name} aria-label={`Name to shout in animation ${animationIndex + 1}`}
                     name={`animation-${animationIndex + 1}-name`} onChange={(event) => onChange(changeLineName(animation, event.currentTarget.value))} />
          {line.name && (
            <TextInput label="How the voice should spell it" placeholder="Spoken as written" value={line.spelling}
                       aria-label={`How the voice should spell the name in animation ${animationIndex + 1}`}
                       name={`animation-${animationIndex + 1}-spelling`} onChange={(event) => onChange(changeLineSpelling(animation, event.currentTarget.value))} />
          )}
        </div>
      )}
      {problemList.map((problem) => (
        <Text key={problem.text} size="xs" c="red" fw={700}>{problem.text}</Text>
      ))}
      {!isAnnouncer && !isPersonalityGiving && (
        <div className="mood-tag-row" role="group" aria-label={`Mood tags for animation ${animationIndex + 1}`}>
          {MOOD_NAMES.map((mood) => (
            <Button key={mood} size="compact-xs" variant="default" aria-label={`Insert mood tag ${mood} in animation ${animationIndex + 1}`}
                    onMouseDown={(event) => event.preventDefault()} onClick={() => insertTag(mood)}>{mood}</Button>
          ))}
        </div>
      )}
      {!isAnnouncer && isPersonalityGiving && hasMoodTags(animation.words) && (
        <Text size="xs" c="dimmed">The personality gives the mood, so mood tags in the words are not spoken.</Text>
      )}
      {!isAnnouncer && <VoiceMaker project={project} scene={scene} animation={animation} animationIndex={animationIndex} />}
    </div>
  );
}

// The scene a details panel shows, so that each section is remembered open or folded for that scene.
const SceneKeyContext = createContext("");

// A part of the details a user opens and folds; `isOpen` is how it starts, and the user's choice is remembered per scene.
function Section({title, children, isOpen = true}) {
  const sceneKey = useContext(SceneKeyContext);
  const [isShown, setIsShown] = useState(() => isSectionOpen(sceneKey, title, isOpen));
  return (
    <Disclosure className="section" title={title} isOpen={isShown}
                onToggle={(isNowOpen) => {
                  setIsShown(isNowOpen);
                  writeSectionState(sceneKey, title, isNowOpen);
                }}>
      {children}
    </Disclosure>
  );
}

const MOST_EXAMPLE_WORDS = 4;            // so many words left of the example are named in its line

function ToolSettings({scene, entry, entryList, frame, exampleLook, knownNames, lookColours, madePictures, animationIndex, onAnimationIndex, onEditPlace, onChange, onPickTool,
                       onPickLook}) {
  const exampleWordList = listExampleWordsLeft(scene, entry, frame);
  return (
    <>
      <Section title="Scene title">
        <TextInput aria-label="Scene title" name="scene-title" value={scene.title}
                   label={<span className="field-label-row">Name in the scene list
                     <TextCount length={scene.title.length} maxLength={MAX_TITLE_CHARS} /></span>}
                   description={!entry.showsHeadline ? "Only the name in the scene list: this tool shows no headline in the video."
                     : scene.titleIsDefault ? "Not shown in the video until you change it." : "Shown as the headline of the scene in the video."}
                   onChange={(event) => onChange(renameScene(scene, event.currentTarget.value))} />
        {entry.showsHeadline && (
          <TextInput aria-label="Line under the title" name="scene-title-line" value={scene.titleLine || ""} mt="sm"
                     label={<span className="field-label-row">Line under the title
                       <TextCount length={(scene.titleLine || "").length} maxLength={MAX_TITLE_LINE_CHARS} /></span>}
                     description="Smaller, under the headline: what it is about, such as the models compared."
                     onChange={(event) => onChange({...scene, titleLine: event.currentTarget.value})} />
        )}
      </Section>
      <Section title="Tool">
        <div className="tool-now">
          <div><strong>{saySceneTool(scene)}</strong><ShortText text={entry.useFor} hint={entry.hint} /></div>
          <Button size="compact-md" variant="default" onClick={onPickTool}>Change tool</Button>
        </div>
        <ToolLooks entryList={entryList} current={entry.name} look={exampleLook} onPick={onPickLook} />
      </Section>
      <Section title="Content">
        {isExampleContent(scene, entry, frame)
          ? <Text size="sm" c="dimmed" className="example-line">This is the tool's example: change it to your own.</Text>
          : exampleWordList.length > 0 && (
            <Text size="sm" c="dimmed" className="example-line">
              Still from the example: {exampleWordList.slice(0, MOST_EXAMPLE_WORDS).map((words) => `“${words}”`).join(", ")}
              {exampleWordList.length > MOST_EXAMPLE_WORDS && ` and ${exampleWordList.length - MOST_EXAMPLE_WORDS} more`}.
            </Text>
          )}
        {/* whatever is edited here is on the picture: with the cursor in a box, the picture is asked to show the thing the box belongs
            to, and moves only when it is not on it. The chalkboard moves the picture to what it adds by itself. */}
        <div onFocus={(event) => {
          const place = event.target.closest("[data-field-path]")?.getAttribute("data-field-path");
          if (entry.name !== "chalkboard" && place) {
            onEditPlace(place);
          }
        }}>
          <ContentForm key={`${scene.id}-${scene.template}`} schema={entry.dataSchema} value={scene.data}
                       idWordByList={listIdWordByList(entry)} exampleData={entry.example.data} animationList={scene.animations} frame={frame}
                       faultByPath={listImpossible(entry.name, scene.data, scene.animations)} knownNames={knownNames} lookColours={lookColours} madePictures={madePictures}
                       onChange={(data) => onChange(changeSceneContent(entry, scene, data, {findFaces: (photo) => readKnownFaces(photo, madePictures.folder)}))}>
            {entry.name === "chalkboard" && <ChalkboardForm scene={scene} entry={entry} frame={frame} animationIndex={animationIndex} onChange={onChange} />}
          </ContentForm>
        </div>
      </Section>
      <Section title="Actions on each animation">
        <MadePictureContext.Provider value={madePictures}>
          {scene.animations.map((animation, index) => (
            <AnimationActions key={`${scene.id}-${index}`} animation={animation} animationIndex={index} animationCount={scene.animations.length} entry={entry} data={scene.data}
                         earlierEvents={scene.animations.slice(0, index).flatMap((earlier) => earlier.events || [])} isSelected={index === animationIndex} onSelect={() => onAnimationIndex(index)}
                         animationList={scene.animations} onAnimationsChange={(animations) => onChange({...scene, animations})}
                         onChange={(next) => onChange(replaceAnimation(scene, index, next))} />
          ))}
        </MadePictureContext.Provider>
      </Section>
    </>
  );
}

function WordsSettings({project, scene, catalogue, moods, music, voiceEffects, soundSets, animationIndex, onAnimationIndex, onChange, onProjectChange}) {
  const markUndo = useUndoMark();
  const [addedKey, setAddedKey] = useState("");      // the animation just added here: its words box takes the cursor
  return (
    <>
      <Section title="What the voice says">
        <Text size="sm" c="dimmed" className="animation-explain">
          One animation is one sentence the voice says; the picture changes when the next animation starts.
        </Text>
        {scene.animations.map((animation, index) => (
          <AnimationWords key={`${scene.id}-${index}`} project={project} scene={scene} sceneSpeakers={listSpeakers(catalogue.templates.find((each) => each.name === scene.template), scene.data)} animation={animation} animationIndex={index}
                     animationCount={scene.animations.length} isJustAdded={addedKey === `${scene.id}-${index}`} onCursorIn={() => setAddedKey("")}
                     moods={moods} personalityList={catalogue.personalities} announcerStyles={catalogue.announcerStyles} isSelected={index === animationIndex} onSelect={() => onAnimationIndex(index)}
                     onChange={(next) => onChange(replaceAnimation(scene, index, next))}
                     onRemove={() => {
                       markUndo("Animation removed");
                       onChange(removeAnimation(scene, index));
                       onAnimationIndex(Math.max(0, Math.min(animationIndex, scene.animations.length - 2)));
                     }} />
        ))}
        <Button size="compact-md" variant="default"
                onClick={() => {
                  markUndo("Animation added");
                  onChange(addAnimation(scene));
                  onAnimationIndex(scene.animations.length);
                  setAddedKey(`${scene.id}-${scene.animations.length}`);
                }}>+ Animation</Button>
      </Section>
      <Section title="Write with the model" isOpen={false}>
        <WordsMaker project={project} scene={scene} onChange={onChange} />
      </Section>
      {(catalogue.announcerStyles || []).length > 0 && (
        <Section title="Announcer style" isOpen={findAnnouncerChoice(scene, catalogue.announcerStyles) !== NO_ANNOUNCER}>
          <NativeSelect label={<span>Announcer style for this scene <InfoButton name="Announcer style">{ANNOUNCER_HELP}</InfoButton></span>}
                        aria-label="Announcer style for this scene" name="announcer-style" value={findAnnouncerChoice(scene, catalogue.announcerStyles)}
                        data={listAnnouncerStyles(catalogue.announcerStyles)}
                        onChange={(event) => onChange(setSceneAnnouncer(scene, event.currentTarget.value, catalogue.announcerStyles))} />
          {sayAnnouncerStyle(scene, catalogue.announcerStyles) && (
            <Text size="sm" c="dimmed" className="personality-summary">{sayAnnouncerStyle(scene, catalogue.announcerStyles)}</Text>
          )}
        </Section>
      )}
      <Section title="Language and narrator" isOpen={false}>
        <NativeSelect label="The voice's language, for all scenes" aria-label="Language" name="language" value={project.language}
                      data={toOptions(LANGUAGES)} onChange={(event) => onProjectChange({...project, language: event.currentTarget.value})} />
        <VoiceModelPicker project={project} catalogue={catalogue} onVoiceChange={(voice) => onProjectChange({...project, voice})} />
        <NativeSelect label={<span>Personality, for all scenes <InfoButton name="Personality">{PERSONALITY_HELP}</InfoButton></span>}
                      aria-label="Personality" name="personality" value={findPersonalityChoice(project, catalogue.personalities)}
                      data={listPersonalities(catalogue.personalities)}
                      onChange={(event) => onProjectChange({...project, personality: event.currentTarget.value})} />
        {sayPersonality(project, catalogue.personalities) && (
          <Text size="sm" c="dimmed" className="personality-summary">{sayPersonality(project, catalogue.personalities)}</Text>
        )}
        {project.language === "en" && !findVoiceModel(project.voice, catalogue.speechModels) && (
          <NativeSelect label="The narrator's voice, for all scenes" aria-label="Narrator voice" name="voice" value={splitVoiceSpeed(project.voice).voice}
                        data={listNarratorVoices(isFaceInAnyScene(project))} onChange={(event) => onProjectChange({...project, voice: event.currentTarget.value,
                                                                ...(event.currentTarget.value === OWN_VOICE ? {voiceEffect: OWN_VOICE_EFFECT} : {})})} />
        )}
        {project.language === "en" && hasVoiceSpeed(project.voice) && (
          <NativeSelect label="Speed of the voice, for all scenes" aria-label="Voice speed" name="voice-speed"
                        value={String(splitVoiceSpeed(project.voice).speed)}
                        data={listVoiceSpeeds(project.voice)}
                        onChange={(event) => onProjectChange({...project, voice: joinVoiceSpeed(splitVoiceSpeed(project.voice).voice, Number(event.currentTarget.value))})} />
        )}
        <NativeSelect label="Music under the voice, for all scenes" aria-label="Music" name="music" value={project.music || ""}
                      data={[{value: "", label: "No music"}, ...(music || []).map((track) => ({value: track.id, label: `${track.title}: ${track.mood.split(";")[0]}`}))]}
                      onChange={(event) => onProjectChange({...project, music: event.currentTarget.value})} />
        <NativeSelect label="Sound of the voice, for all scenes" aria-label="Voice effect" name="voice-effect" value={project.voiceEffect || ""}
                      data={[{value: "", label: "Natural voice"}, ...(voiceEffects || []).map((effect) => ({value: effect.id, label: effect.title}))]}
                      onChange={(event) => onProjectChange({...project, voiceEffect: event.currentTarget.value})} />
        {(soundSets || []).length > 0 && (
          <NativeSelect label="Sound effects on what moves, for all scenes" aria-label="Sound effects" name="sound-set"
                        value={project.soundSet || soundSets[0].id}
                        data={soundSets.map((soundSet) => ({value: soundSet.id, label: soundSet.title}))}
                        onChange={(event) => onProjectChange({...project, soundSet: event.currentTarget.value})} />
        )}
      </Section>
    </>
  );
}

function PictureSettings({project, scene, drawingTool, onChange, onProjectChange, onShowOnStage, onAddDrawing}) {
  return (
    <Section title="Make a picture">
      <PictureMaker project={project} scene={scene} drawingTool={drawingTool} onChange={onChange} onProjectChange={onProjectChange}
                    onShowOnStage={onShowOnStage} onAddDrawing={onAddDrawing} />
    </Section>
  );
}

// A choice of face with the chosen face's picture beside it; with no face chosen, the picture is the project's face.
function FaceSelect({project, titles, label, ariaLabel, value, data, onChange}) {
  const shownFace = value || project.face;
  return (
    <div className="face-row">
      <NativeSelect label={label} aria-label={ariaLabel} name={nameInput(ariaLabel)} value={value} data={data} onChange={onChange} />
      <img className="face-thumb" src={findFaceUrl(project, shownFace)} alt={`Face: ${sayFace(project, shownFace, titles)}`} />
    </div>
  );
}

// Every face as a picture card with the words that say who it is, so a face is chosen by looking at it: a tap on a card makes it the project's face.
function FaceGallery({project, titles, faceList, onChoose}) {
  return (
    <Disclosure className="face-gallery" title="See every face" isOpen={false}>
      <div className="face-cards" role="group" aria-label="Faces to choose from">
        {faceList.map((face) => (
          <button type="button" key={face} className="face-card" aria-pressed={project.face === face} onClick={() => onChoose(face)}>
            <img src={findFaceUrl(project, face)} alt="" loading="lazy" />
            <span>{sayFace(project, face, titles)}</span>
          </button>
        ))}
      </div>
    </Disclosure>
  );
}

function AvatarSettings({project, scene, catalogue, onChange, onProjectChange}) {
  const markUndo = useUndoMark();
  const avatar = scene.avatar || {shape: "none"};
  const changeAvatar = (part) => onChange({...scene, avatar: {...avatar, ...part}});
  const titles = catalogue.faceTitles || {};
  const faceOptions = [...catalogue.faces.map((name) => ({value: name, label: sayFace(project, name, titles)})), ...listMadeFaceOptions(project)];
  return (
    <>
      <Section title="Avatar in this scene">
        <div className="segmented" role="radiogroup" aria-label="Avatar shape">
          {AVATAR_SHAPES.map(([shape, label]) => (
            <Button key={shape} role="radio" aria-checked={avatar.shape === shape} variant={avatar.shape === shape ? "filled" : "default"}
                    onClick={() => changeAvatar({shape})}>{label}</Button>
          ))}
        </div>
        {avatar.shape !== "none" && (
          <>
            <div className="field-row">
              <NativeSelect label="Size" aria-label="Avatar size" name="avatar-size" value={avatar.size || "small"} data={toOptions(AVATAR_SIZES)}
                            onChange={(event) => changeAvatar({size: event.currentTarget.value})} />
              <NativeSelect label="Corner" aria-label="Avatar corner" name="avatar-corner" value={avatar.corner || catalogue.kinds[project.kind].avatar.corner}
                            data={toOptions(AVATAR_CORNERS)} onChange={(event) => changeAvatar({corner: event.currentTarget.value})} />
            </div>
            <FaceSelect project={project} titles={titles} label="Face" ariaLabel="Avatar face" value={avatar.face || ""}
                        data={[{value: "", label: `Project face (${sayFace(project, project.face, titles)})`}, ...faceOptions]}
                        onChange={(event) => changeAvatar({face: event.currentTarget.value || undefined})} />
          </>
        )}
      </Section>
      <Section title="Avatar in all scenes">
        <FaceSelect project={project} titles={titles} label="Face for all scenes" ariaLabel="Face for all scenes" value={project.face}
                    data={faceOptions} onChange={(event) => onProjectChange({...project, face: event.currentTarget.value})} />
        <FaceGallery project={project} titles={titles} faceList={catalogue.faces} onChoose={(face) => onProjectChange({...project, face})} />
      </Section>
      <Section title="Face in every scene">
        <Text size="sm" c="dimmed">Gives this scene's face to every scene, so the whole video has one presenter.</Text>
        <Button size="compact-md" variant="default" mt="xs" onClick={() => {
          markUndo("Face for every scene");
          onProjectChange(useFaceInEveryScene(project, avatar.face || project.face));
        }}>Use this face in every scene</Button>
        <Text size="sm" c="dimmed" mt="sm">For a video with no presenter: the face goes from every scene, and new scenes come without one.</Text>
        <Button size="compact-md" variant="default" mt="xs" onClick={() => {
          markUndo("No face in any scene");
          onProjectChange(takeFaceOffEveryScene(project));
        }}>No face in any scene</Button>
      </Section>
      <Section title="Make a face">
        <FaceMaker project={project} scene={scene} onChange={onChange} onProjectChange={onProjectChange} />
      </Section>
    </>
  );
}

function SceneSettings({project, scene, entry, catalogue, findings, onChange, onProjectChange}) {
  const missingList = findMissingTargets(entry, scene);
  return (
    <>
      <Section title="Look">
        <LookCards project={project} scene={scene} catalogue={catalogue} onChange={onChange} onProjectChange={onProjectChange} />
      </Section>
      {(findings.length > 0 || missingList.length > 0) && (
        <Section title="Problems">
          <ul className="findings" aria-label="Problems">
            {missingList.map((missing) => (
              <li key={`${missing.animationIndex}-${missing.eventIndex}-${missing.slotTitle ?? ""}-${missing.id}`}>
                {missing.slotTitle === undefined
                  ? <strong>Animation {missing.animationIndex + 1}: the action {missing.action} names {missing.id}, which the content no longer holds</strong>
                  : <strong>{sayMissingTarget(missing).headline}</strong>}
                <small>{sayMissingTarget(missing).fix}</small>
              </li>
            ))}
            {findings.map((finding, index) => (
              <li key={index}>
                <strong>{finding.detail}</strong>{finding.fix && <small>{finding.fix}</small>}
                {finding.raw && <Disclosure className="finding-more" title="More" isOpen={false}><small>{finding.raw}</small></Disclosure>}
              </li>
            ))}
          </ul>
        </Section>
      )}
    </>
  );
}

export function SceneDetails({project, scene, catalogue, findings, component, onComponent, animationIndex, onAnimationIndex,
                              onEditPlace, onChange, onProjectChange, onPickTool, onPickLook, onShowOnStage, onAddDrawing}) {
  const entry = catalogue.templates.find((item) => item.name === scene.template);
  if (!entry) {
    return <aside className="details"><Text c="red">The tool {scene.template} is not one of the studio's tools.</Text></aside>;
  }
  // what each colour word draws in the scene's look, so a colour box shows swatches of the drawing's own colours
  const look = (catalogue.styleColours || {})[scene.style || project.style];
  const accent = (project.styleColours || {}).accent;
  const lookColours = look ? {text: look.text, ...look.strokes, ...(accent ? {accent} : {})} : null;
  const settingsByComponent = {
    tool: () => <ToolSettings scene={scene} entry={entry} frame={project.resolution} knownNames={catalogue.knownNames} lookColours={lookColours}
                              madePictures={buildPictureSource(project, scene.id, onProjectChange)} animationIndex={animationIndex} onAnimationIndex={onAnimationIndex} onEditPlace={onEditPlace}
                              onChange={onChange} onPickTool={onPickTool} onPickLook={onPickLook} entryList={catalogue.templates}
                              exampleLook={{resolution: project.resolution, style: scene.style || project.style, colours: project.styleColours || {}}} />,
    words: () => <WordsSettings project={project} scene={scene} catalogue={catalogue} moods={catalogue.moods} music={catalogue.music} voiceEffects={catalogue.voiceEffects} soundSets={catalogue.soundSets} animationIndex={animationIndex}
                                onAnimationIndex={onAnimationIndex} onChange={onChange} onProjectChange={onProjectChange} />,
    picture: () => <PictureSettings project={project} scene={scene} drawingTool={catalogue.templates.find((item) => item.name === "svg_drawing")}
                                    onChange={onChange} onProjectChange={onProjectChange} onShowOnStage={onShowOnStage} onAddDrawing={onAddDrawing} />,
    avatar: () => <AvatarSettings project={project} scene={scene} catalogue={catalogue} onChange={onChange}
                                  onProjectChange={onProjectChange} />,
    scene: () => <SceneSettings project={project} scene={scene} entry={entry} catalogue={catalogue} findings={findings}
                                onChange={onChange} onProjectChange={onProjectChange} />,
  };
  return (
    <aside className="details" aria-label="Scene details">
      <Tabs value={component} onChange={onComponent} className="component-tabs">
        <Tabs.List grow aria-label="Part of the scene">
          {COMPONENT_TABS.map(([name, label]) => <Tabs.Tab key={name} value={name}>{label}</Tabs.Tab>)}
        </Tabs.List>
      </Tabs>
      <SceneKeyContext.Provider value={`${project.folder}/${scene.id}`}>
        <Fragment key={`${project.folder}/${scene.id}/${component}`}>{settingsByComponent[component]()}</Fragment>
      </SceneKeyContext.Provider>
    </aside>
  );
}
