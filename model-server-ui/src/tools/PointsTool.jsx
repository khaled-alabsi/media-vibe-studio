// Find points: a picture and a sentence in, numbered marks on the places the sentence names out (POST /v1/images/points).
import {useState} from "react";
import {Stack, Text, Textarea} from "@mantine/core";
import * as client from "../api/model_server_client.js";
import {isFieldRefused} from "../api/error_words.js";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {FilePicker, PICTURE_TYPE_LIST} from "../components/FilePicker.jsx";
import {ModelField, findToolBlock} from "../components/ModelField.jsx";
import {EmptyStage, RunBar, StagePlate, ToolFieldset, ToolFrame} from "../components/ToolFrame.jsx";
import {useModelChoice, useModels} from "../models_context.jsx";
import {useSavedState} from "../saved_fields.js";
import {findTool} from "../tool_routes.js";
import {useRequest} from "../use_request.js";
import {useObjectUrl} from "../use_media.js";
import {useCarriedFile, useOpenedEntry, useWorkbench} from "../workbench_context.jsx";

const TOOL = findTool("points");

// The picture with a numbered mark on each point. The marks are drawn in the picture's own pixels (the SVG's viewBox is the
// picture's size), so they stay on their places at any size of the picture.
export function PointsPicture({blob, pointList, selected, onSelect}) {
  const url = useObjectUrl(blob);
  const [size, setSize] = useState(null);
  const radius = size ? Math.max(size.width, size.height) * 0.022 : 0;
  return (
    <div className="points-frame">
      {url && <img src={url} alt="The picture with the marked places"
                   onLoad={(event) => setSize({width: event.currentTarget.naturalWidth, height: event.currentTarget.naturalHeight})} />}
      {size && size.width > 0 && (
        <svg className="points-overlay" viewBox={`0 0 ${size.width} ${size.height}`} aria-hidden="true" focusable="false">
          {pointList.map((point, index) => (
            <g key={index} className="marker" data-selected={index === selected || undefined} onClick={() => onSelect(index)}>
              <circle cx={point.x} cy={point.y} r={index === selected ? radius * 1.35 : radius} />
              <text x={point.x} y={point.y} fontSize={radius * 1.2} textAnchor="middle" dominantBaseline="central">{index + 1}</text>
            </g>
          ))}
        </svg>
      )}
    </div>
  );
}

export function PointsTool() {
  const choice = useModelChoice(TOOL.kind);
  const {status} = useModels();
  const {saveResult} = useWorkbench();
  const request = useRequest();
  const [file, setFile] = useState(null);
  const [prompt, setPrompt] = useSavedState("points.prompt", "");
  const [result, setResult] = useState(null);   // {picture, pointList}
  const [selected, setSelected] = useState(-1);
  const model = choice.selected;
  const canRun = !findToolBlock({status, kind: TOOL.kind, choice}) && Boolean(file) && Boolean(model) && prompt.trim() !== "" && !choice.switching;

  useCarriedFile(TOOL.id, (carried) => setFile(new File([carried.blob], carried.name, {type: carried.blob.type || "image/png"})));
  useOpenedEntry(TOOL.id, (entry) => {
    const input = entry.inputList[0];
    setFile(input ? new File([input.blob], input.name, {type: input.blob.type}) : null);
    setPrompt(entry.request.prompt ?? "");
    setResult({picture: input ? input.blob : null, pointList: entry.result.json.points});
    setSelected(-1);
  });

  const run = async () => {
    const answer = await request.run((signal) => client.findPoints({image: file, prompt: prompt.trim(), model: model.id, signal}));
    if (answer) {
      setResult({picture: file, pointList: answer.points});
      setSelected(-1);
      saveResult({tool: TOOL.id, model: model.id, request: {prompt: prompt.trim()}, inputList: [{field: "image", name: file.name, blob: file}],
                  result: {kind: "points", json: answer}});
    }
  };

  const toggle = (index) => setSelected((before) => (before === index ? -1 : index));
  const stage = result ? (
    <StagePlate title="Marked places" facts={`${result.pointList.length} found`}>
      <PointsPicture blob={result.picture} pointList={result.pointList} selected={selected} onSelect={toggle} />
      {result.pointList.length === 0 ? (
        <Text size="sm">The model found nothing that matches the sentence.</Text>
      ) : (
        <ol className="point-list">
          {result.pointList.map((point, index) => (
            <li key={index}>
              <button type="button" className="point-row" aria-pressed={index === selected} onClick={() => toggle(index)}>
                <span className="point-number">{index + 1}</span>
                <span className="point-label">{point.label || "Point"}</span>
                <span className="point-place">{Math.round(point.x)}, {Math.round(point.y)}</span>
              </button>
            </li>
          ))}
        </ol>
      )}
    </StagePlate>
  ) : <EmptyStage>The picture with its marked places shows here.</EmptyStage>;

  return (
    <ToolFrame tool={TOOL} onRun={run} stage={stage}
               runBar={<RunBar isRunning={request.isRunning} canRun={canRun} onStop={request.stop} startedAt={request.startedAt}
                               runningText="Looking" />}>
      <Stack gap="md">
        <ModelField id="points-model" kind={TOOL.kind} choice={choice} />
        <ToolFieldset block={findToolBlock({status, kind: TOOL.kind, choice})}>
        <FilePicker id="points-file" name="image" label="Picture" noun="picture" file={file} onFile={setFile}
                    acceptList={PICTURE_TYPE_LIST} isPicture />
        <Textarea id="points-prompt" name="prompt" label="What to point at" autosize minRows={2} maxRows={6} value={prompt}
                  onChange={(event) => setPrompt(event.currentTarget.value)} error={isFieldRefused(request.error, "prompt")} />
        <ErrorNotice error={request.error} toolName={TOOL.title} modelName={model ? model.id : ""} />
        </ToolFieldset>
      </Stack>
    </ToolFrame>
  );
}
