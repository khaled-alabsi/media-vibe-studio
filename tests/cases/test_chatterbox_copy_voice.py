"""The owner's own voice copied by Chatterbox (`chatterbox-copy`): the page's voice is spoken by the engine `chatterbox`
from the owner's recording (the one Pocket TTS copies too), at 1.25 by default with no effect, as the owner heard it and
chose it for a video. Chatterbox is a stand-in here: no model is loaded."""

from __future__ import annotations

import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

import config
from services import chatterbox_speech_service, tts_service


def _with_recording(recording: str):
    """Set the recording the owner's copied voices copy; give me a function that puts the old settings back."""

    old_narration = config.settings.narration
    config.settings.narration = old_narration.model_copy(update={
        "pocket_english": config.PocketEnglishSettings(clone_recording=recording)})

    def restore() -> None:
        config.settings.narration = old_narration

    return restore


def test_the_chatterbox_copy_voice_is_spoken_by_chatterbox_whatever_engine_the_language_has():
    copy = tts_service._build_speech_request(engine="kokoro", voice="chatterbox-copy", speed=1.0, language="en",
                                             mood="calm", text="Hello.")
    quick = tts_service._build_speech_request(engine="kokoro", voice="chatterbox-copy@1.15", speed=1.0, language="en",
                                              mood="calm", text="Hello.")
    puck = tts_service._build_speech_request(engine="kokoro", voice="am_puck", speed=1.0, language="en", mood="calm",
                                             text="Hello.")
    harness.check("chatterbox-copy (with or without a speed) is asked of chatterbox, am_puck of kokoro",
                  (copy.engine, quick.engine, puck.engine) == ("chatterbox", "chatterbox", "kokoro"),
                  f"{copy.engine}, {quick.engine}, {puck.engine}")
    harness.check("the project's chatterbox-copy is the narrator's voice in English",
                  tts_service.find_narrator_voice(language="en", face_voice="chatterbox-copy") == "chatterbox-copy")


def test_chatterbox_copies_the_owners_recording_at_1_25_unless_the_voice_names_its_own_speed():
    asked: list[tuple[str, float]] = []
    english_model_list: list[bool] = []
    original = tts_service.chatterbox_speech_service.speak_chatterbox

    def fake_speak(text, reference_clip, speed, language, delivery, is_english_model=False):
        asked.append((str(reference_clip), round(speed, 3)))
        english_model_list.append(is_english_model)
        return np.zeros(2400, dtype=np.float32), 24000

    tts_service.chatterbox_speech_service.speak_chatterbox = fake_speak
    with tempfile.TemporaryDirectory() as folder:
        recording = str(Path(folder) / "me.wav")
        soundfile.write(recording, np.zeros(2400, dtype=np.float32), 24000)
        restore = _with_recording(recording)
        try:
            tts_service.ENGINES["chatterbox"](text="Hello.", voice="chatterbox-copy", speed=1.0, language="en", mood="calm")
            tts_service.ENGINES["chatterbox"](text="Hello.", voice="chatterbox-copy@1.0", speed=0.9, language="en",
                                              mood="calm")
            request = tts_service._build_speech_request(engine="kokoro", voice="chatterbox-copy", speed=1.0, language="en",
                                                        mood="calm", text="Hello.")
            tts_service.synthesize_speech(request)
        finally:
            restore()
            tts_service.chatterbox_speech_service.speak_chatterbox = original
    harness.check("every call copies the owner's recording", all(clip == recording for clip, _ in asked), str(asked))
    harness.check("the default speed is 1.25, @1.0 with the language's 0.9 gives 0.9, and the model server's path 1.25",
                  [speed for _, speed in asked] == [1.25, 0.9, 1.25], str(asked))
    # defect: the owner chose his copied voice from a sample made with Chatterbox's English model, and the video spoke
    # it with the Multilingual model, another sound; fix: the copied voice in English is spoken by the English model
    harness.check("the owner's copied voice in English is spoken by Chatterbox's English model, as his sample was",
                  english_model_list == [True, True, True], str(english_model_list))


class _FakeChatterbox:
    """Stands in for Chatterbox Multilingual: remembers whether it was loaded from a folder or downloaded."""

    loaded_list: list[str] = []

    @classmethod
    def from_local(cls, ckpt_dir, device):
        if not (Path(ckpt_dir) / "t3_mtl23ls_v2.safetensors").is_file():
            raise FileNotFoundError(str(Path(ckpt_dir) / "t3_mtl23ls_v2.safetensors"))
        cls.loaded_list.append(f"local {Path(ckpt_dir).name}")
        return "model"

    @classmethod
    def from_pretrained(cls, device):
        cls.loaded_list.append("download")
        return "model"


def _write_snapshot(cache_folder: Path,
                    name: str,
                    file_list: list[str]) -> None:

    folder = cache_folder / chatterbox_speech_service.CHATTERBOX_CACHE_NAME / "snapshots" / name
    folder.mkdir(parents=True)
    for file_name in file_list:
        (folder / file_name).write_bytes(b"x")


def test_chatterbox_loads_from_the_copy_on_disk_without_asking_the_hub_defect():
    # defect: a voice server on another computer sat for minutes in the model hub's online check before every start,
    # though every Chatterbox file was already on its disk, and no line was ever spoken
    # fix: Chatterbox is loaded from the newest complete copy in the model cache, and downloaded only when none has
    # every file this version reads
    every_file = ["ve.pt", "s3gen.pt", "conds.pt", "t3_mtl23ls_v2.safetensors"]
    with tempfile.TemporaryDirectory() as folder:
        cache_folder = Path(folder)
        _write_snapshot(cache_folder=cache_folder, name="complete", file_list=every_file)
        _FakeChatterbox.loaded_list = []
        chatterbox_speech_service._load_chatterbox_from(model_class=_FakeChatterbox, device="cpu",
                                                        cache_folder_list=[cache_folder],
                                                        file_list=chatterbox_speech_service.MULTILINGUAL_CORE_FILES)
        loaded_from_disk = list(_FakeChatterbox.loaded_list)
    with tempfile.TemporaryDirectory() as folder:
        cache_folder = Path(folder)
        _write_snapshot(cache_folder=cache_folder, name="old-weights", file_list=every_file[:3])
        _FakeChatterbox.loaded_list = []
        chatterbox_speech_service._load_chatterbox_from(model_class=_FakeChatterbox, device="cpu",
                                                        cache_folder_list=[cache_folder],
                                                        file_list=chatterbox_speech_service.MULTILINGUAL_CORE_FILES)
        loaded_without_weights = list(_FakeChatterbox.loaded_list)
    with tempfile.TemporaryDirectory() as folder:
        _FakeChatterbox.loaded_list = []
        chatterbox_speech_service._load_chatterbox_from(model_class=_FakeChatterbox, device="cpu",
                                                        cache_folder_list=[Path(folder)],
                                                        file_list=chatterbox_speech_service.MULTILINGUAL_CORE_FILES)
        loaded_with_empty_cache = list(_FakeChatterbox.loaded_list)
    with tempfile.TemporaryDirectory() as main_folder, tempfile.TemporaryDirectory() as extra_folder:
        _write_snapshot(cache_folder=Path(extra_folder), name="complete", file_list=every_file)
        _FakeChatterbox.loaded_list = []
        chatterbox_speech_service._load_chatterbox_from(model_class=_FakeChatterbox, device="cpu",
                                                        cache_folder_list=[Path(main_folder), Path(extra_folder)],
                                                        file_list=chatterbox_speech_service.MULTILINGUAL_CORE_FILES)
        loaded_from_second_folder = list(_FakeChatterbox.loaded_list)
    harness.check("a complete copy on disk is loaded with no download", loaded_from_disk == ["local complete"],
                  str(loaded_from_disk))
    harness.check("a copy missing this version's weights file is downloaded", loaded_without_weights == ["download"],
                  str(loaded_without_weights))
    harness.check("an empty cache downloads", loaded_with_empty_cache == ["download"], str(loaded_with_empty_cache))
    harness.check("a complete copy in the second models folder is loaded with no download",
                  loaded_from_second_folder == ["local complete"], str(loaded_from_second_folder))


class _FakeSpokenLine:
    """Stands in for the tensor Chatterbox's `generate` gives back: two seconds of a steady tone that fades out."""

    def __init__(self):
        time_array = np.arange(48000) / 24000
        self.samples = (0.3 * np.sin(2 * np.pi * 220 * time_array) * np.linspace(1, 0, 48000)).astype(np.float32)

    def squeeze(self, axis):
        return self

    def cpu(self):
        return self

    def numpy(self):
        return self.samples


class _FakeEnglishChatterbox:
    """Stands in for Chatterbox's English model: counts how often a line is spoken."""

    sr = 24000

    def __init__(self):
        self.generate_count = 0
        self.spoken_text_list = []

    def generate(self, text, audio_prompt_path, exaggeration, cfg_weight):
        self.generate_count += 1
        self.spoken_text_list.append(text)
        return _FakeSpokenLine()


def test_an_english_line_is_given_to_the_voice_with_its_numbers_in_words_defect():
    # defect: given digits, the copied voice said "72.6" as "seventy two six", "202.2" as "twenty two two" and "48" as
    # "four eight" in a Short; the voice check heard it and the lines went out wrong
    # fix: the voice gets the same text the check uses, every number written as words
    model = _FakeEnglishChatterbox()
    original_load, original_read = chatterbox_speech_service._load_chatterbox, chatterbox_speech_service.read_back_line
    chatterbox_speech_service._load_chatterbox = lambda is_english_model: model
    chatterbox_speech_service.read_back_line = lambda samples, sample_rate, language: (
        "Q2_0 with forty-eight gigabytes wrote seventy-two point six.")
    try:
        chatterbox_speech_service.speak_chatterbox(text="Q2_0 with 48 gigabytes wrote 72.6.", reference_clip=None,
                                                   speed=1.0, language="en",
                                                   delivery=chatterbox_speech_service.DeliverySettings(
                                                       exaggeration=0.5, cfg_weight=0.5),
                                                   is_english_model=True)
    finally:
        chatterbox_speech_service._load_chatterbox = original_load
        chatterbox_speech_service.read_back_line = original_read
    harness.check("the voice is given the numbers as words",
                  model.spoken_text_list[0] == "Q2_0 with forty-eight gigabytes wrote seventy-two point six.",
                  repr(model.spoken_text_list))


def test_a_line_with_a_number_is_spoken_once_when_whisper_hears_it_right_defect():
    # defect: Whisper writes "72.6" as "seventy-two point six", and the check compared that with "72.6", so a rightly
    # spoken line with a number failed every try: a scene full of speeds was spoken three times a line, 15 times slower
    # fix: the line is judged against its text with the numbers written as words
    model = _FakeEnglishChatterbox()
    original_load, original_read = chatterbox_speech_service._load_chatterbox, chatterbox_speech_service.read_back_line
    chatterbox_speech_service._load_chatterbox = lambda is_english_model: model
    chatterbox_speech_service.read_back_line = lambda samples, sample_rate, language: "It wrote seventy-two point six."
    try:
        chatterbox_speech_service.speak_chatterbox(text="It wrote 72.6.", reference_clip=None, speed=1.0, language="en",
                                                   delivery=chatterbox_speech_service.DeliverySettings(
                                                       exaggeration=0.5, cfg_weight=0.5),
                                                   is_english_model=True)
    finally:
        chatterbox_speech_service._load_chatterbox = original_load
        chatterbox_speech_service.read_back_line = original_read
    harness.check("a line whose number Whisper wrote in words is spoken once", model.generate_count == 1,
                  str(model.generate_count))


def test_a_line_that_keeps_running_on_stops_its_tries_at_the_time_limit_defect():
    # defect: a three-word line ran on past its words on every try, about 80 s each on the small card; six tries passed
    # the 600 s a speech request may take, and the whole video's voice failed on that one line
    # fix: the tries stop once SPEAK_TIME_LIMIT_S have gone, and the best try so far is kept
    model = _FakeEnglishChatterbox()
    clock = iter(range(0, 10_000, 100))           # each reading of the clock is 100 s after the last
    originals = (chatterbox_speech_service._load_chatterbox, chatterbox_speech_service.read_back_line,
                 chatterbox_speech_service.read_clock)
    chatterbox_speech_service._load_chatterbox = lambda is_english_model: model
    chatterbox_speech_service.read_back_line = lambda samples, sample_rate, language: "Bye, and some words of its own."
    chatterbox_speech_service.read_clock = lambda: next(clock)
    try:
        samples, _ = chatterbox_speech_service.speak_chatterbox(
            text="Bye for now.", reference_clip=None, speed=1.0, language="en",
            delivery=chatterbox_speech_service.DeliverySettings(exaggeration=0.5, cfg_weight=0.5), is_english_model=True)
    finally:
        (chatterbox_speech_service._load_chatterbox, chatterbox_speech_service.read_back_line,
         chatterbox_speech_service.read_clock) = originals
    harness.check("a line that never comes out right is tried until the time limit, not six times",
                  model.generate_count == 3, str(model.generate_count))
    harness.check("the best try is still given back", len(samples) > 0, str(len(samples)))


def test_no_recording_set_is_said_by_name():
    restore = _with_recording("")
    try:
        try:
            tts_service._make_reference_clip("chatterbox-copy")
            message = ""
        except tts_service.NarrationUnavailable as unavailable:
            message = str(unavailable)
    finally:
        restore()
    harness.check("a missing recording names the setting to set", "cloneRecording" in message, message)
