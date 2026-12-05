// The handle on the border between a side panel and the stage: drag it to make the panel wider or narrower, press the arrow
// keys to move it by 16 px, and press Enter or double-click to fold the panel away or bring it back. A folded panel leaves
// the handle at the window's edge. It is a separator in the page's own terms, so a screen reader announces it as one.

const STEP_PX = 16;             // an arrow key moves the border this far
const MIN_PANEL_PX = 180;       // a panel is never dragged narrower than this (fold it instead)
const MAX_PANEL_PX = 640;       // nor wider than this
const MIN_STAGE_PX = 300;       // and never so wide that the stage is narrower than this

// side is "scenes" (the left panel) or "details" (the right one); `panelsRef` is the grid that holds them.
export function PanelHandle({side, label, panelsRef, isHidden, onResize, onFold, onResizing}) {
  const isLeft = side === "scenes";
  const readWidth = () => {
    const panel = panelsRef.current.querySelector(isLeft ? ".panel-scenes" : ".panel-details");
    return panel.getBoundingClientRect().width;
  };
  const clamp = (width) => {
    const gridWidth = panelsRef.current.getBoundingClientRect().width;
    const otherWidth = panelsRef.current.querySelector(isLeft ? ".panel-details" : ".panel-scenes").getBoundingClientRect().width;
    return Math.max(MIN_PANEL_PX, Math.min(MAX_PANEL_PX, gridWidth - otherWidth - MIN_STAGE_PX, width));
  };
  const onPointerDown = (event) => {
    event.currentTarget.setPointerCapture(event.pointerId);
    onResizing(true);
  };
  const onPointerMove = (event) => {
    if (!event.currentTarget.hasPointerCapture(event.pointerId)) {
      return;
    }
    const gridRect = panelsRef.current.getBoundingClientRect();
    onResize(clamp(isLeft ? event.clientX - gridRect.left : gridRect.right - event.clientX));
  };
  const onPointerUp = (event) => {
    event.currentTarget.releasePointerCapture(event.pointerId);
    onResizing(false);
  };
  const onPointerEnd = () => onResizing(false);   // the browser took the drag over (a scroll, a menu): the panels are not resizing any more
  const onKeyDown = (event) => {
    const grow = (isLeft ? 1 : -1) * (event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0);
    if (grow) {
      event.preventDefault();
      onResize(clamp(readWidth() + grow * STEP_PX));
    } else if (event.key === "Enter") {
      event.preventDefault();
      onFold();
    }
  };
  const width = Math.round(isHidden ? 0 : panelsRef.current ? readWidth() : 0);
  return (
    <div className={`resize-handle resize-${side}`} role="separator" aria-orientation="vertical" tabIndex={0} aria-label={label}
         aria-valuenow={width} aria-valuemin={0} aria-valuemax={MAX_PANEL_PX} data-testid={`handle-${side}`}
         title="Drag to resize. Enter folds the panel."
         onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={onPointerUp} onPointerCancel={onPointerEnd} onLostPointerCapture={onPointerEnd} onKeyDown={onKeyDown} onDoubleClick={onFold} />
  );
}
