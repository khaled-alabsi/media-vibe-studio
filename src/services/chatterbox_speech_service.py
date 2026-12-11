"""Speak an animation with Chatterbox Multilingual (MIT), in its own voice or in a voice it copies from a reference clip."""

from __future__ import annotations

import difflib
import importlib
import subprocess
import tempfile
import time
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import numpy as np
import soundfile

from services import memory_release_service
from services import models_folder_service
from services import pocket_english_speech_service

FRAME_S = 0.05                  # the sound is judged in frames of 50 ms
LOUD_RMS = 0.02                 # a frame louder than this holds speech
LONG_PAUSE_S = 0.6              # a pause longer than this inside an animation is Chatterbox's own, not the text's
KEPT_PAUSE_S = 0.4              # what such a pause is shortened to
STRAY_SOUND_S = 0.5             # sound this short after a long pause at the end is a breath or a click, not a word
TAIL_S = 0.1                    # silence kept after the last word has faded out
FADED_RMS = 0.004               # a frame quieter than this is silence: a last word's soft end lasts until here
MAX_FADE_S = 0.6                # the longest soft end kept after the last loud frame
END_CHECK_S = 0.02              # the last stretch of a spoken line, judged for a cut word
CUT_END_PEAK = 0.05             # a line whose last stretch peaks above this was stopped mid-word
SPEAK_TRIES = 3                 # how often a line cut mid-word, or with made-up words, is spoken again
SHORT_LINE_WORDS = 3            # a line of this many words or fewer gets SHORT_LINE_TRIES: it adds words most often
SHORT_LINE_TRIES = 6
# a line's tries stop once this many seconds have gone, and the best try so far is kept: on a small card a short line
# that runs on past its words takes about 80 s a try, so six such tries passed the 600 s a speech request may take, and a
# whole video's voice failed on one line
SPEAK_TIME_LIMIT_S = 240
read_clock = time.monotonic     # the tests give their own clock
WORD_MAX_S = 0.6                # a line longer than LINE_EXTRA_S plus this per word holds words its text does not have
LINE_EXTRA_S = 1.0
READER_MODEL = "small"          # the Whisper model that reads each spoken line back (multilingual, about 0.5 GB)
READER_RATE = 16000             # Whisper hears 16 kHz sound
FIGURE_SIGNS = "$€£¥%"          # signs Whisper writes for a word a script spells out ("dollars", "percent")
WORD_CHANGE_LETTERS = 3         # letters added, lost or swapped in one place that make a word the text does not have:
                                # "Goodnight. Day." adds "day" (3); a misheard name, "Kiki" for "Kicky", changes 1
UNSPACED_LANGUAGES = ("zh", "ja")  # words are not split by spaces, so the length of such a line is not judged
FADE_OUT_S = 0.015              # every line ends on this fade, so a cut never clicks
CHATTERBOX_CACHE_NAME = "models--ResembleAI--chatterbox"  # the model cache's folder for Chatterbox's weights
MULTILINGUAL_CORE_FILES = ("ve.pt", "s3gen.pt", "conds.pt")  # files every Multilingual version reads; its t3 file's
                                                             # name changes between versions, so from_local names it
ENGLISH_CORE_FILES = ("ve.safetensors", "t3_cfg.safetensors",  # the files Chatterbox's English model reads
                      "s3gen.safetensors", "tokenizer.json", "conds.pt")


class DeliverySettings(NamedTuple):
    """How Chatterbox speaks: `exaggeration` (higher is livelier) and `cfg_weight` (lower follows the voice's own pace)."""

    exaggeration: float
    cfg_weight: float


def _find_loud_runs(samples: np.ndarray,
                    frame: int) -> list[tuple[int, int]]:
    """Give me each stretch of speech as (first frame, frame after the last)."""

    frame_count = len(samples) // frame
    run_list, start = [], None
    for index in range(frame_count):
        is_loud = float(np.sqrt(np.mean(samples[index * frame:(index + 1) * frame] ** 2))) > LOUD_RMS
        if is_loud and start is None:
            start = index
        elif not is_loud and start is not None:
            run_list.append((start, index))
            start = None
    if start is not None:
        run_list.append((start, frame_count))

    return run_list


def remove_long_pauses(samples: np.ndarray,
                       sample_rate: int) -> np.ndarray:
    """Give me the speech with Chatterbox's long pauses shortened and a stray sound after the last word dropped: an animation
    of 7 s of speech came out 20.6 s long, with long silences and one click 9 s after its last word."""

    frame = int(FRAME_S * sample_rate)
    run_list = _find_loud_runs(samples=samples, frame=frame)
    if not run_list:
        return samples
    long_pause_frames = LONG_PAUSE_S / FRAME_S
    # 1. a short last sound after a long pause is dropped, as often as one follows another
    while (len(run_list) > 1 and run_list[-1][1] - run_list[-1][0] <= STRAY_SOUND_S / FRAME_S
           and run_list[-1][0] - run_list[-2][1] > long_pause_frames):
        run_list.pop()

    # 2. the speech is joined again, each long pause shortened to KEPT_PAUSE_S
    kept_pause = np.zeros(int(KEPT_PAUSE_S * sample_rate), dtype=samples.dtype)
    piece_list = [samples[:run_list[0][1] * frame]]
    for previous, current in zip(run_list, run_list[1:]):
        is_long_pause = current[0] - previous[1] > long_pause_frames
        piece_list.append(kept_pause if is_long_pause else samples[previous[1] * frame:current[0] * frame])
        piece_list.append(samples[current[0] * frame:current[1] * frame])
    # 3. the last word keeps its soft end (the "t" of "night", a falling "now?"): sound below the loud level still
    #    goes on until it fades to silence, then TAIL_S more; keeping only TAIL_S cut every line's last sound off
    fade_end = run_list[-1][1] * frame
    fade_limit = min(len(samples), fade_end + int(MAX_FADE_S * sample_rate))
    while (fade_end + frame <= fade_limit
           and float(np.sqrt(np.mean(samples[fade_end:fade_end + frame] ** 2))) > FADED_RMS):
        fade_end += frame
    tail_end = min(len(samples), fade_end + int(TAIL_S * sample_rate))
    piece_list.append(samples[run_list[-1][1] * frame:tail_end])

    return np.concatenate(piece_list)


def measure_end_peak(samples: np.ndarray,
                     sample_rate: int) -> float:
    """Give me the loudest sample of the line's last END_CHECK_S: near 0 when it ends in silence, high when cut
    mid-word."""

    tail = samples[-max(1, int(END_CHECK_S * sample_rate)):]

    return float(np.abs(tail).max()) if tail.size else 0.0


def is_longer_than_its_words(samples: np.ndarray,
                             sample_rate: int,
                             text: str,
                             language: str) -> bool:
    """Is the spoken line so much longer than its text that Chatterbox added words of its own?"""

    if language in UNSPACED_LANGUAGES:
        return False
    word_count = len(text.split())

    return len(samples) / sample_rate > LINE_EXTRA_S + WORD_MAX_S * word_count


def apply_fade_out_to_end(samples: np.ndarray,
                          sample_rate: int) -> np.ndarray:
    """Give me the line with its last FADE_OUT_S faded to silence, so a line that still ends loud does not click."""

    fade = min(len(samples), int(FADE_OUT_S * sample_rate))
    faded = samples.copy()
    faded[len(faded) - fade:] *= np.linspace(1.0, 0.0, fade, dtype=faded.dtype)

    return faded


def apply_speech_speed(samples: np.ndarray,
                   sample_rate: int,
                   speed: float) -> np.ndarray:
    """Give me the speech played at `speed` (0.9 is 10% slower) with its pitch kept, through FFmpeg's atempo filter:
    librosa's phase vocoder smeared a Turkish narration into an echo, as if recorded in a hall."""

    with tempfile.TemporaryDirectory() as folder:
        source, target = Path(folder) / "in.wav", Path(folder) / "out.wav"
        soundfile.write(source, samples, sample_rate)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-filter:a", f"atempo={speed}", str(target)],
                       check=True)
        stretched, _ = soundfile.read(target, dtype="float32")

    return stretched


def _find_device(torch) -> str:
    """Give me where Chatterbox runs: an NVIDIA card (CUDA) when there is one, else Apple's GPU, else the CPU."""

    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"

    return "cpu"


def _find_cached_chatterbox_folder(cache_folder_list: list[Path],
                                   file_list: tuple[str, ...]) -> Path | None:
    """Give me the newest downloaded copy of Chatterbox that holds every file of `file_list`, from the first of the model
    caches `cache_folder_list` that has one, or None."""

    for cache_folder in cache_folder_list:
        snapshot_list = sorted((cache_folder / CHATTERBOX_CACHE_NAME / "snapshots").glob("*"),
                               key=lambda folder: folder.stat().st_mtime, reverse=True)
        complete_list = [folder for folder in snapshot_list
                         if all((folder / file_name).is_file() for file_name in file_list)]
        if complete_list:
            return complete_list[0]

    return None


def _load_chatterbox_from(model_class,
                          device: str,
                          cache_folder_list: list[Path],
                          file_list: tuple[str, ...]):
    """Give me Chatterbox from the copy already on disk, and download it only when no copy holds every file."""

    cached_folder = _find_cached_chatterbox_folder(cache_folder_list=cache_folder_list, file_list=file_list)
    if cached_folder is not None:
        try:
            return model_class.from_local(ckpt_dir=cached_folder, device=device)
        except FileNotFoundError:
            # this version of Chatterbox reads a file the cached copy lacks (a newer weights file): download it below
            pass

    return model_class.from_pretrained(device=device)


@lru_cache(maxsize=2)
def _load_chatterbox(is_english_model: bool):
    # imported here, against the rule of imports at the top: importing Chatterbox and torch takes about 8 s, and every
    # run and test that speaks with Kokoro or Piper imports this module and would pay it for nothing
    torch = importlib.import_module("torch")
    if is_english_model:
        model_class = importlib.import_module("chatterbox.tts").ChatterboxTTS
        file_list = ENGLISH_CORE_FILES
    else:
        model_class = importlib.import_module("chatterbox.mtl_tts").ChatterboxMultilingualTTS
        file_list = MULTILINGUAL_CORE_FILES

    return _load_chatterbox_from(model_class=model_class,
                                 device=_find_device(torch=torch),
                                 cache_folder_list=models_folder_service.list_hub_cache_dirs(),
                                 file_list=file_list)


@lru_cache(maxsize=1)
def _load_line_reader():
    # imported here for the same reason as Chatterbox: only a run that speaks with Chatterbox needs Whisper
    faster_whisper = importlib.import_module("faster_whisper")
    reader = faster_whisper.WhisperModel(READER_MODEL, device="cpu", compute_type="int8")
    # a script writes numbers in words, and Whisper wrote "one hundred and fifteen point eight billion dollars" as
    # "$115.8 billion", a right line read as wrong; with every token that holds a figure or a currency sign blocked,
    # it spells numbers out too (-1 keeps Whisper's own blocked tokens)
    tokenizer = reader.hf_tokenizer
    figure_token_list = [token_id for token_id in range(tokenizer.get_vocab_size())
                         if any(character.isdigit() or character in FIGURE_SIGNS
                                for character in tokenizer.decode([token_id]))]
    reader.suppress_token_list = [-1, *figure_token_list]

    return reader


def read_back_line(samples: np.ndarray,
                   sample_rate: int,
                   language: str) -> str:
    """Give me the words Whisper hears in a spoken line."""

    sample_position_array = np.arange(0, len(samples), sample_rate / READER_RATE)
    samples_16k = np.interp(sample_position_array, np.arange(len(samples)), samples).astype(np.float32)
    reader = _load_line_reader()
    segment_list, _ = reader.transcribe(samples_16k, language=language, suppress_tokens=reader.suppress_token_list)

    return " ".join(segment.text.strip() for segment in segment_list)


def has_its_script_words(heard: str,
                         text: str) -> bool:
    """Does the line say the words of its text, with none added or lost? Letters alone are compared, so "Good night"
    heard as "Goodnight" passes and "Goodnight. Day." does not."""

    text_letters = "".join(character for character in text.lower() if character.isalnum())
    heard_letters = "".join(character for character in heard.lower() if character.isalnum())
    opcode_list = difflib.SequenceMatcher(a=text_letters, b=heard_letters, autojunk=False).get_opcodes()
    change_size_list = [max(text_end - text_start, heard_end - heard_start)
                        for kind, text_start, text_end, heard_start, heard_end in opcode_list if kind != "equal"]

    return all(change_size < WORD_CHANGE_LETTERS for change_size in change_size_list)


def release_chatterbox() -> None:
    """Free the memory Chatterbox holds once a run's narration is spoken: a run kept 3.5 GB for the half hour it then
    spent drawing scenes, while another project waited to load its language model."""

    _load_line_reader.cache_clear()
    if _load_chatterbox.cache_info().currsize == 0:  # neither the Multilingual nor the English model is loaded
        return
    _load_chatterbox.cache_clear()
    memory_release_service.release_unused_memory()


def is_chatterbox_loaded() -> bool:
    """Is Chatterbox, its Multilingual or its English model, in memory?"""

    return _load_chatterbox.cache_info().currsize > 0


def load_chatterbox() -> None:
    """Load Chatterbox's Multilingual model into memory now, so the next line starts at once."""

    _load_chatterbox(is_english_model=False)


def speak_chatterbox(text: str,
                     reference_clip: Path | None,
                     speed: float,
                     language: str,
                     delivery: DeliverySettings,
                     is_english_model: bool = False) -> tuple[np.ndarray, int]:
    """Give me the animation spoken in `language`, in the voice of `reference_clip` (Chatterbox's own voice when None), with
    the `delivery` set; `is_english_model` speaks it with Chatterbox's English model instead of the Multilingual one."""

    model = _load_chatterbox(is_english_model=is_english_model)
    audio_prompt_path = str(reference_clip) if reference_clip else None
    # the English model speaks only English and takes no language
    language_argument_dict = {} if is_english_model else {"language_id": language}
    # Chatterbox sometimes stops while a word still sounds (a news video's "Good night." ended at full volume), and
    # after a short line it sometimes goes on with words of its own ("Thank you." became "Thank you, and sad days often
    # end here."). Words added inside the right length ("Thank you, Kicky." as "Thank you, Kiki. Well, thank you." in
    # 2.6 s) are heard only by reading the line back. Such a line is spoken again: a try that says its words animations one
    # that does not, then a try of the right length animations one too long, then the quietest ending wins.
    is_short_line = language not in UNSPACED_LANGUAGES and len(text.split()) <= SHORT_LINE_WORDS
    try_count = SHORT_LINE_TRIES if is_short_line else SPEAK_TRIES
    # an English line is spoken and judged with its numbers in words: given digits, Chatterbox said "72.6" as "seventy
    # two six", "202.2" as "twenty two two" and "48" as "four eight"; and Whisper writes a number in words, so against
    # "72.6" a right line failed every try
    checked_text = pocket_english_speech_service.build_spoken_text(text=text) if language == "en" else text
    best_samples, best_rank = None, None
    started = read_clock()
    for _ in range(try_count):
        wav = model.generate(checked_text, audio_prompt_path=audio_prompt_path, exaggeration=delivery.exaggeration,
                             cfg_weight=delivery.cfg_weight, **language_argument_dict)
        samples = remove_long_pauses(samples=wav.squeeze(0).cpu().numpy().astype(np.float32),
                                     sample_rate=int(model.sr))
        end_peak = measure_end_peak(samples=samples, sample_rate=int(model.sr))
        is_too_long = is_longer_than_its_words(samples=samples, sample_rate=int(model.sr), text=checked_text,
                                               language=language)
        heard = read_back_line(samples=samples, sample_rate=int(model.sr), language=language)
        has_wrong_words = not has_its_script_words(heard=heard, text=checked_text)
        rank = (has_wrong_words, is_too_long, len(samples) if is_too_long else end_peak)
        if best_rank is None or rank < best_rank:
            best_samples, best_rank = samples, rank
        if not has_wrong_words and not is_too_long and end_peak <= CUT_END_PEAK:
            break
        if read_clock() - started >= SPEAK_TIME_LIMIT_S:
            break
    samples = apply_fade_out_to_end(samples=best_samples, sample_rate=int(model.sr))
    # Chatterbox has no pace setting, so a speed other than 1 stretches the spoken sound: 0.9 plays it 10% slower
    if speed != 1.0:
        samples = apply_speech_speed(samples=samples, sample_rate=int(model.sr), speed=speed)

    return samples, int(model.sr)
