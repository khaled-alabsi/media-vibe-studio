// Media Vibe Studio: the start screen, then the editor laid out like PowerPoint: the scenes on the left, the live view
// (the stage, with its timeline) in the middle, the chosen scene's details on the right. The two side panels can be
// dragged wider or narrower, folded away, or both hidden for a stage-only view. On a phone the three are tabs.
import {useEffect, useRef, useState} from "react";
import {Button, Divider, Drawer, Tabs, Text, UnstyledButton} from "@mantine/core";
import {useMediaQuery} from "@mantine/hooks";
import * as api from "./api_client.js";
import * as model from "./project_model.js";
import * as pictureTools from "./picture_tools.js";
import {offerDrawnNames} from "./drawn_names.js";
import {ColorSchemeMenu} from "./ColorSchemeMenu.jsx";
import {ComponentBar} from "./ComponentBar.jsx";
import {PickSheet, PickedItemContext} from "./ChalkboardForm.jsx";
import {Icon} from "./icons.jsx";
import {decideDeleteKey, readKeyPlace} from "./keyboard_shortcuts.js";
import {sayPageProblem} from "./page_problem.js";
import {LiveView} from "./LiveView.jsx";
import {LoginScreen} from "./LoginScreen.jsx";
import {LogoMark} from "./Logo.jsx";
import {MakeMenu} from "./MakeMenu.jsx";
import {buildPictureSource} from "./MakerParts.jsx";
import {PanelHandle} from "./PanelHandle.jsx";
import {PictureChooser} from "./PictureField.jsx";
import {readKnownFaces} from "./photo_faces.js";
import {ProjectName} from "./ProjectName.jsx";
import {DraftDialog} from "./DraftDialog.jsx";
import * as experience from "./experience_model.js";
import * as stageText from "./stage_text.js";
import * as fieldPicking from "./field_pick.js";
import {holdsUnit, readTypedNumber, sayNotNumber} from "./picture_typing.js";
import {readTime, sayNotTime, sayTime} from "./clock_times.js";
import {canResize, resizePicture} from "./picture_size.js";
import {cleanDigits, listCountSteps} from "./counted_things.js";
import {removeStep, sayPointer, sayStep} from "./picked_step.js";
import {settleSchedule} from "./schedule_follow.js";
import {findDataStepWords, isDataStep, listDataSteps, sayDataStep, toggleDataStep} from "./data_steps.js";
import {drawJoin, isMadeByJoining, listJoins} from "./figure_things.js";
import {PLACE_TOOLS, followRules, sayRuleChange} from "./tool_rules.js";
import {findWrittenPath} from "./written_words.js";
import {sayTick} from "./undo_words.js";
import {loadPlaces} from "./PlaceNameField.jsx";
import * as chalkboard from "./chalkboard_model.js";
import {sayCutPaste} from "./paste_limit.js";
import {isArrangedByHand, isMovableKind, keepOthersInPlace, setItemPlace} from "./board_move.js";
import {expandSchemaRefs} from "./schema_rules.js";
import {makeToolMemory, switchTool} from "./look_switch.js";
import {findNewAnimation} from "./shown_animation.js";
import {findFamily} from "./tool_families.js";
import {createLatestOnly} from "./latest_only.js";
import {SceneDetails} from "./SceneDetails.jsx";
import {SceneList} from "./SceneList.jsx";
import {SaveSceneDialog} from "./SaveSceneDialog.jsx";
import {ShareDialog} from "./ShareDialog.jsx";
import {MusicVideoPage} from "./MusicVideoPage.jsx";
import {StartScreen} from "./StartScreen.jsx";
import {setThumbnailsAvailable} from "./thumbnail_client.js";
import {PartBoundary} from "./PartBoundary.jsx";
import {MOTION_MS} from "./theme.js";
import {findSpeakerOfThing, listThingSteps, writeThingStep} from "./thing_steps.js";
import {findComingIn, findExchangedName, findMovedTurn, isThereFromStart, listActionChoices, listOtherAnimations, listThingActions, moveThingAction, sayToggled, toggleThingAction} from "./thing_actions.js";
import {ToolPicker} from "./ToolPicker.jsx";
import {UndoMarkContext} from "./undo_mark.js";
import {usePublishApp, usePublishEditor} from "./webmcp_bridge.js";

const SAVE_WAIT_MS = 600;       // a pause in typing this long saves the project
const PREVIEW_WAIT_MS = 500;    // a pause this long rebuilds the live view of the scene being edited
const checkNewestScene = createLatestOnly(api.checkScene);      // the server draws a scene for its check, one at a time: a check per edit would hold the saves back
const FRESH_FORM_MS = 450;     // the second tap of a double tap on the picture changes nothing in the form the first one opened
const NOTICE_MS = 8000;       // the "Scene deleted. Undo" notice stays this long (the owner asked for some seconds)
const LONG_NOTICE_LETTERS = 26;      // a notice longer than this takes more than three lines beside the Play buttons of a small screen
const PHONE_TABS = [["scenes", "Scenes"], ["view", "View"], ["details", "Details"]];
const PROJECT_HASH = /^#\/project\/([a-z0-9-]+)$/;
const MUSIC_HASH = /^#\/music\/([a-z0-9-]+)$/;   // the address of a music video's page
const PHONE_WIDTH = 820;        // at this width and below the panels are tabs (app.css)
const PHONE_QUERY = `(max-width: ${PHONE_WIDTH}px)`;
const PANEL_STORE_KEY = "mvs-panels";   // the panels' widths and which are folded, kept in this browser (a convenience, never needed)

const TAB_ICONS = {
  scenes: <path d="M4 5h6v6H4z M14 5h6v6h-6z M4 14h6v6H4z M14 14h6v6h-6z" />,
  view: <path d="M4 5h16v14H4z M10 9l5 3-5 3z" />,
  details: <path d="M4 7h10 M18 7h2 M4 17h2 M10 17h10 M14 5v4 M6 15v4" />,
};

function isPhoneLayout() {
  return window.matchMedia(PHONE_QUERY).matches;
}

// Give me the panels' saved state: {scenes, details} widths in pixels (0 or null for the page's own width) and which are folded.
function readStoredPanels() {
  try {
    const stored = JSON.parse(window.localStorage.getItem(PANEL_STORE_KEY) || "null");
    return {scenesWidth: stored && Number(stored.scenesWidth) || null, detailsWidth: stored && Number(stored.detailsWidth) || null,
            isScenesFolded: Boolean(stored && stored.isScenesFolded), isDetailsFolded: Boolean(stored && stored.isDetailsFolded)};
  } catch (error) {
    return {scenesWidth: null, detailsWidth: null, isScenesFolded: false, isDetailsFolded: false};
  }
}

const FOCUS_TRIES = 40;         // frames a request to put the cursor in a box waits for the box to be drawn and its folded group to open

function Editor({catalogue, me, startProject, startTopic = "", startDraft = false, onClose}) {
  const [project, setProject] = useState(startProject);
  const [isPlanning, setIsPlanning] = useState(startTopic !== "" || startDraft);   // the "Draft for me" dialog
  const [focusRequest, setFocusRequest] = useState(null);           // {label} or {textList} of a box the cursor goes to once it is drawn
  const [pickedItem, setPickedItem] = useState(null);               // the thing tapped on the board: {sceneId, kind, id, isDrawn}
  const [pickedField, setPickedField] = useState(null);             // on a phone, the item of another tool tapped on its drawing: {sceneId, field, textField}
  const [choosingPath, setChoosingPath] = useState("");             // the picture box of the picked thing, while another picture is chosen for it
  const [showRequest, setShowRequest] = useState(null);            // the thing the picture is asked to show: {field, isAdded, count}
  const [movedThing, setMovedThing] = useState(null);              // a thing just moved in its list, for the picture to follow it: {before (the scene), field, newField}
  const showCountRef = useRef(0);
  const drawnDataRef = useRef({});                                  // the data of the last drawn picture, by its scene, tool and source
  const [typedNumber, setTypedNumber] = useState(null);            // what is typed under the picture into a picked number: {field, text}
  const typedFieldRef = useRef("");                                 // the picked item whose words are being typed under the drawing: one Undo step
  const [justAddedKey, setJustAddedKey] = useState("");             // the thing just added to the board, until another press: the line under the board says so
  const boardPlacesRef = useRef(null);                              // reads where the board's page drew each of its things and how large
  const [addedKey, setAddedKey] = useState("");                     // the thing the row under the board added last ("cell:word"): its box gets the cursor
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [animationIndex, setAnimationIndex] = useState(0);
  const [previewDict, setPreviewDict] = useState({});
  const [checkDict, setCheckDict] = useState({});   // what d2v refuses only once it draws the scene, by scene id
  const checkToken = useRef(0);
  const [pageProblemDict, setPageProblemDict] = useState({});   // what a tool's page could not draw, by scene id, as {detail, raw}
  const [buildingId, setBuildingId] = useState("");
  const [saveProblem, setSaveProblem] = useState("");   // shown only when a save failed; a save that works says nothing
  const [phoneTab, setPhoneTab] = useState("view");
  const [isFormFresh, setIsFormFresh] = useState(false);      // the form has just come under the finger that opened it
  const [component, setComponent] = useState("tool");
  const [pickMode, setPickMode] = useState("");   // "" | "add" (the bar's All tools: a new scene) | "change" (Change tool: this scene)
  const [isSharing, setIsSharing] = useState(false);
  const [isAdding, setIsAdding] = useState(false);        // on a phone: the sheet with the component bar
  const [undoStepList, setUndoStepList] = useState([]);   // the project as it was before each delete, tool change and remove, the newest last
  const [isSavingScene, setIsSavingScene] = useState(false);   // the "Save as a ready-made scene" dialog is open
  const [readyScenes, setReadyScenes] = useState([]);    // the ready-made scenes, hottest first, read when the picker opens for a new scene
  const [pickError, setPickError] = useState("");          // why a ready-made scene could not be added
  const [notice, setNotice] = useState(null);            // {label} of the last such change, shown with its Undo button for a while
  const [panels, setPanels] = useState(readStoredPanels);
  const [isStageOnly, setIsStageOnly] = useState(false);  // both side panels hidden, the stage as large as the window allows
  const [isResizing, setIsResizing] = useState(false);
  const [playToken, setPlayToken] = useState("");         // "" while no play of all scenes runs; else the scene of the row that plays now
  const [watchVideo, setWatchVideo] = useState("");       // the address of a made video shown on the stage
  const [stagePicture, setStagePicture] = useState(null); // a kept picture shown on the stage for a look: {sceneId, url, title, pointList: [{number, x, y}], line}
  const saveTimer = useRef(null);
  const previewTimer = useRef(null);
  const panelsRef = useRef(null);
  const playRunRef = useRef(0);
  const markedUndo = useRef("");                          // the words a button gave a moment before its change arrives
  const markedNote = useRef("");                          // what its notice says after them, once: Undo's own notice leaves it out
  const pulledPickRef = useRef(null);                     // the thing being moved, at the place it had before: Undo picks it there again
  const undoRef = useRef(null);
  const typedBoxRef = useRef(null);                         // the box being typed in: its typing is one Undo step until the cursor leaves it
  const isTypingOnRef = useRef(false);                      // a further letter of that box is on its way: it makes no Undo step
  const deleteSceneRef = useRef(null);
  const toolMemoryRef = useRef(makeToolMemory());   // what each scene held in a tool it was changed away from, so changing back within the visit brings it again
  const isPhone = Boolean(useMediaQuery(PHONE_QUERY, false, {getInitialValueInEffect: false}));
  const scene = project.scenes[selectedIndex];

  // 1a. Each save sends the save count of the version this window last saved or opened; when another window or person
  // saved in between, this save is still kept and one line says so (it warns, it never stops the save).
  const savedRevisionRef = useRef({folder: project.folder, revision: project.revision ?? 0});
  if (savedRevisionRef.current.folder !== project.folder) {
    savedRevisionRef.current = {folder: project.folder, revision: project.revision ?? 0};
  }
  const latestProjectRef = useRef(project);               // the newest project: a change and a save in one tick must see the same one
  latestProjectRef.current = project;
  const savePromiseRef = useRef(Promise.resolve());       // the saves queue up: the next one starts after the last one stored its revision
  const saveCounted = (next) => {
    const queued = savePromiseRef.current.catch(() => {}).then(() => saveOne(next));
    savePromiseRef.current = queued;
    return queued;
  };
  const saveOne = async (next) => {
    const saved = await api.saveProject({...next, baseRevision: savedRevisionRef.current.revision});
    savedRevisionRef.current = {folder: next.folder, revision: saved && typeof saved.revision === "number" ? saved.revision : savedRevisionRef.current.revision};
    setSaveProblem(saved && saved.changedElsewhere
      ? "This project was also changed in another window. This window's version is saved now; reload to see the other changes only if you want them."
      : "");
  };
  // 1. Every change is saved after a short pause in typing. A change a button marked for undo first keeps the project as it was.
  // `change` is the next project, or a function that gives it from the newest one: for a change that comes later than its click (a file sent to the
  // server), so what was typed meanwhile stays.
  const changeProject = (change) => {
    const next = typeof change === "function" ? change(latestProjectRef.current) : change;
    if (markedUndo.current && !model.isSameProject(project, next)) {
      const label = markedUndo.current;
      setUndoStepList((old) => model.addUndoStep(old, {label, project, selectedIndex, animationIndex, pick: pulledPickRef.current || pickedField}));
      const lost = /action|taken out of/i.test(label) ? "" : model.sayLostActions(project, next, catalogue.templates);     // a button that takes an action away says so itself
      const ruled = next.scenes.map((each) => sayRuleChange(project.scenes.find((old) => old.id === each.id), each)).find(Boolean);
      setNotice({label: model.joinSentences([label, markedNote.current, ruled || lost])});      // the rule's own words say what went and why
    }
    markedUndo.current = "";
    pulledPickRef.current = null;
    setProject(next);
    latestProjectRef.current = next;
    clearTimeout(saveTimer.current);
    saveTimer.current = setTimeout(async () => {
      try {
        await saveCounted(next);
      } catch (error) {
        setSaveProblem(`Not saved: ${error.message}`);
      }
    }, SAVE_WAIT_MS);
  };
  // the ways to make the video read the saved project, so it is saved at once when one of them starts
  const saveNow = async () => {
    clearTimeout(saveTimer.current);
    await saveCounted(latestProjectRef.current);
  };
  const changeScene = (changed) => {
    const next = model.followKindTitle(sceneEntry, project.scenes, scene, followRules(sceneEntry, scene, changed));
    const added = findNewAnimation(scene, next);
    changeProject(model.replaceScene(project, selectedIndex, next));
    if (added >= 0) {
      setAnimationIndex(added);      // a thing added with an animation of its own is seen there
    }
  };
  const reportPageProblem = (sceneId, message) => {
    const failed = project.scenes.find((item) => item.id === sceneId);
    const said = message ? sayPageProblem(message, catalogue.templates.find((item) => item.name === failed?.template), failed?.data) : null;
    setPageProblemDict((old) => (JSON.stringify(old[sceneId] || null) === JSON.stringify(said) ? old : {...old, [sceneId]: said}));
  };
  const select = (index) => {
    setSelectedIndex(index);
    setAnimationIndex(0);
  };
  const applyListChange = ({project: next, index}) => {
    changeProject(next);
    select(index);
  };

  // 1b. Undo: a button calls markUndo with its notice's words right before the change it makes (the mark ends with the
  // click, so a change that never comes marks nothing later); Undo puts back the newest project kept, and saves it.
  // A mark made in a capture handler (typing) lasts until the next task: the change it marks arrives in the bubble
  // handler, and the browser runs queued microtasks between the two.
  const markUndo = (label, {isUntilNextTask = false, note = ""} = {}) => {
    if (isTypingOnRef.current) {
      return;
    }
    markedUndo.current = label;
    markedNote.current = note;
    if (isUntilNextTask) {
      setTimeout(() => { if (markedUndo.current === label) markedUndo.current = ""; }, 0);
    } else {
      queueMicrotask(() => { markedUndo.current = ""; });
    }
  };
  const undo = () => {
    const step = undoStepList[undoStepList.length - 1];
    if (!step) {
      return;
    }
    setUndoStepList(undoStepList.slice(0, -1));
    setNotice({label: `Undone: ${step.label}`, isUndone: true});     // the notice says what came back; it has no Undo of its own
    changeProject(step.project);
    setSelectedIndex(Math.min(step.selectedIndex, step.project.scenes.length - 1));
    setAnimationIndex(step.animationIndex);
    if (step.pick) {
      setPickedField(step.pick);      // the thing that moved back stays the picked one, not the one that took its place
    }
  };
  undoRef.current = undo;
  const deleteSceneAt = (index) => {
    markUndo("Scene deleted");
    applyListChange(model.deleteScene(project, index));
  };
  deleteSceneRef.current = deleteSceneAt;
  const stageKeyRef = useRef(null);
  stageKeyRef.current = {isStageOnly, toggle: () => setIsStageOnly((old) => !old), leave: () => setIsStageOnly(false)};
  useEffect(() => {      // Ctrl+Z and Cmd+Z, except in a box where they undo the typing; F is the stage-only view, Escape leaves it
    const onKeyDown = (event) => {
      const isUndoKey = (event.ctrlKey || event.metaKey) && !event.shiftKey && !event.altKey && event.key.toLowerCase() === "z";
      if (isUndoKey && !model.isTypingIn(event.target)) {
        event.preventDefault();
        undoRef.current();
      }
      const place = readKeyPlace(event.target, model.isTypingIn);
      const press = {key: event.key, ctrl: event.ctrlKey, meta: event.metaKey, alt: event.altKey, shift: event.shiftKey};
      const deleteAction = decideDeleteKey(press, {...place, hasRemovableItem: place.removeButton !== null});
      if (deleteAction === "delete-scene") {      // Delete or Backspace on a scene card removes that scene
        event.preventDefault();
        deleteSceneRef.current(place.sceneIndex);
      } else if (deleteAction === "delete-item") {      // in the details, it removes the animation, action or list row the focus is in
        event.preventDefault();
        place.removeButton.click();
      }
      const isPlainKey = !event.ctrlKey && !event.metaKey && !event.altKey;
      const isTypingRefused = document.querySelector("[data-typing-refused]") !== null;      // letters typed after a double-click that opened no box are words, no shortcut
      if (isPlainKey && event.key.toLowerCase() === "f" && !isTypingRefused && !model.isTypingIn(event.target) && !event.target.closest("[role=dialog]")) {
        event.preventDefault();
        stageKeyRef.current.toggle();
      } else if (event.key === "Escape" && stageKeyRef.current.isStageOnly && !event.target.closest("[role=dialog]")) {
        stageKeyRef.current.leave();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);
  useEffect(() => {      // the picker for a new scene lists the ready-made scenes; a studio that cannot give them shows the tools alone
    if (pickMode !== "add") {
      return;
    }
    setPickError("");
    api.listSceneTemplates().then(setReadyScenes).catch(() => setReadyScenes([]));
  }, [pickMode]);
  useEffect(() => {      // the form's mark follows the item picked on the picture to its new place, and goes with the pick
    const frame = requestAnimationFrame(() => {      // once the form has drawn the list in its new order
      const panel = document.querySelector(".panel-details");
      if (panel) {
        stageText.markPickedItem(panel, pickedField?.field || "");
      }
    });
    return () => cancelAnimationFrame(frame);
  }, [pickedField?.field, scene?.data]);      // a moved item takes the mark along with its card, so it is set again with every change of the content
  useEffect(() => {      // a moved thing is shown where it plays now: in its new animation, else at its own second of this one
    const entry = movedThing && scene && catalogue.templates.find((item) => item.name === scene.template);
    if (!entry || scene.id !== movedThing.before.id || scene === movedThing.before) {
      return;
    }
    setMovedThing(null);
    const newTurn = entry.name === "chalkboard" ? null : findMovedTurn(entry, movedThing.before, scene, movedThing.field, movedThing.newField);
    if (newTurn === null) {
      requestShow(movedThing.newField, true);
    } else {
      setAnimationIndex(newTurn);
    }
  }, [movedThing, scene]);
  useEffect(() => {      // work moved to another box of the form ends the pick on the picture
    if (!pickedField) {
      return undefined;
    }
    const onFocus = (event) => {
      const place = event.target.closest?.(".panel-details [data-field-path]")?.getAttribute("data-field-path");
      const isElsewhere = event.target.closest?.(".panel-details")
        && ![pickedField.field, pickedField.textField].some((path) => path && (place === path || place?.startsWith(`${path}.`)));
      if (isElsewhere) {
        typedFieldRef.current = "";
        setPickedField(null);
      }
    };
    document.addEventListener("focusin", onFocus);
    return () => document.removeEventListener("focusin", onFocus);
  }, [pickedField]);
  useEffect(() => {      // a paste a box cuts at its limit says so, after the change's own notice
    const onPaste = (event) => {
      const text = sayCutPaste(event.target, event.clipboardData?.getData("text") || "");
      if (text) {
        setTimeout(() => setNotice({label: text, isUndone: true}), 0);
      }
    };
    document.addEventListener("paste", onPaste, true);
    return () => document.removeEventListener("paste", onPaste, true);
  }, []);
  useEffect(() => {      // the notice goes after a while; the top bar's Undo stays
    if (!notice) {
      return undefined;
    }
    const timer = setTimeout(() => setNotice(null), NOTICE_MS);
    return () => clearTimeout(timer);
  }, [notice]);
  useEffect(() => {      // the panels' widths are kept in this browser; a browser that refuses keeps them for this visit only
    try {
      window.localStorage.setItem(PANEL_STORE_KEY, JSON.stringify(panels));
    } catch (error) {
      // nothing to do: the widths are a convenience
    }
  }, [panels]);

  // 2. A part of the scene chosen (tapped on the scene, or a tab of the details): its settings open on the right.
  const chooseComponent = (name) => {
    setComponent(name);
    if (isPhoneLayout() && phoneTab !== "details") {
      setPhoneTab("details");
      setIsFormFresh(true);
      setTimeout(() => setIsFormFresh(false), FRESH_FORM_MS);
    }
  };
  const changeTool = (entry) => {
    const changed = switchTool({scene, entry, resolution: project.resolution, project, isExample: isExampleScene, memory: toolMemoryRef.current});
    markUndo(changed.label, {note: changed.note});
    changeScene(changed.scene);
    setAnimationIndex(findFamily(scene.template)?.tools.includes(entry.name) ? Math.min(animationIndex, changed.scene.animations.length - 1) : 0);
    setPickMode("");
    chooseComponent("tool");
  };
  // a tool of the bar, or one chosen in its All tools, is a new scene right after the chosen one; the chosen scene keeps its tool.
  // The part of the scene that was open stays open (the words being written go on in the new scene); the Scene part gives way to Tool.
  const addToolScene = (entry) => {
    markUndo("Scene added");
    applyListChange(model.addScene(project, entry, selectedIndex));
    setPickMode("");
    chooseComponent(component === "scene" ? "tool" : component);
    setPhoneTab("view");      // on a phone the new scene is seen first: its picture is where it is changed
  };
  // a kept picture shown on the stage for a look; on a phone the stage is the View tab, so that tab opens
  const showPictureOnStage = (shown) => {
    setStagePicture(shown);
    setPhoneTab("view");
  };
  // a kept picture turned into a drawing: a new "svg_drawing" scene after the chosen one, drawn from that picture when the video is built
  const addDrawingScene = (file) => {
    const entry = catalogue.templates.find((item) => item.name === "svg_drawing");
    if (!entry) {
      return;
    }
    markUndo("Scene added");
    applyListChange(pictureTools.addDrawingScene(project, entry, selectedIndex, file));
    setStagePicture(null);
    chooseComponent("tool");
  };
  // a ready-made scene is a new scene after the chosen one too: the studio copies its recordings into the project first
  const addReadyScene = async (template) => {
    try {
      const made = await api.useSceneTemplate(project.folder, template.folder, model.makeSceneId(project));
      markUndo("Scene added");
      applyListChange(model.addReadyScene(project, made.scene, made.pictures, selectedIndex, made.accent, made.music));
      setPickMode("");
      chooseComponent(component === "scene" ? "tool" : component);
    } catch (error) {
      setPickError(error.message);
    }
  };
  // the chosen scene kept as a ready-made scene, with the look it is drawn in, the project's accent and the recordings it uses
  const saveSceneAsTemplate = async (name, hint) => {
    const scene = project.scenes[selectedIndex];
    const used = new Set(scene.pictures || []);
    await api.saveSceneTemplate(project.folder, scene, name, hint, scene.style || project.style,
                                (project.styleColours && project.styleColours.accent) || "",
                                (project.pictures || []).filter((picture) => used.has(picture.file)), project.music || "");
    setIsSavingScene(false);
  };
  // A click on the words strip puts the cursor in that animation's words box; a click on a text of the stage, in the box that holds the text.
  // The details panel is shown first (a folded one opens), and the box is looked for as soon as it is drawn.
  const requestFocus = (request) => {
    setIsStageOnly(false);
    setPanels((old) => ({...old, isDetailsFolded: false}));
    setFocusRequest({...request, count: (focusRequest ? focusRequest.count : 0) + 1});
  };
  // The picture is asked to show the thing at `field` of the tool's data. The boxes of a thing just added get the cursor before the page
  // drew it: that keeps the request which waits for the drawing.
  const requestShow = (field, isAdded = false) => setShowRequest((old) => (
    !isAdded && old?.isAdded && (field === old.field || field.startsWith(`${old.field}.`)) ? old
      : {field, isAdded, count: (showCountRef.current += 1)}));
  const editWords = (animation) => {
    chooseComponent("words");
    requestFocus({label: `What the voice says in animation ${animation + 1}`});
  };
  // A tap on a page that names its pieces (the chalkboard's words, arrows, sentences) picks the thing the nearest piece belongs to: it stays
  // picked, marked on the stage and in its card, and its card gets the cursor; a tap on empty board clears the pick and stays on the board.
  // On a phone the pick stays on the board, so the finger can drag it at once; "Open its card" under the board shows the card.
  // On a page that names no pieces, the box holding a text under the tap gets the cursor.
  // `isRevealOnly`: its card is shown and the keyboard stays on the board, whose Delete key takes the picked thing away
  const openPickedCard = (item, textList, isRevealOnly = false) => {
    chooseComponent("tool");
    requestFocus({...(item.kind === "board" ? {textList} : {item: `${item.kind}:${item.id}`}), isRevealOnly});   // the title is the scene's own Title box
  };
  const editStageText = (textList, pick, isPiecePage, landedPick = null, offer = null) => {
    setJustAddedKey("");
    const fieldPick = landedPick && offer ? {...landedPick, offer: {...offer, scene}} : landedPick;
    const item = pick && scene && scene.data ? chalkboard.findBoardItemOfPiece(scene.data, pick.piece) : null;
    if (fieldPick && isPhoneLayout()) {     // on a phone the drawing stays in sight: the item's words, card and removal go under it
      setPickedField({...fieldPick, sceneId: scene.id});
    } else if (fieldPick) {                 // a page that marks its items: the item the tap landed on opens, its text box gets the cursor
      if (fieldPicking.readAnimationPlace(fieldPick.field) >= 0) {   // a point a step names: its animation opens with its actions
        setAnimationIndex(fieldPicking.readAnimationPlace(fieldPick.field));
      }
      chooseComponent("tool");
      requestFocus({...fieldPick, isRevealOnly: true});      // shown in the form; the keyboard stays on the picture
      setPickedField({...fieldPick, sceneId: scene.id});     // the bar on the picture: move, add, remove
    } else if (item) {
      setPickedItem({...item, sceneId: scene.id, isDrawn: pick.isDrawn, textList});
      if (!isPhoneLayout()) {
        openPickedCard(item, textList, item.kind !== "board");
      }
    } else if (isPiecePage) {
      setPickedItem(null);
    } else if (textList.length > 0) {
      chooseComponent("tool");
      requestFocus({textList});
    }
  };
  // the picked thing counts only on its own scene and while the scene still holds it
  const picked = pickedItem && scene && pickedItem.sceneId === scene.id && scene.data && chalkboard.hasBoardItem(scene.data, pickedItem)
    ? {...pickedItem, key: `${pickedItem.kind}:${pickedItem.id}`, name: chalkboard.sayBoardItem(scene.data, pickedItem)}
    : null;
  useEffect(() => {
    if (!focusRequest) {
      return undefined;
    }
    let frame = 0;
    let tries = 0;
    const attempt = () => {
      const panel = document.querySelector(".panel-details");
      const box = panel && stageText.findFormBox(panel, focusRequest);
      // a folded group opens, and the box has its height a moment later; a group still folding up counts as folded, though
      // its box still has a height while it shrinks
      const isFolded = box && stageText.openFoldsAround(box);
      if (box && !isFolded && (stageText.isBoxShown(box) || tries >= FOCUS_TRIES)) {
        if (focusRequest.isRevealOnly) {
          box.scrollIntoView({block: "center"});
        } else {
          stageText.focusBox(box);
          if (focusRequest.field && typeof box.select === "function") {
            box.select();                                 // a thing tapped on the drawing: typing replaces its words ("Browser", not "BrowserPhone")
          }
        }
        stageText.markPickedItem(panel, focusRequest.field || "");
      } else if (tries < FOCUS_TRIES) {
        tries += 1;
        frame = requestAnimationFrame(attempt);
      }
    };
    attempt();
    return () => cancelAnimationFrame(frame);
  }, [focusRequest]);
  // A phone's View tab opens on the whole board: the controls under it scroll, and a view left scrolled down to them (to "Open its card"
  // or a button under the board) would come back with the board's top hidden under the bar above it, where a tap picks nothing.
  useEffect(() => {
    const view = phoneTab === "view" && isPhoneLayout() ? document.querySelector(".live-view") : null;
    if (view) {
      view.scrollTop = 0;
    }
  }, [phoneTab]);
  // the scenes "Draft for me" drafted: they come after the scene the draft was asked for (`afterIndex`); the first of them is chosen,
  // and one Undo takes them all away
  const buildPlannedScenes = (plan, afterIndex) => {
    const built = experience.addPlannedScenes(project, catalogue.templates, plan, afterIndex);
    setIsPlanning(false);
    if (built.count > 0) {
      markUndo("Scenes drafted");
      applyListChange({project: built.project, index: built.index});
    }
  };
  // a scene dragged (in the scene list or on the timeline) or moved with Alt and an arrow key goes to a place; Undo takes it back
  const moveSceneTo = (from, to) => {
    if (from !== to) {
      markUndo("Scene moved");
      applyListChange(experience.moveSceneTo(project, from, to));
    }
  };
  // a component added from the bar, tapped or dropped on the scene (an avatar takes the corner it was dropped in)
  const addComponent = (added, corner) => {
    if (added.kind === "tool") {
      addToolScene(catalogue.templates.find((entry) => entry.name === added.tool));
      return;
    }
    if (added.kind === "avatar") {
      const kindAvatar = catalogue.kinds[project.kind].avatar;
      const avatar = scene.avatar && scene.avatar.shape !== "none" ? scene.avatar : {...kindAvatar, size: "small"};
      changeScene({...scene, avatar: {...avatar, ...(corner ? {corner} : {})}});
    }
    chooseComponent(added.kind);
  };
  // the avatar dragged on the stage to a corner, or its size handle dragged out (large) or in (small)
  const changeAvatar = (part) => changeScene({...scene, avatar: {...scene.avatar, ...part}});

  // 2b. The timeline and the play of all scenes: an animation clicked jumps there; Play all plays every scene in a row from the first.
  const seek = (sceneIndex, animation) => {
    select(sceneIndex);
    setAnimationIndex(animation);
    requestShow("");               // a period of a race the picture stood at is let go, also when its own animation is the one clicked
  };
  const stepScene = (direction) => {
    const next = selectedIndex + direction;
    if (next >= 0 && next < project.scenes.length) {
      select(next);
    }
  };
  const playAll = () => {
    playRunRef.current += 1;
    select(0);
    setPlayToken(`${playRunRef.current}:0`);
  };
  const endScene = () => {      // a scene of the row ended: the next one plays, or the row is over
    if (!playToken) {
      return;
    }
    const next = selectedIndex + 1;
    if (next < project.scenes.length) {
      select(next);
      setPlayToken(`${playRunRef.current}:${next}`);
    } else {
      setPlayToken("");
    }
  };
  const watchOnStage = (address) => {
    setWatchVideo(address);
    setIsStageOnly(true);
    setPhoneTab("view");
  };
  const closeWatch = () => {
    setWatchVideo("");
    setIsStageOnly(false);
  };
  // an AI agent in the person's browser (WebMCP) drives the editor through the same functions the buttons call (webmcp_tools.js)
  usePublishEditor({project, selectedIndex, animationIndex, undoCount: undoStepList.length, saveProblem, markUndo, applyListChange, select,
                    setAnimationIndex, undo, saveNow, watchOnStage});

  // 3. The chosen scene's live view is rebuilt by d2v after a short pause in editing.
  const sceneKey = JSON.stringify([scene, project.resolution, project.style, project.styleColours]);
  useEffect(() => {
    clearTimeout(previewTimer.current);
    checkToken.current += 1;
    previewTimer.current = setTimeout(async () => {
      setBuildingId(scene.id);
      const token = checkToken.current;
      const look = scene.style || project.style;
      // round 21's B4: an older answer that comes back after a newer edit started its own build is dropped, so it never
      // replaces the newer board or clears the "building" note while the newer build still runs
      try {
        const preview = await api.buildPreview(scene, project.resolution, look, project.styleColours, project.folder);
        if (token !== checkToken.current) {
          return;
        }
        setPreviewDict((old) => ({...old, [scene.id]: preview}));
        // the scene d2v's compile checks accept is drawn once by d2v, which refuses what its template page cannot show
        setCheckDict((old) => ({...old, [scene.id]: []}));
        if (preview.timeline) {
          checkNewestScene(scene, project.resolution, look, project.folder)
            .then((answer) => { if (answer && token === checkToken.current) setCheckDict((old) => ({...old, [scene.id]: answer.findings})); })
            .catch(() => {});
        }
      } catch (error) {
        if (token !== checkToken.current) {
          return;
        }
        setPreviewDict((old) => ({...old, [scene.id]: {timeline: null, timing: null,
                                                       findings: [{code: "STUDIO", detail: error.message}]}}));
      }
      setBuildingId("");
    }, PREVIEW_WAIT_MS);
    return () => clearTimeout(previewTimer.current);
  }, [sceneKey]);

  // 4. The panels: dragged to a width, folded, or both hidden for the stage-only view. A width is kept in pixels; a panel never gets
  // so wide that the stage would be narrower than MIN_STAGE_PX.
  const setPanelWidth = (side, width) => setPanels((old) => ({...old, [`${side}Width`]: Math.round(width), [`is${side === "scenes" ? "Scenes" : "Details"}Folded`]: false}));
  const toggleFold = (side) => setPanels((old) => {
    const key = `is${side === "scenes" ? "Scenes" : "Details"}Folded`;
    return {...old, [key]: !old[key]};
  });
  const panelStyle = {};
  if (panels.scenesWidth) {
    panelStyle["--scenes-w"] = `${panels.scenesWidth}px`;
  }
  if (panels.detailsWidth) {
    panelStyle["--details-w"] = `${panels.detailsWidth}px`;
  }
  const isScenesHidden = isStageOnly || panels.isScenesFolded;
  const isDetailsHidden = isStageOnly || panels.isDetailsFolded;
  if (isScenesHidden) {
    panelStyle["--scenes-w"] = "0px";
  }
  if (isDetailsHidden) {
    panelStyle["--details-w"] = "0px";
  }

  const preview = previewDict[scene.id];
  const givenEntry = catalogue.templates.find((item) => item.name === scene.template);
  // the names a drawing gives its own pieces are the choices of the box that names one; they stay known while a changed scene is not drawn
  const drawnKey = `${scene.id} ${scene.template} ${scene.data?.src}`;
  if (preview?.timeline?.data) {
    drawnDataRef.current[drawnKey] = preview.timeline.data;
  }
  const sceneEntry = offerDrawnNames(givenEntry, scene.data, drawnDataRef.current[drawnKey]);
  const sceneCatalogue = sceneEntry === givenEntry ? catalogue : {...catalogue, templates: catalogue.templates.map((item) => (item === givenEntry ? sceneEntry : item))};
  if (PLACE_TOOLS.includes(scene.template)) {
    loadPlaces();                    // asked for once: a name typed on the picture then finds its place, also before the form is opened
  }
  const isExampleScene = Boolean(sceneEntry) && experience.isExampleContent(scene, sceneEntry, project.resolution);
  // The row under a chalkboard adds a word, a formula, a sentence, a diagram or an arrow: the add can be undone, the new thing
  // is picked on the board at once, and on a desktop its card gets the cursor; on a phone a box under the board writes it.
  // the stage moves on to the animation that brings a new thing in, so it is drawn while the person writes it; a stage
  // already past that animation stays where it is
  const showAddedThing = (animationList, item) => {
    const showing = chalkboard.findShowingAnimation(animationList, item);
    if (showing > animationIndex) {
      setAnimationIndex(showing);
    }
  };
  const addToBoard = (key) => {
    const added = chalkboard.addBoardThing(scene.data, key, picked);
    markUndo(added.undoLabel);
    const addedCell = added.item.kind === "cell" ? (added.data.cells || []).find((cell) => cell.id === added.item.id) : null;
    const animationList = chalkboard.writeAddedThing(scene.animations || [], added.item,
                                                     addedCell ? chalkboard.listStepIds(addedCell) : []);
    // on a board arranged by hand what stands there stays, and the board gives the new thing free room
    const isByHand = isMovableKind(added.item.kind) && isArrangedByHand(added.data, chalkboard.findBoardItemPart(added.data, added.item));
    changeScene({...scene, data: isByHand ? keepOthersInPlace(added.data, added.item, boardPlacesRef.current?.() ?? {}) : added.data, animations: animationList});
    showAddedThing(animationList, added.item);
    setPickedItem({...added.item, sceneId: scene.id, isDrawn: true});
    setAddedKey(`${added.item.kind}:${added.item.id}`);
    setJustAddedKey(isMovableKind(added.item.kind) ? `${added.item.kind}:${added.item.id}` : "");    if (!isPhoneLayout()) {
      openPickedCard(added.item, []);
    }
  };
  // A drag from the picked word's arrow handle to another word draws an arrow between the two, as one Undo step, and picks
  // it; it gives back the line under the board says when no arrow could be drawn, else "".
  // The Arrow tool's drag from one word to another does the same between the two it went from and to.
  const joinPickedTo = (toId) => joinCellsOnBoard(picked.id, toId);
  const joinCellsOnBoard = (fromId, toId) => {
    const joined = chalkboard.joinCells(scene.data, fromId, toId, chalkboard.readBoardLimits(sceneEntry.dataSchema));
    if (joined.problem) {
      return joined.problem;
    }
    markUndo(joined.undoLabel);
    const animationList = chalkboard.writeAddedThing(scene.animations || [], joined.item);
    changeScene({...scene, data: joined.data, animations: animationList});
    showAddedThing(animationList, joined.item);
    setPickedItem({...joined.item, sceneId: scene.id, isDrawn: false});
    return "";
  };
  // A drag with the Line or the Pen tool draws a chalk line through the points it went through (fractions of the frame), as
  // one Undo step, written by the first animation with no action yet, and picks it; it gives back the line under the board
  // says when nothing was drawn, else "". The drawing stands on the part of the picked thing, else on the first part.
  const drawOnBoard = (pointList, isLine, nearId) => {
    const partName = picked ? chalkboard.findBoardItemPart(scene.data, picked) : undefined;
    const drawn = chalkboard.addDrawing(scene.data, pointList, {isLine, partName}, chalkboard.readBoardLimits(sceneEntry.dataSchema));
    if (drawn.problem) {
      return drawn.problem;
    }
    markUndo(drawn.undoLabel);
    const animationList = chalkboard.writeAddedDrawing(scene.animations || [], drawn.item, nearId);   // a line under a sentence comes with it
    changeScene({...scene, data: drawn.data, animations: animationList});
    showAddedThing(animationList, drawn.item);
    setJustAddedKey("");
    setPickedItem({...drawn.item, sceneId: scene.id, isDrawn: false});
    return "";
  };
  // The Remove button under the board and the Delete key on it take the picked thing off the board, as one Undo step.
  const removePicked = () => {
    markUndo(`Removed ${picked.name}`);
    changeScene(chalkboard.removeBoardItem(scene, picked));
    setJustAddedKey("");
    setPickedItem(null);
  };
  // The example note on the stage takes off what is left of a chalkboard's example, as the form's button does, so a phone
  // needs no trip to Details for it.
  const removeExample = () => {
    markUndo("Example removed");
    changeScene(chalkboard.removeExampleThings(scene, model.copyExampleData(sceneEntry, project.resolution)));
    setJustAddedKey("");
    setPickedItem(null);
  };
  // A tap inside the axes of a picked drawn diagram adds a point there, as one Undo step; a full diagram stays as it is.
  const addPointToDiagram = (id, x, y, axes) => {
    const data = chalkboard.addPlotPoint(scene.data, id, x, y, axes, chalkboard.readBoardLimits(sceneEntry.dataSchema).plotPointCount);
    if (data === scene.data) {
      return;
    }
    markUndo("Point added");
    changeScene({...scene, data});
  };
  const boardAdd = scene.template === "chalkboard" && sceneEntry && scene.data
    ? {choiceList: chalkboard.listBoardAddChoices(scene.data, chalkboard.readBoardLimits(sceneEntry.dataSchema)), onAdd: addToBoard,
       onDraw: drawOnBoard, ...chalkboard.sayDrawingRoom(scene.data, chalkboard.readBoardLimits(sceneEntry.dataSchema)),
       isEmpty: !chalkboard.canDrawBoard(scene.data), onRemoveExample: isExampleScene ? removeExample : null, onAddPoint: addPointToDiagram}
    : null;
  const pickedWords = picked && chalkboard.readBoardItemText(scene.data, picked);
  const isPickedFormula = picked?.kind === "cell" && Boolean((scene.data.cells || []).find((cell) => cell.id === picked.id && typeof cell.math === "string"));
  const pickedText = picked && pickedWords !== null
    ? {key: picked.key, value: pickedWords, isNew: addedKey === picked.key, isFormula: isPickedFormula,
       maxLength: chalkboard.findBoardTextLimit(picked, isPickedFormula, chalkboard.readBoardLimits(sceneEntry.dataSchema)),
       onChange: (text) => changeScene({...scene, data: chalkboard.setBoardItemText(scene.data, picked, text)}),
       onStart: () => markUndo(`Changed ${picked.name}`)}   // typing in the box over the board is one Undo step
    : null;
  // on a phone, an item of another tool tapped on its drawing: it counts on its own scene while the scene still holds it
  // a text the scene holds no value for yet (the card's own "FACT") counts too: it reads as empty, ready to be typed
  const readPickedValue = (path) => fieldPicking.readScenePath(scene, path)
    ?? (fieldPicking.readFieldSchema(sceneEntry.dataSchema, path).type === "string" ? "" : mayHoldNothing(path) ? null : undefined);
  const mayHoldNothing = (path) => [fieldPicking.readFieldSchema(sceneEntry.dataSchema, path).type].flat().includes("null");      // a heat map's cell with no number yet
  const fieldItem = pickedField && sceneEntry && pickedField.sceneId === scene.id && readPickedValue(pickedField.field) !== undefined
    && fieldPicking.isShownByKind(sceneEntry.dataSchema, scene.data, pickedField.field)
    ? pickedField : null;
  // values a tap or a drag on the drawing changed, by path: the data's follow into the actions, a step's ("animations.1.events.0.at_x") are written as given
  // `isMade`: the values make a new thing with the action that shows it, so the action is written first and the thing gets no animation of its own
  const writePicked = (valueByPath, isMade = false) => {
    const entryList = Object.entries(valueByPath);
    const dataValues = Object.fromEntries(entryList.filter(([path]) => fieldPicking.readAnimationPlace(path) < 0));
    const stepValues = Object.fromEntries(entryList.filter(([path]) => fieldPicking.readAnimationPlace(path) >= 0));
    if (isMade) {
      const stepped = fieldPicking.writeScenePaths(scene, stepValues);
      return model.changeSceneContent(sceneEntry, stepped, fieldPicking.writeScenePaths(stepped, dataValues).data);
    }
    const followed = Object.keys(dataValues).length > 0
      ? model.changeSceneContent(sceneEntry, scene, fieldPicking.writeScenePaths(scene, dataValues).data) : scene;
    return fieldPicking.writeScenePaths(followed, stepValues);
  };
  // the pulled thing stays the picked one, at its new place: a press on Delete takes it and not the one that moved aside
  const keepPulledPicked = (pick, field) => {
    pulledPickRef.current = {field: pick.field, textField: pick.textField || "", sceneId: scene.id};
    setPickedField({field, textField: fieldPicking.followTextField(pick.textField, pick.field, field), sceneId: scene.id});
  };
  // a thing of another tool dragged or clicked on its drawing: the page gave the new values, and what the pull made (`madeField`)
  const writePulled = (pick, values, label = "", madeField = "") => {
    const written = fieldPicking.clampToLimits(sceneEntry.dataSchema, values, project.resolution, scene.data);
    const {scene: changed, label: settledLabel} = settleSchedule(sceneEntry, scene, writePicked(written, madeField !== ""), pick.field);
    if (JSON.stringify(changed) === JSON.stringify(scene)) {      // a task pulled before the one it waits for goes back
      setNotice({label: settledLabel || label || fieldPicking.sayNothingMoved(sceneEntry.dataSchema, scene.data, pick.field, true), isUndone: true});
      return false;
    }
    markUndo(settledLabel || label || fieldPicking.sayPull(sceneEntry.dataSchema, scene.data, changed.data, pick.field, written, sceneEntry.actions, scene));
    if (madeField) {
      setPickedField({field: madeField, textField: fieldPicking.findNamePath(sceneEntry.dataSchema, madeField), sceneId: scene.id});
    } else {
      keepPulledPicked(pick, fieldPicking.findMovedField(scene.data, changed.data, pick.field));
    }
    changeScene(changed);
  };
  const fieldWords = fieldItem && fieldItem.textField ? readPickedValue(fieldItem.textField) : undefined;
  const isNumberPicked = typeof fieldWords === "number" || fieldWords === null;
  const fieldName = !fieldItem ? "This item" : sayStep(sceneEntry.dataSchema, scene, fieldItem.field, sceneEntry.actions)
    || sayPointer(sceneEntry.dataSchema, scene.data, fieldItem.field, fieldItem.textField, fieldPicking.readFieldSchema(sceneEntry.dataSchema, fieldItem.textField))
    || fieldPicking.sayPickedName(sceneEntry.dataSchema, scene, fieldItem.field, fieldItem.textField, sceneEntry.actions);
  // a time is typed as the picture writes it ("5:00"), any other number as a number
  const isTimePicked = isNumberPicked && fieldPicking.isTimeAt(sceneEntry.dataSchema, scene, fieldItem.textField, sceneEntry.actions);
  const readTyped = isTimePicked ? readTime : readTypedNumber;
  // the box keeps what is typed while it is no number yet ("", "12."), the picture keeping the number before it
  const readShownNumber = () => {
    const typed = typedNumber?.field === fieldItem.textField ? readTyped(typedNumber.text) : undefined;
    return typed === null || (typed !== undefined && Number(typed) === fieldWords) ? typedNumber.text : isTimePicked ? sayTime(fieldWords ?? 0) : String(fieldWords ?? "");      // "1.0" on the way to "1.05" is 1
  };
  // a dot's two numbers are typed as a pair: "50, 60" (the box keeps what is typed while it is no pair yet)
  const pairText = fieldItem && fieldPicking.isNumberPair(readPickedValue(fieldItem.field)) && (fieldItem.textField || fieldItem.field) === fieldItem.field
    ? {key: fieldItem.field, isNew: false, isFormula: false, isNumber: false,
       ...fieldPicking.showTypedPair(sceneEntry.dataSchema, fieldItem.field, readPickedValue(fieldItem.field), typedNumber?.field === fieldItem.field ? typedNumber.text : undefined),
       onChange: (text) => {
         setTypedNumber({field: fieldItem.field, text});
         const pair = fieldPicking.readNumberPair(text);
         if (pair === null) {
           return;
         }
         if (typedFieldRef.current !== fieldItem.field) {
           typedFieldRef.current = fieldItem.field;
           markUndo(`Dot ${fieldName} changed`);
         }
         changeScene(writePicked({[fieldItem.field]: pair}));
       }}
    : null;
  // names and values (the data sent with a request) are typed as they are written: the box keeps what is typed while it is none yet
  const heldData = fieldItem ? fieldPicking.sayDataBox(sceneEntry.dataSchema, scene.data, fieldItem.textField) : undefined;
  const typedData = typedNumber !== null && typedNumber?.field === fieldItem?.textField ? typedNumber.text : undefined;
  const isDataTyped = typedData !== undefined && (fieldPicking.readDataBoxText(typedData).problem !== undefined || JSON.stringify(fieldPicking.readDataBoxText(typedData).value) === (heldData || undefined));
  const dataText = heldData === undefined ? null
    : {key: fieldItem.textField, isNew: false, isFormula: false, isNumber: false, title: fieldPicking.readFieldSchema(sceneEntry.dataSchema, fieldItem.textField).title,
       value: isDataTyped ? typedData : heldData, problem: isDataTyped ? fieldPicking.readDataBoxText(typedData).problem ?? "" : "",
       onChange: (text) => {
         setTypedNumber({field: fieldItem.textField, text});
         const read = fieldPicking.readDataBoxText(text);
         if (read.problem !== undefined) {
           return;
         }
         if (typedFieldRef.current !== fieldItem.textField) {
           typedFieldRef.current = fieldItem.textField;
           markUndo(`${fieldName}: data changed`);
         }
         changeScene(writePicked({[fieldItem.textField]: read.value}));
       }};
  // the number that goes with a picked thing's words (a slice's size), typed beside them on a phone; it keeps what is typed while that is no number yet
  const besidePath = fieldItem ? fieldPicking.findNumberBeside(sceneEntry.dataSchema, scene.data, fieldItem.field, fieldItem.textField) : "";
  const besideNumber = besidePath ? readPickedValue(besidePath) : undefined;
  const besideTyped = typedNumber?.field === besidePath ? typedNumber.text : undefined;
  const isBesideShown = besideTyped !== undefined && (readTypedNumber(besideTyped) === null || Number(readTypedNumber(besideTyped)) === besideNumber);
  const besideBox = besidePath
    ? {title: fieldPicking.readFieldSchema(sceneEntry.dataSchema, besidePath).title, value: isBesideShown ? besideTyped : String(besideNumber),
       problem: isBesideShown ? sayNotNumber(besideTyped, besideNumber) : "",
       onChange: (text) => {
         setTypedNumber({field: besidePath, text});
         const typed = readTypedNumber(text);
         if (typed === null) {
           return;
         }
         if (typedFieldRef.current !== besidePath) {
           typedFieldRef.current = besidePath;
           markUndo(fieldPicking.sayTyped(sceneEntry.dataSchema, {...fieldItem, textField: besidePath}, fieldName, true));
         }
         changeScene(writePicked({[besidePath]: Number(typed)}));
       }}
    : null;
  const readNumberOrWord = (text) => fieldPicking.readNumberOrWord(sceneEntry.dataSchema, scene, fieldItem.textField, sceneEntry.actions, text);      // for a box that takes both
  const fieldText = fieldItem && (typeof fieldWords === "string" || isNumberPicked) && !fieldPicking.isPictureField(sceneEntry.dataSchema, fieldItem.textField)
    && !fieldPicking.isChoiceField(sceneEntry.dataSchema, fieldItem.textField)      // one of a list: the bar offers the list
    ? {key: fieldItem.textField, beside: besideBox, value: isNumberPicked ? readShownNumber() : fieldWords, isNew: false, isFormula: false, isNumber: isNumberPicked && !isTimePicked && readNumberOrWord("") === undefined,      // a phone's number keys have no ":"
       title: fieldPicking.sayActionNumber(scene, fieldItem.textField, sceneEntry.actions) || fieldPicking.sayMatrixPlace(sceneEntry.dataSchema, fieldItem.textField) || fieldPicking.readBoxSchema(sceneEntry.dataSchema, scene.data, fieldItem.textField).title,     // the form box's own name
       maxLength: fieldPicking.readFieldSchema(sceneEntry.dataSchema, fieldItem.textField).maxLength,   // the form box's own limit
       sizeDict: fieldPicking.readFieldSchema(sceneEntry.dataSchema, fieldItem.textField).word_sizes,   // words the tool draws large or small
       problem: isTimePicked ? sayNotTime(readShownNumber(), fieldWords) : isNumberPicked && readNumberOrWord("") === undefined && fieldPicking.findWordsPath(sceneEntry.dataSchema, fieldItem.textField) === "" ? sayNotNumber(readShownNumber(), fieldWords) : "",
       onChange: (text) => {
         const numberOrWord = text.trim() === "" && mayHoldNothing(fieldItem.textField) ? null : readNumberOrWord(text);
         if (isNumberPicked || typeof numberOrWord === "number") {
           setTypedNumber({field: fieldItem.textField, text});
         }
         // words in a number's place go to the box the tool has for them (a time: "5 h 30 min"), else the number stays
         const wordsPath = isNumberPicked ? fieldPicking.findWordsPath(sceneEntry.dataSchema, fieldItem.textField) : "";
         const isSetByWords = wordsPath !== "" && fieldPicking.readFieldSchema(sceneEntry.dataSchema, wordsPath).sets_number !== undefined && holdsUnit(text);
         const typed = numberOrWord === undefined && isNumberPicked ? readTyped(text) : text;
         if (typed === null && (wordsPath === "" || text.trim() === "")) {
           return;
         }
         if (typedFieldRef.current !== fieldItem.textField) {
           typedFieldRef.current = fieldItem.textField;
           markUndo(fieldPicking.sayTyped(sceneEntry.dataSchema, fieldItem, fieldName, isNumberPicked));
         }
         const wordsLimit = wordsPath ? fieldPicking.readFieldSchema(sceneEntry.dataSchema, wordsPath).maxLength : undefined;
         const written = numberOrWord !== undefined ? {[fieldItem.textField]: numberOrWord}
           : isSetByWords ? fieldPicking.listTypedValues(sceneEntry.dataSchema, scene.data, wordsPath, text.slice(0, wordsLimit))      // "4 pounds" on a duel's bar: kept whole
           : isNumberPicked ? {...(typed === null ? {} : {[fieldItem.textField]: Number(typed)}),
                                           ...(wordsPath ? {[wordsPath]: typed === null ? text.slice(0, wordsLimit) : undefined} : {})}
           : fieldPicking.listTypedValues(sceneEntry.dataSchema, scene.data, fieldItem.textField, cleanDigits(fieldPicking.readFieldSchema(sceneEntry.dataSchema, fieldItem.textField), typed));
         changeScene(writePicked(written));
       }}
    : null;
  // a small line picked by itself (a station's time) goes alone: the bin beside "3 days (Build)" keeps the station
  const isLinePicked = Boolean(fieldItem && sceneEntry) && fieldPicking.isSmallLine(sceneEntry.dataSchema, scene.data, fieldItem.field, fieldItem.textField);
  const removedFieldData = isLinePicked ? fieldPicking.removeSmallLine(scene.data, fieldItem.textField)
    : fieldItem && fieldPicking.readAnimationPlace(fieldItem.field) < 0 ? fieldPicking.removeFieldItem(scene.data, fieldItem.field, sceneEntry.dataSchema) : null;
  const sceneWithoutStep = fieldItem && sceneEntry ? removeStep(scene, fieldItem.field, sceneEntry.actions) : null;      // a thing an action brought in goes with that action
  // a new thing beside or under the picked one: picked in its place, so typing on the picture names it
  const addNeighbour = (build, place) => {
    const textPath = String(fieldItem.textField || "label");
    const ownPath = textPath.startsWith(`${fieldItem.field}.`) ? textPath.slice(fieldItem.field.length + 1) : "";
    const textKey = /^\w+\.\d+$/.test(ownPath) ? ownPath : textPath.split(".").pop();      // a cell of a row ("cells.0") keeps its place
    const made = build(scene.data, fieldItem.field, textKey, sceneEntry.dataSchema);
    if (!made) {
      return;
    }
    const textField = made.textField ?? (fieldItem.textField === fieldItem.field || made.textKey === null ? made.field : `${made.field}.${made.textKey ?? textKey}`);
    const settled = settleSchedule(sceneEntry, scene, model.changeSceneContent(sceneEntry, scene, made.data), made.field, {isNew: true});      // a new task starts where the picked one ends
    markUndo([`Added ${place} ${fieldName}`, settled.label].filter(Boolean).join(". "));
    changeScene(settled.scene);
    setPickedField({field: made.field, textField, sceneId: scene.id});
    requestShow(made.field, true);
    // a desktop's cursor goes into the new thing's box with its word selected; a phone types under the picture
    requestFocus({field: made.field, textField, isRevealOnly: isPhoneLayout()});
  };
  const shownPlace = Math.min(animationIndex, scene.animations.length - 1);
  const itemMark = fieldItem && sceneEntry ? fieldPicking.findItemMark(sceneEntry.dataSchema, scene.data, fieldItem.field) : null;
  const itemLimits = fieldItem && sceneEntry ? fieldPicking.findListLimits(sceneEntry.dataSchema, scene.data, fieldItem.field, project.resolution) : {};
  const listLimits = isLinePicked ? {...itemLimits, fewest: 0} : itemLimits;      // the list keeps its things: only the line goes
  const ownSpeaker = fieldItem && sceneEntry ? findSpeakerOfThing(sceneEntry, scene.data, fieldItem.field) : "";
  const itemChoiceList = fieldItem && sceneEntry ? fieldPicking.listPickedChoices(sceneEntry.dataSchema, scene.data, fieldItem.field) : [];
  const pictureBox = fieldItem && sceneEntry ? fieldPicking.findPictureBox(sceneEntry.dataSchema, scene.data, fieldItem.field, fieldItem.textField) : null;
  const underButton = fieldItem && sceneEntry ? fieldPicking.findUnderButton(sceneEntry.dataSchema, scene.data, fieldItem.field) : null;
  const countSteps = fieldItem && sceneEntry && fieldPicking.readAnimationPlace(fieldItem.field) < 0 ? listCountSteps(sceneEntry, scene, fieldItem.field) : null;
  const makeCountButton = (step) => ({...step, onPress: () => {
    if (step.whyNot !== "") {
      setNotice({label: step.whyNot, isUndone: true});
      return;
    }
    markUndo(step.label);
    changeScene(writePicked(step.values));
  }});
  const joinList = fieldItem && sceneEntry ? listJoins(sceneEntry.dataSchema, scene.data, fieldItem.field) : [];
  // the animation it can be moved out of: the one on the screen, else the one it comes in with
  const hasThingActions = Boolean(fieldItem && sceneEntry && sceneEntry.name !== "chalkboard");
  const comingIn = hasThingActions ? findComingIn(sceneEntry, scene, fieldItem.field) : null;
  const shownOthers = hasThingActions ? listOtherAnimations(sceneEntry, scene, shownPlace, fieldItem.field) : null;
  const otherAnimations = shownOthers ? {...shownOthers, from: shownPlace} : comingIn && {...comingIn, from: comingIn.place};
  const fieldPick = fieldItem
    ? {name: fieldName,
       field: fieldItem.field,
       textField: fieldItem.textField,
       isAlone: fieldPicking.isLoneItem(sceneEntry.dataSchema, fieldItem.field),
       // a step drawn on the picture (the shading under a curve) says what its pull does on its action
       sayPull: (isMovable) => (isMovable && sceneEntry.actions?.[fieldPicking.readFieldValue(scene, fieldItem.field)?.action]?.pull_hint)
         || fieldPicking.sayPullHint(sceneEntry.dataSchema, scene.data, fieldItem.field, isMovable),
       ...listLimits,
       onStopped: (reason) => setNotice({label: `Nothing moved. ${reason}`, isUndone: true}),
       count: countSteps && {less: makeCountButton(countSteps.less), more: makeCountButton(countSteps.more)},
       // what it does in the animation on the screen: a chalkboard has a bar and actions of its own
       here: sceneEntry.name === "chalkboard" ? null : {
         number: shownPlace + 1, comesIn: comingIn && comingIn.place + 1, isThereFromStart: isThereFromStart(sceneEntry, fieldItem.field), movedFrom: otherAnimations && otherAnimations.from + 1, actionList: [...listThingActions(sceneEntry, scene, shownPlace, fieldItem.field), ...listDataSteps(sceneEntry, scene, shownPlace, fieldItem.field)],
         onToggle: (action) => {
           if (isDataStep(action)) {      // a step the tool keeps in its content (a picture's hop): its words are typed at once
             const isOn = listDataSteps(sceneEntry, scene, shownPlace, fieldItem.field).some((each) => each.action === action && each.isOn);
             const stepped = toggleDataStep(sceneEntry, scene, shownPlace, fieldItem.field, action, project.resolution);
             const wordsPath = isOn ? "" : findDataStepWords(sceneEntry, stepped, shownPlace, fieldItem.field, action);
             markUndo(sayDataStep(sceneEntry, scene, shownPlace, fieldItem.field, action, fieldName));
             changeScene(stepped);
             if (wordsPath) {
               const stepField = wordsPath.slice(0, wordsPath.lastIndexOf("."));
               setPickedField({field: stepField, textField: wordsPath, sceneId: scene.id});
               requestShow(stepField, true);      // a bubble is gone again at the end of its animation: the picture goes to where it stands
               requestFocus({field: stepField, textField: wordsPath, isRevealOnly: isPhoneLayout()});
             }
             return;
           }
           markUndo(sayToggled(sceneEntry, scene, shownPlace, fieldItem.field, action, fieldName));
           const toggled = toggleThingAction(sceneEntry, scene, shownPlace, fieldItem.field, action);
           changeScene(toggled);
           // an action that writes words (a quotation) came with "New": the cursor goes into its box, to type over it
           const eventPlace = toggled.animations[shownPlace].events.length - 1;
           const isNewAction = toggled.animations[shownPlace].events.length > (scene.animations[shownPlace].events || []).length;
           const valueSlot = (sceneEntry.actions[action].target_slots || []).findIndex((slot) => slot.value === true);      // a new node or cell: its value
           const noteSlot = (sceneEntry.actions[action].target_slots || []).findIndex((slot) => slot.text !== undefined);      // a note at a dot: its words
           const wordsKey = isNewAction && (Object.entries(sceneEntry.actions[action].event_fields || {}).find(([, box]) => box.required === true && box.type === "string" && !box.enum && !box.choose_from)?.[0]
             ?? (sceneEntry.actions[action].on_picked && valueSlot >= 0 ? `targets.${valueSlot}` : undefined)
             ?? (sceneEntry.actions[action].on_picked?.at_numbers && noteSlot >= 0 ? `targets.${noteSlot}` : undefined));
           if (wordsKey) {
             const eventField = `animations.${shownPlace}.events.${eventPlace}`;
             setPickedField({field: eventField, textField: `${eventField}.${wordsKey}`, sceneId: scene.id});
             requestFocus({field: eventField, textField: `${eventField}.${wordsKey}`, isRevealOnly: isPhoneLayout()});
           }
           // so does one that writes the thing's own words (the brush's word beside a mark), when the thing has none yet
           const writtenPath = isNewAction ? findWrittenPath(sceneEntry, action, fieldItem.field) : undefined;
           if (writtenPath && !fieldPicking.readFieldValue(scene.data, writtenPath)) {
             setPickedField({field: fieldItem.field, textField: writtenPath, sceneId: scene.id});
             requestFocus({field: fieldItem.field, textField: writtenPath, isRevealOnly: isPhoneLayout()});
           }
         },
         speaker: ownSpeaker && {isOn: scene.animations[shownPlace].speaker === ownSpeaker, onToggle: () => {
           const {speaker, ...others} = scene.animations[shownPlace];
           const isOff = speaker === ownSpeaker;
           markUndo(isOff ? `The narrator says animation ${shownPlace + 1}` : `${fieldName} says animation ${shownPlace + 1}`);
           changeScene({...scene, animations: scene.animations.map((animation, at) => (at !== shownPlace ? animation : isOff ? others : {...animation, speaker: ownSpeaker}))});
         }},
         stepList: listThingSteps(sceneEntry, scene, shownPlace, fieldItem.field),
         onStep: (key, value) => {
           markUndo(`${fieldName} changed in animation ${shownPlace + 1}`);
           changeScene(writeThingStep(sceneEntry, scene, shownPlace, fieldItem.field, key, value));
         },
         otherList: (otherAnimations?.placeList || []).map((place) => ({place, words: scene.animations[place].words.trim(),
                                                                            exchanged: findExchangedName(sceneEntry, scene, otherAnimations.action, place)})),
         onMoveTo: (place) => {
           const exchanged = findExchangedName(sceneEntry, scene, otherAnimations.action, place);
           markUndo(`Moved ${fieldName} to animation ${place + 1}${exchanged && `: it changed places with “${exchanged}”`}`);
           changeScene(moveThingAction(sceneEntry, scene, fieldItem.field, otherAnimations.action, otherAnimations.from, place));
           setAnimationIndex(place);
         },
       },
       choiceList: [...(hasThingActions ? listActionChoices(sceneEntry, scene, shownPlace, fieldItem.field) : []).map((choice) => ({...choice, onChoose: (value, label) => {
         if (value !== choice.value) {      // how the thing does what it does in this animation (a part rocks, lifts, grows)
           markUndo(`${choice.title}: ${label}`);
           changeScene(writePicked({[choice.path]: value}));
         }
       }})), ...itemChoiceList.map((choice) => ({...choice, onChoose: (value, label) => {
         if (value !== choice.value) {
           const settled = settleSchedule(sceneEntry, scene, model.changeSceneContent(sceneEntry, scene, fieldPicking.writePickedChoice(scene.data, choice, value)), fieldItem.field);
           const isTakenOff = choice.isMany && choice.value.includes(value);
           markUndo([`${choice.title}: ${label}${isTakenOff ? " taken off" : ""}`, settled.label].filter(Boolean).join(". "));
           changeScene(settled.scene);
         }
       }}))],
       // the corner of a picked picture pulled: `factor` times as large
       onResize: canResize(sceneEntry.dataSchema, scene.data, fieldItem.field) ? (factor) => {
         const resized = resizePicture(sceneEntry.dataSchema, scene.data, fieldItem.field, factor, project.resolution);
         if (Object.entries(resized).some(([path, value]) => fieldPicking.readFieldValue(scene.data, path) !== value)) {
           markUndo(`${fieldName} made ${factor > 1 ? "larger" : "smaller"}`);
           changeScene(writePicked(resized));
         }
       } : null,
       // an arrow changes places with another one out of the same box, which may not be its neighbour in the list
       onMoveTo: (place) => {
         const targetField = `${fieldItem.field.slice(0, fieldItem.field.lastIndexOf("."))}.${place}`;
         markUndo(`Moved ${fieldName}`);
         keepPulledPicked(fieldItem, targetField);
         changeScene(model.changeSceneContent(sceneEntry, scene, fieldPicking.moveFieldItem(scene.data, fieldItem.field, targetField, sceneEntry.dataSchema)));
         setMovedThing({before: scene, field: fieldItem.field, newField: targetField});
       },
       // Delete at the fewest the list takes says why nothing went
       onKeptRemove: listLimits.fewest ? () => setNotice({label: `This list keeps at least ${listLimits.fewest}`, isUndone: true}) : null,
       mark: itemMark && {words: itemMark.words, title: itemMark.title, isMarked: itemMark.isMarked, onMark: () => {
         markUndo(`${itemMark.title}: ${fieldName}`);
         changeScene(model.changeSceneContent(sceneEntry, scene, {...scene.data, [itemMark.key]: itemMark.value}));
       }},
       picture: pictureBox && {path: pictureBox.path, words: pictureBox.words, onChoose: () => setChoosingPath(pictureBox.path)},
       onAdd: () => addNeighbour((...given) => fieldPicking.addBeside(...given, readKnownFaces(scene.data?.src, project.folder), project.resolution), "beside"),
       isMadeByJoining: isMadeByJoining(sceneEntry.dataSchema, String(fieldItem.field).split(".")[0]),
       joins: joinList.length > 0 ? {optionList: joinList, onChoose: (value) => {
         const drawn = drawJoin(sceneEntry.dataSchema, scene.data, fieldItem.field, value);
         markUndo(`${drawn.name} added`);
         changeScene(model.changeSceneContent(sceneEntry, scene, drawn.data));
         setPickedField({field: drawn.field, textField: "", sceneId: scene.id});
         requestShow(drawn.field, true);
       }} : null,
       // what the page can make at the clicked spot (a piece of a drawing that has no name in the content yet), while the scene is the one it was offered for
       under: fieldItem.offer?.scene === scene ? {words: fieldItem.offer.words, isFull: false, onAdd: () => writePulled(fieldItem, fieldItem.offer.values, fieldItem.offer.label, fieldItem.offer.picks)}
         : underButton && {...underButton, onAdd: () => addNeighbour(fieldPicking.addUnder, "under")},
       onOpen:() => { setPickedField(null); chooseComponent("tool"); requestFocus({field: fieldItem.field, textField: fieldItem.textField}); },
       onRemove: removedFieldData || sceneWithoutStep ? () => {
         markUndo(`Removed ${fieldName.replace(/^Arrow from /, "the arrow from ")}`);
         setPickedField(null);
         changeScene(sceneWithoutStep ?? model.changeSceneContent(sceneEntry, scene, removedFieldData, {isRemoval: true}));
       } : null,
       onType: () => {                  // a letter typed on the picture: the item's box takes it, in place of its words
         const panel = document.querySelector(".panel-details");
         const box = panel && stageText.findFormBox(panel, {field: fieldItem.field, textField: fieldItem.textField});
         if (box) {
           stageText.focusBox(box);
           box.select?.();
         }
       },
       onClear: () => { typedFieldRef.current = ""; setPickedField(null); }}
    : null;
  // the last change with its Undo: in the Play row on a wide screen, where it covers no button; under the top bar on a phone
  const noticeLine = notice && !isAdding && (      // on a phone it would lie over the buttons of the add sheet
    <div className={`undo-notice${notice.label.length > LONG_NOTICE_LETTERS ? " is-long" : ""}`} role="status">
      <Text size="sm" className="undo-notice-words" title={notice.label}>{model.joinSentences([notice.label])}</Text>
      {!notice.isUndone && <Button size="compact-md" variant="default" onClick={undo}>Undo</Button>}
    </div>
  );
  const timingList = project.scenes.map((each) => (previewDict[each.id] && previewDict[each.id].timing) || null);
  const barProps = {catalogue, project, onPickTool: () => { setIsAdding(false); setPickMode("add"); }};
  return (
    <UndoMarkContext.Provider value={markUndo}>
    <div className="editor" data-tab={phoneTab} data-form-fresh={isFormFresh ? "true" : undefined} data-stage-only={isStageOnly ? "true" : "false"}>
      <header className="top-bar">
        <UnstyledButton className="logo-button" aria-label="All projects" onClick={onClose}>
          <LogoMark size={32} />
        </UnstyledButton>
        <ProjectName name={project.name} onRename={(name) => changeProject({...project, name})} />
        <Text className="project-kind" size="sm" c="dimmed">{project.kind === "short" ? "Short · tall" : "Long · wide"}</Text>
        <div className="bar-group" role="group" aria-label="History">
          <Button className="bar-icon-text" size="compact-md" variant="default" leftSection={<Icon name="undo" />} aria-label="Undo the last change"
                  title={undoStepList.length > 0 ? `Undo: ${undoStepList[undoStepList.length - 1].label}` : undefined}
                  disabled={undoStepList.length === 0} onClick={undo}>Undo</Button>
        </div>
        <Divider className="bar-divider" orientation="vertical" />
        <div className="panel-toggles bar-group" role="group" aria-label="Panels">
          <Button size="compact-md" variant="default" leftSection={<Icon name="scenes" />} aria-pressed={!isScenesHidden} disabled={isStageOnly}
                  title="Show or hide the scene list" onClick={() => toggleFold("scenes")}>Scenes</Button>
          <Button size="compact-md" variant="default" leftSection={<Icon name="details" />} aria-pressed={!isDetailsHidden} disabled={isStageOnly}
                  title="Show or hide the details" onClick={() => toggleFold("details")}>Details</Button>
          <Button size="compact-md" variant={isStageOnly ? "filled" : "default"} leftSection={<Icon name="stage" />} aria-pressed={isStageOnly}
                  title="Hide both panels: the stage only (key F, Escape comes back)" onClick={() => setIsStageOnly(!isStageOnly)}>Stage only</Button>
        </div>
        <Divider className="bar-divider panel-divider" orientation="vertical" />
        <div className="bar-group top-bar-end" role="group" aria-label="Share and make">
          {project.owner === me.user
            ? <Button className="bar-icon-text" size="compact-md" variant="default" leftSection={<Icon name="share" />} aria-label="Share"
                      onClick={() => setIsSharing(true)}>Share</Button>
            : <Text size="sm" c="dimmed">by {project.owner}</Text>}
          <MakeMenu project={project} onSaveNow={saveNow} onWatchOnStage={watchOnStage} catalogue={catalogue} sceneIndex={selectedIndex}
                    onOpenScene={(index) => { select(index); setPhoneTab("view"); }} />
        </div>
        <Divider className="bar-divider" orientation="vertical" />
        <ColorSchemeMenu />
        {saveProblem && <Text className="save-problem" c="red" role="alert">{saveProblem}</Text>}
      </header>
      <div className={isResizing ? "panels resizing" : "panels"} ref={panelsRef} style={panelStyle}
           data-scenes-hidden={isScenesHidden ? "true" : "false"} data-details-hidden={isDetailsHidden ? "true" : "false"}>
        <div className="panel panel-scenes" aria-hidden={isScenesHidden ? "true" : undefined}>
          <PartBoundary name="The scene list" change={project}>
          <SceneList project={project} selectedIndex={selectedIndex} entryList={catalogue.templates}
                     onSelect={(index) => { select(index); setPhoneTab("view"); }}
                     onDuplicate={() => { markUndo("Scene copied"); applyListChange(model.duplicateScene(project, selectedIndex)); }}
                     onSaveReady={() => setIsSavingScene(true)}
                     onDelete={() => deleteSceneAt(selectedIndex)}
                     onMove={(direction) => { markUndo("Scene moved"); applyListChange(model.moveScene(project, selectedIndex, direction)); }}
                     onMoveTo={moveSceneTo} />
          </PartBoundary>
          {isPhone && (      // the component bar, which adds a scene on a wide screen, is not on a phone
            <Button className="plan-button" variant="default" leftSection={<Icon name="scenes" />} onClick={() => setPickMode("add")}>Add scene</Button>
          )}
          <Button className="plan-button" variant="default" leftSection={<Icon name="draft" />} onClick={() => setIsPlanning(true)}>Draft for me</Button>
        </div>
        <div className="panel panel-view">
          {!isPhone && !isStageOnly && <ComponentBar {...barProps} onAdd={(added) => addComponent(added, null)} />}
          <PartBoundary name="The picture" change={scene}>
          <LiveView key={scene.id} project={project} scene={scene} videoKind={catalogue.kinds[project.kind]} entry={catalogue.templates.find((item) => item.name === scene.template)} preview={preview}
                    isBuilding={buildingId === scene.id} animationIndex={Math.min(animationIndex, scene.animations.length - 1)}
                    onAnimationIndex={setAnimationIndex} component={component} onComponent={chooseComponent}
                    onDropComponent={addComponent} onAvatarChange={changeAvatar} pageProblem={pageProblemDict[scene.id] || null}
                    onPageProblem={(message) => reportPageProblem(scene.id, message)}
                    sceneIndex={selectedIndex} timingList={timingList} onSeek={seek} onStepScene={stepScene}
                    onOpenAdd={() => setIsAdding(true)} playToken={playToken} isPlayingAll={playToken !== ""} onPlayAll={playAll}
                    onSceneEnded={endScene} onStopPlay={() => setPlayToken("")} watchVideo={watchVideo} onCloseVideo={closeWatch}
                    stagePicture={stagePicture} onCloseStagePicture={() => setStagePicture(null)}
                    onEditWords={editWords} onEditText={editStageText} isExample={isExampleScene} onMoveScene={moveSceneTo}
                    picked={picked} onClearPick={() => { setJustAddedKey(""); setPickedItem(null); }} isPhone={isPhone} boardAdd={boardAdd} pickedText={pickedText || (isPhone ? fieldText || pairText || dataText : null)}
                    notice={isPhone ? null : noticeLine}
                    fieldPick={!picked ? fieldPick : null}
                    showRequest={showRequest} onShown={(done) => setShowRequest((old) => (old === done ? null : old))}
                    onFieldMoved={(field) => {
                      setMovedThing({before: scene, field: fieldItem.field, newField: field});
                      setPickedField((old) => (old ? {...old, field, textField: fieldPicking.followTextField(old.textField, old.field, field)} : old));
                    }}
                    onFieldReordered={sceneEntry ? (pick, targetField) => {   // a list's item dragged onto another takes its place;
                      const unmoved = fieldPicking.sayOrderUnseen(sceneEntry.dataSchema, pick.field) || fieldPicking.sayWhyStuck(sceneEntry.dataSchema, scene.data, pick.field, targetField);
                      if (unmoved) {
                        setNotice({label: `Nothing moved. ${unmoved}`, isUndone: true});
                        return;
                      }
                      const joined = fieldPicking.joinFieldItems(scene.data, pick.field, targetField, sceneEntry.dataSchema);   // a box is joined to it
                      const data = joined ?? fieldPicking.moveFieldItem(scene.data, pick.field, targetField, sceneEntry.dataSchema);
                      if (data === scene.data) {
                        setNotice({label: "Nothing was added: the two are joined already, or the scene holds no more", isUndone: true});
                      } else if (data) {
                        markUndo(fieldPicking.sayDrop(sceneEntry.dataSchema, scene.data, data, pick.field));
                        const madeWords = joined && fieldPicking.findJoinedWords(sceneEntry.dataSchema, pick.field, data);
                        changeScene(model.changeSceneContent(sceneEntry, scene, data));
                        if (madeWords) {      // the arrow says something: its words are typed at once
                          setPickedField({...madeWords, sceneId: scene.id});
                          requestShow(madeWords.field, true);
                          requestFocus({...madeWords, isRevealOnly: isPhoneLayout()});
                        } else {
                          keepPulledPicked(pick, joined ? pick.field : targetField);
                        }
                      }
                    } : null}
                    onFieldDragged={sceneEntry ? writePulled : null}
                    onRemedy={sceneEntry ? ({label, values}) => {      // the one press beside a red line: "Raise the highest value to 140"
                      markUndo(label);
                      changeScene(writePicked(values));
                    } : null}
                    onOpenBox={sceneEntry ? (path) => {      // "Show its box" beside a red line: the box at that path of the content
                      setPickedField(null);
                      chooseComponent("tool");
                      requestFocus({field: path.includes(".") ? path.slice(0, path.lastIndexOf(".")) : path, textField: path});
                    } : null}
                    onDroppedNowhere={sceneEntry ? (pick, isMovable, reason = "") => {      // a pull that changed nothing says so, with the page's own reason when it gave one
                      setNotice({label: reason || fieldPicking.sayNothingMoved(sceneEntry.dataSchema, scene.data, pick.field, isMovable, Boolean(pick.textField)), isUndone: true});
                    } : null}
                    onOpenPicked={() => openPickedCard(picked, picked.textList || [])} isShown={!isPhone || phoneTab !== "scenes"}
                    pickSheet={isPhone && picked && boardAdd
                      ? <PickSheet scene={scene} item={picked} animationIndex={Math.min(animationIndex, scene.animations.length - 1)} onScene={changeScene}
                                   limits={chalkboard.readBoardLimits(sceneEntry.dataSchema)} />
                      : null}
                    onPickItem={(item) => { setJustAddedKey(""); setPickedItem({...item, sceneId: scene.id, isDrawn: true}); }}
                    isJustAdded={Boolean(picked) && justAddedKey === picked.key} boardPlacesRef={boardPlacesRef}
                    onJoinPicked={boardAdd ? joinPickedTo : null} onJoinCells={joinCellsOnBoard}
                    onRemovePicked={picked && scene.template === "chalkboard" && chalkboard.canRemoveBoardItem(picked) ? removePicked : null}
                    onMoveDrawing={(dx, dy) => {
                      markUndo("Moved on the board");
                      changeScene({...scene, data: chalkboard.moveDrawing(scene.data, picked.id, dx, dy)});
                    }}
                    onPlacePicked={(at) => {
                      setJustAddedKey("");
                      markUndo(at ? "Moved on the board" : "Put back on the board");
                      const placeDict = boardPlacesRef.current?.() ?? {};
                      const placed = setItemPlace(scene.data, picked, at, placeDict[picked.key]?.size);
                      changeScene({...scene, data: keepOthersInPlace(placed, picked, placeDict)});
                    }} />
          </PartBoundary>
        </div>
        {/* a menu changed in a card (a diagram's kind, a word's row, its frame) is its own Undo step, named by the menu; so is
            what is typed into one box until the cursor leaves it, so an Undo after a typo takes back the typing, not the change before */}
        <div className="panel panel-details" aria-hidden={isDetailsHidden ? "true" : undefined}
             onChangeCapture={(event) => {
               if (event.target.tagName === "SELECT") {
                 markUndo(`${event.target.getAttribute("aria-label") || "Choice"} changed`);
               }
             }}
             onClickCapture={(event) => {
               if (event.target.type === "checkbox") {      // each press of a tick box is a change of its own
                 markUndo(sayTick(event.target.getAttribute("aria-label"), event.target.checked), {isUntilNextTask: true});
               }
             }}
             onInputCapture={(event) => {
               const box = event.target;
               if (box.type === "checkbox") {
                 return;              // its change came with the click before this event
               }
               if ((box.tagName === "INPUT" || box.tagName === "TEXTAREA") && typedBoxRef.current !== box) {
                 typedBoxRef.current = box;
                 markUndo(`${box.getAttribute("aria-label") || "Text"} changed`, {isUntilNextTask: true});
               } else if (typedBoxRef.current === box && model.isTypingIn(box)) {
                 isTypingOnRef.current = true;           // the next letter of the same box belongs to the step its first letter made
                 setTimeout(() => { isTypingOnRef.current = false; }, 0);
               }
             }}
             onBlurCapture={() => { typedBoxRef.current = null; }}>
          <PartBoundary name="The details" change={scene}>
          <PickedItemContext.Provider value={picked ? picked.key : ""}>
          <SceneDetails key={scene.id} project={project} scene={scene} catalogue={sceneCatalogue}
                        findings={[...(preview ? preview.findings : []), ...(checkDict[scene.id] || []),
                                   ...(pageProblemDict[scene.id] ? [pageProblemDict[scene.id]] : [])]}
                        component={component} onComponent={setComponent}
                        animationIndex={animationIndex} onAnimationIndex={(animation) => { setAnimationIndex(animation); requestShow(""); }} onEditPlace={requestShow} onChange={changeScene}
                        onProjectChange={changeProject} onPickTool={() => setPickMode("change")} onPickLook={changeTool}
                        onShowOnStage={showPictureOnStage} onAddDrawing={addDrawingScene} />
          </PickedItemContext.Provider>
          </PartBoundary>
        </div>
        <PanelHandle side="scenes" label="Resize the scene list" panelsRef={panelsRef} isHidden={isScenesHidden}
                     onResize={(width) => setPanelWidth("scenes", width)} onFold={() => toggleFold("scenes")}
                     onResizing={setIsResizing} />
        <PanelHandle side="details" label="Resize the details" panelsRef={panelsRef} isHidden={isDetailsHidden}
                     onResize={(width) => setPanelWidth("details", width)} onFold={() => toggleFold("details")}
                     onResizing={setIsResizing} />
      </div>
      <nav className="phone-tabs" aria-label="Panels">
        <Tabs value={phoneTab} onChange={setPhoneTab}>
          <Tabs.List grow aria-label="Panels">
            {PHONE_TABS.map(([tab, label]) => (
              <Tabs.Tab key={tab} value={tab} leftSection={<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"
                                                                fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round"
                                                                strokeLinecap="round">{TAB_ICONS[tab]}</svg>}>{label}</Tabs.Tab>
            ))}
          </Tabs.List>
        </Tabs>
      </nav>
      {isPhone && (
        <Drawer opened={isAdding} onClose={() => setIsAdding(false)} position="bottom" size="auto" title="Add to the video"
                transitionProps={{duration: MOTION_MS}} closeButtonProps={{"aria-label": "Close"}}>
          <ComponentBar {...barProps} onAdd={(added) => { setIsAdding(false); addComponent(added, null); }} />
        </Drawer>
      )}
      {pickMode && <ToolPicker catalogue={catalogue} current={pickMode === "change" ? scene.template : ""}
                               look={{resolution: project.resolution, style: scene.style || project.style, colours: project.styleColours || {}}}
                               title={pickMode === "add" ? "Add a scene with this tool" : "Change this scene's tool"}
                               hint={pickError || (pickMode === "add" ? `It comes after scene ${selectedIndex + 1}; this scene stays as it is.`
                                 : "Names and numbers go over to a tool of the same job; any other shows its example. The words stay.")}
                               readyScenes={pickMode === "add" ? readyScenes : []} onPickReady={addReadyScene}
                               onPick={pickMode === "add" ? addToolScene : changeTool} onClose={() => setPickMode("")} />}
      {pictureBox && choosingPath === pictureBox.path && (
        <PictureChooser key={choosingPath} schema={pictureBox.schema} value={pictureBox.value} project={buildPictureSource(project, scene.id, changeProject)}
                        onChange={(value) => changeScene(model.changeSceneContent(sceneEntry, scene, fieldPicking.writePicture(sceneEntry.dataSchema, scene.data, pictureBox.path, value),
                                                                                       {findFaces: (photo) => readKnownFaces(photo, project.folder)}))}
                        onClose={() => setChoosingPath("")} />
      )}
      {isSavingScene && <SaveSceneDialog sceneTitle={project.scenes[selectedIndex].title} onSave={saveSceneAsTemplate}
                                         onClose={() => setIsSavingScene(false)} />}
      {isPlanning && <DraftDialog project={project} catalogue={catalogue} initialTopic={startTopic} isAutoDraft={startTopic !== "" && !startDraft}
                                  sceneIndex={selectedIndex} onUse={buildPlannedScenes} onClose={() => setIsPlanning(false)} />}
      {isSharing && <ShareDialog project={project} otherUsers={me.otherUsers}
                                 onShared={(sharedWith) => setProject((old) => ({...old, sharedWith}))}
                                 onClose={() => setIsSharing(false)} />}
      {isPhone && noticeLine}
    </div>
    </UndoMarkContext.Provider>
  );
}

// Give me the folder the address names ("#/project/my-video"), or "" for the start screen's address.
function readAddressFolder() {
  const match = window.location.hash.match(PROJECT_HASH);
  return match ? match[1] : "";
}

// Give me the folder of the music video the address names ("#/music/bottles-clip"), or "" when it names none.
function readMusicFolder() {
  const match = window.location.hash.match(MUSIC_HASH);
  return match ? match[1] : "";
}

export function App() {
  const [musicFolder, setMusicFolder] = useState(readMusicFolder);   // the music video whose page shows, "" for none
  const [me, setMe] = useState(null);               // the logged-in user and the others to share with
  const [isLoggedOut, setIsLoggedOut] = useState(false);
  const [catalogue, setCatalogue] = useState(null);
  const [project, setProject] = useState(null);
  const [problem, setProblem] = useState("");
  const [startTopic, setStartTopic] = useState("");   // what a project made on the start screen is about, for its draft of scenes
  const [startDraft, setStartDraft] = useState(false);   // did the start screen's "Draft for me" make it: its dialog opens, with no draft yet
  const [isOpeningProject, setIsOpeningProject] = useState(Boolean(readAddressFolder()));
  const projectRef = useRef(null);
  projectRef.current = project;

  // who is logged in first; then the catalogue, and the project the address names, so a reload opens it again
  const start = async () => {
    try {
      setMe(await api.whoAmI());
      setIsLoggedOut(false);
      const loaded = await api.loadCatalogue();
      setThumbnailsAvailable(loaded.thumbnails === true);
      // a tool whose parts refer to a definition (the tree's node below a node) is laid out where each part stands, at every depth
      model.keepToolActions(loaded.templates);      // a scene's length reads from them how long each action needs
      setCatalogue({...loaded, templates: loaded.templates.map((entry) => ({...entry, dataSchema: expandSchemaRefs(entry.dataSchema)}))});
      if (readAddressFolder()) {
        setProject(await api.loadProject(readAddressFolder()));
      }
    } catch (error) {
      if (error.status === api.NOT_LOGGED_IN) {
        setIsLoggedOut(true);
      } else {
        setProblem(error.message);
      }
    }
    setIsOpeningProject(false);
  };
  useEffect(() => { start(); }, []);

  // The address and the page agree both ways: opening a project and leaving it each add a step to the browser's history (so Back
  // returns to the list and Forward to the project), and a change of the address (Back, Forward, a typed address) shows what it names.
  useEffect(() => {
    const onAddressChange = async () => {
      setMusicFolder(readMusicFolder());
      const folder = readAddressFolder();
      const shown = projectRef.current;
      if (!folder && shown) {
        setProject(null);
      } else if (folder && (!shown || shown.folder !== folder)) {
        try {
          setProject(await api.loadProject(folder));
        } catch (error) {
          setProblem(error.message);
        }
      }
    };
    window.addEventListener("hashchange", onAddressChange);
    return () => window.removeEventListener("hashchange", onAddressChange);
  }, []);
  const logOut = async () => {
    await api.logOut();
    setMe(null);
    setProject(null);
    window.location.hash = "";
    setMusicFolder("");
    setIsLoggedOut(true);
  };

  // `topic` is what a new project's video is about when the start screen asked for a plan of its scenes: the editor drafts them at once;
  // `isDraft` is the start screen's "Draft for me": the editor opens the dialog with the topic written in, and drafts when the person asks
  const open = (opened, topic = "", isDraft = false) => {
    window.location.hash = `#/project/${opened.folder}`;
    setStartTopic(topic);
    setStartDraft(isDraft);
    setProject(opened);
  };
  const close = () => {
    window.location.hash = "#/";
    setStartTopic("");
    setStartDraft(false);
    setProject(null);
  };
  const openMusicVideo = (folder) => {
    window.location.hash = `#/music/${folder}`;
    setMusicFolder(folder);
  };
  const closeMusicVideo = () => {
    window.location.hash = "#/";
    setMusicFolder("");
  };
  usePublishApp({me, catalogue, open, close});
  if (problem) {
    return <Text c="red" role="alert" p="md">{problem}</Text>;
  }
  if (isLoggedOut) {
    return <LoginScreen onLogIn={start} />;
  }
  if (!me || !catalogue || isOpeningProject) {
    return <Text c="dimmed" p="lg">Loading Media Vibe Studio…</Text>;
  }
  if (musicFolder) {
    return <MusicVideoPage key={musicFolder} folder={musicFolder} user={me.user} onLogOut={logOut} onClose={closeMusicVideo} />;
  }
  return project
    ? <Editor key={project.folder} catalogue={catalogue} me={me} startProject={project} startTopic={startTopic} startDraft={startDraft} onClose={close} />
    : <StartScreen user={me.user} catalogue={catalogue} onOpen={open} onOpenMusicVideo={openMusicVideo} onLogOut={logOut} />;
}
