// Song Studio's page in real browsers: a desktop and a phone with touch in Chromium, and an iPhone in WebKit. A person changes a style, saves it,
// generates a song, picks a video template, builds its tall and wide video, and deletes one. The real server runs on a throwaway folder; a stand-in
// answers for the service provider, so no model runs and no video is drawn. FFmpeg makes the one-second clip the stand-in hands out.
// Run: npm run build:song-studio && node --test song-studio/tests/song_studio_page.e2e.test.mjs
import {after, before, describe, test} from "node:test";
import assert from "node:assert/strict";
import {spawn, spawnSync} from "node:child_process";
import {mkdtempSync, readFileSync, rmSync} from "node:fs";
import {createServer} from "node:http";
import {tmpdir} from "node:os";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {chromium, devices, webkit} from "playwright";
import {REPO_PYTHON} from "../../studio/tests/local_programs.mjs";

const SERVER_FILE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../server/song_studio_server.py");
const SEEN_LIMIT_MS = 15000;
const EFFECT_DETAILS = {
  effects: {ferroskin: "a dive between black liquid spikes", geodes: "a dive through split rock"},
  effect_facts: {ferroskin: {fits_any_song: true, why_not: "", seed_changes_it: true}, geodes: {fits_any_song: true, why_not: "", seed_changes_it: true}},
};
const BROWSER_LIST = [
  {name: "desktop", engine: chromium, options: {viewport: {width: 1440, height: 900}}},
  {name: "phone", engine: chromium, options: {...devices["Pixel 5"], viewport: {width: 390, height: 844}}},
  {name: "small phone", engine: chromium, options: {...devices["Pixel 5"], viewport: {width: 320, height: 640}}},
  {name: "iPhone", engine: webkit, options: {...devices["iPhone 13"]}},
];

// Takes every wish of the server, keeps it, and says at the first question that it is done
function startProvider(clipPath, songPath) {
  const wishList = [];
  const server = createServer((request, response) => {
    const partList = [];
    request.on("data", (part) => partList.push(part));
    request.on("end", () => {
      const send = (body, type = "application/json") => {
        const bytes = Buffer.isBuffer(body) ? body : Buffer.from(JSON.stringify(body));
        response.writeHead(200, {"Content-Type": type, "Content-Length": bytes.length}).end(bytes);
      };
      const isSong = request.url.startsWith("/v1/audio/music");
      if (request.url.startsWith("/v1/models/")) return send({details: EFFECT_DETAILS});
      if (request.method === "POST") {
        wishList.push({isSong, body: Buffer.concat(partList).toString("latin1")});
        return send({id: `job_${wishList.length}`, status: "queued"});
      }
      if (request.url.endsWith("/score")) return send(Buffer.from("X:1"), "text/plain");
      if (request.url.endsWith("/content")) return send(readFileSync(isSong ? songPath : clipPath), "application/octet-stream");
      return send({id: request.url.split("/").at(-1), status: "completed", has_score: isSong});
    });
  });
  return new Promise((resolve) => server.listen(0, "127.0.0.1", () => resolve({server, wishList, url: `http://127.0.0.1:${server.address().port}`})));
}

async function findFreePort() {
  const probe = createServer();
  await new Promise((resolve) => probe.listen(0, "127.0.0.1", resolve));
  const {port} = probe.address();
  await new Promise((resolve) => probe.close(resolve));
  return port;
}

function startStudio(dataDir, providerUrl, port) {
  const child = spawn(REPO_PYTHON, [SERVER_FILE, "serve", "--data", dataDir, "--provider", providerUrl, "--port", String(port), "--host", "127.0.0.1"], {stdio: ["ignore", "pipe", "pipe"]});
  return new Promise((resolve, reject) => {
    let errorText = "";
    child.stderr.on("data", (part) => { errorText += part; });
    child.once("exit", (code) => reject(new Error(`the server ended with ${code}: ${errorText}`)));
    child.stdout.once("data", () => resolve(child));
  });
}

// Nothing runs past the screen's side, and no button's words are cut off
async function expectWhole(page, where) {
  const found = await page.evaluate(() => ({
    sideways: document.documentElement.scrollWidth - window.innerWidth,
    cutList: [...document.querySelectorAll(".mantine-Button-label")].filter((label) => label.scrollWidth > label.clientWidth + 1).map((label) => label.textContent),
  }));
  assert.ok(found.sideways <= 0, `${where}: the page runs ${found.sideways} px past the screen`);
  assert.deepEqual(found.cutList, [], `${where}: the words of these buttons are cut off`);
}

for (const {name, engine, options} of BROWSER_LIST) {
  describe(`Song Studio on the ${name}`, () => {
    const problemList = [];
    let folder;
    let provider;
    let studio;
    let browser;
    let page;
    const press = async (locator) => (options.hasTouch ? locator.tap() : locator.click());
    const openScreen = (words) => press(page.getByRole("tab", {name: words, exact: true}));
    const button = (words) => page.getByRole("button", {name: words, exact: true});
    const isPhone = options.viewport.width < 768;

    before(async () => {
      folder = mkdtempSync(path.join(tmpdir(), "song-studio-e2e-"));
      const [clipPath, songPath] = [path.join(folder, "clip.mp4"), path.join(folder, "song.wav")];
      const made = spawnSync("ffmpeg", ["-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=540x960:d=6:r=10", "-pix_fmt", "yuv420p", clipPath,
        "-f", "lavfi", "-i", "sine=d=1", "-map", "1:a", songPath], {encoding: "utf8"});
      assert.equal(made.status, 0, made.stderr);
      provider = await startProvider(clipPath, songPath);
      const port = await findFreePort();
      studio = await startStudio(path.join(folder, "data"), provider.url, port);
      browser = await engine.launch();
      page = await (await browser.newContext(options)).newPage();
      page.setDefaultTimeout(SEEN_LIMIT_MS);
      page.on("pageerror", (error) => problemList.push(error.message));
      page.on("response", (response) => response.status() >= 400 && problemList.push(`${response.status()} ${response.url()}`));
      // a refused address is named above; "Button failed to load" is Playwright's WebKit speaking of the icons of its own player
      page.on("console", (message) => message.type() === "error" && !/^(Failed to load resource|Button failed to load)/.test(message.text()) && problemList.push(message.text()));
      await page.goto(`http://127.0.0.1:${port}/`);
    });

    after(async () => {
      await browser?.close();
      studio?.removeAllListeners("exit");
      studio?.kill();
      provider?.server.close();
      rmSync(folder, {recursive: true, force: true});
    });

    test("a box is changed and the style is saved under a new name", async () => {
      await openScreen("Song");
      await press(page.getByRole("button", {name: /^Drums/}));
      const drums = page.getByRole("textbox", {name: "Drums", exact: true});
      await drums.fill("a drum made of rain");
      await expectWhole(page, "an open box");
      await press(button("Save"));
      await press(page.getByRole("menuitem", {name: "Save as new style"}));
      await page.getByRole("textbox", {name: "Name", exact: true}).fill("Rain rock");
      await press(button("Save the style"));
      await page.locator(".choice-name", {hasText: "Rain rock"}).waitFor();
      assert.match(await page.getByRole("button", {name: /^Drums/}).textContent(), /a drum made of rain/);
    });

    test("the style sheet names each style with its kind of music, and does not take the cursor", async () => {
      await press(page.getByRole("button", {name: /^Music style or song template/}));
      const sheet = page.getByRole("dialog", {name: "Music style or song template"});
      await sheet.locator(".sheet-item").first().waitFor();
      assert.equal(await page.evaluate(() => document.activeElement.tagName === "INPUT"), false, "the phone's keyboard would open over the list");
      assert.match(await sheet.locator(".sheet-item", {hasText: "Rain rock"}).textContent(), /guitar rock/);
      await expectWhole(page, "the style sheet");
      await press(sheet.getByRole("button", {name: "Close"}));
      await sheet.waitFor({state: "hidden"});
    });

    test("a song is generated with the changed box, and marked", async () => {
      await page.getByRole("textbox", {name: "Name of the song"}).fill("Rain on tin");
      await expectWhole(page, "the song form");
      await press(button("Generate the song"));
      const card = page.getByRole("article", {name: "Rain on tin"});
      await card.locator("audio").waitFor();
      assert.match(provider.wishList.find((wish) => wish.isSong).body, /a drum made of rain/);
      const love = card.getByRole("button", {name: "Love"});
      assert.equal(await love.getAttribute("aria-pressed"), "false");
      await press(love);
      await card.locator('button[aria-pressed="true"]', {hasText: "Love"}).waitFor();
      await expectWhole(page, "a song's card");
      await press(card.getByRole("button", {name: "Make its video"}));
      await page.getByRole("heading", {name: "Build", exact: true}).waitFor();
    });

    test("a video template is searched, its colours are changed, and it is used", async () => {
      await openScreen("Video");
      await page.getByRole("textbox", {name: "Search the video templates"}).fill("rock");
      const tile = page.locator(".tile");
      await page.waitForFunction(() => document.querySelectorAll(".tile").length === 1);
      await press(tile);
      const editor = page.getByRole("dialog");
      await press(editor.getByRole("button", {name: "Colours"}));
      const grain = editor.getByRole("slider", {name: "Film grain"});
      await grain.scrollIntoViewIfNeeded();
      await grain.focus();
      await page.keyboard.press("ArrowRight");
      await editor.getByText("Film grain: 1").waitFor();
      await expectWhole(page, "the template editor");
      await press(editor.getByRole("button", {name: "Use this"}));
      await page.getByRole("heading", {name: "Build", exact: true}).waitFor();
    });

    test("a tall and a wide video are built with the changed colours, and one is deleted", async () => {
      for (const shape of ["Tall, for a phone", "Wide, for a television"]) await page.getByRole("checkbox", {name: shape}).check();
      await expectWhole(page, "the build screen");
      await press(button("Build the video"));
      const cardList = page.getByRole("article", {name: /^Rain on tin/});
      await page.waitForFunction(() => document.querySelectorAll("article video").length === 2);
      const videoWishList = provider.wishList.filter((wish) => !wish.isSong).map((wish) => wish.body);
      assert.deepEqual(videoWishList.map((body) => body.match(/name="size"\s+(\S+)/)[1]).sort(), ["1080x1920", "1920x1080"]);
      assert.ok(videoWishList.every((body) => /name="effect"\s+geodes\s/.test(body) && /name="grain"\s+1\s/.test(body)), "a video lost its effect or its changed colours");
      await cardList.last().scrollIntoViewIfNeeded();
      await expectWhole(page, "the videos");
      await press(cardList.last().getByRole("button", {name: /^More for/}));
      await press(page.getByRole("menuitem", {name: "Delete"}));
      const dialog = page.getByRole("dialog");
      const box = await dialog.boundingBox();
      assert.ok(box.x >= 0 && box.x + box.width <= options.viewport.width + 1, "the question runs past the screen");
      await press(dialog.getByRole("button", {name: "Delete", exact: true}));
      await page.waitForFunction(() => document.querySelectorAll("article video").length === 1);
    });

    test("everything is still there after a reload", async () => {
      await page.reload();
      await openScreen("Song");
      if (isPhone) await press(page.getByText("My songs (1)"));
      await page.getByRole("article", {name: "Rain on tin"}).locator("audio").waitFor();
      assert.deepEqual(problemList, []);
    });

    // A tap in the first half second was lost: the page went back to the screen before, and forgot the picked style
    test("a tap while the page still loads counts, and the picked style stays_defect", async () => {
      if (isPhone) await press(page.getByText("Make a song", {exact: true}));
      const pickedStyle = await page.locator(".choice-name").first().textContent();
      const isPlaceKept = (request) => request.method() === "PUT" && request.url().endsWith("/api/drafts/place");
      await Promise.all([page.waitForResponse((response) => isPlaceKept(response.request())), openScreen("Video")]);

      let letDraftsThrough;
      const isTapped = new Promise((resolve) => { letDraftsThrough = resolve; });
      await page.route("**/api/drafts", async (route) => { await isTapped; await route.continue(); });
      await page.reload({waitUntil: "commit"});
      await openScreen("Song");
      const [keptPlace] = await Promise.all([page.waitForRequest(isPlaceKept), letDraftsThrough()]);
      await page.unroute("**/api/drafts");

      assert.equal(await page.locator(".choice-name").first().textContent(), pickedStyle);
      assert.match(await page.title(), /^Song/);
      assert.ok(keptPlace.postDataJSON().sourceId, "the picked style was forgotten on the server");
      assert.deepEqual(problemList, []);
    });
  });
}
