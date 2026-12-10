import {expect, test} from "@playwright/test";
import {checkAndShoot, openApp, press, waitForModels} from "./helpers.js";

test.describe("the Make music tool", () => {
  test("makes music with the longest piece the chosen model allows, and plays it", async ({page}, testInfo) => {
    const server = await openApp(page, "music");
    await waitForModels(page);
    await expect(page.getByRole("button", {name: "Model: ACE-Step 1.5 (2B turbo)"})).toBeVisible();
    await expect(page.getByRole("slider", {name: "Length in seconds"})).toHaveAttribute("aria-valuemax", "30");
    await press(page.getByRole("button", {name: "Model: ACE-Step 1.5 (2B turbo)"}));
    await press(page.getByRole("option", {name: /Stable Audio 3 small-music/}));
    await expect(page.getByRole("slider", {name: "Length in seconds"})).toHaveAttribute("aria-valuemax", "120");
    await page.getByRole("textbox", {name: "Describe the music"}).fill("calm piano");
    await page.getByRole("textbox", {name: "Length in seconds, up to 120"}).fill("12");
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByRole("heading", {name: "Music", exact: true})).toBeVisible();
    expect(JSON.parse(server.callList.find((call) => call.key === "POST /v1/audio/music").bodyText)).toEqual(
      {model: "stable-audio-3-small-music", input: "calm piano", seconds: 12});
    await press(page.getByRole("button", {name: "Play"}));
    await expect(page.getByRole("button", {name: /^(Pause|Play)$/})).toBeVisible();
    await checkAndShoot(page, testInfo, "music-result");
  });

  test("does not offer a model that cannot run here, and says why", async ({page}) => {
    await openApp(page, "music");
    await waitForModels(page);
    await press(page.getByRole("button", {name: /^Model:/}));
    const heart = page.getByRole("option", {name: /HeartMuLa 3B/});
    await expect(heart).toBeDisabled();
    await expect(heart).toContainText("needs an NVIDIA graphics card");
    await expect(page.getByRole("option", {name: /Stable Audio 3 medium/})).toBeDisabled();
    await expect(page.getByRole("option", {name: /Stable Audio 3 medium/})).toContainText("needs an NVIDIA graphics card with Flash Attention");
    await expect(page.getByRole("option", {name: /Magenta RealTime 2 small/})).toBeDisabled();
    await expect(page.getByRole("option", {name: /Magenta RealTime 2 small/})).toContainText("music.magentaRt.directory");
  });
});
