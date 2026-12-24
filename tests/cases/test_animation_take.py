"""An animation of a studio project can carry its own voice take (`take`, a whole number from 1 to 999): the full build writes it
into the script, the narration hands it to every piece of the line it speaks, and a ZONOS3-Mini voice is asked with it as the
request's `seed`. Any other engine is asked as it always was, and a changed take is a new sound in the cache."""

from __future__ import annotations

import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

import config
from models import output_contract
from models.model_endpoint import ModelEndpointSpec
from services import model_endpoint_client
from services import narration_service
from services import studio_project_service
from services import tts_service

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import project_store  # noqa: E402  the studio's own project file writer

RATE = 24000
ENDPOINT = ModelEndpointSpec(base_url="http://speech.test/v1", api_key_env="", timeout_s=5)


def _make_spoken_wav() -> bytes:
    samples = (0.3 * np.sin(2 * np.pi * 220 * np.arange(RATE) / RATE)).astype(np.float32)
    wav = io.BytesIO()
    soundfile.write(wav, samples, RATE, format="WAV", subtype="PCM_16")

    return wav.getvalue()


class _SpeechServer:
    """A stand-in speech server: it writes down each request body it is sent and answers a second of a tone; the speech
    cache is a folder of its own for the length of the block."""

    def __init__(self) -> None:
        self.body_list: list[dict] = []

    def __enter__(self) -> "_SpeechServer":
        self.saved_cache_dir = tts_service.CACHE_DIR
        self.saved_sender = model_endpoint_client.send_json_for_bytes
        self.saved_finder = model_endpoint_client.find_endpoints
        tts_service.CACHE_DIR = Path(tempfile.mkdtemp(prefix="take-cache-"))
        model_endpoint_client.send_json_for_bytes = lambda endpoint, path, body: self.body_list.append(body) or _make_spoken_wav()
        model_endpoint_client.find_endpoints = lambda kind: [ENDPOINT]

        return self

    def __exit__(self, *error) -> None:
        shutil.rmtree(tts_service.CACHE_DIR, ignore_errors=True)
        tts_service.CACHE_DIR = self.saved_cache_dir
        model_endpoint_client.send_json_for_bytes = self.saved_sender
        model_endpoint_client.find_endpoints = self.saved_finder


def test_a_take_is_the_seed_of_a_zonos3_request_and_no_other_engine_is_asked_with_it_defect():
    # Defect: every ZONOS3-Mini line of a studio project was spoken with the program's own seed 7, so a line that climbs in
    # loudness at that seed could not be spoken again in another take from the page. Fix: the request is built with the
    # animation's take as its seed for a ZONOS3-Mini voice; any other engine gets none, and a line with no take none.
    zonos3 = tts_service._build_speech_request(engine="kokoro", voice="zonos3:Thaddeus", speed=1.0, language="en", mood="calm",
                                               text="Here comes Sock Panic!", seed=13)
    harness.check("a ZONOS3-Mini voice is asked with the take as its seed", zonos3.seed == 13, str(zonos3.seed))
    plain = tts_service._build_speech_request(engine="kokoro", voice="zonos3:Thaddeus", speed=1.0, language="en", mood="calm",
                                              text="Here comes Sock Panic!")
    harness.check("a line with no take has no seed: the program's own is used", plain.seed is None, str(plain.seed))
    kokoro = tts_service._build_speech_request(engine="kokoro", voice="af_heart", speed=1.0, language="en", mood="calm",
                                              text="Here comes Sock Panic!", seed=13)
    harness.check("a Kokoro request ignores the take", kokoro.seed is None, str(kokoro.seed))
    chatterbox = tts_service._build_speech_request(engine="chatterbox", voice="Emily", speed=1.0, language="en", mood="happy",
                                                   text="Here comes Sock Panic!", seed=13)
    harness.check("a Chatterbox request ignores the take", chatterbox.seed is None, str(chatterbox.seed))


def test_a_scenes_first_line_is_asked_of_the_voice_once_defect():
    # Defect: to read a scene's sample rate, its first line was spoken a second time with no take, mood or speed, so every scene
    # cost one more line, and a build whose lines were all in the cache stopped when a scene began with another line.
    # Fix: the rate is read off the line as the video speaks it.
    script = {"scenes": [{"id": "s01-song", "animations": [
        {"index": 1, "text": "But the next year, his father died.", "cue": "", "mood": "neutral", "take": 43, "speed": 1.1},
        {"index": 2, "text": "He wrote a song about him.", "cue": "", "mood": "neutral", "take": 43, "speed": 1.1}]}]}
    with _SpeechServer() as server:
        narration_service.narrate_script(script=script, language="en", output_root=Path(tempfile.mkdtemp()),
                                         face_voice="zonos3:Thaddeus")
    first_list = [body for body in server.body_list if "his father died" in json.dumps(body)]
    harness.check("the first line is asked for once, with its take", len(first_list) == 1 and first_list[0].get("seed") == 43, str(first_list))


def test_the_narration_reports_each_line_once_it_is_spoken_defect():
    # Defect: phase 3 printed nothing until its last line was spoken, so a program that watches the build took a slow voice server
    # for a hanging build and stopped it after 15 minutes, with 11 lines spoken. Fix: each line is reported as soon as it is spoken.
    script = {"scenes": [{"id": "s01-song", "animations": [
        {"index": 1, "text": "He wrote a song.", "cue": "", "mood": "neutral"},
        {"index": 2, "text": "It was about his father.", "cue": "", "mood": "neutral"}]}]}
    event_list: list[str] = []
    with _SpeechServer():
        model_endpoint_client.send_json_for_bytes = lambda endpoint, path, body: event_list.append(body["input"]) or _make_spoken_wav()
        narration_service.narrate_script(script=script, language="en", output_root=Path(tempfile.mkdtemp()),
                                         face_voice="zonos3:Thaddeus", report_line=event_list.append)
    expected_list = ["He wrote a song.", "s01-song: line 1 of 2 is spoken", "It was about his father.", "s01-song: line 2 of 2 is spoken"]
    harness.check("each line is reported right after it is spoken", event_list == expected_list, str(event_list))


def test_a_voice_with_a_chosen_seed_speaks_every_line_with_it_defect():
    # Defect: the owner picked seed 42 of five samples for the "Who is" narrator, and only a line that carried its own take could
    # be spoken with it; every other line kept the program's seed 7. Fix: `narration.zonos3.voiceSeeds` names a voice's seed,
    # sent with each of its lines that has no take of its own.
    voice = "zonos3:default_de4d191ca7574982"
    chosen = tts_service._build_speech_request(engine="kokoro", voice=voice, speed=1.0, language="en", mood="neutral",
                                               text="His story starts in Detroit.")
    own_take = tts_service._build_speech_request(engine="kokoro", voice=voice, speed=1.0, language="en", mood="neutral",
                                                 text="His story starts in Detroit.", seed=5)
    harness.check("the voice's chosen seed is asked for", chosen.seed == 42, str(chosen.seed))
    harness.check("a line's own take wins over it", own_take.seed == 5, str(own_take.seed))


def test_a_voice_with_a_chosen_pace_is_spoken_at_it():
    # `narration.zonos3.voiceSpeeds` names a voice's own pace, used in place of the profile's; a voice not named keeps that one
    asked_speed_list = []
    original = tts_service._speak_through_speech_server

    def record_speed(**asked):
        asked_speed_list.append(asked["speed"])
        return Path("line.wav")

    tts_service._speak_through_speech_server = record_speed
    try:
        for voice in ("zonos3:default_4562e98e005b69cc", "zonos3:default_de4d191ca7574982"):
            tts_service.speak_animation(text="His story starts in Detroit.", language="en", voice=voice)
    finally:
        tts_service._speak_through_speech_server = original
    profile_speed = config.settings.narration.speed
    harness.check("a named voice has its own pace", asked_speed_list == [1.2, profile_speed], str(asked_speed_list))


def test_a_voice_with_a_chosen_tone_speaks_its_neutral_lines_in_it_defect():
    # Defect: the owner picked the warm sample for the "Who is" narrator, and every line written `neutral` was still spoken with
    # no tone. Fix: `narration.zonos3.voiceMoods` names a voice's tone for its neutral lines; a line with a mood keeps it.
    voice = "zonos3:default_de4d191ca7574982"
    neutral = tts_service._build_speech_request(engine="kokoro", voice=voice, speed=1.0, language="en", mood="neutral",
                                                text="His story starts in Detroit.")
    sad = tts_service._build_speech_request(engine="kokoro", voice=voice, speed=1.0, language="en", mood="sad",
                                            text="His story starts in Detroit.")
    other = tts_service._build_speech_request(engine="kokoro", voice="zonos3:Thaddeus", speed=1.0, language="en",
                                              mood="neutral", text="His story starts in Detroit.")
    harness.check("a neutral line is spoken in the voice's chosen tone", neutral.mood == "warm", neutral.mood)
    harness.check("a line with a mood of its own keeps it", sad.mood == "sad", sad.mood)
    harness.check("another voice's neutral line stays neutral", other.mood == "neutral", other.mood)


def test_a_velvetvoice_line_is_asked_with_its_take_defect():
    # Defect: a take picked for a VelvetVoice voice (the owner chose "Michael, take 2") could not be asked for: the request
    # dropped the take for every engine but ZONOS3-Mini, and VelvetVoice spoke every line with its one fixed seed.
    # Fix: a VelvetVoice request carries the take as its seed.
    with_take = tts_service._build_speech_request(engine="kokoro", voice="velvet:michael", speed=1.0, language="en", mood="",
                                                  text="This is Santorini, in Greece.", seed=7)
    harness.check("a VelvetVoice voice is asked with the take as its seed", with_take.seed == 7, str(with_take.seed))
    no_take = tts_service._build_speech_request(engine="kokoro", voice="velvet:michael", speed=1.0, language="en", mood="",
                                                text="This is Santorini, in Greece.")
    harness.check("a VelvetVoice line with no take has no seed", no_take.seed is None, str(no_take.seed))


def test_a_new_take_is_a_new_sound_in_the_cache_defect():
    # Defect: a line spoken once was kept under its request, and with no take in the request, speaking it again in another take
    # was impossible. Fix: the take is the request's seed, the cache key hashes the whole body, so each take is its own sound.
    with _SpeechServer() as server:
        paths = {take: tts_service.speak_animation(text="Here comes Sock Panic!", language="en", voice="zonos3:Thaddeus", seed=take)
                 for take in (13, 14)}
        paths[None] = tts_service.speak_animation(text="Here comes Sock Panic!", language="en", voice="zonos3:Thaddeus")
        asked_after_three = len(server.body_list)
        tts_service.speak_animation(text="Here comes Sock Panic!", language="en", voice="zonos3:Thaddeus", seed=13)
        asked_after_again = len(server.body_list)
    harness.check("three takes are three sounds", len({str(path) for path in paths.values()}) == 3, str(paths))
    harness.check("each take is asked of the server once", asked_after_three == 3, str(server.body_list))
    harness.check("the same take again comes from the cache", asked_after_again == 3, str(server.body_list))
    harness.check("the body carries each take as `seed`, and none for a line with no take",
                  [body.get("seed") for body in server.body_list] == [13, 14, None], str(server.body_list))


def test_the_narration_speaks_every_piece_of_a_line_in_its_take_defect():
    # Defect: the narration never gave a line's take to the voice, so a take set on an animation changed nothing. Fix: the
    # animation's `take` is the seed of its words, of each mood part of it, and of the words around a marked term.
    with _SpeechServer() as server:
        folder = Path(tempfile.mkdtemp(prefix="take-line-"))
        try:
            narration_service._write_animation_audio(animation={"text": "Here comes Sock Panic!", "mood": "calm", "take": 13},
                                                     language="en", voice="zonos3:Thaddeus", animation_path=folder / "one.wav")
            one_piece = [body.get("seed") for body in server.body_list]
            server.body_list.clear()
            segments = [{"text": "Here comes", "mood": "calm"}, {"text": "Sock Panic!", "mood": "happy"}]
            narration_service._write_animation_audio(animation={"text": "Here comes Sock Panic!", "mood": "calm", "take": 21,
                                                                "moodSegments": segments},
                                                     language="en", voice="zonos3:Thaddeus", animation_path=folder / "parts.wav")
            two_parts = [body.get("seed") for body in server.body_list]
            server.body_list.clear()
            narration_service._write_animation_audio(animation={"text": "Here comes Sock Panic!", "mood": "calm"},
                                                     language="en", voice="zonos3:Thaddeus", animation_path=folder / "none.wav")
            no_take = [body.get("seed") for body in server.body_list]
        finally:
            shutil.rmtree(folder, ignore_errors=True)
    harness.check("the words are spoken in the take", one_piece == [13], str(one_piece))
    harness.check("each mood part is spoken in the take", two_parts == [21, 21], str(two_parts))
    harness.check("a line with no take is asked with no seed", no_take == [None], str(no_take))


def test_a_plain_line_is_spoken_with_no_exclamation_mark_defect():
    # Defect: a who-is narrator has no mood, but the voice model acted the "!" of a quotation ("Damn it! It's not fair!"), and the
    # owner heard "sudden feelings in the voice". Fix: a `neutral` line goes to the voice with full stops; other moods keep the mark.
    with _SpeechServer() as server:
        folder = Path(tempfile.mkdtemp(prefix="plain-line-"))
        try:
            for mood in ("neutral", "happy"):
                narration_service._write_animation_audio(animation={"text": "Damn it! It's not fair! Why?!", "mood": mood}, language="en",
                                                         voice="zonos3:Thaddeus", animation_path=folder / f"{mood}.wav")
        finally:
            shutil.rmtree(folder, ignore_errors=True)
    input_list = [body.get("input") for body in server.body_list]
    harness.check("a plain line has full stops, and its question stays one", input_list[:3] == ["Damn it.", "It's not fair.", "Why?"],
                  str(input_list))
    harness.check("a happy line keeps its marks", input_list[3:] == ["Damn it!", "It's not fair!", "Why?!"], str(input_list))


def _make_project(animation_list: list[dict]) -> dict:
    projects_dir = Path(tempfile.mkdtemp())
    project = project_store.create_project(projects_dir, "Sock Panic", "long", "admin")
    project["scenes"][0]["animations"] = animation_list

    return project


def test_a_studio_project_writes_an_animations_take_into_the_script_defect():
    # Defect: the full build wrote the script's animations from the project's words, mood and speaker only, so a take set on an
    # animation never reached the voice. Fix: a take that is a whole number from 1 to 999 is written beside the animation's
    # text as `take`; an animation with none, or with a value that is no such number, is written with none.
    cases = [("a take of 13", 13, 13), ("the lowest take", 1, 1), ("the highest take", 999, 999), ("no take", None, None),
             ("a take of 0", 0, None), ("a take of 1000", 1000, None), ("a take with decimals", 5.5, None),
             ("a take that is a text", "13", None), ("a take that is true", True, None)]
    animation_list = [{"words": f"Line {number}.", "mood": "calm", "events": [],
                       **({} if given is None else {"take": given})} for number, (_, given, _) in enumerate(cases, start=1)]
    project = _make_project(animation_list)
    output_file = Path(tempfile.mkdtemp()) / "video.mp4"
    studio_project_service.write_run_folder(project, output_file, "studio-build")
    script = json.loads((output_file.with_suffix("") / output_contract.SCRIPT_FILE).read_text(encoding="utf-8"))
    written_list = script["scenes"][0]["animations"]
    for (name, _, expected), written in zip(cases, written_list):
        harness.check(f"{name}: the script holds {expected!r}", written.get("take") == expected, str(written))
