// Samples on the page: the start screen shows a row "Start from a sample" (a picture and a title for each finished video the
// repository keeps), one click or tap makes the person's own project from one and the sample stays as it was; the Make menu's
// "Keep as a sample" refuses a project with no finished full video, and keeps one that has it. Desktop with a mouse and an iPhone 13
// with a finger, and nothing runs past the side at 320, 390 and 1440 px. No model is called.
// Run: node --test --test-timeout=900000 studio/tests/samples.e2e.test.mjs
// MVS_PAGE_DIR serves another build of the page (an old one, to see the test fail there); MVS_KEEP_BUILT_PAGE=1 skips the build.
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SERVER_READY_LIMIT_MS = 180000;   // the server imports d2v first: 37 s measured on a busy Mac
const STEP_LIMIT_MS = 20000;            // one step of the page: a button drawn, a project opened
const DRAW_LIMIT_MS = 120000;           // a scene's small picture: the server starts a browser to draw it
const SIZE_LIST = [["phone", devices["iPhone 13"]], ["desktop", {viewport: {width: 1440, height: 900}}]];
const WIDTH_LIST = [320, 390, 768, 1100, 1440];
const PYTHON_PATH = process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python";
const SHOT_DIR = process.env.MVS_SHOT_DIR || "";   // a folder for the screenshots this test takes to be looked at; none by default
const SAMPLE_TITLE_LIST = ["Qwen Flash speed lab", "Qwen Flash speed lab (Short)"];   // two of the samples the repository keeps
// every sample's picture, loaded now: a tile off the screen would otherwise wait until it is scrolled to
const arePicturesDrawn = () => [...document.querySelectorAll("img.sample-thumb")].every((image) => {
  image.loading = "eager";
  return image.complete && image.naturalWidth > 0;
});

// Copy a folder. The samples are over 2.7 GB: on a Mac `cp -c` lets each copy share its file's space until one of them changes. Node's own
// clone mode (`COPYFILE_FICLONE`) takes the whole space there: 76 MB measured for a file of 78 MB, where `cp -c` took none.
function copyFolder(from, to) {
  if (process.platform !== "darwin") {
    cpSync(from, to, {recursive: true});
    return;
  }
  const copy = spawnSync("/bin/cp", ["-cR", from, to], {encoding: "utf8"});
  assert.equal(copy.status, 0, `the samples were not copied: ${copy.stderr}`);
}

let serverUrl;
let serverProcess;
let browser;
let workDir;
let projectsDir;
let samplesDir;

before(async () => {
  if (!process.env.MVS_PAGE_DIR && process.env.MVS_KEEP_BUILT_PAGE !== "1") {
    // on Windows npm is a .cmd file, which only a shell starts
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8", shell: process.platform === "win32"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  workDir = mkdtempSync(path.join(tmpdir(), "mvs-samples-e2e-"));
  projectsDir = path.join(workDir, "projects");
  samplesDir = path.join(workDir, "samples");
  mkdirSync(projectsDir);
  copyFolder(path.join(REPO_ROOT, "studio", "samples"), samplesDir);   // the real samples, in a copy this test may change
  const usersFile = path.join(workDir, "users.json");
  writeFileSync(usersFile, JSON.stringify({admin: "admin"}));
  serverUrl = await new Promise((resolve, reject) => {
    serverProcess = spawn(path.join(REPO_ROOT, PYTHON_PATH),
                          ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir,
                           "--samples-dir", samplesDir, "--users-file", usersFile], {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"]});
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
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  serverProcess?.kill();
  rmSync(workDir, {recursive: true, force: true, maxRetries: 10, retryDelay: 200});     // Windows holds the files a moment after the server ends
});

// Log in and wait for the start screen's New project form.
async function openStartScreen(page) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").waitFor();
}

async function newPage(context) {
  const page = await context.newPage();
  page.setDefaultTimeout(STEP_LIMIT_MS);
  page.on("pageerror", (error) => { throw error; });
  return page;
}

// Give me the project the page opened, as the server holds it.
async function readOpenedProject(page) {
  await page.getByRole("button", {name: "All projects"}).waitFor({timeout: STEP_LIMIT_MS});
  const folder = new URL(page.url()).hash.replace("#/project/", "");
  const answer = await page.request.get(`${serverUrl}/api/projects/${folder}`);
  assert.equal(answer.status(), 200);
  return answer.json();
}

function readSampleFiles() {
  return Object.fromEntries(readdirSync(samplesDir, {recursive: true}).filter((name) => /\.(json|jpg)$/.test(name))
                              .map((name) => [name, readFileSync(path.join(samplesDir, name)).toString("base64")]));
}

async function takeShot(page, name) {
  if (SHOT_DIR) {
    mkdirSync(SHOT_DIR, {recursive: true});
    await page.screenshot({path: path.join(SHOT_DIR, `${name}.png`), fullPage: true});
  }
}

for (const [kindName, options] of SIZE_LIST) {
  const isPhone = kindName === "phone";
  describe(`samples on the start screen (${kindName})`, () => {
    test("the row shows a picture and a title for each sample, and one press makes the person's own project from it", async () => {
      const context = await browser.newContext(options);
      const page = await newPage(context);
      try {
        await openStartScreen(page);
        const section = page.getByRole("region", {name: "Start from a sample"});
        await section.waitFor();
        for (const title of SAMPLE_TITLE_LIST) {
          await section.getByRole("button", {name: `Start from ${title}`, exact: true}).waitFor();
        }
        const pictureList = section.getByRole("img");
        assert.equal(await pictureList.count(), await section.getByRole("button").count(), "each sample has its picture");
        await page.waitForFunction(arePicturesDrawn);
        await takeShot(page, `start-${kindName}`);
        const before = readSampleFiles();

        const tile = section.getByRole("button", {name: "Start from Qwen Flash speed lab (Short)", exact: true});
        await (isPhone ? tile.tap() : tile.click());
        const project = await readOpenedProject(page);

        assert.equal(project.owner, "admin");
        assert.match(project.name, /^Qwen Flash speed lab \(Short\)( \d+)?$/, "the phone and the desktop run share one projects folder, so the second copy has a number");
        assert.equal(project.kind, "short");
        assert.equal(project.scenes.length, 6);
        assert.deepEqual(readSampleFiles(), before, "the sample is not changed by starting from it");
      } finally {
        await context.close();
      }
    });
  });
}

for (const [kindName, options] of SIZE_LIST) {
  test(`the actor template stands on the start screen, and one press opens a project whose every scene is drawn (${kindName})`, async () => {
    const context = await browser.newContext(options);
    const page = await newPage(context);
    try {
      await openStartScreen(page);
      const section = page.getByRole("region", {name: "Start from a template"});
      const tile = section.getByRole("button", {name: "Start from the template Who is actor", exact: true});
      await tile.waitFor();
      await tile.scrollIntoViewIfNeeded();   // a scene's small picture is drawn once it is on the screen
      await tile.locator('[data-thumb-state="drawn"]').waitFor({timeout: DRAW_LIMIT_MS});
      await takeShot(page, `template-${kindName}`);

      await (kindName === "phone" ? tile.tap() : tile.click());
      const project = await readOpenedProject(page);

      const template = JSON.parse(readFileSync(path.join(REPO_ROOT, "agent-context/styles/examples/who-is-actor/template/project.json"), "utf8"));
      assert.match(project.name, /^Who is actor( \d+)?$/);
      assert.deepEqual(project.scenes, template.scenes);
      for (const scene of project.scenes) {
        const answer = await page.request.post(`${serverUrl}/api/preview`, {data: {scene, resolution: project.resolution, style: scene.style || project.style,
                                                                                  colours: project.styleColours || {}, folder: project.folder}});
        const preview = await answer.json();
        assert.ok(preview.timeline, `the Studio draws the scene "${scene.title}": ${JSON.stringify(preview.findings)}`);
        assert.deepEqual(preview.findings, [], `the Studio finds nothing wrong in the scene "${scene.title}"`);
      }
      await takeShot(page, `template-opened-${kindName}`);
    } finally {
      await context.close();
    }
  });
}

const PLACE_TASTE_CARD_LIST = [["vacation", "Who is place, vacation"], ["hidden-gem", "Who is place, hidden gem"],
                               ["horror", "Who is place, horror"], ["special", "Who is place, special"]];   // the place style's tastes and their templates' names

for (const [kindName, options] of SIZE_LIST) {
  test(`the place style's four taste templates stand on the start screen, and the vacation card opens a project of that taste (${kindName})`, async () => {
    const context = await browser.newContext(options);
    const page = await newPage(context);
    try {
      await openStartScreen(page);
      const section = page.getByRole("region", {name: "Start from a template"});
      for (const [, title] of PLACE_TASTE_CARD_LIST) {
        const tile = section.getByRole("button", {name: `Start from the template ${title}`, exact: true});
        await tile.waitFor();
        await tile.scrollIntoViewIfNeeded();   // a scene's small picture is drawn once it is on the screen
        await tile.locator('[data-thumb-state="drawn"]').waitFor({timeout: DRAW_LIMIT_MS});
      }
      await takeShot(page, `place-templates-${kindName}`);

      const vacation = section.getByRole("button", {name: "Start from the template Who is place, vacation", exact: true});
      await (kindName === "phone" ? vacation.tap() : vacation.click());
      const project = await readOpenedProject(page);

      assert.match(project.name, /^Who is place, vacation( \d+)?$/);
      assert.equal(project.videoStyle, "who-is-place");
      assert.equal(project.taste, "vacation", "the project names the taste of the card it was started from");
      const template = JSON.parse(readFileSync(path.join(REPO_ROOT, "agent-context/styles/examples/who-is-place/tastes/vacation/template/project.json"), "utf8"));
      assert.deepEqual(project.scenes, template.scenes);
      await takeShot(page, `place-template-opened-${kindName}`);
    } finally {
      await context.close();
    }
  });
}

test("a second start from the same sample makes a second project with a number after its name", async () => {
  const context = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await newPage(context);
  try {
    await openStartScreen(page);
    await page.getByRole("button", {name: "Start from Qwen Flash speed lab", exact: true}).click();
    const first = await readOpenedProject(page);
    await page.getByRole("button", {name: "All projects"}).click();
    await page.getByRole("button", {name: "Start from Qwen Flash speed lab", exact: true}).click();
    await page.waitForFunction((folder) => !window.location.hash.endsWith(folder), first.folder);
    const second = await readOpenedProject(page);

    assert.equal(first.name, "Qwen Flash speed lab");
    assert.equal(second.name, "Qwen Flash speed lab 2");
    assert.notEqual(second.folder, first.folder);
  } finally {
    await context.close();
  }
});

test("Keep as a sample refuses a project with no finished full video, keeps one that has it, and the row then shows it", async () => {
  const context = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await newPage(context);
  try {
    await openStartScreen(page);
    await page.getByLabel("Project name").fill("Kept video");
    await page.getByRole("button", {name: "Create project"}).click();
    const project = await readOpenedProject(page);
    await page.getByRole("button", {name: "Make the video"}).click();
    await page.getByRole("menuitem", {name: "Keep as a sample"}).click();
    const dialog = page.getByRole("dialog", {name: "Keep as a sample"});
    await dialog.getByRole("button", {name: "Keep as a sample"}).click();
    await dialog.getByRole("alert").waitFor();
    assert.match(await dialog.getByRole("alert").innerText(), /no finished full video/);
    assert.equal(existsSync(path.join(samplesDir, project.folder)), false, "a refused keep leaves no sample");
    await takeShot(page, "keep-refused");

    const videoFile = path.join(projectsDir, project.folder, "full", "video-1.mp4");
    mkdirSync(path.dirname(videoFile), {recursive: true});
    const made = spawnSync("ffmpeg", ["-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:r=10:d=3", "-pix_fmt", "yuv420p", videoFile],
                           {encoding: "utf8", stdio: ["ignore", "pipe", "pipe"]});
    assert.equal(made.status, 0, made.stderr);
    await dialog.getByRole("button", {name: "Keep as a sample"}).click();
    await dialog.getByRole("status").waitFor();
    assert.match(await dialog.getByRole("status").innerText(), /is a sample now/);
    assert.equal(existsSync(path.join(samplesDir, project.folder, "thumbnail.jpg")), true);
    await takeShot(page, "keep-done");
    await dialog.getByRole("button", {name: "Close"}).first().click();

    await page.getByRole("button", {name: "All projects"}).click();
    await page.getByRole("button", {name: "Start from Kept video", exact: true}).waitFor();
  } finally {
    await context.close();
  }
});

describe("the row of samples fits every screen", () => {
  for (const width of WIDTH_LIST) {
    test(`at ${width} px nothing runs past the side and every sample tile stands inside the screen`, async () => {
      const context = await browser.newContext({viewport: {width, height: 800}, hasTouch: width < 820});
      const page = await newPage(context);
      try {
        await openStartScreen(page);
        const section = page.getByRole("region", {name: "Start from a sample"});
        await section.waitFor();
        await page.waitForFunction(arePicturesDrawn);
        await expectNoSidewaysOverflow(page, `the start screen's samples at ${width} px`);
        for (const tile of await section.getByRole("button").all()) {
          const box = await tile.boundingBox();
          assert.ok(box.x >= 0 && box.x + box.width <= width, `a sample tile stands inside the screen at ${width} px`);
        }
        await takeShot(page, `fit-${width}`);
      } finally {
        await context.close();
      }
    });
  }
});
