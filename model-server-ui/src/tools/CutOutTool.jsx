// Cut out: a picture in, the same picture with a clear background out (POST /v1/images/background-removal).
import {useState} from "react";
import {Button, Stack} from "@mantine/core";
import {IconDownload} from "@tabler/icons-react";
import * as client from "../api/model_server_client.js";
import {CompareView} from "../components/CompareView.jsx";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {FilePicker, PICTURE_TYPE_LIST} from "../components/FilePicker.jsx";
import {ModelField, findToolBlock} from "../components/ModelField.jsx";
import {EmptyStage, RunBar, StagePlate, ToolFieldset, ToolFrame} from "../components/ToolFrame.jsx";
import {formatBytes} from "../model_kinds.js";
import {useModelChoice, useModels} from "../models_context.jsx";
import {findTool} from "../tool_routes.js";
import {useRequest} from "../use_request.js";
import {useObjectUrl} from "../use_media.js";
import {useCarriedFile, useOpenedEntry, useWorkbench} from "../workbench_context.jsx";

const TOOL = findTool("cut-out");

export function CutOutTool() {
  const choice = useModelChoice(TOOL.kind);
  const {status} = useModels();
  const {saveResult} = useWorkbench();
  const request = useRequest();
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);   // {original, cutOut}
  const model = choice.selected;
  const downloadUrl = useObjectUrl(result ? result.cutOut : null);
  const canRun = !findToolBlock({status, kind: TOOL.kind, choice}) && Boolean(file) && Boolean(model) && !choice.switching;

  useCarriedFile(TOOL.id, (carried) => setFile(new File([carried.blob], carried.name, {type: carried.blob.type || "image/png"})));
  useOpenedEntry(TOOL.id, (entry) => {
    const input = entry.inputList[0];
    setFile(input ? new File([input.blob], input.name, {type: input.blob.type}) : null);
    setResult({original: input ? input.blob : null, cutOut: entry.result.blob});
  });

  const run = async () => {
    const cutOut = await request.run((signal) => client.removeBackground({image: file, model: model.id, signal}));
    if (cutOut) {
      setResult({original: file, cutOut});
      saveResult({tool: TOOL.id, model: model.id, request: {}, inputList: [{field: "image", name: file.name, blob: file}],
                  result: {kind: "picture", mime: "image/png", blob: cutOut}});
    }
  };

  const stage = result ? (
    <StagePlate title="Cut-out" facts={`${formatBytes(result.cutOut.size)} · PNG`}>
      <CompareView beforeBlob={result.original} afterBlob={result.cutOut} />
      <div className="result-actions">
        <Button component="a" href={downloadUrl} download="cut-out.png" variant="default" leftSection={<IconDownload size={18} />}>
          Download PNG
        </Button>
      </div>
    </StagePlate>
  ) : <EmptyStage>The cut-out shows here, beside the original.</EmptyStage>;

  return (
    <ToolFrame tool={TOOL} onRun={run} stage={stage}
               runBar={<RunBar isRunning={request.isRunning} canRun={canRun} onStop={request.stop} startedAt={request.startedAt}
                               runningText="Cutting out" />}>
      <Stack gap="md">
        <ModelField id="cutout-model" kind={TOOL.kind} choice={choice} />
        <ToolFieldset block={findToolBlock({status, kind: TOOL.kind, choice})}>
        <FilePicker id="cutout-file" name="image" label="Picture" noun="picture" file={file} onFile={setFile}
                    acceptList={PICTURE_TYPE_LIST} isPicture />
        <ErrorNotice error={request.error} toolName={TOOL.title} modelName={model ? model.id : ""} />
        </ToolFieldset>
      </Stack>
    </ToolFrame>
  );
}
