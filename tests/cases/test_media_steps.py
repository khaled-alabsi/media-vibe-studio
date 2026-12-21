"""The program steps around the models: subtitles, narration, rendering, probing, assembly and the offline assets."""

import argparse
import hashlib
import importlib
import json
import logging
import shutil
import subprocess
import sys
import tempfile
import textwrap
import typing
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import soundfile
from PIL import Image

from support import harness
from support import kokoro_voice
from support import model_server_fakes

import config
from cli import assets_command
from models import output_contract
from models import video_format
from models.assembly_settings import AssemblySettings
from models.model_endpoint_errors import ModelEndpointError
from models.music_mix_request import MusicMixRequest
from models.run_paths import RunPaths
from models.scene_speaker_spec import SceneSpeakerSpec
from models.term_split_result import TermSplitResult
from models.validation_report import ValidationReport
from prompts import final_review_messages
from schemas.script_record import AnimationMood
from schemas.visual_spec import VisualSpec
from services import artifact_snapshot_service
from services import asset_fetch_service
from services import animation_timing_service
from services import chatterbox_speech_service
from services import final_review_service
from services import media_probe_service
from services import ming_speech_service
from services import music_bed_service
from services import narration_service
from validators import script_validator
from services import image_search_service
from services import pocket_speech_service
from services import scene_build_service
from services import scene_render_service
from services import single_scene_export_service
from services import sound_effect_service
from services import subtitle_image_service
from services import template_data_service
from services import timeline_compile_service
from services import tiny_voca_speech_service
from services import speech_wire_service
from services import tts_service
from services import video_assembly_service
from services import tall_check_service
from services import video_format_service
from utils import copy_name_utils
from utils import spoken_term_utils
from utils import srt_utils
from validators import scene_validator
from validators import still_image_validator

# the renderer runs as its own process; its line breaking is a pure function, called here with its folder on the path
sys.path.append(str(config.PLAYBOOK_ROOT / "renderer"))
import bars_template  # noqa: E402
import text_factory  # noqa: E402
import theme  # noqa: E402


def test_a_long_animation_is_split_into_two_line_cues_that_share_its_time():
    text = ("The cashier takes your order and sends it to the kitchen, where the ticket waits on a rail until the "
            "barista is free to start making your drink.")
    cues = srt_utils.build_cues([{"start": 1.0, "end": 9.0, "text": text}], offset=10.0)
    harness.check("split in two or more", len(cues) >= 2, str(cues))
    harness.check("every cue fits two lines", all(len(cue["text"]) <= srt_utils.CUE_CHARS for cue in cues), str(cues))
    harness.check("the cues cover the animation, shifted by the scene start",
                  cues[0]["start"] == 11.0 and abs(cues[-1]["end"] - 19.0) < 0.01, str(cues))
    rendered = srt_utils.render_srt(cues)
    harness.check("SRT time format", "00:00:11,000 --> " in rendered, rendered[:80])


def test_a_language_with_no_voice_is_refused_by_the_setting_to_fill():
    try:
        tts_service.find_voice("fr")
        harness.check("refused", False, "a voice was found")
    except tts_service.NarrationUnavailable as refused:
        harness.check("names the setting", "narration.engines.fr" in str(refused), str(refused))


def test_a_language_set_to_chatterbox_finds_it_as_its_engine():
    narration = config.settings.narration
    old_engine, old_voice = narration.engines.get("tr"), narration.voices.get("tr")
    narration.engines["tr"], narration.voices["tr"] = "chatterbox", "af_heart"
    try:
        harness.check("chatterbox is a known engine", tts_service.find_voice("tr") == ("chatterbox", "af_heart"),
                      str(tts_service.find_voice("tr")))
    finally:
        narration.engines["tr"], narration.voices["tr"] = old_engine, old_voice


def test_turkish_speaks_with_the_voice_the_owner_chose_and_each_animation_in_its_own_mood():
    harness.check("Turkish defaults to Pocket TTS female_1", tts_service.find_voice("tr") == ("pocket", "female_1"),
                  str(tts_service.find_voice("tr")))
    try:
        tts_service._speak_pocket(text="Hello", voice="female_1", speed=1.0, language="en", mood="calm")
        harness.check("the pocket voice refuses English", False, "it spoke English")
    except tts_service.NarrationUnavailable as refused:
        harness.check("the pocket voice refuses English by name", "only Turkish" in str(refused), str(refused))


def test_english_speaks_with_chatterbox_copying_bf_emma_and_kokoro_stays_selectable():
    # The owner heard the Chatterbox demo in the copied voice bf_emma and said "Make it default".
    harness.check("English defaults to Chatterbox copying bf_emma",
                  tts_service.find_voice("en") == ("chatterbox", "bf_emma"), str(tts_service.find_voice("en")))
    with kokoro_voice.speak_english_with_kokoro():
        harness.check("Kokoro af_heart is chosen by the settings alone",
                      tts_service.find_voice("en") == ("kokoro", "af_heart"), str(tts_service.find_voice("en")))
    request_dict = {engine: speech_wire_service.build_speech_request_body(
        request=tts_service._build_speech_request(engine=engine, voice="bf_emma", speed=1.0, language="en", mood="calm",
                                                  text="Orders wait in a line."), model=engine)
        for engine in ("kokoro", "chatterbox")}
    harness.check("an animation Kokoro spoke is never reused as Chatterbox's: the server is asked for each by name",
                  request_dict["kokoro"] != request_dict["chatterbox"], str(request_dict))


def test_piper_says_a_short_german_line_slowly_defect():
    # Defect: Piper said "Tschüss!" in 0.27 s and "Du und ich!" in 0.58 s, far faster than a person says a word to a
    # learner. Fix: a line of one or two words is stretched to 1.6 times, three to five words to 1.3 times, and an animation
    # spoken the old way is never reused.
    harness.check("one word is said slowest", tts_service._find_short_line_stretch("Tschüss!") == 1.6)
    harness.check("three words are said slower", tts_service._find_short_line_stretch("Du und ich!") == 1.3)
    long_line = "Ich trinke jeden Morgen eine Tasse Kaffee."
    harness.check("a long line keeps the voice's pace", tts_service._find_short_line_stretch(long_line) == 1.0)


def test_each_mood_speaks_with_its_own_chatterbox_setting_defect():
    # Defect: one dial (0.8) moved by a small offset per mood put surprised and angry both at 0.95 with one guidance
    # weight, so the owner could not hear them apart. Fix: each mood has its own exaggeration and cfg_weight in
    # playbook.default.json, the values the demo measured best.
    # warm, excited, serious and curious are the news style's feelings, the values its video was spoken with; unsure is
    # the game-build style's reluctant tone, set quieter and slower than sad (not yet heard on a demo)
    # neutral is Chatterbox's own default delivery, for a style whose voice has no mood
    measured = {"neutral": (0.5, 0.5), "calm": (0.3, 0.5), "happy": (0.9, 0.3), "surprised": (1.3, 0.25), "sad": (0.5, 0.5),
                "angry": (1.8, 0.15), "warm": (0.7, 0.4), "excited": (1.1, 0.3), "serious": (0.8, 0.35),
                "curious": (1.0, 0.3), "unsure": (0.45, 0.6)}
    file_moods = json.loads(config.DEFAULT_CONFIG_FILE.read_text(encoding="utf-8"))["narration"]["chatterboxMoods"]
    harness.check("the settings file holds one setting per mood", set(file_moods) == set(measured), str(file_moods))
    for mood, (exaggeration, cfg_weight) in measured.items():
        delivery = tts_service._find_chatterbox_delivery(mood)
        harness.check(f"{mood} speaks at {exaggeration}/{cfg_weight}",
                      delivery == chatterbox_speech_service.DeliverySettings(exaggeration=exaggeration,
                                                                             cfg_weight=cfg_weight), str(delivery))
    calm_body, angry_body = (speech_wire_service.build_speech_request_body(
        request=tts_service._build_speech_request(engine="chatterbox", voice="bf_emma", speed=1.0, language="en",
                                                  mood=mood, text="Enough!"), model="chatterbox")
        for mood in ("calm", "angry"))
    harness.check("an animation is asked for apart per mood, with the mood's own delivery", calm_body != angry_body,
                  f"{calm_body} {angry_body}")
    try:
        tts_service._find_chatterbox_delivery("bored")
        harness.check("a mood with no setting is refused", False, "a delivery was found")
    except tts_service.NarrationUnavailable as refused:
        harness.check("a mood with no setting is refused by the setting to fill",
                      "narration.chatterboxMoods.bored" in str(refused), str(refused))


def _build_fake_torch(has_cuda: bool,
                      has_mps: bool) -> SimpleNamespace:
    """Give me a stand-in for torch that says only which graphics cards it sees, so no model is loaded."""

    return SimpleNamespace(cuda=SimpleNamespace(is_available=lambda: has_cuda),
                           backends=SimpleNamespace(mps=SimpleNamespace(is_available=lambda: has_mps)))


def test_chatterbox_loads_on_an_nvidia_card_first_then_apple_s_gpu_then_the_cpu():
    find_device = chatterbox_speech_service._find_device
    harness.check("an NVIDIA card wins", find_device(torch=_build_fake_torch(has_cuda=True, has_mps=True)) == "cuda")
    harness.check("then Apple's GPU", find_device(torch=_build_fake_torch(has_cuda=False, has_mps=True)) == "mps")
    harness.check("then the CPU", find_device(torch=_build_fake_torch(has_cuda=False, has_mps=False)) == "cpu")


def test_chatterbox_copies_its_voice_from_a_clip_kokoro_speaks_once():
    reference_clip = tts_service._make_reference_clip(voice="af_heart")
    samples, rate = soundfile.read(reference_clip)
    harness.check("the clip is several seconds of speech", len(samples) / rate > 5.0, f"{len(samples) / rate:.1f} s")
    harness.check("the clip is made once and reused", tts_service._make_reference_clip(voice="af_heart") == reference_clip)
    harness.check("an empty voice keeps Chatterbox's own voice", tts_service._make_reference_clip(voice="") is None)


def test_chatterbox_long_pauses_are_shortened_and_a_click_after_the_last_word_dropped_defect():
    # Defect: a Turkish animation of 7 s of speech came out 20.6 s long (long silences, then a click 9 s after the last
    # word), so phase 3 refused its pace and stopped the run. Fix: long pauses become 0.4 s, the stray click is dropped.
    rate = 24000
    speech = (0.3 * np.sin(np.arange(rate) * 0.05)).astype(np.float32)          # one second of loud sound
    silence = np.zeros(rate * 3, dtype=np.float32)
    click = (0.3 * np.ones(int(rate * 0.1))).astype(np.float32)
    samples = np.concatenate([speech, silence, speech, silence, click, silence])
    cleaned = chatterbox_speech_service.remove_long_pauses(samples=samples, sample_rate=rate)
    seconds = len(cleaned) / rate
    harness.check("two seconds of speech, one short pause, no click", 2.4 <= seconds <= 2.6, f"{seconds:.2f} s")
    short_pause = np.concatenate([speech, np.zeros(int(rate * 0.3), dtype=np.float32), speech])
    harness.check("a short pause between words is kept as it is",
                  len(chatterbox_speech_service.remove_long_pauses(samples=short_pause, sample_rate=rate))
                  >= len(short_pause) - int(rate * 0.1))


def test_every_mood_a_script_may_give_has_a_voice_setting_and_a_turkish_emotion_defect():
    # Defect: the owner wanted news lines spoken warm, excited, serious or curious, but a script could only give calm,
    # happy, surprised, sad or angry, so a greeting came out flat. Fix: the four news feelings are moods of an animation,
    # each with its Chatterbox setting, and the Turkish voice, which knows five emotions, takes the nearest one.
    mood_list = list(typing.get_args(AnimationMood))
    pocket_emotion_list = ["calm", "happy", "surprised", "sad", "angry"]
    for mood in ("warm", "excited", "serious", "curious"):
        harness.check(f"an animation may be {mood}", mood in mood_list, str(mood_list))
    for mood in mood_list:
        harness.check(f"Chatterbox has a setting for {mood}", mood in config.settings.narration.chatterbox_moods,
                      str(sorted(config.settings.narration.chatterbox_moods)))
        emotion = pocket_speech_service.NEAREST_EMOTIONS.get(mood, mood)
        harness.check(f"the Turkish voice speaks {mood} as one of its emotions", emotion in pocket_emotion_list, emotion)


def test_a_chatterbox_line_keeps_the_soft_end_of_its_last_word_defect():
    # Defect: the owner heard "And what happens now?", "Back to you in the studio." and "Good night." cut off, even after
    # they were spoken again: only 0.1 s was kept after the last loud moment, so a word's soft end (still sounding, but
    # below the loud level) was dropped. Fix: the soft end is kept until it fades to silence, then 0.1 s more.
    rate = 24000
    speech = (0.3 * np.sin(np.arange(rate) * 0.05)).astype(np.float32)          # one second of loud sound
    fading = np.linspace(0.04, 0.008, int(rate * 0.3)).astype(np.float32)
    soft_end = (fading * np.sin(np.arange(len(fading)) * 0.05)).astype(np.float32)  # below the loud level, still heard
    samples = np.concatenate([speech, soft_end, np.zeros(rate, dtype=np.float32)])
    cleaned = chatterbox_speech_service.remove_long_pauses(samples=samples, sample_rate=rate)
    harness.check("the last word's soft end is kept whole", len(cleaned) >= len(speech) + len(soft_end),
                  f"{len(cleaned) / rate:.2f} s of {(len(speech) + len(soft_end)) / rate:.2f} s")
    harness.check("the silence after it is still dropped", len(cleaned) <= len(speech) + len(soft_end) + int(0.2 * rate),
                  f"{len(cleaned) / rate:.2f} s")


class _FakeLineReader:
    """Stands in for Whisper: hears each spoken try as the next text of `heard_list`, the last one again after it."""

    suppress_token_list = [-1]

    def __init__(self, heard_list: list[str]):
        self.heard_list = heard_list
        self.call_count = 0

    def transcribe(self, audio, language, suppress_tokens):
        heard = self.heard_list[min(self.call_count, len(self.heard_list) - 1)]
        self.call_count += 1

        return [SimpleNamespace(text=heard)], None


class _FakeChatterbox:
    """Stands in for Chatterbox: speaks one second of tone per call from a list of endings, each a line that stops loud
    (cut mid-word) or fades to silence, and counts the calls."""

    sr = 24000

    def __init__(self, ending_list: list[str]):
        self.ending_list = ending_list
        self.call_count = 0

    def generate(self, text, **settings):
        torch = __import__("torch")
        ending = self.ending_list[min(self.call_count, len(self.ending_list) - 1)]
        self.call_count += 1
        seconds = 6 if ending == "made-up words" else 1                          # a short line that goes on talking
        tone = 0.3 * np.sin(np.arange(self.sr * seconds) * 0.05)
        if ending in ("quiet", "made-up words"):
            tone[-int(self.sr * 0.2):] = 0.0
        else:
            tone[-int(self.sr * 0.02):] = 0.9                                   # still at full volume when it stops

        return torch.tensor(tone, dtype=torch.float32).unsqueeze(0)


def test_a_chatterbox_line_cut_mid_word_is_spoken_again_and_never_ends_on_a_click_defect():
    if not harness.has_model_packages("torch"):
        return
    # Defect: in a news video Chatterbox stopped "Good night." while the word still sounded at full volume, and three
    # other lines ("Thank you.", "Back to you in the studio.") ended loud too: the owner heard the voice cut off. Fix: a
    # line that ends loud is spoken again, the quietest ending is kept, and every line ends on a short fade.
    loader, reader_loader = chatterbox_speech_service._load_chatterbox, chatterbox_speech_service._load_line_reader
    delivery = chatterbox_speech_service.DeliverySettings(exaggeration=0.5, cfg_weight=0.5)
    try:
        chatterbox_speech_service._load_line_reader = lambda: _FakeLineReader(heard_list=["Good night."])
        cut_then_quiet = _FakeChatterbox(ending_list=["cut", "quiet"])
        chatterbox_speech_service._load_chatterbox = lambda is_english_model: cut_then_quiet
        samples, rate = chatterbox_speech_service.speak_chatterbox(text="Good night.", reference_clip=None, speed=1.0,
                                                                   language="en", delivery=delivery)
        harness.check("a line cut mid-word is spoken again until one ends quietly", cut_then_quiet.call_count == 2,
                      str(cut_then_quiet.call_count))
        always_cut = _FakeChatterbox(ending_list=["cut"])
        chatterbox_speech_service._load_chatterbox = lambda is_english_model: always_cut
        samples, rate = chatterbox_speech_service.speak_chatterbox(text="Good night.", reference_clip=None, speed=1.0,
                                                                   language="en", delivery=delivery)
        harness.check("a short line still cut after every try is spoken six times, no more",
                      always_cut.call_count == chatterbox_speech_service.SHORT_LINE_TRIES, str(always_cut.call_count))
        harness.check("its last sample is silent, so it does not click", abs(float(samples[-1])) < 1e-6,
                      f"{float(samples[-1]):.3f}")
    finally:
        chatterbox_speech_service._load_chatterbox = loader
        chatterbox_speech_service._load_line_reader = reader_loader


def test_a_short_chatterbox_line_that_goes_on_with_made_up_words_is_spoken_again_defect():
    if not harness.has_model_packages("torch"):
        return
    # Defect: in a news video Chatterbox spoke "Thank you." as "Thank you, and sad days often end here." (2.9 s), and
    # other tries ran 10 s of words no script had. Fix: a line far longer than its words allow is spoken again, and
    # when every try is too long the shortest is kept.
    loader, reader_loader = chatterbox_speech_service._load_chatterbox, chatterbox_speech_service._load_line_reader
    delivery = chatterbox_speech_service.DeliverySettings(exaggeration=0.7, cfg_weight=0.4)
    try:
        talks_on_then_right = _FakeChatterbox(ending_list=["made-up words", "quiet"])
        chatterbox_speech_service._load_line_reader = lambda: _FakeLineReader(heard_list=["Thank you."])
        chatterbox_speech_service._load_chatterbox = lambda is_english_model: talks_on_then_right
        samples, rate = chatterbox_speech_service.speak_chatterbox(text="Thank you.", reference_clip=None, speed=1.0,
                                                                   language="en", delivery=delivery)
        harness.check("a short line that goes on talking is spoken again", talks_on_then_right.call_count == 2,
                      str(talks_on_then_right.call_count))
        harness.check("the try of the right length is kept", len(samples) / rate < 1.5, f"{len(samples) / rate:.1f} s")
        long_line = " ".join(["word"] * 9)
        chatterbox_speech_service._load_line_reader = lambda: _FakeLineReader(heard_list=[long_line])
        long_and_right = _FakeChatterbox(ending_list=["made-up words"])
        chatterbox_speech_service._load_chatterbox = lambda is_english_model: long_and_right
        chatterbox_speech_service.speak_chatterbox(text=long_line, reference_clip=None, speed=1.0, language="en",
                                                   delivery=delivery)
        harness.check("a nine-word line of 6 s is the right length and spoken once", long_and_right.call_count == 1,
                      str(long_and_right.call_count))
        unspaced = _FakeChatterbox(ending_list=["made-up words"])
        chatterbox_speech_service._load_chatterbox = lambda is_english_model: unspaced
        chatterbox_speech_service._load_line_reader = lambda: _FakeLineReader(heard_list=["谢谢大家今天来到这里"])
        chatterbox_speech_service.speak_chatterbox(text="谢谢大家今天来到这里", reference_clip=None, speed=1.0,
                                                   language="zh", delivery=delivery)
        harness.check("a Chinese line, whose words have no spaces, is not judged by its length",
                      unspaced.call_count == 1, str(unspaced.call_count))
    finally:
        chatterbox_speech_service._load_chatterbox = loader
        chatterbox_speech_service._load_line_reader = reader_loader


def test_a_chatterbox_line_of_the_right_length_with_words_its_text_lacks_is_spoken_again_defect():
    if not harness.has_model_packages("torch"):
        return
    # Defect: in news v3 Chatterbox spoke "Thank you, Kicky." as "Thank you, Kiki. Well, thank you." in 2.6 s and "Good
    # night." as "Goodnight. Day.", both short enough to pass the length check, and the owner would have heard them.
    # Fix: each try is read back with Whisper and spoken again when its words differ; a short line gets six tries.
    loader, reader_loader = chatterbox_speech_service._load_chatterbox, chatterbox_speech_service._load_line_reader
    delivery = chatterbox_speech_service.DeliverySettings(exaggeration=0.5, cfg_weight=0.5)
    try:
        for text, wrong in (("Thank you, Kicky.", "Thank you, Kiki. Well, thank you."),
                            ("Good night.", "Goodnight. Day.")):
            speaker = _FakeChatterbox(ending_list=["quiet"])
            chatterbox_speech_service._load_chatterbox = lambda is_english_model: speaker
            reader = _FakeLineReader(heard_list=[wrong, text])
            chatterbox_speech_service._load_line_reader = lambda: reader
            chatterbox_speech_service.speak_chatterbox(text=text, reference_clip=None, speed=1.0, language="en",
                                                       delivery=delivery)
            harness.check(f"'{wrong}' for '{text}' is spoken again", speaker.call_count == 2, str(speaker.call_count))

        speaker = _FakeChatterbox(ending_list=["quiet"])
        chatterbox_speech_service._load_chatterbox = lambda is_english_model: speaker
        chatterbox_speech_service._load_line_reader = lambda: _FakeLineReader(heard_list=["Thank you, Kiki."])
        chatterbox_speech_service.speak_chatterbox(text="Thank you, Kicky.", reference_clip=None, speed=1.0,
                                                   language="en", delivery=delivery)
        harness.check("a name Whisper only mishears ('Kiki' for 'Kicky') is spoken once", speaker.call_count == 1,
                      str(speaker.call_count))

        long_line = "Back to you in the studio, Miss Muzzle."
        speaker = _FakeChatterbox(ending_list=["quiet"])
        chatterbox_speech_service._load_chatterbox = lambda is_english_model: speaker
        chatterbox_speech_service._load_line_reader = lambda: _FakeLineReader(heard_list=["Back to you in the studio."])
        chatterbox_speech_service.speak_chatterbox(text=long_line, reference_clip=None, speed=1.0, language="en",
                                                   delivery=delivery)
        harness.check("a longer line that loses words is spoken three times, no more",
                      speaker.call_count == chatterbox_speech_service.SPEAK_TRIES, str(speaker.call_count))
        harness.check("'Goodnight' heard for 'Good night' says its words",
                      chatterbox_speech_service.has_its_script_words(heard="Goodnight.", text="Good night."))
    finally:
        chatterbox_speech_service._load_chatterbox = loader
        chatterbox_speech_service._load_line_reader = reader_loader


class _FakeTinyVoca:
    """Stands in for tiny-voca: speaks one second of tone at its 24 kHz rate and keeps each (text, voice, speed) asked."""

    def __init__(self):
        self.call_list = []

    def __call__(self,
                 text: str,
                 voice: str,
                 speed: float) -> tuple[np.ndarray, int]:
        self.call_list.append((text, voice, speed))
        rate = 24000

        return (0.3 * np.sin(2 * np.pi * 220 * np.arange(rate) / rate)).astype(np.float32), rate


def test_a_run_with_the_tiny_voca_profile_speaks_english_animations_with_tiny_voca():
    # The owner: "Yes keep the tiny model", as an extra English voice for the doodle characters; Chatterbox stays the
    # default. `--profile tiny-voca` picks it: the narrator in F2, a male character and a new term in M2.
    harness.check("English stays Chatterbox by default", tts_service.find_voice("en")[0] == "chatterbox",
                  str(tts_service.find_voice("en")))
    old_settings, old_overrides, old_profile = config.settings, config.LOCAL_OVERRIDES, config.PROFILE_NAME
    old_speak, old_cache_dir = tiny_voca_speech_service.speak_tiny_voca, tts_service.CACHE_DIR
    fake = _FakeTinyVoca()
    tiny_voca_speech_service.speak_tiny_voca = fake
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    speech_server = model_server_fakes.serving_speech_engines()
    try:
        config.load_profile("tiny-voca")
        speech_server.__enter__()                             # the voice is a model server's; it speaks the stand-in
        harness.check("the profile picks tiny-voca F2", tts_service.find_voice("en") == ("tiny-voca", "F2"),
                      str(tts_service.find_voice("en")))
        speaker_voices = tts_service.find_speaker_voices(characters=[{"id": "c1", "name": "Dot", "voice": "male"}],
                                                         language="en")
        narrator_animation = tts_service.speak_animation(text="A small doodle waves hello.", language="en", mood="happy")
        character_animation = tts_service.speak_animation(text="Hi there!", language="en", voice=speaker_voices["c1"])
        harness.check("tiny-voca spoke the narrator in F2 and the male character in M2",
                      fake.call_list == [("A small doodle waves hello.", "F2", 1.0), ("Hi there!", "M2", 1.0)],
                      str(fake.call_list))
        samples, rate = soundfile.read(narrator_animation)
        harness.check("the animation's WAV holds what tiny-voca spoke, at its rate", rate == 24000 and len(samples) > 0.9 * rate,
                      f"{len(samples)} samples at {rate}")
        harness.check("each animation has its own WAV", narrator_animation != character_animation)
        tts_service.speak_animation(text="A small doodle waves hello.", language="en", mood="happy")
        harness.check("an animation spoken once is reused, not spoken again", len(fake.call_list) == 2, str(fake.call_list))
        try:
            tts_service.speak_animation(text="Hi!", language="en", voice="af_heart")
            harness.check("a Kokoro voice is refused", False, "tiny-voca spoke af_heart")
        except (tts_service.NarrationUnavailable, ModelEndpointError) as refused:       # the server's refusal comes back as its answer
            harness.check("a voice tiny-voca lacks is refused by the settings to fill",
                          "F2, M2" in str(refused) and "narration.voices.en" in str(refused), str(refused))
    finally:
        speech_server.__exit__(None, None, None)
        config.settings, config.LOCAL_OVERRIDES, config.PROFILE_NAME = old_settings, old_overrides, old_profile
        tiny_voca_speech_service.speak_tiny_voca, tts_service.CACHE_DIR = old_speak, old_cache_dir


def test_a_run_with_the_ming_profile_speaks_english_animations_in_its_designed_voice():
    # `--profile ming` speaks English in a voice Ming designs from the profile's description, every animation on its own
    old_settings, old_overrides, old_profile = config.settings, config.LOCAL_OVERRIDES, config.PROFILE_NAME
    old_speak_ming, old_cache_dir = ming_speech_service.speak_ming, tts_service.CACHE_DIR
    speak_call_list = []

    def speak_fake_ming(ming_settings, text: str, voice_description: str) -> tuple[np.ndarray, int]:
        speak_call_list.append((text, voice_description))
        rate = 44100

        return (0.3 * np.sin(2 * np.pi * 220 * np.arange(rate) / rate)).astype(np.float32), rate

    ming_speech_service.speak_ming = speak_fake_ming
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    speech_server = model_server_fakes.serving_speech_engines()
    try:
        config.load_profile("ming")
        speech_server.__enter__()                             # the voice is a model server's; it speaks the stand-in
        harness.check("the profile picks Ming's kawaii voice", tts_service.find_voice("en") == ("ming", "kawaii"),
                      str(tts_service.find_voice("en")))
        try:
            config.settings.narration.ming.python, config.settings.narration.ming.repository_dir = "", ""
            tts_service.speak_animation(text="Plants eat light.", language="en")
            harness.check("a machine without Ming is refused", False, "Ming spoke with no install set")
        except (tts_service.NarrationUnavailable, ModelEndpointError) as refused:       # the server's refusal comes back as its answer
            harness.check("a machine without Ming is refused by the settings to fill",
                          "narration.ming.python" in str(refused) and "playbook.local.json" in str(refused),
                          str(refused))
        config.settings.narration.ming.python, config.settings.narration.ming.repository_dir = "python", "/ming"
        first_animation = tts_service.speak_animation(text="Plants eat light.", language="en", mood="excited")
        tts_service.speak_animation(text="They make sugar.", language="en")
        kawaii_description = config.settings.narration.ming.voices["kawaii"]
        harness.check("each animation is spoken in the voice the profile's description designs",
                      speak_call_list == [("Plants eat light.", kawaii_description),
                                          ("They make sugar.", kawaii_description)],
                      str(speak_call_list))
        samples, rate = soundfile.read(first_animation)
        harness.check("the animation's WAV holds what Ming spoke, at its rate", rate == 44100 and len(samples) > 0.9 * rate,
                      f"{len(samples)} samples at {rate}")
        for language, voice in (("en", "af_heart"), ("de", "kawaii")):
            try:
                tts_service._speak_ming(text="Hi!", voice=voice, speed=1.0, language=language, mood="calm")
                harness.check(f"Ming refuses {voice} in {language}", False, "Ming spoke it")
            except tts_service.NarrationUnavailable as refused:
                harness.check(f"Ming refuses {voice} in {language} by name", repr(language if language != "en" else voice)
                              in str(refused), str(refused))
    finally:
        speech_server.__exit__(None, None, None)
        config.settings, config.LOCAL_OVERRIDES, config.PROFILE_NAME = old_settings, old_overrides, old_profile
        ming_speech_service.speak_ming, tts_service.CACHE_DIR = old_speak_ming, old_cache_dir


def test_slowed_speech_lasts_longer_by_the_speed_and_keeps_its_pitch():
    # FFmpeg's atempo replaced a phase vocoder whose echo the owner heard; an echo is judged by ear, so this checks
    # only what the stretch must keep: the length 1/speed and the pitch.
    rate = 24000
    tone = (0.3 * np.sin(2 * np.pi * 220 * np.arange(rate * 2) / rate)).astype(np.float32)
    slowed = chatterbox_speech_service.apply_speech_speed(samples=tone, sample_rate=rate, speed=0.9)
    harness.check("lasts 1/0.9 as long", abs(len(slowed) / rate - 2 / 0.9) < 0.05, f"{len(slowed) / rate:.3f} s")
    spectrum = np.abs(np.fft.rfft(slowed))
    peak_hz = float(np.argmax(spectrum)) * rate / len(slowed)
    harness.check("the pitch stays 220 Hz", abs(peak_hz - 220) < 3, f"{peak_hz:.1f} Hz")


def test_the_cyberpunk_voice_effect_changes_the_voice_and_keeps_its_length_and_an_unknown_one_is_refused():
    rate = 24000
    folder = Path(tempfile.mkdtemp())
    voice = (0.3 * np.sin(2 * np.pi * 200 * np.arange(rate * 3) / rate)).astype(np.float32)
    soundfile.write(folder / "narration.wav", voice, rate)
    treated = music_bed_service.apply_voice_effect(narration_file=folder / "narration.wav", effect_id="cyberpunk",
                                                   output_file=folder / "treated.wav")
    samples, treated_rate = soundfile.read(treated, dtype="float32")
    harness.check("the treated voice is as long as the voice", abs(len(samples) / treated_rate - 3.0) < 0.3,
                  f"{len(samples) / treated_rate:.2f} s")
    harness.check("the voice sounds different", len(samples) > 0 and float(np.sqrt(np.mean((samples[:len(voice)] - voice[:len(samples)]) ** 2))) > 0.02, "")
    lowered = music_bed_service.apply_voice_effect(narration_file=folder / "narration.wav", effect_id="android",
                                                   output_file=folder / "android.wav")
    low_samples, low_rate = soundfile.read(lowered, dtype="float32")
    harness.check("the android voice keeps the voice's length though it is lowered", abs(len(low_samples) / low_rate - 3.0) < 0.15,
                  f"{len(low_samples) / low_rate:.2f} s")
    mixed = music_bed_service.build_music_bed(request=MusicMixRequest(
        narration_file=folder / "narration.wav", track_file=music_bed_service.find_music_track("arcade-8-bit-loop"),
        seconds=3.0, output_file=folder / "mixed.wav", voice_effect="cyberpunk"))
    heard, heard_rate = soundfile.read(mixed, dtype="float32")
    harness.check("the treated voice with music is as long as the video", abs(len(heard) / heard_rate - 3.0) < 0.05,
                  f"{len(heard) / heard_rate:.2f} s")
    try:
        music_bed_service.find_voice_filters("robot")
        harness.check("an unknown effect is refused", False, "filters were given")
    except music_bed_service.VoiceEffectUnknown as refused:
        harness.check("an unknown effect is refused naming the effects", "cyberpunk" in str(refused), str(refused))


def test_music_is_laid_under_the_narration_quietly_for_exactly_its_length():
    rate = 24000
    folder = Path(tempfile.mkdtemp())
    voice = (0.3 * np.sin(2 * np.pi * 200 * np.arange(rate * 4) / rate)).astype(np.float32)
    soundfile.write(folder / "narration.wav", voice, rate)
    track = music_bed_service.find_music_track("calm-ambient-pad-loop")
    mixed = music_bed_service.build_music_bed(request=MusicMixRequest(
        narration_file=folder / "narration.wav", track_file=track, seconds=4.0, output_file=folder / "mixed.wav"))
    samples, mixed_rate = soundfile.read(mixed, dtype="float32")
    harness.check("exactly the video's length", abs(len(samples) / mixed_rate - 4.0) < 0.05,
                  f"{len(samples) / mixed_rate:.2f} s")
    voice_rms = float(np.sqrt(np.mean(voice ** 2)))
    added_rms = float(np.sqrt(np.mean((samples[:len(voice)] - voice[:len(samples)]) ** 2))) if mixed_rate == rate else 0.0
    harness.check("the music stays far under the voice", added_rms < voice_rms / 4, f"{added_rms:.4f} vs {voice_rms:.4f}")
    try:
        music_bed_service.find_music_track("loud-rock")
        harness.check("an unknown track is refused", False, "a file was given")
    except music_bed_service.MusicTrackUnknown as refused:
        harness.check("an unknown track is refused naming the tracks", "calm-ambient-pad-loop" in str(refused),
                      str(refused))
    silent_voice = np.zeros(rate * 24, dtype=np.float32)
    soundfile.write(folder / "silent.wav", silent_voice, rate)
    settled = music_bed_service.build_music_bed(request=MusicMixRequest(
        narration_file=folder / "silent.wav", track_file=music_bed_service.find_music_track("arcade-8-bit-loop"),
        seconds=24.0, output_file=folder / "settled.wav", level_db=-10, settle_db=-9))
    heard, heard_rate = soundfile.read(settled, dtype="float32")
    early = float(np.sqrt(np.mean(heard[int(3 * heard_rate):int(6 * heard_rate)] ** 2)))
    late = float(np.sqrt(np.mean(heard[int(16 * heard_rate):int(19 * heard_rate)] ** 2)))
    harness.check("a settling track is quieter late than early, and still there", 0.05 * early < late < 0.6 * early,
                  f"early {early:.4f}, late {late:.4f}")
    harness.check("the 8-bit tune sits louder under the voice than the standard level, which a track without its own keeps",
                  music_bed_service.find_music_level("arcade-8-bit-loop") > music_bed_service.find_music_level("calm-ambient-pad-loop")
                  == music_bed_service.MUSIC_UNDER_SPEECH_DB, "")


def test_effects_mark_what_the_viewer_sees_at_most_one_per_animation():
    animations = [{"index": index, "start": 2.0 * (index - 1), "end": 2.0 * index - 0.2} for index in (1, 2, 3, 4, 5)]
    map_scene = {"template": "map", "animations": animations,
                 "events": [{"animation": 1, "action": "shade"}, {"animation": 2, "action": "mark"},
                            {"animation": 2, "action": "highlight"}, {"animation": 3, "action": "highlight"},
                            {"animation": 4, "action": "highlight"}, {"animation": 5, "action": "highlight"}]}
    card = {"template": "card", "animations": animations, "events": [{"animation": 1, "action": "show"}]}
    planned = sound_effect_service.build_effect_plan([{"start": 10.0, "timeline": map_scene},
                                                {"start": 30.0, "timeline": card}])
    harness.check("the scene arrives with a whoosh, the pin drops, highlights ding at most twice", planned ==
                  [(10.0, "whoosh-soft"), (12.0, "pin-drop"), (14.0, "glass-ding"), (16.0, "glass-ding")], str(planned))
    narration = np.zeros(24000 * 20, dtype=np.float32)
    narration[:100] = 0.5
    mixed = sound_effect_service.add_effects(narration=narration, rate=24000, planned=[(10.0, "pin-drop")])
    harness.check("the narration keeps its length", len(mixed) == len(narration))
    harness.check("the effect is heard at its time, under the voice's peak",
                  0 < float(np.max(np.abs(mixed[24000 * 10:24000 * 11]))) < 0.5, str(np.max(np.abs(mixed[240000:264000]))))


def test_a_video_in_the_arcade_set_hears_arcade_bleeps_on_the_same_moments():
    animations = [{"index": index, "start": 2.0 * (index - 1), "end": 2.0 * index - 0.2} for index in (1, 2, 3, 4, 5)]
    stack = {"template": "hardware_stack", "animations": animations,
             "events": [{"animation": 1, "action": "show"}, {"animation": 2, "action": "fill"},
                        {"animation": 3, "action": "highlight"}, {"animation": 4, "action": "highlight"},
                        {"animation": 5, "action": "highlight"}]}
    arcade_plan = sound_effect_service.build_effect_plan(scene_list=[{"start": 0.0, "timeline": stack}], sound_set="arcade")
    harness.check("the scene opens with a bleep, the fill charges up, the power-up sounds at most twice", arcade_plan ==
                  [(0.0, "arcade-open"), (2.0, "arcade-charge-up"), (4.0, "arcade-power-up"), (6.0, "arcade-power-up")],
                  str(arcade_plan))
    standard_plan = sound_effect_service.build_effect_plan(scene_list=[{"start": 0.0, "timeline": stack}])
    harness.check("the standard set is the one every video had: no sound on a fill", standard_plan ==
                  [(0.0, "whoosh-soft"), (4.0, "glass-ding"), (6.0, "glass-ding")], str(standard_plan))
    every_effect_set = {effect for sound_set in sound_effect_service.SOUND_SETS.values()
                        for effect in [sound_set["arrival"], *sound_set["actions"].values()]}
    missing_list = [effect for effect in sorted(every_effect_set) if not sound_effect_service._find_effect_file(effect).is_file()]
    harness.check("every effect a set names is a file of the sound library", not missing_list, str(missing_list))


def test_releasing_chatterbox_when_it_was_never_loaded_imports_nothing():
    chatterbox_speech_service.release_chatterbox()
    harness.check("the 7-second import of Chatterbox is not paid to free nothing",
                  "chatterbox.mtl_tts" not in sys.modules)


def test_each_character_gets_a_voice_of_its_own_kind_and_none_takes_the_narrator_s():
    characters = [{"id": "ayse", "name": "Ayşe", "voice": "female"}, {"id": "ali", "name": "Ali", "voice": "male"},
                  {"id": "elif", "name": "Elif", "voice": "female"}]
    voices = tts_service.find_speaker_voices(characters, "tr")
    harness.check("the narrator keeps the chosen voice", voices["narrator"] == "female_1", str(voices))
    harness.check("each speaker has a voice of their own", len(set(voices.values())) == 4, str(voices))
    harness.check("a woman speaks in a woman's voice, a man in a man's",
                  voices["ayse"].startswith("female") and voices["ali"].startswith("male"), str(voices))
    lone = tts_service.find_speaker_voices([{"id": "hans", "name": "Hans", "voice": "male"}], "de")
    harness.check("a language with no voice of that kind falls back to the narrator's",
                  lone["hans"] == lone["narrator"], str(lone))


def test_a_german_native_in_an_english_video_speaks_with_a_german_voice_defect():
    # Defect: a run spoke one language, so the German words of an English lesson were said by an English voice (a
    # female character got `af_bella`). Fix: a character's own `language` picks its voice and the language its animations
    # are spoken in; a German man falls back to the German narrator's voice, not the English one.
    characters = [{"id": "lena", "name": "Lena", "voice": "female", "language": "de"},
                  {"id": "jonas", "name": "Jonas", "voice": "male", "language": "de"},
                  {"id": "tom", "name": "Tom", "voice": "male"}]
    voices = tts_service.find_speaker_voices(characters, "en")
    languages = tts_service.find_speaker_languages(characters=characters, language="en")
    harness.check("the German woman speaks in Kerstin's German voice", voices["lena"] == "de_DE-kerstin-low",
                  str(voices))
    harness.check("the German man speaks in the German narrator's voice",
                  voices["jonas"] == tts_service.find_voice("de")[1], str(voices))
    harness.check("an English character keeps an English voice",
                  voices["tom"] in config.settings.narration.character_voices["en"]["male"], str(voices))
    harness.check("each speaker talks in its own language",
                  languages == {"narrator": "en", "lena": "de", "jonas": "de", "tom": "en"}, str(languages))


@kokoro_voice.speak_english_with_kokoro()
def test_a_german_native_s_animation_is_spoken_by_the_german_engine_in_an_english_scene_defect():
    if not harness.has_model_packages("piper"):
        return
    # Defect: every animation of a scene was spoken in the video's language, so a German line went to the English engine.
    # Fix: each animation is spoken in its speaker's language, then brought to the scene's rate.
    root = Path(tempfile.mkdtemp())
    animations = [{"text": "In German, the word for I is short.", "cue": "a woman points at herself"},
             {"text": "Ich bin müde.", "cue": "Lena yawns", "speaker": "lena"}]
    timing = narration_service.narrate_scene({"id": "s01-a", "animations": animations}, "en", root,
                                             SceneSpeakerSpec(voices={"narrator": tts_service.find_voice("en")[1],
                                                                   "lena": "de_DE-kerstin-low"},
                                                           languages={"narrator": "en", "lena": "de"}))
    german_animation = tts_service.speak_animation(text="Ich bin müde.", language="de", voice="de_DE-kerstin-low")
    german_samples, german_rate = soundfile.read(german_animation)
    scene_rate = timing["sampleRate"]
    lena_samples, lena_rate = soundfile.read(root / timing["animations"][1]["audio"])
    harness.check("Lena's animation is the German engine's, at the scene's rate",
                  lena_rate == scene_rate
                  and abs(len(lena_samples) / lena_rate - len(german_samples) / german_rate) < 0.02,
                  f"{len(lena_samples) / lena_rate:.3f} s vs {len(german_samples) / german_rate:.3f} s")
    rms = lambda values: float(np.sqrt(np.mean(np.square(values))))
    harness.check("a line in another language than the video's is louder than the engine said it, and never clips",
                  rms(lena_samples) > 1.3 * rms(german_samples) and float(np.max(np.abs(lena_samples))) < 1.0,
                  f"{rms(lena_samples):.4f} vs {rms(german_samples):.4f}")
    repeated = narration_service.narrate_scene({"id": "s01-b", "animations": [{**animations[1], "repeat": 2}]}, "en", root,
                                               SceneSpeakerSpec(voices={"narrator": tts_service.find_voice("en")[1],
                                                                     "lena": "de_DE-kerstin-low"},
                                                             languages={"narrator": "en", "lena": "de"}))
    once = len(lena_samples) / lena_rate
    harness.check("an animation with `repeat: 2` is said twice with the repeat pause between, all inside its animation",
                  abs(repeated["animations"][0]["seconds"] - (2 * once + config.settings.narration.repeat_gap_s)) < 0.02,
                  f"{repeated['animations'][0]['seconds']} vs {2 * once + config.settings.narration.repeat_gap_s:.3f}")


@kokoro_voice.speak_english_with_kokoro()
def test_a_worked_step_s_hold_is_quiet_after_its_words_inside_its_animation():
    # The owner, on a maths video: "Human need time to process steps ... slow a bit after it, like pause". An animation's
    # `hold` adds that many seconds of quiet after its words, inside the animation, so the step stays on screen untalked over.
    root = Path(tempfile.mkdtemp())
    animation = {"text": "Next, the top-right entry: one times six, plus two times eight, is twenty-two.", "cue": "writes it"}
    plain = narration_service.narrate_scene({"id": "s01-a", "animations": [animation]}, "en", root)
    held = narration_service.narrate_scene({"id": "s01-b", "animations": [{**animation, "hold": 1.5}]}, "en", root)
    harness.check("an animation with `hold: 1.5` lasts its words plus 1.5 s",
                  abs(held["animations"][0]["seconds"] - plain["animations"][0]["seconds"] - 1.5) < 0.02,
                  f"{held['animations'][0]['seconds']} vs {plain['animations'][0]['seconds']}")
    samples, rate = soundfile.read(root / held["animations"][0]["audio"])
    harness.check("the hold is quiet", float(np.max(np.abs(samples[-int(1.4 * rate):]))) < 1e-4)
    pace = narration_service.build_pace("en")
    harness.check("the script's length estimate counts the hold",
                  abs(script_validator._estimate_scene_seconds([{**animation, "hold": 1.5}], pace)
                      - script_validator._estimate_scene_seconds([animation], pace) - 1.5) < 1e-6)


@kokoro_voice.speak_english_with_kokoro()
def test_a_scene_is_spoken_animation_by_animation_with_measured_times():
    root = Path(tempfile.mkdtemp())
    animations = [{"text": "Orders wait in a line.", "cue": "a row"}, {"text": "The cook takes the first one.", "cue": "a token"}]
    timing = narration_service.narrate_scene({"id": "s01-a", "animations": animations}, "en", root)
    first, second = timing["animations"]
    harness.check("the second animation starts after the first plus the gap",
                  abs(second["start"] - (first["end"] + config.settings.narration.animation_gap_s)) < 0.002,
                  str(timing["animations"]))
    samples, rate = soundfile.read(root / timing["audio"])
    harness.check("the scene lasts exactly its audio", abs(len(samples) / rate - timing["duration"]) < 0.002,
                  f"{len(samples) / rate} vs {timing['duration']}")
    harness.check("a second run reuses the cached animation", tts_service.speak_animation(animations[0]["text"], "en").is_file())


def test_an_animation_s_text_is_cut_at_the_first_place_its_whole_term_is_written():
    pieces = spoken_term_utils.split_at_term(text="And the name is... crema.", term="crema")
    harness.check("the term ends the animation with its full stop",
                  pieces == TermSplitResult(lead_in="And the name is...", term="crema.", rest=""), str(pieces))
    pieces = spoken_term_utils.split_at_term(text="We call it crema, and it sits on top.", term="crema")
    harness.check("words after the term are the rest",
                  pieces == TermSplitResult(lead_in="We call it", term="crema,", rest="and it sits on top."),
                  str(pieces))
    pieces = spoken_term_utils.split_at_term(text="Crema! It sits on top.", term="Crema")
    harness.check("a term that opens the animation has nothing before it",
                  pieces == TermSplitResult(lead_in="", term="Crema!", rest="It sits on top."), str(pieces))
    harness.check("a term that is only part of a word is not found",
                  spoken_term_utils.split_at_term(text="The cremator is hot.", term="crema") is None)
    harness.check("an empty term is no term", spoken_term_utils.split_at_term(text="The foam.", term=" ") is None)


def _read_samples(path: Path) -> np.ndarray:
    samples, _rate = soundfile.read(path, dtype="int16")

    return samples


@model_server_fakes.serving_speech_engines()
def test_a_german_term_and_a_second_voice_at_another_rate_join_the_scene_defect():
    if not harness.has_model_packages("piper"):
        return
    # Defect: the German term voice (Kerstin, 16000 Hz) is not recorded at the narrator's rate (Thorsten, 22050 Hz), so
    # every German animation that named a term was refused ("came back at 16000 Hz, not 22050 Hz") and the run stopped; a
    # German character in Kerstin's voice failed the same way. Fix: pieces and animations are resampled to the voice's rate.
    root = Path(tempfile.mkdtemp())
    animations = [{"text": "Die Stadt plant ihr Geld.", "cue": "ein Rathaus"},
             {"text": "Dieser Plan heißt... Haushaltsplan.", "cue": "ein Plan", "term": "Haushaltsplan"},
             {"text": "Ich suche einen Kitaplatz.", "cue": "eine Mutter", "speaker": "lena"}]
    timing = narration_service.narrate_scene({"id": "s01-a", "animations": animations}, "de", root,
                                             SceneSpeakerSpec(voices={"narrator": tts_service.find_voice("de")[1],
                                                                   "lena": "de_DE-kerstin-low"}))
    narrator_rate = soundfile.info(tts_service.speak_animation("Die Stadt plant ihr Geld.", "de")).samplerate
    harness.check("the scene is narrated at the narrator's rate", timing["sampleRate"] == narrator_rate,
                  str(timing["sampleRate"]))
    harness.check("every animation's file is at that rate",
                  all(soundfile.info(root / animation["audio"]).samplerate == narrator_rate for animation in timing["animations"]))
    # a scene that opens on the character's line is still at the narrator's rate
    first_by_lena = narration_service.narrate_scene({"id": "s02-a", "animations": [animations[2], animations[0]]}, "de", root,
                                                    SceneSpeakerSpec(voices={"narrator": tts_service.find_voice("de")[1],
                                                                          "lena": "de_DE-kerstin-low"}))
    harness.check("a scene opened by another voice is at the narrator's rate",
                  first_by_lena["sampleRate"] == narrator_rate, str(first_by_lena["sampleRate"]))


@kokoro_voice.speak_english_with_kokoro()
def test_an_animation_s_new_term_is_spoken_apart_with_the_effect_and_joined_into_the_animation():
    root = Path(tempfile.mkdtemp())
    animations = [{"text": "The foam keeps the coffee warm.", "cue": "a cup"},
             {"text": "And the name is... crema.", "cue": "the foam is lit", "term": "crema"},
             {"text": "We call it crema, and it sits on top.", "cue": "the foam", "term": "crema"}]
    timing = narration_service.narrate_scene({"id": "s01-a", "animations": animations}, "en", root)
    plain_animation, term_animation, middle_term_animation = (_read_samples(root / animation["audio"]) for animation in timing["animations"])
    rate = timing["sampleRate"]

    # 1. an animation with no term is the voice's own WAV, sample for sample
    harness.check("an animation with no term is spoken as one piece, unchanged",
                  np.array_equal(plain_animation, _read_samples(tts_service.speak_animation(animations[0]["text"], "en"))))

    # 2. the term's piece is the word in the term voice through the effect, and it ends the animation. Defect: the owner
    #    heard the term in the narrator's own voice, right after fast words and a short pause: "start fast, then slow,
    #    then pause, then the terminology ... different voices, not always the same female". Fix: the term voice is
    #    of the other sex, the lead-in slows at its end, and the pause is 0.8 s.
    term_voice = tts_service.find_term_voice("en", None)
    harness.check("the term is said in another voice than the narrator's",
                  term_voice != tts_service.find_voice("en")[1], str(term_voice))
    plain_term = _read_samples(tts_service.speak_animation("crema.", "en", voice=term_voice))
    effected_term = _read_samples(tts_service.speak_term("crema.", "en", voice=term_voice))
    harness.check("the effect changes the term's sound",
                  len(effected_term) != len(plain_term) or not np.array_equal(effected_term, plain_term))
    harness.check("the effected term keeps the animation's sample rate",
                  soundfile.info(tts_service.speak_term("crema.", "en", voice=term_voice)).samplerate == rate)
    harness.check("the animation ends with the effected term", np.array_equal(term_animation[-len(effected_term):], effected_term))

    # 3. the animation is its pieces joined, the term set apart by the pause, and its measured time is that length
    plain_lead_in = _read_samples(tts_service.speak_animation("And the name is...", "en"))
    lead_in = _read_samples(tts_service.speak_lead_in("And the name is...", "en"))
    harness.check("the words before the term slow down at their end", len(lead_in) > len(plain_lead_in),
                  f"{len(lead_in)} vs {len(plain_lead_in)}")
    harness.check("the pause before the term is long enough to hear", narration_service.TERM_PAUSE_S >= 0.8)
    pause = int(round(narration_service.TERM_PAUSE_S * rate))
    harness.check("the animation is the lead-in, the pause and the term, end to end",
                  len(term_animation) == len(lead_in) + pause + len(effected_term),
                  f"{len(term_animation)} vs {len(lead_in)} + {pause} + {len(effected_term)}")
    harness.check("the animation starts with the lead-in", np.array_equal(term_animation[:len(lead_in)], lead_in))
    term_timing = timing["animations"][1]
    harness.check("the animation's measured time is its joined length",
                  abs(term_timing["seconds"] - len(term_animation) / rate) < 0.002, str(term_timing))

    # 4. words after the term are a third piece, spoken right after it
    rest = _read_samples(tts_service.speak_animation("and it sits on top.", "en"))
    middle_lead_in = _read_samples(tts_service.speak_lead_in("We call it", "en"))
    middle_term = _read_samples(tts_service.speak_term("crema,", "en", voice=term_voice))
    harness.check("a term inside a sentence is followed by the rest of it",
                  len(middle_term_animation) == len(middle_lead_in) + pause + len(middle_term) + len(rest)
                  and np.array_equal(middle_term_animation[-len(rest):], rest), f"{len(middle_term_animation)}")

    # 5. every later time stays exact
    samples, scene_rate = soundfile.read(root / timing["audio"])
    harness.check("the scene lasts exactly its audio", abs(len(samples) / scene_rate - timing["duration"]) < 0.002)
    harness.check("the third animation starts after the second plus the gap",
                  abs(timing["animations"][2]["start"] - (term_timing["end"] + config.settings.narration.animation_gap_s)) < 0.002,
                  str(timing["animations"]))


@kokoro_voice.speak_english_with_kokoro()
def test_a_question_is_heard_apart_from_its_answer_and_the_video_opens_on_silence_defect():
    # Defect: the owner could not tell a question from its answer, nor one part from the next, and the video "started
    # too quickly": animations were 0.25 s apart, a question too, and the first word came with the first frame.
    root = Path(tempfile.mkdtemp())
    narration = config.settings.narration
    animations = [{"text": "Which cup is coldest?", "cue": "cups"}, {"text": "The one by the window.", "cue": "a cup"},
             {"text": "It cools first.", "cue": "steam"}]
    timing = narration_service.narrate_scene({"id": "s01-a", "animations": animations}, "en", root, lead_in_s=narration.lead_in_s)
    first, second, third = timing["animations"]
    harness.check("the first word comes after the lead-in", abs(first["start"] - narration.lead_in_s) < 0.002,
                  str(first))
    harness.check("an answer starts after the longer question pause",
                  abs(second["start"] - (first["end"] + narration.question_gap_s)) < 0.002, str(timing["animations"]))
    harness.check("a plain animation follows after the plain gap",
                  abs(third["start"] - (second["end"] + narration.animation_gap_s)) < 0.002, str(timing["animations"]))
    samples, rate = soundfile.read(root / timing["audio"])
    harness.check("the scene lasts exactly its audio, lead-in included",
                  abs(len(samples) / rate - timing["duration"]) < 0.002, f"{len(samples) / rate} vs {timing['duration']}")


def _make_clip(path: Path,
               seconds: float,
               size: str = "320x180") -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={size}:r=30:d={seconds}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)


def test_the_final_critics_first_still_of_a_scene_is_its_opening_not_its_first_animations_end_defect():
    # Defect: the final critic's "first still" of a scene was cut at the end of its first animation, so it reported a scene
    # opening on a finished search that the viewer sees only seconds later. Fix: it is cut a moment after the scene
    # starts, once its first event has played; a first animation shorter than that keeps its end.
    root = Path(tempfile.mkdtemp())
    _make_clip(path=root / "clip.mp4", seconds=4.0)
    timing = {"scenes": [{"slug": "s01-a", "animations": [{"start": 0.0, "end": 3.5, "text": "one"}]},
                         {"slug": "s02-b", "animations": [{"start": 0.0, "end": 3.5, "text": "two"}]},
                         {"slug": "s03-c", "animations": [{"start": 0.0, "end": 0.6, "text": "three"}]}]}
    clips = [{"slug": slug, "path": str(root / "clip.mp4"), "isFallback": False} for slug in ("s01-a", "s02-b", "s03-c")]
    cuts = final_review_service.build_cuts(clips=clips, timing=timing, cut_dir=root / "cuts")
    names = [(Path(cut["before_still"]).name, Path(cut["after_still"]).name) for cut in cuts]
    opening = f"t{final_review_service.FIRST_STILL_S:07.2f}.png"
    harness.check("the scene before a cut shows its last animation's end; the scene after it, its opening; a short first "
                  "animation its end", names == [("t0003.35.png", opening), ("t0003.35.png", "t0000.45.png")], str(names))


def test_the_final_critic_sees_the_middle_of_long_scenes_and_whether_a_presenter_was_asked_for_defect():
    # Defect: the final critic of a long video saw only the two stills at each cut, so it missed a 12 s empty opening
    # and a 12 s still frame between cuts, and it was never told the run asked for a presenter the video lacked. Fix:
    # it sees a still from the middle of each long scene (one still, not every few seconds: a local model cannot read
    # a still every 5 s of a long video), and is told whether a presenter was asked for.
    root = Path(tempfile.mkdtemp())
    _make_clip(path=root / "short.mp4", seconds=4.0)
    _make_clip(path=root / "long.mp4", seconds=60.0)
    timing = {"scenes": [{"slug": "s01-a", "animations": [{"start": 0.0, "end": 12.4, "text": "one"}]},
                         {"slug": "s02-b", "animations": [{"start": 0.0, "end": 59.0, "text": "two"}]},
                         {"slug": "s03-c", "animations": [{"start": 0.0, "end": 3.5, "text": "three"}]}]}
    clips = [{"slug": "s01-a", "path": str(root / "long.mp4"), "isFallback": False},
             {"slug": "s02-b", "path": str(root / "long.mp4"), "isFallback": False},
             {"slug": "s03-c", "path": str(root / "short.mp4"), "isFallback": True}]
    scene_still_list = final_review_service.build_scene_stills(clips=clips, timing=timing, cut_dir=root / "cuts",
                                                               slug_list=["s01-a", "s02-b", "s03-c"])
    second_dict = {scene["slug"]: [still["second"] for still in scene["stills"]] for scene in scene_still_list}
    harness.check("the 12.4 s scene is seen once at 6.2 s, the 59 s scene once at 29.5 s, a text card not at all",
                  second_dict == {"s01-a": [6.2], "s02-b": [29.5]}, str(second_dict))
    harness.check("every still is cut", all(Path(still["path"]).is_file() for scene in scene_still_list
                                            for still in scene["stills"]))
    cuts = final_review_service.build_cuts(clips=clips, timing=timing, cut_dir=root / "cuts")
    request = SimpleNamespace(inputs={"cuts": cuts, "ending": None, "scene_stills": scene_still_list,
                                      "presenter": "young-woman", "output_kind": "video"})
    parts = final_review_messages.build_final_review_messages(request)[1].content
    text = " ".join(part["text"] for part in parts if part["type"] == "text")
    image_count = sum(part["type"] == "image_url" for part in parts)
    harness.check("the critic is told the presenter was asked for, sees one picture for the one cut and the two middles",
                  "asks for the talking presenter `young-woman`" in text and "s01-a at 6.2 s:" in text
                  and image_count == len(cuts) + 2 and len(cuts) == 1, f"{image_count} {text}")
    request.inputs["presenter"] = ""
    plain = final_review_messages.build_final_review_messages(request)[1].content[0]["text"]
    harness.check("a run with none is told so", plain.startswith(final_review_messages.NO_PRESENTER_NOTE), plain)


def test_two_clips_are_joined_under_their_narration_frame_exact():
    root = Path(tempfile.mkdtemp())
    scenes = []
    for index, seconds in enumerate((1.0, 1.5), start=1):
        slug = f"s0{index}-a"
        _make_clip(root / f"{slug}.mp4", seconds)
        audio_dir = root / "03_audio" / slug
        audio_dir.mkdir(parents=True)
        soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * (seconds - 0.01)), dtype=np.float32), 24000)
        scenes.append({"slug": slug, "duration": seconds, "sampleRate": 24000, "audio": f"03_audio/{slug}/scene.wav",
                       "animations": [{"index": 1, "start": 0.0, "end": seconds - 0.2, "text": f"Scene {index}."}]})
    clips = [{"slug": scene["slug"], "path": str(root / f"{scene['slug']}.mp4")} for scene in scenes]
    result = video_assembly_service.assemble_video(clips, {"language": "en", "scenes": scenes}, root, root / "out.mp4",
                                                   AssemblySettings(is_burning_captions=False))
    facts = media_probe_service.probe_media(root / "out.mp4")
    harness.check("4 s long: the scenes' 2.5 s and the last picture held for 1.5 s", abs(facts["duration"] - 4.0) < 0.05, str(facts))
    harness.check("one AAC track as long as the picture",
                  len(facts["audioStreams"]) == 1 and abs(facts["audioStreams"][0]["duration"] - 4.0) < 0.1, str(facts))
    harness.check("the second scene starts where the first ends", result["scenes"][1]["start"] == 1.0, str(result))
    harness.check("subtitles written", (root / "out.srt").read_text(encoding="utf-8").count("-->") == 2)
    harness.check("decodes cleanly", media_probe_service.decode_whole(root / "out.mp4") == "")
    frames = media_probe_service.extract_frames(root / "out.mp4", [0.5, 2.0], root / "frames", width=160)
    harness.check("stills cut", all(frame.is_file() for frame in frames), str(frames))


def _read_packet_hashes(path: Path) -> list[str]:
    """The MD5 of each picture packet of the file, as stored, in order."""

    listed = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v", "-c", "copy", "-f", "framemd5", "-"],
                            check=True, capture_output=True, text=True).stdout

    return [line.split(",")[-1].strip() for line in listed.splitlines() if line and not line.startswith("#")]


def test_a_wide_video_with_nothing_drawn_over_it_encodes_only_its_last_scene_defect():
    # Defect: a 13-minute wide video spent 197 of its 454 s of joining on encoding its whole picture again, only to hold
    # and fade its last frame, so a fix to one scene still waited for the whole video. Fix: with nothing drawn over the
    # picture, only the last scene is encoded with the held, fading end, and every other scene is joined as it is.
    root = Path(tempfile.mkdtemp())
    scenes = []
    for index, seconds in enumerate((1.0, 1.5), start=1):
        slug = f"s0{index}-a"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s=320x180:r=30:d={seconds}",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(root / f"{slug}.mp4")], check=True)
        audio_dir = root / "03_audio" / slug
        audio_dir.mkdir(parents=True)
        soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * seconds), dtype=np.float32), 24000)
        scenes.append({"slug": slug, "duration": seconds, "sampleRate": 24000, "audio": f"03_audio/{slug}/scene.wav",
                       "animations": [{"index": 1, "start": 0.0, "end": seconds - 0.2, "text": f"Scene {index}."}]})
    clips = [{"slug": scene["slug"], "path": str(root / f"{scene['slug']}.mp4")} for scene in scenes]

    video_assembly_service.assemble_video(clips, {"language": "en", "scenes": scenes}, root, root / "out.mp4",
                                          AssemblySettings(is_burning_captions=False))

    # the join writes the picture's settings into each scene's first keyframe, so the packets are compared from the second on
    first_scene = _read_packet_hashes(path=root / "s01-a.mp4")[1:]
    joined = _read_packet_hashes(path=root / "out.mp4")[1:len(first_scene) + 1]
    harness.check("the first scene's picture is in the video as it was made, not encoded again",
                  joined == first_scene, f"{len(first_scene)} packets, first differ at "
                  f"{next((number for number, (one, other) in enumerate(zip(joined, first_scene)) if one != other), None)}")
    facts = media_probe_service.probe_media(root / "out.mp4")
    harness.check("the video still lasts the scenes and the held end, and decodes cleanly",
                  abs(facts["duration"] - 4.0) < 0.05 and media_probe_service.decode_whole(root / "out.mp4") == "", str(facts))
    last_frame = media_probe_service.extract_frames(root / "out.mp4", [3.95], root / "end", width=160)[0]
    with Image.open(last_frame) as picture:
        harness.check("the held end fades to black", max(picture.convert("L").getdata()) < 40, str(max(picture.convert("L").getdata())))


def test_the_held_end_holds_the_last_scene_s_lit_picture_not_its_black_tail_defect():
    # Defect: a place Short ended on 1.2 s of black, then 1.5 s of black fading to black: every scene page fades to black
    # over its last half second, and the assembly held that black last frame. Fix: the assembly holds the last frame
    # before the scene's own fade, in a wide video joined as made and in a tall video drawn on its canvas alike.
    page_kit = (Path(__file__).resolve().parents[2] / "renderer_web" / "kit" / "page_kit.js").read_text(encoding="utf-8")
    harness.check("the assembly's scene fade is the page's",
                  f"const TAIL_FADE_SECONDS = {video_assembly_service.SCENE_TAIL_FADE_S};" in page_kit)
    saved = config.settings.video
    config.settings.video = saved.model_copy(update={"width": 640, "height": 360, "shorts_width": 360,
                                                     "shorts_height": 640, "shorts_safe_top_px": 80,
                                                     "shorts_safe_bottom_px": 140, "shorts_caption_px": 22,
                                                     "shorts_scene_width": 360, "shorts_scene_height": 346,
                                                     "shorts_route_band_px": 73, "shorts_caption_chars": 16})
    try:
        for format_name in (video_format.LANDSCAPE, video_format.SHORTS):
            root = Path(tempfile.mkdtemp())
            scenes = []
            for index, seconds in enumerate((1.0, 3.0), start=1):
                slug = f"s0{index}-a"
                # a white page that fades to black over its last half second, as every scene page does
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=white:s=320x180:r=30:d={seconds}",
                                "-vf", f"fade=t=out:st={seconds - 0.5}:d=0.5", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                                str(root / f"{slug}.mp4")], check=True)
                audio_dir = root / "03_audio" / slug
                audio_dir.mkdir(parents=True)
                soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * seconds), dtype=np.float32), 24000)
                scenes.append({"slug": slug, "duration": seconds, "sampleRate": 24000,
                               "audio": f"03_audio/{slug}/scene.wav",
                               "animations": [{"index": 1, "start": 0.0, "end": seconds - 0.6, "text": f"Scene {index}."}]})
            clips = [{"slug": scene["slug"], "path": str(root / f"{scene['slug']}.mp4")} for scene in scenes]
            video_assembly_service.assemble_video(clips, {"language": "en", "scenes": scenes}, root, root / "out.mp4",
                                                  AssemblySettings(is_burning_captions=False, video_format_name=format_name))
            facts = media_probe_service.probe_media(root / "out.mp4")
            # the scenes end at 4.0 s, the held end lasts to 5.5 s and fades to black from 3.5 s
            held, end = media_probe_service.extract_frames(root / "out.mp4", [4.2, 5.45], root / "end", width=160)
            with Image.open(held) as picture:
                held_light = max(picture.convert("L").getdata())
            with Image.open(end) as picture:
                end_light = max(picture.convert("L").getdata())
            harness.check(f"{format_name}: 5.5 s long", abs(facts["duration"] - 5.5) < 0.05, str(facts))
            harness.check(f"{format_name}: the held end shows the lit picture fading", held_light > 100, str(held_light))
            harness.check(f"{format_name}: the video still ends black", end_light < 40, str(end_light))
    finally:
        config.settings.video = saved


def test_a_scene_after_one_that_ends_on_black_fades_in_from_black_not_from_a_light_page_defect():
    # Defect: a photo scene of a light-look Short faded to black, as full-screen pictures do, and the next scene began on
    # the look's pale page: the picture jumped from black to pale in one frame (a hard cut, constitution rule 36). Fix: the
    # assembly fades such a scene in from black over the scene fade's half second.
    root = Path(tempfile.mkdtemp())
    scenes = []
    for index, (seconds, fade) in enumerate(((1.0, ",fade=t=out:st=0.5:d=0.5"), (2.0, "")), start=1):
        slug = f"s0{index}-a"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=white:s=320x180:r=30:d={seconds}",
                        "-vf", f"format=yuv420p{fade}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        str(root / f"{slug}.mp4")], check=True)
        audio_dir = root / "03_audio" / slug
        audio_dir.mkdir(parents=True)
        soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * seconds), dtype=np.float32), 24000)
        scenes.append({"slug": slug, "duration": seconds, "sampleRate": 24000, "audio": f"03_audio/{slug}/scene.wav",
                       "animations": [{"index": 1, "start": 0.0, "end": seconds - 0.6, "text": f"Scene {index}."}]})
    clips = [{"slug": scene["slug"], "path": str(root / f"{scene['slug']}.mp4")} for scene in scenes]

    video_assembly_service.assemble_video(clips, {"language": "en", "scenes": scenes}, root, root / "out.mp4",
                                          AssemblySettings(is_burning_captions=False))

    # the first scene ends at 1.0 s on black; the second is white from its first frame
    after_cut, later = media_probe_service.extract_frames(root / "out.mp4", [1.04, 1.8], root / "cut", width=160)
    with Image.open(after_cut) as picture:
        after_cut_light = max(picture.convert("L").getdata())
    with Image.open(later) as picture:
        later_light = min(picture.convert("L").getdata())
    harness.check("just after the cut the second scene is still dark", after_cut_light < 60, str(after_cut_light))
    harness.check("half a second later the second scene is fully light", later_light > 200, str(later_light))
    harness.check("the video decodes cleanly", media_probe_service.decode_whole(root / "out.mp4") == "")


def test_a_scene_whose_picture_writes_its_words_gets_no_burned_subtitles_while_the_others_keep_theirs_defect():
    # Defect: a quotation Short showed its opening quote only as small subtitles, and the owner: "Ah you showing it as
    # subtitles. That is too stupid". Fix: the quote card writes the words large, and the assembly burns no subtitles over
    # a scene whose picture writes its own words, so they never stand twice; the subtitle file still holds them.
    root = Path(tempfile.mkdtemp())
    scenes = []
    for index, text in enumerate(("It's too late for me.", "He said it in nineteen ninety-one."), start=1):
        slug = f"s0{index}-a"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=1.5",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(root / f"{slug}.mp4")], check=True)
        audio_dir = root / "03_audio" / slug
        audio_dir.mkdir(parents=True)
        soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * 1.5), dtype=np.float32), 24000)
        scenes.append({"slug": slug, "duration": 1.5, "sampleRate": 24000, "audio": f"03_audio/{slug}/scene.wav",
                       "animations": [{"index": 1, "start": 0.0, "end": 1.2, "text": text}]})
    clips = [{"slug": scene["slug"], "path": str(root / f"{scene['slug']}.mp4")} for scene in scenes]
    burned_text_list = []
    real_overlay = subtitle_image_service.build_subtitle_overlay

    def recording_overlay(cues, *args, **kwargs):
        burned_text_list.extend(cue["text"] for cue in cues)
        return real_overlay(cues, *args, **kwargs)

    subtitle_image_service.build_subtitle_overlay = recording_overlay
    try:
        video_assembly_service.assemble_video(clips, {"language": "en", "scenes": scenes}, root, root / "out.mp4",
                                              AssemblySettings(is_burning_captions=True, word_writing_slugs=["s01-a"]))
    finally:
        subtitle_image_service.build_subtitle_overlay = real_overlay
    harness.check("no subtitle is burned over the scene that writes its own words", "It's too late for me." not in burned_text_list,
                  str(burned_text_list))
    harness.check("the other scene keeps its burned subtitle", "He said it in nineteen ninety-one." in burned_text_list,
                  str(burned_text_list))
    srt_text = "".join(path.read_text(encoding="utf-8") for path in root.rglob("*.srt"))
    harness.check("the subtitle file still holds the written scene's words", "It's too late for me." in srt_text, srt_text[:300])


def test_an_mp4s_frames_are_read_from_its_container_and_only_a_file_that_stores_none_is_decoded_defect():
    # Defect: joining a 13-minute video spent 95 of its 139 s measuring its 12 scene clips, since each was decoded whole
    # only to count its frames, a number an MP4 already stores. Fix: the stored count is read; a file that stores none (a
    # WebM) is still decoded and counted.
    root = Path(tempfile.mkdtemp())
    for name, codec in (("clip.mp4", "libx264"), ("clip.webm", "libvpx-vp9")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=160x90:r=30:d=1.5", "-c:v", codec,
                        str(root / name)], check=True)
    command_list = []
    real_run = subprocess.run

    def recording_run(command, *args, **kwargs):
        command_list.append(command)
        return real_run(command, *args, **kwargs)

    media_probe_service.subprocess.run = recording_run
    try:
        mp4_facts = media_probe_service.probe_media(root / "clip.mp4")
        mp4_commands, command_list[:] = list(command_list), []
        webm_facts = media_probe_service.probe_media(root / "clip.webm")
    finally:
        media_probe_service.subprocess.run = real_run
    harness.check("the MP4's 45 frames are read", mp4_facts["video"]["frames"] == 45, str(mp4_facts["video"]))
    harness.check("the MP4 is never decoded to count them", not any("-count_frames" in command for command in mp4_commands),
                  str(mp4_commands))
    harness.check("the WebM, which stores no count, is decoded and counted: 45 frames",
                  webm_facts["video"]["frames"] == 45 and any("-count_frames" in command for command in command_list),
                  f"{webm_facts['video']} {command_list}")


def test_burned_subtitles_show_on_the_picture_only_while_their_cue_lasts():
    root = Path(tempfile.mkdtemp())
    _make_clip(root / "clip.mp4", 2.0, size="640x360")
    cues = [{"start": 0.5, "end": 1.2, "text": "Orders wait in a line."}]
    saved = config.settings.video
    config.settings.video = saved.model_copy(update={"width": 640, "height": 360})
    try:
        overlay = subtitle_image_service.build_subtitle_overlay(cues, 2.0, root)
    finally:
        config.settings.video = saved
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(root / "clip.mp4"), "-i", str(overlay), "-filter_complex",
                    "[0:v][1:v]overlay=0:0:format=auto", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(root / "burned.mp4")],
                   check=True)
    during, after = media_probe_service.extract_frames(root / "burned.mp4", [0.8, 1.6], root / "frames", width=640)
    harness.check("bright text pixels while the cue lasts", _count_bright_pixels(during) > 50, str(_count_bright_pixels(during)))
    harness.check("none after it ends", _count_bright_pixels(after) == 0, str(_count_bright_pixels(after)))


def _count_bright_pixels(path: Path) -> int:
    picture = np.asarray(Image.open(path).convert("L"))

    return int((picture > 200).sum())


def test_hiding_a_log_row_also_hides_the_cells_appended_to_it_defect():
    # Defect: after `hide` of a row, the cell appended to it earlier ("rec B") stayed on screen alone.
    # Fix: the log scene hides a row's appended cells together with the row.
    spec = {"template": "log", "header": "Two lines",
            "log": {"rows": [{"id": "p1", "label": "Line 1", "cells": ["0"]}, {"id": "p2", "label": "Line 2", "cells": ["1"]}],
                    "actors": [], "pointers": []},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["p1", "p2"]}]},
                      {"animation": 2, "events": [{"action": "append", "row": "p2", "label": "rec B"}]},
                      {"animation": 3, "events": [{"action": "hide", "targets": ["p2"]}]}]}
    animations = [{"index": index, "start": 1.2 * (index - 1), "end": 1.2 * index - 0.2} for index in (1, 2, 3)]
    scene = {"slug": "s01-rows", "duration": 3.8, "animations": animations}
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (480, 270), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    timeline_path = scene_dir / "timeline.json"
    timeline_path.write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=timeline_path, scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    last_texts = [text["id"] for text in layout["snapshots"][-1]["texts"]]
    harness.check("nothing of row p2 is left after its hide", not any(":p2" in text for text in last_texts), str(last_texts))


def test_a_token_sent_along_an_arrow_not_drawn_yet_draws_the_arrow_first_defect():
    # Defect: a diagram `send` along an arrow no `connect` had drawn moved the token over empty space; the reviewer
    # refused it ("no arrow joins the two boxes"). Fix: the send draws the arrow first, as a message chart's send does.
    spec = {"template": "diagram", "header": "A hop", "diagram_source": "flowchart LR\n  A[Writer] -->|order| B[Reader]",
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["A", "B"]}]},
                      {"animation": 2, "events": [{"action": "send", "from": "A", "to": "B", "label": "x"}]}]}
    animations = [{"index": index, "start": 1.4 * (index - 1), "end": 1.4 * index - 0.2} for index in (1, 2)]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-hop", "duration": 3.0, "animations": animations},
                                                                 (480, 270), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    first, second = ([text["id"] for text in snapshot["texts"]] for snapshot in layout["snapshots"])
    harness.check("the arrow's label is not shown before the send", "edge:A->B" not in first, str(first))
    harness.check("after the send the arrow is drawn, its label with it", "edge:A->B" in second, str(second))


def test_a_kinetic_text_phrase_measures_as_tall_as_its_words_not_its_box_defect():
    # Defect: every kinetic_text phrase was measured 19.2 px tall (its box's default 16 px font) while its words were
    # 64 to 128 px, so the scene was always refused as text too small. Fix: a text measures by the smallest words in it.
    spec = {"template": "kinetic_text", "header": "Big words",
            "web_data": {"phrases": [{"id": "p1", "text": "Every record is **copied** to *three* brokers"}]},
            "animations": [{"animation": 1, "events": [{"action": "say", "targets": ["p1"]}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 1.8}]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-big", "duration": 2.0, "animations": animations},
                                                                 (1920, 1080), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    heights = {text["id"]: text["lineHeightPx"] for snapshot in layout["snapshots"] for text in snapshot["texts"]}
    harness.check("the phrase measures at least its smallest words (64 px)", heights.get("phrase:p1", 0) >= 64 * 1.2,
                  str(heights))


PERSON_PICTURE = config.PLAYBOOK_ROOT / "assets" / "objects-3d" / "man-office-worker-light-skin.png"  # 256 x 256
NAMED_PERSON = {"template": "motion", "header": "Why Agree First?",
                "web_data": {"look": "clean", "moves": [],
                             "objects": [{"id": "cleo", "src": str(PERSON_PICTURE), "width": 260, "height": 520,
                                          "x": 480, "y": 700, "label": "Client"}]},
                "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["cleo"]}]}]}
HEADED_BULLETS = {"template": "bullets", "header": "The Handshake in Three Steps",
                  "bullets": [{"id": "syn", "text": "SYN: the client sends its sequence number"}],
                  "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["syn"]}]}]}


def _render_full_size(spec: dict,
                      slug: str,
                      canvas: tuple[int, int] = (1920, 1080)) -> Path:
    """Render a one-animation scene at `canvas` and give me its folder; its closing fade starts at 2.0 s, after the animation."""

    animations = [{"index": 1, "start": 0.0, "end": 1.3}]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": slug, "duration": 2.5, "animations": animations},
                                                                 canvas, 15)
    harness.check(f"{slug} compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check(f"{slug} renders", rendered["ok"], rendered["error"])

    return scene_dir


def test_a_subtitle_wider_than_its_short_title_stays_inside_the_frame_defect():
    # Defect: "Find one number in a sorted array, in a few looks" under the short title "Binary search" started at the
    # title's left edge and ran to x 2,020 in a 1,920 px frame. Fix: the title, its rule and its subtitle are centred
    # as one block, so a wide subtitle moves the block left.
    spec = {"template": "title", "header": "Intro",
            "title_card": {"title": "Binary search", "subtitle": "Find one number in a sorted array, in a few looks"},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["title", "rule", "subtitle"]}]}]}
    scene_dir = _render_full_size(spec=spec, slug="s01-wide-subtitle")
    subtitle = _find_last_text_box(scene_dir=scene_dir, text_id="subtitle")
    title = _find_last_text_box(scene_dir=scene_dir, text_id="title")
    harness.check("the subtitle lies inside the frame, centred, and starts where the title starts",
                  subtitle[0] > 40 and subtitle[2] < 1880 and abs((subtitle[0] + subtitle[2]) / 2 - 960) < 40
                  and abs(subtitle[0] - title[0]) < 2, f"subtitle {subtitle}, title {title}")
    report = scene_validator.validate_layout_file(scene_dir, 24)
    harness.check("the layout check finds nothing", report.ok, report.render_summary())


def test_a_tall_title_card_wraps_its_title_and_subtitle_inside_the_frame_defect():
    # Defect: in a tall video the title card wrapped its words at the wide frame's width, so "The Critical Path to
    # Launch" and its subtitle started 93 px left of the 1,080 px frame and the scene was refused. Fix: the title and
    # the subtitle wrap at the frame's own content width.
    spec = {"template": "title", "header": "Intro",
            "title_card": {"title": "The Busy Kitchen at Noon", "subtitle": "How four cooks share one small stove top"},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["title", "rule", "subtitle"]}]}]}
    scene_dir = _render_full_size(spec=spec, slug="s01-tall-title", canvas=(1080, 1040))
    subtitle = _find_last_text_box(scene_dir=scene_dir, text_id="subtitle")
    title = _find_last_text_box(scene_dir=scene_dir, text_id="title")
    harness.check("the title and the subtitle lie inside the tall frame",
                  title[0] > 20 and title[2] < 1060 and subtitle[0] > 20 and subtitle[2] < 1060,
                  f"subtitle {subtitle}, title {title}")
    report = scene_validator.validate_layout_file(scene_dir, 24)
    harness.check("the layout check finds nothing", report.ok, report.render_summary())


def test_a_tall_picture_scene_stands_its_photo_over_full_size_points_defect():
    # Defect: a tall run could not use `picture` at all: it laid the photo out on the left and its points on the right
    # of a wide frame, so in the 1,080 px tall frame they ran off its right edge. Fix: in a tall frame the photo spans
    # the width at the top and the points stand under it at full size; no credit is drawn (it goes to the description).
    photo_path = config.PLAYBOOK_ROOT / "assets" / "sceneries" / "stormy-sky.jpg"
    original_find_picture = image_search_service.find_picture
    original_build_credit = image_search_service.build_credit
    image_search_service.find_picture = lambda query, **kwargs: SimpleNamespace(path=str(photo_path))
    image_search_service.build_credit = lambda picture: "Photo: Example Author, CC BY-SA 4.0"
    try:
        spec = {"template": "picture", "header": "Storms",
                "picture": {"query": "stormy sky", "points": [
                    {"id": "p1", "text": "Warm wet air rises fast"},
                    {"id": "p2", "text": "It cools and forms tall clouds"},
                    {"id": "p3", "text": "Ice inside them makes lightning"}]},
                "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["photo", "p1", "p2", "p3"]}]}]}
        scene_dir = _render_full_size(spec=spec, slug="s01-tall-picture", canvas=(1080, 1040))
    finally:
        image_search_service.find_picture = original_find_picture
        image_search_service.build_credit = original_build_credit
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    credit_id_list = [text["id"] for snapshot in layout["snapshots"] for text in snapshot["texts"]
                      if text["id"].startswith("credit")]
    harness.check("no credit is drawn under the photo", credit_id_list == [], str(credit_id_list))
    point_box_list = [_find_last_text_box(scene_dir=scene_dir, text_id=f"item:{point_id}")
                      for point_id in ("p1", "p2", "p3")]
    harness.check("every point stands under the photo (below the frame's top third), inside the tall frame",
                  all(box[1] > 1040 / 3 and box[0] > 20 and box[2] < 1060 and box[3] < 1040
                      for box in point_box_list), f"points {point_box_list}")
    harness.check("each short point keeps one line at full size (a line is about 40 px tall)",
                  all(30 < box[3] - box[1] < 60 for box in point_box_list), f"points {point_box_list}")
    report = scene_validator.validate_layout_file(scene_dir, 24)
    harness.check("the layout check finds nothing", report.ok, report.render_summary())


def test_an_agenda_of_two_stops_is_two_numbered_cards_that_fill_the_tall_screen():
    # The owner, shown a route of two stops ("rising prices", "protecting value"): two parts need no roadmap. Fix: two
    # stops are drawn as two big numbered cards, one above the other, across the content area's whole width.
    spec = {"template": "agenda", "header": "Two parts",
            "web_data": {"look": "metro", "stops": [{"label": "Rising prices"}, {"label": "Protecting value"}]},
            "animations": [{"animation": 1, "events": [{"action": "show"}, {"action": "light", "targets": [1], "at": 0.6}]}]}
    scene_dir = _render_full_size(spec=spec, slug="s02-two-parts",
                                  canvas=video_format_service.read_scene_canvas("shorts", "video"))
    first = _find_last_text_box(scene_dir=scene_dir, text_id="stop:1")
    second = _find_last_text_box(scene_dir=scene_dir, text_id="stop:2")
    harness.check("the second part stands under the first, both near the screen's middle",
                  second[1] > first[3] + 300 and abs((first[0] + first[2]) / 2 - 540) < 40, f"{first} {second}")
    report = scene_validator.validate_layout_file(scene_dir, 24)
    harness.check("the layout check finds nothing", report.ok, report.render_summary())
    # read once both cards are in: the second pops in 0.7 s after the first
    still, = media_probe_service.extract_frames(scene_dir / "video.mp4", [1.6], scene_dir / "stills", width=1080)
    tall = tall_check_service.check_file(Path(still))
    harness.check("the picture fills the tall screen", tall.is_tall, tall.render_report())


def test_a_tall_myth_card_spans_the_screen_with_its_stamp_clear_of_the_claim_defect():
    # Defect: in a tall frame the text card kept the wide frame's 260 px margins, so it was 560 px wide on a 1,080 px
    # screen, its claim broke into four short lines, and the MYTH stamp sat on the claim's first line. Fix: the card is
    # up to 1,400 px wide with margins down to 40 px, so a tall card is 1,000 px wide.
    spec = {"template": "text_card", "header": "Myth",
            "web_data": {"kind": "myth_fact", "claim": "Incognito mode hides you from your internet provider.",
                         "fact": "It only keeps history off your own device."},
            "animations": [{"animation": 1, "events": [{"action": "show"}, {"action": "stamp", "at": 0.5}]}]}
    scene_dir = _render_full_size(spec=spec, slug="s01-tall-myth",
                                  canvas=video_format_service.read_scene_canvas("shorts", "video"))
    claim = _find_last_text_box(scene_dir=scene_dir, text_id="claim")
    # the scene fills the 1080 x 1920 screen, its card the content area's 882 px width: the claim keeps two lines
    harness.check("the claim spans most of the card in at most two lines",
                  claim[2] - claim[0] > 600 and claim[3] - claim[1] < 3 * 52 * 1.3, f"claim {claim}")
    report = scene_validator.validate_layout_file(scene_dir, 24)
    harness.check("the layout check finds nothing", report.ok, report.render_summary())


def test_a_tiny_bar_beside_a_huge_one_is_a_visible_bar_under_its_value_defect():
    # Defect: bars of 20 and 1 beside a million were drawn 5 px tall, flat lines on the baseline with their values
    # sitting on them. Fix: a bar is never lower than a visible minimum, and its value stands above it.
    spec = {"template": "bars", "header": "Looks needed",
            "bar_chart": {"bars": [{"id": "linear", "label": "Linear", "amount": 1000000},
                                   {"id": "binary", "label": "Binary", "amount": 20},
                                   {"id": "hash", "label": "Hash", "amount": 1}]},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["linear", "binary", "hash"]}]}]}
    scene_dir = _render_full_size(spec=spec, slug="s01-tiny-bars")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.6", "-i", str(scene_dir / "video.mp4"), "-frames:v", "1",
                    str(scene_dir / "frame.png")], check=True)
    grey = np.asarray(Image.open(scene_dir / "frame.png").convert("L")).astype(float)
    baseline_px = round((theme.FRAME_HEIGHT / 2 - bars_template.BASELINE_Y) / theme.FRAME_HEIGHT * 1080)
    # visible: at least as tall as the smallest text line the layout check lets through
    min_bar_px = config.settings.render.min_text_px
    for bar_id in ("binary", "hash"):
        value_box = _find_last_text_box(scene_dir=scene_dir, text_id=f"value:{bar_id}")
        column = grey[:baseline_px - 3, round((value_box[0] + value_box[2]) / 2)]
        background = float(np.median(grey[200:260, 30]))
        bar_rows = int((np.abs(column[round(value_box[3]):] - background) > 25).sum())
        harness.check(f"`{bar_id}` stands at least {min_bar_px:.0f} px tall under its value",
                      bar_rows >= min_bar_px - 4 and baseline_px - value_box[3] >= min_bar_px,
                      f"{bar_rows} bar rows, value ends {baseline_px - value_box[3]:.0f} px over the baseline")


def test_a_log_row_holds_twenty_numbers_readably_defect():
    # Defect: a `log` row held at most 12 cells inside a fixed band, so a 16-number example went to model-written
    # code. Fix: a row holds up to 20 cells, and reaches into the room of a side that has no writer or reader.
    numbers = [str(number) for number in (2, 5, 8, 12, 16, 21, 25, 30, 37, 41, 45, 50, 56, 63, 70, 78, 85, 91, 95, 99)]
    for actors in ([], [{"id": "w", "label": "Writer", "side": "left"}]):
        spec = {"template": "log", "header": "Twenty numbers",
                "log": {"rows": [{"id": "r", "label": "Sorted", "cells": numbers}], "actors": actors,
                        "pointers": [{"id": "lo", "label": "low", "row": "r", "index": 0},
                                     {"id": "hi", "label": "high", "row": "r", "index": 19}]},
                "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["r", "lo", "hi", *[a["id"] for a in actors]]}]}]}
        scene_dir = _render_full_size(spec=spec, slug=f"s01-log-{len(actors)}-actors")
        report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
        harness.check(f"20 cells with {len(actors)} actor(s): every number readable and inside the frame",
                      report.ok, report.render_summary())


def _find_last_text_box(scene_dir: Path,
                        text_id: str) -> list[float]:
    """Give me a text's box, [left, top, right, bottom] in pixels, at the scene's last animation end."""

    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    boxes = {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"]}
    harness.check(f"the layout report holds {text_id}", text_id in boxes, str(sorted(boxes)))

    return boxes.get(text_id, [0.0, 0.0, 0.0, 0.0])


def _measure_ink_colour(frame_path: Path,
                        box: list[float]) -> np.ndarray:
    """Give me the colour of the letters inside a box of a frame: the mean of its brightest 3% of pixels."""

    left, top, right, bottom = (int(round(value)) for value in box)
    pixels = np.asarray(Image.open(frame_path).convert("RGB"))[top:bottom, left:right].reshape(-1, 3).astype(float)
    brightness = pixels.sum(axis=1)
    letter_pixels = pixels[brightness >= np.percentile(brightness, 97)]

    return letter_pixels.mean(axis=0)


def test_a_persons_name_sits_under_their_feet_not_under_their_picture_box_defect():
    # Defect: a person drawn in a box taller than the picture's shape (260 x 520 for a 256 x 256 picture) had the empty
    # band of the box under its feet, and its name hung 85 px below the feet. Fix: the name sits under the picture.
    scene_dir = _render_full_size(spec=NAMED_PERSON, slug="s01-name")
    label_top = _find_last_text_box(scene_dir=scene_dir, text_id="label:cleo")[1]
    with Image.open(PERSON_PICTURE) as picture:
        natural_width, natural_height = picture.size
        drawn_bottom = picture.getchannel("A").getbbox()[3]
    fit = min(260 / natural_width, 520 / natural_height)
    shown_top = 700 - natural_height * fit / 2
    feet_y = shown_top + drawn_bottom * fit
    gap = label_top - feet_y
    harness.check("the name starts within 24 px under the feet", 0 <= gap <= 24, f"feet at {feet_y:.0f}, name at {label_top}")


def test_a_manim_heading_has_the_web_headings_colour_defect():
    # Defect: a Manim scene (bullets, message chart) drew its heading in the look's dim grey, a web scene in its body
    # white, so the heading changed colour from scene to scene. Fix: both take one heading colour from theme.py.
    web_dir = _render_full_size(spec=NAMED_PERSON, slug="s01-web-heading")
    manim_dir = _render_full_size(spec=HEADED_BULLETS, slug="s02-manim-heading")
    web_frame = sorted((web_dir / "keyframes").glob("*.png"))[-1]
    manim_frame = media_probe_service.extract_frames(manim_dir / "video.mp4", [1.2], manim_dir / "frames", width=1920)[0]
    web_colour = _measure_ink_colour(frame_path=web_frame, box=_find_last_text_box(scene_dir=web_dir, text_id="header"))
    manim_colour = _measure_ink_colour(frame_path=manim_frame,
                                       box=_find_last_text_box(scene_dir=manim_dir, text_id="header"))
    largest_difference = float(np.abs(web_colour - manim_colour).max())
    harness.check("the two headings' letters differ by at most 12 in any colour channel", largest_difference <= 12,
                  f"web {web_colour.round()}, Manim {manim_colour.round()}")


def test_a_wrapped_texts_last_line_is_never_one_short_word_alone_defect():
    # Defect: a bullet broke as "SYN: the client sends its sequence number" over "(100)", the bracket alone on its
    # line. Fix: the lines are balanced, so the last line carries a share of the words like the others.
    bullet_lines = text_factory.wrap_lines("SYN: the client sends its sequence number (100)", 11.4, 34)
    harness.check("still two lines", len(bullet_lines) == 2, str(bullet_lines))
    harness.check("the last line holds more than one word", len(bullet_lines[-1].split()) > 1, str(bullet_lines))
    harness.check("the lines differ by at most 12 characters",
                  max(len(line) for line in bullet_lines) - min(len(line) for line in bullet_lines) <= 12,
                  str(bullet_lines))
    short_text = text_factory.wrap_lines("the connection is open", 11.4, 34)
    harness.check("a text that fits stays on one line", short_text == ["the connection is open"], str(short_text))
    for text in ("ACK: the client acknowledges 301, and the connection is open",
                 "A long card body that runs over several lines, so that the paragraph needs three or four of them "
                 "to say everything it has to say about the handshake and why the two sides agree first"):
        lines = text_factory.wrap_lines(text, 11.4, 34)
        plain_lines = textwrap.wrap(text, width=46)                 # 46 characters fit 11.4 units at size 34
        harness.check(f"{text[:20]}...: no line holds one word alone", all(len(line.split()) > 1 for line in lines),
                      str(lines))
        harness.check(f"{text[:20]}...: as many lines as a plain wrap", len(lines) == len(plain_lines), str(lines))


def test_a_word_longer_than_a_tall_frames_line_is_never_cut_in_two_defect():
    # Defect: a tall frame's headline holds 8 characters a line, and "Thursday: zero" was shown as "Thursda" over
    # "y: zero". Fix: lines break only between words; a word longer than a line keeps a line of its own.
    lines = text_factory.wrap_lines("Thursday: zero", 3.0, 72)
    harness.check("every line holds whole words of the text", lines == ["Thursday:", "zero"], str(lines))


def test_a_web_template_writes_numbers_the_way_the_videos_language_does_defect():
    # Defect: a Turkish video's heat map wrote "12.5" and its bar race "399,045", the English way; Turkish writes "12,5"
    # and "399.045". Fix: the timeline carries the run's language and the page kit formats numbers in it.
    spec = {"template": "heat_map", "header": "Sıcaklık",
            "web_data": {"rows": ["Antakya"], "columns": ["Oca", "Tem"], "values": [[8.5, 1250.5]], "unit": ""},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 1.8}]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-heat", "duration": 2.0, "animations": animations},
                                                                 (1920, 1080), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    timeline["language"] = "tr"
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    cells = {text["id"]: text["text"] for snapshot in layout["snapshots"] for text in snapshot["texts"]
             if text["id"].startswith("cell:")}
    harness.check("Turkish decimals and thousands", set(cells.values()) == {"8,5", "1.250,5"}, str(cells))


def test_a_changed_web_template_is_rendered_again_not_served_from_the_cache_defect():
    # Defect: the render cache's key covered only the Manim renderer's files, so a fixed web template kept serving its
    # old render, and a scene was refused for a fault already fixed in the code. Fix: the web side's files are in it.
    old_dir = scene_build_service.WEB_RENDERER_DIR
    web_dir = Path(tempfile.mkdtemp())
    (web_dir / "templates").mkdir()
    template = web_dir / "templates" / "kinetic_text.html"
    template.write_text("<p>phrase measured by its box</p>", encoding="utf-8")
    scene_build_service.WEB_RENDERER_DIR = web_dir
    try:
        before = scene_build_service._compute_renderer_hash()
        template.write_text("<p>phrase measured by its words</p>", encoding="utf-8")
        harness.check("a changed template gives a new cache key", scene_build_service._compute_renderer_hash() != before)
    finally:
        scene_build_service.WEB_RENDERER_DIR = old_dir


def test_a_scene_keeps_its_cached_clip_when_another_templates_page_or_a_contract_changes_defect():
    # Defect: a full video started again from the studio drew every scene again (more than 10 minutes each) although the
    # scene itself was unchanged: the render cache's key covered every template page and every contract file, so an
    # edit of another template's page or of the words the director reads under a contract changed every scene's key.
    # Fix: a scene's key covers its own template's page, the page kit and the runner, and no other template, no contract.
    old_dir = scene_build_service.WEB_RENDERER_DIR
    web_dir = Path(tempfile.mkdtemp())
    (web_dir / "templates").mkdir()
    (web_dir / "kit").mkdir()
    chalkboard = web_dir / "templates" / "chalkboard.html"
    other = web_dir / "templates" / "linked_list.html"
    contract = web_dir / "templates" / "chalkboard.contract.json"
    kit = web_dir / "kit" / "page_kit.js"
    chalkboard.write_text("<p>chalk</p>", encoding="utf-8")
    other.write_text("<p>list</p>", encoding="utf-8")
    contract.write_text("{\"description\": \"words\"}", encoding="utf-8")
    kit.write_text("const kit = 1;", encoding="utf-8")
    scene_build_service.WEB_RENDERER_DIR = web_dir
    try:
        before = scene_build_service._compute_renderer_hash("chalkboard")
        other.write_text("<p>list again</p>", encoding="utf-8")
        contract.write_text("{\"description\": \"shorter words\"}", encoding="utf-8")
        harness.check("another template's page and a contract file leave the chalkboard's key as it was",
                      scene_build_service._compute_renderer_hash("chalkboard") == before)
        harness.check("without a template's name every page still counts",
                      scene_build_service._compute_renderer_hash() != scene_build_service._compute_renderer_hash("chalkboard"))
        kit.write_text("const kit = 2;", encoding="utf-8")
        harness.check("the page kit every template shares changes the key", scene_build_service._compute_renderer_hash("chalkboard") != before)
        after_kit = scene_build_service._compute_renderer_hash("chalkboard")
        chalkboard.write_text("<p>chalk again</p>", encoding="utf-8")
        harness.check("the chalkboard's own page changes the key", scene_build_service._compute_renderer_hash("chalkboard") != after_kit)
    finally:
        scene_build_service.WEB_RENDERER_DIR = old_dir


def test_a_caption_leaves_with_its_animation_unless_the_next_animation_brings_one_defect():
    # Defect: a caption stayed on screen through the later animations, under narration it no longer matched. Fix: an animation with
    # no caption of its own clears the one before.
    spec = {"template": "bullets", "header": "Captions", "bullets": [{"id": "a", "text": "One"}, {"id": "b", "text": "Two"}],
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["a"]}, {"action": "caption", "text": "first"}]},
                      {"animation": 2, "events": [{"action": "show", "targets": ["b"]}]},
                      {"animation": 3, "events": [{"action": "caption", "text": "third"}]},
                      {"animation": 4, "events": []}]}
    animations = [{"index": index, "start": 1.2 * (index - 1), "end": 1.2 * index - 0.2} for index in (1, 2, 3, 4)]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-captions", "duration": 5.0, "animations": animations},
                                                                 (480, 270), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    shown = [[text["text"] for text in snapshot["texts"] if text["id"] == "caption"] for snapshot in layout["snapshots"]]
    harness.check("each caption is on screen in its own animation only", shown == [["first"], [], ["third"], []], str(shown))


def _cut_caption_band(video: Path,
                      second: float) -> np.ndarray:
    """Give me the bottom ninth of the frame at `second`, where a scene's caption stands, as grey levels."""

    frame_path = video.with_name(f"frame-{second:.2f}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{second:.3f}", "-i", str(video), "-frames:v", "1",
                    str(frame_path)], check=True)
    grey = np.asarray(Image.open(frame_path).convert("L")).astype(float)

    return grey[grey.shape[0] * 8 // 9:, :]


def test_an_animations_caption_comes_in_when_the_animation_starts_not_after_its_other_events_defect():
    # Defect: an animation's events play one after another, so a caption written last came in after the others, and the last
    # animation's caption stayed 2.4 s into the next animation under a picture that had moved on (a binary search's "found"
    # pointer under "38 is bigger than 23"). Fix: an animation's caption comes in with the animation's first step.
    spec = {"template": "bullets", "header": "Captions",
            "bullets": [{"id": "a", "text": "One"}, {"id": "b", "text": "Two"}, {"id": "c", "text": "Three"}],
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["a"]}, {"action": "caption", "text": "first"}]},
                      {"animation": 2, "events": [{"action": "show", "targets": ["b"]}, {"action": "highlight", "targets": ["b"]},
                                             {"action": "show", "targets": ["c"]},
                                             {"action": "caption", "text": "the second caption"}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 2.0}, {"index": 2, "start": 2.25, "end": 6.0}]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-caption-time", "duration": 6.6,
                                                                  "animations": animations}, (960, 540), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    end_of_animation_1, early_in_animation_2, end_of_animation_2 = (_cut_caption_band(scene_dir / "video.mp4", second)
                                                     for second in (1.9, 3.2, 5.9))
    change_from_animation_1 = float(np.abs(early_in_animation_2 - end_of_animation_1).mean())
    change_to_animation_2 = float(np.abs(early_in_animation_2 - end_of_animation_2).mean())
    harness.check("1 s into animation 2 its caption already stands, the first one gone",
                  change_from_animation_1 > 1.0 and change_to_animation_2 < 0.3,
                  f"change from animation 1: {change_from_animation_1:.2f}, left to change: {change_to_animation_2:.2f}")


def test_a_box_shows_a_live_value_that_changes_animation_by_animation():
    spec = {"template": "diagram", "header": "Orders", "diagram_source": "flowchart LR\n  C[Cashier] --> R[Rail]",
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["C", "R"]},
                                             {"action": "set_value", "targets": ["R"], "label": "3 orders"}]},
                      {"animation": 2, "events": [{"action": "set_value", "targets": ["R"], "label": "4 orders"}]}]}
    animations = [{"index": index, "start": 1.4 * (index - 1), "end": 1.4 * index - 0.2} for index in (1, 2)]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-value", "duration": 3.0, "animations": animations},
                                                                 (480, 270), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    values = [[text["id"] for text in snapshot["texts"] if text["id"] == "value:R"] for snapshot in layout["snapshots"]]
    harness.check("the badge is on screen in both animations", values == [["value:R"], ["value:R"]], str(values))
    no_label = json.loads(json.dumps(spec))
    del no_label["animations"][1]["events"][0]["label"]
    _, refused = timeline_compile_service.compile_timeline(VisualSpec.model_validate(no_label),
                                                           {"slug": "s01-value", "duration": 3.0, "animations": animations},
                                                           (480, 270), 15)
    harness.check("a set_value with no value is refused", "LABEL_TOO_LONG" in harness.codes(refused))


def test_a_speech_bubble_belongs_to_its_animation():
    spec = {"template": "diagram", "header": "Talk", "diagram_source": "flowchart LR\n  C[Cashier] --> R[Rail]",
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["C", "R"]},
                                             {"action": "say", "targets": ["C"], "text": "Next, please!"}]},
                      {"animation": 2, "events": [{"action": "highlight", "targets": ["R"]}]}]}
    animations = [{"index": index, "start": 1.4 * (index - 1), "end": 1.4 * index - 0.2} for index in (1, 2)]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-say", "duration": 3.0, "animations": animations},
                                                                 (480, 270), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    said = [[text["id"] for text in snapshot["texts"] if text["id"] == "say:C"] for snapshot in layout["snapshots"]]
    harness.check("the bubble is on screen in its animation only", said == [["say:C"], []], str(said))


def test_a_part_can_be_crossed_out_and_one_not_shown_yet_is_shown_first():
    spec = {"template": "diagram", "header": "Removed", "diagram_source": "flowchart LR\n  A[Old server] --> B[Users]",
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["B"]}]},
                      {"animation": 2, "events": [{"action": "cross_out", "targets": ["A"]}]}]}
    animations = [{"index": index, "start": 1.4 * (index - 1), "end": 1.4 * index - 0.2} for index in (1, 2)]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-removed", "duration": 3.0, "animations": animations},
                                                                 (480, 270), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    animation_2 = [(event["action"], event.get("targets")) for event in timeline["events"] if event["animation"] == 2]
    harness.check("the part not on screen is shown before it is crossed out",
                  animation_2 == [("show", ["A"]), ("cross_out", ["A"])], str(animation_2))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])


def test_many_short_events_in_one_animation_keep_the_clip_exactly_as_long_as_the_narration_defect():
    # Defect: five events squeezed into one animation each drew one frame more than counted (Manim rounds run_time * fps
    # up), so the clip ran 310 frames for 305 of narration and was refused as DURATION_MISMATCH.
    spec = {"template": "bullets", "header": "Many events",
            "bullets": [{"id": f"i{n}", "text": f"Point {n}"} for n in range(1, 6)],
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": [f"i{n}"]} for n in range(1, 6)]}]}
    scene = {"slug": "s01-many", "duration": 3.4, "animations": [{"index": 1, "start": 0.0, "end": 3.1}]}
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (480, 270), 30)
    harness.check("compiles", report.ok, str(report.as_dict()))
    for event in timeline["events"]:
        event["seconds"] = 23 / 30                     # the frame count that drew one frame too many
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    probe = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                            "stream=nb_read_frames", "-of", "csv=p=0", str(scene_dir / "video.mp4")],
                           capture_output=True, text=True, check=True)
    harness.check("the clip has exactly duration x fps frames", int(probe.stdout.strip()) == round(3.4 * 30),
                  probe.stdout.strip())


def test_a_message_charts_participant_takes_its_cast_members_colour_defect():
    # Defect: Leo was purple in every diagram and blue in the message chart: the cast's colour reached a row's actors
    # but never a chart's participants.
    spec = {"template": "sequence", "header": "Leo", "diagram_source": "sequenceDiagram\n  L->>A: mod\n  A-->>L: done",
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["L", "A"]}]}]}
    cast = {"L": {"label": "Leo", "shape": "box", "style": "secondary"}}
    report = ValidationReport("sequence")
    data, _ = template_data_service.build_template_data(VisualSpec.model_validate(spec), 1, report, cast)
    styles = {part["id"]: part.get("style") for part in data["participants"]}
    harness.check("Leo is drawn in his cast colour", styles.get("L") == "secondary", str(styles))


def test_a_lost_message_keeps_its_label_readable_and_the_messages_fill_the_frame_defect():
    # Defect: a sequence of two messages sat in the top half of the frame, the lower half empty; and crossing out the
    # lost SYN drew a red line through its own label, "(lost)" included.
    # Fix: the messages share the lifelines' whole height; a crossed-out message gets a red X on its arrow, beside its
    # label, and the label is only dimmed.
    spec = {"template": "sequence", "header": "A lost SYN",
            "diagram_source": "sequenceDiagram\n  participant L as Laptop\n  participant S as Server\n"
                              "  L->>S: SYN seq=1000 (lost)\n  L->>S: SYN seq=1000 (sent again)",
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["L", "S", "m1", "m2"]},
                                             {"action": "cross_out", "targets": ["m1"]}]}]}
    scene_dir = _render_full_size(spec=spec, slug="s01-lost-syn")
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    snapshot = layout["snapshots"][-1]
    boxes = {text["id"]: text["box"] for text in snapshot["texts"]}
    lost_box, again_box = boxes.get("message:m1", [0.0] * 4), boxes.get("message:m2", [0.0] * 4)
    harness.check("the second message's label stands in the frame's lower half",
                  (again_box[1] + again_box[3]) / 2 > 540, str(again_box))
    still = media_probe_service.extract_frames(video=scene_dir / "video.mp4", seconds=[snapshot["time"]],
                                               out_dir=scene_dir / "stills", width=1920)[0]
    pixel_array = np.asarray(Image.open(still).convert("RGB")).astype(float)
    red_rgb = np.array([int(theme.CROSS_OUT[index:index + 2], 16) for index in (1, 3, 5)], dtype=float)
    red_mask = np.sqrt(((pixel_array - red_rgb) ** 2).sum(axis=2)) < 60
    left, top, right, bottom = (int(round(value)) for value in lost_box)
    red_in_label = int(red_mask[top:bottom, left:right].sum())
    arrow_band = red_mask[int(bottom):int(bottom) + 80]
    harness.check("no red is drawn on the lost message's label, and a red mark is on its arrow",
                  red_in_label == 0 and int(arrow_band.sum()) > 50,
                  f"red in the label {red_in_label}, red on the arrow {int(arrow_band.sum())}")


def test_two_writers_on_one_side_of_a_log_are_drawn_apart_defect():
    # Defect: "Producer 1" and "Producer 2", both writers on the left, were drawn at the same height on top of each other.
    # Fix: the actors of one side are spread over the rows' height.
    spec = {"template": "log", "header": "Two writers",
            "log": {"rows": [{"id": "p1", "label": "Line 1", "cells": ["0"]}, {"id": "p2", "label": "Line 2", "cells": ["1"]}],
                    "actors": [{"id": "w1", "label": "Writer 1", "side": "left"},
                               {"id": "w2", "label": "Writer 2", "side": "left"}], "pointers": []},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["p1", "p2", "w1", "w2"]}]}]}
    scene = {"slug": "s01-writers", "duration": 1.5, "animations": [{"index": 1, "start": 0.0, "end": 1.2}]}
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (480, 270), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    timeline_path = scene_dir / "timeline.json"
    timeline_path.write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=timeline_path, scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    texts = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"][-1]["texts"]
    first, second = [text["box"] for text in texts if text["id"].startswith("actor:")]
    harness.check("the two writers' labels do not overlap", first[3] <= second[1] or second[3] <= first[1], f"{first} {second}")


def test_a_word_with_no_tall_letters_measures_as_tall_as_one_with_them_defect():
    # Defect: the label "rec" measured 23.3 px and was refused as too small, while "Rec" at the same size passes: the
    # probe measured the ink of the letters, and r, e, c have no tall strokes. Fix: the probe reports the font's
    # capital height at the text's size and scale.
    spec = {"template": "log", "header": "Heights",
            "log": {"rows": [{"id": "p1", "label": "Line 1", "cells": ["rec", "Rec"]}], "actors": [], "pointers": []},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["p1"]}]}]}
    scene = {"slug": "s01-heights", "duration": 1.5, "animations": [{"index": 1, "start": 0.0, "end": 1.2}]}
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (480, 270), 15)
    scene_dir = Path(tempfile.mkdtemp())
    timeline_path = scene_dir / "timeline.json"
    timeline_path.write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=timeline_path, scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    texts = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"][-1]["texts"]
    heights = {text["text"]: text["lineHeightPx"] for text in texts if text["id"].startswith("cell:")}
    harness.check("rec and Rec measure the same", abs(heights["rec"] - heights["Rec"]) <= 0.5, str(heights))


def test_a_pointer_label_set_by_a_move_measures_like_any_text_defect():
    # Defect: a pointer created with an empty label got the label "Offset" from `move_pointer` and measured 0.0 px, so
    # the scene was refused as too small. Fix: a moved pointer's label takes the new text's measure along with its text.
    spec = {"template": "log", "header": "Pointer",
            "log": {"rows": [{"id": "p1", "label": "Line 1", "cells": ["Rec", "Rec"]}], "actors": [],
                    "pointers": [{"id": "off", "label": "", "row": "p1", "index": 0}]},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["p1", "off"]}]},
                      {"animation": 2, "events": [{"action": "move_pointer", "pointer": "off", "index": 1, "label": "Offset"}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 1.0}, {"index": 2, "start": 1.2, "end": 2.2}]
    scene = {"slug": "s01-pointer", "duration": 2.5, "animations": animations}
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (480, 270), 15)
    scene_dir = Path(tempfile.mkdtemp())
    timeline_path = scene_dir / "timeline.json"
    timeline_path.write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=timeline_path, scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    texts = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"][-1]["texts"]
    heights = {text["id"]: text["lineHeightPx"] for text in texts}
    harness.check("the moved label measures like the cells", abs(heights["pointer:off"] - heights["cell:p1:0"]) <= 0.5,
                  str(heights))


def _find_centre_x(box: list[float]) -> float:
    return (box[0] + box[2]) / 2


def test_two_pointers_on_one_cell_or_side_by_side_never_draw_their_names_over_each_other_defect():
    # Defect: a binary search's "lo=hi", moved next to "mid", ran under mid's arrow, and two pointers on one cell drew
    # their names on top of each other. Fix: a pointer's name goes right of its arrow, else left of it, else the pointer
    # moves a lane down, wherever it touches no other pointer of the row.
    spec = {"template": "log", "header": "Halve again",
            "log": {"rows": [{"id": "nums", "label": "Sorted array",
                              "cells": ["2", "5", "8", "12", "16", "23", "38", "56", "72"]}], "actors": [],
                    "pointers": [{"id": "low", "label": "low", "row": "nums", "index": 5},
                                 {"id": "high", "label": "high", "row": "nums", "index": 8},
                                 {"id": "mid", "label": "mid", "row": "nums", "index": 6}]},
            # mid comes on through its own move, as in the binary search video, never through `show`
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["nums", "low", "high"]},
                                             {"action": "move_pointer", "pointer": "mid", "index": 6}]},
                      {"animation": 2, "events": [{"action": "hide", "targets": ["low"]},
                                             {"action": "move_pointer", "pointer": "high", "index": 5,
                                              "label": "lo=hi"}]},
                      {"animation": 3, "events": [{"action": "move_pointer", "pointer": "high", "index": 6,
                                              "label": "hi"}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 1.0}, {"index": 2, "start": 1.2, "end": 3.0},
             {"index": 3, "start": 3.2, "end": 4.2}]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-pointers", "duration": 4.5, "animations": animations}, (1920, 1080), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    snapshots = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"]
    first, second, third = ({text["id"]: text["box"] for text in snapshot["texts"]} for snapshot in snapshots)
    harness.check("a pointer with room keeps its name right of its arrow",
                  first["pointer:low"][0] > _find_centre_x(first["cell:nums:5"]), str(first["pointer:low"]))
    # mid's arrow stands under the middle of cell 6, 15 px either side; a name on mid's lane must stay clear of it
    mid_arrow_left = _find_centre_x(second["cell:nums:6"]) - 15
    lo_hi, mid = second["pointer:high"], second["pointer:mid"]
    is_on_mids_lane = abs((lo_hi[1] + lo_hi[3]) / 2 - (mid[1] + mid[3]) / 2) < 10
    harness.check("\"lo=hi\" next to mid stays clear of mid's arrow",
                  not is_on_mids_lane or lo_hi[2] < mid_arrow_left, f"lo=hi {lo_hi}, mid {mid}, arrow from {mid_arrow_left}")
    hi, mid = third["pointer:high"], third["pointer:mid"]
    is_overlapping = hi[0] < mid[2] and mid[0] < hi[2] and hi[1] < mid[3] and mid[1] < hi[3]
    harness.check("two pointers on one cell show both names apart", not is_overlapping, f"hi {hi}, mid {mid}")


def test_a_long_cell_label_widens_its_cells_when_the_row_has_room_defect():
    # Defect: in a row of 2 cells, the label "fast data" shrank to 18 px inside a small square cell and the scene was
    # refused, though the row had room for wide cells. Fix: cells widen to fit their longest label when the row allows.
    spec = {"template": "log", "header": "Wide cells",
            "log": {"rows": [{"id": "p1", "label": "Line 1", "cells": ["fast data", "slow"]}], "actors": [], "pointers": []},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["p1"]}]}]}
    scene = {"slug": "s01-wide", "duration": 1.5, "animations": [{"index": 1, "start": 0.0, "end": 1.2}]}
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (480, 270), 15)
    scene_dir = Path(tempfile.mkdtemp())
    timeline_path = scene_dir / "timeline.json"
    timeline_path.write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=timeline_path, scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    texts = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"][-1]["texts"]
    heights = {text["text"]: text["lineHeightPx"] for text in texts if text["id"].startswith("cell:")}
    harness.check("the long label is as tall as the short one", abs(heights["fast data"] - heights["slow"]) <= 0.5,
                  str(heights))


def test_a_record_and_a_call_log_with_one_name_are_both_kept_by_the_attempt_defect():
    # Defect: a scene's record (items/<slug>.json) and its call log (calls/<slug>.json) share a file name, and the
    # attempt's saved copy kept only one of them. Fix: a shared name gets its folder in front of it.
    root = Path(tempfile.mkdtemp())
    record, call_log = root / "items" / "s01-a.json", root / "calls" / "s01-a.json"
    for path, text in ((record, "record"), (call_log, "call log")):
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8")
    names = copy_name_utils.build_copy_names([record, call_log, root / "items" / "other.json"])
    harness.check("both kept under distinct names", set(names) == {"items-s01-a.json", "calls-s01-a.json", "other.json"},
                  str(names))
    snapshot = artifact_snapshot_service.Snapshot.take([record, call_log], root / "snap")
    harness.check("the snapshot holds both", sorted(p.name for p in (root / "snap").iterdir())
                  == ["calls-s01-a.json", "items-s01-a.json"], str(list((root / "snap").iterdir())))
    record.write_text("changed", encoding="utf-8")
    snapshot.restore()
    harness.check("and restores each to its own place", record.read_text(encoding="utf-8") == "record" and call_log.read_text(encoding="utf-8") == "call log")


def test_with_every_asset_on_disk_nothing_is_downloaded():
    if not harness.has_model_packages("huggingface_hub"):
        return
    # Defect: this test ran the real model fetch, and on a machine without the image model it downloaded 5.1 GB. Fix:
    # the model step looks only on disk here; a model that would be downloaded is recorded instead.
    missing = asset_fetch_service.list_missing_assets()
    harness.check("every asset is present and matches its checksum", missing == [], str(missing))
    downloads = []
    huggingface_hub = importlib.import_module("huggingface_hub")       # the model fetch reads it at its call
    real_snapshot_download = huggingface_hub.snapshot_download

    def snapshot_download_on_disk_only(repository, **options):
        if not options.get("local_files_only"):
            downloads.append(repository)
            return ""
        return real_snapshot_download(repository, **options)

    huggingface_hub.snapshot_download = snapshot_download_on_disk_only
    try:
        code = assets_command.cmd_fetch_assets(argparse.Namespace(logger=logging.getLogger("t"), image_models=None))
    finally:
        huggingface_hub.snapshot_download = real_snapshot_download
    harness.check("fetch-assets exits 0", code == 0)
    harness.check("no model would be downloaded (a missing one is listed here, never fetched by the suite)",
                  downloads == [], str(downloads))


TIMELINES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "timelines"


def _judge_exported_still(exported: dict,
                          root: Path) -> set[str]:
    """The export's report written where phase 6 writes it, judged by the still check phase 6 runs."""

    (root / output_contract.SUMMARY_FILE).write_text(json.dumps(exported), encoding="utf-8")
    video = config.settings.video
    report = still_image_validator.validate_still_image(RunPaths(repository=root, module="m",
                                                                 output_root_override=root), video.width, video.height)

    return harness.codes(report)


def test_a_rendered_diagrams_last_settled_frame_is_exported_full_size():
    scene_dir = Path(tempfile.mkdtemp()) / "s01-order-path"
    scene_dir.mkdir()
    shutil.copyfile(TIMELINES_DIR / "diagram.json", scene_dir / "timeline.json")
    timeline = json.loads((scene_dir / "timeline.json").read_text(encoding="utf-8"))
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("rendered", rendered["ok"], rendered["error"])
    scene_timing = {"slug": "s01-order-path", "duration": timeline["duration"], "animations": timeline["animations"]}
    output_png = scene_dir.parent / "kafka.png"
    exported = single_scene_export_service.export_still(scene_dir, scene_timing, output_png)
    harness.check("cut from the clip as the last animation settles, before the fade",
                  exported["source"] == "clip" and abs(exported["seconds"] - (timeline["animations"][-1]["end"] - 0.15))
                  < 0.001, str(exported))
    harness.check("1920 x 1080 and not blank: the still check passes",
                  _judge_exported_still(exported, scene_dir.parent) == set(), str(exported))


def test_a_web_scenes_picture_is_its_full_size_keyframe_not_the_reviewers_still():
    # a scene folder as the web renderer and the reviewer leave it: the renderer's full-size still of each animation's
    # settled moment, and beside it the reviewer's 960 px still of the same animation, cut 0.15 s before its end
    scene_dir = Path(tempfile.mkdtemp()) / "s01-order-path"
    keyframe_dir = scene_dir / scene_build_service.KEYFRAME_DIR
    keyframe_dir.mkdir(parents=True)
    web_template = config.WEB_TEMPLATE_NAMES[0]
    (scene_dir / "timeline.json").write_text(json.dumps({"template": web_template}), encoding="utf-8")
    animations = [{"index": 1, "start": 0.0, "end": 2.5}, {"index": 2, "start": 2.75, "end": 5.25}]
    (scene_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(json.dumps(
        {"snapshots": [{"animation": 1, "time": 2.4, "texts": []}, {"animation": 2, "time": 5.15, "texts": []}]}), encoding="utf-8")
    full = np.zeros((1080, 1920), dtype=np.uint8)
    full[400:600, 600:1300] = 230
    Image.fromarray(full).save(keyframe_dir / "t0005.15.png")
    Image.fromarray(np.full((540, 960), 120, dtype=np.uint8)).save(keyframe_dir / "t0005.10.png")
    output_png = scene_dir.parent / "picture.png"
    exported = single_scene_export_service.export_still(scene_dir, {"slug": "s01-order-path", "duration": 5.85,
                                                                    "animations": animations}, output_png)
    harness.check("the renderer's keyframe of the last animation is the picture",
                  exported["source"] == "web keyframe"
                  and output_png.read_bytes() == (keyframe_dir / "t0005.15.png").read_bytes(), str(exported))
    harness.check("and it passes the still check", _judge_exported_still(exported, scene_dir.parent) == set(),
                  str(exported))


def test_a_silent_video_has_no_sound_and_shows_each_caption_only_while_its_animation_lasts():
    root = Path(tempfile.mkdtemp())
    texts = ("Orders wait in a line.", "The cook takes the first one.")
    script = {"scenes": [{"id": f"s0{index}-a", "animations": [{"text": text, "cue": "a row"}]}
                         for index, text in enumerate(texts, start=1)]}
    timing = animation_timing_service.time_script_without_voice(script, "en", "silent", 6.0)
    for scene in timing["scenes"]:
        _make_clip(root / f"{scene['slug']}.mp4", round(scene["duration"] * 30) / 30, size="640x360")
    clips = [{"slug": scene["slug"], "path": str(root / f"{scene['slug']}.mp4")} for scene in timing["scenes"]]
    saved = config.settings.video
    config.settings.video = saved.model_copy(update={"width": 640, "height": 360})
    try:
        result = video_assembly_service.assemble_video(clips, timing, root, root / "silent.mp4",
                                                       AssemblySettings(is_burning_captions=True))
    finally:
        config.settings.video = saved
    facts = media_probe_service.probe_media(root / "silent.mp4")
    harness.check("no sound track", facts["audioStreams"] == [], str(facts["audioStreams"]))
    harness.check("no narration file was made", not (root / video_assembly_service.WORK_DIR_NAME / "narration.wav")
                  .exists())
    harness.check("as long as its clips", abs(facts["duration"] - result["totalSeconds"]) < 0.05, str(facts))
    harness.check("the subtitle file is written beside it", (root / "silent.srt").read_text(encoding="utf-8").count("-->") == 2)
    first_animation = timing["scenes"][0]["animations"][0]
    during, gap = media_probe_service.extract_frames(root / "silent.mp4", [first_animation["end"] - 0.3,
                                                                          timing["scenes"][0]["duration"] - 0.1],
                                                     root / "frames", width=640)
    harness.check("the caption is on the picture while its animation lasts", _count_bright_pixels(during) > 50,
                  str(_count_bright_pixels(during)))
    harness.check("and gone in the pause after it", _count_bright_pixels(gap) == 0, str(_count_bright_pixels(gap)))


def test_a_shorts_video_is_a_tall_canvas_with_the_scene_in_the_middle_and_its_captions_above_the_feeds_buttons():
    # Defect: no way to make a video for YouTube Shorts, TikTok or Reels, whose feeds want a 1080 x 1920 (9:16) file and
    # cover its top, its bottom and its right edge with their own buttons. Fix: `--format shorts` puts the wide scene
    # in the middle of a tall canvas, over a blurred copy of itself, and burns the captions into the part no feed covers.
    root = Path(tempfile.mkdtemp())
    texts = ("Orders wait in a line.", "The cook takes the first one.")
    script = {"scenes": [{"id": f"s0{index}-a", "animations": [{"text": text, "cue": "a row"}]}
                         for index, text in enumerate(texts, start=1)]}
    timing = animation_timing_service.time_script_without_voice(script, "en", "silent", 6.0)
    for scene in timing["scenes"]:
        _make_clip(root / f"{scene['slug']}.mp4", round(scene["duration"] * 30) / 30, size="640x360")
    clips = [{"slug": scene["slug"], "path": str(root / f"{scene['slug']}.mp4")} for scene in timing["scenes"]]
    saved = config.settings.video
    config.settings.video = saved.model_copy(update={"width": 640, "height": 360, "shorts_width": 360,
                                                     "shorts_height": 640, "shorts_safe_top_px": 80,
                                                     "shorts_safe_bottom_px": 140, "shorts_caption_px": 22,
                                                     "shorts_scene_width": 360, "shorts_scene_height": 346,
                                                     "shorts_route_band_px": 73, "shorts_caption_top_px": 500,
                                                     "shorts_caption_chars": 16})
    try:
        video_assembly_service.assemble_video(clips, timing, root, root / "tall.mp4",
                                              AssemblySettings(is_burning_captions=True,
                                                               video_format_name=video_format.SHORTS))
        scene_top = video_format_service.read_scene_top(640, 346)
    finally:
        config.settings.video = saved
    facts = media_probe_service.probe_media(root / "tall.mp4")
    harness.check("the file is the tall canvas, H.264 at yuv420p",
                  (facts["video"]["width"], facts["video"]["height"], facts["video"]["codec"]) == (360, 640, "h264"),
                  str(facts["video"]))
    harness.check("the scene sits between the margins the feeds cover", 80 <= scene_top <= 640 - 140 - 202,
                  str(scene_top))
    first_animation = timing["scenes"][0]["animations"][0]
    during, = media_probe_service.extract_frames(root / "tall.mp4", [first_animation["end"] - 0.3], root / "frames",
                                                 width=360)
    pixels = np.asarray(Image.open(during).convert("L"))
    # Defect: the caption band grew up from the bottom margin into the scene and covered a chart's last rows. Fix: it
    # hangs from its own row (`shorts_caption_top_px`), the band every template keeps clear of words.
    harness.check("the caption is drawn from its own row down",
                  int((pixels[500:570, :] > 200).sum()) > 20 and int((pixels[:490, :] > 200).sum()) < 400,
                  f"{int((pixels[500:570, :] > 200).sum())} below, {int((pixels[:490, :] > 200).sum())} above")
    harness.check("the wide size is the default", video_format_service.read_canvas(video_format.LANDSCAPE)
                  == (config.settings.video.width, config.settings.video.height))
    harness.check("a run begun before the choice is wide", video_format_service.read_format({}) == video_format.LANDSCAPE)


def test_a_shorts_video_keeps_the_agenda_route_at_the_top_with_a_marker_that_moves_on_with_the_video():
    # The owner (2026-11-15): in the shorts format the map of the video stays in the upper part, and each time the video
    # goes on to the next point a marker moves to that stop. Fix: the assembly lays the agenda's stops as a strip above
    # the scene and a marker on the current stop, sliding to the next one when its first scene starts.
    root = Path(tempfile.mkdtemp())
    texts = ("The intro.", "The agenda.", "First part.", "Second part.", "Third part.")
    slugs = ("s01-intro", "s02-agenda", "s03-a", "s04-b", "s05-c")
    script = {"scenes": [{"id": slug, "animations": [{"text": text, "cue": "a row"}]} for slug, text in zip(slugs, texts)]}
    timing = animation_timing_service.time_script_without_voice(script, "en", "silent", 20.0)
    for scene in timing["scenes"]:
        _make_clip(root / f"{scene['slug']}.mp4", round(scene["duration"] * 30) / 30, size="640x360")
    clips = [{"slug": scene["slug"], "path": str(root / f"{scene['slug']}.mp4")} for scene in timing["scenes"]]
    outline = {"agenda": {"stops": [{"label": "Part one", "scenes": ["s03-a"]}, {"label": "Part two", "scenes": ["s04-b"]},
                                    {"label": "Part three", "scenes": ["s05-c"]}]}}
    (root / output_contract.LOOP_ITEMS_FILE).write_text(json.dumps(outline), encoding="utf-8")
    saved = config.settings.video
    config.settings.video = saved.model_copy(update={"width": 640, "height": 360, "shorts_width": 360,
                                                     "shorts_height": 640, "shorts_safe_top_px": 80,
                                                     "shorts_safe_bottom_px": 140, "shorts_caption_px": 22,
                                                     "shorts_scene_width": 360, "shorts_scene_height": 346,
                                                     "shorts_route_band_px": 73,
                                                     "shorts_caption_chars": 16})
    try:
        result = video_assembly_service.assemble_video(clips, timing, root, root / "tall.mp4",
                                                       AssemblySettings(is_burning_captions=False,
                                                                        video_format_name=video_format.SHORTS))
    finally:
        config.settings.video = saved
    starts = {item["slug"]: item["start"] for item in result["scenes"]}
    times = [starts["s02-agenda"] + 0.5, starts["s03-a"] + 1.5, starts["s05-c"] + 1.5]
    before, first, last = media_probe_service.extract_frames(root / "tall.mp4", times, root / "route-frames", width=360)

    def amber_columns(frame) -> list[int]:
        pixels = np.asarray(Image.open(frame).convert("RGB")).astype(int)
        mask = (pixels[:, :, 0] > 200) & (pixels[:, :, 1] > 120) & (pixels[:, :, 1] < 200) & (pixels[:, :, 2] < 90)
        columns = np.nonzero(mask[:300].any(axis=0))[0]

        return [int(columns.min()), int(columns.max())] if len(columns) else []

    facts = media_probe_service.probe_media(root / "tall.mp4")
    harness.check("the file is as long as its scenes (a looped picture at 25 fps once stretched it by a fifth)",
                  abs(facts["video"]["duration"] - result["totalSeconds"]) < 0.2,
                  f"{facts['video']['duration']} vs {result['totalSeconds']}")
    harness.check("no marker before the first stop's scene starts", amber_columns(before) == [], str(amber_columns(before)))
    first_marker, last_marker = amber_columns(first), amber_columns(last)
    harness.check("the marker stands on the first stop, then on the last, to its right",
                  bool(first_marker) and bool(last_marker) and last_marker[0] > first_marker[1] + 40,
                  f"{first_marker} {last_marker}")


def test_an_animation_is_copied_untouched_as_an_mp4_or_turned_into_a_looping_gif():
    root = Path(tempfile.mkdtemp())
    clip = root / "scene" / "video.mp4"
    clip.parent.mkdir()
    _make_clip(clip, 2.0, size="640x360")
    clip_facts = media_probe_service.probe_media(clip)
    exported = single_scene_export_service.export_animation(clip, root / "tcp.mp4")
    copied = media_probe_service.probe_media(root / "tcp.mp4")
    harness.check("the MP4 keeps the clip's stream: codec, size and every frame",
                  {key: copied["video"][key] for key in ("codec", "width", "height", "frames")}
                  == {key: clip_facts["video"][key] for key in ("codec", "width", "height", "frames")}, str(copied))
    harness.check("the MP4 has no sound track", copied["audioStreams"] == [], str(copied))
    harness.check("the report says an MP4 of the clip's length",
                  (exported["format"], exported["totalSeconds"]) == ("mp4", 2.0), str(exported))
    exported = single_scene_export_service.export_animation(clip, root / "tcp.gif")
    gif = media_probe_service.probe_media(root / "tcp.gif")
    harness.check("the GIF has frames at its own rate and width",
                  (gif["video"]["codec"], gif["video"]["width"], gif["video"]["frames"])
                  == ("gif", config.settings.output_kinds.gif_width, 2 * config.settings.output_kinds.gif_fps),
                  str(gif["video"]))
    harness.check("the GIF lasts the clip", abs(gif["duration"] - 2.0) <= 1 / config.settings.output_kinds.gif_fps,
                  str(gif["duration"]))
    harness.check("the GIF loops forever", b"NETSCAPE2.0\x03\x01\x00\x00" in (root / "tcp.gif").read_bytes())
    harness.check("its palette stays beside the clip, not beside the GIF",
                  sorted(path.name for path in root.iterdir()) == ["scene", "tcp.gif", "tcp.mp4"],
                  str(sorted(root.iterdir())))
    harness.check("the report says a GIF", exported["format"] == "gif", str(exported))
