// The box round the thing picked on the chalkboard. A thing that can move (a word, formula, diagram or sentence) is
// dragged by its box with a mouse or a finger, and stepped with the arrow keys while the box has the keyboard; the box
// follows the pointer, and the page's pieces of the thing are shifted with it, so the person sees where it lands before
// the board is drawn again.
import {useRef, useState} from "react";
import {Icon} from "./icons.jsx";
import {placeArrowHandle} from "./board_move.js";

const DRAG_START_PX = 6;      // a press that moves less than this, in screen pixels, is a tap and moves nothing
const HANDLE_SCREEN_PX = 40;  // the arrow handle on the screen: a finger's target

// The round handle beside a picked word, formula or diagram: dragged to another one on the board, it draws an arrow from
// the picked thing to that one. `box` is the picked thing's box in frame pixels on a frame `frameWidth` wide, shown at
// `scale`; `onAim(event)` is called while it is dragged (null when the drag is cancelled), and `onLetGo(event)` when it is
// let go. It stands beside the box where it covers none of the other things' boxes (`otherBoxList`, `placeArrowHandle`).
export function ArrowHandle({box, scale, frameWidth, frameHeight, otherBoxList, name, onAim, onLetGo}) {
  const dragRef = useRef(false);
  const size = HANDLE_SCREEN_PX / scale;
  const {left, top} = placeArrowHandle(box, size, frameWidth, frameHeight, otherBoxList);
  const onPointerDown = (event) => {
    event.stopPropagation();
    event.currentTarget.setPointerCapture(event.pointerId);
    dragRef.current = true;
    onAim(event);
  };
  const onPointerMove = (event) => {
    if (dragRef.current) {
      onAim(event);
    }
  };
  const onPointerUp = (event) => {
    if (dragRef.current) {
      dragRef.current = false;
      onLetGo(event);
    }
  };
  return (
    <span className="arrow-handle" data-testid="arrow-handle" role="button" aria-label={`Draw an arrow from ${name}: drag it to another thing`}
          title="Drag to another word, formula or diagram to draw an arrow" style={{left, top, width: size, height: size}}
          onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp}
          onPointerCancel={() => { dragRef.current = false; onAim(null); }}
          onTouchStart={(event) => event.stopPropagation()} onTouchEnd={(event) => event.stopPropagation()}>
      <Icon name="arrow" size={Math.round(size * 0.6)} />
    </span>
  );
}

// `box` is the picked thing's box in the frame's own pixels, `scale` the screen pixels per frame pixel; `onDrag(dx, dy)`
// is called while it moves and `onDrop(dx, dy)` when it is let go, both in frame pixels; `onStep(key, isLarge)` for an
// arrow key; `onTap(event)` for a press that did not move, which picks what lies under it as a tap on the board does
// (the box covers the picked thing, so a tap on it would otherwise never reach the board).
// `keepOnBoard(dx, dy)` gives back the shift cut so the thing stays on the board.
export function PickBox({box, isDrawn, isCovering = false, scale, name, canMove, keepOnBoard, onDrag, onDrop, onStep, onTap, onRemove}) {
  const dragRef = useRef(null);
  const [offset, setOffset] = useState(null);
  const readOffset = (drag, event) => {
    const [dx, dy] = keepOnBoard((event.clientX - drag.x) / scale, (event.clientY - drag.y) / scale);
    return {dx, dy};
  };
  const onPointerDown = (event) => {
    event.stopPropagation();
    event.currentTarget.setPointerCapture(event.pointerId);
    dragRef.current = {x: event.clientX, y: event.clientY, isMoving: false};
  };
  const onPointerMove = (event) => {
    const drag = dragRef.current;
    if (!drag) {
      return;
    }
    if (!drag.isMoving && Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < DRAG_START_PX) {
      return;
    }
    drag.isMoving = true;
    const next = readOffset(drag, event);
    setOffset(next);
    onDrag(next.dx, next.dy);
  };
  const onPointerUp = (event) => {
    const drag = dragRef.current;
    dragRef.current = null;
    if (drag && drag.isMoving) {
      const last = readOffset(drag, event);
      onDrop(last.dx, last.dy);
    } else if (drag) {
      onTap(event);
    }
    setOffset(null);
  };
  const onPointerCancel = () => {
    dragRef.current = null;
    setOffset(null);
    onDrag(0, 0);
  };
  const onKeyDown = (event) => {
    if (event.key.startsWith("Arrow")) {
      event.preventDefault();
      onStep(event.key, event.shiftKey);
    } else if ((event.key === "Delete" || event.key === "Backspace") && onRemove) {
      event.preventDefault();
      onRemove();
    }
  };
  const className = ["pick-box", isDrawn ? "" : "not-drawn", canMove ? "movable" : "", offset ? "dragging" : "",
                     offset && isCovering ? "covering" : ""].filter(Boolean).join(" ");
  const style = {left: box.left + (offset ? offset.dx : 0), top: box.top + (offset ? offset.dy : 0), width: box.width, height: box.height,
                 borderWidth: 2 / scale};
  if (!canMove) {
    return <span className={className} data-testid="pick-box" aria-hidden="true" style={style} />;
  }
  return (
    <span className={className} data-testid="pick-box" role="button" tabIndex={0} style={style}
          aria-label={`Move ${name}: drag it, or use the arrow keys`} title="Drag to move it"
          onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp} onPointerCancel={onPointerCancel}
          onKeyDown={onKeyDown} onTouchStart={(event) => event.stopPropagation()} onTouchEnd={(event) => event.stopPropagation()} />
  );
}
