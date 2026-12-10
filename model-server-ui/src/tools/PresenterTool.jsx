// Presenter clip: a face picture and a narration in, a clip of the face speaking out (POST /v1/videos, then the job is asked
// about every 2 seconds, then GET /v1/videos/{id}/content once).
import {useState} from "react";
import {Button, Stack, Text} from "@mantine/core";
import {IconDownload} from "@tabler/icons-react";
import * as client from "../api/model_server_client.js";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {AUDIO_TYPE_LIST, FilePicker, PICTURE_TYPE_LIST} from "../components/FilePicker.jsx";
import {ModelField, findToolBlock} from "../components/ModelField.jsx";
import {EmptyStage, RunBar, StagePlate, ToolFieldset, ToolFrame} from "../components/ToolFrame.jsx";
import {formatBytes} from "../model_kinds.js";
import {useModelChoice, useModels} from "../models_context.jsx";
import {findTool} from "../tool_routes.js";
import {useRequest} from "../use_request.js";
import {useObjectUrl} from "../use_media.js";
import {pollVideoJob} from "../video_job_poller.js";
import {useCarriedFile, useOpenedEntry, useWorkbench} from "../workbench_context.jsx";

const TOOL = findTool("presenter");

function asFile(blob, name, fallbackType) {
  return new File([blob], name, {type: blob.type || fallbackType});
}

export function PresenterTool() {
  const choice = useModelChoice(TOOL.kind);
  const {status} = useModels();
  const {saveResult} = useWorkbench();
  const request = useRequest();
  const [face, setFace] = useState(null);
  const [narration, setNarration] = useState(null);
  const [clip, setClip] = useState(null);
  const [isFetching, setIsFetching] = useState(false);   // true once the clip is ready and being fetched: a 404 or 409 then names the clip
  const clipUrl = useObjectUrl(clip);
  const model = choice.selected;
  const canRun = !findToolBlock({status, kind: TOOL.kind, choice}) && Boolean(face) && Boolean(narration) && !choice.switching;

  useCarriedFile(TOOL.id, (carried) => {
    if (carried.kind === "audio") {
      setNarration(asFile(carried.blob, carried.name, "audio/wav"));
    } else {
      setFace(asFile(carried.blob, carried.name, "image/png"));
    }
  });
  useOpenedEntry(TOOL.id, (entry) => {
    const [faceInput, audioInput] = [entry.inputList.find((input) => input.field === "face"), entry.inputList.find((input) => input.field === "audio")];
    setFace(faceInput ? asFile(faceInput.blob, faceInput.name, "image/png") : null);
    setNarration(audioInput ? asFile(audioInput.blob, audioInput.name, "audio/wav") : null);
    setClip(entry.result.blob);
  });

  const run = async () => {
    setIsFetching(false);
    const made = await request.run(async (signal) => {
      const job = await client.startPresenterClip({face, audio: narration, signal});
      await pollVideoJob(job.id, {getJob: client.getVideoJob, signal});   // asks every 2 seconds
      setIsFetching(true);
      return client.fetchVideoClip(job.id, {signal});   // the server hands the clip out once
    });
    if (made) {
      setClip(made);
      saveResult({tool: TOOL.id, model: model ? model.id : "", request: {}, inputList: [
        {field: "face", name: face.name, blob: face}, {field: "audio", name: narration.name, blob: narration}],
        result: {kind: "video", mime: "video/mp4", blob: made}});
    }
  };

  const stage = clip ? (
    <StagePlate title="Presenter clip" facts={`${formatBytes(clip.size)} · MP4`}>
      <video className="clip" src={clipUrl} controls playsInline aria-label="The presenter clip" />
      <div className="result-actions">
        <Button component="a" href={clipUrl} download="presenter-clip.mp4" variant="default" leftSection={<IconDownload size={18} />}>
          Download .mp4
        </Button>
      </div>
    </StagePlate>
  ) : <EmptyStage>The clip shows here. Making it takes minutes.</EmptyStage>;

  return (
    <ToolFrame tool={TOOL} onRun={run} stage={stage}
               runBar={<RunBar isRunning={request.isRunning} canRun={canRun} onStop={request.stop} startedAt={request.startedAt}
                               runningText="Making the clip" />}>
      <Stack gap="md">
        <ModelField id="presenter-model" kind={TOOL.kind} choice={choice} />
        <ToolFieldset block={findToolBlock({status, kind: TOOL.kind, choice})}>
        <FilePicker id="presenter-face" name="input_reference" label="Face picture" noun="picture" file={face} onFile={setFace}
                    acceptList={PICTURE_TYPE_LIST} isPicture />
        <FilePicker id="presenter-audio" name="audio" label="Narration" noun="recording" file={narration} onFile={setNarration}
                    acceptList={AUDIO_TYPE_LIST} />
        <Text size="sm" c="dimmed">The face speaks the narration, looking at the camera. The server hands a finished clip out once, so it is saved in the history here.</Text>
        <ErrorNotice error={request.error} toolName={TOOL.title} modelName={model ? model.id : ""} clip={isFetching ? "fetch" : ""} />
        </ToolFieldset>
      </Stack>
    </ToolFrame>
  );
}
