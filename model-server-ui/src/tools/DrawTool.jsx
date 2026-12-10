// Draw a picture: a description in, a square PNG picture out (POST /v1/images/generations).
import {useState} from "react";
import {SegmentedControl, Stack, Textarea} from "@mantine/core";
import {NumberField} from "../components/NumberField.jsx";
import * as client from "../api/model_server_client.js";
import {isFieldRefused} from "../api/error_words.js";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {ModelField, findToolBlock} from "../components/ModelField.jsx";
import {MoreSettings} from "../components/MoreSettings.jsx";
import {PictureResult} from "../components/PictureResult.jsx";
import {EmptyStage, RunBar, ToolFieldset, ToolFrame} from "../components/ToolFrame.jsx";
import {useModelChoice, useModels} from "../models_context.jsx";
import {useSavedForm} from "../saved_fields.js";
import {findTool} from "../tool_routes.js";
import {useRequest} from "../use_request.js";
import {useOpenedEntry, useWorkbench} from "../workbench_context.jsx";

const TOOL = findTool("draw");
const SIZE_LIST = ["512", "768", "1024"];

export function DrawTool() {
  const choice = useModelChoice(TOOL.kind);
  const {status} = useModels();
  const {saveResult} = useWorkbench();
  const request = useRequest();
  const [form, setForm] = useSavedForm("form.draw", {prompt: "", side: "1024", seed: "", steps: "", guidance: ""});
  const [result, setResult] = useState(null);
  const change = (field, value) => setForm((before) => ({...before, [field]: value}));
  const model = choice.selected;
  const details = model && model.details ? model.details : {};
  const canRun = !findToolBlock({status, kind: TOOL.kind, choice}) && Boolean(model) && form.prompt.trim() !== "" && !choice.switching;

  useOpenedEntry(TOOL.id, (entry) => {
    setForm((before) => ({...before, ...entry.request}));
    setResult({blob: entry.result.blob});
  });

  const run = async () => {
    const blob = await request.run((signal) => client.drawPicture({
      model: model.id, prompt: form.prompt.trim(), size: `${form.side}x${form.side}`, seed: form.seed, steps: form.steps,
      guidance: form.guidance, signal,
    }));
    if (blob) {
      setResult({blob});
      saveResult({tool: TOOL.id, model: model.id, request: {...form, prompt: form.prompt.trim()}, inputList: [],
                  result: {kind: "picture", mime: "image/png", blob}});
    }
  };

  const stage = result
    ? <PictureResult blob={result.blob} title="Drawn picture" fileName="drawn-picture.png" />
    : <EmptyStage>The picture shows here.</EmptyStage>;

  return (
    <ToolFrame tool={TOOL} onRun={run} stage={stage}
               runBar={<RunBar isRunning={request.isRunning} canRun={canRun} onStop={request.stop} startedAt={request.startedAt}
                               runningText="Drawing" />}>
      <Stack gap="md">
        <ModelField id="draw-model" kind={TOOL.kind} choice={choice} />
        <ToolFieldset block={findToolBlock({status, kind: TOOL.kind, choice})}>
        <Textarea id="draw-prompt" name="prompt" label="Describe the picture" autosize minRows={4} maxRows={10} value={form.prompt}
                  onChange={(event) => change("prompt", event.currentTarget.value)} error={isFieldRefused(request.error, "prompt")} />
        <div>
          <span className="field-label" id="draw-size-label">Side of the square picture, in pixels</span>
          <SegmentedControl fullWidth data={SIZE_LIST} value={form.side} onChange={(value) => change("side", value)}
                            aria-labelledby="draw-size-label" classNames={{label: "mono-label"}} />
        </div>
        <MoreSettings>
          <NumberField id="draw-seed" name="seed" label="Seed" allowDecimal={false} hasSteps={false} value={form.seed}
                       onChange={(value) => change("seed", value)} error={isFieldRefused(request.error, "seed")} />
          <NumberField id="draw-steps" name="steps" label="Steps" min={1} allowDecimal={false} value={form.steps}
                       placeholder={details.steps ? `${details.steps} (the model's own)` : ""} onChange={(value) => change("steps", value)}
                       error={isFieldRefused(request.error, "steps")} />
          <NumberField id="draw-guidance" name="guidance" label="Guidance" min={0} step={0.1} decimalScale={2} value={form.guidance}
                       placeholder={details.guidance !== undefined ? `${details.guidance} (the model's own)` : ""}
                       onChange={(value) => change("guidance", value)} error={isFieldRefused(request.error, "guidance")} />
        </MoreSettings>
        <ErrorNotice error={request.error} toolName={TOOL.title} modelName={model ? model.id : ""} />
        </ToolFieldset>
      </Stack>
    </ToolFrame>
  );
}
