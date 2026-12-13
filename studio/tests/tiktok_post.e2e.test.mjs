// The TikTok post is filled in whole and sent once. A stand-in page plays TikTok Studio, so nothing is ever posted.

import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { after, before, test } from "node:test";
import { chromium } from "playwright";

import { fillUploadPage, publish, TikTokPostError } from "../../scripts/tiktok_post.mjs";

const UPLOAD_ADDRESS = "https://www.tiktok.com/tiktokstudio/upload";
const CAPTION = "He was an actor.\n\nWhich film?\n\n#OneTag #TwoTag\n\nCredits: youtube.com/watch?v=1";

// the words, the order of the pop-ups and the cover's dialog are those of TikTok Studio
const PAGE = `<!doctype html><meta charset="utf-8">
<input type="file" id="film" style="display:none">
<div id="state"></div>
<div id="hint" role="dialog" style="display:none">Automatische Inhaltsprüfungen aktivieren?
  <button onclick="hint.remove()">Abbrechen</button><button onclick="window.isSettingChanged=true">Einschalten</button></div>
<div contenteditable="true" id="caption">film</div>
<div onclick="cover.style.display='block'">Cover bearbeiten</div>
<div id="cover" role="dialog" style="display:none"><span onclick="picture.click()">Cover hochladen</span>
  <input type="file" id="picture" style="display:none"><span id="shown"></span>
  <button onclick="window.coverName=picture.files[0].name;cover.style.display='none'">Speichern</button></div>
<div onclick="more.style.display='block'">Mehr anzeigen</div>
<div id="more" style="display:none"><div><span>KI-generierter Inhalt</span><input type="checkbox" role="switch" id="label"
  onclick="if(!window.isAsked){event.preventDefault();ask.style.display='block'}"></div></div>
<div id="ask" role="dialog" style="display:none"><button onclick="window.isAsked=true;ask.remove();label.click()">Aktivieren</button></div>
<button onclick="window.sent=(window.sent||0)+1;history.pushState({},'','/tiktokstudio/content');list.style.display='block'">Veröffentlichen</button>
<div id="list" style="display:none"><a href="/@me/video/2">new</a><a href="/@me/video/1">old</a></div>
<script>
film.onchange=()=>{state.textContent='1%';setTimeout(()=>{state.textContent='Hochgeladen（1MB）';hint.style.display='block'},200)};
picture.onchange=()=>{shown.innerHTML='<button>Uploaded cover image</button>'};
</script>`;

let browser;
let folder;
let video;
let cover;

before(async () => {
  browser = await chromium.launch();
  folder = mkdtempSync(path.join(tmpdir(), "tiktok-post-"));
  video = path.join(folder, "film.mp4");
  cover = path.join(folder, "face.png");
  writeFileSync(video, "film");
  writeFileSync(cover, "face");
});

after(async () => {
  await browser.close();
  rmSync(folder, { recursive: true });
});

async function openPage(body = PAGE) {
  const page = await browser.newPage();
  await page.route("**/*", (route) => route.fulfill({ contentType: "text/html", body }));
  await page.goto(UPLOAD_ADDRESS);

  return page;
}

const readCaption = async (page) => (await page.locator("#caption").innerText()).replace(/\s+/g, " ").trim();

test("the film goes up with its caption, tags and cover, and is sent once", async () => {
  const page = await openPage();
  await fillUploadPage(page, { video, caption: CAPTION, cover, hasAiLabel: false });
  assert.equal(await readCaption(page), CAPTION.replace(/\s+/g, " "));
  assert.equal(await page.evaluate(() => window.coverName), "face.png");
  assert.equal(await page.locator("#label").isChecked(), false, "the label stays off when nobody asks for it");
  assert.equal(await page.evaluate(() => window.isSettingChanged), undefined, "no setting of the account is changed");
  assert.equal(await page.evaluate(() => window.sent), undefined, "filling in posts nothing");
  assert.equal(await publish(page), "https://www.tiktok.com/@me/video/2");
  assert.equal(await page.evaluate(() => window.sent), 1);
});

test("the AI label is switched on when asked for", async () => {
  const page = await openPage();
  await fillUploadPage(page, { video, caption: CAPTION, cover: undefined, hasAiLabel: true });
  assert.equal(await page.locator("#label").isChecked(), true);
});

test("a caption line TikTok's editor drops once is written again and the post goes on defect", async () => {
  // Defect: TikTok's editor once dropped the caption's question line, so the post stopped and had to be started again by
  // hand, though the same caption went in whole on the next try. Now the caption is cleared and written again.
  const dropOnce = "caption.oninput=()=>{if(!window.isDropped&&caption.innerText.includes('Which film?')){window.isDropped=true;"
                   + "caption.innerText=caption.innerText.replace('Which film?','')}};</script>";
  const page = await openPage(PAGE.replace("</script>", dropOnce));
  await fillUploadPage(page, { video, caption: CAPTION, cover: undefined, hasAiLabel: false });
  assert.equal(await page.evaluate(() => window.isDropped), true, "the page dropped the line on the first try");
  assert.equal(await readCaption(page), CAPTION.replace(/\s+/g, " "));
  assert.equal(await page.evaluate(() => window.sent), undefined, "filling in posts nothing");
});

test("a caption that TikTok cuts is refused before the post", async () => {
  const page = await openPage(PAGE.replace("</script>", "caption.oninput=()=>{if(caption.innerText.length>20)caption.textContent='cut'};</script>"));
  await assert.rejects(fillUploadPage(page, { video, caption: CAPTION, cover: undefined, hasAiLabel: false }),
                       (error) => error instanceof TikTokPostError && error.message.includes("caption"));
  assert.equal(await page.evaluate(() => window.sent), undefined);
});
