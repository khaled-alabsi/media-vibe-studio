// The live view, the stage in the middle: the tool's own page shows the scene at the chosen animation, at the video's real size
// scaled to the largest the stage allows, with the avatar's circle drawn over it where it will be. No video is rendered
// for it. Under the stage: the words of the animation, Play and Play all with the time, and the timeline of the whole project.
import {useEffect, useLayoutEffect, useRef, useState} from "react";
import {ActionIcon, Button, Text, TextInput, UnstyledButton} from "@mantine/core";
import {addBasePath, findBasePath} from "./base_path.js";
import {ANIMATION_GAP_SECONDS} from "./project_model.js";
import {sayCheckerSentence, sayFormProblem} from "./form_problem.js";
import {findMissingTargets, sayMissingTarget} from "./target_check.js";
import {DRAG_TYPE, readComponent} from "./ComponentBar.jsx";
import {Icon} from "./icons.jsx";
import {findFaceUrl} from "./MakerParts.jsx";
import {setPlayhead, usePlayhead} from "./playhead.js";
import {listDrawnBeside, measureItem} from "./bar_place.js";
import {findAxesPointAt, findFieldAt, findMatrixRowOfPiece, findPieceAt, findShownElementAt, isNumberText, isShown as isElementShown, listTextsAt} from "./stage_text.js";
import {findFieldMoment, findMarksOfPath, findShowingAnimation, isPickHidden} from "./shown_animation.js";
import {findBoardItemOfPiece, findPartOfItem, listPiecesOfItem} from "./chalkboard_model.js";
import {MOVE_LARGE_STEP, MOVE_STEP, findCoverShare, isMovableKind, limitShift, placeOf, readItemMove, readItemPlace, sayPickedLine, sayPickedLineOnPhone,
        shiftPlace, snapShift, stepPlace} from "./board_move.js";
import {ArrowHandle, PickBox} from "./PickBox.jsx";
import {BoardTextBox} from "./BoardTextBox.jsx";
import {PictureTyping} from "./PictureTyping.jsx";
import {ItemBar} from "./ItemBar.jsx";
import {PickedOutline} from "./PickedOutline.jsx";
import {PickedTextBox} from "./PickedTextBox.jsx";
import {listPulledElements, measurePull} from "./pull_shift.js";
import {findTypingTarget} from "./picture_typing.js";
import {findRemedy, listImpossible} from "./impossible_values.js";
import {FormulaKeys} from "./ChalkboardForm.jsx";
import {Timeline} from "./Timeline.jsx";
import {buildTimeline, sayPlayTime} from "./timeline_model.js";
import {placeAvatar} from "./avatar_place.js";

// TikTok's and YouTube's players enlarge a tall video to fill a taller phone and cut this much off each side
// (config.py shorts_safe_side_px); the preview shades it, so nothing that matters is placed there
const LEAST_PICTURE_SHARE = 0.45;                   // the picture takes at least half of a phone's screen on the view tab (50dvh in app.css), much less on the details tab
const PHONE_SIDE_BAND_PX = 120;
const AVATAR_CORNERS = ["top-left", "top-right", "bottom-left", "bottom-right"];

// Give me the box ({left, top, width, height}, frame pixels) whose middle is where the board stands the thing `kind`:`id`
// on the page `pageDocument`: a word's chalk frame when it has one, since the board centres the frame on its place and the
// written letters sit off its middle; else the thing's own strokes. Null when nothing of it is drawn.
function measurePlaceBox(pageDocument, kind, id) {
  for (const piece of [`frame:${id}`, `${kind}:${id}`]) {
    if (piece.startsWith("frame:") && kind !== "cell") {
      continue;
    }
    const element = pageDocument.querySelector(`[data-piece="${CSS.escape(piece)}"]`);
    const rect = element ? element.getBoundingClientRect() : null;
    if (rect && (rect.width > 0 || rect.height > 0)) {
      return {left: rect.left, top: rect.top, width: rect.width, height: rect.height};
    }
  }
  return null;
}
const SNAP_REACH_PX = 8;                            // a dragged thing snaps to an edge this many screen pixels away or nearer
const COVER_SHARE_SHOWN = 0.3;                      // a dragged thing over more than this share of another shows red
const ARROW_BOX_PX = 40;                            // a picked arrow's box is at least this many screen pixels each way: a finger's target
const PAGE_READY_LIMIT_MS = 10000;                // a template page that has not defined D2V by then is broken
const PAGE_READY_STEP_MS = 50;                     // how often the page is asked whether D2V is there yet
const STAGE_PAD_PX = 14;                           // the stage's space round the picture
const SIDE_TOOLS_MIN_PX = 150;                     // the room beside the board that holds the add buttons in a column
const PHONE_ADD_WORD = {chart: "Diagram", plot: "Drawn"};   // the words of the two long add buttons on a phone, where eight stand in two rows
const DRAG_START_PX = 6;                           // a press that moves less than this is a click
const DOUBLE_CLICK_MS = 250;                       // a click that changes a thing by itself waits this long for a second click, which types instead
const PULLED_LAYER = "1000";                       // the layer of a pulled thing on its page, over every part a tool draws
const TOUCH_DRAG_START_PX = 8;                    // a finger's tap wobbles more than a mouse press: a touch drag starts past this
const SWIPE_PX = 60;                               // a sideways swipe on the stage this long changes the scene
const SIZE_HANDLE_PX = 30;                         // the avatar's size handle on screen
const AVATAR_GROW_RATIO = 1.5;                     // dragging the size handle out to 1.5 times the circle's radius makes it large
const AVATAR_SHRINK_RATIO = 0.75;                  // and in to three quarters of it makes it small

// Give me the second to show an animation at: its end, when everything its actions do has happened, or the earlier one the tool's
// page names (`kit`, once it drew the scene) for a thing that leaves again before the end.
export function findAnimationSecond(timing, animationIndex, kit = null) {
  const animation = timing && timing.animations[animationIndex];
  if (!animation) {
    return 0;
  }
  return kit ? kit.findAnimationMoment(animationIndex + 1, animation.end) : animation.end;
}

function waitForPageKit(frameWindow) {
  return new Promise((resolve, reject) => {
    const startedAt = Date.now();
    const ask = () => {
      if (frameWindow.D2V && frameWindow.D2V.loadScene) {
        resolve(frameWindow.D2V);
      } else if (Date.now() - startedAt > PAGE_READY_LIMIT_MS) {
        reject(new Error("the tool's page did not load"));
      } else {
        setTimeout(ask, PAGE_READY_STEP_MS);
      }
    };
    ask();
  });
}

// Give me the corner of the frame a point falls in, from its place in the frame's box on the screen.
export function findDropCorner(frameRect, clientX, clientY) {
  const isRight = clientX > frameRect.left + frameRect.width / 2;
  const isBottom = clientY > frameRect.top + frameRect.height / 2;
  return `${isBottom ? "bottom" : "top"}-${isRight ? "right" : "left"}`;
}

// The time beside Play: the playhead's place in the whole video, "0:07 / 0:21". It reads the playhead itself, so a frame of play redraws it alone.
function PlayTime({timeline, sceneIndex}) {
  const second = usePlayhead();
  const scene = timeline.sceneList[sceneIndex];
  return <Text className="play-time" size="sm" aria-label="Time in the video">{sayPlayTime((scene ? scene.start : 0) + Math.min(second, scene ? scene.seconds : 0), timeline.total)}</Text>;
}

// `pageProblem` is what the tool's page could not draw, as {detail, raw} (see sayPageProblem; empty when it drew the scene);
// the editor keeps it so the scene's Problems list shows it too, and `onPageProblem(message)` hands it the page's own words.
// `entry` is the scene's tool: its form's words say what is wrong with the content while the scene cannot be built.
// `playToken` is "" while nothing plays all scenes in a row; a new token (one for each scene of the row) starts this scene's play when it is drawn.
export function LiveView({project, scene, videoKind, entry, preview, isBuilding, animationIndex, onAnimationIndex, component, onComponent,
                          onDropComponent, onAvatarChange, pageProblem, onPageProblem, sceneIndex, timingList, onSeek, onStepScene,
                          onOpenAdd, playToken, isPlayingAll, onPlayAll, onSceneEnded, onStopPlay, watchVideo, onCloseVideo, stagePicture = null, onCloseStagePicture,
                          onEditWords, onEditText, isExample, onMoveScene, picked, onClearPick, onPlacePicked, boardPlacesRef = null, isJustAdded = false, onPickItem, onOpenPicked, isPhone,
                          boardAdd, pickedText, onJoinPicked, onJoinCells, onRemovePicked, isShown = true, pickSheet = null, onMoveDrawing,
                          fieldPick = null, onFieldDragged = null, onFieldMoved = null, onFieldReordered = null, onDroppedNowhere = null, onRemedy = null, onOpenBox = null,
                          showRequest = null, onShown = () => {}, notice = null}) {
  const boxRef = useRef(null);
  const frameRef = useRef(null);
  const pickedTextRef = useRef(null);   // the box under a phone's board that writes the picked thing; the maths keys write in it
  const kitRef = useRef(null);
  const playRef = useRef(null);
  const drawnFrameRef = useRef(null);     // the iframe that holds a drawn scene: {reactKey, template}; it stays while the next build loads beside it
  const playedTokenRef = useRef("");
  const touchRef = useRef(null);
  const dragRef = useRef(null);
  const isDraggedRef = useRef(false);
  const [scale, setScale] = useState(0.2);
  const [sideRoom, setSideRoom] = useState(0);        // the dark room beside the board, were it as tall as the whole view
  const [loadedKey, setLoadedKey] = useState("");
  const remedy = findRemedy(scene.template, scene.data, scene.animations);
  const faultList = Object.entries(listImpossible(scene.template, scene.data, scene.animations));   // what the content says that cannot be, also in red at its box
  const [pageNoteList, setPageNoteList] = useState([]);  // what the drawn page says to the person ("This photo is too small ..."), never drawn in the video
  const [lastGood, setLastGood] = useState(null);     // the newest build the tool's page drew
  const [lastBuilt, setLastBuilt] = useState(null);    // the newest build d2v made, drawn or not
  const [failedKey, setFailedKey] = useState("");
  const [isPlaying, setIsPlaying] = useState(false);
  const [dragPoint, setDragPoint] = useState(null);      // the avatar being dragged: {left, top} in frame pixels
  const [redrawCount, setRedrawCount] = useState(0);     // the tool's page is made again when the view is first shown after it was drawn hidden
  const [drawnReactKey, setDrawnReactKey] = useState("");  // the frame whose page drew last: the pick box is measured again on it
  const [isDrawnHidden, setIsDrawnHidden] = useState(false);   // the page was drawn while the view had no width: it is not drawn at size until it is made again
  const wasDrawnHiddenRef = useRef(false);
  const [frameWidth, frameHeight] = project.resolution;
  // The picture shown is the scene's newest build; while the scene cannot be built, or the tool's page cannot draw its build,
  // it is the last build the page drew, of the same tool, dimmed; with none, the newest build stays, as far as the page drew it.
  const builtNow = preview && preview.timeline
    ? {timeline: preview.timeline, timing: preview.timing, style: preview.style, template: scene.template, key: JSON.stringify(preview.timeline)}
    : null;
  if (builtNow && (!lastBuilt || lastBuilt.key !== builtNow.key)) {
    setLastBuilt(builtNow);
  }
  const isPageFailed = Boolean(builtNow) && builtNow.key === failedKey;
  const sameTool = (build) => (build && build.template === scene.template ? build : null);
  const shown = builtNow && !isPageFailed ? builtNow : (sameTool(lastGood) || sameTool(lastBuilt));
  const timeline = shown && shown.timeline;
  const timing = shown && shown.timing;
  const pageKey = shown ? shown.key : "";
  const reactKey = `${pageKey}#${redrawCount}`;

  // 1. The frame scales to the space it has, on a phone and on a desktop. On a phone the view is hidden while another panel shows, and a tool's
  // page drawn then measures its texts in a box with no width; when the view is first shown after such a drawing, the page is made again.
  useEffect(() => {
    const box = boxRef.current;
    const fit = () => {
      setScale(Math.max(0.01, Math.min((box.clientWidth - 2 * STAGE_PAD_PX) / frameWidth, (box.clientHeight - 2 * STAGE_PAD_PX) / frameHeight)));
      // measured on the whole view's height, not the stage's, so moving the rows under the board beside it never changes it
      const viewHeight = box.parentElement ? box.parentElement.clientHeight : box.clientHeight;
      const tallestScale = Math.min((box.clientWidth - 2 * STAGE_PAD_PX) / frameWidth, (viewHeight - 2 * STAGE_PAD_PX) / frameHeight);
      setSideRoom(Math.max(0, Math.floor((box.clientWidth - frameWidth * tallestScale) / 2)));
      if (box.clientWidth > 0 && wasDrawnHiddenRef.current) {
        wasDrawnHiddenRef.current = false;
        setRedrawCount((count) => count + 1);
      }
    };
    const observer = new ResizeObserver(fit);
    observer.observe(box);
    fit();
    return () => observer.disconnect();
  }, [frameWidth, frameHeight]);

  // The thing being edited that the picture shows for a moment only: {field, place of the animation}. While it is held, that animation is
  // shown at the thing's own second; another animation, a click on the timeline or Play lets it go.
  const [heldMoment, setHeldMoment] = useState(null);
  const findShownSecond = (kit) => {
    const held = heldMoment?.place === animationIndex ? findFieldMoment(kit?.listFieldMoments?.() || [], heldMoment.field, animationIndex) : null;
    return held?.place === animationIndex ? held.time : findAnimationSecond(timing, animationIndex, kit);
  };

  // A pulled thing stays where it was let go: a page that chooses its view from its things (a map fitted to its pins) gets the view of the
  // pull back while that thing stays picked at that animation. Another pick, another animation and Play draw the page in its own view again.
  const heldViewRef = useRef(null);            // {field, place of the animation, view}
  const isPlayDueRef = useRef(false);          // Play was pressed while a view was held: it starts once the page is drawn without it
  const letViewGo = () => {
    const isHeld = heldViewRef.current !== null;
    if (isHeld) {
      heldViewRef.current = null;
      setRedrawCount((count) => count + 1);
    }
    return isHeld;
  };
  const pickedNow = fieldPick?.field;
  useEffect(() => {
    if (heldViewRef.current && (heldViewRef.current.field !== pickedNow || heldViewRef.current.place !== animationIndex)) {
      letViewGo();
    }
  }, [pickedNow, animationIndex]);

  // 2. A new timeline loads a fresh page of the tool, beside the one that is shown; when it has drawn the scene, it takes its place.
  const onFrameLoad = async () => {
    const isNewest = builtNow !== null && shown.key === builtNow.key;        // the picture kept after a failure is not the newest build
    if (isNewest) {
      onPageProblem("");
    }
    try {
      const kit = await waitForPageKit(frameRef.current.contentWindow);
      const isHidden = boxRef.current.clientWidth === 0;
      wasDrawnHiddenRef.current = isHidden;
      // the tool's page gets a copy: some pages hang their elements on the data they are given, and an element inside the
      // project's own data cannot be saved or compared, which left the whole studio blank
      kit.holdView?.(heldViewRef.current?.view ?? null);
      await kit.loadScene(structuredClone(addBasePath(timeline, findBasePath(document.baseURI))), shown.style);
      kitRef.current = kit;
      // a recording answers its seek once its picture of that second is there; the page swaps in only then, so it never
      // shows the recording's first picture for a moment
      await kit.seek(findShownSecond(kit));
      drawnFrameRef.current = {reactKey, template: timeline.template};
      setIsDrawnHidden(isHidden);
      setDrawnReactKey(reactKey);       // a page made again for a view shown after a hidden drawing keeps its page key
      setPageNoteList(kit.listNotes ? kit.listNotes() : []);      // a page with a kit of its own (motion's) has none
      setLastGood(shown);
      setLoadedKey(pageKey);
      if (isNewest) {
        setFailedKey("");
      }
    } catch (error) {
      if (isNewest) {
        setFailedKey(pageKey);
        onPageProblem(error.message);
      }
    }
  };

  // 2b. The newest build is the one the page already drew (the content was put back after a failure, so the frame does not
  // reload): the page's error is out of date and goes.
  const isDrawnNewest = builtNow !== null && !isPageFailed && shown.key === builtNow.key && loadedKey === pageKey;
  useEffect(() => {
    if (pageProblem && isDrawnNewest) {
      onPageProblem("");
    }
  }, [pageProblem, isDrawnNewest]);

  // 3. Another animation chosen: the page seeks to it, and the playhead stands at the second shown.
  const drawnKit = kitRef.current && loadedKey === pageKey ? kitRef.current : null;     // the page's own kit, once it drew this build
  useEffect(() => {
    if (drawnKit && !isPlaying) {
      drawnKit.seek(findShownSecond(drawnKit));
    }
  }, [animationIndex, loadedKey, heldMoment]);
  useEffect(() => {
    if (!isPlaying) {
      setPlayhead(findShownSecond(drawnKit));
    }
  }, [animationIndex, pageKey, loadedKey, isPlaying, heldMoment]);
  useEffect(() => setHeldMoment((held) => (held && held.place !== animationIndex ? null : held)), [animationIndex]);

  // 3b. A thing edited in the form or just added has to be on the picture: the page is asked whether it shows the thing at the
  // animation on the screen, and the picture moves only when it does not. A thing just added, or one the page has not drawn yet, is
  // looked for once the page drew the next build.
  const fieldPickRef = useRef(null);
  fieldPickRef.current = fieldPick;
  const leaveHiddenPick = () => {
    const pageDocument = frameRef.current?.contentDocument;
    if (fieldPickRef.current && pageDocument && isPickHidden([...pageDocument.querySelectorAll("[data-field]")], fieldPickRef.current.field, isElementShown)) {
      fieldPickRef.current.onClear();
    }
  };
  const showAskRef = useRef({count: 0, pageKey: ""});      // the last request seen, and the build the page showed then
  useEffect(() => {
    if (!showRequest || isPlaying || !kitRef.current || loadedKey !== pageKey) {
      return;
    }
    const isFirstLook = showAskRef.current.count !== showRequest.count;
    if (isFirstLook) {
      showAskRef.current = {count: showRequest.count, pageKey};
    }
    const isSameBuild = showAskRef.current.pageKey === pageKey;
    if (isSameBuild && (showRequest.isAdded || !isFirstLook)) {
      return;
    }
    if (showRequest.field === "") {                         // the animation itself was chosen: it is shown as it ends
      setHeldMoment(null);
      onShown(showRequest);
      Promise.resolve(kitRef.current.seek(findAnimationSecond(timing, animationIndex, kitRef.current))).then(leaveHiddenPick);
      return;
    }
    const moment = findFieldMoment(kitRef.current.listFieldMoments?.() || [], showRequest.field, animationIndex);
    if (moment) {
      setHeldMoment({field: showRequest.field, place: moment.place});
      onShown(showRequest);
      if (moment.place !== animationIndex) {
        onAnimationIndex(moment.place);
      }
      return;
    }
    const pageDocument = frameRef.current.contentDocument;
    const markList = findMarksOfPath([...pageDocument.querySelectorAll("[data-field]")], showRequest.field);
    if (isSameBuild && markList.length === 0) {
      return;
    }
    const secondList = scene.animations.map((_, place) => findAnimationSecond(timing, place, kitRef.current));
    findShowingAnimation({markList, secondList, animationIndex, seek: (second) => kitRef.current.seek(second), isShown: isElementShown})
      .then((found) => {
        onShown(showRequest);
        if (found !== animationIndex) {
          onAnimationIndex(found);
        }
      });
  }, [showRequest, loadedKey, pageKey, isPlaying]);

  // 4. Play runs the scene with the animations' timing, from the start; at its end a play of all scenes goes on to the next.
  const play = () => {
    if (!kitRef.current || !timeline) {
      return;
    }
    if (letViewGo()) {
      isPlayDueRef.current = true;
      return;
    }
    const startedAt = performance.now();
    let reportedIndex = animationIndex;                  // the animation this play last reported: the render's own index goes stale while it plays
    setIsPlaying(true);
    setHeldMoment(null);
    const step = () => {
      const second = (performance.now() - startedAt) / 1000;
      kitRef.current.seek(Math.min(second, timeline.duration));
      setPlayhead(Math.min(second, timeline.duration));
      const animationNow = timing.animations.findIndex((animation) => second <= animation.end + ANIMATION_GAP_SECONDS);
      if (animationNow >= 0 && animationNow !== reportedIndex) {
        reportedIndex = animationNow;
        onAnimationIndex(animationNow);
      }
      if (second < timeline.duration) {
        playRef.current = requestAnimationFrame(step);
      } else {
        setIsPlaying(false);
        // the last instant of a scene is faded out: the picture rests on the finished last animation, as a click on it shows
        const rest = findAnimationSecond(timing, timing.animations.length - 1, kitRef.current);
        Promise.resolve(kitRef.current.seek(rest)).then(leaveHiddenPick);
        setPlayhead(rest);
        onSceneEnded();
      }
    };
    playRef.current = requestAnimationFrame(step);
  };
  const stop = () => {
    cancelAnimationFrame(playRef.current);
    setIsPlaying(false);
    onStopPlay();
  };
  useEffect(() => () => cancelAnimationFrame(playRef.current), []);
  const pageState = isPageFailed ? "failed" : (timeline && loadedKey === pageKey && !isDrawnHidden ? "drawn" : "loading");
  useEffect(() => {      // a play of all scenes in a row starts each scene once its page has drawn it
    if (playToken && playedTokenRef.current !== playToken && pageState === "drawn") {
      playedTokenRef.current = playToken;
      play();
    }
  }, [playToken, pageState]);
  useEffect(() => {
    if (isPlayDueRef.current && drawnReactKey === reactKey) {
      isPlayDueRef.current = false;
      play();
    }
  }, [drawnReactKey, reactKey]);

  // 5. A component dropped on the scene: its kind, and for the avatar the corner it was dropped in.
  const onDragOver = (event) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = "copy";
  };
  const onDrop = (event) => {
    event.preventDefault();
    const dropped = readComponent(event.dataTransfer.getData(DRAG_TYPE));
    if (dropped) {
      const frameRect = event.currentTarget.querySelector(".frame").getBoundingClientRect();
      onDropComponent(dropped, findDropCorner(frameRect, event.clientX, event.clientY));
    }
  };

  // 6. The avatar dragged to one of the four corners; its size handle dragged out or in makes it large or small.
  const readFramePoint = (event) => {
    const frameRect = boxRef.current.querySelector(".frame").getBoundingClientRect();
    return {frameRect, left: (event.clientX - frameRect.left) / scale, top: (event.clientY - frameRect.top) / scale};
  };
  const onAvatarDown = (event) => {
    event.currentTarget.setPointerCapture(event.pointerId);
    dragRef.current = {x: event.clientX, y: event.clientY, isMoving: false};
  };
  const onAvatarMove = (event) => {
    const drag = dragRef.current;
    if (!drag) {
      return;
    }
    if (!drag.isMoving && Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < DRAG_START_PX) {
      return;
    }
    drag.isMoving = true;
    const point = readFramePoint(event);
    setDragPoint({left: point.left - avatarBox.size / 2, top: point.top - avatarBox.size / 2, corner: findDropCorner(point.frameRect, event.clientX, event.clientY)});
  };
  const onAvatarUp = (event) => {
    const drag = dragRef.current;
    dragRef.current = null;
    if (drag && drag.isMoving) {
      isDraggedRef.current = true;
      onAvatarChange({corner: findDropCorner(readFramePoint(event).frameRect, event.clientX, event.clientY)});
    }
    setDragPoint(null);
  };
  const onAvatarClick = () => {
    if (isDraggedRef.current) {
      isDraggedRef.current = false;
      return;
    }
    onComponent("avatar");
  };
  const onHandleDown = (event) => {
    event.currentTarget.setPointerCapture(event.pointerId);
    dragRef.current = {isResizing: true};
  };
  const onHandleUp = (event) => {
    if (!dragRef.current || !dragRef.current.isResizing) {
      return;
    }
    dragRef.current = null;
    const point = readFramePoint(event);
    const reach = Math.hypot(point.left - (avatarBox.left + avatarBox.size / 2), point.top - (avatarBox.top + avatarBox.size / 2)) / (avatarBox.size / 2);
    if (scene.avatar.size !== "large" && reach >= AVATAR_GROW_RATIO) {
      onAvatarChange({size: "large"});
    } else if (scene.avatar.size === "large" && reach <= AVATAR_SHRINK_RATIO) {
      onAvatarChange({size: "small"});
    }
  };
  const onHandleKey = (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onAvatarChange({size: scene.avatar.size === "large" ? "small" : "large"});
    }
  };

  // 6b. A click on the drawing opens its part of the details; the texts of the tool's page under the click go with it, so the box that holds
  // one of them gets the cursor (the page is drawn at the frame's size and scaled, so the click is turned into the frame's own pixels).
  const onToolLayerClick = (event) => {
    if (layerDragRef.current && layerDragRef.current.isDone) {     // the let-go of a drag on the board, not a tap
      layerDragRef.current = null;
      return;
    }
    clearTimeout(tapTimerRef.current);
    if (event.detail > 1) {          // the second click of a double-click: the first one opened the box already
      return;
    }
    setTypeNote("");
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    if (!pageDocument) {
      onEditText([], null, false);
      return;
    }
    event.currentTarget.focus({preventScroll: true});     // the keys after a click act on what it picked (some browsers leave a clicked button unfocused)
    const point = readFramePoint(event);
    const isPiecePage = pageDocument.querySelector("[data-piece]") !== null;
    // a tap inside the axes of the picked drawn diagram adds a point where it lands; a ready-made chart is drawn with axes
    // too, but its points come from its numbers, so a tap on it picks as on any other thing
    const isPickedPlot = picked && picked.kind === "cell" && (scene.data.cells || []).some((cell) => cell.id === picked.id && cell.plot);
    const axesPoint = isPickedPlot && boardAdd ? findAxesPointAt(pageDocument, `cell:${picked.id}`, point.left, point.top) : null;
    if (axesPoint) {
      boardAdd.onAddPoint(picked.id, axesPoint.x, axesPoint.y, axesPoint.axes);
      return;
    }
    const isOnPicked = pickBox && point.left >= pickBox.left && point.left <= pickBox.left + pickBox.width
      && point.top >= pickBox.top && point.top <= pickBox.top + pickBox.height;
    // a second press on the picked word, formula or sentence opens a box over it that writes its words (round 21's B11)
    const tappedPiece = isPiecePage && isOnPicked && pickedText ? findPieceAt(pageDocument, point.left, point.top, scale) : null;
    const tappedItem = tappedPiece ? findBoardItemOfPiece(scene.data, tappedPiece.piece) : null;
    if (tappedItem && tappedItem.kind === picked.kind && tappedItem.id === picked.id) {
      setTypingKey(picked.key);
      return;
    }
    // a page that marks its items (`data-field`: a flowchart's boxes) says which item of the data the tap landed on
    // a bare number such a page left unmarked (an axis' tick) belongs to no box, though a box may hold the same number
    const isMarkedPage = !isPiecePage && pageDocument.querySelector("[data-field]") !== null;
    const textList = listTextsAt(pageDocument, point.left, point.top).filter((text) => !isMarkedPage || !isNumberText(text));
    const fieldPick = isPiecePage ? null : findFieldAt(pageDocument, point.left, point.top, scale);
    const emptyPlace = fieldPick && !fieldPick.isGround ? null : pageDocument.defaultView?.D2V?.readEmptyPlace?.({x: point.left, y: point.top});
    // what the page makes there under words of its own ("Make the curled tail move") is a button of the bar, on a phone too
    onEditText(textList, isPiecePage ? findPieceAt(pageDocument, point.left, point.top, scale) : null, isPiecePage, fieldPick, emptyPlace?.words ? emptyPlace : null);
    // a thing that changes by a click alone (a bit turns over) changes once no second click has made it a double-click, which types
    if (emptyPlace && !isPhone) {
      setTypeNote(emptyPlace.hint);
    }
    const tapped = fieldPick ? pageDocument.defaultView?.D2V?.readTap?.(fieldPick.field, {x: point.left, y: point.top}) : null;
    if (tapped) {
      tapTimerRef.current = setTimeout(() => {
        if (tapped.values) {
          tapWriteRef.current?.(fieldPick, tapped.values, tapped.label);
        } else {
          setTypeNote(tapped.note || "");
        }
      }, DOUBLE_CLICK_MS);
    }
  };
  const tapTimerRef = useRef(0);
  const tapWriteRef = useRef(null);
  tapWriteRef.current = onFieldDragged;          // the newest one: the scene may have changed while the click waited
  useEffect(() => () => clearTimeout(tapTimerRef.current), [scene.id, scene.template, animationIndex]);

  // 6b'. A double-click on a text of the drawing types there: the box over the picture writes into that text's box of the
  // details. The chalkboard has its own box under the board, and a phone types under the drawing.
  const [typing, setTyping] = useState(null);
  const [typeNote, setTypeNote] = useState("");      // why the double-clicked text opened no box, on the line under the picture
  const [cutNote, setCutNote] = useState("");        // that the words just typed on the picture were longer than fits, once their box is closed
  useEffect(() => { setTyping(null); setTypeNote(""); setCutNote(""); }, [scene.id, scene.template, animationIndex]);
  useEffect(() => { setCutNote(""); }, [fieldPick?.field]);
  useEffect(() => { setTypeNote(""); }, [scene.data]);      // it was about a picture that is another one now (a clock where a countdown stood)
  // what a pull of the picked thing does: the page says whether it moves the thing itself
  const pullHint = fieldPick?.sayPull?.(Boolean(frameRef.current?.contentDocument?.defaultView?.D2V?.canDragField?.(fieldPick.field))) || "";
  // what a click alone does on a page whose things change by it ("Click a cell to turn its bit over"), in place of the line for every page
  const tapHint = frameRef.current?.contentDocument?.defaultView?.D2V?.readTapHint?.() || "";
  const onToolLayerDoubleClick = (event) => {
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    const panel = document.querySelector(".panel-details");
    if (!pageDocument || !panel || isPhone || isPlaying || pageDocument.querySelector("[data-piece]")) {
      return;
    }
    const point = readFramePoint(event);
    const under = findFieldAt(pageDocument, point.left, point.top, scale);
    const made = under && !under.isGround ? null : pageDocument.defaultView?.D2V?.readEmptyPlace?.({x: point.left, y: point.top});
    // a photo is changed by a double-click as words are; the words drawn over it are typed, and a piece of a drawing starts to move
    if (!made?.words && fieldPick?.picture && (fieldPick.picture.path === fieldPick.textField || !findShownElementAt(pageDocument, point.left, point.top)?.textContent.trim())) {
      fieldPick.picture.onChoose();
      return;
    }
    if (made && onFieldDragged) {      // an empty spot of a plot or of a corner: a new thing stands there
      setTypeNote("");
      onFieldDragged({field: made.picks, textField: ""}, made.values, made.label, made.picks);
      return;
    }
    const target = findTypingTarget(panel, pageDocument, point.left, point.top, scale);
    setTyping(target && target.box ? target : null);
    setTypeNote(target?.note || "");
    if (target?.note) {      // what is typed next would land in the box the first click put the cursor in
      document.activeElement?.blur();
    }
  };

  // 6c. The thing picked on the board is marked by a box round every piece of it the page has drawn (round all of them while none is drawn
  // yet); the box is measured again when the page draws another moment, and when the view is shown again on a phone (its
  // pieces measure nothing while the view is hidden behind another tab). Escape clears the pick.
  const [pickBox, setPickBox] = useState(null);
  const pickedElementsRef = useRef([]);         // the page's pieces of the picked thing, shifted while it is dragged
  const otherBoxesRef = useRef([]);             // the boxes of the page's other pieces, in frame pixels
  const mainBoxRef = useRef(null);              // the box of the picked thing's own word or formula, in frame pixels
  const [snapGuideList, setSnapGuideList] = useState([]);
  const [isCovering, setIsCovering] = useState(false);   // the dragged thing lies over another one
  const pickKey = picked ? picked.key : "";
  const [typingKey, setTypingKey] = useState("");   // the pick whose words are being written on the board itself
  const firstLetterRef = useRef("");                // the letter that opened that box, "" when a press did
  const isTyping = pickKey !== "" && typingKey === pickKey && Boolean(pickedText);
  const pickSecond = isPlaying ? -1 : findShownSecond(drawnKit);
  useEffect(() => {
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    if (!picked || !pageDocument || loadedKey !== pageKey || isPlaying) {
      setPickBox(null);
      return;
    }
    const pieceList = [...pageDocument.querySelectorAll("[data-piece]")].map((element) => element.getAttribute("data-piece"));
    const ownList = listPiecesOfItem(scene.data, pieceList, picked);
    const view = pageDocument.defaultView;
    const elementList = ownList.map((piece) => pageDocument.querySelector(`[data-piece="${CSS.escape(piece)}"]`));
    pickedElementsRef.current = elementList;
    // the word, formula, diagram or sentence itself, without its frame or meaning: its middle is the place a drop writes
    mainBoxRef.current = measurePlaceBox(pageDocument, picked.kind, picked.id);
    // the other things' boxes, which a drag snaps to
    otherBoxesRef.current = [...pageDocument.querySelectorAll("[data-piece]")].filter((element) => !elementList.includes(element))
      .map((element) => element.getBoundingClientRect()).filter((box) => box.width > 0 && box.height > 0)
      .map((box) => ({left: box.left, top: box.top, width: box.width, height: box.height}));
    const isDrawnNow = (element) => view.getComputedStyle(element).visibility !== "hidden"
      && [...element.querySelectorAll("path")].some((path) => Number(view.getComputedStyle(path).opacity) > 0);
    const drawnList = elementList.filter(isDrawnNow);
    const boxList = (drawnList.length > 0 ? drawnList : elementList).map((element) => element.getBoundingClientRect())
      .filter((box) => box.width > 0 || box.height > 0);
    if (boxList.length === 0) {
      setPickBox(null);
      return;
    }
    let left = Math.min(...boxList.map((box) => box.left));
    let top = Math.min(...boxList.map((box) => box.top));
    let width = Math.max(...boxList.map((box) => box.right)) - left;
    let height = Math.max(...boxList.map((box) => box.bottom)) - top;
    if (picked.kind === "arrow") {         // a short arrow's own box is a few pixels across: its box grows round its middle
      const least = ARROW_BOX_PX / scale;
      [left, width] = width < least ? [left + width / 2 - least / 2, least] : [left, width];
      [top, height] = height < least ? [top + height / 2 - least / 2, least] : [top, height];
    }
    // a drawn diagram (not a ready-made one) whose axes the page marked takes a point where a tap inside them lands
    const isPlot = picked.kind === "cell" && (scene.data.cells || []).some((cell) => cell.id === picked.id && cell.plot);
    const hasAxes = isPlot && elementList.some((element) => element && element.querySelector("[data-axes]"));
    setPickBox({left, top, width, height, isDrawn: drawnList.length > 0, hasAxes});
  }, [pickKey, loadedKey, pageKey, pickSecond, isPlaying, scene.data, scale, isShown, drawnReactKey]);   // a hidden view measures nothing: shown again, it measures again

  // 6c''. The arrow handle beside a picked word, formula or diagram: dragged to another one, it draws an arrow between the
  // two. While it is dragged a line follows the pointer and the thing under it is marked; a let-go anywhere else says why
  // nothing was drawn, on the line under the board.
  const [aim, setAim] = useState(null);        // {from, to, targetBox}: the line from the handle to the pointer, in frame pixels
  const [drawNote, setDrawNote] = useState("");
  useEffect(() => setDrawNote(""), [pickKey]);
  const findAimTarget = (point) => {
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    const found = pageDocument ? findPieceAt(pageDocument, point.left, point.top, scale) : null;
    const item = found ? findBoardItemOfPiece(scene.data, found.piece) : null;
    if (!item || item.kind !== "cell" || item.id === picked.id) {
      return null;
    }
    const element = pageDocument.querySelector(`[data-piece="${CSS.escape(`cell:${item.id}`)}"]`);
    const rect = element ? element.getBoundingClientRect() : null;
    return {item, box: rect ? {left: rect.left, top: rect.top, width: rect.width, height: rect.height} : null};
  };
  const aimArrow = (event) => {
    if (!event || !pickBox) {
      setAim(null);
      return;
    }
    const point = readFramePoint(event);
    const target = findAimTarget(point);
    setAim({from: [pickBox.left + pickBox.width / 2, pickBox.top + pickBox.height / 2], to: [point.left, point.top],
            targetBox: target ? target.box : null});
  };
  const letGoArrow = (event) => {
    setAim(null);
    const target = findAimTarget(readFramePoint(event));
    setDrawNote(target ? onJoinPicked(target.item.id) : "Let go on another word, formula or diagram to draw an arrow to it.");
  };
  // 6c'''. The Line and the Pen tools under the board: while one is on, a layer over the board takes the pointer, a drag
  // draws a chalk line under the finger or the mouse (straight for the Line, the path it went for the Pen), and the let-go
  // adds it to the board as fractions of the frame. Escape or the tool's button again turns the tool off.
  // The Arrow tool takes the pointer the same way: a drag from one word, formula or diagram to another draws an arrow
  // between the two; Enter adds one from the picked word, whose ends its card then chooses.
  const [drawTool, setDrawTool] = useState("");   // "", "line", "pen" or "arrow"
  const [stroke, setStroke] = useState(null);     // the points the drag went through, in frame pixels
  const arrowFromRef = useRef("");                // the id of the word the Arrow tool's drag started on
  const drawLayerRef = useRef(null);
  useEffect(() => setDrawTool(""), [scene.id]);
  useEffect(() => {                               // a tool turned on takes the keyboard, so Escape (and Enter) reach it
    if (drawTool && drawLayerRef.current) {
      drawLayerRef.current.focus({preventScroll: true});
    }
  }, [drawTool]);
  const findCellAt = (point) => {
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    const found = pageDocument ? findPieceAt(pageDocument, point.left, point.top, scale) : null;
    const item = found ? findBoardItemOfPiece(scene.data, found.piece) : null;
    return item && item.kind === "cell" ? item.id : "";
  };
  // the end of an arrow a press of the Arrow tool names: the word, formula or diagram under it, or the row of a matrix when
  // the press lands on the matrix's numbers ("M:row 2"); "" on nothing
  const findArrowEndAt = (point) => {
    const id = findCellAt(point);
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    const row = id && pageDocument ? findMatrixRowOfPiece(pageDocument, `cell:${id}`, point.left, point.top) : "";
    return row ? `${id}:${row}` : id;
  };
  // A drawing tool shows the whole board: on a phone the view under the board scrolls, and a view left scrolled down to the
  // add row would keep the board's top under the bar above it, where a finger's stroke lands on the bar instead.
  useEffect(() => {
    const view = drawTool && boxRef.current ? boxRef.current.closest(".live-view") : null;
    if (view) {
      view.scrollTop = 0;
    }
  }, [drawTool]);
  const onDrawDown = (event) => {
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    const point = readFramePoint(event);
    if (drawTool === "arrow") {
      arrowFromRef.current = findArrowEndAt(point);
      if (!arrowFromRef.current) {
        setDrawNote("Start the drag on a word, formula or diagram, and let go on another.");
        return;
      }
    }
    setStroke([[point.left, point.top]]);
  };
  const onDrawMove = (event) => {
    if (!stroke) {
      return;
    }
    const point = readFramePoint(event);
    setStroke(drawTool === "pen" ? [...stroke, [point.left, point.top]] : [stroke[0], [point.left, point.top]]);
  };
  const onDrawUp = (event) => {
    if (!stroke) {
      return;
    }
    if (drawTool === "arrow") {
      const toId = findArrowEndAt(readFramePoint(event));
      setStroke(null);
      if (!toId || toId === arrowFromRef.current) {
        setDrawNote("Let go on another word, formula or diagram to draw an arrow to it.");
        return;
      }
      setDrawTool("");
      setDrawNote(onJoinCells(arrowFromRef.current, toId));
      return;
    }
    const pointList = stroke.map(([left, top]) => [left / frameWidth, top / frameHeight]);
    // the word, formula or sentence the line was drawn at (its start, its end or its middle): it is written with that thing
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    const nearItem = pageDocument ? [stroke[0], stroke[stroke.length - 1], stroke[Math.floor(stroke.length / 2)]]
      .map(([left, top]) => findPieceAt(pageDocument, left, top, scale))
      .map((found) => (found ? findBoardItemOfPiece(scene.data, found.piece) : null))
      .find((item) => item && (item.kind === "cell" || item.kind === "sentence")) : null;
    setStroke(null);
    setDrawTool("");
    setDrawNote(boardAdd.onDraw(pointList, drawTool === "line", nearItem ? nearItem.id : null));
  };
  const onDrawKey = (event) => {
    if (event.key === "Escape") {
      setStroke(null);
      setDrawTool("");
    } else if (event.key === "Enter" && drawTool === "arrow") {
      setDrawTool("");
      boardAdd.onAdd("arrow");
    }
  };
  // 6c'. With the keyboard on the drawing, the left and right arrow keys pick the previous and the next thing the board
  // drew, in the page's order; Tab then reaches the picked thing's box, whose arrow keys move it.
  const onToolLayerKey = (event) => {
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    if ((event.key === "Delete" || event.key === "Backspace") && picked && onRemovePicked) {
      event.preventDefault();
      onRemovePicked();
      return;
    }
    if ((event.key === "Delete" || event.key === "Backspace") && !picked && fieldPick && (fieldPick.onKeptRemove || fieldPick.onRemove)) {
      event.preventDefault();
      (fieldPick.onKeptRemove || fieldPick.onRemove)();
      return;
    }
    if (event.key === "Escape" && !picked && fieldPick) {
      event.preventDefault();
      fieldPick.onClear();
      return;
    }
    // a letter typed with a thing of the board picked writes its words over it, as a press on it does
    if (picked && pickedText && !isPhone && event.key.length === 1 && event.key !== " " && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault();
      event.stopPropagation();
      firstLetterRef.current = event.key;
      setTypingKey(picked.key);
      return;
    }
    // a letter typed with an item picked goes into its words: the cursor moves to its box, which takes this key
    if (!picked && fieldPick && event.key.length === 1 && event.key !== " " && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.stopPropagation();          // the page's own letter keys wait
      if (typeNote) {                   // the person means the text that has no box, never the picked thing's name
        event.preventDefault();
        return;
      }
      fieldPick.onType();
      return;
    }
    const direction = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1}[event.key];
    if (!direction || !pageDocument || !scene.data) {
      return;
    }
    const itemList = [];
    for (const element of pageDocument.querySelectorAll("[data-piece]")) {
      const item = findBoardItemOfPiece(scene.data, element.getAttribute("data-piece"));
      if (item && item.kind !== "board" && !itemList.some((known) => known.kind === item.kind && known.id === item.id)) {
        itemList.push(item);
      }
    }
    if (itemList.length === 0) {
      return;
    }
    event.preventDefault();
    const index = picked ? itemList.findIndex((item) => `${item.kind}:${item.id}` === picked.key) : -1;
    const next = index < 0 ? (direction > 0 ? 0 : itemList.length - 1) : (index + direction + itemList.length) % itemList.length;
    onPickItem(itemList[next]);
  };

  // 6d. The picked word, formula, diagram or sentence dragged by its box: the page's pieces of it follow the pointer, and
  // the drop writes how far it moved; an arrow key steps it. A drag stops at the board's edge, so nothing is dropped out of sight.
  // A drag snaps to the other things' edges and middles and to the board's middle, within SNAP_REACH_PX screen pixels, and a
  // guide line shows where it snapped.
  const keepOnBoard = (dx, dy) => {
    if (!pickBox) {
      return [dx, dy];
    }
    const snapped = snapShift(pickBox, dx, dy, otherBoxesRef.current, frameWidth, frameHeight, SNAP_REACH_PX / scale);
    const kept = limitShift(pickBox, snapped.dx, snapped.dy, frameWidth, frameHeight);
    setSnapGuideList(kept[0] === snapped.dx && kept[1] === snapped.dy ? snapped.guideList : []);
    // landing on another thing is shown (a red box, a line under the board), never stopped (round 21's B16)
    setIsCovering(findCoverShare(pickBox, kept[0], kept[1], otherBoxesRef.current) > COVER_SHARE_SHOWN);
    return kept;
  };
  const shiftPicked = (dx, dy) => {
    for (const element of pickedElementsRef.current) {
      element.style.translate = dx === 0 && dy === 0 ? "" : `${dx}px ${dy}px`;
    }
    if (dx === 0 && dy === 0) {
      setSnapGuideList([]);
      setIsCovering(false);
    }
  };
  const dropPicked = (dx, dy) => {
    setSnapGuideList([]);
    setIsCovering(false);
    placeDropped(picked, dx, dy, mainBoxRef.current || pickBox);
  };
  // the thing `item` let go `dx`, `dy` frame pixels from where it stood, its own box `mainBox`: its new place is saved
  const placeDropped = (item, dx, dy, mainBox) => {
    if (item.kind === "drawing") {      // a drawn line has no place of its own: its points move
      onMoveDrawing(dx / frameWidth, dy / frameHeight);
      return;
    }
    const oldAt = readItemPlace(scene.data, item) ?? readBoardPlaces()[`${item.kind}:${item.id}`]?.at;
    onPlacePicked(oldAt ? shiftPlace(oldAt, dx, dy, frameWidth, frameHeight) : placeOf(mainBox, dx, dy, frameWidth, frameHeight));
  };
  // where the board's page drew each of its things and how large ({"cell:ich": {at, size}}): the editor keeps them when a person arranges by hand
  const readBoardPlaces = () => frameRef.current?.contentDocument?.defaultView?.D2V?.readBoardPlaces?.() ?? {};
  if (boardPlacesRef) {
    boardPlacesRef.current = readBoardPlaces;
  }
  // 6d'. A drag with a mouse or a finger on a word, formula, diagram or sentence that is not picked picks it and moves it in
  // the same gesture; a press that does not move is a click or a tap, which picks it as before. The drawing's layer takes
  // the finger (`touch-action: none`), so the board itself does not scroll; the view still scrolls from under the board.
  const layerDragRef = useRef(null);      // {x, y, startPx, item, elementList, box, mainBox, isMoving, isDone}
  // what a tool's page shows can be dragged: a grab hand over a thing that moves, and while it is dragged an outline
  // around the marked thing it would be dropped on
  const [grabCursor, setGrabCursor] = useState("");        // "", "can-grab" or "grabbing"
  const [dropBox, setDropBox] = useState(null);            // {left, top, width, height} in the frame's pixels
  const showGrabHand = (event) => {
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    const pageKit = pageDocument && pageDocument.defaultView && pageDocument.defaultView.D2V;
    if (!pageKit || typeof pageKit.canDragField !== "function" || isPlaying) {
      setGrabCursor("");
      return;
    }
    const point = readFramePoint(event);
    const found = findFieldAt(pageDocument, point.left, point.top, scale);
    setGrabCursor(!found || !pageKit.canDragField(found.field) ? "" : pageKit.makesNewPlace?.(found.field) ? "can-draw" : "can-grab");
  };
  const findDropBox = (pageDocument, field, left, top) => {
    for (const element of pageDocument.elementsFromPoint(left, top)) {
      const marked = element.closest("[data-field]");
      const other = marked ? marked.getAttribute("data-field") : "";
      if (other && other !== field && !other.startsWith(`${field}.`) && !marked.hasAttribute("data-field-ground")) {
        const rect = marked.getBoundingClientRect();
        return {left: rect.left, top: rect.top, width: rect.width, height: rect.height};
      }
    }
    return null;
  };
  // the other item of the dragged one's list under the point, as {field, box}, or null; the dragged item may still lie there
  const findReorderTarget = (pageDocument, field, left, top) => {
    const list = field.slice(0, field.lastIndexOf(".") + 1);
    for (const element of pageDocument.elementsFromPoint(left, top)) {
      const marked = element.closest("[data-field]");
      const other = marked ? marked.getAttribute("data-field") : "";
      if (other && other !== field && other.startsWith(list) && /^\d+$/.test(other.slice(list.length))) {
        const rect = marked.getBoundingClientRect();
        return {field: other, box: {left: rect.left, top: rect.top, width: rect.width, height: rect.height}};
      }
    }
    return null;
  };
  const endGrab = () => {
    setGrabCursor("");
    setDropBox(null);
  };
  const onToolLayerDown = (event) => {
    layerDragRef.current = null;          // a new press: a drag before it that sent no click is over
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    if (event.button !== 0 || !pageDocument || isPlaying) {
      return;
    }
    const startPx = event.pointerType === "touch" ? TOUCH_DRAG_START_PX : DRAG_START_PX;
    const point = readFramePoint(event);
    // another tool's page that lets its marked things move (`kit.onDrag`): the thing under the press follows the pointer, and
    // at the let-go the page says which values of the data the move changes
    const pageKit = pageDocument.defaultView && pageDocument.defaultView.D2V;
    // an item of a list that the page itself does not let move is dragged onto another of the list to take its place
    if (pageDocument.querySelector("[data-piece]") === null && pageKit && typeof pageKit.canDrag === "function") {
      const fieldPick = findFieldAt(pageDocument, point.left, point.top, scale);
      const isPageDrag = pageKit.canDrag() && fieldPick && pageKit.canDragField(fieldPick.field);
      // a finger pulls only the thing that is picked: on any other one it may mean to swipe
      const canTakePlace = event.pointerType !== "touch" || (Boolean(fieldPick) && fieldPickRef.current?.field === fieldPick.field);
      if (isPageDrag && !canTakePlace && pageKit.makesNewPlace?.(fieldPick.field)) {
        return;          // a finger over a recording that is not picked swipes to the next scene; once picked, it draws a place on it
      }
      const isReorder = !isPageDrag && canTakePlace && Boolean(onFieldReordered) && /\.\d+$/.test(fieldPick?.field || "");
      if (fieldPick && (pageKit.canDrag() || isReorder)) {
        const elementList = listPulledElements([...pageDocument.querySelectorAll("[data-field]")], fieldPick.field);
        layerDragRef.current = {x: event.clientX, y: event.clientY, pointerId: event.pointerId, startPx, fieldPick, elementList, start: point,
                                isReorder, canTakePlace, isMoving: false, isDone: false};
      }
      return;
    }
    const found = findPieceAt(pageDocument, point.left, point.top, scale);
    const item = found ? findBoardItemOfPiece(scene.data, found.piece) : null;
    if (!item || !isMovableKind(item.kind) || (picked && picked.key === `${item.kind}:${item.id}`)) {
      return;
    }
    const pieceList = [...pageDocument.querySelectorAll("[data-piece]")].map((element) => element.getAttribute("data-piece"));
    const elementList = listPiecesOfItem(scene.data, pieceList, item)
      .map((piece) => pageDocument.querySelector(`[data-piece="${CSS.escape(piece)}"]`)).filter(Boolean);
    const rectList = elementList.map((element) => element.getBoundingClientRect()).filter((rect) => rect.width > 0 || rect.height > 0);
    if (rectList.length === 0) {
      return;
    }
    const left = Math.min(...rectList.map((rect) => rect.left));
    const top = Math.min(...rectList.map((rect) => rect.top));
    const box = {left, top, width: Math.max(...rectList.map((rect) => rect.right)) - left,
                 height: Math.max(...rectList.map((rect) => rect.bottom)) - top};
    layerDragRef.current = {x: event.clientX, y: event.clientY, pointerId: event.pointerId, startPx, item, elementList, box,
                            mainBox: measurePlaceBox(pageDocument, item.kind, item.id) || box, isMoving: false, isDone: false};
  };
  const readLayerShift = (drag, event) => limitShift(drag.box, (event.clientX - drag.x) / scale, (event.clientY - drag.y) / scale,
                                                     frameWidth, frameHeight);
  const onToolLayerMove = (event) => {
    const drag = layerDragRef.current;
    if (!drag || drag.isDone) {
      if (event.pointerType !== "touch" && event.buttons === 0) {
        showGrabHand(event);
      }
      return;
    }
    if (!drag.isMoving) {
      if (Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < drag.startPx) {
        return;
      }
      drag.isMoving = true;
      event.currentTarget.setPointerCapture(drag.pointerId);
      if (drag.item) {
        onPickItem(drag.item);
      }
    }
    const [dx, dy] = drag.fieldPick ? [(event.clientX - drag.x) / scale, (event.clientY - drag.y) / scale] : readLayerShift(drag, event);
    drag.layerList = drag.layerList || drag.elementList.map((element) => element.style.zIndex);
    drag.pullList = drag.pullList || drag.elementList.map(measurePull);
    // a page that draws the pull itself (a needle turning) keeps the thing where it draws it; any other page's thing is shifted
    let isDrawnByPage = false;
    const shiftElements = () => {
      for (const [place, element] of drag.elementList.entries()) {
        element.style.translate = isDrawnByPage ? "" : drag.pullList[place](dx, dy);
        // over what it is pulled across: a card is not lost behind the next column; what the page draws itself keeps its own layer
        element.style.zIndex = isDrawnByPage ? drag.layerList[place] : PULLED_LAYER;
      }
    };
    if (drag.fieldPick) {
      const pageDocument = frameRef.current && frameRef.current.contentDocument;
      const pageKit = pageDocument && pageDocument.defaultView && pageDocument.defaultView.D2V;
      if (drag.isReorder) {
        setGrabCursor("grabbing");
        setDropBox(findReorderTarget(pageDocument, drag.fieldPick.field, drag.start.left + dx, drag.start.top + dy)?.box || null);
      } else if (pageKit && typeof pageKit.canDragField === "function" && pageKit.canDragField(drag.fieldPick.field)) {
        setGrabCursor(pageKit.makesNewPlace?.(drag.fieldPick.field) ? "can-draw" : "grabbing");
        const x =drag.start.left + dx;
        const y = drag.start.top + dy;
        const values = pageKit.readDrag(drag.fieldPick.field, {dx, dy, x, y});
        const drawn = pageKit.drawDrag?.(drag.fieldPick.field, values);
        isDrawnByPage = drawn === true;
        // with no values the let-go joins it to the thing under the pointer, or takes that one's place, so that one is outlined
        const dropTarget = values || !drag.canTakePlace ? null : findReorderTarget(pageDocument, drag.fieldPick.field, x, y);
        setDropBox(values && !drawn ? findDropBox(pageDocument, drag.fieldPick.field, x, y) : dropTarget?.box || null);
      }
    }
    shiftElements();
  };
  const onToolLayerUp = (event) => {
    endGrab();
    const drag = layerDragRef.current;
    if (!drag || !drag.isMoving) {
      layerDragRef.current = null;
      return;
    }
    drag.isDone = true;             // the click that follows a let-go is no tap
    drag.elementList.forEach((element, place) => {
      element.style.translate = "";
      element.style.zIndex = drag.layerList?.[place] ?? "";
    });
    if (drag.fieldPick) {
      const dx = (event.clientX - drag.x) / scale;
      const dy = (event.clientY - drag.y) / scale;
      const pageDocument = frameRef.current && frameRef.current.contentDocument;
      const pageKit = pageDocument && pageDocument.defaultView && pageDocument.defaultView.D2V;
      if (drag.isReorder) {
        const target = pageDocument && findReorderTarget(pageDocument, drag.fieldPick.field, drag.start.left + dx, drag.start.top + dy);
        if (target) {
          onFieldReordered(drag.fieldPick, target.field);
        } else {
          onDroppedNowhere?.(drag.fieldPick, false);
        }
        return;
      }
      const answer = pageKit ? pageKit.readDrag(drag.fieldPick.field, {dx, dy, x: drag.start.left + dx, y: drag.start.top + dy}) : null;
      const {show_animation: shownAnimation, note, picks: madeField, holds_view: view, ...values} = answer || {};
      const isChanged = Object.keys(values).length > 0;
      if (!isChanged) {
        pageKit?.drawDrag?.(drag.fieldPick.field, null, true);    // nothing changed: the page draws the thing where it stood
      }
      if (answer && !isChanged) {
        onDroppedNowhere?.(drag.fieldPick, true, note);
      } else if (answer && onFieldDragged) {
        heldViewRef.current = view ? {field: drag.fieldPick.field, place: shownAnimation ? shownAnimation - 1 : animationIndex, view} : null;
        if (onFieldDragged(drag.fieldPick, values, note, madeField) === false) {      // the studio let nothing change
          pageKit?.drawDrag?.(drag.fieldPick.field, null, true);
          return;
        }
        if (shownAnimation) {      // the drag changed the thing's start: the picture goes to where the start is seen
          onSeek(sceneIndex, shownAnimation - 1);
        }
      } else if (!answer && onFieldReordered && drag.canTakePlace) {
        // a drag the page makes nothing of (a pie's legend line) moves the item to the place of the one it is let go on
        const target = pageDocument && findReorderTarget(pageDocument, drag.fieldPick.field, drag.start.left + dx, drag.start.top + dy);
        if (target) {
          onFieldReordered(drag.fieldPick, target.field);
        } else {
          onDroppedNowhere?.(drag.fieldPick, Boolean(pageKit?.canDragField?.(drag.fieldPick.field)));
        }
      }
      return;
    }
    const [dx, dy] = readLayerShift(drag, event);
    placeDropped(drag.item, dx, dy, drag.mainBox);
  };
  const isPickedMoved = Boolean(picked && isMovableKind(picked.kind)
    && (readItemMove(scene.data, picked) || readItemPlace(scene.data, picked)));
  // a thing standing in another part of a wide board lies outside the frame at this moment: no box is drawn out on the
  // stage, and the line under it names its part, with a button to the animation whose camera shows it
  const isPickOffBoard = Boolean(pickBox && (pickBox.left + pickBox.width <= 0 || pickBox.left >= frameWidth
    || pickBox.top + pickBox.height <= 0 || pickBox.top >= frameHeight));
  const offBoardPart = isPickOffBoard && picked ? findPartOfItem(scene, picked) : null;
  const stepPicked = (key, isLarge) => {
    const oldAt = readItemPlace(scene.data, picked) ?? readBoardPlaces()[picked.key]?.at;
    const step ={ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[key];
    const size = isLarge ? MOVE_LARGE_STEP : MOVE_STEP;
    if (picked.kind === "drawing") {
      if (step) {
        onMoveDrawing(step[0] * size, step[1] * size);
      }
      return;
    }
    const at = oldAt && step ? shiftPlace(oldAt, step[0] * size * frameWidth, step[1] * size * frameHeight, frameWidth, frameHeight)
      : pickBox ? stepPlace(mainBoxRef.current || pickBox, key, isLarge, frameWidth, frameHeight) : null;
    if (at !== null) {
      onPlacePicked(at);
    }
  };
  useEffect(() => {
    if (!picked) {
      return undefined;
    }
    const onKey = (event) => {
      if (event.key === "Escape") {
        onClearPick();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [pickKey]);

  // 7. A sideways swipe on the stage changes the scene (on a phone, where the scene list is another tab); not while a thing
  // is picked, whose drag would otherwise end on the next scene.
  const onTouchStart = (event) => {
    const touch = event.touches[0];
    touchRef.current = {x: touch.clientX, y: touch.clientY};
  };
  const onTouchEnd = (event) => {
    const start = touchRef.current;
    touchRef.current = null;
    if (!start || dragRef.current || picked || layerDragRef.current?.isMoving) {      // a thing of the drawing was pulled: its let-go is no swipe
      return;
    }
    const touch = event.changedTouches[0];
    if (Math.abs(touch.clientX - start.x) >= SWIPE_PX && Math.abs(touch.clientY - start.y) < SWIPE_PX) {
      onStepScene(touch.clientX < start.x ? 1 : -1);
    }
  };

  const avatarBox = placeAvatar(scene.avatar, videoKind, project.resolution);
  // a chalkboard with no word, formula or diagram is shown as an empty board with a line saying what to do, never as the last
  // drawing faded under the checker's finding
  const isBoardEmpty = Boolean(boardAdd) && boardAdd.isEmpty;
  const firstFinding = preview && !preview.timeline && !isBoardEmpty && preview.findings[0];
  const problemText = firstFinding ? ((entry && sayFormProblem(entry, scene.data, firstFinding, scene.animations)) || sayCheckerSentence(entry, firstFinding)) : "";
  // The tool's page that cannot draw an action's typed target says so in its own words ("object: 'x' in layer_stack ..."): when the form finds
  // that the action names a value the content does not hold, the live view says it by the action and its animation, as the Problems list does.
  const firstMissing = pageProblem && entry ? findMissingTargets(entry, scene)[0] : undefined;
  const pageProblemText = firstMissing ? sayMissingTarget(firstMissing).headline : pageProblem && pageProblem.detail;
  const isProblemInRedLine = !firstMissing && faultList.length > 0;      // the red line under the picture says what is wrong and opens its box: the page's error would say it twice
  const animationCount = scene.animations.length;
  const animationWords = (scene.animations[animationIndex] || {}).words;
  const avatarClass = component === "avatar" ? "avatar chosen" : "avatar";
  const wholeTimeline = buildTimeline(project, timingList);
  const drawnFrame = drawnFrameRef.current;
  const isOldShown = Boolean(drawnFrame) && drawnFrame.reactKey !== reactKey && loadedKey !== pageKey && Boolean(timeline);
  // One list with keys, never two places in the markup: the page that holds the drawn scene keeps its place in the document while the next build
  // loads beside it, and a page moved to another place would load again and show nothing.
  const pageFrames = [];
  if (isOldShown && !isBoardEmpty) {
    pageFrames.push(<iframe key={drawnFrame.reactKey} title="Previous scene page" aria-hidden="true" tabIndex={-1} className="frame-old"
                            src={`media-vibe-studio/renderer_web/templates/${drawnFrame.template}.html`} width={frameWidth} height={frameHeight} />);
  }
  if (timeline && !isBoardEmpty) {
    pageFrames.push(<iframe key={reactKey} ref={frameRef} title="Scene page" onLoad={onFrameLoad}
                            className={loadedKey === pageKey ? "frame-page" : "frame-page loading"}
                            src={`media-vibe-studio/renderer_web/templates/${timeline.template}.html`} width={frameWidth} height={frameHeight} />);
  }
  const isDragging = dragPoint !== null;
  const shownAvatar = avatarBox && isDragging ? {...avatarBox, left: dragPoint.left, top: dragPoint.top} : avatarBox;
  const handleSize = shownAvatar ? Math.min(SIZE_HANDLE_PX / scale, shownAvatar.size * 0.35) : 0;   // on a small face the handle stays in its corner and never covers the face's middle
  // the add buttons of a chalkboard (a word, a formula, ..., the Line and the Pen), in the row under the board, and the
  // reasons a kind is blocked
  // on a phone each button is an icon over one short word, so all eight stand in two rows that fit the screen
  const wordOf = (choice) => (isPhone && PHONE_ADD_WORD[choice.key]) || choice.label;
  const renderAddButtons = () => [
    ...boardAdd.choiceList.map((choice) => (choice.key === "arrow" ? (
      <Button key={choice.key} size="compact-sm" variant={drawTool === "arrow" ? "filled" : "default"} leftSection={<Icon name="plus" />}
              aria-label="Draw an arrow" aria-pressed={drawTool === "arrow"} disabled={choice.isBlocked} title={choice.hint || choice.about}
              onClick={() => { setStroke(null); setDrawNote(""); setDrawTool(drawTool === "arrow" ? "" : "arrow"); }}>{wordOf(choice)}</Button>
    ) : (
      <Button key={choice.key} size="compact-sm" variant="default" leftSection={<Icon name="plus" />}
              aria-label={`Add ${choice.label.toLowerCase()}`} disabled={choice.isBlocked} title={choice.hint || choice.about}
              onClick={() => boardAdd.onAdd(choice.key)}>{wordOf(choice)}</Button>
    ))),
    ...[["line", "Line", "line"], ["pen", "Pen", "pen"]].map(([tool, label, icon]) => (
      <Button key={tool} size="compact-sm" variant={drawTool === tool ? "filled" : "default"} leftSection={<Icon name={icon} />}
              aria-pressed={drawTool === tool} disabled={boardAdd.isDrawingFull} title={boardAdd.drawingHint}
              aria-label={tool === "line" ? "Draw a straight line" : "Draw with the chalk"}
              onClick={() => { setStroke(null); setDrawTool(drawTool === tool ? "" : tool); }}>
        <span className="board-draw-label">{label}</span>
      </Button>
    )),
  ];
  const addHintList = boardAdd ? [...new Set(boardAdd.choiceList.filter((choice) => choice.isBlocked).map((choice) => choice.hint))] : [];
  // a desktop's tall board leaves dark room on both sides: the add buttons stand on its left and the line on its right, so
  // the board takes the height they took under it
  const hasSideTools = Boolean(boardAdd) && !isPhone && sideRoom >= SIDE_TOOLS_MIN_PX;
  // on a phone the picture keeps its size when a thing is picked, so a second tap on the same spot meets the same thing: the buttons of the thing
  // push Play and the timeline down, where they are scrolled to
  const screenKey = `${window.innerWidth}x${window.innerHeight}`;
  const freeRowRef = useRef({screenKey: "", height: 0});
  useLayoutEffect(() => {
    const height = boxRef.current?.clientHeight ?? 0;
    if (isPhone && !fieldPick && height >= window.innerHeight * LEAST_PICTURE_SHARE) {      // the details tab shows a smaller one
      freeRowRef.current = {screenKey, height};
    }
  });
  const pickedRowHeight = isPhone && fieldPick && freeRowRef.current.screenKey === screenKey ? freeRowRef.current.height : 0;
  return (
    <section className="live-view" aria-label="Live view" data-drawing={drawTool ? "true" : "false"} data-side-tools={hasSideTools ? "true" : "false"}
             style={hasSideTools ? {"--side-room": `${sideRoom}px`} : pickedRowHeight > 0 ? {"--picture-row": `${pickedRowHeight}px`} : undefined}>
      {/* a tap on the dark stage round the board lets the pick go: a phone's full board may have no empty spot, and no Escape key */}
      <div className="frame-box stage" ref={boxRef} onDragOver={onDragOver} onDrop={onDrop} data-testid="drop-area" data-picking={picked ? "true" : "false"}
           onTouchStart={onTouchStart} onTouchEnd={onTouchEnd}
           onClick={(event) => { if (picked && event.target === event.currentTarget) { onClearPick(); } }}>
        <div className={firstFinding || isPageFailed ? "frame dimmed" : "frame"} data-testid="frame" data-page-state={pageState}
             style={{width: frameWidth, height: frameHeight, transform: `translate(-50%,-50%) scale(${scale})`, "--inverse-scale": 1 / scale}}>
          {pageFrames}
          {frameWidth < frameHeight && ["left", "right"].map((side) => (
            <span key={side} className={`phone-cut-band ${side}`} data-testid={`phone-cut-${side}`} aria-hidden="true"
                  style={{width: PHONE_SIDE_BAND_PX}} />
          ))}
          {typing && <PictureTyping target={typing} onClose={(note) => { setTyping(null); setCutNote(note); }} onNote={setTypeNote} />}
          {fieldPick && !typing && !isPlaying && <PickedOutline frameRef={frameRef} field={fieldPick.field} textField={fieldPick.textField}
                                                                          name={fieldPick.name} onResize={fieldPick.onResize} />}
          {!isPhone && fieldPick && !typing && !isPlaying && <ItemBar fieldPick={fieldPick} onMoved={onFieldMoved}
                                                                  titleBottom={frameRef.current?.contentDocument?.querySelector(".d2v-header")?.getBoundingClientRect().bottom || 0}
                                                                  {...measureItem(frameRef.current?.contentDocument, fieldPick.field)}
                                                                  drawnList={listDrawnBeside(frameRef.current?.contentDocument, fieldPick.field, frameHeight)}
                                                                  isFootTaken={Boolean(firstFinding || (pageProblem && !isProblemInRedLine))}
                                                                  frameHeight={frameHeight} roomWidth={boxRef.current?.clientWidth}
                                                                  roomBelow={((boxRef.current?.clientHeight ?? 0) / scale - frameHeight) / 2}
                                                                  pixelSize={1 / scale} />}
          {dropBox && <div className="picture-drop-target" style={dropBox} />}
          <button type="button" className={`tool-layer${component === "tool" ? " chosen" : ""}${grabCursor ? ` ${grabCursor}` : ""}`}
                  aria-label={`The drawing: ${scene.template.replace(/_/g, " ")}`} onClick={onToolLayerClick} onKeyDown={onToolLayerKey}
                  onDoubleClick={onToolLayerDoubleClick}
                  onPointerDown={onToolLayerDown} onPointerMove={onToolLayerMove} onPointerUp={onToolLayerUp}
                  onPointerCancel={() => { layerDragRef.current = null; endGrab(); }} onPointerLeave={endGrab} />
          {pickBox && picked && !isPickOffBoard && (
            <PickBox box={pickBox} isDrawn={pickBox.isDrawn} scale={scale} name={picked.name} canMove={isMovableKind(picked.kind)}
                     isCovering={isCovering} keepOnBoard={keepOnBoard} onDrag={shiftPicked} onDrop={dropPicked} onStep={stepPicked} onTap={onToolLayerClick}
                     onRemove={onRemovePicked} />
          )}
          {pickBox && picked && !isPickOffBoard && isTyping && (
            <BoardTextBox box={pickBox} scale={scale} frameWidth={frameWidth} value={pickedText.value} name={picked.name}
                          isFormula={pickedText.isFormula} maxLength={pickedText.maxLength} onStart={pickedText.onStart || (() => {})}
                          onChange={pickedText.onChange} firstLetter={firstLetterRef.current}
                          onClose={() => { firstLetterRef.current = ""; setTypingKey(""); }} />
          )}
          {pickBox && picked && !isPickOffBoard && picked.kind === "cell" && onJoinPicked && !isJustAdded && !isTyping && (
            <ArrowHandle box={pickBox} scale={scale} frameWidth={frameWidth} frameHeight={frameHeight} otherBoxList={otherBoxesRef.current}
                         name={picked.name} onAim={aimArrow} onLetGo={letGoArrow} />
          )}
          {aim && (
            <svg className="aim-layer" width={frameWidth} height={frameHeight} aria-hidden="true">
              <line x1={aim.from[0]} y1={aim.from[1]} x2={aim.to[0]} y2={aim.to[1]} strokeWidth={3 / scale} />
            </svg>
          )}
          {aim && aim.targetBox && (
            <span className="aim-target" data-testid="aim-target" aria-hidden="true"
                  style={{left: aim.targetBox.left, top: aim.targetBox.top, width: aim.targetBox.width, height: aim.targetBox.height}} />
          )}
          {drawTool && (
            <div className="draw-layer" data-testid="draw-layer" role="application" tabIndex={0} ref={drawLayerRef}
                 aria-label={{line: "Drag across the board to draw a straight chalk line", pen: "Drag across the board to draw with the chalk",
                   arrow: "Drag from one word to another to draw an arrow, or press Enter to add one and choose its ends in its card"}[drawTool]}
                 onPointerDown={onDrawDown} onPointerMove={onDrawMove} onPointerUp={onDrawUp}
                 onPointerCancel={() => setStroke(null)} onKeyDown={onDrawKey}
                 onTouchStart={(event) => event.stopPropagation()} onTouchEnd={(event) => event.stopPropagation()}>
              {stroke && (
                <svg width={frameWidth} height={frameHeight} aria-hidden="true">
                  <polyline points={stroke.map((point) => point.join(",")).join(" ")} strokeWidth={6} fill="none" />
                </svg>
              )}
            </div>
          )}
          {snapGuideList.map((guide) => (
            <span key={`${guide.axis}${guide.at}`} className={`snap-guide snap-guide-${guide.axis}`} data-testid="snap-guide" aria-hidden="true"
                  style={guide.axis === "x" ? {left: guide.at, width: 1 / scale} : {top: guide.at, height: 1 / scale}} />
          ))}
          {isDragging && AVATAR_CORNERS.map((corner) => {
            const spot = placeAvatar({...scene.avatar, corner}, videoKind, project.resolution);
            return <span key={corner} className={corner === dragPoint.corner ? "corner-target near" : "corner-target"} data-corner={corner}
                         aria-hidden="true" style={{left: spot.left, top: spot.top, width: spot.size, height: spot.size}} />;
          })}
          {shownAvatar && (
            <div className={isDragging ? "avatar-wrap dragging" : "avatar-wrap"} data-testid="avatar-box"
                 style={{left: shownAvatar.left, top: shownAvatar.top, width: shownAvatar.size, height: shownAvatar.size}}>
              <button type="button" aria-label="The avatar" data-testid="avatar" className={avatarClass}
                      title="Drag the face to a corner" onPointerDown={onAvatarDown} onPointerMove={onAvatarMove}
                      onPointerUp={onAvatarUp} onPointerCancel={() => { dragRef.current = null; setDragPoint(null); }}
                      onClick={onAvatarClick}
                      style={{backgroundImage: `url(${findFaceUrl(project, scene.avatar.face || project.face)})`}} />
              <button type="button" className="avatar-size-handle" data-testid="avatar-size-handle" aria-label="Make the face larger or smaller"
                      title="Drag out for large, in for small" onPointerDown={onHandleDown} onPointerUp={onHandleUp}
                      onKeyDown={onHandleKey}
                      style={{width: handleSize, height: handleSize, borderWidth: 2 / scale}} />
            </div>
          )}
        </div>
        {isExample && (!fieldPick || isPhone) && (      /* the picked thing's bar takes its place */
          <div className="example-note">
            <span>Example: replace with your own</span>
            {boardAdd && boardAdd.onRemoveExample && (
              <Button size="compact-xs" variant="default" onClick={boardAdd.onRemoveExample}>Remove the example</Button>
            )}
          </div>
        )}
        <div className="frame-notes">
          {isBoardEmpty && (
            <p className="frame-note">
              The board is empty. Add a word, a formula or a diagram with the buttons {hasSideTools ? "on the left of the board" : "under the board"}.
            </p>
          )}
          {!isBoardEmpty && (isBuilding || (timeline && loadedKey !== pageKey && !pageProblem)) && <p className="frame-note">Building the view…</p>}
          {firstFinding && <p className="frame-note" role="alert">Cannot show this scene yet: {problemText}</p>}
          {pageProblem && !isProblemInRedLine && <p className="frame-note" role="alert">{pageProblemText}</p>}
        </div>
        {watchVideo && (
          <div className="stage-video" data-testid="stage-video">
            <video src={watchVideo} controls autoPlay playsInline />
            <Button className="stage-video-close" size="compact-md" variant="default" onClick={onCloseVideo}>Back to editing</Button>
          </div>
        )}
        {stagePicture && stagePicture.sceneId === scene.id && (
          <div className="stage-picture on-stage" data-testid="stage-picture">
            <div className="stage-picture-frame">
              <img src={stagePicture.url} alt={stagePicture.title} />
              {stagePicture.pointList.map((point) => (
                <span key={point.number} className="stage-dot" data-testid="stage-dot" style={{left: `${point.x * 100}%`, top: `${point.y * 100}%`}}>{point.number}</span>
              ))}
            </div>
            <Text className="stage-picture-line" size="sm" role="status">{stagePicture.line}</Text>
            <Button className="stage-video-close" size="compact-md" variant="default" onClick={onCloseStagePicture}>Back to editing</Button>
          </div>
        )}
      </div>
      {faultList.length > 0 && (
        <Text className="stage-line" size="sm" c="red" role="status" data-testid="content-fault">
          {faultList[0][1]}.
          {onOpenBox && <Button size="compact-sm" variant="default" ml="xs" onClick={() => onOpenBox(faultList[0][0])}>Show its box</Button>}
          {remedy && onRemedy && <Button size="compact-sm" variant="default" ml="xs" onClick={() => onRemedy(remedy)}>{remedy.label}</Button>}
        </Text>
      )}
      {pageNoteList.length > 0 && !pageProblem && loadedKey === pageKey && (
        <Text className="stage-line" size="sm" role="status" data-testid="page-note">{pageNoteList.join(" ")}</Text>
      )}
      <Text className="stage-line" size="sm" c={picked ? undefined : "dimmed"} data-testid="stage-line" aria-live="polite" data-typing-refused={typeNote ? "yes" : undefined}>
        {drawTool
          ? ({line: "Drag across the board to draw a straight line. Escape stops.", pen: "Drag across the board to draw. Escape stops.",
              arrow: drawNote || "Drag from one word, formula or diagram to another to draw an arrow. Escape stops."}[drawTool])
          : picked && offBoardPart
          ? (
            <>
              {`${picked.name} is in ${offBoardPart.title}. The camera shows another part of the board now. `}
              {offBoardPart.index >= 0 && (
                <Button size="compact-sm" variant="default" onClick={() => onSeek(sceneIndex, offBoardPart.index)}>Show {offBoardPart.title}</Button>
              )}
            </>
          )
          : picked && isCovering
          ? `${picked.name} lies over another thing. Let go here to keep it there, or drag it on to an empty spot.`
          : picked
          ? (drawNote || (isJustAdded ? (isPhone ? `${picked.name} added. Drag it to move it.`
                                                : `${picked.name} added. Drag it to move it. Tap an empty spot to let go.`)
                                    : (isPhone ? sayPickedLineOnPhone : sayPickedLine)({...picked, isDrawn: pickBox ? pickBox.isDrawn : picked.isDrawn,
                                                                                        hasAxes: Boolean(pickBox && pickBox.hasAxes)})
                                      + (!isPhone && onRemovePicked ? " Delete removes it." : "")))
          : (scene.template === "chalkboard" ? (isPhone ? "Tap a word, formula or sentence to change it." : "Tap a word, formula, arrow or sentence on the board to change it.")
                                              : typeNote || cutNote || pullHint || (isPhone ? tapHint.replace(/^Click/, "Tap").replace(/, double-click.*$/, ".") : tapHint) || (isPhone ? "Tap the drawing to change it."
                                                         : "Click the drawing to pick a thing, double-click its words to type on them."))}
      </Text>
      {/* on a phone the pick stays on the board, so the finger can drag it; its card is one tap away. The row keeps its
          height while nothing is picked, so a pick never moves the board under the finger. */}
      {/* on a phone the strip under the board holds: the animation stepper with, while a thing is picked, its buttons; the box
          that writes the picked thing; the add buttons in two rows */}
      {isPhone && (
        <div className="phone-strip" role="group" aria-label={picked ? `${picked.name} picked` : fieldPick ? `${fieldPick.name} picked` : "Under the board"}>
        <div className="stage-pick-buttons">
          {boardAdd && animationCount > 1 && (
            <div className="animation-stepper" role="group" aria-label="Animations">
              <ActionIcon size={40} variant="default" aria-label="Previous animation" disabled={animationIndex === 0}
                          onClick={() => { if (isPlaying) { stop(); } onSeek(sceneIndex, animationIndex - 1); }}><Icon name="left" /></ActionIcon>
              <Text size="sm" className="animation-stepper-count">Animation {animationIndex + 1} of {animationCount}</Text>
              <ActionIcon size={40} variant="default" aria-label="Next animation" disabled={animationIndex >= animationCount - 1}
                          onClick={() => { if (isPlaying) { stop(); } onSeek(sceneIndex, animationIndex + 1); }}><Icon name="right" /></ActionIcon>
            </div>
          )}
          {picked && <Button size="compact-md" variant="default" onClick={onOpenPicked}>Open its card</Button>}
          {/* another tool's item tapped on its drawing: its card, its removal, and letting go of it */}
          {fieldPick && <Button size="compact-md" variant="default" onClick={fieldPick.onOpen}>Open its card</Button>}
          {fieldPick && fieldPick.onRemove && !fieldPick.isPair && (
            <ActionIcon size={40} variant="default" color="red" aria-label={`Remove ${fieldPick.name}`} title={fieldPick.fewest ? `The list keeps at least ${fieldPick.fewest}` : `Remove ${fieldPick.name}`}
                        data-disabled={fieldPick.fewest ? "true" : undefined} aria-disabled={fieldPick.fewest ? "true" : undefined}
                        onClick={fieldPick.fewest ? fieldPick.onKeptRemove : fieldPick.onRemove}><Icon name="trash" size={20} /></ActionIcon>
          )}
          {fieldPick && fieldPick.fewest > 0 && fieldPick.onRemove && !fieldPick.isPair && <span className="picture-item-least">{fieldPick.fewest} at least</span>}
          {fieldPick && <Button size="compact-md" variant="subtle" onClick={fieldPick.onClear}>Done</Button>}
          {isPickedMoved && <Button size="compact-md" variant="default" onClick={() => onPlacePicked(undefined)}>Put it back</Button>}
          {picked && onRemovePicked && (
            <ActionIcon size={40} variant="default" color="red" aria-label={`Remove ${picked.name}`} title={`Remove ${picked.name}`}
                        onClick={onRemovePicked}><Icon name="trash" size={20} /></ActionIcon>
          )}
        </div>
        {/* the picked word, formula or sentence is written here, first under the stepper, so the board stays in sight and the
            box is never under the tab bar while the person types */}
        {pickedText && <PickedTextBox key={pickedText.key} pickedText={pickedText} inputRef={pickedTextRef} />}
        {isPhone && fieldPick && !isPlaying && <ItemBar fieldPick={fieldPick} onMoved={onFieldMoved} isUnder />}
        {/* a formula's maths keys, one row that scrolls sideways, so a fraction is two taps with the board in sight */}
        {pickedText && pickedText.isFormula && (
          <FormulaKeys boxRef={pickedTextRef} ariaLabel="the picked formula" value={pickedText.value} onChange={pickedText.onChange} />
        )}
        {/* the add buttons: two rows of an icon over a word, named the same whether or not a thing is picked */}
        {boardAdd && <div className="board-add-buttons" role="group" aria-label="Add to the board">{renderAddButtons()}</div>}
        {boardAdd && !picked && addHintList.map((hint) => (
          <Text key={hint} size="xs" c="dimmed" className="board-add-hint">{hint}</Text>
        ))}
        {/* the picked thing's chalk, the animation that brings it in, its ring and its line */}
        {pickSheet}
        </div>
      )}
      {/* a chalkboard's things are added here, under the board, and the new one is picked on it */}
      {boardAdd && !isPhone && (
        <div className="board-add-row" role="group" aria-label="Add to the board">
          {renderAddButtons()}
          {addHintList.map((hint) => <Text key={hint} size="xs" c="dimmed" className="board-add-hint">{hint}</Text>)}
        </div>
      )}
      <div className="animation-bar">
        <Button size="md" variant="default" leftSection={<Icon name={isPlaying ? "stop" : "play"} />} onClick={isPlaying ? stop : play}
                disabled={!timeline}>
          {isPlaying ? "Stop" : "Play"}
        </Button>
        <Button size="md" variant={isPlayingAll ? "filled" : "default"} leftSection={<Icon name={isPlayingAll ? "stop" : "playAll"} />}
                onClick={isPlayingAll ? stop : onPlayAll} disabled={!timeline}>
          {isPlayingAll ? "Stop all" : "Play all"}
        </Button>
        <PlayTime timeline={wholeTimeline} sceneIndex={sceneIndex} />
        <Text className="animation-count" size="sm">Animation {animationIndex + 1} of {animationCount}</Text>
        {isPhone && (       /* the component bar is not on a phone: this opens it in a sheet */
          <ActionIcon size={42} variant="default" aria-label="Add a part or a scene" title="Add a part or a scene"
                      onClick={onOpenAdd}><Icon name="plus" /></ActionIcon>
        )}
        {notice}
      </div>
      <UnstyledButton className={component === "words" ? "words-strip chosen" : "words-strip"}
                      aria-label="The words of this animation" onClick={() => onEditWords(animationIndex)}>
        {animationWords || <Text span c="dimmed">No words yet: tap to write what the voice says</Text>}
      </UnstyledButton>
      <Timeline project={project} timeline={wholeTimeline} selectedIndex={sceneIndex} animationIndex={animationIndex} isPlaying={isPlaying}
                onSeek={(sceneNumber, animationNumber) => { if (isPlaying) { stop(); } onSeek(sceneNumber, animationNumber); }}
                onMoveScene={onMoveScene} />
    </section>
  );
}
