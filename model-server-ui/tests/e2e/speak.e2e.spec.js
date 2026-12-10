import {expect, test} from "@playwright/test";
import {checkAndShoot, expectModelButton, openApp, press, waitForModels} from "./helpers.js";
import {expectInScreen} from "./page_checks.js";

async function speakWithKokoro(page, text = "Hello from the workbench.") {
  await expectModelButton(page, "Kokoro-82M");
  await page.getByRole("textbox", {name: "Voice"}).fill("af_heart");
  await page.getByRole("textbox", {name: "Text"}).fill(text);
  await press(page.getByRole("button", {name: "Run"}));
  await expect(page.getByRole("heading", {name: "Spoken text"})).toBeVisible();
}

test.describe("the Speak text tool", () => {
  test("speaks a text with kokoro, shows the sound with a waveform, and a tap on the waveform jumps there", async ({page}, testInfo) => {
    const server = await openApp(page, "speak");
    await waitForModels(page);
    await speakWithKokoro(page);
    const request = server.callList.find((call) => call.key === "POST /v1/audio/speech");
    expect(JSON.parse(request.bodyText)).toMatchObject({model: "kokoro", voice: "af_heart", input: "Hello from the workbench.", language: "en", response_format: "wav"});
    const wave = page.getByRole("slider", {name: "Playback position"});
    await expect(wave).toBeVisible();
    await expect(page.locator(".wave-bar").nth(40)).toBeVisible();
    await expect(page.locator(".clock")).toContainText("/ 0:0");
    await expectInScreen(wave, "the waveform");
    await expect(wave).toHaveAttribute("aria-valuenow", "0");
    const box = await wave.boundingBox();
    if (await page.evaluate(() => navigator.maxTouchPoints > 0)) {
      await page.touchscreen.tap(box.x + box.width * 0.8, box.y + box.height / 2);
    } else {
      await page.mouse.click(box.x + box.width * 0.8, box.y + box.height / 2);
    }
    await expect.poll(async () => Number(await wave.getAttribute("aria-valuenow"))).toBeGreaterThan(0.5);
    await expect(page.getByRole("link", {name: "Download .wav"})).toHaveAttribute("download", "kokoro-af_heart.wav");
    await expect(page.getByRole("link", {name: "Download .wav"})).toHaveAttribute("href", /^blob:/);
    await checkAndShoot(page, testInfo, "speak-result");
  });

  test("offers the saved voices of Chatterbox in a list and sends the one picked", async ({page}) => {
    const server = await openApp(page, "speak");
    await waitForModels(page);
    await press(page.getByRole("button", {name: /^Voice engine:/}));
    await press(page.getByRole("option", {name: /Chatterbox/}));
    await expectModelButton(page, "Chatterbox");
    await press(page.locator("#speak-voice"));
    await expect(page.getByText("Saved voices")).toBeVisible();
    await press(page.getByRole("option", {name: "tired-detective"}));
    await page.getByRole("textbox", {name: "Text"}).fill("It was a long night.");
    await press(page.getByRole("button", {name: "More settings"}));
    await page.getByRole("textbox", {name: "Exaggeration"}).fill("1.2");
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByRole("heading", {name: "Spoken text"})).toBeVisible();
    const body = JSON.parse(server.callList.filter((call) => call.key === "POST /v1/audio/speech").at(-1).bodyText);
    expect(body).toMatchObject({model: "chatterbox", voice: "clone:tired-detective", exaggeration: 1.2});
  });

  test("a tap on the Voice list or the model list leaves a phone's keyboard shut, and a mouse can still type to search", async ({page}) => {
    await openApp(page, "speak");
    await waitForModels(page);
    const isTouchScreen = await page.evaluate(() => matchMedia("(pointer: coarse)").matches);
    const cursorTakesTyping = () => page.evaluate(() => {
      const element = document.activeElement;
      return (element.tagName === "INPUT" || element.tagName === "TEXTAREA") && !element.readOnly;
    });
    await press(page.getByRole("button", {name: /^Voice engine:/}));
    await press(page.getByRole("option", {name: /Chatterbox/}));
    await expectModelButton(page, "Chatterbox");
    await press(page.locator("#speak-voice"));
    await expect(page.getByText("Saved voices")).toBeVisible();
    expect(await cursorTakesTyping()).toBe(!isTouchScreen);
    await page.keyboard.press("Escape");
    await press(page.getByRole("button", {name: /^Voice engine:/}));
    await expect(page.getByRole("textbox", {name: "Search models"})).toBeVisible();
    expect(await cursorTakesTyping()).toBe(!isTouchScreen);
  });

  test("hands the spoken text to the presenter clip as its narration", async ({page}) => {
    await openApp(page, "speak");
    await waitForModels(page);
    await speakWithKokoro(page);
    await press(page.getByRole("button", {name: "Use as narration for a presenter clip"}));
    await expect(page.getByRole("heading", {level: 1, name: "Presenter clip"})).toBeVisible();
    await expect(page.locator(".file-name")).toHaveText("narration.wav");
  });

  test("keeps Run off for an empty text, and counts the characters", async ({page}) => {
    await openApp(page, "speak");
    await waitForModels(page);
    await expect(page.getByRole("button", {name: "Run"})).toBeDisabled();
    await page.getByRole("textbox", {name: "Text"}).fill("Hello");
    await expect(page.getByText("5 characters")).toBeVisible();
  });

  test("Speed's + and − on a phone change the value and leave the keyboard shut; a mouse keeps the small arrows", async ({page}) => {
    const server = await openApp(page, "speak");
    await waitForModels(page);
    await press(page.getByRole("button", {name: "More settings"}));
    const speed = page.getByRole("textbox", {name: "Speed"});
    await expect(speed).toHaveValue("1");
    if (!(await page.evaluate(() => matchMedia("(pointer: coarse)").matches))) {
      await expect(page.getByRole("button", {name: "Speed: more"})).toHaveCount(0);
      return;
    }
    await press(page.getByRole("button", {name: "Speed: more"}));
    await press(page.getByRole("button", {name: "Speed: more"}));
    await expect(speed).toHaveValue("1.2");
    expect(await page.evaluate(() => document.activeElement.tagName)).not.toBe("INPUT");
    await press(page.getByRole("button", {name: "Speed: less"}));
    await expect(speed).toHaveValue("1.1");
    await page.getByRole("textbox", {name: "Voice"}).fill("af_heart");
    await page.getByRole("textbox", {name: "Text"}).fill("Hello");
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByRole("heading", {name: "Spoken text"})).toBeVisible();
    const body = JSON.parse(server.callList.filter((call) => call.key === "POST /v1/audio/speech").at(-1).bodyText);
    expect(body.speed).toBe(1.1);
  });
});
