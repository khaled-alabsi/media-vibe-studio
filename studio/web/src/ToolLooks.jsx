// "Drawn as": the tools that do the same job as the scene's tool, each with a small picture of its example. A click draws the scene that way
// and keeps its content. A tool that stands alone shows nothing here.
import {Text, UnstyledButton} from "@mantine/core";
import {Thumb} from "./Thumb.jsx";
import {findExampleFrame, sayFrameNote} from "./frame_shape.js";
import {buildSceneFromTemplate, sayToolName} from "./project_model.js";
import {makeCardProps} from "./refused_card.js";
import {listLooks} from "./tool_families.js";

// `look` is {resolution, style, colours} of the project: the examples are drawn the way the project's scenes are.
export function ToolLooks({entryList, current, look, onPick}) {
  const lookList = listLooks(entryList, current);
  if (lookList.length === 0) {
    return null;
  }
  return (
    <div className="tool-looks">
      <Text size="sm" fw={600} id="tool-looks-title">Drawn as</Text>
      <div className="look-cards" role="radiogroup" aria-labelledby="tool-looks-title">
        {lookList.map((entry) => {
          const exampleFrame = findExampleFrame(entry, look.resolution);
          const frameNote = sayFrameNote(entry, look.resolution);
          const isChosen = entry.name === current;
          return (
            <UnstyledButton key={entry.name} role="radio" aria-checked={isChosen} aria-label={`Drawn as ${sayToolName(entry.name)}`} title={entry.hint}
                            className={isChosen ? "look-card chosen" : "look-card"}
                            {...makeCardProps(frameNote, () => { if (!isChosen) onPick(entry); })}>
              <Thumb className="look-thumb" frame={look.resolution} label={`Example of ${sayToolName(entry.name)}`}
                     item={{scene: buildSceneFromTemplate(entry, "example", "", exampleFrame), resolution: exampleFrame, style: look.style, colours: look.colours}} />
              <Text size="sm" fw={600} className="look-name">{sayToolName(entry.name)}</Text>
              {frameNote && <Text size="xs" c="orange" className="tool-notice">{frameNote}</Text>}
            </UnstyledButton>
          );
        })}
      </div>
    </div>
  );
}
