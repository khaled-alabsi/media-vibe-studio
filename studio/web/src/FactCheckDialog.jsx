// "Check the facts": the owner pastes the sources the video's words come from (an obituary, an article, the facts file),
// and the language model names, for each spoken sentence, the words of the sources that say it. A sentence counts as said
// by the sources only when those words really stand in them; every other sentence is listed in red with its scene.
import {useState} from "react";
import {Button, Modal, Text, Textarea} from "@mantine/core";
import * as api from "./api_client.js";
import {MOTION_MS} from "./theme.js";

const STATUS_MARKS = {"supported": "✅", "no fact": "·", "not in the sources": "❌"};

export function FactCheckDialog({project, onSaveNow, onClose, onOpenScene = () => {}}) {
  const [sources, setSources] = useState("");
  const [result, setResult] = useState(null);
  const [problem, setProblem] = useState("");
  const [isWorking, setIsWorking] = useState(false);

  const check = async () => {
    setIsWorking(true);
    setProblem("");
    try {
      await onSaveNow();
      setResult(await api.checkFacts(project.folder, sources));
    } catch (error) {
      setProblem(error.message);
    }
    setIsWorking(false);
  };

  return (
    <Modal opened onClose={onClose} title="Check the facts" size="xl" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">Paste the texts the video's facts come from. Each sentence the narrator says is checked against them.</Text>
      <Textarea label="Sources" id="fact-sources" name="fact-sources" autosize minRows={6} maxRows={14} value={sources}
                placeholder="Paste an obituary, a Wikipedia article or your facts file here"
                onChange={(event) => setSources(event.currentTarget.value)} mb="sm" />
      {problem && <Text c="red" role="alert" mb="sm">{problem}</Text>}
      {result && (
        <>
          <Text role="status" mb="xs">{result.notFound === 0
            ? "Every fact the narrator says is in the sources."
            : `${result.notFound} of ${result.sentences.length} sentences say something the sources do not say.`}</Text>
          <ul className="made-list text-only"aria-label="Each sentence and whether the sources say it">
            {result.sentences.map((sentence) => (
              <li key={sentence.number}>
                <div>
                  <Text size="sm" c={sentence.status === "not in the sources" ? "red" : undefined}>
                    {STATUS_MARKS[sentence.status]} Scene {sentence.scene}, animation {sentence.animation}: {sentence.sentence}
                  </Text>
                  {sentence.quote && <Text size="xs" c="dimmed">Source: “{sentence.quote}”</Text>}
                  {sentence.note && <Text size="xs" c="dimmed">{sentence.note}</Text>}
                  {sentence.status === "not in the sources" && (
                    <Button size="compact-sm" variant="default" onClick={() => onOpenScene(sentence.scene - 1)}>Open scene {sentence.scene}</Button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
      <div className="chips">
        <Button loading={isWorking} disabled={!sources.trim()} onClick={check}>Check the facts</Button>
        <Button variant="default" onClick={onClose}>Close</Button>
      </div>
    </Modal>
  );
}
