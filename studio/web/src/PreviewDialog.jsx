// Way B: the fast preview. The dialog opens on its description and the "Make the preview" button; the button starts the
// preview, and the dialog shows how far it is, then plays the small MP4 and offers it as a download. A preview already
// running when the dialog opens is shown at once. The preview has the quick voice and no avatar; the page asks the
// server how far it is once a second.
import {useEffect, useRef, useState} from "react";
import {Button, Modal, NativeSelect, Progress, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {InfoButton} from "./InfoButton.jsx";
import {MakeCheck} from "./MakeCheck.jsx";
import {MakeSummary} from "./MakeSummary.jsx";
import {MOTION_MS} from "./theme.js";
import {DEFAULT_DRAFT_VOICE, listDraftVoices} from "./voice_choices.js";

const POLL_MS = 1000;           // how often the page asks the server how far the preview is
const DRAFT_VOICE_HELP = "Kokoro is the fast voice and the one the preview always had: it speaks at the pace of the final voice, so the "
  + "preview lasts as long as the final video. VelvetVoice speaks at its own pace, in the project's VelvetVoice voice, or in Alba when "
  + "the project uses another voice.";

// `scene` is the chosen scene (`sceneIndex` its place): the preview can be made for it alone. `entryList` and `onOpenScene` serve the check of
// what looks unfinished, whose lines open a scene. `speechModels` are the models the voice server lists: with VelvetVoice among them, and
// an English project, the draft voice can be chosen.
export function PreviewDialog({project, onSaveNow, onClose, onWatch, entryList = [], scene = null, sceneIndex = 0, onOpenScene = () => {},
                               speechModels = []}) {
  const [job, setJob] = useState(null);
  const [problem, setProblem] = useState("");
  const [isStarting, setIsStarting] = useState(false);
  const [draftVoice, setDraftVoice] = useState(DEFAULT_DRAFT_VOICE);
  const draftVoiceList = listDraftVoices(speechModels, project.language);
  // a language change, or a machine without VelvetVoice, takes VelvetVoice away: the first voice offered is chosen then
  const chosenDraftVoice = draftVoiceList.some((choice) => choice.value === draftVoice) ? draftVoice : draftVoiceList[0].value;
  const [version, setVersion] = useState(0);   // a new preview is a new address for the player, so it is not cached
  const timer = useRef(null);
  const isCurrent = useRef(true);

  // Ask the server how far the preview is, again and again while it runs.
  const follow = async () => {
    try {
      const latest = await api.readPreviewJob(project.folder);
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

  // The project is saved first, so the preview shows what is on the page; then it is asked how far it is until it ends.
  const start = async (sceneId = "") => {
    setProblem("");
    setJob(null);
    setIsStarting(true);
    try {
      await onSaveNow();
      const started = await api.startPreview(project.folder, sceneId, chosenDraftVoice);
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

  // Opening the dialog starts nothing: a preview that is already running is shown, any other state shows the button.
  useEffect(() => {
    isCurrent.current = true;
    (async () => {
      try {
        const latest = await api.readPreviewJob(project.folder);
        if (!isCurrent.current) {
          return;
        }
        if (latest.status === "running") {
          setJob(latest);
          timer.current = setTimeout(follow, POLL_MS);
        } else {
          setJob({status: "idle"});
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

  const videoAddress = `api/projects/${encodeURIComponent(project.folder)}/preview-video/file?v=${version}`;
  const isRunning = job && job.status === "running";
  const isDone = job && job.status === "done";
  const percent = job && job.total ? Math.round(100 * (stageStart(job) + (job.done / job.total) * stageSize(job))) : 0;
  return (
    <Modal opened onClose={onClose} title="Fast preview" size="lg" centered transitionProps={{duration: MOTION_MS}}
           closeButtonProps={{"aria-label": "Close"}}>
      <Text mb="sm">A quick look at the whole video.</Text>
      {job && job.status === "idle" && <MakeCheck project={project} entryList={entryList} onOpenScene={onOpenScene} />}
      {job && job.status === "idle" && <MakeSummary project={project} way="preview" />}
      {isStarting && <Text c="dimmed">Starting…</Text>}
      {job && job.status === "idle" && draftVoiceList.length > 1 && (
        <NativeSelect mt="sm" label={<span>Draft voice <InfoButton name="Draft voice">{DRAFT_VOICE_HELP}</InfoButton></span>}
                      aria-label="Draft voice" name="draft-voice" value={chosenDraftVoice} data={draftVoiceList}
                      onChange={(event) => setDraftVoice(event.currentTarget.value)} />
      )}
      {job && job.status === "idle" && (
        <div className="chips" style={{marginTop: 12}}>
          <Button size="compact-md" onClick={() => start()}>Make the preview</Button>
          {scene && project.scenes.length > 1 && (
            <Button size="compact-md" variant="default" onClick={() => start(scene.id)}>Preview scene {sceneIndex + 1} only</Button>
          )}
        </div>
      )}
      {isRunning && (
        <div className="make-dialog-body">
          <Progress value={percent} aria-label="Preview progress" />
          <Text mt="xs" data-testid="preview-message">{job.message}</Text>
        </div>
      )}
      {job && job.status === "failed" && (
        <div className="make-dialog-body">
          <Text c="red" role="alert" data-testid="preview-failed">{job.message}</Text>
          <Button size="compact-md" onClick={() => start()}>Try again</Button>
        </div>
      )}
      {isDone && (
        <div className="make-dialog-body">
          <video className="preview-video" data-testid="preview-video" controls playsInline preload="auto"
                 src={videoAddress} />
          <div className="chips" style={{marginTop: 12}}>
            <Button component="a" href={videoAddress} download={`${project.folder}-preview.mp4`} size="compact-md">
              Download the MP4
            </Button>
            {onWatch && <Button size="compact-md" variant="default" onClick={() => onWatch(videoAddress)}>Watch on the stage</Button>}
          </div>
          {job.workSeconds !== undefined && (
            <Text size="sm" c="dimmed" mt="sm" data-testid="preview-speed">
              Made in {job.workSeconds} s for {job.videoSeconds} s of video: {job.workPerVideoSecond} s of work for each
              second of video.
            </Text>
          )}
        </div>
      )}
      {problem && <Text c="red" role="alert" mt="sm">{problem}</Text>}
    </Modal>
  );
}

// The bar covers the voice (a fifth of it), the drawing (the most of it) and the joining (the last tenth).
const STAGE = {voice: [0, 0.2], draw: [0.2, 0.7], join: [0.9, 0.1], done: [1, 0]};
function stageStart(job) {
  return (STAGE[job.phase] || STAGE.voice)[0];
}
function stageSize(job) {
  return (STAGE[job.phase] || STAGE.voice)[1];
}
