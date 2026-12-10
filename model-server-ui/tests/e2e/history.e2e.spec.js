import {expect, test} from "@playwright/test";
import {FIXTURE_PATH_DICT} from "./fake_model_server.js";
import {checkAndShoot, closeHistory, openApp, openHistory, press, waitForModels} from "./helpers.js";

async function makeSpeech(page, text) {
  await page.getByRole("textbox", {name: "Voice"}).fill("af_heart");
  await page.getByRole("textbox", {name: "Text"}).fill(text);
  await press(page.getByRole("button", {name: "Run"}));
  await expect(page.getByRole("heading", {name: "Spoken text"})).toBeVisible();
}

test.describe("the history", () => {
  test("lists a result with its tool, its text and its model, newest first, and is empty at first", async ({page}, testInfo) => {
    await openApp(page, "speak");
    await waitForModels(page);
    await openHistory(page);
    await expect(page.getByText("Nothing yet. Every result you make is listed here.")).toBeVisible();
    await closeHistory(page);
    await makeSpeech(page, "First line.");
    await makeSpeech(page, "Second line.");
    await openHistory(page);
    const rows = page.locator(".history-row");
    await expect(rows).toHaveCount(2);
    await expect(rows.nth(0)).toContainText("Second line.");
    await expect(rows.nth(1)).toContainText("First line.");
    await expect(rows.nth(0)).toContainText("kokoro");
    await checkAndShoot(page, testInfo, "history-two-results");
  });

  test("keeps the results after a reload, and opens one in its tool with the form filled in and the sound playable", async ({page}) => {
    await openApp(page, "speak");
    await waitForModels(page);
    await makeSpeech(page, "Kept across a reload.");
    await page.reload();
    await waitForModels(page);
    await openHistory(page);
    await press(page.getByRole("button", {name: /^Open the Speak text result/}));
    await expect(page.getByRole("heading", {level: 1, name: "Speak text"})).toBeVisible();
    await expect(page.getByRole("textbox", {name: "Text"})).toHaveValue("Kept across a reload.");
    await expect(page.getByRole("heading", {name: "Spoken text"})).toBeVisible();
    await expect(page.locator(".clock")).toContainText("/ 0:0");
    await expect(page.getByRole("link", {name: "Download .wav"})).toHaveAttribute("href", /^blob:/);
  });

  test("hands a picture from the history to another tool with Use in", async ({page}) => {
    await openApp(page, "draw");
    await waitForModels(page);
    await page.getByRole("textbox", {name: "Describe the picture"}).fill("a cup");
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByRole("img", {name: "Drawn picture"})).toBeVisible();
    await openHistory(page);
    await expect(page.locator(".history-thumb")).toBeVisible();
    await press(page.getByRole("button", {name: "Use this result in another tool"}));
    await press(page.getByRole("menuitem", {name: "Find points"}));
    await expect(page.getByRole("heading", {level: 1, name: "Find points"})).toBeVisible();
    await expect(page.locator(".file-name")).toHaveText("picture.png");
  });

  test("removes one result with its trash button", async ({page}) => {
    await openApp(page, "speak");
    await waitForModels(page);
    await makeSpeech(page, "One.");
    await makeSpeech(page, "Two.");
    await openHistory(page);
    await expect(page.locator(".history-row")).toHaveCount(2);
    await press(page.locator(".history-row").first().getByRole("button", {name: /^Remove the Speak text result/}));
    await expect(page.locator(".history-row")).toHaveCount(1);
    await expect(page.locator(".history-row")).toContainText("One.");
  });

  test("asks before clearing the history, and clears it only when told to", async ({page}) => {
    await openApp(page, "speak");
    await waitForModels(page);
    await makeSpeech(page, "One.");
    await openHistory(page);
    await press(page.getByRole("button", {name: "Clear history"}));
    const dialog = page.getByRole("dialog", {name: "Clear the history?"});
    await expect(dialog).toContainText("removes all 1 results");
    await press(dialog.getByRole("button", {name: "Keep the history"}));
    await expect(dialog).toBeHidden();
    await expect(page.locator(".history-row")).toHaveCount(1);
    await press(page.getByRole("button", {name: "Clear history"}));
    await press(page.getByRole("dialog", {name: "Clear the history?"}).getByRole("button", {name: "Clear history"}));
    await expect(page.locator(".history-row")).toHaveCount(0);
    await expect(page.getByText("Nothing yet. Every result you make is listed here.")).toBeVisible();
  });

  test("keeps the picture a cut-out was made from, and shows the cut-out again from the history", async ({page}) => {
    await openApp(page, "cut-out");
    await waitForModels(page);
    await page.locator("#cutout-file").setInputFiles(FIXTURE_PATH_DICT.picture);
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByRole("img", {name: "The picture without its background"})).toBeVisible();
    await page.reload();
    await waitForModels(page);
    await openHistory(page);
    await press(page.getByRole("button", {name: /^Open the Cut out result/}));
    await expect(page.getByRole("img", {name: "The original picture"})).toBeVisible();
    await expect(page.getByRole("img", {name: "The picture without its background"})).toBeVisible();
    await expect(page.locator(".file-name")).toHaveText("picture.png");
  });
});
