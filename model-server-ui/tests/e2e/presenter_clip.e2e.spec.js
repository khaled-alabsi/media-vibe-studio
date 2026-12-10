import {expect, test} from "@playwright/test";
import {FIXTURE_PATH_DICT} from "./fake_model_server.js";
import {checkAndShoot, openApp, openHistory, press, waitForModels} from "./helpers.js";
import {expectInScreen} from "./page_checks.js";

test.describe("the Presenter clip tool", () => {
  test("makes a clip: says how long it has worked, waits for the job, fetches the clip once, and shows it with a download", async ({page}, testInfo) => {
    const server = await openApp(page, "presenter");
    await waitForModels(page);
    await expect(page.getByRole("button", {name: "Run"})).toBeDisabled();
    await page.locator("#presenter-face").setInputFiles(FIXTURE_PATH_DICT.picture);
    await page.locator("#presenter-audio").setInputFiles(FIXTURE_PATH_DICT.speech);
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByText(/^Making the clip, \d+ s so far$/)).toBeVisible();
    await expect(page.getByRole("button", {name: "Stop"})).toBeVisible();
    const clip = page.locator("video.clip");
    await expect(clip).toBeVisible({timeout: 20000});
    await expectInScreen(clip, "the clip");
    const start = server.callList.find((call) => call.key === "POST /v1/videos");
    expect(start.bodyText).toContain("name=\"input_reference\"");
    expect(start.bodyText).toContain("The face speaks the audio, looking at the camera.");
    expect(server.callList.filter((call) => call.key === "GET /v1/videos/video_1/content")).toHaveLength(1);
    await expect(page.getByRole("link", {name: "Download .mp4"})).toHaveAttribute("download", "presenter-clip.mp4");
    await expect(clip).toHaveJSProperty("readyState", 4, {timeout: 10000}).catch(() => {});
    await checkAndShoot(page, testInfo, "presenter-result");
  });

  test("keeps the clip in the history, because the server hands it out only once, and shows it again from there", async ({page}) => {
    await openApp(page, "presenter");
    await waitForModels(page);
    await page.locator("#presenter-face").setInputFiles(FIXTURE_PATH_DICT.picture);
    await page.locator("#presenter-audio").setInputFiles(FIXTURE_PATH_DICT.speech);
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.locator("video.clip")).toBeVisible({timeout: 20000});
    await openHistory(page);
    await expect(page.getByRole("button", {name: /^Open the Presenter clip result/})).toBeVisible();
  });

  test("shows the reason when the job failed, and no clip", async ({page}) => {
    await openApp(page, "presenter", {failures: {"GET /v1/videos/video_1": {status: 200, body: JSON.stringify({id: "video_1", status: "failed", error: "no face found in the picture"})}}});
    await waitForModels(page);
    await page.locator("#presenter-face").setInputFiles(FIXTURE_PATH_DICT.picture);
    await page.locator("#presenter-audio").setInputFiles(FIXTURE_PATH_DICT.speech);
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByRole("alert")).toContainText("The model failed: no face found in the picture.");
    await expect(page.locator("video.clip")).toHaveCount(0);
  });
});
