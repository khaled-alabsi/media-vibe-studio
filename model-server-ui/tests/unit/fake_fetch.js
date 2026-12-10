// Replaces fetch with the stand-in model server of the browser tests (tests/e2e/fake_api.js), so a component test talks to the real
// client and the real answers saved from the live server. Returns {state, calls}: the models as they stand and every request seen.
import {vi} from "vitest";
import {createFakeApi} from "../e2e/fake_api.js";

export function installFakeFetch({failures = {}, modelOptions = {}, serverUrl = "http://model-server.test:8791"} = {}) {
  const api = createFakeApi({failures, modelOptions});
  const callList = [];
  globalThis.fetch = vi.fn(async (input, init = {}) => {
    const address = String(input);
    if (address.endsWith("api-config.json")) {
      return new Response(JSON.stringify({modelServerUrl: serverUrl}), {status: 200, headers: {"Content-Type": "application/json"}});
    }
    const url = new URL(address.replace(/^\.\//, "http://page.test/"));
    let bodyText = "";
    if (typeof init.body === "string") {
      bodyText = init.body;
    } else if (init.body instanceof FormData) {
      bodyText = [...init.body.entries()].map(([name, value]) => (
        typeof value === "string" ? `name="${name}"\n${value}` : `name="${name}"; filename="${value.name}"`)).join("\n");
    }
    const method = init.method ?? "GET";
    const reply = api.handle({method, path: url.pathname.replace(/^\/api\/v1/, ""), search: url.search, bodyText});
    callList.push({method, path: url.pathname.replace(/^\/api\/v1/, ""), bodyText, init});
    if (init.signal && init.signal.aborted) {
      throw new DOMException("aborted", "AbortError");
    }
    return new Response(reply.body, {status: reply.status, headers: {"Content-Type": reply.contentType}});
  });
  return {state: api.state, callList};
}
