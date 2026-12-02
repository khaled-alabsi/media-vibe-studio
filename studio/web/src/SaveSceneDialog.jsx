// "Save as a ready-made scene": the person names the chosen scene and says in a line what it is for; the studio keeps it with its look, the
// project's accent colour and its recordings, and offers it from then on beside the tools when a new scene is added.
import {useState} from "react";
import {Button, Modal, Text, TextInput} from "@mantine/core";

const NAME_MAX = 60;
const HINT_MAX = 100;

// `sceneTitle` is the scene's title, offered as the first name; `onSave(name, hint)` keeps it and answers when done (it may throw a message).
export function SaveSceneDialog({sceneTitle, onSave, onClose}) {
  const [name, setName] = useState(sceneTitle);
  const [hint, setHint] = useState("");
  const [problem, setProblem] = useState("");
  const [isBusy, setIsBusy] = useState(false);
  const save = async () => {
    setIsBusy(true);
    setProblem("");
    try {
      await onSave(name.trim(), hint.trim());
    } catch (error) {
      setProblem(error.message);
      setIsBusy(false);
    }
  };
  return (
    <Modal opened onClose={onClose} title="Save as a ready-made scene" size="md" transitionProps={{duration: 0}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text size="sm" c="dimmed">The scene is kept with its look, the accent colour and the music of the project and its recordings. It is offered under
        Ready-made scenes when you add a new scene.</Text>
      <TextInput label="Name" aria-label="Name of the ready-made scene" mt="sm" value={name} maxLength={NAME_MAX} data-autofocus
                 onChange={(event) => setName(event.currentTarget.value)} />
      <TextInput label="What it is for" aria-label="What the ready-made scene is for" mt="sm" value={hint} maxLength={HINT_MAX}
                 onChange={(event) => setHint(event.currentTarget.value)} />
      {problem && <Text size="sm" c="red" mt="sm" role="alert">{problem}</Text>}
      <Button mt="md" onClick={save} loading={isBusy} disabled={!name.trim()}>Save</Button>
    </Modal>
  );
}
