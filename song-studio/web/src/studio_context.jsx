// What every screen shares: what one can start from (the library), the songs and videos in work, the drafts, and where the person was last.
// A draft is written to the server a moment after the last keystroke, so the phone and the computer show the same one.
import {createContext, useCallback, useContext, useEffect, useMemo, useRef, useState} from "react";
import * as client from "./studio_client.js";

const LOOK_EVERY_MS = 3000;           // while something is being made
const IDLE_LOOK_EVERY_MS = 20000;
const WRITE_AFTER_MS = 600;
const PLACE_DRAFT = "place";          // the draft that holds the open screen and what is picked on it
const FIRST_PLACE = {screen: "song", sourceId: null, songId: null, templateId: null, shapes: ["tall"]};

const StudioContext = createContext(null);
export const useStudio = () => useContext(StudioContext);
export const isOpen = (item) => item.status === "waiting" || item.status === "working";

export function StudioProvider({children}) {
  const [library, setLibrary] = useState(null);
  const [work, setWork] = useState({songs: [], videos: [], now: 0});
  const [draftDict, setDraftDict] = useState(null);
  const [problem, setProblem] = useState("");
  const timerDict = useRef({});
  const waitingDict = useRef({});
  const writingDict = useRef({});     // the last write of each draft, as a promise

  // Runs what a button asks for; a failure becomes the sentence at the top of the page
  const attempt = useCallback(async (action) => {
    try {
      const result = await action();
      setProblem("");
      return result;
    } catch (failure) {
      setProblem(failure.message);
      return null;
    }
  }, []);
  const refreshLibrary = useCallback(() => attempt(async () => setLibrary(await client.readLibrary())), [attempt]);
  const refreshWork = useCallback(() => attempt(async () => setWork(await client.readWork())), [attempt]);

  useEffect(() => {
    attempt(async () => {
      const [firstLibrary, firstWork, firstDraftDict] = await Promise.all([client.readLibrary(), client.readWork(), client.readDrafts()]);
      setLibrary(firstLibrary);
      setWork(firstWork);
      setDraftDict(firstDraftDict);
    });
  }, [attempt]);

  const isBusy = [...work.songs, ...work.videos].some(isOpen);
  useEffect(() => {
    const look = () => document.visibilityState === "visible" && refreshWork();
    const timer = setInterval(look, isBusy ? LOOK_EVERY_MS : IDLE_LOOK_EVERY_MS);
    document.addEventListener("visibilitychange", look);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", look);
    };
  }, [isBusy, refreshWork]);

  const flushDraft = useCallback((id) => {
    clearTimeout(timerDict.current[id]);
    const draft = waitingDict.current[id];
    delete waitingDict.current[id];
    if (draft !== undefined) writingDict.current[id] = attempt(() => client.writeDraft(id, draft));
  }, [attempt]);
  const changeDraft = useCallback((id, draft) => {
    setDraftDict((before) => ({...before, [id]: draft}));
    waitingDict.current[id] = draft;
    clearTimeout(timerDict.current[id]);
    timerDict.current[id] = setTimeout(() => flushDraft(id), WRITE_AFTER_MS);
  }, [flushDraft]);
  const dropDraft = useCallback((id) => {
    clearTimeout(timerDict.current[id]);
    delete waitingDict.current[id];
    setDraftDict(({[id]: _, ...rest}) => rest);
    // after the write that is still on its way, which would bring the draft back
    Promise.resolve(writingDict.current[id]).then(() => attempt(() => client.deleteItem("drafts", id)));
  }, [attempt]);
  // A phone that switches to another app may never run the timer
  useEffect(() => {
    const flushAll = () => document.visibilityState === "hidden" && Object.keys(waitingDict.current).forEach(flushDraft);
    document.addEventListener("visibilitychange", flushAll);
    return () => document.removeEventListener("visibilitychange", flushAll);
  }, [flushDraft]);

  // A tap while the page still loads waits here, and is laid over the kept place once that is read: neither the tap nor what was picked before is lost
  const [earlyChange, setEarlyChange] = useState(null);
  const place = useMemo(() => ({...FIRST_PLACE, ...draftDict?.[PLACE_DRAFT], ...earlyChange}), [draftDict, earlyChange]);
  const go = useCallback((change) => {
    if (draftDict) changeDraft(PLACE_DRAFT, {...place, ...change});
    else setEarlyChange((before) => ({...before, ...change}));
  }, [changeDraft, draftDict, place]);
  useEffect(() => {
    if (!draftDict || !earlyChange) return;
    changeDraft(PLACE_DRAFT, place);
    setEarlyChange(null);
  }, [changeDraft, draftDict, earlyChange, place]);

  const value = {library, work, draftDict, place, go, problem, setProblem, attempt, refreshLibrary, refreshWork, changeDraft, dropDraft};
  return <StudioContext.Provider value={value}>{children}</StudioContext.Provider>;
}
