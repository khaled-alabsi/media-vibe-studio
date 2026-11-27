// The project's owner chooses who else may open and edit it. Each change is saved at once.
import {useState} from "react";
import {Button, Modal, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {MOTION_MS} from "./theme.js";

export function ShareDialog({project, otherUsers, onShared, onClose}) {
  const [problem, setProblem] = useState("");
  const shared = new Set(project.sharedWith || []);

  const toggle = async (name) => {
    const next = shared.has(name) ? [...shared].filter((old) => old !== name) : [...shared, name];
    try {
      const saved = await api.shareProject(project.folder, next);
      onShared(saved.sharedWith);
      setProblem("");
    } catch (error) {
      setProblem(error.message);
    }
  };

  return (
    <Modal opened onClose={onClose} title="Share the project" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">“{project.name}”: a user you tick sees this project under “Shared with you” and can edit it.</Text>
      {otherUsers.length === 0 ? <Text c="dimmed">There are no other users yet.</Text> : (
        <div className="chips" role="group" aria-label="Users">
          {otherUsers.map((name) => (
            <Button key={name} size="compact-md" variant={shared.has(name) ? "filled" : "default"}
                    aria-pressed={shared.has(name)} onClick={() => toggle(name)}>{name}</Button>
          ))}
        </div>
      )}
      {problem && <Text c="red" role="alert" mt="sm">{problem}</Text>}
    </Modal>
  );
}
