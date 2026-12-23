"""A script line that plays the real person's own voice: a sound file of the request's resources reaches the
scriptwriter by name, and an animation whose `recording` names a cut of it plays that cut in place of a spoken voice."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness
from support import model_server_fakes
from support import prompt_requests

from models import request_sections
from schemas.script_record import ScriptAnimation
from services import narration_service
from services import request_folder_service
from services import tts_service
from utils import srt_utils

RATE = 24000
SOUND_RATE = 16000
REQUEST_TEXT = """\
# Video request

## The video

Idea: who is a famous actor

## Scriptwriter

The interview, at 1.0 to 2.5 s: "I was never a fighter." MARK-SCRIPT
"""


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


def _write_interview(path: Path) -> Path:
    """Four seconds of a recorded voice: a tone the cut can be measured by."""

    path.parent.mkdir(parents=True, exist_ok=True)
    tone = 0.2 * np.sin(2 * np.pi * 300 * np.arange(4 * SOUND_RATE) / SOUND_RATE)
    soundfile.write(path, tone.astype(np.float32), SOUND_RATE)

    return path


def test_a_sound_file_reaches_the_scriptwriter_alone_with_its_length():
    folder = Path(tempfile.mkdtemp()) / "actor-request"
    (folder / request_sections.RESOURCES_DIR).mkdir(parents=True)
    (folder / request_sections.REQUEST_FILE).write_text(REQUEST_TEXT, encoding="utf-8")
    _write_interview(folder / request_sections.RESOURCES_DIR / "interview.wav")
    owner_request = request_folder_service.read_request(folder)
    harness.check("the sound file is a resource the run copies, with its seconds",
                  "interview.wav" in owner_request["resources"]
                  and owner_request["sounds"] == {"interview.wav": {"seconds": 4.0}}, str(owner_request))
    rendered = prompt_requests.render_requests("video", owner_request=owner_request)
    for kind, (_, human_text) in rendered.items():
        harness.check(f"the {kind} request names the sound file only when it writes the script",
                      ("`resource:interview.wav` (4.0 s long)" in human_text) == (kind == "script"), kind)


def test_a_line_with_a_recording_plays_that_cut_and_the_voice_speaks_the_others():
    tone_voice = _ToneVoice()
    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["chatterbox"] = tone_voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    output_root = Path(tempfile.mkdtemp())
    _write_interview(output_root / request_sections.RUN_RESOURCES_DIR / "interview.wav")
    scene = {"id": "s01-a", "animations": [
        {"text": "He said it himself.", "cue": "a photo", "mood": "neutral"},
        {"text": "I was never a fighter.", "cue": "a photo", "mood": "neutral",
         "recording": "resource:interview.wav@1.0-2.5"}]}
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()
    try:
        timing = narration_service.narrate_scene(scene=scene, language="en", output_root=output_root)
    finally:
        speech_server.__exit__(None, None, None)
        model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir
    harness.check("the voice never spoke the recorded words", "I was never a fighter." not in tone_voice.text_list,
                  str(tone_voice.text_list))
    recorded = timing["animations"][1]
    harness.check("the recorded line lasts its cut of 1.5 s", abs(recorded["seconds"] - 1.5) < 0.05, str(recorded))
    harness.check("the recorded line keeps its words for the subtitles", recorded["text"] == "I was never a fighter.",
                  str(recorded))
    harness.check("the recorded line is marked as a recording, the spoken one is not",
                  recorded.get("isRecording") is True and "isRecording" not in timing["animations"][0], str(timing))


def test_a_line_with_a_subtitle_of_its_own_shows_it_while_the_voice_speaks_the_line():
    tone_voice = _ToneVoice()
    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["chatterbox"] = tone_voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    output_root = Path(tempfile.mkdtemp())
    scene = {"id": "s01-a", "animations": [
        {"text": "He said it himself.", "subtitle": "Er hat es selbst gesagt.", "cue": "a photo", "mood": "neutral"}]}
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()
    try:
        timing = narration_service.narrate_scene(scene=scene, language="en", output_root=output_root)
    finally:
        speech_server.__exit__(None, None, None)
        model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir
    harness.check("the voice spoke the line, never the subtitle", set(tone_voice.text_list) == {"He said it himself."},
                  str(tone_voice.text_list))
    cue_text_list = [cue["text"] for cue in srt_utils.build_cues(timing["animations"], 0.0)]
    harness.check("the subtitle shows its own words", cue_text_list == ["Er hat es selbst gesagt."], str(cue_text_list))


def _measure_tone_level(samples: np.ndarray,
                        rate: int,
                        from_s: float,
                        to_s: float,
                        frequency: float) -> float:
    """How loud one tone is in a stretch of the sound: its share at `frequency`, whatever else plays over it."""

    window = samples[int(from_s * rate):int(to_s * rate)]
    times = np.arange(len(window)) / rate
    sine_part = float(np.mean(window * np.sin(2 * np.pi * frequency * times)))
    cosine_part = float(np.mean(window * np.cos(2 * np.pi * frequency * times)))

    return 2 * float(np.hypot(sine_part, cosine_part))


def test_a_recording_goes_on_after_its_words_and_fades_out_under_the_next_line_defect():
    # Defect: an inserted voice stopped hard at the last word chosen, though the person went on talking ("I like to play
    # football" cut before "and I played football in many other countries"). Fix: the recording plays on after its
    # words, at full sound at the last word, and fades out under the narrator's next line.
    tone_voice = _ToneVoice()
    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["chatterbox"] = tone_voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    output_root = Path(tempfile.mkdtemp())
    _write_interview(output_root / request_sections.RUN_RESOURCES_DIR / "interview.wav")
    scene = {"id": "s01-a", "animations": [
        {"text": "I like to play football.", "cue": "a photo", "mood": "neutral",
         "recording": "resource:interview.wav@0.5-2.0"},
        {"text": "He played it all his life.", "cue": "a photo", "mood": "neutral"}]}
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()
    try:
        timing = narration_service.narrate_scene(scene=scene, language="en", output_root=output_root)
    finally:
        speech_server.__exit__(None, None, None)
        model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir
    recorded, next_line = timing["animations"]
    harness.check("the recorded line still lasts only its chosen words", abs(recorded["seconds"] - 1.5) < 0.05,
                  str(recorded))
    cut, cut_rate = soundfile.read(output_root / recorded["audio"], dtype="float32")
    edge = int(0.05 * cut_rate)
    last_level = float(np.sqrt(np.mean(cut[-edge:] ** 2)))
    middle_level = float(np.sqrt(np.mean(cut[len(cut) // 2:len(cut) // 2 + edge] ** 2)))
    harness.check("the recording is at full sound at its last chosen word, not faded to nothing",
                  last_level > 0.7 * middle_level, f"last {last_level:.4f}, middle {middle_level:.4f}")
    scene_audio, scene_rate = soundfile.read(output_root / timing["audio"], dtype="float32")
    in_cut = _measure_tone_level(samples=scene_audio, rate=scene_rate, from_s=recorded["start"] + 0.5,
                                 to_s=recorded["start"] + 1.0, frequency=300)
    just_after = _measure_tone_level(samples=scene_audio, rate=scene_rate, from_s=recorded["end"],
                                     to_s=recorded["end"] + 0.4, frequency=300)
    under_next = _measure_tone_level(samples=scene_audio, rate=scene_rate, from_s=next_line["start"] + 0.5,
                                     to_s=next_line["start"] + 0.9, frequency=300)
    harness.check("the person goes on talking right after the chosen words", just_after > 0.3 * in_cut,
                  f"in the cut {in_cut:.4f}, just after {just_after:.4f}")
    harness.check("the person is quieter under the next line, fading out", 0 < under_next < just_after,
                  f"just after {just_after:.4f}, under the next line {under_next:.4f}")


def test_a_recording_that_ends_its_scene_goes_on_and_fades_out_instead_of_stopping_hard_defect():
    # Defect: an interview clip was the scene's last line, and its sound stopped hard where the scene ended; the owner:
    # "it was hard cut off ... let him speak ... play a bit and reduce it. Give it one or two seconds." A first fix faded
    # him out from the first moment over 2 s, faded twice, so he was barely heard: "The embedded video has a hard cut I
    # said let it speak a little bit ... fade it out by reduce the sound". Fix: he speaks on at full sound for a moment,
    # then fades, and the scene lasts the whole 3 s of what he says after the words.
    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["chatterbox"] = _ToneVoice()
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    output_root = Path(tempfile.mkdtemp())
    _write_interview(output_root / request_sections.RUN_RESOURCES_DIR / "interview.wav")
    scene = {"id": "s01-a", "animations": [{"text": "I was never a fighter.", "cue": "a photo", "mood": "neutral",
                                            "recording": "resource:interview.wav@0.2-1.0"}]}
    speech_server = model_server_fakes.serving_speech_engines()
    speech_server.__enter__()
    try:
        timing = narration_service.narrate_scene(scene=scene, language="en", output_root=output_root)
    finally:
        speech_server.__exit__(None, None, None)
        model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir
    recorded = timing["animations"][0]
    scene_audio, scene_rate = soundfile.read(output_root / timing["audio"], dtype="float32")
    after_s = timing["duration"] - recorded["end"]
    words_level = _measure_tone_level(samples=scene_audio, rate=scene_rate, from_s=recorded["end"] - 0.3,
                                      to_s=recorded["end"], frequency=300)
    held_level = _measure_tone_level(samples=scene_audio, rate=scene_rate, from_s=recorded["end"] + 0.8,
                                     to_s=recorded["end"] + 1.2, frequency=300)
    last_edge = float(np.abs(scene_audio[-int(0.02 * scene_rate):]).max())
    harness.check("the scene goes on about 3 seconds after the person's chosen words", 2.9 <= after_s <= 3.1,
                  f"{after_s:.2f} s")
    harness.check("a second after the words he still speaks at nearly the words' sound",
                  held_level > 0.8 * words_level, f"words {words_level:.4f}, a second later {held_level:.4f}")
    harness.check("he is silent at the scene's very end", last_edge < 0.01, f"end {last_edge:.4f}")


def test_a_recording_that_is_missing_too_long_or_badly_written_is_refused():
    output_root = Path(tempfile.mkdtemp())
    _write_interview(output_root / request_sections.RUN_RESOURCES_DIR / "interview.wav")
    for recording, words in (("resource:other.wav@0-2", "names no file"), ("resource:interview.wav@0-25", "at most")):
        scene = {"id": "s01-a", "animations": [{"text": "Words.", "cue": "a photo", "recording": recording}]}
        try:
            narration_service._write_recording_audio(recording=recording, output_root=output_root,
                                                     animation_path=output_root / "cut.wav")
            message = ""
        except ValueError as error:
            message = str(error)
        harness.check(f"{recording} is refused by what is wrong", words in message, message or str(scene))
    for written in ("interview.wav@0-2", "resource:interview.wav", "resource:interview.wav@two-three"):
        is_refused = False
        try:
            ScriptAnimation(text="Words.", cue="a photo", recording=written)
        except ValueError:
            is_refused = True
        harness.check(f"the script refuses the recording {written!r}", is_refused, written)


def test_a_recording_fades_in_and_out_and_its_subtitles_are_quoted_defect():
    # Defect: a cut of an interview started and stopped at full sound, heard as a hard cut, and its subtitles read as
    # the narrator's words. Fix: the cut fades in, what the person says after it fades out (the test below lays it
    # under the next line), and its subtitles stand in quotation marks.
    output_root = Path(tempfile.mkdtemp())
    _write_interview(output_root / request_sections.RUN_RESOURCES_DIR / "interview.wav")
    cut_path = output_root / "cut.wav"
    tail = narration_service._write_recording_audio(recording="resource:interview.wav@0.5-1.0",
                                                    output_root=output_root,
                                                    animation_path=cut_path)
    samples, rate = soundfile.read(cut_path, dtype="float32")
    edge = int(0.02 * rate)
    first_level = float(np.sqrt(np.mean(samples[:edge] ** 2)))
    middle_level = float(np.sqrt(np.mean(samples[len(samples) // 2:len(samples) // 2 + edge] ** 2)))
    last_level = float(np.sqrt(np.mean(tail[-edge:] ** 2)))
    harness.check("the cut starts far quieter than its middle", first_level < 0.2 * middle_level,
                  f"first {first_level:.4f}, middle {middle_level:.4f}")
    harness.check("what the person says after the cut is given back whole, faded only where it is laid",
                  len(tail) > 0 and last_level > 0.5 * middle_level, f"last {last_level:.4f}, middle {middle_level:.4f}")
    animations = [{"start": 0.0, "end": 2.0, "text": "He said it himself."},
                  {"start": 2.0, "end": 9.0, "isRecording": True,
                   "text": "You don't look like a cockney to me. You look like one of those upper crust officers."}]
    cue_text_list = [cue["text"] for cue in srt_utils.build_cues(animations, 0.0)]
    harness.check("the narrator's subtitle has no quotation marks", cue_text_list[0] == "He said it himself.",
                  str(cue_text_list))
    harness.check("the recording's subtitles open and close with quotation marks",
                  cue_text_list[1].startswith("“") and cue_text_list[-1].endswith("”"), str(cue_text_list))


def test_a_recording_whose_subtitle_has_quotation_marks_gets_no_second_pair_defect():
    # Defect: a recording's German subtitle written with its own marks was shown with two pairs, “„Es tat mir leid.“”.
    # Fix: words that already open or close with a quotation mark of any language keep the marks they have.
    for written in ("„Es tat mir sehr leid.“", "“I was sorry.”", '"I was sorry."', "«J'étais désolé.»"):
        animations = [{"start": 0.0, "end": 2.0, "isRecording": True, "text": "I was sorry.", "subtitle": written}]
        cue_text_list = [cue["text"] for cue in srt_utils.build_cues(animations=animations, offset=0.0)]
        harness.check(f"the subtitle {written} is shown as written", cue_text_list == [written], str(cue_text_list))
