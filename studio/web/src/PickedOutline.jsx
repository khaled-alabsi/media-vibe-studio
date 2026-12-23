// The outline around the thing picked on another tool's picture (a quiz answer, a pie slice), which stays on it as the
// page redraws. It lies in the stage's tool layer, in frame pixels, and takes no pointer.
import React, {useEffect, useId, useState} from "react";
import {describeOutline} from "./outline_shape.js";

const THICK_LINE_PX = 16;          // a line thicker than this is a band: it is lit along its sides, never over it

// A line as thick as a band (a flow between two boxes) is lit along its two sides alone: a light over it covered the names that stand on it.
function ThickLineOutline({box}) {
  const maskId = useId();
  const line = {d: box.shape, transform: box.transform || undefined};
  return (
    <svg className="picked-shape is-band" data-testid="picked-outline" aria-hidden="true">
      <mask id={maskId} maskUnits="userSpaceOnUse" x="-10000" y="-10000" width="30000" height="30000">
        <rect className="band-outside" x="-10000" y="-10000" width="30000" height="30000" />
        <path className="band-inside" {...line} style={{strokeWidth: box.lineWidth}} />
      </mask>
      <g mask={`url(#${maskId})`}><path {...line} style={{strokeWidth: `calc(${box.lineWidth}px + 8px * var(--inverse-scale))`}} /></g>
    </svg>
  );
}

// A thing drawn in several parts, each with a box of its own (a side's name, its score), is outlined at the part that was picked (`textField`).
// A thing drawn in pieces of one kind (a share that fills several cells of a memory) is outlined at each of them.
export function PickedOutline({frameRef, field, textField = ""}) {
  const [boxList, setBoxList] = useState([]);
  useEffect(() => {
    let request = 0;
    const follow = () => {
      const pageDocument = frameRef.current?.contentDocument;
      const partSelector = `[data-field="${CSS.escape(field)}"]`;
      const first = pageDocument?.querySelector(`${partSelector}[data-field-text="${CSS.escape(textField)}"]`) ?? pageDocument?.querySelector(partSelector);
      const sayKind = (element) => [element.tagName, element.getAttribute("class"), element.dataset.fieldText].join(" ");
      const pieceList = first ? [...pageDocument.querySelectorAll(partSelector)].filter((element) => sayKind(element) === sayKind(first)) : [];
      const found = pieceList.filter((element) => element.getBoundingClientRect().width > 0).map(describeOutline);
      setBoxList((old) => (JSON.stringify(old) === JSON.stringify(found) ? old : found));
      request = requestAnimationFrame(follow);   // the page draws, moves and rebuilds on its own clock
    };
    follow();
    return () => cancelAnimationFrame(request);
  }, [frameRef, field, textField]);
  return boxList.map((box, place) => (box.lineWidth > THICK_LINE_PX ? <ThickLineOutline key={place} box={box} /> : box.shape ? (
    <svg key={place} className={`picked-shape${box.lightWidth > 0 ? " is-line" : ""}`} data-testid="picked-outline" aria-hidden="true">
      <path d={box.shape} transform={box.transform || undefined}
            style={{strokeWidth: box.lightWidth > 0 ? box.lightWidth : `calc(4px * var(--inverse-scale) / ${box.drawnScale ?? 1})`}} />
    </svg>
  ) : <div key={place} className="picked-outline" data-testid="picked-outline" style={box} />));
}
