// The outline around the thing picked on another tool's picture (a quiz answer, a pie slice), which stays on it as the
// page redraws. It lies in the stage's tool layer, in frame pixels, and takes no pointer.
import React, {useEffect, useId, useRef, useState} from "react";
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

const LEAST_SIZE_SHARE = 0.05;

// The handle at the corner of a picked picture: pulled away from the middle, the picture grows round it and keeps its shape. While it is pulled the page's
// own picture (`element`) is shown larger; the let-go gives `onResize` how many times as large it is.
function SizeHandle({name, findElement, onResize}) {
  const pullRef = useRef(null);      // {element, middle, start}: the picture, its middle on the screen and how far from it the pull began
  const readFactor = (event) => {
    const {middle, start} = pullRef.current;
    return Math.max(LEAST_SIZE_SHARE, Math.hypot(event.clientX - middle.x, event.clientY - middle.y) / start);
  };
  const endPull = () => {
    if (pullRef.current) {
      pullRef.current.element.style.scale = "";
      pullRef.current = null;
    }
  };
  return (
    <div className="size-handle" data-testid="size-handle" title={`Pull to make ${name} larger or smaller`}
         onClick={(event) => event.stopPropagation()} onDoubleClick={(event) => event.stopPropagation()}
         onPointerDown={(event) => {
           event.stopPropagation();
           event.preventDefault();
           const element = findElement();
           if (!element) {
             return;
           }
           event.currentTarget.setPointerCapture(event.pointerId);
           const box = event.currentTarget.parentElement.getBoundingClientRect();
           const middle = {x: box.left + box.width / 2, y: box.top + box.height / 2};
           pullRef.current = {element, middle, start: Math.max(1, Math.hypot(event.clientX - middle.x, event.clientY - middle.y))};
         }}
         onPointerMove={(event) => {
           if (pullRef.current) {
             pullRef.current.element.style.scale = String(readFactor(event));
           }
         }}
         onPointerUp={(event) => {
           if (pullRef.current) {
             const factor = readFactor(event);
             endPull();
             onResize(factor);
           }
         }}
         onPointerCancel={endPull} />
  );
}

// A thing drawn in several parts, each with a box of its own (a side's name, its score), is outlined at the part that was picked (`textField`).
// A thing drawn in pieces of one kind (a share that fills several cells of a memory) is outlined at each of them.
// `onResize`: what a pull of its corner does, for a picture that has a size of its own.
export function PickedOutline({frameRef, field, textField = "", name = "it", onResize = null}) {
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
  ) : (
    <div key={place} className="picked-outline" data-testid="picked-outline" style={box}>
      {onResize && place === 0 && <SizeHandle name={name} onResize={onResize} findElement={() => frameRef.current?.contentDocument?.querySelector(`[data-field="${CSS.escape(field)}"]`)} />}
    </div>
  )));
}
