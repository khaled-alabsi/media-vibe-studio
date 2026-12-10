// The outline around the thing picked on another tool's picture (a quiz answer, a pie slice), which stays on it as the
// page redraws. It lies in the stage's tool layer, in frame pixels, and takes no pointer.
import React, {useEffect, useState} from "react";

export function PickedOutline({frameRef, field}) {
  const [box, setBox] = useState(null);
  useEffect(() => {
    let request = 0;
    const follow = () => {
      const found = frameRef.current?.contentDocument?.querySelector(`[data-field="${CSS.escape(field)}"]`)?.getBoundingClientRect();
      setBox((old) => {
        if (!found || !found.width) {
          return null;
        }
        const same = old && old.left === found.left && old.top === found.top && old.width === found.width && old.height === found.height;
        return same ? old : {left: found.left, top: found.top, width: found.width, height: found.height};
      });
      request = requestAnimationFrame(follow);   // the page draws, moves and rebuilds on its own clock
    };
    follow();
    return () => cancelAnimationFrame(request);
  }, [frameRef, field]);
  return box && <div className="picked-outline" data-testid="picked-outline" style={box} />;
}
