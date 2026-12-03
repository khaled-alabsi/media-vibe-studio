// The scene list on the left: one card per scene, with a small picture of the scene (drawn by its tool's page), its title,
// its tool and its length, and the buttons that copy, move and remove scenes (a new scene is added from the component bar). On a phone the cards are a grid of pictures.
import {useRef, useState} from "react";
import {ActionIcon, Button, Text, UnstyledButton} from "@mantine/core";
import {isExampleContent} from "./experience_model.js";
import {Icon} from "./icons.jsx";
import {findCardToFocus} from "./keyboard_shortcuts.js";
import {Thumb} from "./Thumb.jsx";
import {SCENE_DRAG_TYPE} from "./timeline_model.js";
import {estimateProjectSeconds, estimateSceneSeconds, formatSeconds, sayToolName} from "./project_model.js";

const SHORT_LIMIT_SECONDS = 180;   // a YouTube Short may run at most 3 minutes

const NEW_SCENE_MS = 400;     // a scene is "new" for this long: its card fades in (app.css) once

export function SceneList({project, selectedIndex, entryList = [], onSelect, onDuplicate, onSaveReady = () => {}, onDelete, onMove, onMoveTo = () => {}}) {
  const lastIndex = project.scenes.length - 1;
  const firstSeenRef = useRef(null);   // when the list first showed each scene (0 for the scenes it opened with): a scene that appears later fades in
  if (firstSeenRef.current === null) {
    firstSeenRef.current = new Map(project.scenes.map((scene) => [scene.id, 0]));
  }
  for (const scene of project.scenes) {
    if (!firstSeenRef.current.has(scene.id)) {
      firstSeenRef.current.set(scene.id, Date.now());
    }
  }
  const isNew = (scene) => Date.now() - firstSeenRef.current.get(scene.id) < NEW_SCENE_MS;
  const isExample = (scene) => {      // the scene still holds its tool's example: it says so until a field changes
    const entry = entryList.find((one) => one.name === scene.template);
    return Boolean(entry) && isExampleContent(scene, entry, project.resolution);
  };
  // Dragging a card: `dragFrom` is the place it was picked up at, `dropAt` the line it would land on ({index, isAfter}: before or after that card).
  const [dragFrom, setDragFrom] = useState(-1);
  const [dropAt, setDropAt] = useState(null);
  const endDrag = () => {
    setDragFrom(-1);
    setDropAt(null);
  };
  const dropCard = () => {
    if (dragFrom >= 0 && dropAt) {
      const slot = dropAt.index + (dropAt.isAfter ? 1 : 0);   // the gap the card lands in, counted before it leaves its old place
      onMoveTo(dragFrom, slot > dragFrom ? slot - 1 : slot);
    }
    endDrag();
  };
  const overCard = (event, index) => {
    if (dragFrom < 0) {
      return;
    }
    event.preventDefault();
    const box = event.currentTarget.getBoundingClientRect();
    const isAfter = event.clientY > box.top + box.height / 2;
    if (!dropAt || dropAt.index !== index || dropAt.isAfter !== isAfter) {
      setDropAt({index, isAfter});
    }
  };
  // Alt with an arrow key moves the card the key is on one place up or down, and the card keeps the keyboard's focus.
  // Without Alt the arrow keys, Home and End move the focus between the cards, as in a list (the Delete key is the page's).
  const keyOnCard = (event, index) => {
    if (!event.altKey && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
      const next = findCardToFocus(event.key, index, project.scenes.length);
      if (next >= 0) {
        event.preventDefault();
        event.currentTarget.closest("ol").querySelectorAll(".scene-card")[next].focus();
      }
      return;
    }
    if (!event.altKey || (event.key !== "ArrowUp" && event.key !== "ArrowDown")) {
      return;
    }
    event.preventDefault();
    const to = index + (event.key === "ArrowUp" ? -1 : 1);
    if (to >= 0 && to <= lastIndex) {
      onMoveTo(index, to);
    }
  };
  const dropClass = (index) => (dropAt && dropAt.index === index && dragFrom >= 0 && dragFrom !== index ? (dropAt.isAfter ? " drop-after" : " drop-before") : "");
  return (
    <nav className="scene-list" aria-label="Scenes">
      <ol>
        {project.scenes.map((scene, index) => (
          <li key={scene.id}>
            <UnstyledButton className={`scene-card${index === selectedIndex ? " selected" : ""}${isNew(scene) ? " is-new" : ""}${index === dragFrom ? " dragging" : ""}${dropClass(index)}`}
                            aria-current={index === selectedIndex ? "true" : "false"} draggable="true"
                            data-scene-index={index} aria-label={`Scene ${index + 1}: ${scene.title}`} onClick={() => onSelect(index)}
                            onDragStart={(event) => { event.dataTransfer.effectAllowed = "move"; event.dataTransfer.setData(SCENE_DRAG_TYPE, String(index)); setDragFrom(index); }}
                            onDragOver={(event) => overCard(event, index)} onDrop={(event) => { if (dragFrom >= 0) { event.preventDefault(); dropCard(); } }}
                            onDragEnd={endDrag} onKeyDown={(event) => keyOnCard(event, index)}>
              <Text className="scene-number" c="dimmed" size="sm">{index + 1}</Text>
              <Thumb className="scene-thumb" label={`Picture of scene ${index + 1}`}
                     item={{scene, resolution: project.resolution, style: scene.style || project.style, colours: project.styleColours || {}, folder: project.folder}} />
              <span className="scene-text">
                <strong>{scene.title || "(no title)"}</strong>
                <small>{sayToolName(scene.template)} · {formatSeconds(estimateSceneSeconds(scene))}</small>
                {isExample(scene) && <small className="scene-example">Example content</small>}
              </span>
            </UnstyledButton>
          </li>
        ))}
      </ol>
      <div className="scene-actions">
        <Button size="compact-sm" variant="default" leftSection={<Icon name="copy" />} onClick={onDuplicate}>Copy</Button>
        <Button size="compact-sm" variant="default" leftSection={<Icon name="draft" />} onClick={onSaveReady}>Save as ready-made</Button>
        <ActionIcon variant="default" size="md" aria-label="Move scene up" disabled={selectedIndex === 0}
                    onClick={() => onMove(-1)}><Icon name="up" /></ActionIcon>
        <ActionIcon variant="default" size="md" aria-label="Move scene down" disabled={selectedIndex === lastIndex}
                    onClick={() => onMove(1)}><Icon name="down" /></ActionIcon>
        <Button size="compact-sm" variant="default" color="red" leftSection={<Icon name="trash" />} disabled={lastIndex === 0}
                onClick={onDelete}>Delete</Button>
      </div>
      <Text size="sm" c={project.kind === "short" && estimateProjectSeconds(project) > SHORT_LIMIT_SECONDS ? "red" : "dimmed"} aria-label="Total length">
        Total {formatSeconds(estimateProjectSeconds(project))}
        {project.kind === "short" && estimateProjectSeconds(project) > SHORT_LIMIT_SECONDS ? " · over 3:00: YouTube does not take it as a Short" : ""}
      </Text>
    </nav>
  );
}
