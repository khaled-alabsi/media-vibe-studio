"""The check of a sport film's plan (`scripts/song-videos/check_film_plan.mjs`), run on a small film written here with a small kit of its own."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

from support import harness

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "song-videos" / "check_film_plan.mjs"
KIT_DICT = {
    "song.js": "export const smooth = () => 0;\n",
    "sportfilm-shots.js": "export const showOnce = (scene, from, to) => ({scene, play: {path: [[0, from], [1, to]], isWhole: true}});\n",
    "sportfilm-film.js": """export const findMissingPictures = () => [];
export function buildCutter(beatList) {
  const cutList = [];
  return {cutList, fill(from, to, beats, nameList) {
    for (let at = from, number = 0; at < to - 0.05; number += 1) {
      const next = beatList[beatList.findIndex((beat) => beat > at - 0.02) + beats] ?? to;
      cutList.push({name: nameList[number % nameList.length], from: at, view: 0});
      at = to - next < 0.7 ? to : next;
    }
  }};
}
"""}
FILM = """import {buildCutter} from "../kit/sportfilm-film.js";
const SHOT_DICT = {lane: {place: "lane"}, circle: showOnce("h3-circle", 0.1, 4.7), run: {scene: "h3-run", play: {path: [[0, 0.3], [8, 3.1]], paces: [1, 2]}}};
export async function buildTestfilm({song}) {
  const film = buildFilm({song, shotDict: SHOT_DICT}), cutter = buildCutter(film.beatList);
  // PACE
  const at = {full: 5.0, end: 16.0};
  cutter.fill(0, at.end, BEATS, ["lane", "SHOT"]);
  cutter.fill(at.end, 20, 99, ["lane"]);
  return {facts: () => ({cuts: cutter.cutList.map((cut) => `${cut.from.toFixed(1)} ${cut.name}${cut.view}`).join(", ")}), draw() {}};
}
"""


def _check_film(pace: str,
                shot: str = "circle",
                beats: int = 8) -> str:
    """Give me what the check says about a film whose text names this pace and that shows this shot, so many beats long, in turn with the lane."""

    root = Path(tempfile.mkdtemp())
    for name, text in KIT_DICT.items():
        kit_file = root / "song_visualizer" / "kit" / name
        kit_file.parent.mkdir(parents=True, exist_ok=True)
        kit_file.write_text(text, encoding="utf-8")
    (root / "package.json").write_text('{"type": "module"}', encoding="utf-8")
    film_file = root / "song_visualizer" / "scenes" / "testfilm.js"
    film_file.parent.mkdir()
    film_text = FILM.replace("PACE", pace).replace("BEATS", str(beats)).replace('"SHOT"', f'"{shot}"')
    film_file.write_text(film_text, encoding="utf-8")
    node = shutil.which("node") or str(max(Path.home().glob(".nvm/versions/node/*/bin/node")))
    result = subprocess.run([node, str(SCRIPT), str(root), "testfilm", "--shots"], capture_output=True, text=True, check=False)

    return result.stdout + result.stderr


def test_a_shot_lasts_as_many_beats_as_the_film_counts_defect():
    # Defect: a fast song is heard at half its pace, so its film counts every second beat, but the check laid the shots out at the full pace. It called a film
    # right whose slow scene was cut off after a second. Now the film's text names the beats the film counts, and the check takes those.
    full = _check_film(pace="It has 120 beats a minute")
    half = _check_film(pace="It has 194 beats a minute, and the film counts 97")
    harness.check("eight beats of 120 a minute are four seconds", full.startswith("0 lane, 4 circle"), full)
    harness.check("eight beats of the 97 counted are five seconds", half.startswith("0 lane, 4.9 circle"), half)


def test_a_fast_song_must_say_how_many_beats_the_film_counts():
    said = _check_film(pace="It has 194 beats a minute")
    harness.check("a pace over 180 without the counted beats is named", "how many beats the film counts" in said, said)


def test_a_camera_flight_pressed_into_a_short_shot_is_named_defect():
    # Defect: a scene of 3.6 seconds in which the camera flies round the runner was cut off after one second and played nearly four times too fast, unnamed.
    # Now the check names each such flight that is played more than one and a half times as fast as it was filmed.
    fast = _check_film(pace="It has 170 beats a minute")
    right = _check_film(pace="It has 120 beats a minute")
    harness.check("4.6 seconds of film in a shot of 2.8 seconds are named", "circle: 4.6 s of its clip in 2.8 s" in fast, fast)
    harness.check("4.6 seconds of film in a shot of 4 seconds are not", "of its clip in" not in right, right)


def test_a_clip_that_starts_again_inside_its_shot_is_named_defect():
    # Defect: a running clip of eight steps is over after four beats of a fast song, but its shot stood for six, so the viewer saw the same clip begin again.
    # Now the check names each shot that outlasts its clip at the clip's fastest pace, so the picture changes before the clip starts again.
    long = _check_film(pace="It has 120 beats a minute", shot="run", beats=6)
    right = _check_film(pace="It has 120 beats a minute", shot="run", beats=4)
    harness.check("a shot of six beats over a clip of four is named", "run: its clip starts again after 4 of its 6 beats" in long, long)
    harness.check("a shot of four beats over a clip of four is not", "starts again" not in right, right)
