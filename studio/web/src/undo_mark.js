// How a Remove button tells the editor that the change it is about to make can be taken back. The editor offers
// `markUndo(label)` to every part of the page below it; a button calls it with the words the notice shows ("Animation
// removed") right before it changes the scene, and the editor then keeps the project as it was.
import {createContext, useContext} from "react";

export const UndoMarkContext = createContext(() => {});   // outside the editor a mark does nothing

// Give me the function a Remove button calls, with the notice's words, right before its change.
export function useUndoMark() {
  return useContext(UndoMarkContext);
}
