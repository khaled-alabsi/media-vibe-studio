// The Picture part's three buttons on a kept picture, in a real browser at full width and on a 320 px phone: "Cut out" keeps the
// subject as a new picture and shows it on the stage, "Point at" draws a numbered dot on the stage for each place and keeps a place as
// a mark of the scene's picture, and "Turn into a drawing" adds a drawing scene made from the picture. The model hosts are a fake one
// (studio/tests/fake_model_host.py): no model is loaded. Screenshots go to temp/picture-tools/.
// Run: node --test --test-timeout=600000 studio/tests/picture_tools.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync} from "node:fs";
import {tmpdir} from "node:os";
import path from "node:path";
import {deflateSync} from "node:zlib";
import {fileURLToPath} from "node:url";
import {chromium, devices} from "playwright";
import {expectNoSidewaysOverflow} from "./page_checks.mjs";

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const SHOT_DIR = path.join(REPO_ROOT, "temp", "picture-tools");
const READY_LIMIT_MS = 180000;
const VIEW_READY_LIMIT_MS = 60000;
const SIZE_LIST = [
  {name: "desktop", width: 1440, options: {viewport: {width: 1440, height: 900}}},
  {name: "narrow-phone", width: 320, options: {...devices["iPhone 13"], viewport: {width: 320, height: 700}}, isPhone: true},
];

let browser;
let serverUrl;
const processList = [];
const folderList = [];

function startProcess(command, argumentList, readyPattern, environment = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, argumentList, {cwd: REPO_ROOT, stdio: ["ignore", "pipe", "pipe"], env: {...process.env, ...environment}});
    processList.push(child);
    const limit = setTimeout(() => reject(new Error(`${argumentList[0]} printed no ready line`)), READY_LIMIT_MS);
    let errorText = "";
    child.stderr.on("data", (chunk) => { errorText += chunk; });
    child.on("exit", (code) => reject(new Error(`${argumentList[0]} ended with ${code}: ${errorText}`)));
    child.stdout.on("data", (chunk) => {
      const match = String(chunk).match(readyPattern);
      if (match) {
        clearTimeout(limit);
        resolve(match[1]);
      }
    });
  });
}

// A flat PNG of 200 x 120 pixels: the fake pointing host answers its points in pixels of that size.
function makePicture() {
  const width = 200;
  const height = 120;
  const crcTable = Array.from({length: 256}, (_, n) => { let c = n; for (let k = 0; k < 8; k += 1) { c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; } return c >>> 0; });
  const crc = (buffer) => { let c = 0xffffffff; for (const byte of buffer) { c = crcTable[(c ^ byte) & 0xff] ^ (c >>> 8); } return (c ^ 0xffffffff) >>> 0; };
  const chunk = (kind, data) => {
    const body = Buffer.concat([Buffer.from(kind), data]);
    const length = Buffer.alloc(4); length.writeUInt32BE(data.length);
    const check = Buffer.alloc(4); check.writeUInt32BE(crc(body));
    return Buffer.concat([length, body, check]);
  };
  const header = Buffer.alloc(13); header.writeUInt32BE(width, 0); header.writeUInt32BE(height, 4); header.set([8, 2, 0, 0, 0], 8);
  const row = Buffer.concat([Buffer.from([0]), Buffer.alloc(width * 3, 150)]);
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), chunk("IHDR", header),
                        chunk("IDAT", deflateSync(Buffer.concat(Array(height).fill(row)))), chunk("IEND", Buffer.alloc(0))]);
}

before(async () => {
  if (!process.env.MVS_KEEP_BUILT_PAGE) {
    const build = spawnSync("npm", ["run", "build:studio"], {cwd: REPO_ROOT, encoding: "utf8"});
    assert.equal(build.status, 0, `the page did not build: ${build.stdout}${build.stderr}`);
  }
  mkdirSync(SHOT_DIR, {recursive: true});
  const python = path.join(REPO_ROOT, ".venv/bin/python");
  const fakeUrl = await startProcess(python, ["studio/tests/fake_model_host.py"], /fake model host on (http:\/\/\S+)/);
  const projectsDir = mkdtempSync(path.join(tmpdir(), "mvs-picture-tools-"));
  folderList.push(projectsDir);
  // the fake host is every model server the studio asks (and names the speech server, so the studio starts none of its own)
  serverUrl = await startProcess(python, ["studio/server/studio_server.py", "--host", "127.0.0.1", "--port", "0", "--projects-dir", projectsDir],
                                 /Media Vibe Studio on (http:\/\/[^/]+)\//,
                                 {MVS_LM_URL: fakeUrl, MVS_LM_MODEL: "fake-language-model", MVS_PICTURE_URL: fakeUrl, PB_PROVIDERS__SPEECH__URL: fakeUrl,
                                  PB_PROVIDERS__POINTING__URL: fakeUrl, PB_PROVIDERS__BACKGROUND_REMOVAL__URL: fakeUrl,
                                  PB_PROVIDERS__SVG_DRAWING__URL: fakeUrl});     // without a drawing server "Turn into a drawing" is not offered
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  processList.forEach((child) => child.kill());
  folderList.forEach((folder) => rmSync(folder, {recursive: true, force: true, maxRetries: 5, retryDelay: 200}));
});

async function openProjectWithPicture(page, name, size) {
  await page.goto(serverUrl);
  await page.getByLabel("User name").fill("admin");
  await page.getByLabel("Password").fill("admin");
  await page.getByRole("button", {name: "Log in"}).click();
  await page.getByLabel("Project name").fill(name);
  await page.getByRole("radio", {name: /^Short/}).click();
  await page.getByRole("button", {name: "Create project"}).click();
  await page.getByRole("button", {name: "All projects"}).waitFor();
  await page.frameLocator("iframe[title='Scene page']").locator(".d2v-header").waitFor({timeout: VIEW_READY_LIMIT_MS});
  await showPicturePart(page, size);
  await page.locator("input[type=file]").setInputFiles({name: "engines.png", mimeType: "image/png", buffer: makePicture()});
  await page.getByRole("group", {name: "Tools for engines.png"}).waitFor();
}

// The save the page sends when the project changes: the next PUT whose body holds `text`.
function waitForSaveWith(page, text) {
  return page.waitForResponse((reply) => reply.request().method() === "PUT" && (reply.request().postData() || "").includes(text));
}

async function showPicturePart(page, size) {
  if (size.isPhone) {
    await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).tap();
  }
  await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Picture"}).click();
}

for (const size of SIZE_LIST) {
  describe(`the three buttons of a kept picture at ${size.width} px (${size.name})`, () => {
    let context;
    let page;
    before(async () => {
      context = await browser.newContext(size.options);
      page = await context.newPage();
      page.on("pageerror", (error) => { throw error; });
      await openProjectWithPicture(page, `Pictures ${size.name}`, size);
    });
    after(async () => context.close());

    test("Point at draws a numbered dot on the stage for each place found, and a place is kept as a mark that is there after a reload", async () => {
      const tools = page.getByRole("group", {name: "Tools for engines.png"});
      await tools.getByLabel("What to point at in engines.png").fill("each engine");
      await tools.getByRole("button", {name: "Point at", exact: true}).click();

      const dotList = page.getByTestId("stage-dot");
      await dotList.nth(1).waitFor();
      assert.deepEqual(await dotList.allTextContents(), ["1", "2"]);
      assert.deepEqual(await dotList.evaluateAll((list) => list.map((dot) => [dot.style.left, dot.style.top])), [["20%", "25%"], ["80%", "75%"]],
                       "the dots lie where the points are, as shares of the picture");
      assert.equal((await page.locator(".stage-picture-line").textContent()).trim(), "2 places found for \"each engine\".");
      await page.screenshot({path: path.join(SHOT_DIR, `points-stage-${size.name}.png`)});
      if (size.isPhone) {
        await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).tap();
        await showPicturePart(page, size);
      }
      await page.getByLabel("Words for place 1").fill("the left engine");
      const isKept = waitForSaveWith(page, '"find":"the left engine"');
      await page.getByRole("button", {name: "Keep place 1 as a mark"}).click();
      await isKept;
      assert.equal((await page.getByRole("list", {name: /Marks kept for this scene/}).innerText()).trim(), "the left engine (circle)");
      assert.equal(await page.getByRole("button", {name: "Keep place 1 as a mark"}).textContent(), "Kept");
      await tools.scrollIntoViewIfNeeded();
      await page.screenshot({path: path.join(SHOT_DIR, `points-tools-${size.name}.png`)});
      await expectNoSidewaysOverflow(page, `${size.name} with the places`);

      await page.reload();
      await page.getByRole("button", {name: "All projects"}).waitFor();
      await showPicturePart(page, size);
      assert.equal((await page.getByRole("list", {name: /Marks kept for this scene/}).innerText()).trim(), "the left engine (circle)");
    });

    test("Cut out keeps the subject as a new picture of the project and shows it on the stage", async () => {
      await page.getByRole("button", {name: "Cut out"}).first().click();

      await page.getByTestId("stage-picture").waitFor();
      assert.equal((await page.locator(".stage-picture-line").textContent()).trim(), "The cut-out is kept with your pictures.");
      assert.match(await page.locator(".stage-picture img").getAttribute("src"), /^api\/projects\/[^/]+\/media\/picture-[0-9a-f]{16}\.png$/);
      assert.equal(await page.getByTestId("stage-dot").count(), 0, "a cut-out has no dots");
      await page.screenshot({path: path.join(SHOT_DIR, `cut-out-stage-${size.name}.png`)});
      if (size.isPhone) {
        await page.getByRole("tablist", {name: "Panels"}).getByRole("tab", {name: "Details"}).tap();
        await showPicturePart(page, size);
      }
      assert.equal(await page.getByRole("group", {name: "Tools for Cut out of engines.png"}).count(), 1,
                   "the cut-out is listed like any kept picture, named after the picture's title");
    });

    test("Turn into a drawing adds a drawing scene made from the picture, and says the drawing takes about 2 minutes", async () => {
      await showPicturePart(page, size);
      const note = page.getByText("A drawing is made when the video is built. The first time it takes about 2 minutes.").first();
      await note.waitFor();
      const saving = waitForSaveWith(page, "svg_drawing");
      await page.getByRole("group", {name: "Tools for engines.png"}).getByRole("button", {name: "Turn into a drawing"}).click();

      await page.getByRole("group", {name: "The picture to redraw", exact: true}).waitFor();
      const drawing = JSON.parse((await saving).request().postData()).scenes.find((scene) => scene.template === "svg_drawing");
      assert.match(drawing.data.src, /^resource:picture-[0-9a-f]{16}\.png$/, "the new scene redraws the kept picture");
      assert.equal(await page.getByRole("tablist", {name: "Part of the scene"}).getByRole("tab", {name: "Tool", selected: true}).count(), 1);
      await page.screenshot({path: path.join(SHOT_DIR, `drawing-scene-${size.name}.png`)});
      await expectNoSidewaysOverflow(page, `${size.name} with the drawing scene`);
    });
  });
}
