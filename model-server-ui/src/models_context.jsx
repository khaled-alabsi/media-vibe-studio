// What the page knows about the server's models: the list (with what is in memory now), each model's full record (name,
// licence, size), and the address of the model server. A tool asks for the models of its kind with `useModelChoice`.
import {createContext, useCallback, useContext, useEffect, useMemo, useRef, useState} from "react";
import {useLocalStorage} from "@mantine/hooks";
import * as client from "./api/model_server_client.js";
import {canControlMemory, isUsable, pickModelsOfKind} from "./model_kinds.js";

const ModelsContext = createContext(null);
const NO_ADDRESS = "the address in the settings";

export function ModelsProvider({children}) {
  const [state, setState] = useState({status: "loading", entryList: [], error: null});
  const [recordDict, setRecordDict] = useState({});
  const [serverUrl, setServerUrl] = useState(NO_ADDRESS);
  const asked = useRef(new Set());

  const loadRecords = useCallback(async (entryList) => {
    const missing = entryList.filter((entry) => !asked.current.has(entry.id));
    missing.forEach((entry) => asked.current.add(entry.id));
    const pairList = await Promise.all(missing.map(async (entry) => {
      try {
        return [entry.id, await client.getModel(entry.id)];
      } catch {
        return [entry.id, null];   // an older server has no full record: the list entry is all there is
      }
    }));
    setRecordDict((before) => ({...before, ...Object.fromEntries(pairList.filter(([, record]) => record))}));
  }, []);

  const reload = useCallback(async () => {
    try {
      const entryList = await client.listModels({includeMissing: true});
      setState({status: "ready", entryList, error: null});
      loadRecords(entryList);
    } catch (error) {
      setState((before) => ({...before, status: "failed", error}));
    }
  }, [loadRecords]);

  useEffect(() => {
    reload();
    fetch("./api-config.json")
      .then((response) => (response.ok ? response.json() : null))
      .then((config) => config && config.modelServerUrl && setServerUrl(config.modelServerUrl))
      .catch(() => {});   // no settings file (a plain static server): the address stays unknown and the messages say so
  }, [reload]);

  const modelList = useMemo(
    () => state.entryList.map((entry) => ({...recordDict[entry.id], ...entry})),
    [state.entryList, recordDict],
  );

  const changeLoaded = useCallback(async (id, {loaded, keepOthers = false}) => {
    const reply = await client.setModelLoaded(id, {loaded, keepOthers});
    await reload();
    return reply;
  }, [reload]);

  const value = useMemo(
    () => ({modelList, status: state.status, error: state.error, serverUrl, reload, changeLoaded}),
    [modelList, state.status, state.error, serverUrl, reload, changeLoaded],
  );
  return <ModelsContext.Provider value={value}>{children}</ModelsContext.Provider>;
}

export function useModels() {
  const value = useContext(ModelsContext);
  if (!value) {
    throw new Error("useModels needs a ModelsProvider above it.");
  }
  return value;
}

export const MEMORY_SWAP = "swap";
export const MEMORY_KEEP = "keep";

// The memory choice of one kind of model ("swap" or "keep"), kept in this browser.
export function useMemoryChoice(kind) {
  return useLocalStorage({key: `msui.memory.${kind}`, defaultValue: MEMORY_SWAP, getInitialValueInEffect: false});
}

// The models of one kind, the one the tool uses now, and the memory choice ("Swap" or "Keep both loaded"). Choosing another
// model asks the server to load it (and, with Swap, to free the others of its kind first); `switching` names the model
// being loaded so the tool can say so and hold its Run button.
export function useModelChoice(kind) {
  const {modelList, changeLoaded, status} = useModels();
  const [storedId, setStoredId] = useLocalStorage({key: `msui.model.${kind}`, defaultValue: "", getInitialValueInEffect: false});
  const [memoryChoice, setMemoryChoice] = useMemoryChoice(kind);
  const [switching, setSwitching] = useState(null);
  const [switchError, setSwitchError] = useState(null);

  const kindList = useMemo(() => pickModelsOfKind(modelList, kind), [modelList, kind]);
  const usableList = kindList.filter(isUsable);   // installed, and able to run on this machine
  const selected = usableList.find((model) => model.id === storedId)
    ?? usableList.find((model) => model.loaded === true) ?? usableList[0] ?? null;

  const choose = useCallback(async (id) => {
    setStoredId(id);
    setSwitchError(null);
    const model = kindList.find((entry) => entry.id === id);
    if (!model || !canControlMemory(model)) {
      return;
    }
    setSwitching(model);
    try {
      await changeLoaded(id, {loaded: true, keepOthers: memoryChoice === MEMORY_KEEP});
    } catch (error) {
      setSwitchError(error);
    } finally {
      setSwitching(null);
    }
  }, [kindList, changeLoaded, memoryChoice, setStoredId]);

  return {kindList, usableList, selected, choose, memoryChoice, setMemoryChoice, switching, switchError, isReady: status === "ready"};
}
