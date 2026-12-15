// "Check the pictures": for one scene of the newest full video, a model that reads pictures says what is on screen as
// each sentence ends, and a second model says whether that picture belongs to its sentence. Each picture it names is
// shown with its sentence and what the reader saw in it, so the owner judges it by eye: the check can be wrong.
import {useState} from "react";
import {Button, Modal, Select, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {MOTION_MS} from "./theme.js";

const KIND_NAMES = {
  other_subject: "The picture shows something else than the sentence tells",
  held: "One picture stays over three sentences or more",
  repeated: "This picture was already shown earlier in the scene",
  empty_frame: "Almost nothing is on screen",
  wrong_text: "The words on the picture do not fit the sentence",
  cut_subject: "The frame cuts off a head or the main thing of the picture",
  other: "The picture does not fit its sentence",
};

export function PictureCheckDialog({project, sceneIndex = 0, onSaveNow, onClose, onOpenScene = () => {}}) {
  const [sceneNumber, setSceneNumber] = useState(String(sceneIndex + 1));
  const [result, setResult] = useState(null);
  const [problem, setProblem] = useState("");
  const [isWorking, setIsWorking] = useState(false);

  const check = async () => {
    setIsWorking(true);
    setProblem("");
    try {
      await onSaveNow();
      setResult(await api.checkPictures(project.folder, Number(sceneNumber)));
    } catch (error) {
      setProblem(error.message);
    }
    setIsWorking(false);
  };

  const sceneChoices = project.scenes.map((scene, index) => ({value: String(index + 1), label: `${index + 1}. ${scene.title || "Untitled scene"}`}));
  return (
    <Modal opened onClose={onClose} title="Check the pictures" size="xl" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">A model that reads pictures looks at what is on screen as each sentence of one scene ends, in the newest
        full video. A second model says whether that picture belongs to its sentence. A scene of 20 sentences takes about
        two minutes. Look at each picture it names yourself: the check can be wrong.</Text>
      <Select label="Scene to check" data={sceneChoices} value={sceneNumber} allowDeselect={false} mb="sm"
              onChange={(value) => { setSceneNumber(value); setResult(null); }} comboboxProps={{withinPortal: true}} />
      {problem && <Text c="red" role="alert" mb="sm">{problem}</Text>}
      {result && (
        <>
          <Text role="status" mb="xs">{result.issues.length === 0
            ? `Scene ${result.scene}: all ${result.pictureCount} pictures belong to their sentences.`
            : `Scene ${result.scene}: ${result.issues.length} of ${result.pictureCount} pictures are named below.`}</Text>
          <ul className="made-list text-only" aria-label="Each picture that may not belong to its sentence">
            {result.issues.map((issue, index) => (
              <li key={`${issue.sentence}-${issue.kind}-${index}`}>
                <div>
                  <Text size="sm" c={issue.severity === "major" ? "red" : undefined}>
                    Sentence {issue.sentence}: {KIND_NAMES[issue.kind] || KIND_NAMES.other}
                  </Text>
                  {issue.words && <Text size="sm">The voice says: “{issue.words}”</Text>}
                  {issue.shows && <Text size="xs">The picture shows: {issue.shows}</Text>}
                  {issue.detail && <Text size="xs" c="dimmed">{issue.detail}</Text>}
                  {issue.still && <img className="made-picture" src={issue.still} alt={`The picture on screen at sentence ${issue.sentence}`} />}
                  <Button size="compact-sm" variant="default" onClick={() => onOpenScene(result.scene - 1)}>Open scene {result.scene}</Button>
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
      <div className="chips">
        <Button loading={isWorking} onClick={check}>{result ? "Check again" : "Check the pictures"}</Button>
        <Button variant="default" onClick={onClose}>Close</Button>
      </div>
    </Modal>
  );
}
