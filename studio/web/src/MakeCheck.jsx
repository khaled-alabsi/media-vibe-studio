// The check before a video is made: what will look unfinished (a scene still named by its tool, one still showing the tool's example, animations
// with no words), each line a button that opens its scene. Nothing is blocked: the video can be made anyway.
import {Text, UnstyledButton} from "@mantine/core";
import {listUnfinishedScenes} from "./experience_model.js";

export function MakeCheck({project, entryList, onOpenScene}) {
  const lineList = listUnfinishedScenes(project, entryList);
  if (lineList.length === 0) {
    return null;
  }
  return (
    <section className="make-check" aria-label="Not finished yet">
      <Text size="sm" fw={600}>Not finished yet. You can make it anyway; each line opens its scene.</Text>
      <ul>
        {lineList.map((line) => (
          <li key={`${line.sceneId}-${line.kind}`}>
            <UnstyledButton className="make-check-line" onClick={() => onOpenScene(line.index)}>{line.text}</UnstyledButton>
          </li>
        ))}
      </ul>
    </section>
  );
}
