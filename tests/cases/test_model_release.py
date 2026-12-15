"""Each model service can say whether its model is in memory, load it ahead of a request and give its memory back. Every
model here is a stand-in held in the place the service keeps it: no model is loaded."""

from __future__ import annotations

import functools
import os
import subprocess
import sys

from support import harness

import config
from services import background_removal_service
from services import chatterbox_speech_service
from services import image_generation_service
from services import memory_release_service
from services import pocket_english_speech_service
from services import pocket_speech_service
from services import pointing_service
from services import tiny_voca_speech_service
from services import tts_service
from services import velvet_speech_service
from services import zonos3_speech_service

# the studio's voice-to-text sits in `studio/server/`, beside the program
sys.path.append(str(config.PLAYBOOK_ROOT / "studio" / "server"))

import transcription_service  # noqa: E402


class _MemoryCounter:
    """Stands in for the step that hands freed memory back to the machine, and counts how often a release asked for it."""

    def __init__(self) -> None:
        self.count = 0
        self.saved = memory_release_service.release_unused_memory
        memory_release_service.release_unused_memory = self

    def __call__(self) -> None:
        self.count += 1

    def restore(self) -> None:
        memory_release_service.release_unused_memory = self.saved


def _build_cached_loader(maxsize: int):
    """Give me a stand-in for a service's cached loader: it makes an object on the first call and keeps it, as `lru_cache`
    does for the real model."""

    return functools.lru_cache(maxsize=maxsize)(lambda *argument_list, **argument_dict: object())


def _check_cycle(name: str,
                 is_loaded,
                 load,
                 release) -> None:
    """Check one model through its life: not in memory, loaded, in memory, released and handing its memory back."""

    counter = _MemoryCounter()
    try:
        harness.check(f"{name} is not in memory at the start", is_loaded() is False)
        load()
        harness.check(f"{name} is in memory after it is loaded", is_loaded() is True)
        release()
        harness.check(f"{name} is not in memory after it is released", is_loaded() is False)
        harness.check(f"{name}: a release hands the memory back to the machine once", counter.count == 1, str(counter.count))
        release()
        harness.check(f"{name}: a second release changes nothing and does not fail", is_loaded() is False)
    finally:
        counter.restore()


def test_kokoro_and_piper_are_loaded_and_released_through_their_cached_loaders():
    saved = tts_service._load_kokoro, tts_service._load_piper
    tts_service._load_kokoro, tts_service._load_piper = _build_cached_loader(1), _build_cached_loader(4)
    try:
        _check_cycle("kokoro", tts_service.is_kokoro_loaded, tts_service.load_kokoro, tts_service.release_kokoro)
        tts_service._load_piper("de_DE-thorsten-medium")
        harness.check("piper is in memory once one of its voices is", tts_service.is_piper_loaded() is True)
        tts_service.release_piper()
        harness.check("a piper release frees every voice it holds", tts_service.is_piper_loaded() is False)
    finally:
        tts_service._load_kokoro, tts_service._load_piper = saved


def test_chatterbox_is_loaded_with_its_multilingual_model_and_released_with_the_reader_that_checks_its_lines():
    saved = chatterbox_speech_service._load_chatterbox, chatterbox_speech_service._load_line_reader
    chatterbox_speech_service._load_chatterbox = _build_cached_loader(2)
    chatterbox_speech_service._load_line_reader = _build_cached_loader(1)
    try:
        _check_cycle("chatterbox", chatterbox_speech_service.is_chatterbox_loaded, chatterbox_speech_service.load_chatterbox,
                     chatterbox_speech_service.release_chatterbox)
        chatterbox_speech_service._load_line_reader()
        harness.check("the line reader alone is not Chatterbox in memory",
                      chatterbox_speech_service.is_chatterbox_loaded() is False)
        chatterbox_speech_service.release_chatterbox()
        harness.check("a release frees the line reader too",
                      chatterbox_speech_service._load_line_reader.cache_info().currsize == 0)
    finally:
        chatterbox_speech_service._load_chatterbox, chatterbox_speech_service._load_line_reader = saved


def test_the_two_pocket_voices_and_tiny_voca_are_loaded_and_released_through_their_cached_loaders():
    saved = (pocket_speech_service._load_pocket, pocket_english_speech_service._load_model,
             pocket_english_speech_service._load_voice_state, tiny_voca_speech_service._load_tiny_voca)
    pocket_speech_service._load_pocket = _build_cached_loader(1)
    pocket_english_speech_service._load_model = _build_cached_loader(1)
    pocket_english_speech_service._load_voice_state = _build_cached_loader(8)
    tiny_voca_speech_service._load_tiny_voca = _build_cached_loader(1)
    try:
        _check_cycle("pocket", pocket_speech_service.is_pocket_loaded, pocket_speech_service.load_pocket,
                     pocket_speech_service.release_pocket)
        _check_cycle("pocket_en", pocket_english_speech_service.is_pocket_english_loaded,
                     pocket_english_speech_service.load_pocket_english, pocket_english_speech_service.release_pocket_english)
        pocket_english_speech_service._load_model()
        pocket_english_speech_service._load_voice_state("jean")
        pocket_english_speech_service.release_pocket_english()
        harness.check("a Pocket English release frees the voices' states too",
                      pocket_english_speech_service._load_voice_state.cache_info().currsize == 0)
        _check_cycle("tiny-voca", tiny_voca_speech_service.is_tiny_voca_loaded, tiny_voca_speech_service.load_tiny_voca,
                     tiny_voca_speech_service.release_tiny_voca)
    finally:
        (pocket_speech_service._load_pocket, pocket_english_speech_service._load_model,
         pocket_english_speech_service._load_voice_state, tiny_voca_speech_service._load_tiny_voca) = saved


def test_velvet_ben3_molmo3_and_whisper_are_loaded_and_released_from_the_dictionary_that_holds_them():
    saved = (velvet_speech_service._load_speaker, background_removal_service._load_ben3, pointing_service._load_molmo3,
             transcription_service.load_model)
    held_dict_list = [velvet_speech_service._loaded, background_removal_service._loaded, pointing_service._loaded,
                      transcription_service._model_cache]
    velvet_speech_service._load_speaker = lambda: velvet_speech_service._loaded.setdefault("speaker",
                                                                                           (object(), _StandInNumberReader()))
    background_removal_service._load_ben3 = lambda device: background_removal_service._loaded.setdefault(device, object())
    pointing_service._load_molmo3 = lambda: pointing_service._loaded.setdefault("molmo3", object())
    transcription_service.load_model = lambda: transcription_service._model_cache.setdefault("model", object())
    try:
        _check_cycle("velvet", velvet_speech_service.is_velvet_loaded, velvet_speech_service.load_velvet,
                     velvet_speech_service.release_velvet)
        _check_cycle("ben3", background_removal_service.is_ben3_loaded,
                     functools.partial(background_removal_service.load_ben3, device="cpu"),
                     background_removal_service.release_ben3)
        _check_cycle("molmo3", pointing_service.is_molmo3_loaded, pointing_service.load_molmo3, pointing_service.release_molmo3)
        _check_cycle("whisper", transcription_service.is_whisper_loaded, transcription_service.load_whisper,
                     transcription_service.release_whisper)
    finally:
        (velvet_speech_service._load_speaker, background_removal_service._load_ben3, pointing_service._load_molmo3,
         transcription_service.load_model) = saved
        for held_dict in held_dict_list:
            held_dict.clear()


class _StandInNumberReader:
    """Stands in for VelvetVoice's number reader, and counts how often it was closed; prints `closed` when it is."""

    def __init__(self) -> None:
        self.close_count = 0

    def close(self) -> None:
        self.close_count += 1
        print("closed", flush=True)


# a program that loads VelvetVoice with a stand-in number reader and ends the normal way
_EXIT_PROBE = """
from services import velvet_speech_service

class StandInNumberReader:
    def close(self):
        print("closed", flush=True)

velvet_speech_service._loaded["speaker"] = (object(), StandInNumberReader())
print("exiting", flush=True)
"""


def test_a_velvet_release_closes_its_number_reader_defect():
    # defect: a release dropped VelvetVoice's number reader without closing it, so its llama.cpp model kept its memory
    # fix: a release closes the number reader before it lets it go
    number_reader = _StandInNumberReader()
    velvet_speech_service._loaded["speaker"] = (object(), number_reader)
    counter = _MemoryCounter()
    try:
        velvet_speech_service.release_velvet()
    finally:
        counter.restore()
        velvet_speech_service._loaded.clear()
    harness.check("a release closes the number reader once", number_reader.close_count == 1, str(number_reader.close_count))


def test_velvet_closes_its_number_reader_when_the_program_exits_defect():
    # defect: Python quit with "Python wurde unerwartet beendet" at every exit after VelvetVoice spoke: llama.cpp stops the
    #   program when its graphics memory is still held at exit, and the number reader was never closed
    # fix: the program closes the number reader when it exits
    child_environment = {**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)}
    result = subprocess.run([sys.executable, "-c", _EXIT_PROBE],
                            env=child_environment,
                            capture_output=True,
                            text=True,
                            timeout=120,
                            check=False)
    harness.check("the program exits cleanly", result.returncode == 0, result.stderr[-2000:])
    harness.check("the number reader is closed after the program's last line", result.stdout.split() == ["exiting", "closed"],
                  result.stdout)


class _StandInProcess:
    """A child process that is running until it is told to end."""

    def __init__(self) -> None:
        self.is_running = True

    def poll(self) -> int | None:
        return None if self.is_running else 0

    def terminate(self) -> None:
        self.is_running = False

    def wait(self,
             timeout: float) -> int:
        return 0


def test_the_zonos3_server_counts_as_in_memory_while_its_process_runs_and_a_release_ends_it():
    saved = zonos3_speech_service._running_server
    process = _StandInProcess()
    zonos3_speech_service._running_server = zonos3_speech_service._RunningServer(process=process, port=1, ready_line="")
    counter = _MemoryCounter()
    try:
        harness.check("a running server is in memory", zonos3_speech_service.is_zonos3_loaded() is True)
        zonos3_speech_service.release_zonos3()
        harness.check("a release ends the server's process and forgets it",
                      process.is_running is False and zonos3_speech_service._running_server is None)
        harness.check("a model with no server is not in memory", zonos3_speech_service.is_zonos3_loaded() is False)
        zonos3_speech_service.release_zonos3()
        harness.check("a second release changes nothing and does not fail", zonos3_speech_service.is_zonos3_loaded() is False)
    finally:
        counter.restore()
        zonos3_speech_service._running_server = saved


def test_a_pinned_image_model_stays_in_memory_when_another_is_loaded_and_a_release_by_name_frees_only_that_one():
    saved_loaded = dict(image_generation_service._loaded)
    image_generation_service._loaded.clear()
    image_generation_service._pinned_name_set.clear()
    counter = _MemoryCounter()
    try:
        image_generation_service._loaded[("klein", "cpu")] = object()
        image_generation_service._loaded[("zimage", "cpu")] = object()
        harness.check("a model is in memory when a pipeline of it is held",
                      image_generation_service.is_image_model_loaded(name="klein") is True
                      and image_generation_service.is_image_model_loaded(name="sdxs") is False)
        image_generation_service.keep_image_model(name="klein")
        image_generation_service._release_unpinned_image_models()
        harness.check("only the model that is not pinned is freed when another is loaded",
                      list(image_generation_service._loaded) == [("klein", "cpu")], str(image_generation_service._loaded))
        harness.check("that release handed memory back", counter.count == 1, str(counter.count))
        image_generation_service.release_image_model(name="zimage")
        harness.check("a release of a model that is not held changes nothing",
                      list(image_generation_service._loaded) == [("klein", "cpu")])
        image_generation_service.release_image_model(name="klein")
        harness.check("a release by name frees the pinned model and forgets its pin",
                      image_generation_service._loaded == {} and "klein" not in image_generation_service._pinned_name_set)
        image_generation_service._loaded[("klein", "cpu")] = object()
        image_generation_service._loaded[("zimage", "cpu")] = object()
        image_generation_service.keep_image_model(name="klein")
        image_generation_service.release_image_model()
        harness.check("a release with no name frees every model and forgets every pin",
                      image_generation_service._loaded == {} and not image_generation_service._pinned_name_set)
    finally:
        counter.restore()
        image_generation_service._loaded.clear()
        image_generation_service._loaded.update(saved_loaded)
        image_generation_service._pinned_name_set.clear()


def test_handing_memory_back_collects_garbage_and_never_imports_torch_to_do_it():
    # a release of a small voice must not pay seconds to import torch only to empty a cache it never filled
    saved = sys.modules.pop("torch", None)
    try:
        memory_release_service.release_unused_memory()
        harness.check("torch is not imported by a release", "torch" not in sys.modules)
    finally:
        if saved is not None:
            sys.modules["torch"] = saved
