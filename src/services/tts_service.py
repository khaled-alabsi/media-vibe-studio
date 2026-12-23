"""Have one animation's text spoken by the voice configured for its language, through the model server, cached by everything
that changes the sound; words a voice misreads are handed to it respelled, from the language's pronunciation list."""

from __future__ import annotations

import hashlib
import io
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile

import config
from models import speech_engine_names
from models.controlled_line_spec import ControlledLineSpec
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint_errors import ModelEndpointError
from models.speech_request import SpeechRequest
from services import draft_voice_file_service
from services import model_endpoint_client
from services import pocket_english_speech_service
from services import pronunciation_service
from services import speech_wire_service
from services import voice_personality_service
from services import word_recording_service
from utils import srt_utils

CACHE_DIR = config.PLAYBOOK_ROOT / ".cache" / "tts"          # one WAV per distinct (engine, voice, speed, text)
WORD_RECORDING_PEAK = 0.9                                     # a real recording's peak, near the voices' own
FACE_VOICE_LANGUAGE = "en"                                    # a presenter face's own voice speaks English only
CHATTERBOX_COPY_VOICE = "chatterbox-copy"                   # Chatterbox copying the owner's own recording (the page's choice)
SILENCE_LEVEL = 0.01                                          # samples quieter than this at the ends are trimmed
EDGE_PAD_S = 0.04                                             # sound kept before the first and after the last loud sample
LINE_FORMAT = 3                                               # how a written line is made (trim, level, fade); raise it when that changes, so cached lines are made again
LINE_FADE_OUT_S = 0.07                                       # the end of every written line fades to silence over this long
LINE_TARGET_DB = -18.0                                        # every written line's voiced part is brought to this RMS level
LINE_PEAK_LIMIT = 0.95                                        # the gain never lifts a line's peak above this (full scale is 1.0)
LINE_PIECE_S = 0.02                                           # a line's loudness is read in pieces this long
LINE_VOICED_SHARE = 0.1                                       # a piece is voiced when its RMS is above this share of the loudest piece's
SPEECH_PATH = "audio/speech"                                  # where a model server takes a request for speech
SERVER_REFUSAL_PREFIX = "NarrationUnavailable: "              # how a model server words its refusal of a voice it cannot speak
# the sound the owner chose for a new technical term: about three semitones deeper (the pitch lowered by playing at
# 0.84 of the rate, the tempo then restored), a double echo, and louder; `{rate}` is the term's own sample rate
TERM_EFFECT = ("asetrate={rate}*0.84,aresample={rate},atempo=1.19,"
               "aecho=0.8:0.6:120|260:0.45|0.25,volume=1.6")
# the words leading to a new term slow down at their end, as a speaker does before a reveal: the owner heard the term
# come in "fast", with no build-up ("you start fast, then slow, then pause, then the terminology")
LEAD_IN_SLOW_S = 1.2                                          # the lead-in's last seconds that slow down
LEAD_IN_SLOW_SHARE = 0.5                                      # never more than this share of the lead-in
LEAD_IN_TEMPO = 0.8                                           # their pace, the pitch kept


class NarrationUnavailable(RuntimeError):
    """The language has no engine, or the voice cannot be spoken; the message names the fix."""


def split_chatterbox_voice(voice: str) -> tuple[str, float]:
    """Give me a Chatterbox voice without its speed and the speed it is spoken at: `chatterbox-copy@1.15` is the owner's
    copied voice at 1.15 times the pace; `chatterbox-copy` alone speaks at the settings' `cloneSpeed`, as the owner heard
    and chose it; any other voice speaks at 1.0."""

    base, separator, text = voice.partition("@")
    if not separator:
        return voice, (config.settings.narration.pocket_english.clone_speed if base == CHATTERBOX_COPY_VOICE else 1.0)
    try:
        factor = float(text)
    except ValueError:
        factor = 0.0
    if factor <= 0:
        raise NarrationUnavailable(f"the speed after @ in {voice!r} must be a number above 0, such as {base}@1.15")

    return base, factor


def find_final_engine(voice: str,
                      language: str) -> str:
    """Give me the engine that speaks the narrator's `voice` in the full video: the owner's cloned voices have their own
    engine whatever the language has (as `_build_speech_request` sends them), every other voice is spoken by the language's."""

    named_engine, voice = split_engine_voice(voice)
    if named_engine:
        return named_engine
    if voice in speech_engine_names.NANO_VOICES:
        return speech_engine_names.NANO_ENGINE
    if pocket_english_speech_service.is_pocket_english_voice(voice):
        return speech_engine_names.POCKET_ENGLISH_ENGINE
    if voice.partition("@")[0] == CHATTERBOX_COPY_VOICE:
        return speech_engine_names.CHATTERBOX_ENGINE

    return find_voice(language)[0]


def find_voice_speed(voice: str,
                     engine: str) -> float:
    """Give me the speed the full video speaks the narrator's `voice` at under `engine`, before the language's pace: the
    speed after its `@`, else the voice's own default (1.25 for the owner's copied voices, 1.0 for every other)."""

    if engine == speech_engine_names.CHATTERBOX_ENGINE:
        return split_chatterbox_voice(voice)[1]
    if engine == speech_engine_names.POCKET_ENGLISH_ENGINE:
        return pocket_english_speech_service.split_voice_speed(voice)[1]

    return 1.0


def find_draft_voice(final_voice: str,
                     language: str) -> tuple[str, float]:
    """Give me the voice a draft speaks the narrator's final voice in, and how many times as long the final voice speaks the
    same words as that draft voice at speed 1.0 (its pace). A final voice with a measured entry in the file of draft paces
    (`draft_voice_file_service`) is drafted in the entry's Kokoro stand-in; any other voice is drafted as it is, at pace 1.0.
    A project that sets the final voice's own speed (`chatterbox-copy@1.15`) rescales the pace: speaking 1.15 instead of the
    measured 1.25 lasts 1.25 / 1.15 times as long."""

    engine = find_final_engine(voice=final_voice, language=language)
    entry = draft_voice_file_service.find_entry(voice=final_voice.partition("@")[0], engine=engine)
    if entry is None:
        return final_voice, 1.0

    return entry.kokoro_voice, entry.pace * entry.measured_speed / find_voice_speed(voice=final_voice, engine=engine)


def build_unknown_engine_message(engine: str) -> str:
    """Give me the sentence that refuses the narration engine `engine`, and names the engines there are."""

    engine_name_list = sorted(speech_engine_names.ENGINE_NAMES)
    if engine in speech_engine_names.RETIRED_ENGINE_REASON_DICT:
        return (f"the narration engine {engine!r} was removed: {speech_engine_names.RETIRED_ENGINE_REASON_DICT[engine]}; "
                f"set another engine, one of {engine_name_list}")

    return f"unknown narration engine {engine!r}; known: {engine_name_list}"


def split_engine_voice(voice: str) -> tuple[str, str]:
    """Give me the engine a project's voice names and the voice without it: `zonos3:default_34370fd91e3484ef` is the engine
    `zonos3` and its voice; a voice with no engine in front of it (`bf_emma`, `clone:mum`, `pocket-jean@1.2`) gives an
    empty engine, and the language's engine speaks it. A voice of a removed engine (`qwen3-tts:Ryan`) is refused by name."""

    engine, separator, rest = voice.partition(":")
    if separator and engine in speech_engine_names.RETIRED_ENGINE_REASON_DICT:
        raise NarrationUnavailable(build_unknown_engine_message(engine=engine))
    if separator and engine in speech_engine_names.ENGINE_NAMES:
        return engine, rest

    return "", voice


def _trim_silence(samples: np.ndarray,
                  sample_rate: int) -> np.ndarray:
    loud = np.flatnonzero(np.abs(samples) > SILENCE_LEVEL)
    if loud.size == 0:
        return samples
    pad = int(EDGE_PAD_S * sample_rate)

    return samples[max(0, loud[0] - pad): min(len(samples), loud[-1] + pad + 1)]


def _fade_out_end(samples: np.ndarray,
                  sample_rate: int) -> np.ndarray:
    """Give me the line with its last `LINE_FADE_OUT_S` fading to silence, then the quiet room (`EDGE_PAD_S`) a line whose
    sound ran to its last sample lacks: a voice model stops a take at its end mark with no fade, which is heard as the sound
    being cut off, and the next line would start on that tail."""

    loud = np.flatnonzero(np.abs(samples) > SILENCE_LEVEL)
    if loud.size == 0:
        return samples
    fade_length = min(len(samples), int(LINE_FADE_OUT_S * sample_rate))
    fade_curve = 0.5 * (1.0 + np.cos(np.pi * np.arange(1, fade_length + 1) / fade_length))   # 1 falling to 0 at the last sample
    faded = samples.copy()
    faded[-fade_length:] = faded[-fade_length:] * fade_curve
    missing_room = loud[-1] + int(EDGE_PAD_S * sample_rate) + 1 - len(samples)

    return np.concatenate([faded, np.zeros(max(0, missing_room), dtype=samples.dtype)])


def _level_line(samples: np.ndarray,
                sample_rate: int) -> np.ndarray:
    """Give me the line brought to `LINE_TARGET_DB` over its voiced part (the pieces above `LINE_VOICED_SHARE` of the loudest
    piece), so neighbouring lines of one voice sound equally loud; the gain stops where the line's peak reaches
    `LINE_PEAK_LIMIT`, and a line with no sound is left as it is."""

    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if peak <= SILENCE_LEVEL:
        return samples
    piece_length = max(1, int(LINE_PIECE_S * sample_rate))
    piece_count = max(1, len(samples) // piece_length)
    piece_array = samples[:piece_count * piece_length].reshape(piece_count, -1).astype(np.float64)
    piece_rms_array = np.sqrt((piece_array ** 2).mean(axis=1))
    voiced_rms_array = piece_rms_array[piece_rms_array > LINE_VOICED_SHARE * piece_rms_array.max()]
    voiced_rms = float(np.sqrt((voiced_rms_array ** 2).mean()))        # the voiced part's RMS
    target_rms = 10 ** (LINE_TARGET_DB / 20)
    target_gain = target_rms / voiced_rms
    peak_gain = LINE_PEAK_LIMIT / peak
    gain = min(target_gain, peak_gain)

    return (samples * gain).astype(samples.dtype)


def find_voice(language: str) -> tuple[str, str]:
    """Give me the (engine, voice) configured for a language, or say which setting is missing."""

    narration = config.settings.narration
    if language not in narration.engines or language not in narration.voices:
        raise NarrationUnavailable(f"no narration engine and voice for language {language!r}: set "
                                   f"`narration.engines.{language}` and `narration.voices.{language}`")
    engine = narration.engines[language]
    if engine not in speech_engine_names.ENGINE_NAMES:
        raise NarrationUnavailable(build_unknown_engine_message(engine=engine))

    return engine, narration.voices[language]


def find_speaker_languages(characters: list[dict],
                           language: str) -> dict[str, str]:
    """Give me the language each speaker talks in: the video's for the narrator, a character's own `language` when it
    has one (a native who says the words a lesson teaches), else the video's."""

    languages = {"narrator": language}
    for character in characters:
        languages[character["id"]] = character.get("language") or language

    return languages


def find_narrator_voice(language: str,
                        face_voice: str = "") -> str:
    """Give me the voice the narrator speaks in: the presenter face's own Kokoro voice (`face_voice`) when the narration
    is English and its engine takes a Kokoro voice, else the language's narrator voice."""

    engine, language_voice = find_voice(language)
    if split_engine_voice(face_voice)[0]:
        return face_voice                                     # a voice the page chose with its own engine, in any language
    if face_voice in speech_engine_names.NANO_VOICES and language == FACE_VOICE_LANGUAGE:
        return face_voice                                     # the owner's cloned voice, whichever engine the language has
    if pocket_english_speech_service.is_pocket_english_voice(face_voice) and language == FACE_VOICE_LANGUAGE:
        return face_voice                                     # a Pocket TTS voice the page offers, whichever engine the language has
    if face_voice.partition("@")[0] == CHATTERBOX_COPY_VOICE and language == FACE_VOICE_LANGUAGE:
        return face_voice                                     # the owner's voice copied by Chatterbox, whichever engine the language has
    if face_voice and language == FACE_VOICE_LANGUAGE and engine in speech_engine_names.KOKORO_VOICE_ENGINES:
        return face_voice

    return language_voice


def find_speaker_voices(characters: list[dict],
                        language: str,
                        face_voice: str = "",
                        face_looks: dict[str, dict[str, str]] | None = None) -> dict[str, str]:
    """Give me each speaker's voice: the narrator's (the presenter face's own when `face_voice` applies), and for each
    character in order the next unused voice of its kind in the language it talks in; a character whose kind has no
    voice left speaks in that language's narrator voice, said on the console. A character shown by a face of
    `face_looks` (its `sex` and Kokoro `voice_id`) speaks in that face's own voice when it talks the video's English
    and the engine takes one, and in the kind of voice the face's sex says in any other case."""

    narrator_voice = find_narrator_voice(language=language, face_voice=face_voice)
    used = {narrator_voice}
    voices = {"narrator": narrator_voice}
    speaker_languages = find_speaker_languages(characters=characters, language=language)
    for character in characters:
        character_language = speaker_languages[character["id"]]
        character_engine, fallback_voice = find_voice(character_language)
        face_look = (face_looks or {}).get(character.get("face") or "", {})
        face_character_voice = face_look.get("voice_id", "")
        if (face_character_voice and character_language == FACE_VOICE_LANGUAGE
                and character_engine in speech_engine_names.KOKORO_VOICE_ENGINES and face_character_voice not in used):
            voices[character["id"]] = face_character_voice
            used.add(face_character_voice)
            continue
        voice_kind = face_look.get("sex") or character["voice"]
        pools = config.settings.narration.character_voices.get(character_language, {})
        free = [voice for voice in pools.get(voice_kind, []) if voice not in used]
        if not free:
            print(f"note: {character['name']} speaks in the {character_language!r} narrator's voice: no other "
                  f"{voice_kind} voice is set for {character_language!r} (`narration.character_voices`)")
        voices[character["id"]] = free[0] if free else fallback_voice
        used.add(voices[character["id"]])

    return voices


def _find_single_word_recording(text: str,
                                language: str,
                                speaker: str) -> Path | None:
    """Give me the WAV of a one-word line from `speaker`'s real recording, at the loudness the voices speak at (its
    peak at WORD_RECORDING_PEAK); None when the line is more than one word or the speaker never recorded it."""

    word = word_recording_service.find_single_word(text)
    if word is None:
        return None
    recording = word_recording_service.find_word_recording(language=language, speaker=speaker, word=word)
    if recording is None:
        return None
    target = CACHE_DIR / f"word-{language}-{speaker}-{recording.stem}.wav"
    if target.is_file():
        return target
    samples, sample_rate = soundfile.read(recording, dtype="float32")
    peak = float(np.max(np.abs(samples))) or 1.0
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".partial.wav")
    soundfile.write(partial, samples * (WORD_RECORDING_PEAK / peak), sample_rate, subtype="PCM_16")
    partial.replace(target)

    return target


def _write_trimmed_animation(target: Path,
                        samples: np.ndarray,
                        sample_rate: int) -> None:
    """Write `samples` to `target` at the loudness every line has, without the silence at its ends, and with its end faded out;
    the file appears only once it is whole. The line is brought to its loudness before its ends are cut, so a quiet take
    keeps the soft last sound of its last word, which lies under `SILENCE_LEVEL` as the take comes back."""

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".partial.wav")
    trimmed = _trim_silence(_level_line(samples, sample_rate), sample_rate)
    soundfile.write(partial, _fade_out_end(trimmed, sample_rate), sample_rate, subtype="PCM_16")
    partial.replace(target)


def _build_speech_request(engine: str,
                          voice: str,
                          speed: float,
                          language: str,
                          mood: str,
                          text: str,
                          personality: str = "",
                          seed: int | None = None) -> SpeechRequest:
    """Give me the animation as a server is asked for it: the mood only for an engine that acts it, and Chatterbox's delivery
    from the settings of that mood (the voice personality's own when `personality` names one), so a server far from this
    machine's settings speaks it the same way; ZONOS3-Mini is sent the personality's name. ZONOS3-Mini and VelvetVoice
    are also sent the line's own `seed` (its voice take) when there is one; every other engine is sent none. A Nano voice
    (`owner-nano`) is spoken by the Nano engine, and a Pocket TTS voice (`pocket-jean`) by English Pocket TTS, whatever engine
    the language has. A voice that names its engine (`zonos3:...`) is spoken by that engine, sent without the name."""

    named_engine, voice = split_engine_voice(voice)
    if named_engine:
        engine = named_engine
    elif voice in speech_engine_names.NANO_VOICES:
        engine = speech_engine_names.NANO_ENGINE
    elif pocket_english_speech_service.is_pocket_english_voice(voice):
        engine = speech_engine_names.POCKET_ENGLISH_ENGINE
    elif voice.partition("@")[0] == CHATTERBOX_COPY_VOICE:
        engine = speech_engine_names.CHATTERBOX_ENGINE
    if engine == speech_engine_names.POCKET_ENGLISH_ENGINE:
        # it says digits wrong, so it is given number words; a changed line is a new request, so no old sound is reused
        text = pocket_english_speech_service.build_spoken_text(text=text)
    if engine == speech_engine_names.CHATTERBOX_ENGINE:
        # how lively Chatterbox speaks the mood, from the settings or from the voice personality for the moods it sets
        mood_settings = voice_personality_service.find_chatterbox_moods(personality=personality).get(mood)
        if mood_settings is None:
            raise NarrationUnavailable(f"Chatterbox has no delivery for the mood {mood!r}: set "
                                       f"`narration.chatterboxMoods.{mood}` in playbook.default.json")

        return SpeechRequest(engine=engine, voice=voice, text=text, speed=speed, language=language, mood=mood,
                             exaggeration=mood_settings.exaggeration, cfg_weight=mood_settings.cfg_weight)

    steer = None
    if engine == speech_engine_names.ZONOS3_ENGINE:
        # the steer is sent with the request, so a changed steer is a new request and the sound cached for the old one is not reused
        steer = voice_personality_service.find_zonos3_steer(personality=personality)
        if seed is None:
            # sent with the request too, so a changed seed is a new sound in the cache
            seed = config.settings.narration.zonos3.voice_seeds.get(voice)
        if mood == "neutral":
            mood = config.settings.narration.zonos3.voice_moods.get(voice, mood)

    return SpeechRequest(engine=engine, voice=voice, text=text, speed=speed, language=language,
                         mood=mood if engine in speech_engine_names.MOOD_ENGINES else "",
                         personality=personality if engine in speech_engine_names.PERSONALITY_ENGINES else "", steer=steer,
                         seed=seed if engine in speech_engine_names.TAKE_ENGINES else None)


def _speak_animation_through_server(endpoint: ModelEndpointSpec,
                               request: SpeechRequest) -> Path:
    """Give me the WAV of the animation a model server speaks, cached under `LINE_FORMAT`, the server's URL and the whole
    request body: a new format, a new URL, or a changed request, is a new sound."""

    body = speech_wire_service.build_speech_request_body(request=request, model=request.engine)
    key = hashlib.sha256(f"{LINE_FORMAT}|{endpoint.base_url}|{json.dumps(body, sort_keys=True)}".encode("utf-8")).hexdigest()[:24]
    target = CACHE_DIR / f"{key}.wav"
    if target.is_file():
        return target
    try:
        wav = model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path=SPEECH_PATH, body=body)
    except ModelEndpointError as refused:
        # a voice the server cannot speak says why in a plain sentence (a locked model, a missing recording): that
        # sentence is what the caller shows, not the URL and the status around it
        if refused.status == 500 and refused.detail.startswith(SERVER_REFUSAL_PREFIX):
            raise NarrationUnavailable(refused.detail.removeprefix(SERVER_REFUSAL_PREFIX)) from refused
        raise
    try:
        samples, sample_rate = soundfile.read(file=io.BytesIO(wav), dtype="float32")
    except soundfile.LibsndfileError as not_audio:
        raise ModelEndpointError(url=f"{endpoint.base_url}/{SPEECH_PATH}", status=200,
                                 detail=f"the answer is not a WAV file: {not_audio}") from not_audio
    if samples.ndim > 1:
        samples = samples.mean(axis=1)
    _write_trimmed_animation(target=target, samples=samples, sample_rate=int(sample_rate))

    return target


def _find_voice_pace(voice: str,
                     language: str) -> float:
    """Give me the pace `voice` is spoken at: its own from `narration.zonos3.voiceSpeeds`, else the profile's for `language`."""

    narration = config.settings.narration
    _, bare_voice = split_engine_voice(voice)
    profile_speed = narration.language_speeds.get(language, narration.speed)

    return narration.zonos3.voice_speeds.get(bare_voice, profile_speed)


def speak_animation(text: str,
               language: str,
               mood: str = "calm",
               voice: str | None = None,
               speed_factor: float = 1.0,
               personality: str = "",
               seed: int | None = None) -> Path:
    """Give me the WAV of one animation spoken in `language` and `mood`, in `voice` (the narrator's when None), trimmed of
    edge silence; made once per distinct input. `seed` is the line's own voice take: a ZONOS3-Mini voice speaks the line with
    it, another take is another sound, and any other engine ignores it. The model server of `providers.speech.url` speaks it; NarrationUnavailable
    naming that setting when none is set. `speed_factor` times the language's pace makes a line that was misspoken sound
    again, since a voice that answers the same request with the same sound would give the same mistake. With a voice
    personality, each mood is spoken with its settings and its speed times the voice's pace."""

    engine, narrator_voice = find_voice(language)
    voice = voice or narrator_voice
    narration = config.settings.narration
    word_speaker = narration.word_speakers.get(voice)
    if word_speaker:
        recording = _find_single_word_recording(text=text, language=language, speaker=word_speaker)
        if recording is not None:
            return recording
    speed = (_find_voice_pace(voice=voice, language=language) * speed_factor
             * voice_personality_service.find_speed(personality=personality))
    # the voice is given the pronunciation list's respelling of each word it misreads ("eigenvector" said "eyegunvector");
    # the caller keeps `text` as written for the subtitles, and the animation is cached under what the voice was given
    spoken_text = pronunciation_service.build_voice_text(text=text, language=language)
    return _speak_through_speech_server(engine=engine, voice=voice, speed=speed, language=language, mood=mood,
                                        text=spoken_text, personality=personality, seed=seed)


def speak_controlled_line(text: str,
                          voice: str,
                          language: str,
                          numbers: ControlledLineSpec) -> Path:
    """Give me the WAV of one line ZONOS3-Mini speaks with its own voice numbers, seed and word spans (`numbers`), as one request to the
    speech server (a line is never cut into sentences, since its spans are by character place), cached under the server's URL
    and the whole request. `voice` is a ZONOS3-Mini voice, with or without the `zonos3:` in front of it."""

    speech_endpoint_list = model_endpoint_client.find_endpoints(kind="speech")
    if not speech_endpoint_list:
        raise NarrationUnavailable(model_endpoint_client.describe_missing_url(kind="speech"))
    named_engine, voice = split_engine_voice(voice)
    if named_engine and named_engine != speech_engine_names.ZONOS3_ENGINE:
        raise NarrationUnavailable(f"only ZONOS3-Mini takes a line's own voice numbers, seed and word spans, not "
                                   f"{named_engine!r}: set the style's voice to a ZONOS3-Mini voice")
    steer = numbers.steer
    if steer is None:
        steer = voice_personality_service.find_zonos3_steer(personality="")
    request = SpeechRequest(engine=speech_engine_names.ZONOS3_ENGINE, voice=voice, text=text, speed=1.0,
                            language=language, mood="", controls=numbers.controls, seed=numbers.seed, control_spans=numbers.control_spans,
                            steer=steer)

    return _speak_animation_through_server(endpoint=speech_endpoint_list[0], request=request)


def _speak_through_speech_server(engine: str,
                                 voice: str,
                                 speed: float,
                                 language: str,
                                 mood: str,
                                 text: str,
                                 personality: str = "",
                                 seed: int | None = None) -> Path:
    speech_endpoint_list = model_endpoint_client.find_endpoints(kind="speech")
    if not speech_endpoint_list:
        raise NarrationUnavailable(model_endpoint_client.describe_missing_url(kind="speech"))
    sentence_list = split_sentences(text)
    path_list = [_speak_animation_through_server(endpoint=speech_endpoint_list[0], request=_build_speech_request(
        engine=engine, voice=voice, speed=speed, language=language, mood=mood, text=sentence,
        personality=personality, seed=seed)) for sentence in sentence_list]

    return path_list[0] if len(path_list) == 1 else _join_sentences(path_list=path_list)


SENTENCE_END = re.compile(r"(?<=[.!?])" + srt_utils.NOT_IN_GERMAN_DATE   # a stop, a space, then a capital or a number,
                          + r"\s+(?=[A-Z0-9ÄÖÜÇŞİĞ\"“(])")             # never between "12." and "Dezember"


def split_sentences(text: str) -> list[str]:
    """Give me `text` cut into its sentences: at a full stop, a question or an exclamation mark followed by a space and a
    capital or a number ("3.5" and "e.g. this" stay whole); a text of one sentence comes back alone."""

    return [sentence for sentence in SENTENCE_END.split(text.strip()) if sentence] or [text]


def _join_sentences(path_list: list[Path]) -> Path:
    """Give me one WAV of the sentences' WAVs in order with `narration.sentence_gap_s` of silence between two: a voice that
    reads them as one text leaves a pause a listener does not hear; made once per distinct list and gap."""

    gap_s = config.settings.narration.sentence_gap_s
    key = hashlib.sha256(f"{gap_s}|{'|'.join(path.name for path in path_list)}".encode("utf-8")).hexdigest()[:24]
    target = CACHE_DIR / f"joined-{key}.wav"
    if target.is_file():
        return target
    piece_list, rate = [], None
    for path in path_list:
        samples, piece_rate = soundfile.read(path, dtype="float32")
        if rate is not None and piece_rate != rate:
            raise NarrationUnavailable(f"the sentences came back at {rate} and {piece_rate} Hz; one voice gives one rate")
        rate = piece_rate
        if piece_list:
            piece_list.append(np.zeros(int(round(gap_s * rate)), dtype=np.float32))
        piece_list.append(samples if samples.ndim == 1 else samples.mean(axis=1))
    partial = target.with_suffix(".partial.wav")
    soundfile.write(partial, np.concatenate(piece_list), rate)
    partial.replace(target)

    return target


def speak_with_engine(engine: str,
                      voice: str,
                      text: str,
                      language: str,
                      mood: str = "calm",
                      speed_factor: float = 1.0,
                      personality: str = "") -> Path:
    """Give me the WAV of `text` spoken by the named engine in `voice` at the language's speed times `speed_factor` (and the
    voice personality's speed), through the model server of `providers.speech.url`: for a caller that picks the engine itself
    (the studio's fast voice, Kokoro). NarrationUnavailable naming the setting when no server is named."""

    # the same respellings the video's own narration uses, so the studio's voice says "Ti" and the rest as the list says
    spoken_text = pronunciation_service.build_voice_text(text=text, language=language)
    speed = (_find_voice_pace(voice=voice, language=language) * speed_factor
             * voice_personality_service.find_speed(personality=personality))

    return _speak_through_speech_server(engine=engine, voice=voice, speed=speed, language=language, mood=mood,
                                        text=spoken_text, personality=personality)


def find_term_voice(language: str,
                    voice: str | None) -> str | None:
    """Give me the voice a new term is said in: the language's term voice, unless the animation's speaker already speaks in
    it (then the narrator's), or none is set (then the speaker's own)."""

    term_voice = config.settings.narration.term_voices.get(language)
    if term_voice is None:
        return voice
    if term_voice == voice:
        return find_voice(language)[1]

    return term_voice


def speak_lead_in(text: str,
                  language: str,
                  mood: str = "calm",
                  voice: str | None = None,
                  speed_factor: float = 1.0,
                  personality: str = "",
                  seed: int | None = None) -> Path:
    """Give me the WAV of the words leading to a new term, their last second or so slowed down with the pitch kept;
    made once per distinct input. `seed` is the line's voice take, as `speak_animation` takes it."""

    spoken = speak_animation(text=text, language=language, mood=mood, voice=voice, speed_factor=speed_factor,
                             personality=personality, seed=seed)
    info = soundfile.info(spoken)
    cut = max(0.0, info.duration - min(LEAD_IN_SLOW_S, info.duration * LEAD_IN_SLOW_SHARE))
    graph = (f"[0]atrim=0:{cut:.3f},asetpts=N/SR/TB[a];[0]atrim={cut:.3f},asetpts=N/SR/TB,atempo={LEAD_IN_TEMPO}[b];"
             "[a][b]concat=n=2:v=0:a=1")
    key = hashlib.sha256(f"{spoken.name}|{graph}".encode("utf-8")).hexdigest()[:24]
    target = CACHE_DIR / f"lead-in-{key}.wav"
    if target.is_file():
        return target
    partial = target.with_suffix(".partial.wav")
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(spoken), "-filter_complex", graph,
               "-ar", str(info.samplerate), "-ac", "1", "-c:a", "pcm_s16le", str(partial)]
    subprocess.run(args=command, check=True, capture_output=True)
    partial.replace(target)

    return target


def speak_term(text: str,
               language: str,
               mood: str = "calm",
               voice: str | None = None,
               speed_factor: float = 1.0,
               personality: str = "") -> Path:
    """Give me the WAV of a new technical term spoken like an animation, then said deeper, louder and with an echo, at the
    voice's own sample rate; made once per distinct input."""

    spoken_term = speak_animation(text=text, language=language, mood=mood, voice=voice, speed_factor=speed_factor,
                                  personality=personality)
    sample_rate = soundfile.info(spoken_term).samplerate
    effect = TERM_EFFECT.format(rate=sample_rate)
    # the spoken term's file name already stands for everything that made its sound
    key = hashlib.sha256(f"{spoken_term.name}|{effect}".encode("utf-8")).hexdigest()[:24]
    target = CACHE_DIR / f"term-{key}.wav"
    if target.is_file():
        return target
    partial = target.with_suffix(".partial.wav")
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(spoken_term), "-af", effect, "-ar", str(sample_rate),
               "-ac", "1", "-c:a", "pcm_s16le", str(partial)]
    subprocess.run(args=command, check=True, capture_output=True)
    partial.replace(target)

    return target
