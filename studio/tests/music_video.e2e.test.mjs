// The music video place in a real browser, as a user drives it, on a phone with touch (320 and 390 px wide) and on a desktop (768 and 1440 px):
// start a music video from the start screen, bring a song and see its beats and loud jumps drawn, split its voice, read the Vidu licence before
// her clips can be made, make her clips, plan and change the scenes, draw the clip and watch it, stop a job that runs, see a job that failed, and
// read the licences. The program's tool is the stand-in `fake_music_video.py` (`MVS_MUSIC_VIDEO_SCRIPT`), which holds at a named pipe until
// the test lets it go, so no test waits on the clock and no model, renderer or model server is used. The real tools are used through this page by hand.
// Run: node --test --test-timeout=900000 studio/tests/music_video.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow, findLookFaults} from "./page_checks.mjs";

const TESTS_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(TESTS_DIR, "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const JOB_LIMIT_MS = 30000;             // the page asks the studio how its jobs are every 2 s
const DESKTOP = {viewport: {width: 1440, height: 900}};
const PHONE = devices["iPhone 13"];     // a phone's screen, touch and pixel ratio, never a narrow desktop window
const SIZE_LIST = [["phone", PHONE, 320], ["phone", PHONE, 390], ["desktop", DESKTOP, 768], ["desktop", DESKTOP, 1440]];
const SHOT_DIR = path.join(REPO_ROOT, "temp", "music-video-ui", "shots");
const PICTURE_BYTES = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==", "base64");

let serverUrl;
let serverProcess;
let browser;
let workDir;
let modeFile;

// A mono 16-bit sound of `seconds` at 8000 samples a second, the shape of a real song file for the studio.
function buildSong(seconds) {
  const sampleCount = 8000 * seconds;
  const header = Buffer.alloc(44);
  header.write("RIFF", 0);
  header.writeUInt32LE(36 + sampleCount * 2, 4);
  header.write("WAVEfmt ", 8);
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(1, 20);
  header.writeUInt16LE(1, 22);
  header.writeUInt32LE(8000, 24);
  header.writeUInt32LE(16000, 28);
  header.writeUInt16LE(2, 32);
  header.writeUInt16LE(16, 34);
  header.write("data", 36);
  header.writeUInt32LE(sampleCount * 2, 40);
  const samples = Buffer.alloc(sampleCount * 2);
  for (let step = 0; step < sampleCount; step += 1) {
    samples.writeInt16LE(Math.round(8000 * Math.sin((2 * Math.PI * 220 * step) / 8000)), step * 2);
  }
  return Buffer.concat([header, samples]);
}

before(async () => {
  const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
  assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  workDir = mkdtempSync(path.join(tmpdir(), "mvs-music-e2e-"));
  modeFile = path.join(workDir, "mode.txt");
  writeFileSync(modeFile, "ok");
  const usersFile = path.join(workDir, "users.json");
  writeFileSync(usersFile, JSON.stringify({admin: "admin"}));
  serverUrl = await new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, ".venv/bin/python"),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir",
                           path.join(workDir, "projects"), "--users-file", usersFile],
                          {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"],
                           env: {...process.env, MVS_MUSIC_VIDEO_SCRIPT: path.join(TESTS_DIR, "fake_music_video.py"),
                                 FAKE_MUSIC_VIDEO_MODE_FILE: modeFile}});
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
  // the clips are H.264, which Chrome plays and the browser Playwright bundles does not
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
  await page.getByRole("button", {name: "Logged in as admin"}).waitFor();
}

// The user picks a file in the computer's file chooser, which the button of `label` opens.
async function bringFile(page, label, file) {
  const [chooser] = await Promise.all([page.waitForEvent("filechooser"), page.getByRole("button", {name: label}).click()]);
  await chooser.setFiles(file);
}

async function openTab(page, name) {
  await page.getByRole("tab", {name}).click();
  await page.getByRole("tabpanel", {name}).waitFor();
}

for (const [kindName, options, width] of SIZE_LIST) {
  describe(`the music video place at ${width} px (${kindName})`, () => {
    test("makes a music video from a song to a clip, step by step", async () => {
      const context = await browser.newContext({...options, viewport: {width, height: 800}});
      const page = await context.newPage();
      const errorList = [];
      page.on("pageerror", (error) => { throw error; });
      page.on("console", (message) => { if (message.type() === "error") { errorList.push(message.text()); } });
      const name = `Clip ${width}`;
      const folder = `clip-${width}`;
      const shot = async (step) => {
        mkdirSync(SHOT_DIR, {recursive: true});
        await page.screenshot({path: path.join(SHOT_DIR, `${step}-${width}.png`)});
      };
      const expectClean = async (where) => {
        await expectNoSidewaysOverflow(page, where);
        assert.deepEqual(await findLookFaults(page), [], `${where}: no gradient and no purple`);
      };
      try {
        // the start screen offers music videos beside projects and samples
        await logIn(page);
        errorList.length = 0;     // the page's first question, before the login, is answered 401 and the console says so
        const section = page.getByRole("region", {name: "Music videos"});
        await section.getByRole("heading", {name: "Music videos"}).waitFor();
        await expectClean("the start screen");
        await section.scrollIntoViewIfNeeded();
        await shot("1-start");
        assert.equal(await section.getByRole("button", {name: "Start a music video"}).isDisabled(), true, "a name is needed first");
        await section.getByLabel("Name of the new music video").fill(name);
        await section.getByRole("button", {name: "Start a music video"}).click();
        await page.getByRole("heading", {level: 1, name}).waitFor();
        assert.equal(new URL(page.url()).hash, `#/music/${folder}`);

        // the song: bring it, find its beats, see them drawn and said
        await bringFile(page, "Bring a song from your computer", {name: "song.wav", mimeType: "audio/wav", buffer: buildSong(2)});
        await page.getByLabel("The song you work on").waitFor();
        await page.getByRole("button", {name: "Find the beats and the loudest jumps of this song"}).click();
        const beatsSentence = page.getByTestId("beats-sentence");
        await beatsSentence.waitFor({timeout: JOB_LIMIT_MS});
        assert.equal(await beatsSentence.textContent(), "The song lasts 0:12 and has 24 beats at 120 beats a minute, 6 of them strong.");
        await page.getByRole("img", {name: /with its strong beats and 2 loud jumps/}).waitFor();
        const jumpList = page.getByRole("list", {name: "The loud jumps that get an effect"});
        assert.match(await jumpList.textContent(), /At 0:04: lightning/);
        assert.match(await jumpList.textContent(), /At 0:08: crack/);
        await expectClean("the song with its beats");
        await shot("2-song");

        // the voice split from the song
        await page.getByRole("button", {name: "Split the voice from the music of this song"}).click();
        await page.getByRole("list", {name: "The voices"}).waitFor({timeout: JOB_LIMIT_MS});

        // the singer: the licence is on the page before her clips can be made
        await openTab(page, "Singer");
        const licence = page.getByRole("group", {name: "The licence to read before you make her clips"});
        await licence.waitFor();
        assert.match(await licence.textContent(), /European Union, the United Kingdom, the United States or South Korea/);
        const singButton = page.getByRole("button", {name: "Make her sing this voice"});
        assert.equal(await singButton.isDisabled(), true, "no picture of her yet");
        const licenceBox = await licence.boundingBox();
        const buttonBox = await singButton.boundingBox();
        assert.ok(licenceBox.y + licenceBox.height <= buttonBox.y, "the licence stands above the button that starts the model");
        await bringFile(page, "Bring a picture of the singer from your computer", {name: "singer.png", mimeType: "image/png", buffer: PICTURE_BYTES});
        await page.getByLabel("The picture of the singer you work on").waitFor();
        await page.getByRole("button", {name: "Make the grey mask of this picture"}).click();
        await page.getByRole("list", {name: "The grey masks"}).waitFor({timeout: JOB_LIMIT_MS});
        await expectClean("the singer with the licence");
        await licence.scrollIntoViewIfNeeded();
        await shot("3-singer-licence");

        // a tool that fails says why, in the program's words
        writeFileSync(modeFile, "fail");
        await singButton.click();
        await page.getByText(/Jobs that have ended/).click();
        const failure = page.getByRole("alert").filter({hasText: "It failed."});
        await failure.first().waitFor({timeout: JOB_LIMIT_MS});
        assert.match(await failure.first().textContent(), /did not answer/);
        await expectClean("a failed job");
        await shot("4-failed-job");

        // the model server is back: her singing clip and her listening clip
        writeFileSync(modeFile, "ok");
        await singButton.click();
        await page.getByRole("list", {name: "Her singing clips"}).waitFor({timeout: JOB_LIMIT_MS});
        await page.getByRole("button", {name: "Make her listen with her mouth closed"}).click();
        await page.getByRole("list", {name: "Her listening clips"}).waitFor({timeout: JOB_LIMIT_MS});

        // the scenes: plan from the beats with her singing clip, then change one scene and save
        await openTab(page, "Scenes");
        await page.getByRole("checkbox", {name: /^singing-/}).check();
        await page.getByRole("button", {name: "Plan the scenes of this song"}).click();
        const scenesSentence = page.getByTestId("scenes-sentence");
        await scenesSentence.waitFor({timeout: JOB_LIMIT_MS});
        assert.equal(await scenesSentence.textContent(), "The clip lasts 0:12 and has 2 scenes and 2 effects.");
        const kindChoice = page.getByLabel("The idea of this scene").nth(1);
        const otherKind = await kindChoice.evaluate((select) => [...select.options].map((option) => option.value).find((value) => value !== select.value && value !== "show"));
        await kindChoice.selectOption(otherKind);
        const saveButton = page.getByRole("button", {name: "Save the scenes"});
        await saveButton.waitFor();
        await expectClean("the scenes being changed");
        await scenesSentence.scrollIntoViewIfNeeded();
        await shot("5-scenes");
        await saveButton.click();
        await page.waitForFunction(() => [...document.querySelectorAll("button")].some((button) => button.textContent === "Save the scenes" && button.disabled));
        const specName = await page.getByLabel("The planned scenes to change").inputValue();
        const saved = await (await context.request.get(`${serverUrl}/api/music-videos/${folder}/spec/${specName}`)).json();
        assert.equal(saved.spec.scenes[1].kind, otherKind, "the saved scenes hold the change");

        // a job that runs shows its progress, can be left, and can be stopped
        await openTab(page, "Clip");
        const pipe = path.join(workDir, `hold-${width}`);
        const heldPipe = path.join(workDir, `held-${width}`);
        assert.equal(spawnSync("mkfifo", [pipe]).status, 0);
        assert.equal(spawnSync("mkfifo", [heldPipe]).status, 0);
        writeFileSync(modeFile, `hold ${pipe} ${heldPipe} ${path.join(workDir, `process-${width}`)}`);
        await page.getByText(/^The clip has 300 frames\./).waitFor();
        await page.getByRole("button", {name: "Draw the clip"}).click();
        await page.getByRole("heading", {name: "Working now"}).waitFor({timeout: JOB_LIMIT_MS});
        await page.getByRole("progressbar").waitFor({state: "attached"});
        assert.match(await page.getByText(/^It has run for/).textContent(), /You can leave this page: the job goes on\.$/);
        await expectClean("a job that runs");
        await page.getByRole("heading", {name: "Working now"}).scrollIntoViewIfNeeded();
        await shot("6-job-running");
        await page.reload();                    // leaving the page does not stop the job: it is still there when the page is opened again
        await page.getByRole("heading", {name: "Working now"}).waitFor({timeout: JOB_LIMIT_MS});
        await page.getByRole("button", {name: "Stop this job"}).click();
        await page.getByRole("heading", {name: "Working now"}).waitFor({state: "detached", timeout: JOB_LIMIT_MS});
        await page.getByText(/Jobs that have ended/).click();
        await page.getByText(/It was stopped\./).waitFor();

        // the clip is drawn, and the page plays it and shows the pictures of the seconds asked for
        writeFileSync(modeFile, "ok");
        await openTab(page, "Clip");
        await page.getByLabel(/^Seconds to also write a picture of/).fill("1 5");
        await page.getByRole("button", {name: "Draw the clip"}).click();
        const video = page.getByRole("tabpanel", {name: "Clip"}).locator("video.music-clip-video").first();   // the other parts' clips are in hidden panels
        await video.waitFor({timeout: JOB_LIMIT_MS});
        await page.waitForFunction((element) => element.readyState >= 2, await video.elementHandle(), {timeout: JOB_LIMIT_MS});
        const played = await video.evaluate((element) => ({seconds: element.duration, width: element.videoWidth, height: element.videoHeight}));
        assert.ok(played.seconds > 1 && played.seconds < 2.5, `the clip plays and lasts ${played.seconds} s`);
        assert.deepEqual([played.width, played.height], [64, 112]);
        assert.equal(await page.getByRole("img", {name: /^A picture of clip-1\.mp4 at second/}).count(), 2);
        await expectClean("the clip");
        await video.scrollIntoViewIfNeeded();
        await shot("7-clip");

        // the licences of every model, in the dark colours too
        await openTab(page, "Licences");
        const modelList = page.getByRole("list", {name: "The models"});
        await modelList.waitFor();
        assert.match(await modelList.textContent(), /Vidu S3 Avatar/);
        assert.match(await modelList.textContent(), /European Union/);
        assert.match(await modelList.textContent(), /Demucs/);
        await expectClean("the licences");
        await shot("8-licences");
        await page.emulateMedia({colorScheme: "dark"});
        await expectNoSidewaysOverflow(page, "the licences in the dark scheme");
        await shot("9-licences-dark");
        await openTab(page, "Scenes");
        await shot("10-scenes-dark");
        await page.emulateMedia({colorScheme: "light"});

        // back to the start screen: the music video is listed there and opens again
        await page.getByRole("button", {name: "All projects"}).click();
        await page.getByRole("button", {name: `Open the music video ${name}`}).click();
        await page.getByRole("heading", {level: 1, name}).waitFor();
        assert.deepEqual(errorList, [], "the page wrote no error to the console");
      } finally {
        await context.close();
      }
    });
  });
}
