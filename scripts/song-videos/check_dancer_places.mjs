// Names each part of a dancing video in which a dancer is pushed over the ground: her place moves on while her feet are in the picture, so she looks as if
// somebody picked her up and moved her. A dancer who appears in a new place at once is right, and so is one whose feet the picture does not show.
// node scripts/song-videos/check_dancer_places.mjs <mvs-sp folder> <effect> <song> [--only=wide|tall] [--from=0] [--to=180]
// It draws the whole song in small pictures, ten a second, wide and then tall, on this machine's graphics card, and ends with RIGHT or the list of the parts.
// It names each living plant that stands behind a dancer for three seconds or more too, since it then grows out of her head like feelers.
// It names each part in which the camera looks so steeply down on a dancer that she looks pressed flat: she is a picture that stands upright.
// It names each dance that starts again or runs backwards before the picture changes, in the scenes built on kit/dream-stage.js, whose dances follow no loop on the beat.
// It lists each dance that comes again in a later scene, for a person to weigh: such a dance is no fault, and the check still ends with RIGHT.
// It names each moment at which the one in front of two dancers near each other changes in a scene: an arm then jumps from behind the other dancer to before them.
// It also names each clip the scene asks for that is not packed, since the scene leaves such a clip out without a word.
// The song's measured beats are read from <mvs-sp folder>/temp/loved/<song>.json.
import {mkdir, readFile, writeFile} from "node:fs/promises";
import {createRequire} from "node:module";
import path from "node:path";
import {pathToFileURL} from "node:url";
import {findDancesSeenTwice, findFlatParts, findHiddenPlants, findPushedParts, findRepeatedDances, findSwappedDancers} from "./dancer_places.mjs";

const STEP = 0.1;            // seconds between two pictures
const AT_ONCE = 100;         // pictures in one call to the page
const SIZE_DICT = {wide: [320, 180], tall: [180, 320]};

const [folder, effect, song, ...wordList] = process.argv.slice(2);
const readWord = (name) => wordList.find((word) => word.startsWith(`--${name}=`))?.slice(name.length + 3);
if (!song) { console.error("say: check_dancer_places.mjs <mvs-sp folder> <effect> <song>"); process.exit(2); }
const root = path.resolve(folder), pageFolder = path.join(root, "temp", "dancer-places");
const {chromium} = createRequire(path.join(root, "package.json"))("playwright");
const features = JSON.parse(await readFile(path.join(root, "temp", "loved", `${song}.json`), "utf8"));
const from = Number(readWord("from") ?? 0), to = Math.min(features.seconds, Number(readWord("to") ?? features.seconds));

const threeFolder = pathToFileURL(path.join(root, "node_modules/three")).href;
const importMap = {imports: {three: `${threeFolder}/build/three.module.js`, "three/addons/": `${threeFolder}/examples/jsm/`}};
const pageText = `<!DOCTYPE html><meta charset="utf-8"><script type="importmap">${JSON.stringify(importMap)}</script><body style="margin:0"><script type="module">
import * as THREE from "three";
import {Song, buildRandom} from "../../song_visualizer/kit/song.js";
const renderer = new THREE.WebGLRenderer({antialias: false, powerPreference: "high-performance"});
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.toneMapping = THREE.NeutralToneMapping;
document.body.prepend(renderer.domElement);
let scene, song;
const missingSet = new Set();
globalThis.watchMissingClip = (name) => missingSet.add(name);
window.places = {
  listMissingClips: () => [...missingSet],
  async load(features) {
    song = new Song(features);
    const build = Object.values(await import("../../song_visualizer/scenes/${effect}.js")).find((one) => typeof one === "function");
    scene = await build({renderer, song, random: buildRandom(7 + ${effect.length}), study: null});
  },
  // where each dancer stands in the pictures of these seconds; a picture is drawn in several passes, and the last one counts
  read(secondList) {
    return secondList.map((t) => {
      const seen = new Map();
      let plants = [], eye = {x: 0, z: 0}, isCovered = false, count = 0;
      globalThis.watchDancer = (place) => seen.set(place.id, {...place, drawn: count++});
      globalThis.watchPlants = ({x, z}, plantList) => { eye = {x, z}; plants = plantList; };
      globalThis.watchFilm = () => { isCovered = true; };
      scene.draw(t, song.at(t));
      // a living plant is drawn like a dancer, and is none
      return {t, eye, isCovered, plants, dancers: [...seen.values()].filter((one) => !plants.some(({x, z}) => x === one.x && z === one.z))};
    });
  },
};
</script></body>`;
await mkdir(pageFolder, {recursive: true});
const pageFile = path.join(pageFolder, `${effect}.html`);
await writeFile(pageFile, pageText);

const browser = await chromium.launch({args: ["--allow-file-access-from-files", `--use-angle=${process.platform === "win32" ? "d3d11" : "metal"}`, "--enable-gpu", "--ignore-gpu-blocklist"]});
let faultCount = 0, hiddenCount = 0, flatCount = 0, repeatedCount = 0, seenTwiceCount = 0, swappedCount = 0;
const missingSet = new Set();
for (const [shape, [width, height]] of Object.entries(SIZE_DICT)) {
  if ((readWord("only") ?? shape) !== shape) continue;
  const page = await browser.newPage({viewport: {width, height}});
  page.setDefaultTimeout(170000);
  const errorList = [];
  page.on("pageerror", (error) => errorList.push(String(error)));
  await page.goto(pathToFileURL(pageFile).href);
  await page.waitForFunction(() => window.places, null, {timeout: 30000}).catch(() => errorList.push("the page did not start"));
  if (!errorList.length) await page.evaluate((one) => window.places.load(one), features).catch((error) => errorList.push(error.message));
  if (errorList.length) { console.error(`STOPPED: ${errorList[0]}`); await browser.close(); process.exit(1); }
  const secondList = Array.from({length: Math.floor((to - from) / STEP)}, (_, number) => Math.round((from + number * STEP) * 1000) / 1000), pictureList = [];
  for (let first = 0; first < secondList.length; first += AT_ONCE) pictureList.push(...await page.evaluate((part) => window.places.read(part), secondList.slice(first, first + AT_ONCE)));
  for (const name of await page.evaluate(() => window.places.listMissingClips())) missingSet.add(name);
  await page.close();
  const seenCount = pictureList.filter(({dancers}) => dancers.length).length, pushedList = findPushedParts(pictureList), hiddenList = findHiddenPlants(pictureList), flatList = findFlatParts(pictureList), repeatedList = findRepeatedDances(pictureList), seenTwiceList = findDancesSeenTwice(pictureList), swappedList = findSwappedDancers(pictureList);
  faultCount += pushedList.length;
  swappedCount += swappedList.length;
  seenTwiceCount += seenTwiceList.length;
  repeatedCount += repeatedList.length;
  flatCount += flatList.length;
  hiddenCount += hiddenList.length;
  console.log(`${effect} ${shape}: ${pictureList.length} pictures, a dancer in ${seenCount} of them`);
  for (const part of pushedList) console.log(`  PUSHED ${part.from.toFixed(1)} to ${part.to.toFixed(1)} s: ${part.dancers} dancer${part.dancers > 1 ? "s" : ""}, up to ${part.way.toFixed(2)} of her height far, ${part.pace.toFixed(2)} a second`);
  for (const part of repeatedList) console.log(`  STARTS AGAIN OR RUNS BACKWARDS at ${part.at.toFixed(1)} s: the dance of ${part.dancers} dancer${part.dancers > 1 ? "s" : ""}, in the scene that began at ${part.from.toFixed(1)} s`);
  for (const part of seenTwiceList) console.log(`  SEEN BEFORE at ${part.at.toFixed(1)} s: the dance ${part.name}, which was first seen at ${part.first.toFixed(1)} s`);
  for (const part of flatList) console.log(`  PRESSED FLAT ${part.from.toFixed(1)} to ${part.to.toFixed(1)} s: the camera looks down on her at up to ${part.steep.toFixed(0)} degrees`);
  for (const part of swappedList) console.log(`  CHANGE PLACES at ${part.at.toFixed(1)} s: the other one of two dancers is in front from here on, in the scene that began at ${part.from.toFixed(1)} s`);
  for (const part of hiddenList) console.log(`  BEHIND HER ${part.from.toFixed(1)} to ${part.to.toFixed(1)} s: ${part.clip}, in the shot from ${part.shot.from.toFixed(1)} to ${part.shot.to.toFixed(1)} s; ${part.freeX === null ? "no place at this distance is free" : `free at x ${part.freeX}`}`);
}
await browser.close();
if (faultCount) console.log(`${faultCount} parts to change: hide her feet, let her appear in the new place, or lay an effect over the change`);
if (hiddenCount) console.log(`${hiddenCount} plants behind her: give each another place for that shot (\`moved\` in the scene's LIVING_LIST)`);
if (flatCount) console.log(`${flatCount} parts seen too steeply from above: lower the camera there or take it further away, to 50 degrees at most`);
if (repeatedCount) console.log(`${repeatedCount} dances that start again or run backwards in the same scene: give showDancer the \`scene\` [from, to] it plays in, or change the picture or the dance when it ends`);
if (swappedCount) console.log(`${swappedCount} times the one in front changes: set one dancer clearly nearer to the camera for the whole scene`);
if (seenTwiceCount) console.log(`${seenTwiceCount} dances that come again in a later scene: keep each one that has a reason, such as the same chorus, and change one that feels like the same picture`);
if (!faultCount && !hiddenCount && !flatCount && !repeatedCount && !swappedCount) console.log(missingSet.size ? "her places are right" : "RIGHT");
if (missingSet.size) console.log(`MISSING CLIPS, the video leaves them out: ${[...missingSet].join(" ")}. Film and pack them, or mend their names in the scene`);
process.exitCode = faultCount || hiddenCount || flatCount || repeatedCount || swappedCount || missingSet.size ? 1 : 0;
