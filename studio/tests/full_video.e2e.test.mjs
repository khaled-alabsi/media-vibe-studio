// The Make menu's "Full video" (way C) in a real browser, as a user drives it, at the widths the page supports on a phone
// with touch and on a desktop: the menu entry, the progress line while the face is made, the finished video playing, the
// dialog opened again, a face that cannot be made shown as its reason, and "Try again". The program's build is the
// stand-in `fake_full_build.py` (`MVS_FULL_BUILD_SCRIPT`), which holds at the face until the test writes to a named pipe,
// so no test waits on the clock. The real build with another machine is made through this page by hand.
// Run: node --test --test-timeout=600000 studio/tests/full_video.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {writeFile} from "node:fs/promises";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow, findLookFaults} from "./page_checks.mjs";

const TESTS_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(TESTS_DIR, "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const FACE_LIMIT_MS = 30000;            // the page asks the server how far the video is every 2 s
const VIDEO_LIMIT_MS = 30000;
const DESKTOP = {viewport: {width: 1440, height: 900}};
const PHONE = devices["iPhone 13"];     // a phone's screen, touch and pixel ratio, never a narrow desktop window
const SIZE_LIST = [["phone", PHONE, 320], ["phone", PHONE, 390], ["desktop", DESKTOP, 768], ["desktop", DESKTOP, 1440]];
const SHOT_WIDTHS = [320, 768, 1440];   // the widths a screenshot is kept at, in temp/way-c-full/shots/
const FACE_MESSAGE = "Making the talking face 1 of 1 on the mac box";

let serverUrl;
let serverProcess;
let browser;
let workDir;
let modeFile;

before(async () => {
  const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
  assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  workDir = mkdtempSync(path.join(tmpdir(), "mvs-full-e2e-"));
  modeFile = path.join(workDir, "mode.txt");
  writeFileSync(modeFile, "ok");
  const usersFile = path.join(workDir, "users.json");
  writeFileSync(usersFile, JSON.stringify({admin: "admin"}));
  serverUrl = await new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir",
                           path.join(workDir, "projects"), "--users-file", usersFile],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"],
                           env: {...process.env, MVS_FULL_BUILD_SCRIPT: path.join(TESTS_DIR, "fake_full_build.py"),
                                 FAKE_BUILD_MODE_FILE: modeFile}});
    const limit = setTimeout(() => reject(new Error("the studio server printed no ready line")), SERVER_READY_LIMIT_MS);
    let errorText = "";
    serverProcess.stderr.on("data", (chunk) => { errorText += chunk; });
    serverProcess.on("exit", (code) => reject(new Error(`the studio server ended with ${code}: ${errorText}`)));
    serverProcess.stdout.on("data", (chunk) => {
      const match = String(chunk).match(/Media Vibe Studio on http:\/\/[^:]+:(\d+)\//);
      if (match) {
        clearTimeout(limit);
        resolve(`http://127.0.0.1:${match[1]}`);
      }
    });
  });
  // the video is H.264 and AAC, which Chrome plays and the browser Playwright bundles does not
  browser = await chromium.launch({channel: "chrome"});
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  rmSync(workDir, {recursive: true, force: true});
});

async function logIn(page) {
  await page.goto(serverUrl);
  await page.getByRole("heading", {name: "Log in"}).waitFor();
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByRole("button", {name: "Logged in as admin"}).waitFor();   // the start screen's user menu (round 15: it was a line of text)
}

async function createProject(page, name) {
  await page.goto(serverUrl);
  await page.getByRole("img", {name: "Media Vibe Studio", exact: true}).waitFor();
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: /^Short/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
}

async function openFullVideo(page) {
  await page.getByRole("button", {name: "Make the video"}).click();
  await page.getByRole("menuitem").first().waitFor();   // round 15: the menu fades in, so its items are there a moment after the click
  assert.deepEqual(await page.getByRole("menuitem").allTextContents(), ["Export for the agent", "Pre-video", "Fast preview", "Full video", "Check the facts",
                    "Read as a viewer", "Check the pictures", "Make a Short from this video", "Keep as a sample", "Upload to YouTube"]);
  await page.getByRole("menuitem", {name: "Full video"}).click();
  return page.getByRole("dialog", {name: "Full video"});
}

async function expectVideoPlays(page, dialog) {
  await dialog.getByTestId("full-video").waitFor({timeout: VIDEO_LIMIT_MS});
  await page.waitForFunction(() => document.querySelector("video").readyState >= 2, null, {timeout: VIDEO_LIMIT_MS});
  const video = await dialog.getByTestId("full-video").evaluate((element) => ({
    seconds: element.duration, width: element.videoWidth, height: element.videoHeight}));
  assert.ok(video.seconds > 1.5 && video.seconds < 3, `the video plays and lasts ${video.seconds} s`);
  assert.deepEqual([video.width, video.height], [64, 64]);
}

for (const [kindName, options, width] of SIZE_LIST) {
  describe(`the Full video at ${width} px (${kindName})`, () => {
    test("shows the face being made, plays the video, shows a face that failed and tries again", async () => {
      const context = await browser.newContext({...options, viewport: {width, height: 800}});
      const page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      const startRequestList = [];
      page.on("request", (request) => {
        if (request.method() === "POST" && request.url().endsWith("/full-video")) {
          startRequestList.push(request.url());
        }
      });
      const shot = async (name) => {
        if (SHOT_WIDTHS.includes(width)) {
          mkdirSync(path.join(REPO_ROOT, "temp", "way-c-full", "shots"), {recursive: true});
          await page.screenshot({path: path.join(REPO_ROOT, "temp", "way-c-full", "shots", `${name}-${width}.png`)});
        }
      };
      try {
        await logIn(page);
        await createProject(page, `Full ${width}`);
        const folder = `full-${width}`;
        // the opening card speaks one sentence and has a round avatar at the top right, put there through the API
        const project = await (await context.request.get(`${serverUrl}/api/projects/${folder}`)).json();
        project.scenes[0].animations[0].words = "Welcome. This is the whole video.";
        project.scenes[0].avatar = {shape: "circle", corner: "top-right", size: "small"};
        assert.equal((await context.request.put(`${serverUrl}/api/projects/${folder}`, {data: project})).status(), 200);
        await page.reload();
        await page.getByRole("button", {name: "All projects"}).waitFor();

        // the build stops at the face until the test says go
        const pipe = path.join(workDir, `hold-${width}`);
        if (process.platform === "win32") {
          writeFileSync(pipe, "");     // no named pipes here: the stand-in waits until the file holds something
        } else {
          assert.equal(spawnSync("mkfifo", [pipe]).status, 0);
        }
        writeFileSync(modeFile, `hold ${pipe}`);
        const dialog = await openFullVideo(page);
        await dialog.getByRole("button", {name: "Make the video"}).click();
        await dialog.getByRole("progressbar").waitFor({state: "attached"});     // at 0% the bar has no width yet
        await dialog.getByTestId("full-video-message").filter({hasText: FACE_MESSAGE}).waitFor({timeout: FACE_LIMIT_MS});
        assert.match(await dialog.getByTestId("full-video-elapsed").textContent(), /^Running for \d+ s\.$|^Running for \d+ min/);
        await expectNoSidewaysOverflow(page, "the full video dialog while the face is made");
        assert.deepEqual(await findLookFaults(page), [], "the dialog paints no gradient and no purple");
        await shot("full-working");

        // the face is made: the video plays
        await writeFile(pipe, "go");
        await expectVideoPlays(page, dialog);
        assert.match(await dialog.getByTestId("full-video-speed").textContent(), /^Made in .* for [\d.]+ s of video, with 1 talking face\.$/);
        assert.ok((await dialog.getByRole("link", {name: "Download the MP4"}).getAttribute("href")).includes("/full-video/file"));
        await expectNoSidewaysOverflow(page, "the full video dialog with the video");
        assert.deepEqual(await findLookFaults(page), [], "the finished dialog paints no gradient and no purple");
        await shot("full-done");
        await page.emulateMedia({colorScheme: "dark"});
        await expectNoSidewaysOverflow(page, "the full video dialog in the dark scheme");
        await shot("full-done-dark");
        await page.emulateMedia({colorScheme: "light"});
        await page.keyboard.press("Escape");
        await dialog.waitFor({state: "hidden"});

        // opened again, the finished video is shown and nothing is started again
        const reopened = await openFullVideo(page);
        await reopened.getByTestId("full-video").waitFor({timeout: VIDEO_LIMIT_MS});
        assert.equal(await reopened.getByRole("progressbar").count(), 0, "no new build is running");
        assert.equal(startRequestList.length, 1, "opening the dialog again did not start a build");

        // the other machine does not answer: the reason is shown, no video, and the button to try again
        writeFileSync(modeFile, "unreached");
        await reopened.getByRole("button", {name: "Make it again"}).click();
        const failure = reopened.getByTestId("full-video-failed");
        await failure.waitFor({timeout: FACE_LIMIT_MS});
        const reason = await failure.textContent();
        assert.match(reason, /^The presenter's face was not made, so no video was assembled: this Mac: .*mac-box: .*Operation timed out/);
        assert.doesNotMatch(reason, /phase 6/, "the page shows no step number of the build");
        assert.equal(await reopened.getByTestId("full-video").count(), 0, "no video and no still photo in its place");
        await expectNoSidewaysOverflow(page, "the full video dialog showing a failure");
        await shot("full-failed");

        // the other machine is back: trying again makes the video
        writeFileSync(modeFile, "ok");
        await reopened.getByRole("button", {name: "Try again"}).click();
        await expectVideoPlays(page, reopened);
        assert.equal(startRequestList.length, 3, "one build for the first video, one for each button");
      } finally {
        await context.close();
      }
    });
  });
}
