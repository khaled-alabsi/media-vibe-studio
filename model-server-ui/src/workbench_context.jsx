// What the tools share: which tool is open, a file one tool hands to another ("Cut out" on a drawn picture), the history of
// results, and a history entry opened again in its tool.
import {createContext, useCallback, useContext, useEffect, useMemo, useRef, useState} from "react";
import {historyStore} from "./history_store.js";
import {buildHash, findTool, readToolIdFromHash} from "./tool_routes.js";

const WorkbenchContext = createContext(null);

export function WorkbenchProvider({children, store = historyStore}) {
  const [toolId, setToolId] = useState(() => readToolIdFromHash(window.location.hash));
  const [carried, setCarried] = useState(null);       // {toolId, kind, blob, name}: a file waiting for its tool
  const [opened, setOpened] = useState(null);         // {toolId, entry}: a history entry waiting for its tool
  const [entryList, setEntryList] = useState([]);
  const [historyError, setHistoryError] = useState(null);

  useEffect(() => {
    const follow = () => setToolId(readToolIdFromHash(window.location.hash));
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, []);

  const openTool = useCallback((id) => {
    window.location.hash = buildHash(id);
    setToolId(id);
  }, []);

  const refreshHistory = useCallback(async () => {
    try {
      setEntryList(await store.listEntries());
      setHistoryError(null);
    } catch (error) {
      setHistoryError(error);
    }
  }, [store]);

  useEffect(() => {
    refreshHistory();
  }, [refreshHistory]);

  const saveResult = useCallback(async (entry) => {
    try {
      await store.addEntry(entry);
      await refreshHistory();
    } catch (error) {
      setHistoryError(error);   // the result still shows; only the history could not keep it
    }
  }, [store, refreshHistory]);

  const removeEntry = useCallback(async (id) => {
    await store.deleteEntry(id);
    await refreshHistory();
  }, [store, refreshHistory]);

  const clearHistory = useCallback(async () => {
    await store.clearEntries();
    await refreshHistory();
  }, [store, refreshHistory]);

  const carryTo = useCallback((targetToolId, file) => {
    setCarried({toolId: targetToolId, ...file});
    openTool(targetToolId);
  }, [openTool]);

  const openEntry = useCallback((entry) => {
    setOpened({toolId: entry.tool, entry});
    openTool(entry.tool);
  }, [openTool]);

  const value = useMemo(() => ({
    toolId, tool: findTool(toolId), openTool, carried, setCarried, carryTo, opened, setOpened, openEntry,
    entryList, historyError, saveResult, removeEntry, clearHistory,
  }), [toolId, openTool, carried, carryTo, opened, openEntry, entryList, historyError, saveResult, removeEntry, clearHistory]);
  return <WorkbenchContext.Provider value={value}>{children}</WorkbenchContext.Provider>;
}

export function useWorkbench() {
  const value = useContext(WorkbenchContext);
  if (!value) {
    throw new Error("useWorkbench needs a WorkbenchProvider above it.");
  }
  return value;
}

// The file another tool handed to this one, taken once: `onFile(file)` runs with {kind, blob, name} and the hand-over ends.
export function useCarriedFile(toolId, onFile) {
  const {carried, setCarried} = useWorkbench();
  const callback = useRef(onFile);
  callback.current = onFile;
  useEffect(() => {
    if (carried && carried.toolId === toolId) {
      callback.current(carried);
      setCarried(null);
    }
  }, [carried, toolId, setCarried]);
}

// The history entry opened in this tool, taken once: `onEntry(entry)` runs and the hand-over ends.
export function useOpenedEntry(toolId, onEntry) {
  const {opened, setOpened} = useWorkbench();
  const callback = useRef(onEntry);
  callback.current = onEntry;
  useEffect(() => {
    if (opened && opened.toolId === toolId) {
      callback.current(opened.entry);
      setOpened(null);
    }
  }, [opened, toolId, setOpened]);
}
