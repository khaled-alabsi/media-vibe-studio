// Tests the plan of a dancing video: which move is danced in which part of the song, before anything is drawn.
// node scripts/song-videos/check_dance_plan.mjs <mvs-sp folder> <effect> --beat=<seconds between two beats of the song> [--moves]
// With `--beat` it also names a video in which she never dances 12 seconds alone, without a loop and without a cut.
// It runs the scene's own parts and shots beat by beat, wide and tall, with nothing on the screen. It names a move that comes in too many parts, a video with too few
// dances, a move a shot asks for that the scene does not have, and one that nobody dances. `--moves` prints the parts of each move, by the beat a part starts at.
import {readFileSync} from "node:fs";
import path from "node:path";
import {pathToFileURL} from "node:url";

const MOST_PARTS = 3;      // parts of the song one move comes in; the style dancing-music.md, "Song idea"
const FEWEST_DANCES = 8;   // filmed dances of a video; the same place
const LAST_BEATS = 16;     // the song's last part has no next one to end it
const SOLO_SECONDS = 12;   // she alone in one filmed dance; the same style, "What every video of this style keeps"

const [folder, effect, ...wordList] = process.argv.slice(2);
const beatSeconds = Number(wordList.find((word) => word.startsWith("--beat="))?.slice(7) ?? 0);
const root = path.resolve(folder, "song_visualizer");
const load = (name) => import(pathToFileURL(path.join(root, "kit", name)).href);
const kit = {...(await load("song.js")), ...(await load("dancing-plan.js"))};

// Stands for everything a scene brings along to draw with; whatever is asked of it is one of it again
const nothing = new Proxy(function () {}, {get: (_, name) => (name === Symbol.toPrimitive ? () => 0 : nothing), apply: () => nothing, construct: () => nothing});

// The scene's text without what it brings along and without the part that draws
const text = readFileSync(path.join(root, "scenes", `${effect}.js`), "utf8");
const broughtList = [...text.matchAll(/^import (?:\* as (\w+)|\{([^}]*)\}|(\w+)) from/gm)].flatMap(([, whole, list, single]) => (list ?? whole ?? single).split(",").map((name) => name.trim().split(" as ").at(-1)).filter(Boolean));
const body = `${text.replace(/^import [^;]*;$/gm, "").replace(/^export (?=async function|function)/gm, "")}\nreturn {MOVE_DICT, PART_LIST};`;
const nameList = [...new Set(broughtList)];
const {MOVE_DICT, PART_LIST} = new Function(...nameList, body)(...nameList.map((name) => kit[name] ?? nothing));

const partSetDict = {}, faultSet = new Set();
PART_LIST.forEach((part, number) => {
  const long = (PART_LIST[number + 1]?.from ?? part.from + LAST_BEATS) - part.from;
  for (let beat = 0; beat < long; beat += 0.5) {
    const {shot, inShot, share} = kit.findShot(part.shots, beat);
    for (const isTall of [false, true]) {
      for (const {move} of shot.lay({beat, inShot, share, isTall, colours: {left: [1, 1, 1], right: [1, 1, 1]}})) {
        if (MOVE_DICT[move]) (partSetDict[move] ??= new Set()).add(part.from);
        else faultSet.add(`beat ${part.from + beat}: a shot asks for the move "${move}", which the scene does not have`);
      }
    }
  }
});

// The long solo: how many seconds one dancer alone dances one move in one view before it would begin again
const findSoloSeconds = () => {
  let longest = 0;
  for (const [number, part] of PART_LIST.entries()) {
    const long = (PART_LIST[number + 1]?.from ?? part.from + LAST_BEATS) - part.from;
    for (const isTall of [false, true]) {
      let first = 0, before = null;
      for (let beat = 0; beat <= long; beat += 0.5) {
        const {shot, inShot, share} = beat < long ? kit.findShot(part.shots, beat) : {};
        const danced = shot?.lay({beat, inShot, share, isTall, colours: {left: [1, 1, 1], right: [1, 1, 1]}}) ?? [], own = danced.length === 1 ? danced[0] : null, step = MOVE_DICT[own?.move];
        const round = step ? Math.floor((beat * (own.pace ?? 1) - (own.late ?? 0) * (own.pace ?? 1)) / step.beats) : 0, now = step && !step.isBack ? [own.move, round, beat - inShot] : null;      // a view that begins again is a cut too
        if (before && now && before.every((value, place) => value === now[place])) continue;
        if (before) longest = Math.max(longest, (beat - first) * beatSeconds);
        [first, before] = [beat, now];
      }
    }
  }
  return longest;
};
if (beatSeconds) {
  const seconds = findSoloSeconds();
  if (seconds < SOLO_SECONDS) faultSet.add(`the longest solo without a loop or a cut lasts ${seconds.toFixed(1)} seconds, ${SOLO_SECONDS} at least: she alone, one filmed dance, one view`);
}

const danceList =[...new Set(Object.values(MOVE_DICT).map(({clip}) => clip))];
if (danceList.length < FEWEST_DANCES) faultSet.add(`${danceList.length} dances, ${FEWEST_DANCES} at least: film more of them`);
for (const move of Object.keys(MOVE_DICT)) {
  const partList = [...(partSetDict[move] ?? [])];
  if (!partList.length) faultSet.add(`${move}: nobody dances it`);
  if (partList.length > MOST_PARTS) faultSet.add(`${move}: comes in ${partList.length} parts of the song (beats ${partList.join(", ")}), ${MOST_PARTS} at most, let another move take its place`);
  if (wordList.includes("--moves")) console.log(`${move} (${MOVE_DICT[move].clip}): ${partList.join(", ")}`);
}
const faultList = [...faultSet];
console.log(`${effect}: ${danceList.length} dances, ${Object.keys(MOVE_DICT).length} moves, ${PART_LIST.length} parts, ${faultList.length ? `${faultList.length} faults\n  ${faultList.join("\n  ")}` : "RIGHT"}`);
process.exitCode = faultList.length ? 1 : 0;
