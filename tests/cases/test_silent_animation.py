"""An animation of a studio project with no words but its own `seconds` is a silent stretch of that length: the project is
written with it, the voice lays that much silence where it stands, and an animation with neither words nor seconds is still
refused by name."""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness
from support import model_server_fakes

import config
from models import output_contract
from models.run_errors import BadTarget
from services import narration_service
from services import studio_project_service
from services import tts_service

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import project_store  # noqa: E402  the studio's own project file writer

RATE = 24000


class _ToneVoice:
    """An English voice that writes down each text it was handed and answers a second of a tone."""

    def __init__(self):
        self.text_list: list[str] = []

    def __call__(self,
                 text: str,
                 voice: str,
                 speed: float,
                 language: str,
                 mood: str) -> tuple[np.ndarray, int]:
        self.text_list.append(text)

        return (0.3 * np.sin(2 * np.pi * 220 * np.arange(RATE) / RATE)).astype(np.float32), RATE


def _make_project(animation_list: list[dict]) -> dict:
    projects_dir = Path(tempfile.mkdtemp())
    project = project_store.create_project(projects_dir, "Arcade night", "long", "admin")
    project["scenes"][0]["animations"] = animation_list

    return project


def _speak_scene(script_scene: dict,
                 tone_voice: _ToneVoice,
                 next_scene_list: tuple[dict, ...] = ()) -> dict:
    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["chatterbox"] = tone_voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()
    output_root = Path(tempfile.mkdtemp())
    try:
        timing = narration_service.narrate_script(script={"schemaVersion": 1, "characters": [], "scenes": [script_scene, *next_scene_list]},
                                                  language="en", output_root=output_root)
    finally:
        speech_server.__exit__(None, None, None)
        model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir
    timing["outputRoot"] = output_root

    return timing


def _build_script_animation(text: str,
                            **extra) -> dict:
    return {"text": text, "cue": "", "mood": "calm", "speaker": "narrator", "term": "", "repeat": 1, "hold": 0.0, **extra}


def test_a_silent_animation_with_its_own_seconds_is_written_into_the_script_and_one_with_neither_is_refused_defect():
    # Defect: the full build refused every animation with no words ("the voice has nothing to say there"), so a scene could not
    # hold a game film of 4 s between two spoken lines. Fix: an animation with no words and a `seconds` is written as a silent
    # animation of that length (kept between 0.5 and 15 s); one with neither words nor seconds is still refused by name.
    project = _make_project([{"words": "Press start.", "mood": "calm", "events": []},
                             {"words": "", "seconds": 4, "mood": "calm", "events": [{"action": "show", "targets": []}]},
                             {"words": "[excited]", "seconds": 99, "mood": "calm", "events": []},
                             {"words": "Game over.", "seconds": 7, "mood": "calm", "events": []}])
    output_file = Path(tempfile.mkdtemp()) / "video.mp4"
    studio_project_service.write_run_folder(project, output_file, "studio-build")
    script = json.loads((output_file.with_suffix("") / output_contract.SCRIPT_FILE).read_text(encoding="utf-8"))
    animation_list = script["scenes"][0]["animations"]
    harness.check("the silent animation has no text and its own seconds",
                  (animation_list[1]["text"], animation_list[1]["silentSeconds"]) == ("", 4.0), str(animation_list[1]))
    harness.check("a length past fifteen seconds is kept at fifteen, a mood tag alone is no words",
                  (animation_list[2]["text"], animation_list[2]["silentSeconds"]) == ("", 15.0), str(animation_list[2]))
    harness.check("an animation with words gets no silent length, whatever seconds it holds",
                  all("silentSeconds" not in animation_list[number] for number in (0, 3)), str(animation_list))
    for name, words, seconds in (("no seconds", "", None), ("a text for seconds", "", "long")):
        broken = _make_project([{"words": "Press start.", "mood": "calm", "events": []},
                                {"words": words, "mood": "calm", "events": [], **({} if seconds is None else {"seconds": seconds})}])
        try:
            studio_project_service.check_project(broken)
            message = ""
        except BadTarget as refused:
            message = str(refused)
        harness.check(f"an animation with no words and {name} is refused by name",
                      "animation 2 has no words" in message, message)
    all_silent = _make_project([{"words": "", "seconds": 3, "mood": "calm", "events": []}])
    try:
        studio_project_service.check_project(all_silent)
        message = ""
    except BadTarget as refused:
        message = str(refused)
    harness.check("a project with no spoken word anywhere is refused: the voice has no sample rate", "no word" in message, message)


def test_the_builds_silent_length_limits_are_the_studios():
    studio_source = (STUDIO_SERVER_DIR / "animation_timing_service.py").read_text(encoding="utf-8")
    for name in ("MIN_SILENT_SECONDS", "MAX_SILENT_SECONDS"):
        studio_value = float(re.search(rf"^{name} = ([0-9.]+)", studio_source, re.MULTILINE).group(1))
        harness.check(f"{name} is the same in the studio and the build", studio_value == getattr(studio_project_service, name),
                      str((studio_value, getattr(studio_project_service, name))))
    harness.check("the voice phase stops a silent animation at the same fifteen seconds",
                  narration_service.MAX_SILENT_S == studio_project_service.MAX_SILENT_SECONDS)


def test_the_voice_lays_the_silent_animations_seconds_between_two_spoken_lines_defect():
    # Defect: the voice phase spoke every animation, so an animation with no text failed or lasted 2 s. Fix: an animation with no
    # text and a `silentSeconds` is that many seconds of silence, the voice is never asked for it, and the lines around it keep
    # their own timing.
    tone_voice = _ToneVoice()
    scene = {"id": "s01-arcade", "animations": [_build_script_animation("Press start."),
                                                _build_script_animation("", silentSeconds=4.0),
                                                _build_script_animation("Game over.")]}

    timing = _speak_scene(script_scene=scene, tone_voice=tone_voice)

    first, silent, last = timing["scenes"][0]["animations"]
    harness.check("the voice spoke only the two lines", tone_voice.text_list == ["Press start.", "Game over."], str(tone_voice.text_list))
    harness.check("the silent animation lasts its seconds", abs(silent["seconds"] - 4.0) < 0.01, str(silent["seconds"]))
    harness.check("it has no words", (silent["words"], silent["text"]) == (0, ""), str(silent))
    narration = config.settings.narration
    harness.check("the next line starts after the silent stretch and the pause",
                  abs(last["start"] - (silent["end"] + narration.animation_gap_s)) < 0.02, f"{silent['end']} {last['start']}")
    samples, rate = soundfile.read(timing["outputRoot"] / silent["audio"], dtype="float32")
    harness.check("its audio is 4 s of silence", abs(len(samples) / rate - 4.0) < 0.01 and not samples.any(), f"{len(samples) / rate}")


def test_a_scene_that_opens_on_a_silent_animation_is_spoken_at_the_rate_of_its_first_line_defect():
    # Defect: the scene's sample rate was read from its first animation's text, which a silent animation does not have. Fix: the
    # rate comes from the first animation of the scene that has words.
    tone_voice = _ToneVoice()
    scene = {"id": "s01-arcade", "animations": [_build_script_animation("", silentSeconds=2.5), _build_script_animation("Game over.")]}

    timing = _speak_scene(script_scene=scene, tone_voice=tone_voice)

    silent, line = timing["scenes"][0]["animations"]
    harness.check("the scene is at the tone voice's rate", timing["scenes"][0]["sampleRate"] == RATE, str(timing["scenes"][0]["sampleRate"]))
    harness.check("the silent opening lasts its seconds and the line follows", abs(silent["seconds"] - 2.5) < 0.01 and line["start"] > silent["end"],
                  str((silent["seconds"], line["start"])))


def test_a_music_only_opening_scene_lasts_its_own_seconds_and_nothing_more_defect():
    # Defect: an opening scene of one silent animation of 2 s, music only, lasted 5.8 s: the video's 2 s lead-in before its
    # first word was put before it, and the 1.8 s pause after a scene after it. Fix: a silent animation is its own silence;
    # the lead-in moves to nothing when the first animation has no words, and a scene ending on a silent animation adds no
    # pause. A scene that ends on a spoken line keeps both.
    tone_voice = _ToneVoice()
    opening = {"id": "s01-tape", "animations": [_build_script_animation("", silentSeconds=2.0)]}
    spoken = {"id": "s02-hook", "animations": [_build_script_animation("Who was he?")]}

    timing = _speak_scene(script_scene=opening, tone_voice=tone_voice, next_scene_list=(spoken,))

    opening_timing, spoken_timing = timing["scenes"]
    harness.check("the music-only opening starts at once", opening_timing["animations"][0]["start"] == 0.0,
                  str(opening_timing["animations"][0]))
    harness.check("the music-only opening lasts its 2 s", abs(opening_timing["duration"] - 2.0) < 0.01, str(opening_timing["duration"]))
    narration = config.settings.narration
    harness.check("a scene ending on a spoken line keeps its pause after it",
                  abs(spoken_timing["duration"] - (spoken_timing["animations"][-1]["end"] + narration.tail_s)) < 0.01,
                  str(spoken_timing["duration"]))

    first_spoken = _speak_scene(script_scene=spoken, tone_voice=_ToneVoice())
    harness.check("a video that opens on a word keeps its lead-in",
                  abs(first_spoken["scenes"][0]["animations"][0]["start"] - narration.lead_in_s) < 0.01,
                  str(first_spoken["scenes"][0]["animations"][0]))
