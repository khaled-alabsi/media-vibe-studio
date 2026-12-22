// One slow request at a time, and after it only the newest one asked for meanwhile. A browser opens at most 6 requests to one server:
// a slow request per edit would fill them, and the saves would wait behind answers nobody reads any more.

// Give me a function that asks `run` with the same arguments. Its answer is null for a request a newer one took the place of.
export function createLatestOnly(run) {
  let isRunning = false;
  let waiting = null;      // the newest request asked while another one runs: {args, resolve, reject}
  const start = async (request) => {
    isRunning = true;
    try {
      request.resolve(await run(...request.args));
    } catch (error) {
      request.reject(error);
    }
    isRunning = false;
    if (waiting) {
      const next = waiting;
      waiting = null;
      start(next);
    }
  };
  return (...args) => new Promise((resolve, reject) => {
    const request = {args, resolve, reject};
    if (!isRunning) {
      start(request);
      return;
    }
    waiting?.resolve(null);
    waiting = request;
  });
}
