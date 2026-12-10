// The browser tests: the built page served by `vite preview` on port 8796 (the same address `npm run dev` and `npm run preview`
// serve on this Mac; a preview that is already running there is used as it is, so rebuild it first), the model server replaced by a stand-in
// (tests/e2e/fake_model_server.js), at the five widths the page must fit: 1440, 1100, 768 (touch), 390 (an iPhone 13) and 320 (touch).
// With MSUI_LIVE_URL set (the address of the running workbench) only tests/e2e/live.e2e.spec.js runs, against the real model server.
import {defineConfig, devices} from "@playwright/test";

const LIVE_URL = process.env.MSUI_LIVE_URL;
const PREVIEW_URL = "http://127.0.0.1:8796";
const phone = {browserName: "chromium", isMobile: true, hasTouch: true, deviceScaleFactor: 2};

export default defineConfig({
  testDir: "tests/e2e",
  testMatch: LIVE_URL ? /live\.e2e\.spec\.js$/ : /(?<!live)\.e2e\.spec\.js$/,
  timeout: 60000,
  expect: {timeout: 8000},
  fullyParallel: true,
  workers: 4,
  reporter: [["list"]],
  outputDir: "test-results",
  use: {baseURL: LIVE_URL ?? PREVIEW_URL, trace: "off", launchOptions: {args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]}},
  webServer: LIVE_URL ? undefined : {
    command: "npm run build && npm run preview",
    url: PREVIEW_URL,
    reuseExistingServer: true,
    timeout: 120000,
  },
  projects: [
    {name: "desktop-1440", use: {viewport: {width: 1440, height: 900}, browserName: "chromium"}},
    {name: "laptop-1100", use: {viewport: {width: 1100, height: 800}, browserName: "chromium"}},
    {name: "tablet-768", use: {...phone, viewport: {width: 768, height: 1024}}},
    {name: "phone-390", use: {...devices["iPhone 13"], browserName: "chromium"}},
    {name: "phone-320", use: {...phone, viewport: {width: 320, height: 640}}},
    // Safari's engine, which every iPhone browser uses: it refused files in the history store while Chromium took them.
    // The fake microphone flags are Chromium's, so the microphone test is left to the Chromium projects.
    {name: "iphone-webkit", use: {...devices["iPhone 13"], launchOptions: {args: []}}, grepInvert: /microphone \(a fake one\)/},
  ],
});
