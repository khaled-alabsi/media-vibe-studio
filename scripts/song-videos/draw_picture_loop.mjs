// Makes a video of one still picture that comes alive slowly and repeats with no seam: a sleeper breathes, stars twinkle, mist and clouds drift, water moves, rain falls.
// node scripts/song-videos/draw_picture_loop.mjs <mvs-sp folder> <looks.json> <name> <out.mp4 | out.jpg> [--seconds=60] [--size=1920x1080] [--fps=30] [--at=0,0.25,0.5]
// looks.json holds for each name its `picture` (a path beside the file, or a whole one) and its look: picture_loop_page.html says what a look can hold.
// With an .mp4 it draws the whole loop, with a .jpg only the moments of --at (shares of the loop) side by side. It ends with LOOP DRAWN and the difference between the loop's
// last picture and its first one, beside the usual difference between two pictures: far more than that would be seen as a jump.
import {spawn} from "node:child_process";
import {readFile} from "node:fs/promises";
import {createRequire} from "node:module";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";

const [spFolder, looksFile, name, out, ...wordList] = process.argv.slice(2);
if (!out) { console.error("say: draw_picture_loop.mjs <mvs-sp folder> <looks.json> <name> <out.mp4 | out.jpg>"); process.exit(2); }
const readWord = (word, standard) => wordList.find((one) => one.startsWith(`--${word}=`))?.slice(word.length + 3) ?? standard;
const {picture, ...look} = JSON.parse(await readFile(looksFile, "utf8"))[name] ?? {};
if (!picture) { console.error(`STOPPED: ${looksFile} has no picture named ${name}`); process.exit(2); }
const [width, height] = readWord("size", "1920x1080").split("x").map(Number), seconds = Number(readWord("seconds", "60")), fps = Number(readWord("fps", "30"));

const {chromium} = createRequire(path.join(path.resolve(spFolder), "package.json"))("playwright");
const browser = await chromium.launch({args: ["--allow-file-access-from-files", `--use-angle=${process.platform === "win32" ? "d3d11" : "metal"}`, "--enable-gpu", "--ignore-gpu-blocklist"]});
const page = await browser.newPage({viewport: {width: 640, height: 360}});
page.setDefaultTimeout(170000);
await page.goto(pathToFileURL(path.join(path.dirname(fileURLToPath(import.meta.url)), "picture_loop_page.html")).href);
await page.evaluate(([address, own, wide, high]) => window.loop.load(address, own, wide, high), [pathToFileURL(path.resolve(path.dirname(looksFile), picture)).href, look, width, height]);
const draw = async (share) => Buffer.from(await page.evaluate((one) => window.loop.draw(one), share), "base64");
const run = (argumentList) => {
  const child = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-c:v", "mjpeg", ...argumentList], {stdio: ["pipe", "inherit", "inherit"]});
  return {child, add: (picture_) => new Promise((resolve) => { child.stdin.write(picture_, resolve); }), end: () => new Promise((resolve, reject) => { child.on("close", (code) => (code ? reject(new Error(`ffmpeg ended with ${code}`)) : resolve())); child.stdin.end(); })};
};

if (out.endsWith(".jpg")) {
  const shareList = readWord("at", "0,0.25,0.5,0.75").split(",").map(Number), sheet = run(["-i", "-", "-vf", `scale=960:-1,tile=2x${Math.ceil(shareList.length / 2)}`, "-frames:v", "1", "-q:v", "2", out]);
  for (const share of shareList) await sheet.add(await draw(share));
  await sheet.end();
} else {
  // A key picture every two seconds at few bits made the dark sky pump: the slow drift stood still and jumped at each one. So: one key picture at the start of
  // the loop, more bits, and most of them for the dark parts (aq-mode 3)
  const count = Math.round(seconds * fps);
  const film = run(["-r", String(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-aq-mode", "3", "-maxrate", "8000k", "-bufsize", "16000k", "-pix_fmt", "yuv420p", "-g", String(count), "-keyint_min", String(count), "-sc_threshold", "0", "-bf", "2", "-r", String(fps), out]);
  for (let number = 0; number < count; number += 1) { await film.add(await draw(number / count)); if (number % 300 === 0) console.log(`${number} of ${count}`); }
  await film.end();
  const measure = (one, two) => page.evaluate(async ([first, second]) => {
    const read = async (share) => { const image = new Image(); image.src = `data:image/jpeg;base64,${window.loop.draw(share)}`; await image.decode(); const sheet = Object.assign(document.createElement("canvas"), {width: 480, height: 270}), pen = sheet.getContext("2d"); pen.drawImage(image, 0, 0, 480, 270); return pen.getImageData(0, 0, 480, 270).data; };
    const a = await read(first), b = await read(second);
    return a.reduce((sum, value, place) => sum + Math.abs(value - b[place]), 0) / a.length;
  }, [one, two]);
  const seam = await measure((count - 1) / count, 0), usual = Math.max(await measure(0.1, 0.1 + 1 / count), await measure(0.4, 0.4 + 1 / count), await measure(0.7, 0.7 + 1 / count));
  console.log(`last to first picture: ${seam.toFixed(3)}, usual: ${usual.toFixed(3)}`);
  if (seam > usual * 2) { console.error("STOPPED: the end does not flow into the start, some movement makes no whole turns"); process.exit(1); }
}
await browser.close();
console.log(`LOOP DRAWN ${out}`);
