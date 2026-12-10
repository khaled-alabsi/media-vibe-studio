// Every tool, and every open dropdown, at the five widths in the light and the dark colour scheme: nothing runs past the side of
// the screen, no gradient or purple, the Run button is on the screen, and a screenshot is saved in temp/model-server-ui/ to look at.
import fs from "node:fs";
import {expect, test} from "@playwright/test";
import {expectInScreen, expectScrollsToLast, expectTapSize} from "./page_checks.js";
import {checkAndShoot, goToTool, layoutOf, openApp, openHistory, press, SCREENSHOT_DIR, TOOL_TITLE_DICT, waitForModels} from "./helpers.js";

fs.mkdirSync(SCREENSHOT_DIR, {recursive: true});
const TOOL_WITH_MODEL_LIST = ["speak", "transcribe", "music", "draw", "cut-out", "points", "svg", "presenter"];

for (const scheme of ["light", "dark"]) {
  test.describe(`in the ${scheme} scheme`, () => {
    test.use({colorScheme: scheme});

    for (const toolId of Object.keys(TOOL_TITLE_DICT)) {
      test(`${toolId} fits the screen`, async ({page}, testInfo) => {
        await openApp(page, toolId);
        if (TOOL_WITH_MODEL_LIST.includes(toolId)) {
          await waitForModels(page);
        } else if (toolId === "voices") {
          await expect(page.getByRole("table", {name: "Voices"}).getByRole("row")).not.toHaveCount(1);
        } else {
          await expect(page.getByRole("table", {name: "Models"}).getByRole("row")).not.toHaveCount(1);
        }
        await expect(page.locator("html")).toHaveAttribute("data-mantine-color-scheme", scheme);
        await expectInScreen(page.getByRole("button", {name: toolId === "voices" ? "Save voice" : toolId === "models" ? "Reload the list" : "Run"}), `${toolId}: the run button`);
        await checkAndShoot(page, testInfo, toolId);
      });
    }

    test("the model dropdown, opened, with the facts of one model", async ({page}, testInfo) => {
      await openApp(page, "music");
      await waitForModels(page);
      await press(page.getByRole("button", {name: /^Model:/}));
      const list = page.getByRole("listbox", {name: "Models"});
      await expect(list).toBeVisible();
      await expectInScreen(list, "the model list");
      await expect(list.getByRole("group").first()).toBeVisible();
      await press(page.getByRole("button", {name: "About HeartMuLa 3B (with the HeartCodec decoder)"}));
      await expect(page.getByTestId("model-info-heartmula-3b")).toBeVisible();
      await expectInScreen(page.getByTestId("model-info-heartmula-3b"), "the facts of a model");
      await checkAndShoot(page, testInfo, "music-model-list-open");
      await expectScrollsToLast(list.getByRole("option"), "the model list");
    });

    test("the history, opened", async ({page}, testInfo) => {
      await openApp(page, "speak");
      await waitForModels(page);
      await openHistory(page);
      await checkAndShoot(page, testInfo, "history-open");
    });

    test("the colour scheme menu, opened", async ({page}, testInfo) => {
      await openApp(page, "speak");
      await waitForModels(page);
      const layout = layoutOf(page);
      await press(page.getByRole("button", {name: "Colour scheme"}));
      await expect(page.getByRole("menuitem", {name: "Same as device"})).toBeVisible();
      await expectInScreen(page.getByRole("menuitem", {name: "Same as device"}), "the scheme menu");
      await checkAndShoot(page, testInfo, `scheme-menu-${layout}`);
    });

    test("the list of tools folded away on a tablet, opened", async ({page}, testInfo) => {
      test.skip(layoutOf(page) !== "tablet", "only a tablet folds the rail into a menu");
      await openApp(page, "speak");
      await press(page.getByRole("button", {name: "Open the list of tools"}));
      await expect(page.getByRole("navigation", {name: "Tools"})).toBeVisible();
      await checkAndShoot(page, testInfo, "tool-menu-open");
    });

    test("the tool picker of a phone, opened, and every group of the bottom bar", async ({page}, testInfo) => {
      test.skip(layoutOf(page) !== "phone", "only a phone has a bottom bar");
      await openApp(page, "speak");
      await press(page.locator("input[aria-label='Tool in this group']"));
      await expect(page.getByRole("option", {name: "Make music"})).toBeVisible();
      await expectInScreen(page.getByRole("option", {name: "Make music"}), "the tool picker");
      await checkAndShoot(page, testInfo, "tool-picker-open");
      await page.keyboard.press("Escape");
      for (const group of ["Pictures", "Video", "Server", "Sound"]) {
        await press(page.getByRole("tab", {name: group}));
        await expectTapSize(page.getByRole("tab", {name: group}), `the ${group} tab`);
      }
      await goToTool(page, "models");
    });
  });
}
