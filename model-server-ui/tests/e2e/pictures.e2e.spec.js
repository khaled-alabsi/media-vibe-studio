import {expect, test} from "@playwright/test";
import {FIXTURE_PATH_DICT} from "./fake_model_server.js";
import {checkAndShoot, openApp, press, waitForModels} from "./helpers.js";
import {expectInScreen} from "./page_checks.js";

async function drawACup(page) {
  await page.getByRole("textbox", {name: "Describe the picture"}).fill("a golden cup");
  await press(page.getByRole("button", {name: "Run"}));
  await expect(page.getByRole("img", {name: "Drawn picture"})).toBeVisible();
}

test.describe("the picture tools", () => {
  test("draws a picture, shows it to fit and at full size, and offers the PNG", async ({page}, testInfo) => {
    const server = await openApp(page, "draw");
    await waitForModels(page);
    await drawACup(page);
    expect(JSON.parse(server.callList.find((call) => call.key === "POST /v1/images/generations").bodyText)).toEqual(
      {model: "zimage", prompt: "a golden cup", n: 1, size: "1024x1024"});
    const picture = page.getByRole("img", {name: "Drawn picture"});
    await expectInScreen(picture, "the drawn picture");
    await expect(page.locator(".picture-fit")).toBeVisible();
    await checkAndShoot(page, testInfo, "draw-result");
    await press(page.getByText("Full size", {exact: true}));
    await expect(page.locator(".picture-full")).toBeVisible();
    await expect(page.getByRole("link", {name: "Download PNG"})).toHaveAttribute("download", "drawn-picture.png");
  });

  test("draws with klein from two reference pictures, shown as small squares that each can be taken away", async ({page}, testInfo) => {
    const server = await openApp(page, "draw", {modelOptions: {readyIdList: ["klein"]}});
    await waitForModels(page);
    await expect(page.getByText("Reference pictures (0 of 4)")).toBeVisible();
    await page.locator("#draw-references").setInputFiles([FIXTURE_PATH_DICT.picture, FIXTURE_PATH_DICT.picture]);
    await expect(page.getByRole("img", {name: "Reference picture 2"})).toBeVisible();
    await expect(page.getByText("Reference pictures (2 of 4)")).toBeVisible();
    await expectInScreen(page.getByRole("button", {name: "Remove reference picture 2"}), "the remove button of a reference picture");
    await checkAndShoot(page, testInfo, "draw-references");
    await drawACup(page);
    const bodyText = server.callList.find((call) => call.key === "POST /v1/images/edits").bodyText;
    expect(bodyText.split("name=\"image[]\"").length - 1).toBe(2);
    await press(page.getByRole("button", {name: "Remove reference picture 1"}));
    await expect(page.getByText("Reference pictures (1 of 4)")).toBeVisible();
  });

  test("edits a picture with Ideogram from one reference picture and leaves the size out, so the edit keeps the picture's size", async ({page}, testInfo) => {
    const server = await openApp(page, "draw", {modelOptions: {readyIdList: ["ideogram"]}});
    await waitForModels(page);
    await expect(page.getByRole("radio", {name: "Like picture 1"})).toHaveCount(0);
    await page.locator("#draw-references").setInputFiles([FIXTURE_PATH_DICT.picture]);
    await expect(page.getByRole("img", {name: "Reference picture 1"})).toBeVisible();
    await expect(page.getByRole("radio", {name: "Like picture 1"})).toBeChecked();
    await checkAndShoot(page, testInfo, "draw-ideogram-edit");
    await drawACup(page);
    const bodyText = server.callList.find((call) => call.key === "POST /v1/images/edits").bodyText;
    expect(bodyText.split("name=\"image[]\"").length - 1).toBe(1);
    expect(bodyText).not.toContain("name=\"size\"");
  });

  test("carries a drawn picture on to Cut out, shows the cut-out beside the original, and the slider moves the line", async ({page}, testInfo) => {
    const server = await openApp(page, "draw");
    await waitForModels(page);
    await drawACup(page);
    await press(page.getByRole("button", {name: "Cut out"}));
    await expect(page.getByRole("heading", {level: 1, name: "Cut out"})).toBeVisible();
    await expect(page.locator(".file-name")).toHaveText("drawn-picture.png");
    await press(page.getByRole("button", {name: "Run"}));
    const after = page.getByRole("img", {name: "The picture without its background"});
    await expect(after).toBeVisible();
    expect(server.callList.find((call) => call.key === "POST /v1/images/background-removal").bodyText).toContain("filename=\"picture.png\"");
    await expect(page.locator(".checkerboard")).toBeVisible();
    const original = page.getByRole("img", {name: "The original picture"});
    const slider = page.getByRole("slider", {name: "Dividing line between the original picture and the cut-out"});
    await slider.focus();
    await page.keyboard.press("End");
    await expect.poll(() => original.evaluate((element) => element.style.clipPath)).toMatch(/inset\(0(px)? 0% 0(px)? 0(px)?\)/);
    await slider.focus();
    await page.keyboard.press("Home");
    await checkAndShoot(page, testInfo, "cut-out-result");
  });

  test("finds points, draws a numbered mark on each, and a tap on a list entry marks its place in the picture", async ({page}, testInfo) => {
    const server = await openApp(page, "points");
    await waitForModels(page);
    await page.locator("#points-file").setInputFiles(FIXTURE_PATH_DICT.picture);
    await page.getByRole("textbox", {name: "What to point at"}).fill("the wheels");
    await press(page.getByRole("button", {name: "Run"}));
    await expect(page.getByText("3 found")).toBeVisible();
    expect(server.callList.find((call) => call.key === "POST /v1/images/points").bodyText).toContain("the wheels");
    const overlay = page.locator(".points-overlay");
    await expect(overlay).toHaveAttribute("viewBox", "0 0 1000 1000");
    await expect(overlay.locator(".marker")).toHaveCount(3);
    await expect(overlay.locator(".marker text")).toHaveText(["1", "2", "3"]);
    const row = page.getByRole("button", {name: /right wheel/});
    await press(row);
    await expect(row).toHaveAttribute("aria-pressed", "true");
    await expect(overlay.locator(".marker").nth(1)).toHaveAttribute("data-selected", "true");
    await checkAndShoot(page, testInfo, "points-result");
  });

  test("redraws a picture as SVG, shows it without its script, outlines a part on a tap, and keeps the source closed", async ({page}, testInfo) => {
    await openApp(page, "svg");
    await waitForModels(page);
    await page.locator("#svg-file").setInputFiles(FIXTURE_PATH_DICT.picture);
    await press(page.getByRole("button", {name: "Run"}));
    const view = page.getByRole("img", {name: "The SVG drawing"});
    await expect(view.locator("#cup-body")).toBeVisible();
    expect(await page.evaluate(() => window.pwned)).toBeUndefined();
    await expect(view.locator("script")).toHaveCount(0);
    await expect(view.locator("[onclick]")).toHaveCount(0);
    await expect(page.locator(".source-code")).toBeHidden();
    await press(page.getByRole("button", {name: "cup-body"}));
    await expect(view.locator("#cup-body")).toHaveAttribute("data-active", "true");
    await expect(view.locator("#cup-handle")).not.toHaveAttribute("data-active", "true");
    await press(page.getByRole("button", {name: "Source of the drawing"}));
    await expect(page.locator(".source-code")).toBeVisible();
    await checkAndShoot(page, testInfo, "svg-result");
  });
});
