import {expect, test} from "@playwright/test";
import {checkAndShoot, layoutOf, openApp, press, waitForModels} from "./helpers.js";
import {expectInScreen} from "./page_checks.js";

const row = (page, name) => page.getByRole("row").filter({has: page.getByText(name, {exact: true})});
const patches = (server) => server.callList.filter((call) => call.key.startsWith("PATCH ")).map((call) => [call.key, JSON.parse(call.bodyText)]);

test.describe("models in memory", () => {
  test("the Models screen lists every model with where it is, and loads and frees one", async ({page}, testInfo) => {
    const server = await openApp(page, "models");
    await expect(row(page, "Kokoro-82M")).toContainText("In memory now");
    await expect(row(page, "Piper")).toContainText("On disk");
    await expect(row(page, "Iris-3B Turbo")).toContainText("Not installed");
    await expect(row(page, "HeartMuLa 3B (with the HeartCodec decoder)")).toContainText("Cannot run on this machine");
    await checkAndShoot(page, testInfo, "models-list");
    await press(page.getByRole("button", {name: "Load Piper into memory"}));
    await expect(row(page, "Piper")).toContainText("In memory now");
    await expect(row(page, "Kokoro-82M")).toContainText("On disk");
    expect(patches(server)).toEqual([["PATCH /v1/models/piper", {loaded: true, keep_others: false}]]);
    await press(page.getByRole("button", {name: "Free the memory of Piper"}));
    await expect(row(page, "Piper")).toContainText("On disk");
    expect(patches(server).at(-1)).toEqual(["PATCH /v1/models/piper", {loaded: false}]);
  });

  test("the button beside the colour scheme lists the models in memory, inside the screen, and frees one", async ({page}, testInfo) => {
    const server = await openApp(page, "speak");
    await waitForModels(page);
    const button = page.getByRole("button", {name: "Models in memory: 1"});
    const scheme = page.getByRole("button", {name: "Colour scheme"});
    await expect(button).toBeVisible();
    const buttonBox = await button.boundingBox();
    const schemeBox = await scheme.boundingBox();
    expect(Math.abs(buttonBox.y - schemeBox.y), "the button sits in the colour scheme's row").toBeLessThan(4);
    expect(Math.abs(schemeBox.x - (buttonBox.x + buttonBox.width)), "the button sits just left of the colour scheme").toBeLessThan(20);
    await press(button);
    const list = page.locator(".loaded-models-dropdown");
    await expect(list.getByText("Kokoro-82M")).toBeVisible();
    await expectInScreen(list, "the list of models in memory");
    const free = page.getByRole("button", {name: "Free Kokoro-82M from memory"});
    const freeFits = await free.evaluate((element) => element.scrollWidth <= element.clientWidth);
    expect(freeFits, "the Free button shows its whole word (it was squeezed to \"Fre\")").toBe(true);
    await checkAndShoot(page, testInfo, "loaded-models-list");
    await press(page.getByRole("button", {name: "Free Kokoro-82M from memory"}));
    await expect(list.getByText("No model is in memory now.")).toBeVisible();
    expect(patches(server).at(-1)).toEqual(["PATCH /v1/models/kokoro", {loaded: false}]);
    await expect(page.getByRole("button", {name: "Models in memory: 0"})).toBeVisible();
  });

  test("Keep both loaded leaves the other model in memory", async ({page}) => {
    const server = await openApp(page, "models");
    await press(page.getByRole("button", {name: "What Load does with the other models"}));
    await press(page.getByRole("switch", {name: "Keep both loaded when you load a speech model"}));
    await press(page.getByRole("button", {name: "Load Piper into memory"}));
    await expect(row(page, "Piper")).toContainText("In memory now");
    await expect(row(page, "Kokoro-82M")).toContainText("In memory now");
    expect(patches(server)).toEqual([["PATCH /v1/models/piper", {loaded: true, keep_others: true}]]);
  });

  test("turns Load off for a model the server cannot control, cannot run here, or does not have", async ({page}) => {
    await openApp(page, "models");
    for (const name of ["MOSS-TTS-Nano", "Unlimited-SVG (8-bit copy for Apple's MLX)", "Iris-3B Turbo", "HeartMuLa 3B (with the HeartCodec decoder)", "Ming-3.0-tts-0.5B"]) {
      await expect(page.getByRole("button", {name: `Load ${name} into memory`})).toBeDisabled();
    }
  });

  test("sorts by size when the column name is tapped", async ({page}) => {
    await openApp(page, "models");
    const sizes = async () => (await page.locator(".model-table tbody tr td.number-cell").allTextContents());
    await press(page.getByRole("button", {name: "Size on disk"}));
    const up = await sizes();
    expect(up[0]).toBe("121 MB");
    await press(page.getByRole("button", {name: "Size on disk"}));
    expect((await sizes())[0]).toBe("6.5 GB");
  });

  test("the (i) button opens the facts of a model on a tap, and a second tap or Escape closes them", async ({page}, testInfo) => {
    await openApp(page, "models");
    const info = page.getByRole("button", {name: "About Stable Audio 3 small-music"});
    await press(info);
    const facts = page.getByTestId("model-info-stable-audio-3-small-music");
    await expect(facts).toBeVisible();
    await expect(facts).toContainText("Stability AI Community License");
    await expect(facts).toContainText("Longest music in seconds");
    await expectInScreen(facts, "the facts of a model");
    await checkAndShoot(page, testInfo, "models-info-open");
    await press(info);
    await expect(facts).toBeHidden();
    await press(info);
    await expect(facts).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(facts).toBeHidden();
  });

  test("a tool's model dropdown: choosing another model asks the server to load it and frees the previous one (Swap)", async ({page}) => {
    const server = await openApp(page, "speak");
    await waitForModels(page);
    await press(page.getByRole("button", {name: /^Voice engine:/}));
    await expect(page.getByRole("group", {name: "In memory now"}).getByRole("option")).toContainText("Kokoro-82M");
    await press(page.getByRole("option", {name: /Piper/}));
    await expect.poll(() => patches(server)).toEqual([["PATCH /v1/models/piper", {loaded: true, keep_others: false}]]);
    await press(page.getByRole("button", {name: /^Voice engine:/}));
    await expect(page.getByRole("group", {name: "In memory now"}).getByRole("option")).toContainText("Piper");
    expect(server.modelList.find((model) => model.id === "kokoro").loaded).toBe(false);
  });

  test("the Keep both loaded choice is kept for the kind after a reload, and sent with the next switch", async ({page}) => {
    const server = await openApp(page, "speak");
    await waitForModels(page);
    const keep = page.getByRole("switch", {name: "Keep both loaded when you switch model"});
    await press(keep);
    await page.reload();
    await waitForModels(page);
    await expect(keep).toBeChecked();
    await press(page.getByRole("button", {name: /^Voice engine:/}));
    await press(page.getByRole("option", {name: /^Pocket TTS(?! Turkish)/}));
    await expect.poll(() => patches(server).at(-1)).toEqual(["PATCH /v1/models/pocket_en", {loaded: true, keep_others: true}]);
  });

  test("a model the server cannot control shows the switch off with one line of reason", async ({page}) => {
    await openApp(page, "speak");
    await waitForModels(page);
    await press(page.getByRole("button", {name: /^Voice engine:/}));
    await press(page.getByRole("option", {name: /MOSS-TTS-Nano/}));
    await expect(page.locator(".memory-choice").getByText("Another program holds this model, so the server cannot load or free it.")).toBeVisible();
    await expect(page.getByRole("switch", {name: "Keep both loaded when you switch model"})).toBeDisabled();
    expect(layoutOf(page)).toBeTruthy();
  });
});
