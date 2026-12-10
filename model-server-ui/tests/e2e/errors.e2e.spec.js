import {expect, test} from "@playwright/test";
import {checkAndShoot, openApp, press, waitForModels} from "./helpers.js";

const failure = (status, type, message) => ({status, body: JSON.stringify({error: {type, message}})});

async function speakAndRun(page) {
  await waitForModels(page);
  await page.getByRole("textbox", {name: "Voice"}).fill("af_heart");
  await page.getByRole("textbox", {name: "Text"}).fill("Hello");
  await press(page.getByRole("button", {name: "Run"}));
}

test.describe("errors from the model server, in plain words under the form", () => {
  test("a 400 shows the server's words and marks the field", async ({page}, testInfo) => {
    await openApp(page, "speak", {failures: {"POST /v1/audio/speech": failure(400, "invalid_request_error", "voice 'af_heart' is not a voice of kokoro")}});
    await speakAndRun(page);
    await expect(page.getByRole("alert")).toContainText("The server refused the request: voice 'af_heart' is not a voice of kokoro.");
    await expect(page.getByRole("textbox", {name: "Voice"})).toHaveAttribute("aria-invalid", "true");
    await checkAndShoot(page, testInfo, "error-400");
  });

  test("a 404 model_not_found says the server no longer has the model and reloads the list on request", async ({page}) => {
    const server = await openApp(page, "speak", {failures: {"POST /v1/audio/speech": failure(404, "model_not_found", "no kokoro")}});
    await speakAndRun(page);
    await expect(page.getByRole("alert")).toContainText("The server no longer has kokoro.");
    const before = server.callList.filter((call) => call.key === "GET /v1/models").length;
    await press(page.getByRole("button", {name: "Reload the list of models"}));
    await expect.poll(() => server.callList.filter((call) => call.key === "GET /v1/models").length).toBeGreaterThan(before);
  });

  test("a 404 not_found on points says the server does not offer it and that it runs only on a Mac", async ({page}) => {
    await openApp(page, "points", {failures: {"POST /v1/images/points": failure(404, "not_found", "no route")}});
    await waitForModels(page);
    await page.locator("#points-file").setInputFiles("tests/e2e/fixtures/picture.png");
    await page.getByRole("textbox", {name: "What to point at"}).fill("wheels");
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByRole("alert")).toHaveText("This server does not offer Find points: it runs only on a Mac.");
  });

  test("a 503 shows the server's message and the setup command with a copy button", async ({page}, testInfo) => {
    await openApp(page, "speak", {failures: {"POST /v1/audio/speech": failure(503, "model_not_installed", "kokoro is not installed")}});
    await speakAndRun(page);
    const alert = page.getByRole("alert");
    await expect(alert).toContainText("kokoro is not installed");
    await expect(alert).toContainText("mvs setup-model-server");
    await expect(alert.getByRole("button", {name: "Copy the command"})).toBeVisible();
    await checkAndShoot(page, testInfo, "error-503");
  });

  test("a 500 says the model failed", async ({page}) => {
    await openApp(page, "speak", {failures: {"POST /v1/audio/speech": failure(500, "server_error", "out of memory")}});
    await speakAndRun(page);
    await expect(page.getByRole("alert")).toHaveText("The model failed: out of memory.");
  });

  test("a 502 web page from the proxy says the model server does not answer, at its address", async ({page}) => {
    await openApp(page, "speak", {failures: {"POST /v1/audio/speech": {status: 502, contentType: "text/html", body: "<html>Bad Gateway</html>"}}});
    await speakAndRun(page);
    await expect(page.getByRole("alert")).toHaveText("The model server does not answer at http://model-server.test:8791 on the machine that serves this page.");
  });

  test("a connection cut during a run (a phone locked or put in the background) says the connection broke, not that the server is down", async ({page}) => {
    await openApp(page, "speak");
    await waitForModels(page);
    await page.route("**/api/v1/audio/speech", (route) => route.abort("connectionreset"));
    await page.getByRole("textbox", {name: "Voice"}).fill("af_heart");
    await page.getByRole("textbox", {name: "Text"}).fill("Hello");
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByRole("alert")).toContainText("The connection to the model server broke before the answer came.");
  });

  test("Stop ends a request that takes long, and says it was stopped", async ({page}) => {
    const pageErrorList = [];
    page.on("pageerror", (error) => pageErrorList.push(error.message));
    await openApp(page, "speak");
    await waitForModels(page);
    await page.route("**/api/v1/audio/speech", () => {});   // never answered
    await page.getByRole("textbox", {name: "Voice"}).fill("af_heart");
    await page.getByRole("textbox", {name: "Text"}).fill("Hello");
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByText(/^Speaking, \d+ s so far$/)).toBeVisible();
    await press(page.getByRole("button", {name: "Stop"}));
    await expect(page.getByRole("alert"), `page errors: ${pageErrorList.join(" | ")}`).toHaveText("The request was stopped.");
    await expect(page.getByRole("button", {name: "Run"})).toBeEnabled();
  });

  test("a model server that does not answer when the page opens turns the tool off, with Try again", async ({page}, testInfo) => {
    const server = await openApp(page, "draw", {failures: {"GET /v1/models": {status: 502, contentType: "text/html", body: "<html></html>", repeat: true}}});
    await expect(page.getByRole("alert")).toContainText("The model server does not answer at http://model-server.test:8791");
    await expect(page.getByRole("button", {name: "Run"})).toBeDisabled();
    await checkAndShoot(page, testInfo, "server-down");
    expect(server.callList.some((call) => call.key === "GET /v1/models")).toBe(true);
  });

  test("a server with no model of the kind installed says so, with the setup command", async ({page}, testInfo) => {
    await openApp(page, "draw", {modelOptions: {skipKindList: ["image"]}});
    const alert = page.getByRole("alert");
    await expect(alert).toContainText("No picture-drawing model is installed on the model server.");
    await expect(alert).toContainText("mvs setup-model-server");
    await expect(page.getByRole("textbox", {name: "Describe the picture"})).toBeDisabled();
    await checkAndShoot(page, testInfo, "no-model");
  });

  test("says nothing about errors while everything works", async ({page}) => {
    await openApp(page, "speak");
    await waitForModels(page);
    await expect(page.getByRole("alert")).toHaveCount(0);
  });
});
