"""Phase 3: speak every animation of the script and lay each scene's animations on a timeline measured from the audio itself."""

from __future__ import annotations

import dataclasses
import math
import re
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import numpy as np
import scipy.signal
import soundfile

import config
from models.announcer_scene_target import AnnouncerSceneTargetSpec
from models.narration_pace import NarrationPaceSettings
from models import request_sections
from models import voice_line_check_result
from models.scene_speaker_spec import SceneSpeakerSpec
from models.voice_line_check_result import VoiceCheckRunState
from models.voice_line_check_result import VoiceLineCheckResult
from services import announcer_opening_service
from services import tts_service
from services import voice_line_check_service
from utils import spoken_term_utils

AUDIO_DIR_NAME = "03_audio"                                   # one folder per scene: animation WAVs and the scene's WAV
SCENE_AUDIO_FILE = "scene.wav"                                # a scene's animations with their gaps and tail, end to end
TERM_PAUSE_S = 0.8                                            # the hush before a new term: 0.45 s was heard as no pause
# a line the voice skipped or garbled is spoken again at this share of the language's pace, the second time slower and
# the third faster: a voice that answers one request with one sound (Kokoro, Piper) would repeat its mistake, and another
# pace is another sound for every voice
RESPEAK_SPEED_FACTOR_LIST = (0.95, 1.05)
PLAIN_MOOD = "neutral"                                        # the mood that asks the voice for none
EXCLAMATION_BESIDE_QUESTION = re.compile(r"!+\?|\?!+")        # "What?!" stays a question
MOOD_SEGMENT_GAP_S = 0.15                                    # the pause where a mood tag changes the mood inside one animation
MAX_SILENT_S = 15.0                                           # the longest an animation with no words can stay silent
RECORDING_PREFIX = "resource:"                                # an animation's `recording`: a cut of the request's own file
MAX_RECORDING_S = 20.0                                        # the longest cut of a real voice one animation plays
RECORDING_LOUDNESS_FILTER = "loudnorm=I=-18:TP=-1.5:LRA=11"   # brings an interview's level near the narrator's
# a cut of a real recording fades in, and after its last chosen word the person goes on talking while the sound fades
# out under the next line: a cut that stopped at the last word was heard as a hard cut (the owner: "there is a hard cut
# off always ... we let it talk and we reduce the sound")
RECORDING_FADE_IN_S = 0.25
RECORDING_TAIL_S = 3.0                                        # how long the person goes on after the chosen words
RECORDING_END_TAIL_HOLD_S = 1.5                             # when those words end the scene, he speaks on at full sound this long, then fades
RECORDING_TIMEOUT_S = 120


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


def _write_recording_audio(recording: str,
                           output_root: Path,
                           animation_path: Path) -> np.ndarray:
    """Write the animation's WAV as the cut of the request's sound or video file that `recording` names
    (`resource:<file>@<from>-<to>`), at the narrator's loudness, so the real person's own voice plays in place of a
    spoken line. Give me what the person says after it, `RECORDING_TAIL_S` long and not yet faded, to lay under what follows."""

    name, span = recording[len(RECORDING_PREFIX):].rsplit("@", 1)
    start_text, end_text = span.split("-", 1)
    start_s, end_s = float(start_text), float(end_text)
    source = output_root / request_sections.RUN_RESOURCES_DIR / name
    if not source.is_file():
        raise ValueError(f"the recording `{recording}` names no file of the request's resources ({source.name} is missing)")
    length_fault = find_recording_length_fault(recording=recording)
    if length_fault:
        raise ValueError(length_fault)
    # 1. The chosen words and what follows them, in one cut, so both have one loudness; what follows is faded where it is
    #    laid (`narrate_scene`), since it fades one way under a next line and another way at the scene's end
    cut_s = end_s - start_s
    audio_filter = f"{RECORDING_LOUDNESS_FILTER},afade=t=in:d={RECORDING_FADE_IN_S}"
    whole_path = animation_path.with_name(f"{animation_path.stem}-with-tail.wav")
    arguments = ["ffmpeg", "-v", "error", "-y", "-ss", f"{start_s:.3f}", "-to", f"{end_s + RECORDING_TAIL_S:.3f}",
                 "-i", str(source), "-vn", "-ac", "1", "-af", audio_filter, str(whole_path)]
    completed = subprocess.run(arguments, capture_output=True, text=True, timeout=RECORDING_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg could not cut the recording `{recording}`: {completed.stderr.strip()[:600]}")

    # 2. The animation is the chosen words; what follows is given back to be laid under the next line
    samples, rate = _read_wav(whole_path)
    whole_path.unlink()
    split_at = int(round(cut_s * rate))
    soundfile.write(animation_path, samples[:split_at], rate, subtype="PCM_16")

    return samples[split_at:]


def _speak_piece(text: str,
                 language: str,
                 mood: str,
                 voice: str | None,
                 sample_rate: int,
                 speed_factor: float,
                 personality: str = "",
                 seed: int | None = None) -> np.ndarray:
    """Give me the samples of one piece of an animation spoken at `sample_rate`, in the line's voice take `seed`; none for an
    empty piece."""

    if not text:
        return np.zeros(0, dtype=np.float32)
    samples, piece_rate = _read_wav(tts_service.speak_animation(text=text, language=language, mood=mood, voice=voice,
                                                                speed_factor=speed_factor, personality=personality, seed=seed))

    return _to_rate(samples=samples, from_rate=piece_rate, to_rate=sample_rate)


def _write_mood_segments(segment_list: list[dict],
                         language: str,
                         voice: str | None,
                         animation_path: Path,
                         speed_factor: float,
                         personality: str,
                         seed: int | None = None) -> None:
    """Write the animation's WAV from its mood segments (`{"text", "mood"}` each, the words between two mood tags), each
    spoken in its own mood and the line's voice take `seed`, the next one after a short pause, at the first segment's rate."""

    piece_list, rate = [], None
    for segment in segment_list:
        samples, piece_rate = _read_wav(tts_service.speak_animation(text=segment["text"], language=language,
                                                                    mood=segment["mood"], voice=voice,
                                                                    speed_factor=speed_factor, personality=personality,
                                                                    seed=seed))
        rate = rate or piece_rate
        if piece_list:
            piece_list.append(np.zeros(int(round(MOOD_SEGMENT_GAP_S * rate)), dtype=np.float32))
        piece_list.append(_to_rate(samples=samples, from_rate=piece_rate, to_rate=rate))
    soundfile.write(animation_path, np.concatenate(piece_list), rate, subtype="PCM_16")


def build_voice_text(text: str,
                     mood: str) -> str:
    """Give me the words as the voice gets them: with no exclamation mark in a line of the mood `neutral`, since the voice model
    acts it ("Damn it! It's not fair!" was spoken at 322 Hz by a narrator of 209, at 235 with full stops). The subtitles
    keep the mark."""

    if mood != PLAIN_MOOD:
        return text

    return EXCLAMATION_BESIDE_QUESTION.sub("?", text).replace("!", ".")


def _write_animation_audio(animation: dict,
                      language: str,
                      voice: str | None,
                      animation_path: Path,
                      speed_factor: float = 1.0,
                      personality: str = "") -> None:
    """Write the animation's WAV: its text spoken in one piece, or in the moods of its mood tags, one segment after the
    other, or, when it marks a `term`, the words before the term, a pause, the term with its effect and the words after it,
    joined end to end. `speed_factor` times the voice's pace speaks every piece again at another pace; `personality` is the
    voice personality whose settings speak each mood. The animation's `take` is the voice take every piece in its own voice
    is spoken in (the term, said through its effect, is not), and its `speed` (the project's narrator speed) multiplies
    `speed_factor`."""

    mood = animation.get("mood") or "calm"
    seed = animation.get("take")
    speed_factor = speed_factor * float(animation.get("speed") or 1.0)
    voice_text = build_voice_text(text=animation["text"], mood=mood)
    pieces = spoken_term_utils.split_at_term(text=voice_text, term=str(animation.get("term") or ""))
    if pieces is None and animation.get("moodSegments"):
        _write_mood_segments(segment_list=animation["moodSegments"], language=language, voice=voice,
                             animation_path=animation_path, speed_factor=speed_factor, personality=personality, seed=seed)
        return
    if pieces is None:
        cached = tts_service.speak_animation(text=voice_text, language=language, mood=mood, voice=voice,
                                             speed_factor=speed_factor, personality=personality, seed=seed)
        shutil.copyfile(cached, animation_path)
        return

    # 1. the words before the term in the animation's voice, slowing at their end; the term in the term voice, through the
    #    effect; the words after it in the animation's voice
    #    the animation is written at its own voice's rate; the term voice may record at another rate and is resampled to it
    term_voice = tts_service.find_term_voice(language=language, voice=voice)
    term_samples, term_rate = _read_wav(tts_service.speak_term(text=pieces.term, language=language, mood=mood,
                                                               voice=term_voice, speed_factor=speed_factor,
                                                               personality=personality))
    rate = (soundfile.info(tts_service.speak_animation(text=pieces.lead_in or pieces.rest, language=language, mood=mood,
                                                  voice=voice, speed_factor=speed_factor,
                                                  personality=personality, seed=seed)).samplerate
            if pieces.lead_in or pieces.rest else term_rate)
    term_samples = _to_rate(samples=term_samples, from_rate=term_rate, to_rate=rate)
    lead_in_samples = np.zeros(0, dtype=np.float32)
    if pieces.lead_in:
        lead_in_samples, lead_in_rate = _read_wav(tts_service.speak_lead_in(text=pieces.lead_in, language=language,
                                                                            mood=mood, voice=voice,
                                                                            speed_factor=speed_factor,
                                                                            personality=personality, seed=seed))
        lead_in_samples = _to_rate(samples=lead_in_samples, from_rate=lead_in_rate, to_rate=rate)
    rest_samples = _speak_piece(text=pieces.rest, language=language, mood=mood, voice=voice, sample_rate=rate,
                                speed_factor=speed_factor, personality=personality, seed=seed)

    # 2. the pieces end to end, the pause only after words, so the animation lasts exactly their joined length
    pause_length = int(round(TERM_PAUSE_S * rate)) if pieces.lead_in else 0
    pause_samples = np.zeros(pause_length, dtype=np.float32)
    joined_samples = np.concatenate([lead_in_samples, pause_samples, term_samples, rest_samples])
    soundfile.write(animation_path, joined_samples, rate, subtype="PCM_16")


def _write_checked_animation_audio(animation: dict,
                                   language: str,
                                   voice: str | None,
                                   animation_path: Path,
                                   run_state: VoiceCheckRunState,
                                   personality: str = "") -> VoiceLineCheckResult | None:
    """Write the animation's WAV and, with the voice-line check on, have its words written down and compared with its
    script line; a line that failed is spoken again at another pace, up to `max_respeak_count` times, and the saying that
    matched is kept (the best saying when none did). Give me the check's result, with how many times the line was said;
    None when the check is off or the animation has no words."""

    settings = config.settings.narration.voice_line_check
    if not settings.is_on or not animation["text"].strip():
        _write_animation_audio(animation=animation, language=language, voice=voice, animation_path=animation_path,
                               personality=personality)

        return None
    best_result, best_bytes = None, b""
    for attempt in range(1, settings.max_respeak_count + 2):
        speed_factor = 1.0 if attempt == 1 else RESPEAK_SPEED_FACTOR_LIST[(attempt - 2) % len(RESPEAK_SPEED_FACTOR_LIST)]
        _write_animation_audio(animation=animation, language=language, voice=voice, animation_path=animation_path,
                               speed_factor=speed_factor, personality=personality)
        first_saying = voice_line_check_service.check_voice_line(audio_path=animation_path, text=animation["text"],
                                                                 term=str(animation.get("term") or ""),
                                                                 language=language, run_state=run_state)
        result = dataclasses.replace(first_saying, attempt_count=attempt)
        # a line that passed, or that nobody could check, keeps this saying
        if result.state != voice_line_check_result.STATE_FAILED:
            return result
        if best_result is None or result.match_share - result.extra_share > best_result.match_share - best_result.extra_share:
            best_result, best_bytes = result, animation_path.read_bytes()

    # every saying failed: the one that came closest is the line's audio, and the record says how often it was said
    animation_path.write_bytes(best_bytes)

    return dataclasses.replace(best_result, attempt_count=attempt)


def _find_silent_seconds(animation: dict) -> float:
    """Give me how long an animation with no words stays silent (its `silentSeconds`, at most 15); 0.0 for an animation that
    has words or no length of its own."""

    if animation["text"].strip():
        return 0.0

    return min(MAX_SILENT_S, max(0.0, float(animation.get("silentSeconds") or 0.0)))


def _read_narrator_rate(spoken_list: list[dict],
                        language: str,
                        narrator_voice: str | None,
                        personality: str) -> int:
    """Give me the sample rate of the narrator's voice, read off a line of `spoken_list` spoken exactly as the video speaks it (its
    mood, take and speed), so the line is asked of the voice once and comes from the cache the second time. A line the
    narrator speaks is taken before one of a character or a recording, which the narrator never speaks."""

    narrator_list = [animation for animation in spoken_list
                     if not animation.get("recording") and (animation.get("speaker") or "narrator") == "narrator"]
    animation = (narrator_list or spoken_list)[0]
    mood = animation.get("mood") or "calm"

    return soundfile.info(tts_service.speak_animation(text=build_voice_text(text=animation["text"], mood=mood),
                                                      language=language,
                                                      mood=mood,
                                                      voice=narrator_voice,
                                                      speed_factor=float(animation.get("speed") or 1.0),
                                                      personality=personality,
                                                      seed=animation.get("take"))).samplerate


def _find_scene_rate(animation_list: list[dict],
                     language: str,
                     narrator_voice: str | None,
                     silent_rate: int | None,
                     personality: str) -> int:
    """Give me the sample rate every animation of a scene is brought to: the narrator's voice speaking an animation that has
    words; `silent_rate` when the scene has no word at all (a scene of silent animations is at the rate the other scenes
    are at)."""

    spoken_list = [animation for animation in animation_list if animation["text"].strip()]
    if spoken_list:
        return _read_narrator_rate(spoken_list=spoken_list, language=language, narrator_voice=narrator_voice, personality=personality)
    if silent_rate is None:
        raise tts_service.NarrationUnavailable("a scene has no word and the script has no other: the voice has no sample rate to lay "
                                               "its silence at")

    return silent_rate


def _find_silent_rate(script: dict,
                      language: str,
                      narrator_voice: str | None,
                      personality: str) -> int | None:
    """Give me the rate of the narrator's voice speaking an animation of the script that has words, for a scene of silent
    animations only; None when no scene of the script is only silent, or the script has no word."""

    animation_list = [animation for scene in script["scenes"] for animation in scene["animations"]]
    is_scene_silent = any(not any(animation["text"].strip() for animation in scene["animations"]) for scene in script["scenes"])
    spoken_list = [animation for animation in animation_list if animation["text"].strip()]
    if not is_scene_silent or not spoken_list:
        return None

    return _read_narrator_rate(spoken_list=spoken_list, language=language, narrator_voice=narrator_voice, personality=personality)


def build_pace(language: str) -> NarrationPaceSettings:
    """Give me the voice's pace and the pauses for a language, as the script's length is estimated with."""

    narration = config.settings.narration
    speed = narration.language_speeds.get(language, narration.speed)                 # the profile's pace, 1.0 the voice's own
    chars_per_second = narration.chars_per_second[language] * speed                  # a voice sped to 1.1 speaks 10% more a second

    return NarrationPaceSettings(chars_per_second=chars_per_second, animation_gap_s=narration.animation_gap_s,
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


def _find_speech_span(samples: np.ndarray,
                      rate: int) -> tuple[float, float]:
    """Give me the second the first word begins and the second the last one ends, in one animation's samples."""

    if not len(samples):
        return 0.0, 0.0
    loud = np.abs(samples) > max(0.01, 0.06 * float(np.max(np.abs(samples))))
    if not loud.any():
        return 0.0, len(samples) / rate
    positions = np.flatnonzero(loud)

    return positions[0] / rate, positions[-1] / rate


def _narrate_announcer_scene(scene: dict,
                             language: str,
                             output_root: Path,
                             speakers: SceneSpeakerSpec,
                             scene_path: Path,
                             lead_in_s: float,
                             run_state: VoiceCheckRunState) -> dict:
    """Give me the timing of a scene that names an announcer style: its animations are the lines of the opening, spoken in the
    style's voice and mixed with its sounds. The scene is at the narrator's rate, as every scene is, so the video can join it
    with the others."""

    narrator_voice = speakers.voices.get("narrator")
    rate = soundfile.info(tts_service.speak_animation(text=scene["animations"][0]["text"], language=language,
                                                      voice=narrator_voice)).samplerate

    return announcer_opening_service.narrate_opening(scene=scene, language=language, output_root=output_root, run_state=run_state,
                                                     target=AnnouncerSceneTargetSpec(scene_path=scene_path, rate=rate, lead_in_s=lead_in_s))


def _narrate_checked_scene(scene: dict,
                           language: str,
                           output_root: Path,
                           speakers: SceneSpeakerSpec,
                           lead_in_s: float,
                           run_state: VoiceCheckRunState,
                           silent_rate: int | None = None,
                           report_line: Callable[[str], None] | None = None) -> dict:
    """Give me `narrate_scene`'s timing, with each animation's voice-line check kept in `run_state`, which a narration pass
    shares between its scenes so a server that does not answer is asked about once. `silent_rate` is the rate a scene with no
    word at all is laid at. `report_line` is told each line as soon as it is spoken."""

    slug, animations = scene["id"], scene["animations"]
    narration = config.settings.narration
    scene_dir = output_root / AUDIO_DIR_NAME / slug
    scene_dir.mkdir(parents=True, exist_ok=True)
    if scene.get("announcer"):
        return _narrate_announcer_scene(scene=scene, language=language, output_root=output_root, speakers=speakers,
                                        scene_path=scene_dir / SCENE_AUDIO_FILE, lead_in_s=lead_in_s, run_state=run_state)
    # an animation with no words is a silence of its own length: the video's lead-in before a first word, and the pause after
    # a scene's last animation, are never added beside it (a music-only opening asked for 2 s lasted 5.8 s)
    if animations and _find_silent_seconds(animations[0]):
        lead_in_s = 0.0
    scene_tail_s = 0.0 if animations and _find_silent_seconds(animations[-1]) else narration.tail_s
    pieces, timed_animations, cursor = [], [], lead_in_s
    # every scene is at the narrator's rate, whoever speaks first: a scene that opened on a character's line took that
    # voice's 16000 Hz, and the video could not be joined with the other scenes at 22050 Hz
    narrator_voice = speakers.voices.get("narrator")
    rate = _find_scene_rate(animation_list=animations, language=language, narrator_voice=narrator_voice, silent_rate=silent_rate,
                            personality=speakers.personality)
    gap_s = narration.animation_gap_s
    tail_list: list[tuple[float, np.ndarray]] = []           # (second the person's words end, what they say after, fading)
    for index, animation in enumerate(animations, start=1):
        speaker = animation.get("speaker") or "narrator"
        animation_path = scene_dir / f"animation-{index:02d}.wav"
        animation_language = speakers.languages.get(speaker, language)
        silent_seconds = _find_silent_seconds(animation)
        if silent_seconds:
            # an animation with no words lasts its own seconds of silence: no voice is asked for it
            soundfile.write(animation_path, np.zeros(int(round(silent_seconds * rate)), dtype=np.float32), rate, subtype="PCM_16")
            check_result = None
        elif animation.get("recording"):
            # the real person's own voice: no voice model speaks it, and there is no saying to check
            tail_samples = _write_recording_audio(recording=animation["recording"],
                                                  output_root=output_root,
                                                  animation_path=animation_path)
            check_result = None
        else:
            check_result = _write_checked_animation_audio(animation=animation, language=animation_language,
                                                          voice=speakers.voices.get(speaker), animation_path=animation_path,
                                                          run_state=run_state, personality=speakers.personality)
        if report_line:
            report_line(f"{slug}: line {index} of {len(animations)} is spoken")
        samples, sample_rate = _read_wav(animation_path)
        # a character's voice may record at another rate than the narrator's: its animation is brought to the scene's rate
        if sample_rate != rate:
            samples = _to_rate(samples=samples, from_rate=sample_rate, to_rate=rate)
            soundfile.write(animation_path, samples, rate, subtype="PCM_16")
        # the person goes on talking after the chosen words, laid from their end under what follows, fading out
        if animation.get("recording") and not silent_seconds:
            words_end_s = cursor + (gap_s if index > 1 else 0.0) + len(samples) / rate
            tail_list.append((words_end_s, _to_rate(samples=tail_samples, from_rate=sample_rate, to_rate=rate)))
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
        timed_animation = {"index": index, "start": round(cursor, 3), "end": round(cursor + seconds, 3),
                           "speechStart": round(cursor + speech_from, 3), "speechEnd": round(cursor + speech_to, 3),
                           "seconds": round(seconds, 3), "words": len(animation["text"].split()),
                           "text": animation["text"], "cue": animation["cue"], "speaker": speaker,
                           "audio": animation_path.relative_to(output_root).as_posix()}
        # the real person's own voice: its subtitles are put in quotation marks, so they read as that person's words
        if animation.get("recording"):
            timed_animation["isRecording"] = True
            timed_animation["recording"] = animation["recording"]      # which seconds of which file, for a song that goes on as the music
        if animation.get("subtitle"):                           # the words to show, when they are not the words spoken
            timed_animation["subtitle"] = animation["subtitle"]
        # what the voice-line check found is kept beside the animation it checked; with the check off there is none
        if check_result is not None:
            timed_animation["voiceCheck"] = voice_line_check_service.build_result_dict(check_result)
        timed_animations.append(timed_animation)
        pieces.append(samples)
        cursor += seconds
    pieces.append(np.zeros(int(round(scene_tail_s * rate)), dtype=np.float32))
    scene_samples = np.concatenate(pieces)
    for words_end_s, tail_samples in tail_list:
        start = int(round(words_end_s * rate))
        room = len(scene_samples) - start
        if room < len(tail_samples):
            # the person's words end the scene: he speaks on at full sound for a moment, then fades to silence, and the
            # scene lasts the whole tail (the owner: "let it speak a little bit ... fade it out by reduce the sound")
            hold = min(len(tail_samples), int(round(RECORDING_END_TAIL_HOLD_S * rate)))
            fade = np.linspace(1.0, 0.0, len(tail_samples) - hold, dtype=np.float32)
            tail_samples = tail_samples * np.concatenate([np.ones(hold, dtype=np.float32), fade])
            if start + len(tail_samples) > len(scene_samples):
                scene_samples = np.concatenate([scene_samples,
                                                np.zeros(start + len(tail_samples) - len(scene_samples), dtype=scene_samples.dtype)])
        else:
            # the next line speaks over it: it fades out from the chosen words on
            tail_samples = tail_samples * np.linspace(1.0, 0.0, len(tail_samples), dtype=np.float32)
        length = max(0, min(len(tail_samples), len(scene_samples) - start))
        scene_samples[start:start + length] += tail_samples[:length]
    scene_samples = np.clip(scene_samples, -1.0, 1.0)
    scene_path = scene_dir / SCENE_AUDIO_FILE
    soundfile.write(scene_path, scene_samples, rate, subtype="PCM_16")
    duration = len(scene_samples) / rate                      # the scene lasts exactly as long as its audio

    # forward slashes in every audio path: a run spoken on a Windows machine is assembled on a Mac, which reads
    # "03_audio\s01\scene.wav" as one file name
    return {"slug": slug, "duration": round(duration, 3), "sampleRate": rate,
            "audio": scene_path.relative_to(output_root).as_posix(), "animations": timed_animations}


def narrate_scene(scene: dict,
                  language: str,
                  output_root: Path,
                  speakers: SceneSpeakerSpec | None = None,
                  lead_in_s: float = 0.0) -> dict:
    """Give me the scene's timing: every animation's measured start and end, and the scene's length, with its WAV written.
    Each animation is said in its speaker's voice from `speakers.voices` and in its speaker's language from
    `speakers.languages` (the scene's `language` when it names none); the narrator's when it names none. `lead_in_s` of
    silence come before the first animation (the video's first scene); an animation that ends on a question is followed by the
    longer question pause, so its answer is heard apart. Each animation carries its `voiceCheck` (see `narrate_script`)."""

    return _narrate_checked_scene(scene=scene, language=language, output_root=output_root,
                                  speakers=speakers or SceneSpeakerSpec(), lead_in_s=lead_in_s,
                                  run_state=VoiceCheckRunState())


def narrate_script(script: dict,
                   language: str,
                   output_root: Path,
                   face_voice: str = "",
                   face_looks: dict[str, dict[str, str]] | None = None,
                   personality: str = "",
                   lead_in_s: float | None = None,
                   report_line: Callable[[str], None] | None = None) -> dict:
    """Give me phase 3's file: every scene's timing, in script order, and the narration's total length; the first word
    comes after `lead_in_s` seconds of silence (None for `narration.lead_in_s`). The narrator
    speaks with the presenter face's own voice `face_voice` when the narration is English and its engine takes it, and
    a character shown by a face of `face_looks` speaks in that face's voice or kind of voice; every mood is spoken with the
    settings of the voice personality `personality` (the default table for none). With `narration.voiceLineCheck`
    on, each spoken animation is written down by the transcription server and compared with its script line, and a line
    that was skipped, repeated or garbled is spoken again at another pace; the result is each animation's `voiceCheck`
    (`passed`, `failed` after every saying, or `not_run` when no server answers). `report_line` is told each line as soon
    as it is spoken, so a build with a slow voice server is never silent."""

    characters = script.get("characters") or []
    speaker_voices = tts_service.find_speaker_voices(characters=characters, language=language, face_voice=face_voice,
                                                     face_looks=face_looks)
    speaker_languages = tts_service.find_speaker_languages(characters=characters, language=language)
    # the video's first word comes after a short silence, not with its first frame; a studio project's style sets its own
    if lead_in_s is None:
        lead_in_s = config.settings.narration.lead_in_s
    speakers = SceneSpeakerSpec(voices=speaker_voices, languages=speaker_languages, personality=personality)
    # one state for every scene of the pass: a server that did not answer for the first line is not asked again
    run_state = VoiceCheckRunState()
    silent_rate = _find_silent_rate(script=script, language=language, narrator_voice=speaker_voices.get("narrator"),
                                    personality=personality)
    scenes = [_narrate_checked_scene(scene=scene, language=language, output_root=output_root, speakers=speakers,
                                     lead_in_s=lead_in_s if number == 0 else 0.0, run_state=run_state,
                                     silent_rate=silent_rate, report_line=report_line)
              for number, scene in enumerate(script["scenes"])]
    total = round(sum(scene["duration"] for scene in scenes), 3)

    return {"schemaVersion": 1, "language": language, "totalSeconds": total, "scenes": scenes}


def find_recording_length_fault(recording: str) -> str:
    """Give me why the voice step would refuse the cut `recording` (`resource:<file>@<from>-<to>`) for its length, "" when it would not."""

    _, _, span = recording.rpartition("@")
    start_text, _, end_text = span.partition("-")
    try:
        length_s = float(end_text) - float(start_text)
    except ValueError:
        return f"the recording `{recording}` names no seconds as <from>-<to>"
    if 0 < length_s <= MAX_RECORDING_S:
        return ""

    return f"the recording `{recording}` lasts {length_s:.1f} s; a cut lasts more than 0 and at most {MAX_RECORDING_S:.0f} s"
