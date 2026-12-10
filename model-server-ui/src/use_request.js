// One request at a time for a tool: `run(task)` starts it with an AbortSignal, `stop()` ends it, and the hook keeps whether
// it runs and the error it ended with.
import {useCallback, useEffect, useRef, useState} from "react";
import {ModelServerError} from "./api/model_server_client.js";

export function useRequest() {
  const [state, setState] = useState({isRunning: false, error: null, startedAt: null});
  const controllerRef = useRef(null);

  useEffect(() => () => controllerRef.current?.abort(), []);

  // Run `task(signal)`; give back what it returns, or `undefined` when it failed or was stopped (the error is in `error`).
  const run = useCallback(async (task) => {
    controllerRef.current?.abort();
    const controller = new AbortController();
    controllerRef.current = controller;
    setState({isRunning: true, error: null, startedAt: Date.now()});
    try {
      const result = await task(controller.signal);
      if (controllerRef.current === controller) {
        setState({isRunning: false, error: null, startedAt: null});
      }
      return result;
    } catch (error) {
      if (controllerRef.current === controller) {
        const known = error instanceof ModelServerError
          ? error
          : new ModelServerError({status: 0, type: controller.signal.aborted ? "stopped" : "unreachable", message: String(error && error.message)});
        setState({isRunning: false, error: known, startedAt: null});
      }
      return undefined;
    }
  }, []);

  const stop = useCallback(() => controllerRef.current?.abort(), []);
  const clearError = useCallback(() => setState((before) => ({...before, error: null})), []);
  return {...state, run, stop, clearError};
}

// How many seconds a running request has gone on, counted up once a second while `startedAt` is set.
export function useElapsedSeconds(startedAt, now = Date.now) {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    if (!startedAt) {
      setSeconds(0);
      return undefined;
    }
    setSeconds(Math.floor((now() - startedAt) / 1000));
    const timer = setInterval(() => setSeconds(Math.floor((now() - startedAt) / 1000)), 1000);
    return () => clearInterval(timer);
  }, [startedAt, now]);
  return seconds;
}
