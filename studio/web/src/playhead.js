// Where the playhead is: the second inside the chosen scene that the live view shows. The live view writes it every
// frame while a scene plays, and only the timeline and the time beside Play read it, so a frame redraws those two and
// not the whole editor.
import {useSyncExternalStore} from "react";

let playheadSecond = 0;
const listenerSet = new Set();

export function setPlayhead(second) {
  if (second !== playheadSecond) {
    playheadSecond = second;
    listenerSet.forEach((listener) => listener());
  }
}

export function usePlayhead() {
  return useSyncExternalStore((listener) => {
    listenerSet.add(listener);
    return () => listenerSet.delete(listener);
  }, () => playheadSecond);
}
