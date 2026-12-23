// The studio's icons: one set of line drawings (24 by 24, a 1.8 stroke, round ends) that every toolbar button takes its
// icon from, so the buttons of the top bar, the scene list and the live view look like one family. They are drawn here
// as inline SVG; the page loads no icon font or icon package.
const ICON_PATHS = {
  undo: "M9 14L4 9l5-5 M4 9h10a6 6 0 0 1 0 12h-3",
  scenes: "M4 5h6v6H4z M14 5h6v6h-6z M4 14h6v6H4z M14 14h6v6h-6z",
  details: "M4 7h10 M18 7h2 M4 17h2 M10 17h10 M14 5v4 M6 15v4",
  stage: "M4 9V5h4 M20 9V5h-4 M4 15v4h4 M20 15v4h-4",
  share: "M12 4v11 M8 8l4-4 4 4 M5 13v6h14v-6",
  video: "M3 5h18v11H3z M9 20h6 M12 16v4 M10 8.5l5 2.5-5 2.5z",
  plus: "M12 5v14 M5 12h14",
  minus: "M5 12h14",
  copy: "M8 8h11v11H8z M5 16V5h11",
  left: "M15 5l-7 7 7 7",
  right: "M9 5l7 7-7 7",
  up: "M12 19V5 M6 11l6-6 6 6",
  down: "M12 5v14 M6 13l6 6 6-6",
  choose: "M6 9l6 6 6-6",
  trash: "M5 7h14 M10 4h4 M7 7l1 13h8l1-13 M10 11v6 M14 11v6",
  arrow: "M4 12h15 M13 6l6 6-6 6",
  line: "M5 19L19 5",
  pen: "M4 20l4-1 11-11-3-3L5 16z M14 7l3 3",
  play: "M7 5l12 7-12 7z",
  playAll: "M4 5l8 7-8 7z M13 5l8 7-8 7z",
  stop: "M6 6h12v12H6z",
  draft: "M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z",
  info: "M12 11v6 M12 7.5v.01 M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0",
  tools: "M4 6h16 M4 12h16 M4 18h16",
  check: "M5 12.5l4.5 4.5L19 7.5",
  grip: "M9 6v2 M15 6v2 M9 11v2 M15 11v2 M9 16v2 M15 16v2",
  pencil: "M4 20h4L19 9l-4-4L4 16z M13 7l4 4",
  animation: "M3 12h3 M8 7l9 5-9 5z M20 8v8",   // a play triangle with motion lines: something that moves
};

// Give me one icon by its name; it is hidden from screen readers, because the button beside it carries the words.
export function Icon({name, size = 16}) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden="true" focusable="false" fill="none" stroke="currentColor"
         strokeWidth="1.8" strokeLinejoin="round" strokeLinecap="round">
      <path d={ICON_PATHS[name]} />
    </svg>
  );
}
