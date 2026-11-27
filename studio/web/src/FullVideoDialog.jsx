// Way C: the full video. The dialog opens on its description and the "Make the video" button, or shows the build already
// running or finished; the button starts the build on the server. It shows how far the build is and for how long it has
// run, then plays the finished MP4 and offers it as a download. A video with a talking face takes minutes, so the
// dialog may be closed and opened again: it picks the job up where it is. A face that could not be made is shown as the
// server's reason, and the owner starts it again with a button.
import {useEffect, useRef, useState} from "react";
import {Button, Modal, Progress, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {MakeCheck} from "./MakeCheck.jsx";
import {MakeSummary} from "./MakeSummary.jsx";
import {MOTION_MS} from "./theme.js";

const POLL_MS = 2000;           // how often the page asks the server how far the video is

export function FullVideoDialog({project, onSaveNow, onClose, onWatch, entryList = [], onOpenScene = () => {}}) {
  const [job, setJob] = useState(null);
  const [problem, setProblem] = useState("");
  const [isStarting, setIsStarting] = useState(false);
  const [version, setVersion] = useState(0);   // a new video is a new address for the player, so it is not cached
  const timer = useRef(null);
  const isCurrent = useRef(true);

  // Ask the server how far the video is, again and again while it runs.
  const follow = async () => {
    try {
      const latest = await api.readFullVideoJob(project.folder);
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

  const start = async () => {
    setProblem("");
    setJob(null);
    setIsStarting(true);
    try {
      await onSaveNow();
      const started = await api.startFullVideo(project.folder);
      if (isCurrent.current) {
        setJob(started);
        timer.current = setTimeout(follow, POLL_MS);
      }
    } catch (error) {
      if (isCurrent.current) {
        setProblem(error.message);
        setJob({status: "idle"});   // the button is there again to try once more
      }
    }
    if (isCurrent.current) {
      setIsStarting(false);
    }
  };

  // Stop the running video; the server answers at once, and the polling then reads "Stopped" when every program has ended.
  const stop = async () => {
    setProblem("");
    try {
      const answer = await api.stopFullVideo(project.folder);
      if (isCurrent.current) {
        setJob(answer);
      }
    } catch (error) {
      if (isCurrent.current) {
        setProblem(error.message);
      }
    }
  };

  // Opening the dialog shows a video that is running or was made; with none, it shows the button that starts one.
  useEffect(() => {
    isCurrent.current = true;
    (async () => {
      try {
        const latest = await api.readFullVideoJob(project.folder);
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
    })();
    return () => {
      isCurrent.current = false;
      clearTimeout(timer.current);
    };
  }, []);

  const videoAddress = `api/projects/${encodeURIComponent(project.folder)}/full-video/file?v=${version}`;
  const isIdle = job && job.status === "idle";
  const isRunning = job && job.status === "running";
  const isDone = job && job.status === "done";
  const isFailed = job && job.status === "failed";
  const isStopped = job && job.status === "stopped";
  const percent = job && job.total ? Math.round(100 * (stageStart(job) + (job.done / job.total) * stageSize(job))) : 0;
  return (
    <Modal opened onClose={onClose} title="Full video" size="lg" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">
        The whole video, made on the server: your scenes at full size, the voice, and the talking face of every scene that has an
        avatar, made on another computer.
      </Text>
      {(isIdle || isStopped) && <MakeCheck project={project} entryList={entryList} onOpenScene={onOpenScene} />}
      {(isIdle || isStopped) && <MakeSummary project={project} way="full" />}
      {isStarting && <Text c="dimmed">Starting…</Text>}
      {isIdle && <Button size="compact-md" mt="sm" onClick={start}>Make the video</Button>}
      {isRunning && (
        <div className="make-dialog-body">
          <Progress value={percent} aria-label="Full video progress" />
          <Text mt="xs" data-testid="full-video-message">{job.message}</Text>
          {job.elapsedSeconds !== undefined && (
            <Text size="sm" c="dimmed" data-testid="full-video-elapsed">Running for {sayDuration(job.elapsedSeconds)}.</Text>
          )}
          <Text size="sm" c="dimmed" mt="xs">You can close this window: the video goes on being made.</Text>
          <Button mt="sm" size="compact-md" variant="default" color="red" disabled={Boolean(job.isStopRequested)} onClick={stop}>
            {job.isStopRequested ? "Stopping…" : "Stop"}
          </Button>
        </div>
      )}
      {isStopped && (
        <div className="make-dialog-body">
          <Text role="status" data-testid="full-video-stopped">Stopped.</Text>
          <Text size="sm" c="dimmed" mt="xs">
            No video was made. The scenes already drawn and the faces already made are kept, so making the video again goes on
            from there.
          </Text>
          <Button mt="sm" size="compact-md" onClick={start}>Make the video</Button>
        </div>
      )}
      {isFailed && (
        <div className="make-dialog-body">
          <Text c="red" role="alert" data-testid="full-video-failed">{job.message}</Text>
          <Text size="sm" c="dimmed" mt="xs">No video was made. What was made is kept, so trying again goes on from there.</Text>
          <Button mt="sm" size="compact-md" onClick={start}>Try again</Button>
        </div>
      )}
      {isDone && (
        <div className="make-dialog-body">
          <video className="preview-video" data-testid="full-video" controls playsInline preload="auto"
                 src={videoAddress} />
          <div className="chips" style={{marginTop: 12}}>
            <Button component="a" href={videoAddress} download={`${project.folder}.mp4`} size="compact-md">
              Download the MP4
            </Button>
            {onWatch && <Button size="compact-md" variant="default" onClick={() => onWatch(videoAddress)}>Watch on the stage</Button>}
            <Button size="compact-md" variant="default" onClick={start}>Make it again</Button>
          </div>
          {job.workSeconds !== undefined && (
            <Text size="sm" c="dimmed" mt="sm" data-testid="full-video-speed">
              Made in {sayDuration(Math.round(job.workSeconds))} for {job.videoSeconds} s of video, with
              {" "}{job.faceCount} {job.faceCount === 1 ? "talking face" : "talking faces"}.
            </Text>
          )}
        </div>
      )}
      {problem && <Text c="red" role="alert" mt="sm">{problem}</Text>}
    </Modal>
  );
}

// The bar covers the voice, the drawing, the faces (the most of it) and the joining (the last tenth).
const STAGE = {voice: [0, 0.1], draw: [0.1, 0.2], face: [0.3, 0.6], join: [0.9, 0.1], done: [1, 0]};
function stageStart(job) {
  return (STAGE[job.phase] || STAGE.voice)[0];
}
function stageSize(job) {
  return (STAGE[job.phase] || STAGE.voice)[1];
}

function sayDuration(seconds) {
  const minutes = Math.floor(seconds / 60);
  return minutes ? `${minutes} min ${seconds % 60} s` : `${seconds} s`;
}
