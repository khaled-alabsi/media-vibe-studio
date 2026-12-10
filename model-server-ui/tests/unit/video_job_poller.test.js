import {describe, expect, it, vi} from "vitest";
import {ModelServerError} from "../../src/api/model_server_client.js";
import {pollVideoJob, waitWithSignal} from "../../src/video_job_poller.js";

const noWait = () => Promise.resolve();

describe("waiting for a presenter clip", () => {
  it("asks again after the interval until the job is completed", async () => {
    const answers = ["in_progress", "in_progress", "completed"];
    const getJob = vi.fn(async () => ({id: "v1", status: answers.shift()}));
    const wait = vi.fn(noWait);
    const job = await pollVideoJob("v1", {getJob, wait, intervalMs: 2000});
    expect(job.status).toBe("completed");
    expect(getJob).toHaveBeenCalledTimes(3);
    expect(wait.mock.calls.map((call) => call[0])).toEqual([2000, 2000]);
  });

  it("throws the server's reason when the job failed, whether it is a text or an object", async () => {
    for (const [error, message] of [["out of memory", "out of memory"], [{message: "no face found"}, "no face found"], [undefined, "the server gave no reason"]]) {
      const caught = await pollVideoJob("v1", {getJob: async () => ({status: "failed", error}), wait: noWait}).catch((found) => found);
      expect(caught).toBeInstanceOf(ModelServerError);
      expect([caught.status, caught.message]).toEqual([500, message]);
    }
  });

  it("ends with a stopped error when the wait is aborted", async () => {
    const controller = new AbortController();
    const getJob = async () => ({status: "in_progress"});
    const waiting = pollVideoJob("v1", {getJob, signal: controller.signal, intervalMs: 60000});
    controller.abort();
    const error = await waiting.catch((found) => found);
    expect(error.type).toBe("stopped");
  });

  it("waits the time it is given and stops at once on an aborted signal", async () => {
    vi.useFakeTimers();
    const done = vi.fn();
    waitWithSignal(2000).then(done);
    await vi.advanceTimersByTimeAsync(1999);
    expect(done).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1);
    expect(done).toHaveBeenCalled();
    vi.useRealTimers();
    const aborted = new AbortController();
    aborted.abort();
    await expect(waitWithSignal(2000, aborted.signal)).rejects.toMatchObject({name: "AbortError"});
  });
});
