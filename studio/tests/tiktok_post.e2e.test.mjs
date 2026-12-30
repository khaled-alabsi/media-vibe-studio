// The TikTok post is filled in whole and sent once. A stand-in page plays TikTok Studio, so nothing is ever posted.

import assert from "node:assert/strict";
import { existsSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { after, before, test } from "node:test";
import { chromium } from "playwright";

import "./no_local_settings.mjs";
import { fillUploadPage, isInList, openBrowser, openFilledUploadPage, publish, TikTokPostError } from "../../scripts/tiktok_post.mjs";

const UPLOAD_ADDRESS = "https://www.tiktok.com/tiktokstudio/upload";
const CAPTION = "He was an actor.\n\nWhich film?\n\n#OneTag #TwoTag\n\nCredits: youtube.com/watch?v=1";

// the words, the order of the pop-ups and the cover's dialog are those of TikTok Studio
const PAGE = `<!doctype html><meta charset="utf-8">
<input type="file" id="film" style="display:none">
<div id="state"></div>
<div id="hint" role="dialog" style="display:none">Automatische Inhaltsprüfungen aktivieren?
  <button onclick="hint.remove()">Abbrechen</button><button onclick="window.isSettingChanged=true">Einschalten</button></div>
<div contenteditable="true" id="caption">film</div>
<div><img id="box"><div onclick="cover.style.display='block'">Cover bearbeiten</div></div>
<div id="cover" role="dialog" style="display:none"><span onclick="picture.click()">Cover hochladen</span>
  <input type="file" id="picture" style="display:none"><span id="shown"></span>
  <button onclick="window.coverName=picture.files[0].name;showCover();cover.style.display='none'">Speichern</button></div>
<div onclick="more.style.display='block'">Mehr anzeigen</div>
<div id="more" style="display:none"><div><span>KI-generierter Inhalt</span><input type="checkbox" role="switch" id="label"
  onclick="if(!window.isAsked){event.preventDefault();ask.style.display='block'}"></div></div>
<div id="ask" role="dialog" style="display:none"><button onclick="window.isAsked=true;ask.remove();label.click()">Aktivieren</button></div>
<button onclick="window.sent=(window.sent||0)+1;history.pushState({},'','/tiktokstudio/content');list.style.display='block'">Veröffentlichen</button>
<div id="list" style="display:none"><a href="/@me/video/2">new</a><a href="/@me/video/1">old</a></div>
<script>
film.onchange=()=>{state.textContent='1%';setTimeout(()=>{state.textContent='Hochgeladen（1MB）';hint.style.display='block'},200)};
picture.onchange=()=>{shown.innerHTML='<button>Uploaded cover image</button>'};
// the first window.blackCount saves leave the film's own black first frame in the box, as TikTok Studio once did
const showCover=async()=>{window.saveCount=(window.saveCount||0)+1;let shownPicture=picture.files[0];
  if(window.saveCount<=(window.blackCount||0)){const black=new OffscreenCanvas(486,648);black.getContext('2d').fillRect(0,0,486,648);
    shownPicture=await black.convertToBlob()}
  box.src=URL.createObjectURL(shownPicture)};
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
  // a real picture, since the post compares the cover TikTok shows with it
  const page = await browser.newPage({ viewport: { width: 270, height: 480 } });
  await page.setContent("<body style='margin:0;height:480px;background:linear-gradient(to right,#fff,#446)'>");
  await page.screenshot({ path: cover });
  await page.close();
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
  await publish(page);
  assert.equal(await page.evaluate(() => window.sent), 1);
});

test("a cover TikTok shows black is put on again before the post defect", async () => {
  // Defect: on one of three tries TikTok's page showed a black cover though ours was saved, and the post would have gone
  // out with it; a second save in the same page hung, as TikTok's cover box does not load twice. Now the shown cover is
  // compared with ours, and a wrong one starts a fresh page.
  const context = await browser.newContext();
  let openCount = 0;
  await context.route("**/*", (route) => {
    openCount += 1;
    return route.fulfill({ contentType: "text/html", body: openCount === 1 ? PAGE.replace("<script>", "<script>window.blackCount=99;") : PAGE });
  });
  const page = await openFilledUploadPage(context, { video, caption: CAPTION, cover, hasAiLabel: false });
  assert.equal(openCount, 2, "the wrong cover opened one fresh page");
  assert.equal(context.pages().length, 1, "the page with the wrong cover is closed");
  assert.equal(await readCaption(page), CAPTION.replace(/\s+/g, " "));
  assert.equal(await page.evaluate(() => window.sent), undefined, "filling in posts nothing");
  await context.close();
});

test("a cover that stays black is refused before the post", async () => {
  const page = await openPage(PAGE.replace("<script>", "<script>window.blackCount=99;"));
  await assert.rejects(fillUploadPage(page, { video, caption: CAPTION, cover, hasAiLabel: false }),
                       (error) => error instanceof TikTokPostError && error.message.includes("cover"));
  assert.equal(await page.evaluate(() => window.sent), undefined);
});

test("a cover TikTok shows right is saved only once", async () => {
  const page = await openPage();
  await fillUploadPage(page, { video, caption: CAPTION, cover, hasAiLabel: false });
  assert.equal(await page.evaluate(() => window.saveCount), 1);
});

test("a post still in review is never named by an older post's link defect", async () => {
  // Defect: after three posts the command printed the same link three times, an older post's, since a post in review
  // has no link in TikTok Studio's list yet. Fix: the command names no link; the post is found by its caption.
  const page = await openPage(PAGE.replace('<a href="/@me/video/2">new</a>', '<span>Inhalt wird überprüft</span>'));
  await fillUploadPage(page, { video, caption: CAPTION, cover: undefined, hasAiLabel: false });
  assert.equal(await publish(page), undefined);
  assert.equal(await page.evaluate(() => window.sent), 1);
});

// TikTok Studio's schedule: the choice, its question about storing the film, the two pickers and the new button's word
const SCHEDULE_PAGE = PAGE.replace("</script>", `</script>
<label onclick="allow.style.display='block'">Zeitplan</label>
<div id="allow" role="dialog" style="display:none">Erlauben, dass dein Video gespeichert wird?
  <button onclick="allow.remove();picker.style.display='block';post.textContent='Planen'">Erlauben</button></div>
<div id="picker" style="display:none">
  <div role="combobox" aria-label="Select date" id="date" onclick="days.style.display='block'">14. Dez. 2026</div>
  <div id="days" style="display:none">
    <button id="december" aria-label="Dienstag, 15. Dezember 2026" onclick="date.textContent='15. Dez. 2026';days.style.display='none'">15</button>
    <button aria-label="Next month" onclick="december.style.display='none';january.style.display='inline'">next</button>
    <button id="january" style="display:none" aria-label="Sonntag, 3. Januar 2027" onclick="date.textContent='3. Jan. 2027';days.style.display='none'">3</button>
  </div>
  <div role="combobox" aria-label="Select time" id="time" onclick="times.style.display='block'">20:20</div>
  <div id="times" role="listbox" style="display:none">
    <button role="option" aria-label="Hours 22" onclick="time.textContent='22:'+time.textContent.slice(3)">22</button>
    <button role="option" aria-label="Minutes 00" onclick="time.textContent=time.textContent.slice(0,3)+'00'">00</button>
  </div>
</div>`).replace("<button onclick=\"window.sent", "<button id=\"post\" onclick=\"window.sent");

test("a film given a time is planned for that day, hour and minute, and sent once", async () => {
  const page = await openPage(SCHEDULE_PAGE);
  await fillUploadPage(page, { video, caption: CAPTION, cover, hasAiLabel: false, publishTime: new Date(2026, 11, 15, 22, 0) });
  assert.equal(await page.locator("#date").innerText(), "15. Dez. 2026");
  assert.equal(await page.locator("#time").innerText(), "22:00");
  assert.equal(await page.evaluate(() => window.sent), undefined, "filling in posts nothing");
  await publish(page, { isScheduled: true });
  assert.equal(await page.evaluate(() => window.sent), 1);
});

// TikTok's page that puts 22:15 in the time box a moment after 22:00 was chosen, the first changeCount times
const buildChangingTimePage = (changeCount) => SCHEDULE_PAGE.replace("time.textContent=time.textContent.slice(0,3)+'00'",
  `time.textContent=time.textContent.slice(0,3)+'00';window.pickCount=(window.pickCount||0)+1;
   if(window.pickCount<=${changeCount})setTimeout(()=>{time.textContent='22:15'},300)`);

test("a time TikTok changes after it was chosen is chosen again defect", async () => {
  // Defect: the page showed 13:15 though 13:00 was chosen and read back, since TikTok changed it a moment later.
  // Fix: the chosen time must stay, and is chosen again when it does not.
  const page = await openPage(buildChangingTimePage(1));
  await fillUploadPage(page, { video, caption: CAPTION, cover: undefined, hasAiLabel: false, publishTime: new Date(2026, 11, 15, 22, 0) });
  assert.equal(await page.locator("#time").innerText(), "22:00");
  assert.equal(await page.evaluate(() => window.pickCount), 2);
});

test("a time TikTok changes every time stops the post", async () => {
  const page = await openPage(buildChangingTimePage(99));
  await assert.rejects(fillUploadPage(page, { video, caption: CAPTION, cover: undefined, hasAiLabel: false, publishTime: new Date(2026, 11, 15, 22, 0) }),
                       (error) => error instanceof TikTokPostError && error.message.includes("22:15 instead of"));
  assert.equal(await page.evaluate(() => window.sent), undefined);
});

test("a planned post whose list page never goes quiet still ends as planned defect", async () => {
  // Defect: after "Planen" the script waited for TikTok's list page to stop loading, which it never did, so a post that
  // was planned ended as a failure and invited a second one. Now it looks for the planned time in the list and goes on.
  // the list is a page of its own that fetches all the time, so its network is never idle
  const listPage = "<!doctype html><meta charset='utf-8'><a href='/@me/video/2'>new (GMT+1)</a><script>setInterval(()=>fetch('/ping'),100)</script>";
  const page = await openPage(SCHEDULE_PAGE.replace("history.pushState({},'','/tiktokstudio/content');list.style.display='block'",
                                                    "location.href='/tiktokstudio/content'"));
  await page.route("**/tiktokstudio/content", (route) => route.fulfill({ contentType: "text/html", body: listPage }));
  page.setDefaultTimeout(3000);
  await fillUploadPage(page, { video, caption: CAPTION, cover: undefined, hasAiLabel: false, publishTime: new Date(2026, 11, 15, 22, 0) });
  await publish(page, { isScheduled: true });
  assert.equal(page.url(), "https://www.tiktok.com/tiktokstudio/content", "the post went through to the list");
});

test("the line TikTok answers the press with stands on a picture of its own defect", async () => {
  // Defect: TikTok refused a planned post twice, and the only picture was taken two minutes later, when its reason was gone.
  // Now the page is photographed right after the press.
  const page = await openPage(`<!doctype html><meta charset="utf-8"><p id="refusal" style="display:none">Zu viele geplante Beiträge</p>
    <button onclick="refusal.style.display='block';setTimeout(()=>{refusal.style.display='none';
      history.pushState({},'','/tiktokstudio/content')},4000)">Planen</button><a>(GMT+1)</a>`);
  const pressPicture = path.join(folder, "after-press.png");
  const takePicture = page.screenshot.bind(page);
  let isReasonShown = false;
  page.screenshot = async (options) => {
    isReasonShown = await page.locator("#refusal").isVisible();
    return takePicture(options);
  };
  await publish(page, { isScheduled: true, pressPicture });
  assert.ok(isReasonShown, "the picture is taken while the reason is on the page");
  assert.ok(existsSync(pressPicture), "the picture is saved");
});

test("a 31st planned post is refused with TikTok's own reason defect", async () => {
  // Defect: TikTok takes at most 30 planned posts and says so for a few seconds, and the script waited two minutes and ended on a timeout.
  // Fix: the script reads that line after the press, and stops with the reason and what to do.
  const page = await openPage(`<!doctype html><meta charset="utf-8"><button onclick="const line=document.createElement('div');
    line.textContent='Du kannst höchstens 30 Beiträge planen.';document.body.append(line);setTimeout(()=>line.remove(),1500)">Planen</button>`);
  page.setDefaultTimeout(5000);
  await assert.rejects(publish(page, { isScheduled: true }), (error) => error instanceof TikTokPostError && /30 planned posts/.test(error.message));
});

test("a planned post missing from the list's first page is found on the next look defect", async () => {
  // Defect: the command said "planned" while its picture of the list lacked the new post, so nobody knew whether TikTok had
  // it. Fix: the list is loaded again until it shows the caption's first words, and the command says whether it did.
  let openCount = 0;
  const page = await openPage();
  await page.route("**/tiktokstudio/content", (route) => {
    openCount += 1;
    return route.fulfill({ contentType: "text/html", body: openCount === 1 ? "<p>An older post</p>" : "<p>An older post</p><p>He was an actor. Which film?</p>" });
  });
  await page.goto("https://www.tiktok.com/tiktokstudio/content");
  assert.equal(await isInList(page, "He was an actor.", { waitMs: 300 }), true);
  assert.equal(openCount, 2, "the list was loaded once more");
  assert.equal(await isInList(page, "She was a singer.", { waitMs: 300 }), false, "a post that is not there is not reported");
});

test("a day of the next month is reached through the calendar's arrow", async () => {
  const page = await openPage(SCHEDULE_PAGE);
  await fillUploadPage(page, { video, caption: CAPTION, cover: undefined, hasAiLabel: false, publishTime: new Date(2027, 0, 3, 22, 0) });
  assert.equal(await page.locator("#date").innerText(), "3. Jan. 2027");
});

test("a minute TikTok's list does not hold is refused before the post", async () => {
  const page = await openPage(SCHEDULE_PAGE);
  await assert.rejects(fillUploadPage(page, { video, caption: CAPTION, cover: undefined, hasAiLabel: false,
                                              publishTime: new Date(2026, 11, 15, 22, 3) }),
                       (error) => error instanceof TikTokPostError && error.message.includes("5 minutes"));
  assert.equal(await page.evaluate(() => window.sent), undefined);
});

test("a time more than 30 days ahead is refused before the film goes up defect", async () => {
  // Defect: a try for a day TikTok does not take yet said "everything is filled in", while the page showed TikTok's refusal in red.
  // Fix: a time past TikTok's limit is refused at once, with the time from which it can be planned.
  const page = await openPage(SCHEDULE_PAGE);
  const publishTime = new Date();
  publishTime.setDate(publishTime.getDate() + 31);
  publishTime.setMinutes(0, 0, 0);
  await assert.rejects(fillUploadPage(page, { video, caption: CAPTION, cover: undefined, hasAiLabel: false, publishTime }),
                       (error) => error instanceof TikTokPostError && error.message.includes("30 days ahead"));
  assert.equal(await page.locator("#state").innerText(), "");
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

test("the posting browser does not tell TikTok a program drives it defect", async () => {
  // Defect: every video posted from a hidden, program-marked browser stayed public with 0 views, while the same kind of
  // video posted from a visible browser without the marks got views. Fix: the browser opens visible, without the marks.
  const context = await openBrowser();
  try {
    const page = await context.newPage();
    const { isDriven, agent } = await page.evaluate(() => ({ isDriven: navigator.webdriver, agent: navigator.userAgent }));
    assert.equal(isDriven, false);
    assert.equal(agent.includes("Headless"), false, agent);
  } finally {
    await context.browser().close();
  }
});
