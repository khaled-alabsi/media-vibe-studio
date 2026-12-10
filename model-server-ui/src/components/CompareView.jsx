// The original picture and the cut-out on one frame: a slider moves the dividing line. The cut-out stands on a checkerboard of two
// greys so its clear parts can be seen.
import {useState} from "react";
import {Slider} from "@mantine/core";
import {useObjectUrl} from "../use_media.js";

const CHECK_SIZE = 16;

export function Checkerboard() {
  return (
    <svg className="checkerboard" aria-hidden="true" focusable="false">
      <defs>
        <pattern id="checker-pattern" width={CHECK_SIZE * 2} height={CHECK_SIZE * 2} patternUnits="userSpaceOnUse">
          <rect width={CHECK_SIZE * 2} height={CHECK_SIZE * 2} className="checker-a" />
          <rect width={CHECK_SIZE} height={CHECK_SIZE} className="checker-b" />
          <rect x={CHECK_SIZE} y={CHECK_SIZE} width={CHECK_SIZE} height={CHECK_SIZE} className="checker-b" />
        </pattern>
      </defs>
      <rect width="100%" height="100%" fill="url(#checker-pattern)" />
    </svg>
  );
}

export function CompareView({beforeBlob, afterBlob}) {
  const [position, setPosition] = useState(50);
  const beforeUrl = useObjectUrl(beforeBlob);
  const afterUrl = useObjectUrl(afterBlob);
  return (
    <div className="compare">
      <div className="compare-frame">
        <Checkerboard />
        {afterUrl && <img className="compare-after" src={afterUrl} alt="The picture without its background" />}
        {beforeUrl && (
          <img className="compare-before" src={beforeUrl} alt="The original picture" style={{clipPath: `inset(0 ${100 - position}% 0 0)`}} />
        )}
      </div>
      <Slider min={0} max={100} step={1} value={position} onChange={setPosition} label={null}
              thumbLabel="Dividing line between the original picture and the cut-out" />
    </div>
  );
}
