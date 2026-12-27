// Tests the plan of a sport film before any picture of it exists: which shot stands from when to when, and what would look wrong.
// node scripts/song-videos/check_film_plan.mjs <mvs-sp folder> <effect> [<effect> ...] [--shots]
// The song is taken as even beats at the pace the film's own text names ("It has 145 beats a minute"). It names a shot that comes twice in a row, a photo or a
// clip that stands too long, a portrait that stands still for more than 2 seconds, a clip that ends before its shot, a run or an exercise that keeps one speed in the song's quiet and fast parts, and a place that no shot shows. Once the film's pictures are packed, it names each picture or
// clip a shot asks for that is not among them. `--shots` prints every shot.
import {existsSync, readFileSync} from "node:fs";
import path from "node:path";
import {pathToFileURL} from "node:url";

const LONGEST_SHOT = 10;       // seconds; the constitution, rule 18: "One picture held unchanged for more than about 10 seconds"
const LONGEST_STILL_FACE = 2;  // seconds; the style sport-film.md: "A portrait that stands still for longer than 2 seconds" shows a filmed face instead
const SAME_SPEED = "keeps one speed while the music gets faster: give its play a path and paces: [quiet, loud], the second one higher";
const CLIP_SECONDS = 4.83;   // what is left of a five second clip once `keep` took its first four frames away

const [folder, ...wordList] = process.argv.slice(2);
const effectList = wordList.filter((word) => !word.startsWith("--")), areShotsShown = wordList.includes("--shots");
const root = path.resolve(folder, "song_visualizer");
const load = (name) => import(pathToFileURL(path.join(root, "kit", name)).href);
const {buildCutter, findMissingPictures} = await load("sportfilm-film.js"), shotKit = await load("sportfilm-shots.js"), songKit = await load("song.js");

// The film's own text, run with a film that draws nothing: its cutter tells which shot comes when
async function layOut(effect) {
  const text = readFileSync(path.join(root, "scenes", `${effect}.js`), "utf8");
  const pace = Number(text.match(/has ([\d.]+) beats a minute/)?.[1]), secondList = [...text.matchAll(/[a-z]\w*: (\d+\.\d+)[,}\n]/g)].map((match) => Number(match[1]));
  if (!pace) throw new Error(`${effect}: its text does not say "has <number> beats a minute"`);
  const seconds = Math.max(...secondList) + 5, beatList = Array.from({length: Math.ceil((seconds * pace) / 60) + 1}, (_, number) => (number * 60) / pace);

  const body = text.replace(/^import .*$/gm, "").replace(/export async function \w+/, "return async function build");
  const kit = {...shotKit, ...songKit, buildCutter, ATHLETE_DICT: {}, PLACE_LIST: [], SCENE_DICT: {}, loadPictures: async () => ({}), loadScenes: async () => ({})};
  let shotDict;
  kit.buildFilm = (asked) => { ({shotDict} = asked); return {beatList, show() {}}; };
  const show = await new Function(...Object.keys(kit), body)(...Object.values(kit))({renderer: null, song: {seconds}});
  show.draw(seconds / 2, seconds / 2);
  return {shotDict, seconds, cutList: show.facts().cuts.split(", ").map((cut) => ({from: Number(cut.split(" ")[0]), name: cut.split(" ")[1].replace(/\d+$/, "")}))};
}

// What the film's shots ask for and its packed pictures lack; null while nothing of it is packed
async function findUnpacked(effect, shotDict) {
  if (!existsSync(path.join(root, "kit", `${effect}-pictures.js`))) return null;
  const {PLACE_LIST, ATHLETE_DICT} = await load(`${effect}-pictures.js`);
  const {SCENE_DICT = {}} = existsSync(path.join(root, "kit", `${effect}-scenes.js`)) ? await load(`${effect}-scenes.js`) : {};

  return findMissingPictures(shotDict, {placeDict: Object.fromEntries(PLACE_LIST.map((name) => [name, true])), bodyDict: ATHLETE_DICT, movingDict: SCENE_DICT});
}

let faults = 0;
for (const effect of effectList) {
  const {shotDict, seconds, cutList} = await layOut(effect), faultList = [];
  cutList.forEach(({from, name}, number) => {
    const long = (cutList[number + 1]?.from ?? seconds) - from, shot = shotDict[name], at = `${from.toFixed(1)} s, ${name}`;
    if (!shot) return faultList.push(`${at}: no such shot`);
    if (cutList[number + 1]?.name === name) faultList.push(`${at}: the same shot comes again right after it`);
    // a clip may go on in the next shot, from a nearer view, where this one left it
    const next = shotDict[cutList[number + 1]?.name], goesOn = shot.play?.path && shot.play.path.at(-1)[1] === next?.play?.path?.[0][1];
    if (shot.scene && shot.scene === next?.scene && !goesOn && cutList[number + 1].name !== name) faultList.push(`${at}: the next shot is the same clip`);
    if (long > LONGEST_SHOT) faultList.push(`${at}: stands for ${long.toFixed(1)} s`);
    // every film names its portrait "hero"; as a photo it may only flash by
    if (/hero$/.test(shot.place ?? "") && long > LONGEST_STILL_FACE) faultList.push(`${at}: the portrait stands still for ${long.toFixed(1)} s, show the filmed face`);
    if (shot.play?.speed &&(shot.play.from ?? 0) + long * shot.play.speed > CLIP_SECONDS) faultList.push(`${at}: the clip ends ${((shot.play.from ?? 0) + long * shot.play.speed - CLIP_SECONDS).toFixed(1)} s too early`);
  });
  for (const name of Object.keys(shotDict)) if (!cutList.some((cut) => cut.name === name)) faultList.push(`${name}: no moment of the song shows it`);
  // a clip that repeats is a run or an exercise: it gets faster where the song does. A bounced ball and a clip pressed into its shot follow the beats by themselves
  for (const [name, {scene, play = {}, tallPlay}] of Object.entries(shotDict)) {
    for (const one of [play, tallPlay ?? play]) {
      if (scene && !one.isWhole && !one.bounce && !(one.path && one.paces?.[0] < one.paces?.[1]) && !faultList.includes(`${name}: ${SAME_SPEED}`)) faultList.push(`${name}: ${SAME_SPEED}`);
    }
  }
  const unpackedList = await findUnpacked(effect, shotDict);
  faultList.push(...(unpackedList ?? []));
  if (areShotsShown) console.log(cutList.map((cut) => `${cut.from} ${cut.name}`).join(", "));
  console.log(`${effect}: ${cutList.length} shots, ${faultList.length ? `${faultList.length} faults\n  ${faultList.join("\n  ")}` : `RIGHT${unpackedList ? "" : ", its pictures are not packed yet"}`}`);
  faults += faultList.length;
}
process.exitCode = faults ? 1 : 0;
