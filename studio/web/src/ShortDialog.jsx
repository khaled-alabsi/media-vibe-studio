// "Make a Short from this video": the person ticks the scenes to keep, reads how long they speak against the 3 minutes a
// Short may last (a line of information: it never stops them), and the studio makes a new tall project from them and opens it.
// The video this is made from stays as it is.
import {useState} from "react";
import {Button, Checkbox, Modal, Text, TextInput} from "@mantine/core";
import * as api from "./api_client.js";
import {estimateSceneSeconds} from "./project_model.js";
import {sayDuration, sayShortLength, sumSceneSeconds} from "./short_model.js";
import {MOTION_MS} from "./theme.js";

// `onSaveNow` saves the project first, so the Short is made from what the page shows; `onOpenShort(short)` shows the new project.
export function ShortDialog({project, onSaveNow, onOpenShort, onClose}) {
  const [numberList, setNumberList] = useState(project.scenes.map((scene, index) => index + 1));   // the ticked scenes, in the video's order
  const [name, setName] = useState("");
  const [isMaking, setIsMaking] = useState(false);
  const [problem, setProblem] = useState("");

  const toggle = (number) => {
    setNumberList((old) => (old.includes(number) ? old.filter((each) => each !== number) : [...old, number].sort((a, b) => a - b)));
  };
  const length = sayShortLength(sumSceneSeconds(project, numberList), numberList.length);

  const make = async () => {
    setIsMaking(true);
    setProblem("");
    try {
      await onSaveNow();
      onOpenShort(await api.makeShort(project.folder, numberList, name.trim()));
    } catch (error) {
      setProblem(error.message);
      setIsMaking(false);
    }
  };

  return (
    <Modal opened onClose={onClose} title="Make a Short from this video" size="lg" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">
        Tick the scenes the Short keeps. It becomes a new tall project with their words, actions and looks and all of this video's
        settings; “{project.name}” stays as it is.
      </Text>
      <div className="short-scenes" role="group" aria-label="Scenes to keep">
        {project.scenes.map((scene, index) => (
          <Checkbox key={scene.id} id={`short-scene-${index + 1}`} name={`short-scene-${index + 1}`}
                    label={`${index + 1}. ${scene.title || "Untitled scene"} (${sayDuration(estimateSceneSeconds(scene))})`}
                    checked={numberList.includes(index + 1)} onChange={() => toggle(index + 1)} />
        ))}
      </div>
      <Text mt="sm" c={length.isOver ? "red" : undefined} role={length.isOver ? "alert" : "status"} data-testid="short-length">{length.text}</Text>
      <TextInput mt="sm" id="short-name" name="short-name" label="Name of the Short" placeholder={`${project.name} (Short)`} value={name}
                 onChange={(event) => setName(event.currentTarget.value)} />
      {problem && <Text c="red" role="alert" mt="sm">{problem}</Text>}
      <div className="chips" style={{marginTop: 12}}>
        <Button disabled={numberList.length === 0 || isMaking} loading={isMaking} onClick={make}>Make the Short</Button>
        <Button variant="default" onClick={onClose}>Cancel</Button>
      </div>
    </Modal>
  );
}
