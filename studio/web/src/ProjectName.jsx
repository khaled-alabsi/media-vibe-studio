// The project's name in the top bar: it reads as plain title text, and a click (or Tab) puts the cursor in it to rename the project in place.
// Enter or leaving the box saves the new name; Escape puts the old name back; F2 selects the whole name. A small pencil shows while the
// pointer is over the name or the cursor is in it. It is Mantine's own TextInput (the unstyled look, the pencil in its right section).
import {useRef, useState} from "react";
import {TextInput, ThemeIcon} from "@mantine/core";
import {Icon} from "./icons.jsx";

// `name` is the saved name; `onRename(newName)` is called once when a changed name is saved.
export function ProjectName({name, onRename}) {
  const inputRef = useRef(null);
  const typedRef = useRef(null);                  // the text typed since the box got the cursor; null when nothing is being typed
  const [typed, setTyped] = useState(null);
  const [isOver, setIsOver] = useState(false);
  const [hasCursor, setHasCursor] = useState(false);

  const type = (text) => { typedRef.current = text; setTyped(text); };
  const save = () => {
    const text = typedRef.current;
    type(null);
    setHasCursor(false);
    if (text !== null && text.trim() !== "" && text !== name) { onRename(text); }
  };
  const handleKey = (event) => {
    if (event.key === "Enter") { event.currentTarget.blur(); }
    if (event.key === "Escape") { type(null); event.currentTarget.blur(); }
    if (event.key === "F2") { event.preventDefault(); event.currentTarget.select(); }
  };

  const pencil = (
    <ThemeIcon variant="transparent" size="sm" color="gray" aria-hidden="true" style={{visibility: isOver || hasCursor ? "visible" : "hidden"}}>
      <Icon name="pencil" size={14} />
    </ThemeIcon>
  );
  return (
    <TextInput className="project-name" id="editor-project-name" name="project-name" aria-label="Project name" title="Rename the project"
               variant="unstyled" ref={inputRef} value={typed === null ? name : typed} rightSection={pencil}
               wrapperProps={{onMouseEnter: () => setIsOver(true), onMouseLeave: () => setIsOver(false)}}
               onFocus={() => setHasCursor(true)} onChange={(event) => type(event.currentTarget.value)} onBlur={save} onKeyDown={handleKey} />
  );
}
