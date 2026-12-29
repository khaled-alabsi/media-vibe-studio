// Tests the plan of a sport film before any picture of it exists: which shot stands from when to when, and what would look wrong.
// node scripts/song-videos/check_film_plan.mjs <mvs-sp folder> <effect> [<effect> ...] [--shots] [--song=<sound file>]
// It reads the song's sound (with ffmpeg, from the song library or `--song=`) and names each shot of a place alone over a part in which the band is silent.
// The song is taken as even beats at the pace the film's own text names ("It has 145 beats a minute"). A song of more than 180 is heard at half its pace, and its
// film counts every second beat, so its text says that too ("It has 194 beats a minute, and the film counts 97"); bring_song_to_pc.sh prints the counted beats.
// The check names a shot that comes twice in a row, a photo or a clip that stands too long, a photo of the athlete that stands for more than a second, a clip that
// ends or starts again before its shot is over, a camera's flight round somebody ("circle" in the clip's name) pressed into too short a shot, a near face that stands too long, a sharp clip slowed until it moves in jerks, a run or an exercise that keeps one speed in the song's quiet and fast parts, a clip that comes in too many shots, and a place that no
// shot shows. Once the film's pictures are packed, it names each picture or clip a shot asks for that is not among them. `--shots` prints every shot.
import {spawnSync} from "node:child_process";
import {existsSync, readdirSync, readFileSync} from "node:fs";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";

const LONGEST_SHOT = 10;       // seconds; the constitution, rule 18: "One picture held unchanged for more than about 10 seconds"
const LONGEST_STILL_ATHLETE = 1;  // second; the style sport-film.md: "A photo of the athlete, near or far, that stands for longer than a second"
const LIST_FOLDER = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../internal/works/song-visualizer/sport-style");  // each film's pictures and scenes
const SAME_SPEED = "keeps one speed while the music gets faster: give its play a path and paces: [quiet, loud], the second one higher";
const FASTEST_COUNTED = 180;  // beats a minute; of 22 songs measured on 2026-12-27, those of 188 and more were heard at half their pace, those up to 176 at their own
const FASTEST_FLIGHT = 1.5;   // times; a camera's flight of 3.6 s round a runner, played in one second, was a blur (Too Late to Quit, draft of 2026-12-27)
const LONGEST_FACE = 4;       // seconds; a portrait clip in which only the forehead sinks looked like a photo when it stood longer (Black Dog, draft of 2026-12-28)
const SLOWEST_SHARP = 0.6;    // of the filmed pace; without blending (`isSoft`) a clip played more slowly than that moves in jerks
const MOST_SHOWINGS = 3;      // shots of one clip in a film; with ten clips one of them came eleven times, and the film got boring (Scared and Doing It, draft of 2026-12-29)
const CLIP_SECONDS = 4.83;  // what is left of a five second clip once `keep` took its first four frames away
const SONG_FOLDER = path.resolve(LIST_FOLDER, "../../song-library");
const SOUND_RATE = 8000;      // samples a second the song is read with, enough to tell how loud it is
const SILENT_SHARE = 0.35;    // of the song's usual loudness, 9 dB below it; Bad Day Good Legs was 14 dB below where its hall went black (draft of 2026-12-28)
const LONGEST_SILENCE = 1;    // second; that hall was almost black for two
const WAKING = 1;             // second; every film fades in from black, and the owner accepted Fall Down Better so

const [folder, ...wordList] = process.argv.slice(2);
const effectList = wordList.filter((word) => !word.startsWith("--")), areShotsShown = wordList.includes("--shots");
const givenSong = wordList.find((word) => word.startsWith("--song="))?.slice("--song=".length);
const root = path.resolve(folder, "song_visualizer");
const load = (name) => import(pathToFileURL(path.join(root, "kit", name)).href);
const {buildCutter, findMissingPictures} = await load("sportfilm-film.js"), shotKit = await load("sportfilm-shots.js"), songKit = await load("song.js");

// The film's own text, run with a film that draws nothing: its cutter tells which shot comes when
async function layOut(effect) {
  const text = readFileSync(path.join(root, "scenes", `${effect}.js`), "utf8");
  const songPace = Number(text.match(/has ([\d.]+) beats a minute/)?.[1]), countedPace = Number(text.match(/the film counts (\d+(?:\.\d+)?)/)?.[1]);
  const pace = countedPace || songPace, secondList = [...text.matchAll(/[a-z]\w*: (\d+\.\d+)[,}\n]/g)].map((match) => Number(match[1]));
  if (!songPace) throw new Error(`${effect}: its text does not say "has <number> beats a minute"`);
  const seconds = Math.max(...secondList) + 5, beatList = Array.from({length: Math.ceil((seconds * pace) / 60) + 1}, (_, number) => (number * 60) / pace);

  const body = text.replace(/^import .*$/gm, "").replace(/export async function \w+/, "return async function build");
  const kit = {...shotKit, ...songKit, buildCutter, ATHLETE_DICT: {}, PLACE_LIST: [], SCENE_DICT: {}, LAMP_DICT: {}, loadPictures: async () => ({}), loadScenes: async () => ({})};
  let shotDict;
  kit.buildFilm = (asked) => { ({shotDict} = asked); return {beatList, show() {}}; };
  const show = await new Function(...Object.keys(kit), body)(...Object.values(kit))({renderer: null, song: {seconds}});
  show.draw(seconds / 2, seconds / 2);
  return {shotDict, seconds, pace, isPaceOpen: songPace > FASTEST_COUNTED && !countedPace, cutList: show.facts().cuts.split(", ").map((cut) => ({from: Number(cut.split(" ")[0]), name: cut.split(" ")[1].replace(/\d+$/, "")}))};
}

// What the film's shots ask for and its packed pictures lack; null while nothing of it is packed
async function findUnpacked(effect, shotDict) {
  if (!existsSync(path.join(root, "kit", `${effect}-pictures.js`))) return null;
  const {PLACE_LIST, ATHLETE_DICT} = await load(`${effect}-pictures.js`);
  const {SCENE_DICT = {}} = existsSync(path.join(root, "kit", `${effect}-scenes.js`)) ? await load(`${effect}-scenes.js`) : {};

  return findMissingPictures(shotDict, {placeDict: Object.fromEntries(PLACE_LIST.map((name) => [name, true])), bodyDict: ATHLETE_DICT, movingDict: SCENE_DICT});
}

// The song of a film: the file given with `--song=`, or the one in the library under the name of the film's list; undefined when there is none
function findSong(effect) {
  if (givenSong) return givenSong;
  if (!existsSync(LIST_FOLDER)) return undefined;
  const listName = readdirSync(LIST_FOLDER).filter((name) => name.endsWith(".json")).find((name) => JSON.parse(readFileSync(path.join(LIST_FOLDER, name), "utf8")).pack?.effect === effect);
  const songName = path.basename(listName ?? "", ".json"), file = path.join(SONG_FOLDER, songName, `${songName}.flac`);

  return listName && existsSync(file) ? file : undefined;
}

// The parts of a song in which the band is silent, half second by half second: [[from, to]]
function findSilentParts(file) {
  const {stdout, status, stderr} = spawnSync("ffmpeg", ["-nostdin", "-v", "error", "-i", file, "-ac", "1", "-ar", String(SOUND_RATE), "-f", "s16le", "-"], {maxBuffer: 2 ** 28});
  if (status !== 0) throw new Error(`ffmpeg did not read ${file}: ${stderr}`);
  const step = SOUND_RATE / 2, soundList = new Int16Array(stdout.buffer.slice(stdout.byteOffset, stdout.byteOffset + (stdout.length & ~1)));
  const loudList = Array.from({length: Math.floor(soundList.length / step)}, (_, place) => Math.sqrt(soundList.subarray(place * step, (place + 1) * step).reduce((sum, value) => sum + value * value, 0) / step));
  const usual = [...loudList].sort((one, two) => one - two)[Math.floor(loudList.length / 2)], partList = [];
  loudList.forEach((loud, place) => {
    if (loud >= usual * SILENT_SHARE) return;
    if (partList.at(-1)?.[1] === place / 2) partList.at(-1)[1] = (place + 1) / 2;
    else partList.push([place / 2, (place + 1) / 2]);
  });

  return partList;
}

// The photos of a film that show its athlete: its list draws them after the portrait, "hero.png"
function findAthletePhotos(effect) {
  if (!existsSync(LIST_FOLDER)) return [];
  const filmList = readdirSync(LIST_FOLDER).filter((name) => name.endsWith(".json")).map((name) => JSON.parse(readFileSync(path.join(LIST_FOLDER, name), "utf8")));

  return (filmList.find((film) => film.pack?.effect === effect)?.jobs ?? []).filter((job) => /hero/.test(job.ref ?? "")).map((job) => job.id);
}

let faults = 0;
for (const effect of effectList) {
  const {shotDict, seconds, pace, isPaceOpen, cutList} = await layOut(effect), faultList = [], athletePhotoList = findAthletePhotos(effect);
  const songFile = findSong(effect), silentList = songFile ? findSilentParts(songFile) : [];
  if (isPaceOpen) faultList.push(`its text does not say how many beats the film counts: a song this fast is heard at half its pace, write "and the film counts <number>"`);
  cutList.forEach(({from, name}, number) => {
    const long = (cutList[number + 1]?.from ?? seconds) - from, shot = shotDict[name], at = `${from.toFixed(1)} s, ${name}`;
    if (!shot) return faultList.push(`${at}: no such shot`);
    if (cutList[number + 1]?.name === name) faultList.push(`${at}: the same shot comes again right after it`);
    // a clip may go on in the next shot, from a nearer view, where this one left it
    const next = shotDict[cutList[number + 1]?.name], goesOn = shot.play?.path && shot.play.path.at(-1)[1] === next?.play?.path?.[0][1];
    if (shot.scene && shot.scene === next?.scene && !goesOn && cutList[number + 1].name !== name) faultList.push(`${at}: the next shot is the same clip`);
    // the lamps of a place play the song: where the band is silent, a place alone is almost black. The last shot has the name under all lamps
    const silence = Math.max(0, ...silentList.map(([start, stop]) => Math.min(stop, from + long) - Math.max(start, from, WAKING)));
    if (!shot.scene && cutList[number + 1] && silence >= LONGEST_SILENCE) faultList.push(`${at}: the song is silent here for ${silence.toFixed(1)} s and its lamps have nothing to play, show the athlete`);
    if (long > LONGEST_SHOT) faultList.push(`${at}: stands for ${long.toFixed(1)} s`);
    // a lift or a shout may be pressed into a short shot, the camera's flight round somebody may not
    const played = shot.play?.path ? shot.play.path.slice(1).reduce((sum, [, second], place) => sum + Math.abs(second - shot.play.path[place][1]), 0) : 0;
    if (/face$/.test(shot.scene ?? "") && long > LONGEST_FACE + 0.05) faultList.push(`${at}: a near face that hardly moves stands for ${long.toFixed(1)} s, put another shot in between`);
    if (shot.scene && shot.play?.isWhole && !shot.play.isSoft && played < long * SLOWEST_SHARP) faultList.push(`${at}: plays at ${(played / long).toFixed(2)} of its own pace and moves in jerks, give it fewer beats`);
    if (/circle/.test(shot.scene ?? "") && played > long * FASTEST_FLIGHT) faultList.push(`${at}: ${played.toFixed(1)} s of its clip in ${long.toFixed(1)} s, give the shot more beats`);
    // the picture changes before a clip that repeats begins again; where the song is fast it is over sooner
    const clipBeats = shot.scene && shot.play?.path && !shot.play.isWhole ? shot.play.path.at(-1)[0] / (shot.play.paces?.[1] ?? 1) : Infinity, shotBeats = Math.round((long * pace) / 60);
    if (shotBeats > clipBeats) faultList.push(`${at}: its clip starts again after ${clipBeats} of its ${shotBeats} beats, change to another shot before`);
    // a photo of the athlete may only flash by, near or far
    if ((/hero$/.test(shot.place ?? "") || athletePhotoList.includes(shot.place)) && long > LONGEST_STILL_ATHLETE) faultList.push(`${at}: a photo of the athlete stands still for ${long.toFixed(1)} s, film them moving or let the camera circle them`);
    if (shot.play?.speed &&(shot.play.from ?? 0) + long * shot.play.speed > CLIP_SECONDS) faultList.push(`${at}: the clip ends ${((shot.play.from ?? 0) + long * shot.play.speed - CLIP_SECONDS).toFixed(1)} s too early`);
  });
  // a clip that goes on in the next shot from a nearer view counts once
  const shownList = cutList.map(({name}) => shotDict[name]?.scene).filter((scene, number, all) => scene && scene !== all[number - 1]);
  for (const scene of new Set(shownList)) {
    const showings = shownList.filter((one) => one === scene).length;
    if (showings > MOST_SHOWINGS) faultList.push(`${scene}: comes in ${showings} shots, ${MOST_SHOWINGS} at most, film another scene for the others`);
  }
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
