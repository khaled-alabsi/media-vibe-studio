// "Keep as a sample": the person keeps the finished video as a sample, which every user sees on the start screen and can start a
// project from. It keeps the project's scenes and settings and a picture of the newest full video; the project stays as it is, and
// keeping it again replaces the sample.
import {useState} from "react";
import {Button, Modal, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {MOTION_MS} from "./theme.js";

// `onSaveNow` saves the project first, so the sample is made from what the page shows.
export function SampleDialog({project, onSaveNow, onClose}) {
  const [isKeeping, setIsKeeping] = useState(false);
  const [isKept, setIsKept] = useState(false);
  const [problem, setProblem] = useState("");

  const keep = async () => {
    setIsKeeping(true);
    setProblem("");
    try {
      await onSaveNow();
      await api.keepAsSample(project.folder);
      setIsKept(true);
    } catch (error) {
      setProblem(error.message);
    }
    setIsKeeping(false);
  };

  return (
    <Modal opened onClose={onClose} title="Keep as a sample" size="lg" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">
        A sample is a finished video that every user can start their own project from, on the start screen. It keeps this project's
        scenes and settings and a picture of its newest full video; “{project.name}” stays as it is. Keeping it again replaces the sample.
      </Text>
      {isKept && <Text role="status" mb="sm">“{project.name}” is a sample now. It shows under “Start from a sample” on the start screen.</Text>}
      {problem && <Text c="red" role="alert" mb="sm">{problem}</Text>}
      <div className="chips">
        <Button disabled={isKeeping} loading={isKeeping} onClick={keep}>{isKept ? "Keep it again" : "Keep as a sample"}</Button>
        <Button variant="default" onClick={onClose}>Close</Button>
      </div>
    </Modal>
  );
}
