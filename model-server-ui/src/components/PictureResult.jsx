// A picture as a result: shown to fit the stage or at full size, with a PNG download and buttons that carry it on to the next tool.
import {useState} from "react";
import {Button, SegmentedControl} from "@mantine/core";
import {IconDownload, IconScissors, IconTarget, IconVectorBezier2} from "@tabler/icons-react";
import {formatBytes} from "../model_kinds.js";
import {useObjectUrl} from "../use_media.js";
import {useWorkbench} from "../workbench_context.jsx";
import {StagePlate} from "./ToolFrame.jsx";

const CARRY_LIST = [
  {toolId: "cut-out", label: "Cut out", Icon: IconScissors},
  {toolId: "points", label: "Find points", Icon: IconTarget},
  {toolId: "svg", label: "Redraw as SVG", Icon: IconVectorBezier2},
];

export function PictureResult({blob, title = "Picture", fileName = "picture.png", carryList = CARRY_LIST, facts = "", children}) {
  const {carryTo} = useWorkbench();
  const [view, setView] = useState("fit");
  const url = useObjectUrl(blob);
  return (
    <StagePlate title={title} facts={[facts, formatBytes(blob.size), "PNG"].filter(Boolean).join(" · ")}
                actions={<SegmentedControl size="xs" value={view} onChange={setView} aria-label="Picture size"
                                           data={[{value: "fit", label: "Fit"}, {value: "full", label: "Full size"}]} />}>
      <div className={view === "fit" ? "picture-frame picture-fit" : "picture-frame picture-full"}>
        {url && <img src={url} alt={title} />}
      </div>
      <div className="result-actions">
        <Button component="a" href={url} download={fileName} variant="default" leftSection={<IconDownload size={18} />}>
          Download PNG
        </Button>
        {carryList.map(({toolId, label, Icon}) => (
          <Button key={toolId} variant="default" leftSection={<Icon size={18} />}
                  onClick={() => carryTo(toolId, {kind: "picture", blob, name: fileName})}>
            {label}
          </Button>
        ))}
        {children}
      </div>
    </StagePlate>
  );
}
