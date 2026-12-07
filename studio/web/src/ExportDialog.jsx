// Way A: the project written as the request folder the media-vibe-studio skill makes a video from. The dialog says where the
// folder is and the command that makes the video from it; the zip is for an agent on another machine.
import {useEffect, useState} from "react";
import {Anchor, Button, Code, Modal, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {MakeCheck} from "./MakeCheck.jsx";
import {MOTION_MS} from "./theme.js";

export function ExportDialog({project, onSaveNow, onClose, onOpenPreview, entryList = [], onOpenScene = () => {}}) {
  const [result, setResult] = useState(null);
  const [problem, setProblem] = useState("");
  const [isCopied, setIsCopied] = useState(false);

  // The project is saved first, so the folder holds what is on the page.
  useEffect(() => {
    let isCurrent = true;
    (async () => {
      try {
        await onSaveNow();
        const made = await api.exportProject(project.folder);
        if (isCurrent) {
          setResult(made);
        }
      } catch (error) {
        if (isCurrent) {
          setProblem(error.message);
        }
      }
    })();
    return () => { isCurrent = false; };
  }, []);

  const copyCommand = async () => {
    try {
      await navigator.clipboard.writeText(result.command);
      setIsCopied(true);
    } catch (error) {
      setProblem("The command could not be copied; select it and copy it by hand.");
    }
  };

  return (
    <Modal opened onClose={onClose} title="Export for the agent" size="lg" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">
        Your scenes are saved as a folder an assistant can turn into the finished video. It keeps your tools, words,
        moods, actions and avatars.
      </Text>
      {!result && !problem && <Text c="dimmed">Writing the folder…</Text>}
      {result && <MakeCheck project={project} entryList={entryList} onOpenScene={onOpenScene} />}
      {result && (
        <div className="make-dialog-body">
          <Text>
            {result.sceneCount} {result.sceneCount === 1 ? "scene" : "scenes"} saved.
          </Text>
          <Text fw={600} mt="sm">Folder on the studio's machine</Text>
          <Code block className="make-path" data-testid="export-path">{result.path}</Code>
          <Text fw={600} mt="sm">Command that makes the video from this folder, run where the studio is installed</Text>
          <Code block className="make-path" data-testid="export-command">{result.command}</Code>
          <div className="chips" style={{marginTop: 12}}>
            <Button component="a" href={`api/projects/${encodeURIComponent(project.folder)}/export/download`}
                    download size="compact-md">Download as a zip</Button>
            <Button variant="default" size="compact-md" onClick={copyCommand}>
              {isCopied ? "Command copied" : "Copy the command"}
            </Button>
          </div>
          {result.missingPictures.length > 0 && (
            <Text c="red" mt="sm" role="alert">
              These pictures are named in your scenes but are not in the project, so the folder lacks them:
              {" "}{result.missingPictures.join(", ")}.
            </Text>
          )}
          <Text size="sm" c="dimmed" mt="sm">
            Every sentence and action in the folder is yours; the assistant only fills what you left empty. For a look at
            the video first, use <Anchor component="button" type="button" onClick={onOpenPreview}>Fast preview</Anchor>.
          </Text>
        </div>
      )}
      {problem && <Text c="red" role="alert" mt="sm">{problem}</Text>}
    </Modal>
  );
}
