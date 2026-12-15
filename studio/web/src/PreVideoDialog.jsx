// The pre-video: every line spoken in the project's own voice over the picture its scene shows at that line, as one MP4,
// before anything is drawn. It costs only the voice, so the words, the pictures and the length can be checked before the
// long build. The dialog opens on its description and the "Make the pre-video" button; a pre-video already running is
// shown at once; a finished one plays and can be downloaded. The page asks the server how far it is once a second.
import {useEffect, useRef, useState} from "react";
import {Button, Loader, Modal, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {MOTION_MS} from "./theme.js";

const POLL_MS = 1000;           // how often the page asks the server how far the pre-video is

export function PreVideoDialog({project, onSaveNow, onClose, onWatch}) {
  const [job, setJob] = useState(null);
  const [problem, setProblem] = useState("");
  const [version, setVersion] = useState(0);   // a new pre-video is a new address for the player, so it is not cached
  const timer = useRef(null);
  const isCurrent = useRef(true);

  // Ask the server how far the pre-video is, again and again while it runs.
  const follow = async () => {
    try {
      const latest = await api.readPreVideoJob(project.folder);
      if (!isCurrent.current) {
        return;
      }
      setJob(latest);
      if (latest.status === "running") {
        timer.current = setTimeout(follow, POLL_MS);
      } else {
        setVersion((old) => old + 1);
      }
    } catch (error) {
      if (isCurrent.current) {
        setProblem(error.message);
      }
    }
  };

  // The project is saved first, so the pre-video speaks what is on the page.
  const start = async () => {
    setProblem("");
    setJob({status: "running", message: "Starting…"});
    try {
      await onSaveNow();
      const started = await api.startPreVideo(project.folder);
      if (isCurrent.current) {
        setJob(started);
        timer.current = setTimeout(follow, POLL_MS);
      }
    } catch (error) {
      if (isCurrent.current) {
        setProblem(error.message);
        setJob({status: "idle"});
      }
    }
  };

  // Opening the dialog starts nothing: a running or finished pre-video is shown, any other state shows the button.
  useEffect(() => {
    isCurrent.current = true;
    (async () => {
      try {
        const latest = await api.readPreVideoJob(project.folder);
        if (!isCurrent.current) {
          return;
        }
        setJob(latest);
        if (latest.status === "running") {
          timer.current = setTimeout(follow, POLL_MS);
        }
      } catch (error) {
        if (isCurrent.current) {
          setProblem(error.message);
        }
      }
    })();
    return () => {
      isCurrent.current = false;
      clearTimeout(timer.current);
    };
  }, []);

  const videoAddress = `api/projects/${encodeURIComponent(project.folder)}/pre-video/file?v=${version}`;
  const canStart = job && job.status !== "running";
  return (
    <Modal opened onClose={onClose} title="Pre-video" size="lg" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">
        Every line spoken in the project's voice over the picture its scene shows, before anything is drawn: hear the
        words, see each line's picture and the length.
      </Text>
      {job && job.status === "running" && (
        <div className="make-dialog-body">
          <Loader size="sm" aria-label="Making the pre-video" />
          <Text mt="xs" data-testid="pre-video-message">{job.message}</Text>
        </div>
      )}
      {job && job.status === "failed" && (
        <Text c="red" role="alert" data-testid="pre-video-failed">{job.message}</Text>
      )}
      {job && job.status === "done" && (
        <div className="make-dialog-body">
          <video className="preview-video" data-testid="pre-video-video" controls playsInline preload="auto" src={videoAddress} />
          {job.lineCount !== undefined && <Text size="sm" mt="xs" data-testid="pre-video-length">{job.message}</Text>}
          <div className="chips" style={{marginTop: 12}}>
            <Button component="a" href={videoAddress} download={`${project.folder}-pre-video.mp4`} size="compact-md">
              Download the MP4
            </Button>
            {onWatch && <Button size="compact-md" variant="default" onClick={() => onWatch(videoAddress)}>Watch on the stage</Button>}
          </div>
        </div>
      )}
      {canStart && (
        <div className="chips" style={{marginTop: 12}}>
          <Button size="compact-md" variant={job.status === "done" ? "default" : "filled"} onClick={start}>
            {job.status === "done" ? "Make it again" : "Make the pre-video"}
          </Button>
        </div>
      )}
      {problem && <Text c="red" role="alert" mt="sm">{problem}</Text>}
    </Modal>
  );
}
