// The timeline under the stage, as two strips one above the other. The play strip on top is a time ruler with the play line: a
// press or a drag on it moves only the line (and the animation it stands on), never the scenes and never any text. The scene strip
// below holds one card per scene, as long as the scene's time, with its title and a grip on top of the card to drag the whole scene to
// another place, and the scene's animations drawn inside the card as smaller blocks (each as long as its seconds, with its first words, and
// moving with the card); a click on an animation, or an arrow key on one, jumps there.
// The play line has a grab head on the ruler and hangs from it through the scene strip; dragging a scene never moves it.
// The play line stands over both strips. The two strips scroll sideways together inside their box when the project is longer than the screen.
import {useEffect, useLayoutEffect, useRef, useState} from "react";
import {Icon} from "./icons.jsx";
import {usePlayhead} from "./playhead.js";
import {isTypingIn} from "./project_model.js";
import {findDropLineFraction, findDropTarget, findPlaceAtSecond, listRulerMarks, SCENE_DRAG_TYPE, sayPlayTime, stepAnimation} from "./timeline_model.js";

const PIXELS_PER_SECOND = 18;     // the track is at least this wide for each second, so a short animation is still a target a finger hits
const DRAGGING_CLASS = "is-dragging-timeline";   // on the page while a scene or the play line is dragged: no text is selected (app.css)

// The sideways place of the strips, kept outside the component: choosing another scene builds the live view again, and
// the strips must stay where they were, not jump back to the start.
const rememberedScroll = {folder: null, left: 0};

// `timeline` is buildTimeline's answer for the project.
export function Timeline({project, timeline, selectedIndex, animationIndex, isPlaying, onSeek, onMoveScene = () => {}}) {
  const second = usePlayhead();
  const scrollRef = useRef(null);
  const trackRef = useRef(null);
  const rulerRef = useRef(null);
  const chosenScene = timeline.sceneList[selectedIndex];
  const chosenSecond = chosenScene ? chosenScene.start + Math.min(second, chosenScene.seconds) : 0;
  const chosenFraction = timeline.total ? chosenSecond / timeline.total : 0;

  // 1. The play line: while the play line is dragged it follows the pointer (`lineFraction`), otherwise it stands on the chosen place.
  const [lineFraction, setLineFraction] = useState(null);
  const lastPlaceRef = useRef("");
  const playheadFraction = lineFraction === null ? chosenFraction : lineFraction;

  useLayoutEffect(() => {      // back to where the strips were before this scene's live view was built
    if (scrollRef.current && rememberedScroll.folder === project.folder) {
      scrollRef.current.scrollLeft = rememberedScroll.left;
    }
  }, [project.folder]);

  useEffect(() => {      // while it plays, the box scrolls to keep the play line in sight
    const box = scrollRef.current;
    if (!isPlaying || !box) {
      return;
    }
    const playheadLeft = playheadFraction * box.scrollWidth;
    if (playheadLeft < box.scrollLeft || playheadLeft > box.scrollLeft + box.clientWidth - 24) {
      box.scrollLeft = Math.max(0, playheadLeft - box.clientWidth / 3);
    }
  }, [playheadFraction, isPlaying]);

  // The line goes to the pointer. The live view is asked to show the animation under the line when the line passes into another animation of the scene
  // it shows; an animation of another scene is asked for when the pointer is let go, because the live view of another scene is a new page and
  // would end the drag.
  const moveLineTo = (event, isLetGo) => {
    if (!timeline.total) {
      return;
    }
    const box = trackRef.current.getBoundingClientRect();
    const fraction = Math.min(1, Math.max(0, (event.clientX - box.left) / box.width));
    if (!isLetGo) {
      setLineFraction(fraction);
    }
    const place = findPlaceAtSecond(timeline, fraction * timeline.total);
    const placeKey = `${place.sceneIndex}:${place.animationIndex}`;
    if (placeKey !== lastPlaceRef.current && (isLetGo || place.sceneIndex === selectedIndex)) {
      lastPlaceRef.current = placeKey;
      onSeek(place.sceneIndex, place.animationIndex);
    }
  };
  const pressRuler = (event) => {
    if (event.button !== 0) {
      return;
    }
    event.preventDefault();      // no text is selected and the browser starts no drag of its own
    event.currentTarget.setPointerCapture(event.pointerId);
    rulerRef.current.focus();
    lastPlaceRef.current = "";
    moveLineTo(event);
  };
  const dragRuler = (event) => {
    if (lineFraction !== null) {
      moveLineTo(event);
    }
  };
  const releaseRuler = (event) => {
    if (lineFraction !== null) {
      moveLineTo(event, true);
    }
    setLineFraction(null);
  };
  const lineDragProps = {onPointerDown: pressRuler, onPointerMove: dragRuler, onPointerUp: releaseRuler, onPointerCancel: () => setLineFraction(null)};   // the ruler and the grab head on the line move the same line

  // 2. A scene is dragged by its grip to another place: `dragFrom` is where it was picked up, `dropAt` the scene edge it would land on
  // ({index, isAfter}: after or before that scene).
  const [dragFrom, setDragFrom] = useState(-1);
  const [dropAt, setDropAt] = useState(null);
  const endDrag = () => {
    setDragFrom(-1);
    setDropAt(null);
  };
  const dropScene = () => {
    if (dragFrom >= 0 && dropAt) {
      onMoveScene(dragFrom, findDropTarget(dragFrom, dropAt));
    }
    endDrag();
  };
  const overScene = (event, index) => {
    if (dragFrom < 0) {
      return;
    }
    event.preventDefault();
    const box = event.currentTarget.getBoundingClientRect();
    const isAfter = event.clientX > box.left + box.width / 2;
    if (!dropAt || dropAt.index !== index || dropAt.isAfter !== isAfter) {
      setDropAt({index, isAfter});
    }
  };
  const startSceneDrag = (event, index) => {      // what the pointer carries along is the whole scene card with its animations, never the words of its title
    const card = event.currentTarget.closest(".timeline-scene-card");
    const cardBox = card.getBoundingClientRect();
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData(SCENE_DRAG_TYPE, String(index));
    event.dataTransfer.setDragImage(card, event.clientX - cardBox.left, event.clientY - cardBox.top);
    setDragFrom(index);
  };
  const isLandingElsewhere = dragFrom >= 0 && dropAt !== null && findDropTarget(dragFrom, dropAt) !== dragFrom;

  useEffect(() => {      // while either drag goes on, no text of the page is selected
    const isDragging = dragFrom >= 0 || lineFraction !== null;
    document.documentElement.classList.toggle(DRAGGING_CLASS, isDragging);
    return () => document.documentElement.classList.remove(DRAGGING_CLASS);
  }, [dragFrom, lineFraction]);

  const onKeyDown = (event) => {
    const direction = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!direction || isTypingIn(event.target)) {
      return;
    }
    const next = stepAnimation(timeline, selectedIndex, animationIndex, direction);
    if (next) {
      event.preventDefault();
      onSeek(next.sceneIndex, next.animationIndex);
      if (event.target.closest("[data-animation]")) {      // the focus follows only when it was on an animation; on the play strip it stays there
        requestAnimationFrame(() => scrollRef.current?.querySelector(`[data-scene="${next.sceneIndex}"][data-animation="${next.animationIndex}"]`)?.focus());
      }
    }
  };

  return (
    <div className="timeline" role="group" aria-label="Timeline">
      <div className="timeline-scroll" ref={scrollRef}
           onScroll={(event) => { rememberedScroll.folder = project.folder; rememberedScroll.left = event.currentTarget.scrollLeft; }}>
        <div className="timeline-track" ref={trackRef} style={{minWidth: `${Math.ceil(timeline.total * PIXELS_PER_SECOND)}px`}} onKeyDown={onKeyDown}>
          <div className="timeline-ruler" ref={rulerRef} role="slider" tabIndex={0} aria-label="Play position" aria-orientation="horizontal"
               aria-valuemin={0} aria-valuemax={Math.round(timeline.total)} aria-valuenow={Math.round(chosenSecond)}
               aria-valuetext={sayPlayTime(chosenSecond, timeline.total)} title="Drag to move through the video" {...lineDragProps}>
            {listRulerMarks(timeline.total, PIXELS_PER_SECOND).map((mark) => (
              <span key={mark.second} className="timeline-mark" style={{left: `${((mark.second / timeline.total) * 100).toFixed(3)}%`}}>{mark.label}</span>
            ))}
          </div>
          <div className="timeline-scenes">
            {timeline.sceneList.map((placed) => {
              const scene = project.scenes[placed.index];
              return (
                <div key={scene.id} className={`${placed.index === selectedIndex ? "timeline-scene selected" : "timeline-scene"}${placed.index === dragFrom ? " dragging" : ""}`}
                     role="group" aria-label={`Scene ${placed.index + 1}: ${scene.title}`} style={{flex: `${placed.seconds} 1 0px`}}
                     data-seconds={placed.seconds.toFixed(2)}
                     onDragOver={(event) => overScene(event, placed.index)} onDrop={(event) => { if (dragFrom >= 0) { event.preventDefault(); dropScene(); } }}>
                  <div className="timeline-scene-card">
                    <div className="timeline-scene-head">
                      <span className="timeline-scene-handle" draggable="true" aria-hidden="true" title="Drag to move the scene"
                            onDragStart={(event) => startSceneDrag(event, placed.index)} onDragEnd={endDrag}><Icon name="grip" size={14} /></span>
                      <span className="timeline-scene-title">{placed.index + 1} {scene.title}</span>
                    </div>
                    <div className="timeline-animations">
                      {placed.animationList.map((animation) => {
                        const isChosen = placed.index === selectedIndex && animation.index === animationIndex;
                        const words = (scene.animations[animation.index] || {}).words || "";
                        return (
                          <button key={animation.index} type="button" className={isChosen ? "timeline-animation chosen" : "timeline-animation"}
                                  style={{flex: `${animation.seconds} 1 0px`}} data-scene={placed.index} data-animation={animation.index}
                                  data-seconds={animation.seconds.toFixed(2)} aria-current={isChosen ? "true" : "false"}
                                  aria-label={`Scene ${placed.index + 1}, animation ${animation.index + 1}${words ? `: ${words}` : ""}`}
                                  title={`Animation ${animation.index + 1}${words ? `: ${words}` : ""}, ${animation.seconds.toFixed(1)} s`}
                                  onClick={() => onSeek(placed.index, animation.index)}>
                            <Icon name="animation" size={14} />
                            <span>{words || animation.index + 1}</span>{/* a block with no words yet says which animation it is */}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                </div>
              );
            })}
            {isLandingElsewhere && <span className="timeline-drop-line" data-testid="drop-line" aria-hidden="true"
                                         style={{left: `${(findDropLineFraction(timeline, dropAt) * 100).toFixed(3)}%`}} />}
          </div>
          <span className="timeline-playhead" data-testid="playhead" style={{left: `${(playheadFraction * 100).toFixed(3)}%`}} aria-hidden="true">
            <span className="timeline-playhead-handle" data-testid="playhead-handle" title="Drag to move through the video" {...lineDragProps} />
          </span>
        </div>
      </div>
    </div>
  );
}
