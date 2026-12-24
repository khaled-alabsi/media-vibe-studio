// Stills of the effect `burnout` alone. Run from the repository's root:
// node temp/burnout/stills.mjs <seed> <width>x<height> <name> <seconds,... | from:to:step | song | none> [order|plan|study]
// `song`: thirty moments over the song. `order`: every second is drawn twice, the second time from the last to the first, and compared.
// `plan`: prints the events and views. `study`: one machine with its rider alone in grey light (study.js); the seconds are then view numbers.
import {writeFile, readFile} from "node:fs/promises";
import {createRequire} from "node:module";
import path from "node:path";
import {pathToFileURL} from "node:url";

const [seed, size, name, times, mode = ""] = process.argv.slice(2);
const [width, height] = size.split("x").map(Number);
const repo = process.cwd();
const {chromium} = createRequire(path.join(repo, "package.json"))("playwright");
const three = pathToFileURL(path.join(repo, "node_modules/three")).href;
const folder = path.join(repo, "temp/burnout");
const features = await readFile(path.join(repo, "temp/loved/street-fire.json"), "utf8");
const [builder, module] = mode === "study" ? ["buildStudy", "./study.js"] : ["buildBurnout", "../../song_visualizer/scenes/burnout.js"];
const file = path.join(folder, `stills-${name}.html`);
await writeFile(file, `<!DOCTYPE html><meta charset="utf-8"><script type="importmap">{"imports":{"three":"${three}/build/three.module.js","three/addons/":"${three}/examples/jsm/"}}</script>
<style>body{margin:0;overflow:hidden}canvas{display:block}</style><body><script type="module">
import * as THREE from "three";
import {Song, buildRandom} from "../../song_visualizer/kit/song.js";
import {${builder}} from "${module}";
const renderer = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true, powerPreference: "high-performance"});
renderer.setPixelRatio(1);
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.toneMapping = THREE.NeutralToneMapping;
document.body.prepend(renderer.domElement);
window.start = (features) => {
  const song = new Song(features);
  const scene = ${builder}({renderer, song, random: buildRandom(${Number(seed)} * 7 + "burnout".length)});
  window.plan = scene.plan;
  window.force = (shot) => scene.force(shot);
  const gl = renderer.getContext();
  const pixel = new Uint8Array(4);
  window.drawAt = (t) => {
    const from = performance.now();
    scene.draw(t, song.at(t));
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
    return Math.round(performance.now() - from);
  };
};
window.ready = true;
</script>`);
const browser = await chromium.launch({args: ["--allow-file-access-from-files", "--use-angle=metal", "--enable-gpu", "--ignore-gpu-blocklist"], timeout: 100000});
const page = await browser.newPage({viewport: {width, height}});
page.setDefaultTimeout(100000);
const errorList = [];
page.on("pageerror", (error) => errorList.push(error.stack ?? String(error)));
page.on("console", (message) => ["error", "warning"].includes(message.type()) && !message.text().includes("ReadPixels") && errorList.push(message.text().slice(0, 2500)));
const stop = async () => {
  if (!errorList.length) return;
  console.error(errorList.slice(0, 5).join("\n"));
  await browser.close();
  process.exit(1);
};
await page.goto(pathToFileURL(file).href);
await page.waitForFunction(() => window.ready, null, {timeout: 60000}).catch(() => errorList.push("the page did not start"));
await stop();
const started = Date.now();
await page.evaluate((text) => window.start(JSON.parse(text)), features).catch((error) => errorList.push(error.message));
await stop();
console.log(`built in ${Date.now() - started} ms`);
if (mode === "plan") console.log(JSON.stringify(await page.evaluate(() => window.plan)));
let list = [];
if (times === "song") list = Array.from({length: 30}, (_, number) => +(2 + number * 6.05).toFixed(2));
else if (times.includes(":")) {
  const [from, to, step] = times.split(":").map(Number);
  list = Array.from({length: Math.floor((to - from) / step + 1e-6) + 1}, (_, number) => +(from + number * step).toFixed(3));
} else if (times !== "none") list = times.split(",").map(Number);
// `view=name:hero:start` holds one view of the road
if (mode.startsWith("view=")) {
  const [view, hero, start] = mode.slice(5).split(":");
  await page.evaluate((shot) => window.force(shot), {name: view, hero: Number(hero), t: Number(start), side: 1});
}
const firstDict = new Map();
const spent = [];
let number = 0;
for (const second of list) {
  spent.push(await page.evaluate((t) => window.drawAt(t), second));
  await stop();
  number += 1;
  const picture = await page.screenshot({path: path.join(folder, `${name}-${String(number).padStart(3, "0")}.jpg`), type: "jpeg", quality: 88});
  if (mode === "order") firstDict.set(second, picture);
}
if (mode === "order") {
  for (const second of [...list].reverse()) {
    await page.evaluate((t) => window.drawAt(t), second);
    const picture = await page.screenshot({type: "jpeg", quality: 88});
    console.log(second, picture.equals(firstDict.get(second)) ? "same" : "DIFFERENT");
  }
}
const sorted = [...spent].sort((one, two) => one - two);
if (spent.length) console.log(`${list.length} stills, ms a frame: median ${sorted[Math.floor(sorted.length / 2)]}, most ${sorted.at(-1)}`);
await browser.close();
