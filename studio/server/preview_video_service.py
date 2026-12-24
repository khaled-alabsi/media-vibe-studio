"""Way B, the fast preview: the whole project as one small MP4 in a few minutes, with the fastest voice (Kokoro; the
language's own d2v voice for German and Turkish, which Kokoro lacks; a project whose final voice is an expensive one with a
measured pace, such as the owner's copied voice, is drafted in Kokoro at that voice's pace, so the draft lasts as long as the
final video; the person who makes the preview can choose VelvetVoice for the English narrator instead), the tools' pages
rendered at a quarter of the pixels and half the frames, no avatar and no model. A sentence already spoken and a scene
already drawn come from the cache, so a small change redoes only what it touched."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import scipy.signal
import soundfile

import animation_timing_service
import repo_paths
import scene_preview_service
from services import screen_filter_service
from services import studio_project_service
from studio_errors import StudioRequestError

PREVIEW_DIR_NAME = "preview"                              # under the project's folder: the cache and the finished video
VIDEO_FILE_NAME = "preview.mp4"
SCENE_VIDEO_FILE_NAME = "scene-preview.mp4"        # a one-scene preview, kept apart so the whole video's preview stays
CLIP_CACHE_NAME = "clips"                                 # one silent clip per distinct scene at its spoken timing
CLIP_SCRIPT = repo_paths.REPO_ROOT / "studio" / "server" / "preview_clip.mjs"
CLIP_SCRIPT_VERSION = "1"                                 # changed with the script, so the cached clips are drawn again
CLIP_SCALE = 0.5                                          # half the width and height: a quarter of the pixels
CLIP_FPS = 15                                             # half the full render's frame rate
PARALLEL_CLIPS = 2                                        # scenes drawn at the same time: each is a Chromium
CLIP_TIMEOUT_SECONDS = 3600                               # a scene's render that takes longer is stuck: a 3D scene of 400 frames
#                                                           takes 260 s alone and over 600 s on a machine short of memory
TIMELINE_FPS = 30                                         # the rate d2v compiles its timeline at; the clip seeks by time
KOKORO_ENGINE = "kokoro"
VELVET_ENGINE = "velvet"
DRAFT_ENGINES = (KOKORO_ENGINE, VELVET_ENGINE)            # the voices a draft can be spoken in: the page's "Draft voice" choice
DEFAULT_DRAFT_ENGINE = VELVET_ENGINE                      # the owner: "Make the velvet jane default for drafting for any video"
VELVET_DRAFT_VOICE = "jane"                               # the VelvetVoice voice a draft speaks when the project's own voice is not one
KOKORO_LANGUAGE = "en"
KOKORO_MIN_SPEED = 0.5                                    # the speeds kokoro_onnx accepts (it raises ValueError outside them)
KOKORO_MAX_SPEED = 2.0
NARRATOR = "narrator"                                     # the speaker of an animation that names none
OUTPUT_SAMPLE_RATE = 24000                                # Kokoro's own rate; other voices are brought to it
MAX_HOLD_SECONDS = 3.0                                    # an animation's hold, as the full video caps it
VOICE_CHECK_FAILED = "failed"                             # a line's voice-check state (src/models/voice_line_check_result.py): words still missing
VOICE_CHECK_NOT_RUN = "not_run"                           # ... the speech-to-text server could not be asked
HUSH_AMPLITUDE =2.0 / 32768                              # 2 steps of a 16-bit sample: 84 dB under full scale, unheard

JOB_LOCK = threading.Lock()                               # guards JOB_DICT
JOB_DICT: dict[str, dict] = {}                            # project folder -> its newest preview job's state
THREAD_DICT: dict[str, threading.Thread] = {}             # project folder -> the thread of its newest job
RUN_LOCK = threading.Lock()                              # one preview at a time: Kokoro and two Chromiums share the Mac


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]


def _resample(samples: np.ndarray,
              from_rate: int,
              to_rate: int) -> np.ndarray:
    if from_rate == to_rate or not len(samples):
        return samples
    common = math.gcd(from_rate, to_rate)

    return scipy.signal.resample_poly(samples, to_rate // common, from_rate // common).astype(np.float32)


class Speaker:
    """Speaks one sentence through the model server of d2v's `providers.speech.url`, which keeps each sentence it spoke
    for the same sentence, voice and speed."""

    def __init__(self, language: str,
                 voice: str,
                 personality: str = "",
                 draft_engine: str = DEFAULT_DRAFT_ENGINE,
                 voice_speed: object = None,
                 speaker_name_list: tuple[str, ...] | list[str] = ("woman", "man")) -> None:
        sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
        import config                                         # d2v's settings, read once
        from services import tts_service                      # imported when the first preview starts, not at server start

        from models import voice_line_check_result
        from services import narration_service, voice_line_check_service, voice_personality_service
        from steps import mood_director_service

        self.mood_director_service = mood_director_service
        self.studio_project_service = studio_project_service
        # a real personality gives the moods and its own settings; none, or Custom, speaks the tags the person wrote
        self.personality = personality if voice_personality_service.is_personality(name=personality) else ""
        self.is_tag_written = not self.personality
        self.config = config
        self.voice_line_check_result = voice_line_check_result
        self.tts_service = tts_service
        self.narration_service = narration_service
        self.voice_line_check_service = voice_line_check_service
        self.run_state = voice_line_check_result.VoiceCheckRunState()              # what the check learned about its server, shared by every line
        self.last_check = None                                # the check of the sentence spoken last, None when it had none
        self.language = language
        project_engine, project_voice_name = self.tts_service.split_engine_voice(voice)
        self.narrator_engine = KOKORO_ENGINE                  # the engine that speaks the narrator; the other people always speak in Kokoro
        if draft_engine == VELVET_ENGINE and language == KOKORO_LANGUAGE:
            # VelvetVoice drafts the narrator in the project's own VelvetVoice voice at its own pace, or in Jane when the
            # project's voice is another one, at Jane's pace over the final voice's (both measured against Kokoro), so the
            # draft lasts as long as the final video; while either is not measured, Jane speaks at her own pace
            self.narrator_engine = VELVET_ENGINE
            draft_voice = project_voice_name if project_engine == VELVET_ENGINE else VELVET_DRAFT_VOICE
            final_pace = 1.0
            if project_engine != VELVET_ENGINE:
                final_voice = self.tts_service.find_narrator_voice(language=language, face_voice=voice)
                final_stand_in, final_kokoro_pace = self.tts_service.find_draft_voice(final_voice=final_voice, language=language)
                jane_voice = f"{VELVET_ENGINE}:{VELVET_DRAFT_VOICE}"
                jane_stand_in, jane_kokoro_pace = self.tts_service.find_draft_voice(final_voice=jane_voice, language=language)
                is_both_measured = final_stand_in != final_voice and jane_stand_in != jane_voice
                if is_both_measured:
                    final_pace = final_kokoro_pace / jane_kokoro_pace
            kokoro_voice = ""                                 # the other people's Kokoro voices are picked as if no narrator voice were set
        elif language == KOKORO_LANGUAGE:
            # the narrator's final voice, when it has a measured pace in the file of draft paces (after the first full video in
            # it), is drafted in its Kokoro stand-in at the pace that makes the draft last as long as the final voice would; a
            # VelvetVoice voice is drafted in Kokoro's usual voice, since Kokoro was chosen; any other voice is drafted as it is, at 1.0
            final_voice = "" if project_engine == VELVET_ENGINE else voice
            draft_voice, final_pace = self.tts_service.find_draft_voice(
                final_voice=self.tts_service.find_narrator_voice(language=language, face_voice=final_voice), language=language)
            kokoro_voice = draft_voice
        else:
            draft_voice, final_pace, kokoro_voice = voice, 1.0, voice
        self.voice = draft_voice                              # the voice the narrator drafts in: the project's Kokoro voice, a VelvetVoice voice, or "" for d2v's narrator
        # the speed that matches the final voice's pace, times the project's own narrator speed (`voiceSpeed`)
        project_speed = studio_project_service.find_voice_speed(speed=voice_speed)
        self.narrator_speed = min(KOKORO_MAX_SPEED, max(KOKORO_MIN_SPEED, project_speed / final_pace))
        # the voices of the people an animation may be given to besides the narrator: the next unused voice of their kind
        character_list = [{"id": name, "name": name, "voice": studio_project_service.SPEAKER_KINDS[name]} for name in speaker_name_list]
        self.person_voices = self.tts_service.find_speaker_voices(
            characters=character_list,
            language=language, face_voice=kokoro_voice)

    def speak(self, text: str,
              mood: str,
              speaker: str = "narrator") -> tuple[np.ndarray, int]:
        """Give me the samples and the rate of the sentence: Kokoro for English; the language's own voice else. With the
        voice-line check on, the sentence is written down by the speech-to-text server and spoken again at another pace
        while words were skipped, as the full video does; the saying that matched (else the closest) is the one given."""

        settings = self.config.settings.narration.voice_line_check
        self.last_check = None
        if not settings.is_on:
            return self._read_saying(path=self._say(text=text, mood=mood, speaker=speaker, speed_factor=1.0))
        best_score, best_result, best_path = None, None, None
        for attempt in range(1, settings.max_respeak_count + 2):
            respeak_list = self.narration_service.RESPEAK_SPEED_FACTOR_LIST
            speed_factor = 1.0 if attempt == 1 else respeak_list[(attempt - 2) % len(respeak_list)]
            path = self._say(text=text, mood=mood, speaker=speaker, speed_factor=speed_factor)
            saying = self.voice_line_check_service.check_voice_line(audio_path=path, text=text, term="",
                                                                    language=self.language, run_state=self.run_state)
            result = dataclasses.replace(saying, attempt_count=attempt)
            # a sentence that passed, or that nobody could check, keeps this saying
            if result.state != self.voice_line_check_result.STATE_FAILED:
                self.last_check = result

                return self._read_saying(path=path)
            score = result.match_share - result.extra_share
            if best_score is None or score > best_score:
                best_score, best_result, best_path = score, result, path

        # every saying failed: the one that came closest is the sentence's sound, and the record says how often it was said
        self.last_check = dataclasses.replace(best_result, attempt_count=attempt)

        return self._read_saying(path=best_path)

    def read_check(self) -> dict | None:
        """Give me the check of the sentence spoken last, as the full video keeps it beside an animation; None for none."""

        if self.last_check is None:
            return None

        return self.voice_line_check_service.build_result_dict(result=self.last_check)

    def _say(self, text: str,
             mood: str,
             speaker: str,
             speed_factor: float) -> Path:
        """Give me the WAV of the sentence spoken at the voice's pace times `speed_factor`; the narrator's is also slowed
        or quickened by `narrator_speed`, so the draft lasts as long as the final voice."""

        personality_argument = {"personality": self.personality} if self.personality else {}
        if self.language != KOKORO_LANGUAGE:
            # the language's own voice drafts at its own pace, so the narrator speed is the project's alone
            narrator_factor = self.narrator_speed if speaker == NARRATOR else 1.0
            return self.tts_service.speak_animation(text=text, language=self.language, mood=mood,
                                                    speed_factor=speed_factor * narrator_factor, **personality_argument)
        if self.narrator_engine == VELVET_ENGINE and (speaker == NARRATOR or speaker not in self.person_voices):
            engine, voice = VELVET_ENGINE, self.voice          # the narrator, and a speaker with no voice of their own, speak in the narrator's voice
        else:
            engine = KOKORO_ENGINE
            voice = self.person_voices.get(speaker) or self.voice or self.config.settings.narration.voices.get(self.language, "af_heart")
        if speaker == NARRATOR:
            speed_factor = min(KOKORO_MAX_SPEED, max(KOKORO_MIN_SPEED, speed_factor * self.narrator_speed))

        return self.tts_service.speak_with_engine(engine=engine, voice=voice, text=text, language=self.language,
                                                  mood=mood, speed_factor=speed_factor, **personality_argument)

    def choose_scene_moods(self, scene_list: list[dict]) -> list[dict]:
        """Give me the project's scenes with the mood each animation not set by hand has in the personality (found by rule
        from its words: the fast preview asks no worker); the scenes as they are when no personality is chosen."""

        return self.mood_director_service.choose_project_moods_by_rule(scene_list=scene_list, personality=self.personality)

    @staticmethod
    def _read_saying(path: Path) -> tuple[np.ndarray, int]:
        """Give me the samples (one channel) and the rate of a spoken WAV."""

        samples, rate = soundfile.read(path, dtype="float32")

        return (samples.mean(axis=1) if samples.ndim > 1 else samples), int(rate)

    def read_gaps(self) -> tuple[float, float, float, float]:
        """The pause between animations, after a question, at a scene's end, and between two sentences of one animation, as
        d2v's own narration keeps them."""

        narration = self.config.settings.narration

        return narration.animation_gap_s, narration.question_gap_s, narration.tail_s, narration.sentence_gap_s

    def read_lead_in(self, project: dict) -> float:
        """The silence before the video's first word, as d2v's own narration keeps it for this project."""

        return self.studio_project_service.find_lead_in_seconds(project=project)


def split_sentences(words: str) -> list[str]:
    """Give me the sentences of an animation's words, each with its end mark; a number such as 3.5 is not split."""

    return [sentence for sentence in re.split(r"(?<=[.!?])\s+", words.strip()) if sentence]


def list_spoken_parts(words: str,
                      mood: str,
                      is_tag_written: bool) -> list[dict]:
    """Give me the words of an animation as the parts the voice says, each `{"text", "mood"}`. With no mood tag in `words`
    that is one part in the animation's `mood`. With tags and `is_tag_written` (no personality, or Custom) each tag starts a
    part in that tag's mood; with a personality chosen the tags are dropped and the whole of the words is one part in `mood`."""

    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    from utils import mood_tag_utils                          # the program's own reading of the tags, so both agree

    if not mood_tag_utils.has_mood_tags(text=words):
        return [{"text": words, "mood": mood}] if words else []
    if is_tag_written:
        return mood_tag_utils.split_mood_segments(text=words, first_mood=mood)
    spoken = mood_tag_utils.strip_mood_tags(text=words)

    return [{"text": spoken, "mood": mood}] if spoken else []


def _find_speech_span(samples: np.ndarray) -> tuple[float, float]:
    """Give me the second the first word begins and the second the last one ends, in a sentence's samples."""

    loud = np.abs(samples) > max(0.01, 0.06 * float(np.max(np.abs(samples)))) if len(samples) else np.zeros(0, dtype=bool)
    if not loud.any():
        return 0.0, len(samples) / OUTPUT_SAMPLE_RATE
    positions = np.flatnonzero(loud)

    return positions[0] / OUTPUT_SAMPLE_RATE, positions[-1] / OUTPUT_SAMPLE_RATE


def speak_scene(scene: dict,
                speak,
                gap_seconds: tuple[float, float, float, float],
                lead_in: float = 0.0,
                read_check=None,
                is_tag_written: bool = True) -> tuple[np.ndarray, dict]:
    """Give me a scene's whole voice track and its timing: every animation's start and end second, measured from the
    sound. `gap_seconds` is the pause between animations, after a question, at the scene's end and between two sentences
    of one animation (`Speaker.read_gaps`). `read_check()` gives, right after a sentence was spoken, the voice-line check of it (a dict) or None; it is kept
    in the animation's timing as `voiceCheck`. `speak(text, mood)` gives the samples and rate of one sentence; an animation with no words is silent for the time
    the live view gives it (its own `seconds` when it has them); `lead_in` seconds of silence come before the first animation (the video's first scene). The
    track is at OUTPUT_SAMPLE_RATE. A mood tag in the words (`[excited]`) is read by `list_spoken_parts`: `is_tag_written` says
    whether it starts a part in its own mood (no personality, or Custom) or is dropped (a personality gives the moods)."""

    animation_gap, question_gap, tail, sentence_gap = gap_seconds
    piece_list: list[np.ndarray] = []
    animation_list = []
    cursor = 0.0
    pause = lead_in
    for index, animation in enumerate(scene["animations"], start=1):
        part_list = list_spoken_parts(words=(animation.get("words") or "").strip(), mood=animation.get("mood") or "calm",
                                      is_tag_written=is_tag_written)
        words = " ".join(part["text"] for part in part_list)      # the words that are heard: no tag
        if pause:
            piece_list.append(np.zeros(int(round(pause * OUTPUT_SAMPLE_RATE)), dtype=np.float32))
            cursor += pause
        check = None
        if words:
            # each sentence is spoken on its own, with a pause after it: a voice given three sentences at once runs them
            # together as one (the owner: "it's like the whole text is one sentence")
            sentence_samples_list = []
            for part in part_list:
                for sentence in split_sentences(part["text"]):
                    if sentence_samples_list:
                        sentence_samples_list.append(np.zeros(int(round(sentence_gap * OUTPUT_SAMPLE_RATE)),
                                                              dtype=np.float32))
                    said, rate = speak(sentence, part["mood"], animation.get("speaker") or "narrator")
                    sentence_samples_list.append(_resample(samples=said, from_rate=rate, to_rate=OUTPUT_SAMPLE_RATE))
                    sentence_check = read_check() if read_check is not None else None
                    # a sentence whose words were still not heard is the one the animation's record keeps
                    if sentence_check is not None and (check is None or sentence_check.get("state") == VOICE_CHECK_FAILED):
                        check = sentence_check
            samples = np.concatenate(sentence_samples_list)
        else:
            silent_seconds = animation_timing_service.find_silent_seconds(animation=animation, scene=scene)
            samples = np.zeros(int(round(silent_seconds * OUTPUT_SAMPLE_RATE)), dtype=np.float32)
        seconds = len(samples) / OUTPUT_SAMPLE_RATE
        # the animation's start and end are where the words are really heard: the quiet before the first word and after
        # the last one is left out, so what the picture does (a bubble, a camera move, a mouth) lands with the voice
        speech_from, speech_to = _find_speech_span(samples=samples) if words else (0.0, seconds)
        animation_list.append({"index": index, "start": round(cursor + speech_from, 3), "end": round(cursor + speech_to, 3),
                          "words": len(words.split())})
        if check is not None:
            animation_list[-1]["voiceCheck"] = check
        piece_list.append(samples)
        cursor += seconds
        # an animation's hold is quiet after its words, so what it showed stands before the next step, as the full video keeps it
        hold = min(MAX_HOLD_SECONDS, max(0.0, float(animation.get("hold") or 0.0)))
        if hold:
            piece_list.append(np.zeros(int(round(hold * OUTPUT_SAMPLE_RATE)), dtype=np.float32))
            cursor += hold
        pause = question_gap if words.endswith("?") else animation_gap
    piece_list.append(np.zeros(int(round(tail * OUTPUT_SAMPLE_RATE)), dtype=np.float32))
    track = np.concatenate(piece_list)

    return track, {"slug": scene["id"], "duration": round(len(track) / OUTPUT_SAMPLE_RATE, 3), "animations": animation_list}


def build_voice_notes(scene_list: list[dict],
                      timing_list: list[dict]) -> list[str]:
    """Give me one plain sentence for each animation whose words were still not heard right after every saying (its
    scene, its animation and the words missing), and one for a check that could not run; none when every line passed."""

    note_list = []
    not_run_detail = ""
    for number, (scene, timing) in enumerate(zip(scene_list, timing_list), start=1):
        for animation in timing["animations"]:
            record = animation.get("voiceCheck")
            if record is None:
                continue
            if record["state"] == VOICE_CHECK_FAILED:
                note_list.append(f"Scene {number} \"{scene['title']}\", animation {animation['index']}: {record['detail']} "
                                 f"(said {record['attempts']} times)")
            elif record["state"] == VOICE_CHECK_NOT_RUN and not not_run_detail:
                not_run_detail = record["detail"]
    if not_run_detail:
        note_list.append(f"The spoken words were not checked: {not_run_detail}")

    return note_list


def _render_clip(timeline: dict,
                 style: dict,
                 clip_path: Path,
                 work_dir: Path) -> None:
    """Draw one scene to a silent clip with the preview runner; raise with the end of its output when it fails."""

    work_dir.mkdir(parents=True, exist_ok=True)
    timeline_path = work_dir / "timeline.json"
    style_path = work_dir / "style.json"
    timeline_path.write_text(json.dumps(timeline), encoding="utf-8")
    style_path.write_text(json.dumps(style), encoding="utf-8")
    partial = clip_path.with_suffix(".partial.mp4")
    completed = subprocess.run(["node", str(CLIP_SCRIPT), "--timeline", str(timeline_path), "--style-file",
                                str(style_path), "--output", str(partial), "--templates-dir",
                                str(repo_paths.TEMPLATES_DIR), "--scale", str(CLIP_SCALE), "--fps",
                                str(CLIP_FPS)], capture_output=True, text=True, timeout=CLIP_TIMEOUT_SECONDS,
                               cwd=repo_paths.REPO_ROOT)
    if completed.returncode != 0 or not partial.is_file():
        tail = "\n".join((completed.stdout + completed.stderr).strip().splitlines()[-6:])
        raise StudioRequestError(f"The scene could not be drawn into a clip. Try again; if it fails again, change the scene. The last lines of the drawing program: {tail}")
    try:
        screen_filter_service.apply_filter(filter_name=timeline.get("screenFilter") or screen_filter_service.NO_FILTER,
                                           video_path=partial,
                                           quality="preview")
    except (RuntimeError, ValueError, subprocess.TimeoutExpired) as filter_error:   # the preview names the fault, never shows an unfiltered scene
        raise StudioRequestError(f"The old screen filter could not be laid over the scene. Try again. {filter_error}") from filter_error
    partial.replace(clip_path)


def find_template_fingerprint(template: str) -> str:
    """Give me a short fingerprint of a tool's page and of the kit every page draws with, so a fix made to either draws
    a cached scene again instead of showing the old picture."""

    page_dir = repo_paths.TEMPLATES_DIR
    digest = hashlib.sha256()
    for part in [page_dir / f"{template}.html", *sorted((page_dir.parent / "kit").glob("*"))]:
        if part.is_file():
            digest.update(part.read_bytes())

    return digest.hexdigest()[:16]


def _join(clip_list: list[Path],
          track: np.ndarray,
          video_path: Path,
          work_dir: Path,
          music: str = "",
          voice_effect: str = "",
          film_sound_plan=None,
          voice_samples: np.ndarray | None = None) -> None:
    """Join the clips end to end and put the voice under them, without drawing anything again; `music` is the id of a
    sound-library track laid quietly under the voice, or empty for none; `voice_effect` is the id of a treatment the
    voice gets, or empty for none; `film_sound_plan` (d2v's `FilmSoundPlanSpec`) turns the music off in its windows and
    lays its recordings' own sound into the mix, ducked under `voice_samples`, the narration alone; None changes nothing."""

    work_dir.mkdir(parents=True, exist_ok=True)               # no scene was drawn when every clip came from the cache
    list_file = work_dir / "clips.txt"
    list_file.write_text("".join(f"file '{clip.resolve()}'\n" for clip in clip_list), encoding="utf-8")
    voice_path = work_dir / "voice.wav"
    # a noise far under hearing over the whole voice: FFmpeg's AAC encoder stopped for ever on the 2 s of exact zeros the
    # lead-in opens with (the same voice from 2.2 s on encoded at once)
    hush = np.random.default_rng(0).uniform(-1.0, 1.0, len(track)).astype(np.float32) * HUSH_AMPLITUDE
    soundfile.write(voice_path, track + hush, OUTPUT_SAMPLE_RATE, subtype="PCM_16")
    if music:
        # the project's music track from the sound library, laid under the voice the way the full video lays it
        from models.music_mix_request import MusicMixRequest
        from services import music_bed_service
        mix_request = MusicMixRequest(narration_file=voice_path, track_file=music_bed_service.find_music_track(music),
                                      seconds=len(track) / OUTPUT_SAMPLE_RATE, output_file=work_dir / "voice-music.wav",
                                      level_db=music_bed_service.find_music_level(music),
                                      settle_db=music_bed_service.find_music_settle(music),
                                      settle_seconds=music_bed_service.find_music_settle_seconds(music),
                                      voice_effect=voice_effect,
                                      bar_loop=music_bed_service.find_music_bar_loop(music),
                                      quiet_window_list=film_sound_plan.quiet_window_list if film_sound_plan else ())
        voice_path = music_bed_service.build_music_bed(request=mix_request)
    elif voice_effect:
        from services import music_bed_service
        voice_path = music_bed_service.apply_voice_effect(narration_file=voice_path, effect_id=voice_effect,
                                                          output_file=work_dir / "voice-effect.wav")
    if film_sound_plan is not None:
        from services import film_sound_service
        voice_path = film_sound_service.add_film_sound(mix_file=voice_path, output_file=work_dir / "voice-film.wav",
                                                       plan=film_sound_plan, voice_samples=voice_samples,
                                                       voice_rate=OUTPUT_SAMPLE_RATE)
    partial = video_path.with_suffix(".partial.mp4")
    # no input for FFmpeg: started from a terminal it read the terminal for its keys and waited there for ever
    completed = subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i",
                                str(list_file), "-i", str(voice_path), "-c:v", "copy", "-c:a", "aac", "-b:a", "96k",
                                "-movflags", "+faststart", str(partial)], capture_output=True, text=True,
                               stdin=subprocess.DEVNULL)
    if completed.returncode != 0:
        raise StudioRequestError(f"The scenes' clips could not be joined into one video. Try again. The video program said: {completed.stderr.strip()[-300:]}")
    partial.replace(video_path)


def add_sound_effects(scene_list: list[dict],
                      track: np.ndarray,
                      sound_set: str) -> np.ndarray:
    """Give me the voice with d2v's sound effects laid on what moves: `scene_list` holds each scene's start in the video
    and its timeline, `sound_set` an id of d2v's sets of effects, or empty for its standard one."""

    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    from services import sound_effect_service                 # imported when the first preview starts, not at server start
    planned = sound_effect_service.build_effect_plan(scene_list=scene_list,
                                                     sound_set=sound_set or sound_effect_service.DEFAULT_SOUND_SET)

    return sound_effect_service.add_effects(narration=track, rate=OUTPUT_SAMPLE_RATE, planned=planned)


def build_film_sound_plan(scene_list: list[dict]):
    """Give me d2v's plan of the recording sound: where each scene that plays its recording's own sound lays it and where
    the music is off; None when no scene does. `scene_list` holds each scene's `start` and `seconds` in the video and its
    timeline with every event placed."""

    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    from services import film_sound_service                   # imported when the first preview starts, not at server start

    return film_sound_service.build_film_sound_plan(scene_list=scene_list)


def make_preview(project: dict,
                 projects_dir: Path,
                 report,
                 video_name: str = VIDEO_FILE_NAME,
                 draft_engine: str = DEFAULT_DRAFT_ENGINE) -> dict:
    """Make the project's fast preview, written as `video_name` in its preview folder, and give back how it went: the
    video's path, its length, the seconds the work took. `report(phase, done, total, message)` tells the page how far it is.
    `draft_engine` is the voice the English narrator drafts in: VelvetVoice's Jane (the default) or Kokoro. A scene d2v's checks refuse
    stops the preview with the reason, never a guess."""

    started = time.monotonic()
    preview_dir = projects_dir / project["folder"] / PREVIEW_DIR_NAME
    work_dir = preview_dir / "work"
    clip_cache = preview_dir / "cache" / CLIP_CACHE_NAME
    clip_cache.mkdir(parents=True, exist_ok=True)
    scene_list = project["scenes"]
    resolution = tuple(project["resolution"])
    language = project.get("language") or "en"
    total = len(scene_list)

    # 1. The voice of every scene, and with it every animation's real start and end.
    report("voice", 0, total, "Speaking the scenes")
    speaker = Speaker(language=language, voice=project.get("voice") or "", personality=project.get("personality") or "",
                      draft_engine=draft_engine, voice_speed=project.get("voiceSpeed"),
                      speaker_name_list=studio_project_service.list_speakers_used(scene_list=scene_list))
    spoken_scene_list = speaker.choose_scene_moods(scene_list=scene_list)       # a personality's moods; the scenes drawn stay as they are
    track_list, timeline_list, timing_list = [], [], []
    picture_dir = projects_dir / project["folder"] / scene_preview_service.MEDIA_DIR_NAME   # its kept pictures
    for number, scene in enumerate(scene_list, start=1):
        track, timing = speak_scene(scene=spoken_scene_list[number - 1], speak=speaker.speak, gap_seconds=speaker.read_gaps(),
                                    lead_in=speaker.read_lead_in(project=project) if number == 1 else 0.0,
                                    read_check=speaker.read_check, is_tag_written=speaker.is_tag_written)
        timing_list.append(timing)
        style_name = scene.get("style") or project.get("style") or "dark"
        timeline, finding_list = scene_preview_service.compile_scene_timeline(scene=scene, timing=timing,
                                                                              resolution=resolution,
                                                                              style_name=style_name, fps=TIMELINE_FPS,
                                                                              picture_dir=picture_dir)
        if timeline is None:
            reason = "; ".join(finding.get("detail", "") for finding in finding_list)
            raise StudioRequestError(f"Scene {number} \"{scene['title']}\" cannot be drawn yet: {reason}. Change the scene and try again.")
        screen_filter = screen_filter_service.pick_filter(project_filter=project.get("screenFilter"),
                                                          scene_filter=scene.get("screenFilter"))
        if screen_filter:
            timeline["screenFilter"] = screen_filter       # the clip is drawn again when the filter changes: it is in the cache key
        track_list.append(track)
        timeline_list.append((timeline, scene_preview_service.find_style(style_name=style_name,
                                                                         colours=project.get("styleColours") or {}),
                              find_template_fingerprint(template=scene["template"])))
        report("voice", number, total, f"Spoke scene {number} of {total}")

    # 2. Each scene drawn to a clip, two at a time; a scene unchanged since the last preview comes from the cache.
    done_count = 0
    count_lock = threading.Lock()
    clip_path_list: list[Path] = []
    job_list = []
    for number, (timeline, style, fingerprint) in enumerate(timeline_list, start=1):
        key = _hash_text(json.dumps([timeline, style, CLIP_SCALE, CLIP_FPS, CLIP_SCRIPT_VERSION, fingerprint],
                                    sort_keys=True))
        clip_path_list.append(clip_cache / f"{key}.mp4")
        job_list.append((number, timeline, style, clip_path_list[-1]))
    report("draw", 0, total, "Drawing the scenes")

    def draw(job: tuple) -> None:
        nonlocal done_count
        number, timeline, style, clip_path = job
        if not clip_path.is_file():
            _render_clip(timeline=timeline, style=style, clip_path=clip_path, work_dir=work_dir / f"scene-{number}")
        with count_lock:
            done_count += 1
            report("draw", done_count, total, f"Drew scene {done_count} of {total}")

    with ThreadPoolExecutor(max_workers=PARALLEL_CLIPS) as pool:
        for outcome in pool.map(draw, job_list):
            pass

    # 3. The sound effects on what moves, in the project's set, laid the way the full video lays them.
    scene_start = 0.0
    effect_scene_list = []
    film_scene_list = []
    for track, (timeline, style, fingerprint) in zip(track_list, timeline_list):
        effect_scene_list.append({"start": scene_start, "timeline": timeline})
        film_scene_list.append({"start": scene_start, "seconds": len(track) / OUTPUT_SAMPLE_RATE, "timeline": timeline})
        scene_start += len(track) / OUTPUT_SAMPLE_RATE
    voice_track = np.concatenate(track_list)
    sound_track = add_sound_effects(scene_list=effect_scene_list, track=voice_track,
                                    sound_set=studio_project_service.find_sound_set(project))

    # 4. The clips and the voice joined into the one video; a scene that plays its recording's own sound has the music off.
    report("join", 0, 1, "Joining the video")
    video_path = preview_dir / video_name
    _join(clip_list=clip_path_list, track=sound_track, video_path=video_path, work_dir=work_dir,
          music=str(project.get("music") or ""), voice_effect=str(project.get("voiceEffect") or ""),
          film_sound_plan=build_film_sound_plan(scene_list=film_scene_list), voice_samples=voice_track)
    shutil.rmtree(work_dir, ignore_errors=True)
    video_seconds = round(sum(len(track) for track in track_list) / OUTPUT_SAMPLE_RATE, 2)
    work_seconds = round(time.monotonic() - started, 2)

    return {"videoSeconds": video_seconds, "workSeconds": work_seconds,
            "workPerVideoSecond": round(work_seconds / video_seconds, 3) if video_seconds else 0.0,
            "voiceNotes": build_voice_notes(scene_list=scene_list, timing_list=timing_list)}


def _run_job(job: dict,
             project: dict,
             projects_dir: Path,
             draft_engine: str) -> None:

    def report(phase: str,
               done: int,
               total: int,
               message: str) -> None:
        with JOB_LOCK:
            job.update({"phase": phase, "done": done, "total": total, "message": message})

    try:
        with RUN_LOCK:
            outcome = make_preview(project=project, projects_dir=projects_dir, report=report,
                                   video_name=SCENE_VIDEO_FILE_NAME if job.get("sceneId") else VIDEO_FILE_NAME,
                                   draft_engine=draft_engine)
        with JOB_LOCK:
            note_text = ""
            for note in outcome.get("voiceNotes", []):
                note_text += f" {note}."
            job.update({"status": "done", "phase": "done", "message": f"The preview is ready.{note_text}", **outcome})
    except Exception as error:      # any failure is the owner's to read, never a silent hang of the page's progress
        with JOB_LOCK:
            job.update({"status": "failed", "message": str(error) or error.__class__.__name__})


def find_default_draft_engine(language: str) -> str:
    """Give me the voice a draft speaks in when the person chose none: VelvetVoice for English, Kokoro for every other language,
    since VelvetVoice speaks English only."""

    return DEFAULT_DRAFT_ENGINE if language == KOKORO_LANGUAGE else KOKORO_ENGINE


def start_preview(project: dict,
                  projects_dir: Path,
                  scene_id: str = "",
                  draft_engine: str = "") -> dict:
    """Start the project's fast preview in the background and give back its job; with a `scene_id`, the preview is that
    scene alone, and `draft_engine` is the voice the English narrator drafts in (Kokoro or VelvetVoice; empty for the
    default of the project's language). A preview of this project that is still running is handed back as it is, never
    started twice."""

    if not draft_engine:
        draft_engine = find_default_draft_engine(language=project.get("language") or KOKORO_LANGUAGE)
    if draft_engine not in DRAFT_ENGINES:
        raise StudioRequestError(f"The studio has no draft voice {draft_engine!r}. Choose Kokoro or VelvetVoice.")
    if draft_engine == VELVET_ENGINE and (project.get("language") or KOKORO_LANGUAGE) != KOKORO_LANGUAGE:
        raise StudioRequestError("VelvetVoice speaks English only. Choose Kokoro for a project in another language.")
    if scene_id:
        chosen_list = [scene for scene in project["scenes"] if scene["id"] == scene_id]
        if not chosen_list:
            raise StudioRequestError(f"The project has no scene {scene_id!r}, so there is no scene to preview.")
        project = {**project, "scenes": chosen_list}
    with JOB_LOCK:
        running = JOB_DICT.get(project["folder"])
        if running and running["status"] == "running":
            return dict(running)
        job = {"status": "running", "phase": "voice", "done": 0, "total": len(project["scenes"]),
               "message": "Starting", "sceneCount": len(project["scenes"]), "sceneId": scene_id}
        JOB_DICT[project["folder"]] = job
    thread = threading.Thread(target=_run_job, args=(job, project, projects_dir, draft_engine), daemon=True)
    THREAD_DICT[project["folder"]] = thread
    thread.start()

    return dict(job)


def wait_for_job(project_folder: str) -> None:
    """Return when the project's newest preview job has ended; for the tests and for a caller that has nothing else to
    do (the page polls instead)."""

    thread = THREAD_DICT.get(project_folder)
    if thread is not None:
        thread.join()


def read_job(project_folder: str,
             projects_dir: Path) -> dict:
    """Give me the project's newest preview job; with none since the server started, the video made earlier if one is
    on disk, else an idle job."""

    with JOB_LOCK:
        job = JOB_DICT.get(project_folder)
        if job:
            return dict(job)
    if find_video(project_folder=project_folder, projects_dir=projects_dir) is not None:
        return {"status": "done", "phase": "done", "done": 1, "total": 1, "message": "The last preview"}

    return {"status": "idle", "phase": "", "done": 0, "total": 0, "message": ""}


def find_video(project_folder: str,
               projects_dir: Path) -> Path | None:
    """Give me the project's newest finished preview video, the whole video's or one scene's, or None when none was
    made: the page plays the preview it asked for last."""

    preview_dir = projects_dir / project_folder / PREVIEW_DIR_NAME
    made_list = [path for path in (preview_dir / VIDEO_FILE_NAME, preview_dir / SCENE_VIDEO_FILE_NAME) if path.is_file()]

    return max(made_list, key=lambda path: path.stat().st_mtime) if made_list else None
