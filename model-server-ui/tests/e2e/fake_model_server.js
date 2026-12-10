// A stand-in for the model server in the browser tests: the page's "./api/v1/..." requests are answered by fake_api.js. Nothing
// reaches a real model.
import {createFakeApi} from "./fake_api.js";

export {FIXTURE_PATH_DICT} from "./fake_api.js";
export const SERVER_URL = "http://model-server.test:8791";

// Answer the page's requests. `failures` maps "METHOD /v1/path" to {status, body}; a failure is used once unless `repeat` is set.
// Returns {callList, modelList, ...}: every request seen, and the models as they stand now.
export async function installFakeModelServer(page, {failures = {}, serverUrl = SERVER_URL, modelOptions = {}} = {}) {
  const api = createFakeApi({failures, modelOptions});
  await page.route("**/api-config.json", (route) => route.fulfill({json: {modelServerUrl: serverUrl}}));
  await page.route("**/api/v1/**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const reply = api.handle({
      method: request.method(), path: url.pathname.replace(/^.*\/api\/v1/, ""), search: url.search, bodyText: request.postData() ?? "",
    });
    await route.fulfill(reply);
  });
  return api.state;
}
