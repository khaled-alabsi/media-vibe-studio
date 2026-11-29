// The live view, the stage in the middle: the tool's own page shows the scene at the chosen animation, at the video's real size
// scaled to the largest the stage allows, with the avatar's circle drawn over it where it will be. No video is rendered
// for it. Under the stage: the words of the animation, Play and Play all with the time, and the timeline of the whole project.
import {useEffect, useRef, useState} from "react";
import {ActionIcon, Button, Text, TextInput, UnstyledButton} from "@mantine/core";
import {addBasePath, findBasePath} from "./base_path.js";
import {ANIMATION_GAP_SECONDS} from "./project_model.js";
import {sayCheckerSentence, sayFormProblem} from "./form_problem.js";
import {findMissingTargets, sayMissingTarget} from "./target_check.js";
import {DRAG_TYPE, readComponent} from "./ComponentBar.jsx";
import {Icon} from "./icons.jsx";
import {findFaceUrl} from "./MakerParts.jsx";
import {setPlayhead, usePlayhead} from "./playhead.js";
import {findPieceAt, listTextsAt} from "./stage_text.js";
import {findBoardItemOfPiece, listPiecesOfItem} from "./chalkboard_model.js";
import {MOVE_LARGE_STEP, MOVE_STEP, isMovableKind, limitShift, placeOf, readItemMove, readItemPlace, sayPickedLine, shiftPlace, snapShift,
        stepPlace} from "./board_move.js";
import {PickBox} from "./PickBox.jsx";
import {Timeline} from "./Timeline.jsx";
import {buildTimeline, sayPlayTime} from "./timeline_model.js";

const AVATAR_SHARE = {small: 0.22, large: 0.5};   // the avatar's width as a share of the frame's shorter side
const AVATAR_MARGIN_SHARE = 0.03;                  // its distance from the frame's edge, as a share of the same side
const AVATAR_CORNERS = ["top-left", "top-right", "bottom-left", "bottom-right"];
const SNAP_REACH_PX = 8;                            // a dragged thing snaps to an edge this many screen pixels away or nearer
const PAGE_READY_LIMIT_MS = 10000;                // a template page that has not defined D2V by then is broken
const PAGE_READY_STEP_MS = 50;                     // how often the page is asked whether D2V is there yet
const STAGE_PAD_PX = 14;                           // the stage's space round the picture
const DRAG_START_PX = 6;                           // a press that moves less than this is a click
const SWIPE_PX = 60;                               // a sideways swipe on the stage this long changes the scene
const SIZE_HANDLE_PX = 30;                         // the avatar's size handle on screen
const AVATAR_GROW_RATIO = 1.5;                     // dragging the size handle out to 1.5 times the circle's radius makes it large
const AVATAR_SHRINK_RATIO = 0.75;                  // and in to three quarters of it makes it small

// Give me the avatar's circle in frame pixels: {left, top, size}, or null for none. A face is always round, so its
// width and height are one size.
export function placeAvatar(avatar, resolution) {
  if (!avatar || avatar.shape === "none") {
    return null;
  }
  const [frameWidth, frameHeight] = resolution;
  const side = Math.min(frameWidth, frameHeight);
  const size = Math.round(side * (AVATAR_SHARE[avatar.size] || AVATAR_SHARE.small));
  const margin = Math.round(side * AVATAR_MARGIN_SHARE);
  if (avatar.size === "large") {
    return {left: Math.round((frameWidth - size) / 2), top: frameHeight - size - margin * 3, size};
  }
  const isRight = (avatar.corner || "top-right").endsWith("right");
  const isBottom = (avatar.corner || "top-right").startsWith("bottom");
  return {left: isRight ? frameWidth - size - margin : margin, top: isBottom ? frameHeight - size - margin : margin, size};
}

// Give me the second to show an animation at: its end, when everything its actions do has happened.
export function findAnimationSecond(timing, animationIndex) {
  const animation = timing && timing.animations[animationIndex];
  return animation ? animation.end : 0;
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
export function LiveView({project, scene, entry, preview, isBuilding, animationIndex, onAnimationIndex, component, onComponent,
                          onDropComponent, onAvatarChange, pageProblem, onPageProblem, sceneIndex, timingList, onSeek, onStepScene,
                          onOpenAdd, playToken, isPlayingAll, onPlayAll, onSceneEnded, onStopPlay, watchVideo, onCloseVideo,
                          onEditWords, onEditText, isExample, onMoveScene, picked, onClearPick, onPlacePicked, isPlacing, onPickItem, onOpenPicked, isPhone,
                          boardAdd, pickedText}) {
  const boxRef = useRef(null);
  const frameRef = useRef(null);
  const kitRef = useRef(null);
  const playRef = useRef(null);
  const drawnFrameRef = useRef(null);     // the iframe that holds a drawn scene: {reactKey, template}; it stays while the next build loads beside it
  const playedTokenRef = useRef("");
  const touchRef = useRef(null);
  const dragRef = useRef(null);
  const isDraggedRef = useRef(false);
  const [scale, setScale] = useState(0.2);
  const [loadedKey, setLoadedKey] = useState("");
  const [lastGood, setLastGood] = useState(null);     // the newest build the tool's page drew
  const [lastBuilt, setLastBuilt] = useState(null);    // the newest build d2v made, drawn or not
  const [failedKey, setFailedKey] = useState("");
  const [isPlaying, setIsPlaying] = useState(false);
  const [dragPoint, setDragPoint] = useState(null);      // the avatar being dragged: {left, top} in frame pixels
  const [redrawCount, setRedrawCount] = useState(0);     // the tool's page is made again when the view is first shown after it was drawn hidden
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
      await kit.loadScene(addBasePath(timeline, findBasePath(document.baseURI)), shown.style);
      kitRef.current = kit;
      kit.seek(findAnimationSecond(timing, animationIndex));
      drawnFrameRef.current = {reactKey, template: timeline.template};
      setIsDrawnHidden(isHidden);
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

  // 3. Another animation chosen: the page seeks to it, and the playhead stands at its end.
  useEffect(() => {
    if (kitRef.current && loadedKey === pageKey && !isPlaying) {
      kitRef.current.seek(findAnimationSecond(timing, animationIndex));
    }
  }, [animationIndex, loadedKey]);
  useEffect(() => {
    if (!isPlaying) {
      setPlayhead(findAnimationSecond(timing, animationIndex));
    }
  }, [animationIndex, pageKey, isPlaying]);

  // 4. Play runs the scene with the animations' timing, from the start; at its end a play of all scenes goes on to the next.
  const play = () => {
    if (!kitRef.current || !timeline) {
      return;
    }
    const startedAt = performance.now();
    setIsPlaying(true);
    const step = () => {
      const second = (performance.now() - startedAt) / 1000;
      kitRef.current.seek(Math.min(second, timeline.duration));
      setPlayhead(Math.min(second, timeline.duration));
      const animationNow = timing.animations.findIndex((animation) => second <= animation.end + ANIMATION_GAP_SECONDS);
      if (animationNow >= 0 && animationNow !== animationIndex) {
        onAnimationIndex(animationNow);
      }
      if (second < timeline.duration) {
        playRef.current = requestAnimationFrame(step);
      } else {
        setIsPlaying(false);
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
      onAvatarChange({corner: findDropCorner(readFramePoint(event).frameRect, event.clientX, event.clientY), size: "small"});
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
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
    if (!pageDocument) {
      onEditText([], null, false);
      return;
    }
    const point = readFramePoint(event);
    const isPiecePage = pageDocument.querySelector("[data-piece]") !== null;
    // the thing just added goes where the first tap on an empty spot of the board lands
    const isOnPicked = pickBox && point.left >= pickBox.left && point.left <= pickBox.left + pickBox.width
      && point.top >= pickBox.top && point.top <= pickBox.top + pickBox.height;
    if (isPlacing && isPiecePage && !isOnPicked && !findPieceAt(pageDocument, point.left, point.top, scale)) {
      onPlacePicked(placeOf({left: point.left, top: point.top, width: 0, height: 0}, 0, 0, frameWidth, frameHeight));
      return;
    }
    onEditText(listTextsAt(pageDocument, point.left, point.top), isPiecePage ? findPieceAt(pageDocument, point.left, point.top, scale) : null, isPiecePage);
  };

  // 6c. The thing picked on the board is marked by a box round every piece of it the page has drawn (round all of them while none is drawn
  // yet); the box is measured again when the page draws another moment, and when the view is shown again on a phone (its
  // pieces measure nothing while the view is hidden behind another tab). Escape clears the pick.
  const [pickBox, setPickBox] = useState(null);
  const pickedElementsRef = useRef([]);         // the page's pieces of the picked thing, shifted while it is dragged
  const otherBoxesRef = useRef([]);             // the boxes of the page's other pieces, in frame pixels
  const mainBoxRef = useRef(null);              // the box of the picked thing's own word or formula, in frame pixels
  const [snapGuideList, setSnapGuideList] = useState([]);
  const pickKey = picked ? picked.key : "";
  const pickSecond = isPlaying ? -1 : findAnimationSecond(timing, animationIndex);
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
    const mainElement = pageDocument.querySelector(`[data-piece="${CSS.escape(`${picked.kind}:${picked.id}`)}"]`);
    const mainRect = mainElement ? mainElement.getBoundingClientRect() : null;
    mainBoxRef.current = mainRect && (mainRect.width > 0 || mainRect.height > 0)
      ? {left: mainRect.left, top: mainRect.top, width: mainRect.width, height: mainRect.height} : null;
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
    const left = Math.min(...boxList.map((box) => box.left));
    const top = Math.min(...boxList.map((box) => box.top));
    setPickBox({left, top, width: Math.max(...boxList.map((box) => box.right)) - left, height: Math.max(...boxList.map((box) => box.bottom)) - top,
                isDrawn: drawnList.length > 0});
  }, [pickKey, loadedKey, pageKey, pickSecond, isPlaying, scene.data, scale]);
  // 6c'. With the keyboard on the drawing, the left and right arrow keys pick the previous and the next thing the board
  // drew, in the page's order; Tab then reaches the picked thing's box, whose arrow keys move it.
  const onToolLayerKey = (event) => {
    const pageDocument = frameRef.current && frameRef.current.contentDocument;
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
    return kept;
  };
  const shiftPicked = (dx, dy) => {
    for (const element of pickedElementsRef.current) {
      element.style.translate = dx === 0 && dy === 0 ? "" : `${dx}px ${dy}px`;
    }
    if (dx === 0 && dy === 0) {
      setSnapGuideList([]);
    }
  };
  const dropPicked = (dx, dy) => {
    setSnapGuideList([]);
    const oldAt = readItemPlace(scene.data, picked);
    onPlacePicked(oldAt ? shiftPlace(oldAt, dx, dy, frameWidth, frameHeight) : placeOf(mainBoxRef.current || pickBox, dx, dy, frameWidth, frameHeight));
  };
  const isPickedMoved = Boolean(picked && isMovableKind(picked.kind)
    && (readItemMove(scene.data, picked) || readItemPlace(scene.data, picked)));
  const stepPicked = (key, isLarge) => {
    const oldAt = readItemPlace(scene.data, picked);
    const step = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[key];
    const size = isLarge ? MOVE_LARGE_STEP : MOVE_STEP;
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
    if (!start || dragRef.current || picked) {
      return;
    }
    const touch = event.changedTouches[0];
    if (Math.abs(touch.clientX - start.x) >= SWIPE_PX && Math.abs(touch.clientY - start.y) < SWIPE_PX) {
      onStepScene(touch.clientX < start.x ? 1 : -1);
    }
  };

  const avatarBox = placeAvatar(scene.avatar, project.resolution);
  const firstFinding = preview && !preview.timeline && preview.findings[0];
  const problemText = firstFinding ? ((entry && sayFormProblem(entry, scene.data, firstFinding, scene.animations)) || sayCheckerSentence(entry, firstFinding)) : "";
  // The tool's page that cannot draw an action's typed target says so in its own words ("object: 'x' in layer_stack ..."): when the form finds
  // that the action names a value the content does not hold, the live view says it by the action and its animation, as the Problems list does.
  const firstMissing = pageProblem && entry ? findMissingTargets(entry, scene)[0] : undefined;
  const pageProblemText = firstMissing ? sayMissingTarget(firstMissing).headline : pageProblem && pageProblem.detail;
  const animationCount = scene.animations.length;
  const animationWords = (scene.animations[animationIndex] || {}).words;
  const avatarClass = component === "avatar" ? "avatar chosen" : "avatar";
  const wholeTimeline = buildTimeline(project, timingList);
  const drawnFrame = drawnFrameRef.current;
  const isOldShown = Boolean(drawnFrame) && drawnFrame.reactKey !== reactKey && loadedKey !== pageKey && Boolean(timeline);
  // One list with keys, never two places in the markup: the page that holds the drawn scene keeps its place in the document while the next build
  // loads beside it, and a page moved to another place would load again and show nothing.
  const pageFrames = [];
  if (isOldShown) {
    pageFrames.push(<iframe key={drawnFrame.reactKey} title="Previous scene page" aria-hidden="true" tabIndex={-1} className="frame-old"
                            src={`media-vibe-studio/renderer_web/templates/${drawnFrame.template}.html`} width={frameWidth} height={frameHeight} />);
  }
  if (timeline) {
    pageFrames.push(<iframe key={reactKey} ref={frameRef} title="Scene page" onLoad={onFrameLoad}
                            className={loadedKey === pageKey ? "frame-page" : "frame-page loading"}
                            src={`media-vibe-studio/renderer_web/templates/${timeline.template}.html`} width={frameWidth} height={frameHeight} />);
  }
  const isDragging = dragPoint !== null;
  const shownAvatar = avatarBox && isDragging ? {...avatarBox, left: dragPoint.left, top: dragPoint.top} : avatarBox;
  const handleSize = shownAvatar ? Math.min(SIZE_HANDLE_PX / scale, shownAvatar.size * 0.35) : 0;   // on a small face the handle stays in its corner and never covers the face's middle
  const lastSceneIndex = project.scenes.length - 1;
  return (
    <section className="live-view" aria-label="Live view">
      {/* a tap on the dark stage round the board lets the pick go: a phone's full board may have no empty spot, and no Escape key */}
      <div className="frame-box stage" ref={boxRef} onDragOver={onDragOver} onDrop={onDrop} data-testid="drop-area"
           onTouchStart={onTouchStart} onTouchEnd={onTouchEnd}
           onClick={(event) => { if (picked && event.target === event.currentTarget) { onClearPick(); } }}>
        <div className={firstFinding || isPageFailed ? "frame dimmed" : "frame"} data-testid="frame" data-page-state={pageState}
             style={{width: frameWidth, height: frameHeight, transform: `translate(-50%,-50%) scale(${scale})`, "--inverse-scale": 1 / scale}}>
          {pageFrames}
          <button type="button" className={component === "tool" ? "tool-layer chosen" : "tool-layer"}
                  aria-label={`The drawing: ${scene.template.replace(/_/g, " ")}`} onClick={onToolLayerClick} onKeyDown={onToolLayerKey} />
          {pickBox && picked && (
            <PickBox box={pickBox} isDrawn={pickBox.isDrawn} scale={scale} name={picked.name} canMove={isMovableKind(picked.kind)}
                     keepOnBoard={keepOnBoard} onDrag={shiftPicked} onDrop={dropPicked} onStep={stepPicked} onTap={onToolLayerClick} />
          )}
          {snapGuideList.map((guide) => (
            <span key={`${guide.axis}${guide.at}`} className={`snap-guide snap-guide-${guide.axis}`} data-testid="snap-guide" aria-hidden="true"
                  style={guide.axis === "x" ? {left: guide.at, width: 1 / scale} : {top: guide.at, height: 1 / scale}} />
          ))}
          {isDragging && AVATAR_CORNERS.map((corner) => {
            const spot = placeAvatar({...scene.avatar, corner, size: "small"}, project.resolution);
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
        {isExample && <p className="example-note">Example: replace with your own</p>}
        <div className="frame-notes">
          {(isBuilding || (timeline && loadedKey !== pageKey && !pageProblem)) && <p className="frame-note">Building the view…</p>}
          {firstFinding && <p className="frame-note" role="alert">Cannot show this scene yet: {problemText}</p>}
          {pageProblem && <p className="frame-note" role="alert">{pageProblemText}</p>}
        </div>
        {watchVideo && (
          <div className="stage-video" data-testid="stage-video">
            <video src={watchVideo} controls autoPlay playsInline />
            <Button className="stage-video-close" size="compact-md" variant="default" onClick={onCloseVideo}>Back to editing</Button>
          </div>
        )}
      </div>
      <Text className="stage-line" size="sm" c={picked ? undefined : "dimmed"} data-testid="stage-line" aria-live="polite">
        {picked
          ? (isPlacing ? `${picked.name} added. Tap an empty spot of the board to put it there, or drag it.`
                       : sayPickedLine({...picked, isDrawn: pickBox ? pickBox.isDrawn : picked.isDrawn}))
          : (scene.template === "chalkboard" ? "Tap a word, formula, arrow or sentence on the board to change it." : "Tap the drawing to change it.")}
      </Text>
      {/* on a phone the pick stays on the board, so the finger can drag it; its card is one tap away. The row keeps its
          height while nothing is picked, so a pick never moves the board under the finger. */}
      {isPhone && (
        <div className="stage-pick-buttons">
          {picked && <Button size="compact-md" variant="default" onClick={onOpenPicked}>Open its card</Button>}
          {isPickedMoved && <Button size="compact-md" variant="default" onClick={() => onPlacePicked(undefined)}>Put it back</Button>}
        </div>
      )}
      {/* on a phone the picked word, formula or sentence is written here, so the board stays in sight while the person types */}
      {isPhone && pickedText && (
        <TextInput key={pickedText.key} className="stage-text-box" aria-label="Write the picked thing" name="picked-thing-words"
                   placeholder="Write it here" value={pickedText.value} autoFocus={pickedText.isNew}
                   onChange={(event) => pickedText.onChange(event.currentTarget.value)} />
      )}
      {/* a chalkboard's things are added here, under the board, and the new one is picked on it */}
      {boardAdd && (
        <div className="board-add-row" role="group" aria-label="Add to the board">
          {boardAdd.choiceList.map((choice) => (
            <Button key={choice.key} size="compact-sm" variant="default" leftSection={<Icon name="plus" />}
                    aria-label={`Add ${choice.label.toLowerCase()}`} disabled={choice.isBlocked} title={choice.hint}
                    onClick={() => boardAdd.onAdd(choice.key)}>{choice.label}</Button>
          ))}
          {[...new Set(boardAdd.choiceList.filter((choice) => choice.isBlocked).map((choice) => choice.hint))].map((hint) => (
            <Text key={hint} size="xs" c="dimmed" className="board-add-hint">{hint}</Text>
          ))}
        </div>
      )}
      <div className="scene-nav" role="group" aria-label="Scenes">
        <ActionIcon className="scene-nav-step" variant="default" size="lg" aria-label="Previous scene" disabled={sceneIndex === 0}
                    onClick={() => onStepScene(-1)}><Icon name="left" /></ActionIcon>
        <Text className="scene-nav-count" size="sm">Scene {sceneIndex + 1} of {lastSceneIndex + 1}</Text>
        <ActionIcon className="scene-nav-step" variant="default" size="lg" aria-label="Next scene" disabled={sceneIndex === lastSceneIndex}
                    onClick={() => onStepScene(1)}><Icon name="right" /></ActionIcon>
        <ActionIcon className="scene-nav-add" variant="default" size="lg" aria-label="Add a part or a scene"
                    onClick={onOpenAdd}><Icon name="plus" /></ActionIcon>
      </div>
      <UnstyledButton className={component === "words" ? "words-strip chosen" : "words-strip"}
                      aria-label="The words of this animation" onClick={() => onEditWords(animationIndex)}>
        {animationWords || <Text span c="dimmed">No words yet: tap to write what the voice says</Text>}
      </UnstyledButton>
      <div className="animation-bar">
        <Button size="compact-md" variant="default" leftSection={<Icon name={isPlaying ? "stop" : "play"} />} onClick={isPlaying ? stop : play}
                disabled={!timeline}>
          {isPlaying ? "Stop" : "Play"}
        </Button>
        <Button size="compact-md" variant={isPlayingAll ? "filled" : "default"} leftSection={<Icon name={isPlayingAll ? "stop" : "playAll"} />}
                onClick={isPlayingAll ? stop : onPlayAll} disabled={!timeline}>
          {isPlayingAll ? "Stop all" : "Play all"}
        </Button>
        <PlayTime timeline={wholeTimeline} sceneIndex={sceneIndex} />
        <Text className="animation-count" size="sm">Animation {animationIndex + 1} of {animationCount}</Text>
      </div>
      <Timeline project={project} timeline={wholeTimeline} selectedIndex={sceneIndex} animationIndex={animationIndex} isPlaying={isPlaying}
                onSeek={(sceneNumber, animationNumber) => { if (isPlaying) { stop(); } onSeek(sceneNumber, animationNumber); }}
                onMoveScene={onMoveScene} />
    </section>
  );
}
