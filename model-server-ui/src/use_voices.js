// The voices the server lists, loaded when a tool opens, and the helpers that pick the voices and languages of one engine.
import {useCallback, useEffect, useState} from "react";
import * as client from "./api/model_server_client.js";

export function useVoices() {
  const [state, setState] = useState({voiceList: [], error: null, isLoading: true});
  const reload = useCallback(async () => {
    try {
      setState({voiceList: await client.listVoices(), error: null, isLoading: false});
    } catch (error) {
      setState({voiceList: [], error, isLoading: false});
    }
  }, []);
  useEffect(() => {
    reload();
  }, [reload]);
  return {...state, reload};
}

// Does this voice belong to this engine? A built-in voice names its engine; a saved voice names every engine that can use it.
export function isVoiceOfEngine(voice, engine) {
  return voice.engine === engine || (Array.isArray(voice.engine_list) && voice.engine_list.includes(engine));
}

// Give me the voices of one engine as the groups a dropdown shows: built-in voices, then saved voices.
export function buildVoiceGroups(voiceList, engine) {
  const ofEngine = voiceList.filter((voice) => isVoiceOfEngine(voice, engine));
  const toItem = (voice) => ({value: voice.id, label: voice.label || voice.id});
  return [
    {group: "Built-in voices", items: ofEngine.filter((voice) => voice.kind === "stock").map(toItem)},
    {group: "Saved voices", items: ofEngine.filter((voice) => voice.kind === "saved").map(toItem)},
  ].filter((group) => group.items.length > 0);
}

// Give me the languages an engine speaks, as {value, label}: the languages of its built-in voices, or English when it lists none.
export function buildLanguageList(voiceList, engine) {
  const codeSet = new Set(voiceList.filter((voice) => isVoiceOfEngine(voice, engine) && voice.language).map((voice) => voice.language));
  if (codeSet.size === 0) {
    codeSet.add("en");
  }
  const names = new Intl.DisplayNames(["en"], {type: "language"});
  return [...codeSet].sort().map((code) => ({value: code, label: `${names.of(code) ?? code} (${code})`}));
}
