// The timeline under the stage: every scene of the project as a block as long as its time, its beats inside it (each as
// long as its seconds, with its first words), and a playhead that moves with the play. A click on a beat, or an arrow key
// on one, jumps there. It scrolls sideways inside its own box when the project is longer than the screen.
import {useEffect, useRef, useState} from "react";
import {usePlayhead} from "./playhead.js";
import {isTypingIn} from "./project_model.js";
import {SCENE_DRAG_TYPE, stepBeat} from "./timeline_model.js";

const PIXELS_PER_SECOND = 18;     // the track is at least this wide for each second, so a short beat is still a target a finger hits

// `timeline` is buildTimeline's answer for the project.
export function Timeline({project, timeline, selectedIndex, beatIndex, isPlaying, onSeek, onMoveScene = () => {}}) {
  const second = usePlayhead();
  const scrollRef = useRef(null);
  const chosenScene = timeline.sceneList[selectedIndex];
  const playheadFraction = chosenScene && timeline.total ? (chosenScene.start + Math.min(second, chosenScene.seconds)) / timeline.total : 0;

  useEffect(() => {      // while it plays, the box scrolls to keep the playhead in sight
    const box = scrollRef.current;
    if (!isPlaying || !box) {
      return;
    }
    const playheadLeft = playheadFraction * box.scrollWidth;
    if (playheadLeft < box.scrollLeft || playheadLeft > box.scrollLeft + box.clientWidth - 24) {
      box.scrollLeft = Math.max(0, playheadLeft - box.clientWidth / 3);
    }
  }, [playheadFraction, isPlaying]);

  const onKeyDown = (event) => {
    const direction = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!direction || isTypingIn(event.target)) {
      return;
    }
    const next = stepBeat(timeline, selectedIndex, beatIndex, direction);
    if (next) {
      event.preventDefault();
      onSeek(next.sceneIndex, next.beatIndex);
      requestAnimationFrame(() => scrollRef.current?.querySelector(`[data-scene="${next.sceneIndex}"][data-beat="${next.beatIndex}"]`)?.focus());
    }
  };

  // A scene is dragged by its title to another place: `dragFrom` is where it was picked up, `dropAt` the line it would land on
  // ({index, isAfter}: after or before that scene).
  const [dragFrom, setDragFrom] = useState(-1);
  const [dropAt, setDropAt] = useState(null);
  const endDrag = () => {
    setDragFrom(-1);
    setDropAt(null);
  };
  const dropScene = () => {
    if (dragFrom >= 0 && dropAt) {
      const slot = dropAt.index + (dropAt.isAfter ? 1 : 0);   // the gap it lands in, counted before it leaves its old place
      onMoveScene(dragFrom, slot > dragFrom ? slot - 1 : slot);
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
  const dropClass = (index) => (dropAt && dropAt.index === index && dragFrom >= 0 && dragFrom !== index ? (dropAt.isAfter ? " drop-after" : " drop-before") : "");

  return (
    <div className="timeline" role="group" aria-label="Timeline">
      <div className="timeline-scroll" ref={scrollRef}>
        <div className="timeline-track" style={{minWidth: `${Math.ceil(timeline.total * PIXELS_PER_SECOND)}px`}} onKeyDown={onKeyDown}>
          {timeline.sceneList.map((placed) => {
            const scene = project.scenes[placed.index];
            return (
              <div key={scene.id} className={`${placed.index === selectedIndex ? "timeline-scene selected" : "timeline-scene"}${placed.index === dragFrom ? " dragging" : ""}${dropClass(placed.index)}`}
                   role="group" aria-label={`Scene ${placed.index + 1}: ${scene.title}`} style={{flex: `${placed.seconds} 1 0px`}}
                   data-seconds={placed.seconds.toFixed(2)}
                   onDragOver={(event) => overScene(event, placed.index)} onDrop={(event) => { if (dragFrom >= 0) { event.preventDefault(); dropScene(); } }}>
                <span className="timeline-scene-title" draggable="true" title="Drag to move the scene"
                      onDragStart={(event) => { event.dataTransfer.effectAllowed = "move"; event.dataTransfer.setData(SCENE_DRAG_TYPE, String(placed.index)); setDragFrom(placed.index); }}
                      onDragEnd={endDrag}>{placed.index + 1} {scene.title}</span>
                <div className="timeline-beats">
                  {placed.beatList.map((beat) => {
                    const isChosen = placed.index === selectedIndex && beat.index === beatIndex;
                    const words = (scene.beats[beat.index] || {}).words || "";
                    return (
                      <button key={beat.index} type="button" className={isChosen ? "timeline-beat chosen" : "timeline-beat"}
                              style={{flex: `${beat.seconds} 1 0px`}} data-scene={placed.index} data-beat={beat.index}
                              data-seconds={beat.seconds.toFixed(2)} aria-current={isChosen ? "true" : "false"}
                              aria-label={`Scene ${placed.index + 1}, beat ${beat.index + 1}${words ? `: ${words}` : ""}`}
                              title={`Beat ${beat.index + 1}, ${beat.seconds.toFixed(1)} s`}
                              onClick={() => onSeek(placed.index, beat.index)}>
                        <span>{words || `Beat ${beat.index + 1}`}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            );
          })}
          <span className="timeline-playhead" data-testid="playhead" style={{left: `${(playheadFraction * 100).toFixed(3)}%`}} aria-hidden="true" />
        </div>
      </div>
    </div>
  );
}
