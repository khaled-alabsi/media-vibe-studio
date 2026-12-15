// "Read as a viewer": the story critic reads the project's spoken words the way its viewer hears them and lists where
// the viewer loses the thread or stops watching: sentences nothing before them leads to, a flat welcome, no one to
// follow, a scene of numbers. Each fault shows its scene, what the viewer hears, the critic's words for it and a button
// that opens the scene.
import {useState} from "react";
import {Button, Modal, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {MOTION_MS} from "./theme.js";

const KIND_NAMES = {
  thrown_fact: "Nothing leads to this sentence",
  flat_opening: "The opening does not make you want to watch",
  no_thread: "No one to follow",
  list_scene: "A list, not a moment",
  no_pull: "No reason to go on",
  other: "The viewer stops following",
};

function placeOf(issue) {
  return issue.animation ? `Scene ${issue.scene}, sentence ${issue.animation}` : `Scene ${issue.scene}`;
}

export function StoryCheckDialog({project, onSaveNow, onClose, onOpenScene = () => {}}) {
  const [result, setResult] = useState(null);
  const [problem, setProblem] = useState("");
  const [isWorking, setIsWorking] = useState(false);

  const read = async () => {
    setIsWorking(true);
    setProblem("");
    try {
      await onSaveNow();
      setResult(await api.checkStory(project.folder));
    } catch (error) {
      setProblem(error.message);
    }
    setIsWorking(false);
  };

  const majorCount = result ? result.issues.filter((issue) => issue.severity === "major").length : 0;
  return (
    <Modal opened onClose={onClose} title="Read as a viewer" size="xl" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">A language model reads every spoken sentence in order, as a viewer hears it, and says where the viewer
        loses the thread or would stop watching. It takes about a minute for a long video.</Text>
      {problem && <Text c="red" role="alert" mb="sm">{problem}</Text>}
      {result && (
        <>
          <Text role="status" mb="xs">{majorCount === 0
            ? "A viewer follows every sentence and has a reason to keep watching."
            : `${majorCount} places lose the viewer, ${result.thrownFacts} of them sentences that nothing before them leads to.`}</Text>
          {result.viewer && <Text size="sm" mb="sm" fs="italic">“{result.viewer}”</Text>}
          <ul className="made-list text-only"aria-label="Each place a viewer loses the thread">
            {result.issues.map((issue, index) => (
              <li key={`${issue.scene}-${issue.animation}-${index}`}>
                <div>
                  <Text size="sm" c={issue.severity === "major" ? "red" : undefined}>
                    {placeOf(issue)}: {KIND_NAMES[issue.kind] || KIND_NAMES.other}
                  </Text>
                  {issue.detail && <Text size="xs" c="dimmed">{issue.detail}</Text>}
                  {issue.fix && <Text size="xs">Could say: {issue.fix}</Text>}
                  <Button size="compact-sm" variant="default" onClick={() => onOpenScene(issue.scene - 1)}>Open scene {issue.scene}</Button>
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
      <div className="chips">
        <Button loading={isWorking} onClick={read}>{result ? "Read again" : "Read the words"}</Button>
        <Button variant="default" onClick={onClose}>Close</Button>
      </div>
    </Modal>
  );
}
