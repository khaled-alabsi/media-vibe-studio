// Posts a video on the owner's TikTok account in one command: film, caption with its tags, cover, and the post itself.
//
// Login, once in about 180 days: node scripts/tiktok_post.mjs login
//   Opens a browser window on TikTok's login page. The owner signs in, and the login is saved in
//   temp/tiktok/browser-login.json, which git ignores, so it is never pushed.
// Post:  node scripts/tiktok_post.mjs post <video.mp4> <caption.txt> [cover.png] [--ai-label] [--at <time>]
//   The video is public at once. --ai-label switches on TikTok's "AI-generated content" label.
//   --at 2026-12-15T21:00:00Z plans it instead: TikTok keeps the film and makes it public at that time (its minutes in
//   steps of 5).
// Try:   node scripts/tiktok_post.mjs try <video.mp4> <caption.txt> [cover.png] [--ai-label] [--at <time>]
//   Fills in everything and saves a picture of the page in temp/tiktok/, and posts nothing.
//
// It works through TikTok Studio, the upload page of TikTok's website, since TikTok's interface for programs
// (scripts/tiktok_upload.py) takes no caption and leaves the last step to the phone.

import { chmodSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { chromium } from "playwright";

const TIKTOK_FOLDER = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "temp", "tiktok"); // git ignores temp/
const LOGIN_FILE = path.join(TIKTOK_FOLDER, "browser-login.json"); // the saved login
const NEVER_CREDITED_FILE = path.join(TIKTOK_FOLDER, "..", "..", "agent-context", "youtube", "never-credited.json"); // the names no credits hold; youtube_upload.py reads it too
const LOGIN_ADDRESS ="https://www.tiktok.com/login";              // where the owner signs in
const UPLOAD_ADDRESS = "https://www.tiktok.com/tiktokstudio/upload?from=webapp"; // TikTok Studio's upload page
const LOGIN_WAIT_MS = 10 * 60 * 1000;                              // our choice: ten minutes to sign in
const PAGE_WAIT_MS = 2 * 60 * 1000;                                // our choice: half a minute was too short while a large film went up beside it
const UPLOAD_WAIT_MS = 20 * 60 * 1000;                            // our choice: a large film on a slow line
const POST_WAIT_MS = 2 * 60 * 1000;                                // our choice: TikTok needed seconds
const LOOK_AGAIN_MS = 1000;                                        // our choice: the time between two looks at a pressed post button
const FREE_LOOKS = 5;                                              // our choice: a button free for so many looks in a row is given back for good
const MOST_LETTERS_OF_A_LINE = 200;                                // our choice: enough of a line to know what TikTok says
const LIST_ADDRESS = /\/tiktokstudio\/content/;                    // TikTok Studio's list of posts, which opens once a post is taken
const LIST_WAIT_MS = 15 * 1000;                                   // our choice: the list came within seconds
const LIST_TRIES = 3;                                              // our choice: a list without the new post showed it on the next look
const CAPTION_START_LETTERS = 40;                                  // our choice: enough of a caption to know its post by
const LETTER_PAUSE_MS = 60;                                       // our choice: a tag is typed at a person's pace
const CAPTION_TRIES = 3;                                           // TikTok's editor once dropped a line that went in whole on the next try
const LINE_WAIT_MS = 5000;                                         // our choice: a line showed in the editor well within it
const LINE_PAUSE_MS = 300;                                         // our choice: the time the editor gets round each line
const COVER_TRIES = 3;                                            // our choice: one of three tries once showed a black cover
const COVER_WAIT_MS = 4000;                                      // our choice: the right cover showed at once
const COVER_PAUSE_MS = 500;                                        // our choice: the time between two looks at the cover
const COVER_COLUMNS = 12;                                          // our choice: a small copy, 3 wide to 4 tall as TikTok's box
const COVER_ROWS = 16;                                             // our choice, as above
const COVER_DIFFERENCE_LIMIT = 10;                                 // our choice, of 255: TikTok's saved copy is packed smaller
const MINUTE_STEP = 5;                                            // TikTok's list of minutes: 00, 05, 10, ...
const TIME_TRIES = 3;                                             // our choice: TikTok changed a chosen time once
const TIME_SETTLE_MS = 2000;                                      // our choice: how long a chosen time must stay
const LONGEST_PLAN_MS = 30 * 24 * 60 * 60 * 1000;                  // TikTok's page: "Beiträge können bis zu 30 Tage im Voraus geplant werden"
const MONTH_STEPS = 2;                                            // TikTok plans at most 30 days ahead, at most two months on

// The words on TikTok's page. The browser asks for the page in German, so they are the same on every computer.
const LOCALE = "de-DE";
const WORDS = {
  uploaded: /^Hochgeladen/,
  more: "Mehr anzeigen",
  editCover: "Cover bearbeiten",
  uploadCover: "Cover hochladen",
  save: "Speichern",
  aiLabel: "KI-generierter Inhalt",
  activate: "Aktivieren",
  refuseCookies: "Optionale Cookies ablehnen",
  cancel: "Abbrechen",
  understood: "Verstanden",
  publish: "Veröffentlichen",
  schedule: "Zeitplan",
  allow: "Erlauben",                 // TikTok's question whether it may keep a planned film until its time
  plan: "Planen",                    // the post button's word once a time is chosen
  planFull: "Du kannst höchstens 30 Beiträge planen", // TikTok's answer to a 31st planned post
};

export class TikTokPostError extends Error {}

export class WrongCoverError extends TikTokPostError {}

/** Close the hints TikTok lays over the page, and change none of the account's settings. */
async function closeHints(page) {
  for (const name of [WORDS.cancel, WORDS.understood]) {
    const button = page.getByRole("button", { name, exact: true }).last();
    // a hint comes only sometimes, so a missing one is right
    const isShown = await button.waitFor({ timeout: 4000 }).then(() => true, () => false);
    if (isShown) await button.click();
  }
}

/** Refuse the optional cookies whenever TikTok's banner shows, which a fresh login does: it covers the cover's upload
 *  button. Found by its tag and words, since an open hint hides the banner from a search by role. */
async function refuseCookiesWhenAsked(page) {
  const refuse = page.locator("button", { hasText: WORDS.refuseCookies });
  await page.addLocatorHandler(refuse, () => refuse.click());
}

/** Go on when a wait ran out, since the whole caption is compared afterwards; every other error rises. */
function ignoreTimeout(error) {
  if (error.name !== "TimeoutError") throw error;
}

/** Write the caption in place of the file's name. Tags are typed letter by letter, as TikTok reads them while typing.
 *  TikTok's editor sometimes drops a line it was given; the caption is then cleared and written again. */
async function writeCaption(page, caption) {
  const box = page.locator('[contenteditable="true"]').first();
  const squeeze = (text) => text.replace(/\s+/g, " ").trim();
  const lineList = caption.split("\n");
  let written = "";
  for (let attempt = 1; attempt <= CAPTION_TRIES; attempt += 1) {
    await box.click();
    await page.keyboard.press("ControlOrMeta+A");
    await page.keyboard.press("Backspace");
    for (const [index, line] of lineList.entries()) {
      if (line.startsWith("#")) await page.keyboard.type(`${line} `, { delay: LETTER_PAUSE_MS });
      else await page.keyboard.insertText(line);
      // the editor takes a line a moment later than the keyboard sends it, and an Enter before that loses the line
      await box.filter({ hasText: line }).waitFor({ timeout: LINE_WAIT_MS }).catch(ignoreTimeout);
      await page.waitForTimeout(LINE_PAUSE_MS);
      if (index < lineList.length - 1) await page.keyboard.press("Enter");
      await page.waitForTimeout(LINE_PAUSE_MS);
    }
    written = squeeze(await box.innerText());
    if (written === squeeze(caption)) break;
  }
  if (written !== squeeze(caption)) throw new TikTokPostError(`the caption did not arrive whole: "${written}"`);
}

/** Put the picture on the video as its cover. */
async function setCover(page, cover) {
  await page.getByText(WORDS.editCover, { exact: true }).first().click();
  const dialog = page.getByRole("dialog");
  // both waits are held together: a chooser that runs out on its own ends the program before the page's picture is saved
  const [chooser] = await Promise.all([
    page.waitForEvent("filechooser"),
    dialog.getByText(WORDS.uploadCover, { exact: true }).click(),
  ]);
  await chooser.setFiles(cover);
  await dialog.getByRole("button", { name: "Uploaded cover image" }).waitFor();
  await dialog.getByRole("button", { name: WORDS.save, exact: true }).click();
  await dialog.waitFor({ state: "hidden" });
}

/** How far the cover TikTok shows is from the picture we gave: the mean difference in brightness (0 to 255) of a small
 *  copy of both. TikTok shows the middle of a tall picture, so ours is cut the same way. */
export async function calculateCoverDifference(page, cover) {
  const image = page.getByText(WORDS.editCover, { exact: true }).first()
    .locator("xpath=ancestor::*[.//img][1]").locator("img").first();
  if ((await image.count()) === 0) return Infinity;

  return image.evaluate(async (shown, { pictureText, columns, rows }) => {
    // our own picture is always shown from the browser's memory; any other address holds a picture TikTok made
    if (!shown.src.startsWith("blob:") || !shown.naturalWidth) return Infinity;
    const wanted = await createImageBitmap(new Blob([Uint8Array.from(atob(pictureText), (letter) => letter.charCodeAt(0))]));
    const aspect = shown.naturalWidth / shown.naturalHeight;
    const readBrightnessList = (picture, width, height) => {
      const cutWidth = Math.min(width, height * aspect);
      const cutHeight = Math.min(height, width / aspect);
      const context = new OffscreenCanvas(columns, rows).getContext("2d");
      context.imageSmoothingQuality = "high";
      context.drawImage(picture, (width - cutWidth) / 2, (height - cutHeight) / 2, cutWidth, cutHeight, 0, 0, columns, rows);
      const { data } = context.getImageData(0, 0, columns, rows);
      return Array.from({ length: columns * rows }, (_, index) => (data[index * 4] + data[index * 4 + 1] + data[index * 4 + 2]) / 3);
    };
    const wantedList = readBrightnessList(wanted, wanted.width, wanted.height);
    const shownList = readBrightnessList(shown, shown.naturalWidth, shown.naturalHeight);
    return shownList.reduce((sum, value, index) => sum + Math.abs(value - wantedList[index]), 0) / shownList.length;
  }, { pictureText: readFileSync(cover).toString("base64"), columns: COVER_COLUMNS, rows: COVER_ROWS });
}

/** Refuse the page when the cover TikTok shows is another picture than ours. */
async function requireCover(page, cover) {
  const deadline = Date.now() + COVER_WAIT_MS;
  do {
    if ((await calculateCoverDifference(page, cover)) <= COVER_DIFFERENCE_LIMIT) return;
    await page.waitForTimeout(COVER_PAUSE_MS);
  } while (Date.now() < deadline);
  throw new WrongCoverError("TikTok shows another cover than the picture given");
}

/** Switch on TikTok's label for AI-generated content. */
async function switchOnAiLabel(page) {
  await page.getByText(WORDS.more, { exact: true }).click();
  const title = page.getByText(WORDS.aiLabel, { exact: true }).first();
  const toggle = title.locator('xpath=ancestor::*[.//*[@role="switch"]][1]').locator('[role="switch"]').first();
  await toggle.evaluate((element) => element.click());
  const confirm = page.getByRole("button", { name: WORDS.activate, exact: true });
  const isAsked = await confirm.waitFor({ timeout: 4000 }).then(() => true, () => false);
  if (isAsked) await confirm.click();
  if (!(await toggle.evaluate((element) => element.checked))) throw new TikTokPostError("the AI label did not switch on");
}

const findDateBox = (page) => page.getByRole("combobox", { name: "Select date" });
const findTimeBox = (page) => page.getByRole("combobox", { name: "Select time" });
const formatDay = (publishTime, options) => new Intl.DateTimeFormat(LOCALE, options).format(publishTime);
const formatTwoDigits = (value) => String(value).padStart(2, "0");

/** The day and time TikTok shows, and the ones we want, written the same way. */
async function readPublishTime(page, publishTime) {
  const shown = `${(await findDateBox(page).innerText()).trim()} ${(await findTimeBox(page).innerText()).trim()}`;
  const wantedDay = formatDay(publishTime, { day: "numeric", month: "short", year: "numeric" });
  const wanted = `${wantedDay} ${formatTwoDigits(publishTime.getHours())}:${formatTwoDigits(publishTime.getMinutes())}`;

  return { shown, wanted };
}

/** Refuse the page when it shows another time than ours, since a post cannot be taken back once it is public. */
async function requirePublishTime(page, publishTime) {
  const { shown, wanted } = await readPublishTime(page, publishTime);
  if (shown !== wanted) throw new TikTokPostError(`TikTok shows ${shown} instead of ${wanted}`);
}

/** Pick the day and the time in TikTok's two boxes. */
async function choosePublishTime(page, publishTime) {
  // 1. the day, a month or two on when the calendar shows an earlier one
  await findDateBox(page).click();
  const dayName = formatDay(publishTime, { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  const day = page.getByRole("button", { name: dayName, exact: true });
  for (let step = 0; step < MONTH_STEPS && !(await day.isVisible()); step += 1) {
    await page.getByRole("button", { name: "Next month" }).click();
  }
  await day.click();

  // 2. the hour and the minute
  await findTimeBox(page).click();
  await page.getByRole("option", { name: `Hours ${formatTwoDigits(publishTime.getHours())}`, exact: true }).click();
  await page.getByRole("option", { name: `Minutes ${formatTwoDigits(publishTime.getMinutes())}`, exact: true }).click();
  await page.keyboard.press("Escape");
}

/** Choose the day and the time at which TikTok makes the post public, in this computer's own time zone. TikTok once
 *  changed 13:00 to 13:15 a moment after it was chosen, so the time must stay, and is chosen again when it does not. */
async function setPublishTime(page, publishTime) {
  // 1. choose "schedule"; the first time, TikTok asks whether it may keep the film
  await page.getByText(WORDS.schedule, { exact: true }).first().click();
  const allow = page.getByRole("button", { name: WORDS.allow, exact: true });
  const isAsked = await allow.waitFor({ timeout: 4000 }).then(() => true, () => false);
  if (isAsked) await allow.click();

  // 2. choose the time until it stays
  for (let attempt = 1; attempt <= TIME_TRIES; attempt += 1) {
    await choosePublishTime(page, publishTime);
    await page.waitForTimeout(TIME_SETTLE_MS);
    const { shown, wanted } = await readPublishTime(page, publishTime);
    if (shown === wanted) return;
  }
  await requirePublishTime(page, publishTime);
}

/** Fill in TikTok's upload page: the film, its caption, its cover, the label and the time it goes public. */
export async function fillUploadPage(page, { video, caption, cover, hasAiLabel, publishTime }) {
  if (publishTime && publishTime.getMinutes() % MINUTE_STEP !== 0) {
    throw new TikTokPostError(`TikTok plans a post in steps of ${MINUTE_STEP} minutes only`);
  }
  const firstPlanTime = publishTime && new Date(publishTime.getTime() - LONGEST_PLAN_MS);
  if (firstPlanTime && firstPlanTime > new Date()) {
    throw new TikTokPostError(`TikTok plans a post at most 30 days ahead: this time can be planned from ${firstPlanTime.toISOString()} on`);
  }
  await refuseCookiesWhenAsked(page);
  const input = page.locator('input[type="file"]').first();
  const isReady = await input.waitFor({ state: "attached", timeout: PAGE_WAIT_MS }).then(() => true, () => false);
  if (!isReady) throw new TikTokPostError("TikTok did not open its upload page: run `login` again");
  await input.setInputFiles(video);
  await page.getByText(WORDS.uploaded).first().waitFor({ timeout: UPLOAD_WAIT_MS });
  await closeHints(page);
  await writeCaption(page, caption);
  if (cover) await setCover(page, cover);
  if (hasAiLabel) await switchOnAiLabel(page);
  if (publishTime) await setPublishTime(page, publishTime);
  // last, since TikTok can still change the cover and the time after they were set
  if (cover) await requireCover(page, cover);
  if (publishTime) await requirePublishTime(page, publishTime);
}

/** Open TikTok's upload page, fill it in, and give me the page. A wrong cover starts a fresh page, since TikTok's cover
 *  box does not load a second time in the same one. */
export async function openFilledUploadPage(context, uploadRequest) {
  for (let attempt = 1; ; attempt += 1) {
    const page = await context.newPage();
    // the page's own text is enough, since the film's field is waited for below: on a slow line its last side files came after a minute, long after the field
    await page.goto(UPLOAD_ADDRESS, { waitUntil: "domcontentloaded", timeout: PAGE_WAIT_MS });
    try {
      await fillUploadPage(page, uploadRequest);
      return page;
    } catch (error) {
      // only a wrong cover is worth another page; the last page stays open for its picture
      if (!(error instanceof WrongCoverError) || attempt === COVER_TRIES) throw error;
      await page.close();
    }
  }
}

/** Tell me whether TikTok Studio's list, open on this page, shows a post whose caption starts with these words. The list
 * is loaded again when it does not, since it was once shown without the post that had just been planned. */
export async function isInList(page, captionStart, { waitMs = LIST_WAIT_MS } = {}) {
  for (let attempt = 1; attempt <= LIST_TRIES; attempt += 1) {
    if (await page.getByText(captionStart).first().waitFor({ timeout: waitMs }).then(() => true, () => false)) return true;
    if (attempt < LIST_TRIES) await page.reload();
  }

  return false;
}

/** Runs in the page: keeps every line that comes into it from now on, since TikTok takes the line with its reason away after some seconds. */
function keepNewLines() {
  window.newLineList = [];
  const keep = (node) => { const line = (node.innerText ?? node.textContent ?? "").trim(); if (line && !window.newLineList.includes(line)) window.newLineList.push(line); };
  new MutationObserver((changeList) => { for (const { addedNodes, target, type } of changeList) type === "characterData" ? keep(target) : addedNodes.forEach(keep); })
    .observe(document.body, { childList: true, characterData: true, subtree: true });
}

/** Wait until TikTok Studio's list opens after the post button was pressed. When TikTok does not take the post, stop and name every line it showed. */
export async function waitUntilTaken(page, button, { waitMs = POST_WAIT_MS, lookMs = LOOK_AGAIN_MS, pressPicture } = {}) {
  const mostLooks = Math.ceil(waitMs / lookMs);
  let lineList = [], freeLooks = 0;
  for (let look = 1; look <= mostLooks; look += 1) {
    await page.waitForTimeout(lookMs);
    if (LIST_ADDRESS.test(page.url())) return;
    // the page can be on its way to the list just now, and then answers neither question
    lineList = await page.evaluate(() => window.newLineList).catch(() => lineList);
    freeLooks = await button.isEnabled({ timeout: lookMs }).catch(() => false) ? freeLooks + 1 : 0;
    const isPlanFull = lineList.some((line) => line.includes(WORDS.planFull)), isGivenBack = freeLooks >= FREE_LOOKS;
    if (!isPlanFull && !isGivenBack && look < mostLooks) continue;
    if (pressPicture) await page.screenshot({ path: pressPicture });
    if (isPlanFull) throw new TikTokPostError("TikTok holds 30 planned posts and takes no more: nothing was planned; plan this one again once one of them is public");
    const why = isGivenBack ? "TikTok gave the button back and did not take the post" : `TikTok's list did not open within ${Math.round(waitMs / 1000)} s`;
    throw new TikTokPostError(`${why}. What it showed: ${lineList.map((line) => line.slice(0, MOST_LETTERS_OF_A_LINE)).join(" | ") || "nothing"}`);
  }
}

/** Press the post button once, and wait for TikTok Studio's list. It gives no link: a new post has none in the list
 * while TikTok reviews it, so the first link there is an older post's. */
export async function publish(page, { isScheduled = false, pressPicture } = {}) {
  await page.evaluate(keepNewLines);
  // found by its place, since its word is gone while it is busy
  const button = await page.getByRole("button", { name: isScheduled ? WORDS.plan : WORDS.publish, exact: true }).elementHandle();
  await button.click();
  await waitUntilTaken(page, button, { pressPicture });
  if (isScheduled) {
    // the post is planned by now; the list is only waited for so the picture of the page shows the time in it, so a
    // list that does not come is no failure, which would invite a second post
    await page.getByText(/\(GMT/).first().waitFor().then(() => true, () => false);
  }
}

/** Open a visible browser with the saved login, and give me its context. It carries none of the marks a program-driven
 * browser shows ("--enable-automation", navigator.webdriver, a hidden window): TikTok showed every video posted from
 * such a browser to nobody (0 views), and the same kind of video posted without them got views. */
export async function openBrowser() {
  const browser = await chromium.launch({
    channel: "chrome",
    headless: false,
    ignoreDefaultArgs: ["--enable-automation"],
    args: ["--disable-blink-features=AutomationControlled"],
  });
  const storageState = existsSync(LOGIN_FILE) ? LOGIN_FILE : undefined;

  return browser.newContext({ locale: LOCALE, storageState, viewport: { width: 1400, height: 1000 } });
}

/** Save the login so that only this computer's user can read it. */
async function saveLogin(context) {
  mkdirSync(TIKTOK_FOLDER, { recursive: true });
  await context.storageState({ path: LOGIN_FILE });
  chmodSync(LOGIN_FILE, 0o600);
}

/** Let the owner sign in, and save the login. */
async function login() {
  const context = await openBrowser();
  try {
    const page = await context.newPage();
    await page.goto(LOGIN_ADDRESS);
    console.log("Sign in to TikTok in the window that opened.");
    const deadline = Date.now() + LOGIN_WAIT_MS;
    const hasSession = async () => (await context.cookies("https://www.tiktok.com")).some(({ name }) => name === "sessionid");
    while (!(await hasSession())) {
      if (Date.now() > deadline) throw new TikTokPostError("nobody signed in within ten minutes");
      await page.waitForTimeout(1000);
    }
    await saveLogin(context);
    console.log(`saved ${LOGIN_FILE}`);
  } finally {
    await context.browser().close();
  }
}

/** Fill in the page, and post the video unless this is only a try. */
async function post({ video, captionFile, cover, hasAiLabel, isTry, publishTime }) {
  const caption = readFileSync(captionFile, "utf8").replace(/^﻿/, "").trim();
  const unwanted = JSON.parse(readFileSync(NEVER_CREDITED_FILE, "utf8")).names.filter((name) => caption.toLowerCase().includes(name.toLowerCase()));
  if (unwanted.length > 0) throw new TikTokPostError(`refused: the caption names ${unwanted.join(", ")}, which stands in no credits (never-credited.json); take it out`);
  if (!existsSync(LOGIN_FILE)) throw new TikTokPostError("there is no saved login: run `login` first");
  // named after the caption, since two sessions can post at the same time
  const pictureName = `last-page-${path.basename(captionFile, path.extname(captionFile))}.png`;
  const pressPicture = path.join(TIKTOK_FOLDER, pictureName.replace("last-page-", "after-press-")); // what TikTok answered
  const context = await openBrowser();
  try {
    const page = await openFilledUploadPage(context, { video, caption, cover, hasAiLabel, publishTime });
    if (isTry) console.log(`everything is filled in, and nothing is posted; see temp/tiktok/${pictureName}`);
    else if (publishTime) {
      await publish(page, { isScheduled: true, pressPicture });
      const isListed = await isInList(page, caption.split("\n")[0].slice(0, CAPTION_START_LETTERS).trim());
      console.log(`planned for ${publishTime.toISOString()}; see temp/tiktok/${pictureName}`);
      console.log(isListed ? "the list shows the post" : "the list does not show the post yet: look at TikTok Studio's list before you post it a second time");
    } else {
      await publish(page, { pressPicture });
      console.log("posted; find it in TikTok Studio's list by its caption once TikTok has reviewed it");
    }
    await saveLogin(context); // TikTok renews the login while it is used
  } finally {
    const lastPage = context.pages().at(-1);
    if (lastPage) await lastPage.screenshot({ path: path.join(TIKTOK_FOLDER, pictureName), fullPage: true });
    await context.browser().close();
  }
}

async function main() {
  const [command, ...rest] = process.argv.slice(2);
  const atIndex = rest.indexOf("--at");
  const publishTime = atIndex < 0 ? undefined : new Date(rest[atIndex + 1] ?? "");
  const fileList = rest.filter((word, index) => word !== "--ai-label" && (atIndex < 0 || (index !== atIndex && index !== atIndex + 1)));
  const [video, captionFile, cover] = fileList;
  const isPost = ["post", "try"].includes(command) && video && captionFile && !Number.isNaN(publishTime?.getTime());
  if (command !== "login" && !isPost) {
    console.error("usage: tiktok_post.mjs login | post <video.mp4> <caption.txt> [cover.png] [--ai-label] [--at <time>] | try ...");
    process.exit(2);
  }
  const missing = isPost ? [video, captionFile, cover].find((file) => file && !existsSync(file)) : undefined;
  try {
    if (missing) throw new TikTokPostError(`${missing} does not exist`);
    if (command === "login") await login();
    else await post({ video, captionFile, cover, hasAiLabel: rest.includes("--ai-label"), isTry: command === "try", publishTime });
  } catch (error) {
    if (!(error instanceof TikTokPostError)) throw error;
    console.error(error.message);
    process.exit(1);
  }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) await main();
