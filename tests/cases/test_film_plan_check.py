"""The check of a sport film's plan (`scripts/song-videos/check_film_plan.mjs`), run on a small film written here with a small kit of its own."""

from __future__ import annotations

import shutil
import struct
import subprocess
import tempfile
import wave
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
const SHOT_DICT = {lane: LANE, circle: showOnce("h3-circle", 0.1, 4.7), run: {scene: "h3-run", play: {path: [[0, 0.3], [8, 3.1]], paces: [1, 2]}},
  face: showOnce("h3-face", 0.1, 4.7), flight: {scene: "h3-far", play: {path: [[0, 0.1], [1, 4.7]], isWhole: true, isSoft: false}}};
export async function buildTestfilm({song}) {
  const film = buildFilm({song, shotDict: SHOT_DICT}), cutter = buildCutter(film.beatList);
  // PACE
  const at = {full: 5.0, end: 16.0};
  cutter.fill(0, at.end, BEATS, ["lane", "SHOT"]);
  cutter.fill(at.end, 20, 99, ["lane"]);
  return {facts: () => ({cuts: cutter.cutList.map((cut) => `${cut.from.toFixed(1)} ${cut.name}${cut.view}`).join(", ")}), draw() {}};
}
"""


def _write_song(silent_from: int,
                silent_to: int) -> Path:
    """Give me a song of 20 seconds, one even tone that falls silent between these two seconds."""

    rate = 8000
    sample_list = [0 if silent_from <= place / rate < silent_to else (8000 if place % 20 < 10 else -8000) for place in range(20 * rate)]
    song_file = Path(tempfile.mkdtemp()) / "song.wav"
    with wave.open(str(song_file), "wb") as song:
        song.setnchannels(1)
        song.setsampwidth(2)
        song.setframerate(rate)
        song.writeframes(struct.pack(f"<{len(sample_list)}h", *sample_list))

    return song_file


def _check_film(pace: str,
                shot: str = "circle",
                beats: int = 8,
                song_file: Path | None = None,
                lane: str = '{place: "lane"}') -> str:
    """Give me what the check says about a film whose text names this pace and that shows this shot, so many beats long, in turn with the lane."""

    root = Path(tempfile.mkdtemp())
    for name, text in KIT_DICT.items():
        kit_file = root / "song_visualizer" / "kit" / name
        kit_file.parent.mkdir(parents=True, exist_ok=True)
        kit_file.write_text(text, encoding="utf-8")
    (root / "package.json").write_text('{"type": "module"}', encoding="utf-8")
    film_file = root / "song_visualizer" / "scenes" / "testfilm.js"
    film_file.parent.mkdir()
    film_text = FILM.replace("PACE", pace).replace("BEATS", str(beats)).replace('"SHOT"', f'"{shot}"').replace("LANE", lane)
    film_file.write_text(film_text, encoding="utf-8")
    node = shutil.which("node") or str(max(Path.home().glob(".nvm/versions/node/*/bin/node")))
    song_words = [f"--song={song_file}"] if song_file else []
    result = subprocess.run([node, str(SCRIPT), str(root), "testfilm", "--shots", *song_words], capture_output=True, text=True, check=False)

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


def test_a_film_that_lights_each_lamp_of_a_place_is_read_defect():
    # Defect: a film that names the lamps of its place was not read at all, the check ended with "LAMP_DICT is not defined".
    # Now the check knows that word, as it knows the film's pictures and scenes.
    said = _check_film(pace="It has 120 beats a minute", lane='{place: "lane", lamps: LAMP_DICT["lane-lights"]}')
    harness.check("the film's shots are laid out", said.startswith("0 lane, 4 circle"), said)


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


def test_a_clip_shown_too_often_is_named_defect():
    # Defect: ten clips filled a film of three minutes, the same climb came eleven times, and the film got boring, but the check called it right.
    # Now the check names each clip that comes in more than three shots of a film, and says how often.
    often = _check_film(pace="It has 120 beats a minute", shot="run", beats=4)
    right = _check_film(pace="It has 120 beats a minute", shot="run", beats=5)
    harness.check("a clip in four shots is named", "h3-run: comes in 4 shots, 3 at most" in often, often)
    harness.check("a clip in three shots is not", right.splitlines()[0].count(" run") == 3 and "at most" not in right, right)


def test_a_near_face_that_stands_too_long_is_named_defect():
    # Defect: a face that hardly moves stood for seven seconds in a quiet part and looked like a photo, but the check called the film right.
    # Now it names each shot of the living portrait that stands for more than four seconds.
    long = _check_film(pace="It has 120 beats a minute", shot="face", beats=10)
    right = _check_film(pace="It has 120 beats a minute", shot="face", beats=8)
    harness.check("a face of five seconds is named", "face: a near face that hardly moves stands for 5.0 s" in long, long)
    harness.check("a face of four seconds is not", "a near face" not in right, right)


def test_an_empty_place_over_a_silent_part_is_named_defect():
    # Defect: a hall whose lamps play the song stood alone while the band was silent, so the video was almost black for two seconds, but the check called it right.
    # Now the check reads the song's sound and names each shot of a place alone that lies over a silent part for a second or longer.
    dark = _check_film(pace="It has 120 beats a minute", song_file=_write_song(silent_from=9, silent_to=11))
    right = _check_film(pace="It has 120 beats a minute", song_file=_write_song(silent_from=5, silent_to=7))
    harness.check("the lane from 8 to 12 over silence from 9 to 11 is named", "8.0 s, lane: the song is silent here for 2.0 s" in dark, dark)
    harness.check("somebody in the picture over silence from 5 to 7 is not", "silent" not in right, right)


def test_a_sharp_clip_slowed_until_it_stutters_is_named_defect():
    # Defect: the flight round a runner lasted eight seconds over a clip of 4.6, with no blending of its pictures, so it would have moved in jerks, unnamed.
    # Now the check names each clip without blending that plays at less than 0.6 of the pace it was filmed at.
    slow = _check_film(pace="It has 120 beats a minute", shot="flight", beats=16)
    right = _check_film(pace="It has 120 beats a minute", shot="flight", beats=12)
    harness.check("4.6 seconds of film spread over 8 are named", "flight: plays at 0.58 of its own pace" in slow, slow)
    harness.check("4.6 seconds of film spread over 6 are not", "of its own pace" not in right, right)
