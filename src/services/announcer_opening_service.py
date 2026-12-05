"""Narrate a scene that has an announcer style: each animation is a line of the opening, spoken by the voice server with its
kind's voice numbers and seed (the typed name's word with the kind's numbers for a shouted name), checked by the speech reader
(the words, and the name by how close its letters are to what the reader wrote), spoken again with the next seed when it was
not heard right, mixed with the style's sounds and music, and kept: an opening whose lines, kinds, names, style and server are
unchanged is not spoken again.

The scene's timing has the same shape as `narration_service`'s, so the later phases read it the same way."""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import re
import tempfile
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
import soundfile

import config
from models import voice_line_check_result
from models.announcer_mix_result import AnnouncerMixResult
from models.announcer_scene_target import AnnouncerSceneTargetSpec
from models.announcer_spoken_line import AnnouncerSpokenLineSpec
from models.announcer_style import AnnouncerKindSpec
from models.announcer_style import AnnouncerStyleSpec
from models.announcer_style_errors import AnnouncerOpeningRefused
from models.controlled_line_spec import ControlledLineSpec
from models.voice_line_check_result import VoiceCheckRunState
from services import announcer_mix_service
from services import announcer_style_service
from services import model_endpoint_client
from services import tts_service
from services import voice_line_check_service

CACHE_DIR = config.PLAYBOOK_ROOT / ".cache" / "announcer"      # one finished opening and its record per distinct opening
NAME_MATCH_MIN = 0.7                                          # how close (0 to 1) the letters of the name heard must be to the name typed
SEED_STEP = 11                                                # each new saying of a line takes the kind's seed plus this many more
NAME_STATE_PASSED, NAME_STATE_FAILED, NAME_STATE_NOT_RUN = "passed", "failed", "not_run"
HEARD_WORD_PATTERN = re.compile(r"[\w']+")
SPEECH_KEPT_VERSION = 1                                       # raised when the opening is made another way, so an old kept sound is not used


@dataclasses.dataclass(frozen=True)
class _OpeningLine:
    """One animation of the scene as the opening speaks it."""

    number: int                                               # its place in the scene, from 1
    text: str                                                 # the words as written (the subtitles, the check)
    spoken_text: str                                          # the words the voice is given: the name in the spelling the person typed for it
    kind: AnnouncerKindSpec
    name: str                                                 # the name that is shouted; "" for none
    span_list: list[dict]                                     # the numbers on the name's word, as the voice server takes them


@dataclasses.dataclass(frozen=True)
class _SpokenOpeningLine:
    """What the voice and the speech reader made of one line: the saying that was kept."""

    wav_path: Path
    seed: int
    voice_check: dict | None                                  # the line's words check; None when the check is off
    name_check: dict | None                                   # the name's check; None for a line with no name


def _find_words(text: str) -> list[str]:
    return HEARD_WORD_PATTERN.findall(text.lower())


def measure_name_similarity(name: str,
                            heard_text: str) -> float:
    """Give me how close (0 to 1) the best stretch of `heard_text` is to `name`, letter by letter: the name's words are compared
    with every run of the heard words about as long, so "Quen" for "Qwen" is 0.75 and "Queen" is 0.67."""

    name_word_list, heard_word_list = _find_words(name), _find_words(heard_text)
    if not name_word_list or not heard_word_list:
        return 0.0
    target = " ".join(name_word_list)
    best = 0.0
    for span in {max(1, len(name_word_list) - 1), len(name_word_list), len(name_word_list) + 1}:
        for start in range(max(1, len(heard_word_list) - span + 1)):
            best = max(best, SequenceMatcher(None, target, " ".join(heard_word_list[start:start + span])).ratio())

    return best


def _read_lines(scene: dict,
                style: AnnouncerStyleSpec) -> list[_OpeningLine]:
    """Give me the scene's animations as the opening's lines; an animation with no kind of line, a kind the style does not have,
    or a name that is not among its words is refused by its number, before anything is spoken."""

    animation_list = scene.get("animations") or []
    if not animation_list:
        raise AnnouncerOpeningRefused(f"scene {scene.get('id')!r} has an announcer style but no animation to speak")
    line_list = []
    for number, animation in enumerate(animation_list, start=1):
        kind_id = animation.get("announcerKind") or ""
        if not kind_id:
            raise AnnouncerOpeningRefused(f"animation {number} of scene {scene.get('id')!r} has no kind of line: give it one of "
                                          f"{', '.join(kind.id for kind in style.kinds)}")
        kind = announcer_style_service.find_kind(style=style, kind=kind_id)
        text = animation["text"]
        name = (animation.get("announcerName") or "").strip()
        spelling = (animation.get("announcerSpelling") or "").strip() or name
        spoken_text, span_list = text, []
        if name:
            start = text.lower().find(name.lower())
            if start < 0:
                raise AnnouncerOpeningRefused(f"animation {number} of scene {scene.get('id')!r} names {name!r} as the name to shout, "
                                              f"but its words are {text!r}: the name must be one of them")
            spoken_text = text[:start] + spelling + text[start + len(name):]
            if kind.span_controls:
                span_list = [{"start": start, "end": start + len(spelling), "controls": kind.span_controls}]
        line_list.append(_OpeningLine(number=number, text=text, spoken_text=spoken_text, kind=kind, name=name, span_list=span_list))

    return line_list


def _build_key(style: AnnouncerStyleSpec,
               line_list: list[_OpeningLine],
               server_url: str,
               language: str,
               rate: int) -> str:
    """Give me the name a finished opening is kept under: it changes with the style file, each line's words, kind, name and
    spelling, the voice server, the language, the rate and the voice check's settings."""

    check = config.settings.narration.voice_line_check
    recipe = {"version": SPEECH_KEPT_VERSION, "style": style.model_dump(mode="json", by_alias=True), "server": server_url,
              "language": language, "rate": rate,
              "check": [check.is_on, check.max_respeak_count, check.min_match_share, check.max_extra_share],
              "lines": [[line.text, line.spoken_text, line.kind.id, line.name] for line in line_list]}

    return hashlib.sha256(json.dumps(recipe, sort_keys=True).encode("utf-8")).hexdigest()[:24]


def _check_name(line: _OpeningLine,
                heard_text: str) -> dict:
    similarity = measure_name_similarity(name=line.name, heard_text=heard_text)
    is_heard = similarity >= NAME_MATCH_MIN

    return {"state": NAME_STATE_PASSED if is_heard else NAME_STATE_FAILED, "name": line.name, "heard": heard_text,
            "similarity": round(similarity, 3),
            "detail": "" if is_heard else f"the reader wrote {heard_text!r}, which is not close enough to {line.name!r}"}


def _speak_line(line: _OpeningLine,
                style: AnnouncerStyleSpec,
                language: str,
                run_state: VoiceCheckRunState) -> _SpokenOpeningLine:
    """Give me the saying of `line` that was heard right, or when none was, the closest of the sayings the setting allows
    (`narration.voiceLineCheck.maxRespeakCount` more than the first): each new saying takes the kind's seed plus 11 more."""

    settings = config.settings.narration.voice_line_check
    saying_total = settings.max_respeak_count + 1 if settings.is_on else 1
    voice = f"{style.voice.engine}:{style.voice.voice}"
    best_score, best = None, None
    for attempt in range(1, saying_total + 1):
        seed = line.kind.seed + SEED_STEP * (attempt - 1)
        numbers = ControlledLineSpec(controls=line.kind.controls, seed=seed, control_spans=line.span_list or None)
        wav_path = tts_service.speak_controlled_line(text=line.spoken_text, voice=voice, language=language, numbers=numbers)
        if not settings.is_on:
            return _SpokenOpeningLine(wav_path=wav_path, seed=seed, voice_check=None, name_check=None)
        check = voice_line_check_service.check_voice_line(audio_path=wav_path, text=line.text, term=line.name, language=language,
                                                          run_state=run_state)
        if check.state == voice_line_check_result.STATE_NOT_RUN:
            name_check = ({"state": NAME_STATE_NOT_RUN, "name": line.name, "heard": "", "similarity": 0.0, "detail": check.detail}
                          if line.name else None)

            return _SpokenOpeningLine(wav_path=wav_path, seed=seed, voice_check=voice_line_check_service.build_result_dict(check),
                                      name_check=name_check)
        name_check = _check_name(line=line, heard_text=check.heard_text) if line.name else None
        is_name_heard = name_check is None or name_check["state"] == NAME_STATE_PASSED
        saying = (wav_path, seed, check, name_check)
        if check.state == voice_line_check_result.STATE_PASSED and is_name_heard:
            return _build_spoken_line(saying=saying, attempt_count=attempt)
        score = (is_name_heard, name_check["similarity"] if name_check else 0.0, check.match_share - check.extra_share)
        if best_score is None or score > best_score:
            best_score, best = score, saying

    return _build_spoken_line(saying=best, attempt_count=saying_total)


def _build_spoken_line(saying: tuple,
                       attempt_count: int) -> _SpokenOpeningLine:
    wav_path, seed, check, name_check = saying

    return _SpokenOpeningLine(wav_path=wav_path, seed=seed,
                              voice_check=voice_line_check_service.build_result_dict(dataclasses.replace(check, attempt_count=attempt_count)),
                              name_check=name_check)


def _read_wav(path: Path) -> tuple[np.ndarray, int]:
    samples, sample_rate = soundfile.read(path, dtype="float32")
    if samples.ndim > 1:
        samples = samples.mean(axis=1)

    return samples, int(sample_rate)


def _make_opening(style: AnnouncerStyleSpec,
                  line_list: list[_OpeningLine],
                  language: str,
                  rate: int,
                  run_state: VoiceCheckRunState,
                  key: str) -> None:
    """Speak and check every line, mix the opening, and keep its sound and its record under `key`."""

    spoken_list = [_speak_line(line=line, style=style, language=language, run_state=run_state) for line in line_list]
    spoken_audio_list = [_read_wav(path=spoken.wav_path) for spoken in spoken_list]
    mix_line_list = [AnnouncerSpokenLineSpec(kind=line.kind.id, samples=samples, sample_rate=sample_rate)
                     for line, (samples, sample_rate) in zip(line_list, spoken_audio_list)]
    with tempfile.TemporaryDirectory() as work_folder:
        mix: AnnouncerMixResult = announcer_mix_service.build_opening_mix(style=style, line_list=mix_line_list, rate=rate,
                                                                          work_dir=Path(work_folder))
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    soundfile.write(CACHE_DIR / f"{key}.wav", mix.samples, rate, subtype="PCM_16")
    record = {"totalSeconds": mix.total_seconds, "lineSpans": [list(span) for span in mix.line_span_list],
              "skippedCues": mix.skipped_cue_list, "loudnessBeforeLufs": mix.lufs_before,
              "lines": [{"seed": spoken.seed, "voiceCheck": spoken.voice_check, "nameCheck": spoken.name_check} for spoken in spoken_list]}
    half_written = CACHE_DIR / f"{key}.json.part"
    half_written.write_text(json.dumps(record, indent=1), encoding="utf-8")
    os.replace(half_written, CACHE_DIR / f"{key}.json")        # written last and whole: its file says the opening is whole


def _write_scene(scene: dict,
                 line_list: list[_OpeningLine],
                 record: dict,
                 finished: np.ndarray,
                 rate: int,
                 scene_path: Path,
                 output_root: Path,
                 lead_in_s: float,
                 is_kept: bool,
                 style: AnnouncerStyleSpec,
                 key: str) -> dict:
    """Write the scene's WAV (the lead-in's quiet, then the opening) and one WAV for each line, and give me the scene's timing."""

    scene_path.parent.mkdir(parents=True, exist_ok=True)
    scene_samples = np.concatenate([np.zeros(int(round(lead_in_s * rate)), dtype=np.float32), finished])
    soundfile.write(scene_path, scene_samples, rate, subtype="PCM_16")
    timed_list = []
    for line, (start, end), saying, animation in zip(line_list, record["lineSpans"], record["lines"], scene["animations"]):
        start, end = start + lead_in_s, end + lead_in_s
        animation_path = scene_path.parent / f"animation-{line.number:02d}.wav"
        soundfile.write(animation_path, scene_samples[int(round(start * rate)):int(round(end * rate))], rate, subtype="PCM_16")
        timed = {"index": line.number, "start": round(start, 3), "end": round(end, 3), "speechStart": round(start, 3),
                 "speechEnd": round(end, 3), "seconds": round(end - start, 3), "words": len(line.text.split()), "text": line.text,
                 "cue": animation.get("cue", ""), "speaker": animation.get("speaker") or "narrator",
                 "audio": animation_path.relative_to(output_root).as_posix(), "announcerKind": line.kind.id,
                 "announcerSeed": saying["seed"]}
        if saying["voiceCheck"] is not None:
            timed["voiceCheck"] = saying["voiceCheck"]
        if saying["nameCheck"] is not None:
            timed["nameCheck"] = saying["nameCheck"]
        timed_list.append(timed)

    return {"slug": scene["id"], "duration": round(len(scene_samples) / rate, 3), "sampleRate": rate,
            "audio": scene_path.relative_to(output_root).as_posix(), "animations": timed_list,
            "announcer": {"style": style.id, "key": key, "fromCache": is_kept, "skippedCues": record["skippedCues"],
                          "loudnessBeforeLufs": record["loudnessBeforeLufs"]}}


def check_scene(scene: dict) -> None:
    """Refuse by name a scene that cannot be spoken as an opening: a style that does not exist or names a sound the library lacks,
    an animation with no kind of line or a kind the style does not have, or a name to shout that is not among the animation's
    words. Nothing is spoken."""

    style = announcer_style_service.load_style(name=scene.get("announcer") or "")
    announcer_style_service.check_style_sounds(style=style)
    _read_lines(scene=scene, style=style)


def narrate_opening(scene: dict,
                    language: str,
                    output_root: Path,
                    target: AnnouncerSceneTargetSpec,
                    run_state: VoiceCheckRunState) -> dict:
    """Give me the timing of the scene `scene` (it names an announcer style, and each animation a kind of line, and a name to
    shout when it has one) with its sound written where `target` says, each line's beside it, at the target's rate and with its
    quiet before the opening. An opening already made with the same style, lines and server is not spoken again: its record says
    `fromCache`. The speech reader's results are in each line's `voiceCheck` and `nameCheck`, as phase 3's other lines'."""

    rate, scene_path, lead_in_s = target.rate, target.scene_path, target.lead_in_s
    style = announcer_style_service.load_style(name=scene.get("announcer") or "")
    announcer_style_service.check_style_sounds(style=style)
    line_list = _read_lines(scene=scene, style=style)
    speech_endpoint_list = model_endpoint_client.find_endpoints(kind="speech")
    if not speech_endpoint_list:
        raise tts_service.NarrationUnavailable(model_endpoint_client.describe_missing_url(kind="speech"))
    key = _build_key(style=style, line_list=line_list, server_url=speech_endpoint_list[0].base_url, language=language, rate=rate)
    is_kept = (CACHE_DIR / f"{key}.json").is_file() and (CACHE_DIR / f"{key}.wav").is_file()
    if not is_kept:
        _make_opening(style=style, line_list=line_list, language=language, rate=rate, run_state=run_state, key=key)
    record = json.loads((CACHE_DIR / f"{key}.json").read_text(encoding="utf-8"))
    finished, _ = _read_wav(path=CACHE_DIR / f"{key}.wav")

    return _write_scene(scene=scene, line_list=line_list, record=record, finished=finished, rate=rate, scene_path=scene_path,
                        output_root=output_root, lead_in_s=lead_in_s, is_kept=is_kept, style=style, key=key)
