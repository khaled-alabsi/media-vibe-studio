import {expect, test} from "@playwright/test";
import {goToTool, layoutOf, openApp, press, TOOL_TITLE_DICT} from "./helpers.js";

test.describe("moving between the tools", () => {
  test("opens every tool through the navigation of this screen width, and the address names it", async ({page}) => {
    await openApp(page, "speak");
    for (const toolId of Object.keys(TOOL_TITLE_DICT)) {
      await goToTool(page, toolId);
      expect(new URL(page.url()).hash).toBe(`#/${toolId}`);
      await expect(page).toHaveTitle(`${TOOL_TITLE_DICT[toolId]} · Model workbench`);
    }
  });

  test("opens the same tool again after a reload and keeps what was typed in a tool when the person comes back to it", async ({page}) => {
    await openApp(page, "draw");
    await page.getByRole("textbox", {name: "Describe the picture"}).fill("a golden cup");
    await goToTool(page, "voices");
    await goToTool(page, "draw");
    await expect(page.getByRole("textbox", {name: "Describe the picture"})).toHaveValue("a golden cup");
    await page.reload();
    await expect(page.getByRole("heading", {level: 1, name: "Draw a picture"})).toBeVisible();
  });

  test("falls back to the first tool for an address that names no tool", async ({page}) => {
    await openApp(page, "speak");
    await page.goto("/#/nothing-here");
    await expect(page.getByRole("heading", {level: 1, name: "Speak text"})).toBeVisible();
  });

  test("shows the groups the way the width asks: a rail, a menu, or a bottom bar", async ({page}) => {
    await openApp(page, "speak");
    const layout = layoutOf(page);
    const rail = page.getByRole("navigation", {name: "Tools"});
    const bottomBar = page.getByRole("tablist", {name: "Groups of tools"});
    if (layout === "wide" || layout === "laptop") {
      await expect(rail).toBeVisible();
      await expect(bottomBar).toBeHidden();
      await expect(page.getByRole("button", {name: "Open the list of tools"})).toBeHidden();
    } else if (layout === "tablet") {
      await expect(rail).toBeHidden();
      await press(page.getByRole("button", {name: "Open the list of tools"}));
      await expect(rail).toBeVisible();
      await page.keyboard.press("Escape");
      await expect(rail).toBeHidden();
    } else {
      await expect(rail).toBeHidden();
      await expect(bottomBar.getByRole("tab")).toHaveText(["Sound", "Pictures", "Video", "Server"]);
    }
  });
});
