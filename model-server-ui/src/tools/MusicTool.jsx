// Make music: a description and a length in, up to 30 seconds of music out (POST /v1/audio/music).
import {useEffect, useState} from "react";
import {Slider, Stack, Textarea} from "@mantine/core";
import {NumberField} from "../components/NumberField.jsx";
import * as client from "../api/model_server_client.js";
import {isFieldRefused} from "../api/error_words.js";
import {AudioResult} from "../components/AudioResult.jsx";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {ModelField, findToolBlock} from "../components/ModelField.jsx";
import {EmptyStage, RunBar, ToolFieldset, ToolFrame} from "../components/ToolFrame.jsx";
import {useModelChoice, useModels} from "../models_context.jsx";
import {useSavedState} from "../saved_fields.js";
import {findTool} from "../tool_routes.js";
import {useRequest} from "../use_request.js";
import {useOpenedEntry, useWorkbench} from "../workbench_context.jsx";

const TOOL = findTool("music");
export const DEFAULT_MAX_SECONDS = 30;   // used when the server's facts for a model do not say

export function MusicTool() {
  const choice = useModelChoice(TOOL.kind);
  const {status} = useModels();
  const {saveResult} = useWorkbench();
  const request = useRequest();
  const [description, setDescription] = useSavedState("music.description", "");
  const [seconds, setSeconds] = useSavedState("music.seconds", 10);
  const [result, setResult] = useState(null);
  const model = choice.selected;
  const maxSeconds = Number(model && model.details ? model.details.max_seconds : 0) || DEFAULT_MAX_SECONDS;   // each music model's own longest piece
  const isValidLength = Number(seconds) >= 1 && Number(seconds) <= maxSeconds;
  useEffect(() => {
    setSeconds((before) => (Number(before) > maxSeconds ? maxSeconds : before));
  }, [maxSeconds]);
  const canRun = !findToolBlock({status, kind: TOOL.kind, choice}) && Boolean(model) && description.trim() !== "" && isValidLength && !choice.switching;

  useOpenedEntry(TOOL.id, (entry) => {
    setDescription(entry.request.description ?? "");
    setSeconds(entry.request.seconds ?? 10);
    setResult({blob: entry.result.blob});
  });

  const run = async () => {
    const blob = await request.run((signal) => client.makeMusic({model: model.id, input: description.trim(), seconds: Number(seconds), signal}));
    if (blob) {
      setResult({blob});
      saveResult({tool: TOOL.id, model: model.id, request: {description: description.trim(), seconds: Number(seconds)}, inputList: [],
                  result: {kind: "audio", mime: "audio/wav", blob}});
    }
  };

  const stage = result
    ? <AudioResult blob={result.blob} title="Music" fileName="music.wav" />
    : <EmptyStage>The music shows here, with a player.</EmptyStage>;

  return (
    <ToolFrame tool={TOOL} onRun={run} stage={stage}
               runBar={<RunBar isRunning={request.isRunning} canRun={canRun} onStop={request.stop} startedAt={request.startedAt}
                               runningText="Making the music" />}>
      <Stack gap="md">
        <ModelField id="music-model" kind={TOOL.kind} choice={choice} />
        <ToolFieldset block={findToolBlock({status, kind: TOOL.kind, choice})}>
        <Textarea id="music-description" name="input" label="Describe the music" autosize minRows={3} maxRows={8} value={description}
                  onChange={(event) => setDescription(event.currentTarget.value)} error={isFieldRefused(request.error, "input")} />
        <div>
          <NumberField id="music-seconds" name="seconds" label={`Length in seconds, up to ${maxSeconds}`} min={1} max={maxSeconds} allowDecimal={false}
                       value={seconds} onChange={setSeconds} error={isFieldRefused(request.error, "seconds")} />
          <Slider mt="sm" min={1} max={maxSeconds} step={1} value={Number(seconds) || 1} onChange={setSeconds} thumbLabel="Length in seconds" />
        </div>
        <ErrorNotice error={request.error} toolName={TOOL.title} modelName={model ? model.id : ""} />
        </ToolFieldset>
      </Stack>
    </ToolFrame>
  );
}
