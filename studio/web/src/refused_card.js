// A card or a button that cannot be chosen (a tool made for the other frame) still answers a click: the line that says why stands out.
// A disabled button takes no click at all, which reads as a page that hangs.

// Give me the props of such a button: with `reason` "" it is chosen by `onChoose`; else a click puts the cursor on it, and `app.css` marks the
// reason beside it for as long as the cursor is there.
export function makeCardProps(reason, onChoose) {
  return reason === "" ? {onClick: onChoose}
    : {"aria-disabled": true, "aria-description": reason, onClick: (event) => event.currentTarget.focus()};      // Safari leaves a clicked button without the cursor
}
