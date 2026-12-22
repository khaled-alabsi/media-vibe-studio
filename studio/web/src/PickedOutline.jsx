// The outline around the thing picked on another tool's picture (a quiz answer, a pie slice), which stays on it as the
// page redraws. It lies in the stage's tool layer, in frame pixels, and takes no pointer.
import React, {useEffect, useState} from "react";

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
      const found = pieceList.map((element) => element.getBoundingClientRect()).filter(({width}) => width > 0).map(({left, top, width, height}) => ({left, top, width, height}));
      setBoxList((old) => (JSON.stringify(old) === JSON.stringify(found) ? old : found));
      request = requestAnimationFrame(follow);   // the page draws, moves and rebuilds on its own clock
    };
    follow();
    return () => cancelAnimationFrame(request);
  }, [frameRef, field, textField]);
  return boxList.map((box, place) => <div key={place} className="picked-outline" data-testid="picked-outline" style={box} />);
}
