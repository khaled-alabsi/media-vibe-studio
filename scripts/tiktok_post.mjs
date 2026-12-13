// Posts a video on the owner's TikTok account in one command: film, caption with its tags, cover, and the post itself.
//
// Login, once in about 180 days: node scripts/tiktok_post.mjs login
//   Opens a browser window on TikTok's login page. The owner signs in, and the login is saved in
//   temp/tiktok/browser-login.json, which git ignores, so it is never pushed.
// Post:  node scripts/tiktok_post.mjs post <video.mp4> <caption.txt> [cover.png] [--ai-label]
//   The video is public at once. --ai-label switches on TikTok's "AI-generated content" label.
// Try:   node scripts/tiktok_post.mjs try <video.mp4> <caption.txt> [cover.png] [--ai-label]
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
const LOGIN_ADDRESS = "https://www.tiktok.com/login";              // where the owner signs in
const UPLOAD_ADDRESS = "https://www.tiktok.com/tiktokstudio/upload?from=webapp"; // TikTok Studio's upload page
const LOGIN_WAIT_MS = 10 * 60 * 1000;                              // our choice: ten minutes to sign in
const UPLOAD_WAIT_MS = 20 * 60 * 1000;                             // our choice: a large film on a slow line
const POST_WAIT_MS = 2 * 60 * 1000;                                // our choice: TikTok needed seconds
const LETTER_PAUSE_MS = 60;                                        // our choice: a tag is typed at a person's pace
const CAPTION_TRIES = 3;                                           // TikTok's editor once dropped a line that went in whole on the next try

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
  cancel: "Abbrechen",
  understood: "Verstanden",
  publish: "Veröffentlichen",
};

export class TikTokPostError extends Error {}

/** Close the hints TikTok lays over the page, and change none of the account's settings. */
async function closeHints(page) {
  for (const name of [WORDS.cancel, WORDS.understood]) {
    const button = page.getByRole("button", { name, exact: true }).last();
    // a hint comes only sometimes, so a missing one is right
    const isShown = await button.waitFor({ timeout: 4000 }).then(() => true, () => false);
    if (isShown) await button.click();
  }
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
      if (index < lineList.length - 1) await page.keyboard.press("Enter");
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
  const chooserPromise = page.waitForEvent("filechooser");
  await dialog.getByText(WORDS.uploadCover, { exact: true }).click();
  await (await chooserPromise).setFiles(cover);
  await dialog.getByRole("button", { name: "Uploaded cover image" }).waitFor();
  await dialog.getByRole("button", { name: WORDS.save, exact: true }).click();
  await dialog.waitFor({ state: "hidden" });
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

/** Fill in TikTok's upload page: the film, its caption, its cover and the label. */
export async function fillUploadPage(page, { video, caption, cover, hasAiLabel }) {
  const input = page.locator('input[type="file"]').first();
  const isReady = await input.waitFor({ state: "attached", timeout: 30000 }).then(() => true, () => false);
  if (!isReady) throw new TikTokPostError("TikTok did not open its upload page: run `login` again");
  await input.setInputFiles(video);
  await page.getByText(WORDS.uploaded).first().waitFor({ timeout: UPLOAD_WAIT_MS });
  await closeHints(page);
  await writeCaption(page, caption);
  if (cover) await setCover(page, cover);
  if (hasAiLabel) await switchOnAiLabel(page);
}

/** Press the post button once, and give me the new video's link. */
export async function publish(page) {
  await page.getByRole("button", { name: WORDS.publish, exact: true }).click();
  await page.waitForURL(/\/tiktokstudio\/content/, { timeout: POST_WAIT_MS });
  // the newest video stands first in the list
  const link = page.locator('a[href*="/video/"]').first();
  await link.waitFor();

  return link.evaluate((element) => element.href);
}

/** Open a browser with the saved login, and give me its context. */
async function openBrowser(isVisible) {
  const browser = await chromium.launch({ channel: "chrome", headless: !isVisible });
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
  const context = await openBrowser(true);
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
async function post({ video, captionFile, cover, hasAiLabel, isTry }) {
  if (!existsSync(LOGIN_FILE)) throw new TikTokPostError("there is no saved login: run `login` first");
  const caption = readFileSync(captionFile, "utf8").replace(/^﻿/, "").trim();
  const context = await openBrowser(false);
  const page = await context.newPage();
  try {
    await page.goto(UPLOAD_ADDRESS);
    await fillUploadPage(page, { video, caption, cover, hasAiLabel });
    if (isTry) console.log("everything is filled in, and nothing is posted");
    else console.log(`posted: ${await publish(page)}`);
    await saveLogin(context); // TikTok renews the login while it is used
  } finally {
    await page.screenshot({ path: path.join(TIKTOK_FOLDER, "last-page.png"), fullPage: true });
    await context.browser().close();
  }
}

async function main() {
  const [command, ...rest] = process.argv.slice(2);
  const [video, captionFile, cover] = rest.filter((word) => word !== "--ai-label");
  const isPost = ["post", "try"].includes(command) && video && captionFile;
  if (command !== "login" && !isPost) {
    console.error("usage: tiktok_post.mjs login | post <video.mp4> <caption.txt> [cover.png] [--ai-label] | try ...");
    process.exit(2);
  }
  const missing = isPost ? [video, captionFile, cover].find((file) => file && !existsSync(file)) : undefined;
  try {
    if (missing) throw new TikTokPostError(`${missing} does not exist`);
    if (command === "login") await login();
    else await post({ video, captionFile, cover, hasAiLabel: rest.includes("--ai-label"), isTry: command === "try" });
  } catch (error) {
    if (!(error instanceof TikTokPostError)) throw error;
    console.error(error.message);
    process.exit(1);
  }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) await main();
