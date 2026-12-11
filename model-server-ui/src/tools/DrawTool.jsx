// Draw a picture: a description in, a square PNG picture out (POST /v1/images/generations). A model that takes reference
// pictures (klein, Ideogram) also gets up to four pictures to keep a person, thing or look from (POST /v1/images/edits). A
// model whose edit keeps the size of the first picture (Ideogram) also offers that size, and uses it until one is chosen.
import {useState} from "react";
import {SegmentedControl, Stack, Textarea} from "@mantine/core";
import {NumberField} from "../components/NumberField.jsx";
import * as client from "../api/model_server_client.js";
import {isFieldRefused} from "../api/error_words.js";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {ModelField, findToolBlock} from "../components/ModelField.jsx";
import {MoreSettings} from "../components/MoreSettings.jsx";
import {PictureResult} from "../components/PictureResult.jsx";
import {ReferencePictures} from "../components/ReferencePictures.jsx";
import {EmptyStage, RunBar, ToolFieldset, ToolFrame} from "../components/ToolFrame.jsx";
import {useModelChoice, useModels} from "../models_context.jsx";
import {useSavedForm} from "../saved_fields.js";
import {findTool} from "../tool_routes.js";
import {useRequest} from "../use_request.js";
import {useOpenedEntry, useWorkbench} from "../workbench_context.jsx";

const TOOL = findTool("draw");
const SIZE_LIST = ["512", "768", "1024"];
const DEFAULT_SIDE = "1024";
const SAME_SIZE = "same";   // the edit's size is left out, so the model gives the size of the first reference picture

export function DrawTool() {
  const choice = useModelChoice(TOOL.kind);
  const {status} = useModels();
  const {saveResult} = useWorkbench();
  const request = useRequest();
  const [form, setForm] = useSavedForm("form.draw", {prompt: "", side: "", seed: "", steps: "", guidance: ""});
  const [result, setResult] = useState(null);
  const change = (field, value) => setForm((before) => ({...before, [field]: value}));
  const model = choice.selected;
  const details = model && model.details ? model.details : {};
  const takesPictures = details.takes_reference_pictures === true;
  // pictures stay chosen when the model changes, and go with the drawing only to a model that takes them
  const [pictureList, setPictureList] = useState([]);
  const sentPictureList = takesPictures ? pictureList : [];
  // the side chosen, or the one a model without a choice uses: the first picture's size when the edit keeps it, else 1024
  const followsPictureSize = details.follows_reference_size === true && sentPictureList.length > 0;
  const sizeList = followsPictureSize ? [{value: SAME_SIZE, label: "Like picture 1"}, ...SIZE_LIST] : SIZE_LIST;
  const isChosenSideOffered = form.side === SAME_SIZE ? followsPictureSize : SIZE_LIST.includes(form.side);
  const side = isChosenSideOffered ? form.side : (followsPictureSize ? SAME_SIZE : DEFAULT_SIDE);
  const canRun = !findToolBlock({status, kind: TOOL.kind, choice}) && Boolean(model) && form.prompt.trim() !== "" && !choice.switching;

  useOpenedEntry(TOOL.id, (entry) => {
    setForm((before) => ({...before, ...entry.request}));
    setPictureList((entry.inputList ?? []).map((input) => new File([input.blob], input.name, {type: input.blob.type})));
    setResult({blob: entry.result.blob});
  });

  const run = async () => {
    const fields = {model: model.id, prompt: form.prompt.trim(), size: side === SAME_SIZE ? "" : `${side}x${side}`,
                    seed: form.seed, steps: form.steps, guidance: form.guidance};
    const blob = await request.run((signal) => (sentPictureList.length > 0
      ? client.drawFromPictures({...fields, pictureList: sentPictureList, signal})
      : client.drawPicture({...fields, signal})));
    if (blob) {
      setResult({blob});
      saveResult({tool: TOOL.id, model: model.id, request: {...form, side, prompt: form.prompt.trim()},
                  inputList: sentPictureList.map((picture) => ({field: "image[]", name: picture.name, blob: picture})),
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
        {takesPictures && (
          <ReferencePictures id="draw-references" pictureList={pictureList} onChange={setPictureList}
                             most={client.MAX_REFERENCE_PICTURES} />
        )}
        <div>
          <span className="field-label" id="draw-size-label">Side of the square picture, in pixels</span>
          <SegmentedControl fullWidth data={sizeList} value={side} onChange={(value) => change("side", value)}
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
