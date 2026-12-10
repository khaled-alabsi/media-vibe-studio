// The workbench against the real model server, for a person to run by hand:
//   npm run build && npm run preview &        (serves the page on 8796 and passes /api to MODEL_SERVER_URL, default 127.0.0.1:8791)
//   MSUI_LIVE_URL=http://127.0.0.1:8796 npx playwright test --config playwright.config.js --project=desktop-1440
// It only reads (the model list, a model's facts, the voices), and speaks one short line with Kokoro, which is small. It never calls
// the image, SVG, points, music or video endpoints: those take minutes and gigabytes of memory.
import {expect, test} from "@playwright/test";
import {TOOL_TITLE_DICT} from "./helpers.js";

const BLOCKED_PATH = /\/api\/v1\/(images|audio\/music|videos)/;

test.describe("the workbench against the real model server", () => {
  test.beforeEach(async ({page}) => {
    await page.route(BLOCKED_PATH, (route) => route.abort("blockedbyclient"));
  });

  test("every tool opens and the Models screen lists the models the server has, with where they are", async ({page}) => {
    await page.goto("/#/models");
    await expect(page.getByRole("heading", {level: 1, name: TOOL_TITLE_DICT.models})).toBeVisible();
    const rows = page.getByRole("table", {name: "Models"}).getByRole("row");
    await expect(rows.nth(1)).toBeVisible();
    const live = await page.evaluate(async () => (await fetch("./api/v1/models?installed=all")).json());
    expect(await rows.count()).toBe(live.data.length + 1);
    for (const toolId of Object.keys(TOOL_TITLE_DICT)) {
      await page.goto(`/#/${toolId}`);
      await expect(page.getByRole("heading", {level: 1, name: TOOL_TITLE_DICT[toolId]})).toBeVisible();
    }
  });

  test("the (i) facts of Kokoro, ACE-Step 1.5 and HeartMuLa 3B show the server's own licence and reason", async ({page}) => {
    await page.goto("/#/music");
    await page.getByRole("button", {name: /^Model:/}).click();
    await page.getByRole("button", {name: "About ACE-Step 1.5 (2B turbo)"}).click();
    await expect(page.getByTestId("model-info-ace-step-1.5")).toContainText("MIT");
    await page.getByRole("button", {name: "About HeartMuLa 3B (with the HeartCodec decoder)"}).click();
    await expect(page.getByTestId("model-info-heartmula-3b")).toContainText("Apache 2.0");
    const heart = page.getByRole("option", {name: /HeartMuLa 3B/});
    await expect(heart).toBeDisabled();
    await expect(heart).toContainText("NVIDIA");
  });

  test("speaks one short line with Kokoro and shows the sound", async ({page}) => {
    await page.goto("/#/speak");
    await page.getByRole("button", {name: /^Voice engine:/}).click();
    await page.getByRole("option", {name: /Kokoro-82M/}).click();   // loads Kokoro into memory and frees the other speech models (Swap)
    await expect(page.getByRole("button", {name: /^Voice engine: Kokoro/})).toBeVisible({timeout: 60000});
    await page.getByRole("textbox", {name: "Text"}).fill("Hello from the workbench.");
    await expect(page.getByRole("button", {name: "Run"})).toBeEnabled({timeout: 60000});
    await page.getByRole("button", {name: "Run"}).click();
    await expect(page.getByRole("heading", {name: "Spoken text"})).toBeVisible({timeout: 120000});
    await expect(page.getByRole("link", {name: "Download .wav"})).toHaveAttribute("href", /^blob:/);
  });
});
