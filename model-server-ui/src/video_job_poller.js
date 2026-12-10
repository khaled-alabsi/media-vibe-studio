// Waiting for a presenter clip: the server answers at once with a job, and the job is asked about until it is completed or
// failed. `wait` is a seam: the page waits 2 seconds between asks, a test passes a wait that returns at once.
import {ModelServerError} from "./api/model_server_client.js";

export const POLL_INTERVAL_MS = 2000;

// Wait `milliseconds`; stop at once, with an AbortError, when `signal` is aborted.
export function waitWithSignal(milliseconds, signal) {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(new DOMException("The request was stopped.", "AbortError"));
      return;
    }
    const timer = setTimeout(resolve, milliseconds);
    signal?.addEventListener("abort", () => {
      clearTimeout(timer);
      reject(new DOMException("The request was stopped.", "AbortError"));
    }, {once: true});
  });
}

function describeJobError(error) {
  if (!error) {
    return "the server gave no reason";
  }
  return typeof error === "string" ? error : error.message ?? JSON.stringify(error);
}

// The seam of the wait between two asks: a test replaces `wait` with one that returns at once, and puts it back in `finally`.
export const pollSeam = {wait: waitWithSignal, intervalMs: POLL_INTERVAL_MS};

// Ask about job `id` until it is completed; give back the completed job. A failed job throws a ModelServerError that carries the
// server's reason; a stop (an aborted `signal`) throws a ModelServerError of type "stopped".
export async function pollVideoJob(id, {getJob, signal, wait = pollSeam.wait, intervalMs = pollSeam.intervalMs}) {
  try {
    for (;;) {
      const job = await getJob(id, {signal});
      if (job.status === "completed") {
        return job;
      }
      if (job.status === "failed") {
        throw new ModelServerError({status: 500, type: "server_error", message: describeJobError(job.error)});
      }
      await wait(intervalMs, signal);
    }
  } catch (error) {
    if (error && error.name === "AbortError") {
      throw new ModelServerError({status: 0, type: "stopped", message: "The request was stopped."});
    }
    throw error;
  }
}
