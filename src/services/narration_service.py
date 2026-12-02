"""Phase 3: speak every animation of the script and lay each scene's animations on a timeline measured from the audio itself."""

from __future__ import annotations

import math
import shutil
from pathlib import Path

import numpy as np
import scipy.signal
import soundfile

import config
from models.narration_pace import NarrationPaceSettings
from models.scene_speaker_spec import SceneSpeakerSpec
from services import chatterbox_speech_service
from services import tts_service
from utils import spoken_term_utils

AUDIO_DIR_NAME = "03_audio"                                   # one folder per scene: animation WAVs and the scene's WAV
SCENE_AUDIO_FILE = "scene.wav"                                # a scene's animations with their gaps and tail, end to end
TERM_PAUSE_S = 0.8                                            # the hush before a new term: 0.45 s was heard as no pause


def _read_wav(path: Path) -> tuple[np.ndarray, int]:
    samples, sample_rate = soundfile.read(path, dtype="float32")
    if samples.ndim > 1:
        samples = samples.mean(axis=1)

    return samples, int(sample_rate)


def _to_rate(samples: np.ndarray,
             from_rate: int,
             to_rate: int) -> np.ndarray:
    """Give me the samples resampled to `to_rate`. Voices of one language record at different rates (Thorsten 22050 Hz,
    Kerstin 16000 Hz), and an animation or a scene joins pieces of several voices."""

    if from_rate == to_rate or not len(samples):
        return samples
    common = math.gcd(from_rate, to_rate)

    return scipy.signal.resample_poly(samples, to_rate // common, from_rate // common).astype(np.float32)


def _speak_piece(text: str,
                 language: str,
                 mood: str,
                 voice: str | None,
                 sample_rate: int) -> np.ndarray:
    """Give me the samples of one piece of an animation spoken at `sample_rate`; none for an empty piece."""

    if not text:
        return np.zeros(0, dtype=np.float32)
    samples, piece_rate = _read_wav(tts_service.speak_animation(text=text, language=language, mood=mood, voice=voice))

    return _to_rate(samples=samples, from_rate=piece_rate, to_rate=sample_rate)


def _write_animation_audio(animation: dict,
                      language: str,
                      voice: str | None,
                      animation_path: Path) -> None:
    """Write the animation's WAV: its text spoken in one piece, or, when it marks a `term`, the words before the term, a
    pause, the term with its effect and the words after it, joined end to end."""

    mood = animation.get("mood") or "calm"
    pieces = spoken_term_utils.split_at_term(text=animation["text"], term=str(animation.get("term") or ""))
    if pieces is None:
        cached = tts_service.speak_animation(text=animation["text"], language=language, mood=mood, voice=voice)
        shutil.copyfile(cached, animation_path)
        return

    # 1. the words before the term in the animation's voice, slowing at their end; the term in the term voice, through the
    #    effect; the words after it in the animation's voice
    #    the animation is written at its own voice's rate; the term voice may record at another rate and is resampled to it
    term_voice = tts_service.find_term_voice(language=language, voice=voice)
    term_samples, term_rate = _read_wav(tts_service.speak_term(text=pieces.term, language=language, mood=mood,
                                                               voice=term_voice))
    rate = (soundfile.info(tts_service.speak_animation(text=pieces.lead_in or pieces.rest, language=language, mood=mood,
                                                  voice=voice)).samplerate
            if pieces.lead_in or pieces.rest else term_rate)
    term_samples = _to_rate(samples=term_samples, from_rate=term_rate, to_rate=rate)
    lead_in_samples = np.zeros(0, dtype=np.float32)
    if pieces.lead_in:
        lead_in_samples, lead_in_rate = _read_wav(tts_service.speak_lead_in(text=pieces.lead_in, language=language,
                                                                            mood=mood, voice=voice))
        lead_in_samples = _to_rate(samples=lead_in_samples, from_rate=lead_in_rate, to_rate=rate)
    rest_samples = _speak_piece(text=pieces.rest, language=language, mood=mood, voice=voice, sample_rate=rate)

    # 2. the pieces end to end, the pause only after words, so the animation lasts exactly their joined length
    pause_length = int(round(TERM_PAUSE_S * rate)) if pieces.lead_in else 0
    pause_samples = np.zeros(pause_length, dtype=np.float32)
    joined_samples = np.concatenate([lead_in_samples, pause_samples, term_samples, rest_samples])
    soundfile.write(animation_path, joined_samples, rate, subtype="PCM_16")


def build_pace(language: str) -> NarrationPaceSettings:
    """Give me the voice's pace and the pauses for a language, as the script's length is estimated with."""

    narration = config.settings.narration

    return NarrationPaceSettings(chars_per_second=narration.chars_per_second[language], animation_gap_s=narration.animation_gap_s,
                         tail_s=narration.tail_s)


def _apply_gain_and_repeat(samples: np.ndarray,
                           rate: int,
                           repeat: int,
                           gain_db: float) -> np.ndarray:
    """Give me the animation raised by `gain_db`, its peaks rounded off softly so it never clips (the quiet and middle parts
    keep the whole gain, which a plain cap on the peak would take back), and said `repeat` times, with the setting's
    repeat pause between the sayings."""

    louder = samples * (10 ** (gain_db / 20)) if gain_db else samples
    if gain_db:
        louder = np.tanh(louder)
    louder = louder.astype(np.float32)
    if repeat <= 1:
        return louder
    pause = np.zeros(int(round(config.settings.narration.repeat_gap_s * rate)), dtype=np.float32)
    joined = [louder]
    for _ in range(repeat - 1):
        joined += [pause, louder]

    return np.concatenate(joined)


def _find_speech_span(samples: np.ndarray, rate: int) -> tuple[float, float]:
    """Give me the second the first word begins and the second the last one ends, in one animation's samples."""

    if not len(samples):
        return 0.0, 0.0
    loud = np.abs(samples) > max(0.01, 0.06 * float(np.max(np.abs(samples))))
    if not loud.any():
        return 0.0, len(samples) / rate
    positions = np.flatnonzero(loud)

    return positions[0] / rate, positions[-1] / rate


def narrate_scene(scene: dict,
                  language: str,
                  output_root: Path,
                  speakers: SceneSpeakerSpec | None = None,
                  lead_in_s: float = 0.0) -> dict:
    """Give me the scene's timing: every animation's measured start and end, and the scene's length, with its WAV written.
    Each animation is said in its speaker's voice from `speakers.voices` and in its speaker's language from
    `speakers.languages` (the scene's `language` when it names none); the narrator's when it names none. `lead_in_s` of
    silence come before the first animation (the video's first scene); an animation that ends on a question is followed by the
    longer question pause, so its answer is heard apart."""

    speakers = speakers or SceneSpeakerSpec()
    slug, animations = scene["id"], scene["animations"]
    narration = config.settings.narration
    scene_dir = output_root / AUDIO_DIR_NAME / slug
    scene_dir.mkdir(parents=True, exist_ok=True)
    pieces, timed_animations, cursor = [], [], lead_in_s
    # every scene is at the narrator's rate, whoever speaks first: a scene that opened on a character's line took that
    # voice's 16000 Hz, and the video could not be joined with the other scenes at 22050 Hz
    narrator_voice = speakers.voices.get("narrator")
    rate = soundfile.info(tts_service.speak_animation(text=animations[0]["text"], language=language,
                                                 voice=narrator_voice)).samplerate
    gap_s = narration.animation_gap_s
    for index, animation in enumerate(animations, start=1):
        speaker = animation.get("speaker") or "narrator"
        animation_path = scene_dir / f"animation-{index:02d}.wav"
        animation_language = speakers.languages.get(speaker, language)
        _write_animation_audio(animation=animation, language=animation_language, voice=speakers.voices.get(speaker),
                          animation_path=animation_path)
        samples, sample_rate = _read_wav(animation_path)
        # a character's voice may record at another rate than the narrator's: its animation is brought to the scene's rate
        if sample_rate != rate:
            samples = _to_rate(samples=samples, from_rate=sample_rate, to_rate=rate)
            soundfile.write(animation_path, samples, rate, subtype="PCM_16")
        repeat = max(1, int(animation.get("repeat") or 1))
        if animation_language != language or repeat > 1:
            samples = _apply_gain_and_repeat(samples=samples, rate=rate, repeat=repeat,
                                             gain_db=narration.foreign_line_gain_db if animation_language != language
                                             else 0.0)
            soundfile.write(animation_path, samples, rate, subtype="PCM_16")
        # an animation's hold is quiet after its words, inside the animation, so what it wrote stands on the screen for the viewer
        # to take in before the next step starts (the owner: "human need time to process steps ... slow a bit after it")
        hold_s = min(3.0, max(0.0, float(animation.get("hold") or 0.0)))
        if hold_s:
            samples = np.concatenate([samples, np.zeros(int(round(hold_s * rate)), dtype=np.float32)])
            soundfile.write(animation_path, samples, rate, subtype="PCM_16")
        if index == 1 and lead_in_s:
            pieces.append(np.zeros(int(round(lead_in_s * rate)), dtype=np.float32))
        if index > 1:
            pieces.append(np.zeros(int(round(gap_s * rate)), dtype=np.float32))
            cursor += gap_s
        gap_s = narration.question_gap_s if animation["text"].rstrip().endswith("?") else narration.animation_gap_s
        seconds = len(samples) / rate
        # where the first word is heard and where the last word ends, so a bubble, a camera move or a mouth can land with
        # the voice, not with the quiet around it
        speech_from, speech_to = _find_speech_span(samples=samples, rate=rate) if animation["text"].strip() else (0.0, seconds)
        timed_animations.append({"index": index, "start": round(cursor, 3), "end": round(cursor + seconds, 3),
                            "speechStart": round(cursor + speech_from, 3), "speechEnd": round(cursor + speech_to, 3),
                            "seconds": round(seconds, 3), "words": len(animation["text"].split()),
                            "text": animation["text"], "cue": animation["cue"], "speaker": speaker,
                            "audio": animation_path.relative_to(output_root).as_posix()})
        pieces.append(samples)
        cursor += seconds
    pieces.append(np.zeros(int(round(narration.tail_s * rate)), dtype=np.float32))
    scene_samples = np.concatenate(pieces)
    scene_path = scene_dir / SCENE_AUDIO_FILE
    soundfile.write(scene_path, scene_samples, rate, subtype="PCM_16")
    duration = len(scene_samples) / rate                      # the scene lasts exactly as long as its audio

    # forward slashes in every audio path: a run spoken on a Windows machine is assembled on a Mac, which reads
    # "03_audio\s01\scene.wav" as one file name
    return {"slug": slug, "duration": round(duration, 3), "sampleRate": rate,
            "audio": scene_path.relative_to(output_root).as_posix(), "animations": timed_animations}


def narrate_script(script: dict,
                   language: str,
                   output_root: Path,
                   face_voice: str = "",
                   face_looks: dict[str, dict[str, str]] | None = None) -> dict:
    """Give me phase 3's file: every scene's timing, in script order, and the narration's total length. The narrator
    speaks with the presenter face's own voice `face_voice` when the narration is English and its engine takes it, and
    a character shown by a face of `face_looks` speaks in that face's voice or kind of voice."""

    characters = script.get("characters") or []
    speaker_voices = tts_service.find_speaker_voices(characters=characters, language=language, face_voice=face_voice,
                                                     face_looks=face_looks)
    speaker_languages = tts_service.find_speaker_languages(characters=characters, language=language)
    # the video's first word comes after a short silence, not with its first frame
    lead_in_s = config.settings.narration.lead_in_s
    speakers = SceneSpeakerSpec(voices=speaker_voices, languages=speaker_languages)
    scenes = [narrate_scene(scene, language, output_root, speakers, lead_in_s=lead_in_s if number == 0 else 0.0)
              for number, scene in enumerate(script["scenes"])]
    # the rest of the run draws scenes and speaks nothing, so a voice that holds GPU memory lets it go
    chatterbox_speech_service.release_chatterbox()
    total = round(sum(scene["duration"] for scene in scenes), 3)

    return {"schemaVersion": 1, "language": language, "totalSeconds": total, "scenes": scenes}
