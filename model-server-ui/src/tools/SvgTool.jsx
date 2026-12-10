// Redraw as SVG: a picture in, an SVG drawing out that can be edited (POST /v1/images/svg). It takes 1 to 2.5 minutes.
import {useEffect, useMemo, useRef, useState} from "react";
import {Accordion, ActionIcon, Button, Code, CopyButton, Stack, Text} from "@mantine/core";
import {IconCheck, IconCopy, IconDownload} from "@tabler/icons-react";
import * as client from "../api/model_server_client.js";
import {ErrorNotice} from "../components/ErrorNotice.jsx";
import {FilePicker, PICTURE_TYPE_LIST} from "../components/FilePicker.jsx";
import {ModelField, findToolBlock} from "../components/ModelField.jsx";
import {EmptyStage, RunBar, StagePlate, ToolFieldset, ToolFrame} from "../components/ToolFrame.jsx";
import {formatBytes} from "../model_kinds.js";
import {useModelChoice, useModels} from "../models_context.jsx";
import {findSvgParts} from "../svg_parts.js";
import {findTool} from "../tool_routes.js";
import {useRequest} from "../use_request.js";
import {useObjectUrl} from "../use_media.js";
import {useCarriedFile, useOpenedEntry, useWorkbench} from "../workbench_context.jsx";

const TOOL = findTool("svg");

function SvgDrawing({svg}) {
  const [active, setActive] = useState(-1);
  const viewRef = useRef(null);
  const downloadUrl = useObjectUrl(useMemo(() => new Blob([svg], {type: "image/svg+xml"}), [svg]));
  const {markup, partList} = useMemo(() => findSvgParts(svg), [svg]);

  useEffect(() => {
    const view = viewRef.current;
    view.querySelectorAll("[data-active]").forEach((element) => element.removeAttribute("data-active"));
    if (active >= 0) {
      view.querySelector(`[data-part="${active}"]`)?.setAttribute("data-active", "true");
    }
  }, [active, markup]);

  return (
    <StagePlate title="SVG drawing" facts={`${formatBytes(svg.length)} · ${partList.length} parts`}>
      <div className="svg-view" ref={viewRef} aria-label="The SVG drawing" role="img" dangerouslySetInnerHTML={{__html: markup}} />
      <div className="result-actions">
        <Button component="a" href={downloadUrl} download="drawing.svg" variant="default" leftSection={<IconDownload size={18} />}>
          Download .svg
        </Button>
      </div>
      {partList.length > 0 && (
        <div>
          <Text component="h3" fw={600} size="sm" mt="md" mb={6}>Parts of the drawing</Text>
          <ul className="part-list">
            {partList.map((part) => (
              <li key={part.number}>
                <button type="button" className="part-row" aria-pressed={part.number === active}
                        onClick={() => setActive((before) => (before === part.number ? -1 : part.number))}>
                  <span>{part.label}</span>
                  <span className="part-tag">{part.tag}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      <Accordion variant="default" mt="md" className="more-settings">
        <Accordion.Item value="source">
          <Accordion.Control>Source of the drawing</Accordion.Control>
          <Accordion.Panel>
            <div className="source-block">
              <CopyButton value={svg}>
                {({copied, copy}) => (
                  <ActionIcon variant="default" size={32} onClick={copy} aria-label="Copy the source" className="source-copy">
                    {copied ? <IconCheck size={16} /> : <IconCopy size={16} />}
                  </ActionIcon>
                )}
              </CopyButton>
              <Code block className="source-code">{svg}</Code>
            </div>
          </Accordion.Panel>
        </Accordion.Item>
      </Accordion>
    </StagePlate>
  );
}

export function SvgTool() {
  const choice = useModelChoice(TOOL.kind);
  const {status} = useModels();
  const {saveResult} = useWorkbench();
  const request = useRequest();
  const [file, setFile] = useState(null);
  const [svg, setSvg] = useState("");
  const model = choice.selected;
  const canRun = !findToolBlock({status, kind: TOOL.kind, choice}) && Boolean(file) && Boolean(model) && !choice.switching;

  useCarriedFile(TOOL.id, (carried) => setFile(new File([carried.blob], carried.name, {type: carried.blob.type || "image/png"})));
  useOpenedEntry(TOOL.id, (entry) => {
    const input = entry.inputList[0];
    setFile(input ? new File([input.blob], input.name, {type: input.blob.type}) : null);
    setSvg(entry.result.text);
  });

  const run = async () => {
    const answer = await request.run((signal) => client.drawSvg({image: file, model: model.id, signal}));
    if (answer) {
      setSvg(answer.svg);
      saveResult({tool: TOOL.id, model: model.id, request: {}, inputList: [{field: "image", name: file.name, blob: file}],
                  result: {kind: "svg", mime: "image/svg+xml", text: answer.svg}});
    }
  };

  return (
    <ToolFrame tool={TOOL} onRun={run} stage={svg ? <SvgDrawing svg={svg} /> : <EmptyStage>The SVG drawing shows here. It takes 1 to 2.5 minutes.</EmptyStage>}
               runBar={<RunBar isRunning={request.isRunning} canRun={canRun} onStop={request.stop} startedAt={request.startedAt}
                               runningText="Redrawing the picture" note="It takes 1 to 2.5 minutes." />}>
      <Stack gap="md">
        <ModelField id="svg-model" kind={TOOL.kind} choice={choice} />
        <ToolFieldset block={findToolBlock({status, kind: TOOL.kind, choice})}>
        <FilePicker id="svg-file" name="image" label="Picture" noun="picture" file={file} onFile={setFile}
                    acceptList={PICTURE_TYPE_LIST} isPicture />
        <ErrorNotice error={request.error} toolName={TOOL.title} modelName={model ? model.id : ""} />
        </ToolFieldset>
      </Stack>
    </ToolFrame>
  );
}
