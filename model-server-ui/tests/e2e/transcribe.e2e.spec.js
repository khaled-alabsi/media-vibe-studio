import {expect, test} from "@playwright/test";
import {FIXTURE_PATH_DICT} from "./fake_model_server.js";
import {checkAndShoot, openApp, press, waitForModels} from "./helpers.js";

test.describe("the Write down a recording tool", () => {
  test("writes down a recording file with the time of every word, and a tap on a word marks it", async ({page}, testInfo) => {
    const server = await openApp(page, "transcribe");
    await waitForModels(page);
    await page.locator("#transcribe-file").setInputFiles(FIXTURE_PATH_DICT.speech);
    await expect(page.locator(".file-name")).toHaveText("speech.wav");
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByTestId("transcript")).toHaveText("Hello from the Workbench.");
    const request = server.callList.find((call) => call.key === "POST /v1/audio/transcriptions");
    expect(request.bodyText).toContain("name=\"words\"");
    const word = page.getByRole("button", {name: "Workbench., at 0.64 seconds"});
    await expect(word).toBeVisible();
    await press(word);
    await expect(word).toHaveAttribute("data-current", "true");
    await checkAndShoot(page, testInfo, "transcribe-result");
  });

  test("records from the microphone (a fake one), writes the recording down", async ({page, context}) => {
    await context.grantPermissions(["microphone"]);
    const server = await openApp(page, "transcribe");
    await waitForModels(page);
    await press(page.getByRole("button", {name: "Record from the microphone"}));
    const stop = page.getByRole("button", {name: /^Stop recording/});
    await expect(stop).toBeVisible();
    await page.waitForTimeout(1200);
    await press(stop);
    await expect(page.locator(".file-name")).toHaveText("recording.webm");
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByTestId("transcript")).toBeVisible();
    const request = server.callList.find((call) => call.key === "POST /v1/audio/transcriptions");
    expect(request.bodyText).toContain("filename=\"recording.webm\"");
  });

  test("says in plain words when the browser does not allow the microphone", async ({page, context}) => {
    await context.clearPermissions();
    await openApp(page, "transcribe");
    await page.evaluate(() => {
      navigator.mediaDevices.getUserMedia = () => Promise.reject(Object.assign(new Error("denied"), {name: "NotAllowedError"}));
    });
    await press(page.getByRole("button", {name: "Record from the microphone"}));
    await expect(page.getByRole("alert")).toContainText("The browser did not allow the microphone");
  });

  test("sends no word times when the switch is off, and shows only the text", async ({page}) => {
    await openApp(page, "transcribe");
    await waitForModels(page);
    await page.locator("#transcribe-file").setInputFiles(FIXTURE_PATH_DICT.speech);
    await press(page.getByRole("switch", {name: "Word times"}));
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByTestId("transcript")).toBeVisible();
    await expect(page.getByLabel("Words with their start time")).toHaveCount(0);
  });
});
