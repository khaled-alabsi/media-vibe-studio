// Draws stills of the effect `boxbeast` and lays them on one sheet. It runs on the PC, started from the Mac by draw_stills_on_pc.sh.
// node temp/boxbeast/stills.mjs --stills 5,20 [--size 960x540] [--sheet name] [--cols 4] [--cell 480] [--study views] [--seed 1]
//   [--features song] [--facts] [--time] [--check] [--scan from,to,step] [--smear 4]
import {execFileSync} from "node:child_process";
import {readFile, rm, writeFile} from "node:fs/promises";
import {createRequire} from "node:module";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {parseArgs} from "node:util";

const FOLDER = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(FOLDER, "../..");
const MOST_STILLS = 40;               // the coordinator's limit for one run
const {values: options} = parseArgs({options: {stills: {type: "string", default: ""}, size: {type: "string", default: "960x540"}, seed: {type: "string", default: "1"},
  sheet: {type: "string", default: "one"}, cols: {type: "string", default: "4"}, cell: {type: "string", default: ""}, study: {type: "string", default: ""},
  features: {type: "string", default: "monster-in-me"}, facts: {type: "boolean", default: false}, scan: {type: "string", default: ""},
  check: {type: "boolean", default: false}, time: {type: "boolean", default: false}, card: {type: "string", default: "RTX 3060"}, smear: {type: "string", default: "1"}}});

const {chromium} = createRequire(path.join(REPO, "package.json"))("playwright");
const [width, height] = options.size.split("x").map(Number);
const features = JSON.parse(await readFile(path.join(REPO, `temp/loved/${options.features}.json`), "utf8"));
const threeFolder = pathToFileURL(path.join(REPO, "node_modules/three")).href;
const importMap = {imports: {three: `${threeFolder}/build/three.module.js`, "three/addons/": `${threeFolder}/examples/jsm/`}};
const pageFile = path.join(FOLDER, "page.built.html");
await writeFile(pageFile, (await readFile(path.join(FOLDER, "page.html"), "utf8")).replace("<!--IMPORT MAP-->", `<script type="importmap">${JSON.stringify(importMap)}</script>`));

const cardArguments = [];
if (process.platform === "win32") {
  // the other card of the PC is another worker's: the browser is put on the named one
  const ask = `Get-ChildItem HKLM:\\SOFTWARE\\Microsoft\\DirectX | ForEach-Object { Get-ItemProperty $_.PSPath } | Where-Object { $_.Description -like '*${options.card}*' -and $_.AdapterLuid } | ForEach-Object { $_.AdapterLuid }`;
  const number = BigInt(execFileSync("powershell", ["-NoProfile", "-Command", ask], {encoding: "utf8"}).trim().split(/\s+/)[0] || 0);
  if (!number) throw new Error(`there is no graphics card named ${options.card}`);
  cardArguments.push(`--use-adapter-luid=${number >> 32n},${number & 0xffffffffn}`);
}
const browser = await chromium.launch({args: ["--allow-file-access-from-files", `--use-angle=${process.platform === "win32" ? "d3d11" : "metal"}`, "--enable-gpu", "--ignore-gpu-blocklist", ...cardArguments]});
const page = await browser.newPage({viewport: {width, height}});
page.setDefaultTimeout(170000);
const errorList = [];
page.on("pageerror", (error) => errorList.push(error.stack || String(error)));
page.on("console", (message) => { if (message.type() === "error") errorList.push(message.text().slice(0, 2400)); else if (message.type() === "log") console.log(message.text()); });
const stopOnError = async () => {
  const fatal = errorList.filter((text) => !/GPU stall due to ReadPixels/.test(text));
  if (!fatal.length) return;
  await browser.close();
  console.error(fatal.slice(0, 4).join("\n"));
  process.exit(1);
};
await page.goto(pathToFileURL(pageFile).href);
await page.waitForFunction(() => window.visualizer, null, {timeout: 30000}).catch(() => errorList.push("the page did not start"));
await stopOnError();
const started = Date.now();
await page.evaluate(([song, seed, only]) => window.visualizer.load(song, seed, only), [features, Number(options.seed), options.study || ""]).catch((error) => errorList.push(error.message));
await stopOnError();
console.log(`built in ${((Date.now() - started) / 1000).toFixed(1)} s`);
if (options.facts) console.log(JSON.stringify(await page.evaluate(() => window.visualizer.facts())));
const list = options.stills.split(",").filter(Boolean).map(Number);
if (list.length > MOST_STILLS) { console.error(`at most ${MOST_STILLS} stills a run`); process.exit(2); }
const shot = async (second, extra) => {
  await page.evaluate(([t, open, count]) => (count > 1 ? window.visualizer.drawSmeared(t, open, count) : window.visualizer.draw(t)),
    [second, 0.5 / features.fps, Number(options.smear)]).catch((error) => errorList.push(error.message));
  await stopOnError();
  return page.screenshot(extra);
};
if (options.scan) {
  const [from, to, step] = options.scan.split(",").map(Number);
  const moments = [];
  for (let t = from; t <= to + 1e-6; t += step) moments.push(Math.round(t * 1000) / 1000);
  const found = await page.evaluate((part) => window.visualizer.check(part), moments).catch((error) => { errorList.push(error.message); return []; });
  await stopOnError();
  // `near`: the free way round the eye, in the units of the world; under its least the eye is in or against a wall
  const bad = found.filter((one) => one.near < one.least);
  const worst = found.reduce((best, one) => (one.near - one.least < best.near - best.least ? one : best), found[0]);
  console.log(`scan ${found.length} moments: worst free way ${worst.near.toFixed(4)} at ${worst.t} (${worst.view}); ${bad.length} too near ${bad.slice(0, 40).map((one) => `${one.t}:${one.view}`).join(" ")}`);
}
if (options.time) {
  const spent = [];
  for (const second of list) spent.push(await page.evaluate((t) => window.visualizer.time(t), second));
  await stopOnError();
  console.log(`ms a frame: ${spent.map((ms) => ms.toFixed(0)).join(" ")}`);
}
if (options.check) {
  const first = [];
  for (const second of list) first.push(await shot(second, {type: "png"}));
  const different = [];
  const judge = await browser.newPage();
  for (let n = list.length - 1; n >= 0; n -= 1) {
    const again = await shot(list[n], {type: "png"});
    if (first[n].equals(again)) continue;
    const found = await judge.evaluate(async (pair) => {
      const read = async (text) => {
        const image = await createImageBitmap(await (await fetch(`data:image/png;base64,${text}`)).blob());
        const pen = new OffscreenCanvas(image.width, image.height).getContext("2d");
        pen.drawImage(image, 0, 0);
        return pen.getImageData(0, 0, image.width, image.height);
      };
      const [one, two] = await Promise.all(pair.map(read));
      let count = 0, most = 0;
      for (let k = 0; k < one.data.length; k += 4) {
        const by = Math.max(Math.abs(one.data[k] - two.data[k]), Math.abs(one.data[k + 1] - two.data[k + 1]), Math.abs(one.data[k + 2] - two.data[k + 2]));
        most = Math.max(most, by);
        if (by > 8) count += 1;
      }
      return {count, most};
    }, [first[n].toString("base64"), again.toString("base64")]);
    different.push(`${list[n]}: ${found.count} px by more than 8, most ${found.most};`);
  }
  console.log(`drawn in another order: ${different.length} of ${list.length} moments differ ${different.join(" ")}`);
}
if (!options.check && !options.time && !options.scan) {
  const fileList = [];
  for (const [number, second] of list.entries()) {
    const file = path.join(FOLDER, `s-${options.sheet}-${String(number).padStart(3, "0")}.jpg`);
    await shot(second, {path: file, type: "jpeg", quality: 92});
    fileList.push(file);
  }
  if (fileList.length > 1) {
    const cols = Number(options.cols);
    const cellWide = Number(options.cell) || (width > height ? 480 : 270);
    const cellHigh = Math.round((cellWide * height) / width);
    const sheet = await browser.newPage({viewport: {width: cellWide * cols, height: cellHigh * Math.ceil(fileList.length / cols)}});
    const cellList = await Promise.all(fileList.map(async (file, number) => `<div style="position:relative;width:${cellWide}px;height:${cellHigh}px"><img src="data:image/jpeg;base64,${(await readFile(file)).toString("base64")}" style="width:100%;height:100%;display:block"><span style="position:absolute;left:3px;top:2px;font:14px monospace;color:#ff0;background:#000a">${list[number]}</span></div>`));
    await sheet.setContent(`<body style="margin:0;display:flex;flex-wrap:wrap;width:${cellWide * cols}px;background:#000">${cellList.join("")}</body>`);
    await sheet.screenshot({path: path.join(FOLDER, `${options.sheet}.jpg`), type: "jpeg", quality: 88});
    for (const file of fileList) await rm(file);
  }
}
await browser.close();
