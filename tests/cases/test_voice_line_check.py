"""The voice-line check: after a line is spoken, a speech-to-text server writes it down and the words heard are compared with
the words of the script line, so a voice that skips, repeats or garbles words is found where the line can still be spoken
again. A server that cannot be reached is its own state, never a pass."""

from __future__ import annotations

import contextlib
import dataclasses
import socket
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness
from support import model_server_fakes

import cli
import config
from model_server import http_server
from model_server.host_device import HostDevice
from model_server.host_handles import HostHandles
from models import voice_line_check_result
from models.voice_line_check_result import VoiceCheckRunState
from services import narration_service
from services import transcription_wire_service
from services import tts_service
from services import voice_line_check_service
from utils import spoken_number_utils
from utils import spoken_word_match_utils

RATE = 24000
LINE = "An eigenvector keeps its direction. Its eigenvalue says how much it stretches."


class _Transcriber:
    """A speech-to-text stand-in that answers the sentences it is given, one for each recording, and the last one for every
    recording after them; it writes down the language each recording was asked in."""

    def __init__(self,
                 answer_list: list[str]) -> None:
        self.answer_list = answer_list
        self.language_list: list[str] = []
        self.audio_start_list: list[bytes] = []

    def __call__(self,
                 audio_bytes: bytes,
                 language: str) -> str:
        position = min(len(self.language_list), len(self.answer_list) - 1)
        self.language_list.append(language)
        self.audio_start_list.append(audio_bytes[:4])

        return self.answer_list[position]


@contextlib.contextmanager
def _serving_transcriber(transcriber: _Transcriber):
    """Run a model server on a free port whose speech-to-text is `transcriber`, and point `providers.transcription.url` at
    it for the block; the other providers stay as they are."""

    handles = HostHandles(transcribe=transcriber, transcription_model_name=transcription_wire_service.TRANSCRIPTION_MODEL)
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDevice("cpu", "cpu"))
    server.log = lambda line: None
    saved_providers = config.settings.providers
    named_dict = {**saved_providers.model_dump(exclude_unset=True),
                  "transcription": {"url": f"http://127.0.0.1:{server.server_address[1]}/v1"}}
    with model_server_fakes.serving(server):
        config.settings.providers = config.Settings(**{"providers": named_dict}).providers
        try:
            yield transcriber
        finally:
            config.settings.providers = saved_providers


@contextlib.contextmanager
def _naming_transcription_url(url: str):
    """Set `providers.transcription.url` to `url` for the block ("" names no server)."""

    saved_providers = config.settings.providers
    named_dict = {**saved_providers.model_dump(exclude_unset=True), "transcription": {"url": url}}
    config.settings.providers = config.Settings(**{"providers": named_dict}).providers
    try:
        yield
    finally:
        config.settings.providers = saved_providers


def _find_closed_port_url() -> str:
    """A URL on this machine where nothing listens: a port that was free a moment ago, with no server on it."""

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]

    return f"http://127.0.0.1:{port}/v1"


def _write_recording() -> Path:
    path = Path(tempfile.mkdtemp()) / "animation.wav"
    soundfile.write(path, (0.3 * np.sin(2 * np.pi * 220 * np.arange(RATE) / RATE)).astype(np.float32), RATE,
                    subtype="PCM_16")

    return path


def _build_numbers(text: str,
                   language: str) -> list[str]:
    return spoken_word_match_utils.build_word_list(text=text, language=language)


# ---------------------------------------------------------------- numbers are compared by value


def test_english_number_words_and_digits_are_the_same_word():
    case_list = [("forty", "40"), ("Forty-five", "45"), ("three point five", "3.5"), ("one hundred and five", "105"),
                 ("two thousand twenty five", "2025"), ("nineteen eighty four", "1984"), ("twenty twenty", "2020"),
                 ("three million", "3 million"), ("thousand", "1000"), ("zero", "0"), ("1,000", "one thousand"),
                 ("3.50", "3.5"), ("forty percent", "40%")]
    for spoken, written in case_list:
        harness.check(f"{spoken!r} and {written!r} are one value",
                      _build_numbers(spoken, "en") == _build_numbers(written, "en"),
                      f"{_build_numbers(spoken, 'en')} vs {_build_numbers(written, 'en')}")
    harness.check("three spelled digits stay three numbers", _build_numbers("one two three", "en") == ["1", "2", "3"],
                  str(_build_numbers("one two three", "en")))
    harness.check("fifty fifty is not a year", _build_numbers("fifty fifty", "en") == ["50", "50"],
                  str(_build_numbers("fifty fifty", "en")))
    harness.check("a number inside words keeps the words", _build_numbers("Step forty of the plan", "en")
                  == ["step", "40", "of", "the", "plan"], str(_build_numbers("Step forty of the plan", "en")))


def test_german_number_words_and_digits_are_the_same_word():
    case_list = [("vierzig", "40"), ("einundzwanzig", "21"), ("drei Komma fünf", "3,5"), ("einhundert", "100"),
                 ("zweitausendfünfhundert", "2.500"), ("zwei Millionen", "2 Millionen"), ("zwölf", "12"),
                 ("dreißig", "30"), ("tausend", "1000"), ("hundertdreiundzwanzig", "123"), ("40 Prozent", "vierzig")]
    for spoken, written in case_list:
        harness.check(f"{spoken!r} and {written!r} are one value",
                      _build_numbers(spoken, "de") == _build_numbers(written, "de"),
                      f"{_build_numbers(spoken, 'de')} vs {_build_numbers(written, 'de')}")
    harness.check("the German article ein is not the number one", _build_numbers("ein Hund", "de") == ["ein", "hund"],
                  str(_build_numbers("ein Hund", "de")))
    harness.check("a German thousands dot is not a decimal point", _build_numbers("1.000", "de") == ["1000"],
                  str(_build_numbers("1.000", "de")))


def test_turkish_number_words_and_digits_are_the_same_word():
    case_list = [("kırk", "40"), ("kırk beş", "45"), ("yüz yirmi üç", "123"), ("iki bin", "2000"), ("bin", "1000"),
                 ("üç virgül beş", "3,5"), ("on iki", "12"), ("iki milyon", "2 milyon"), ("yüzde kırk", "40")]
    for spoken, written in case_list:
        harness.check(f"{spoken!r} and {written!r} are one value",
                      _build_numbers(spoken, "tr") == _build_numbers(written, "tr"),
                      f"{_build_numbers(spoken, 'tr')} vs {_build_numbers(written, 'tr')}")


def test_a_run_of_number_words_is_one_number_and_other_words_are_kept():
    harness.check("number words join into one value",
                  spoken_number_utils.build_number_word_list(word_list=["one", "hundred", "and", "five", "pages"],
                                                             language="en") == ["105", "pages"])
    harness.check("an unknown language reads digits only",
                  spoken_number_utils.build_number_word_list(word_list=["forty", "40"], language="fr") == ["forty", "40"])


# ---------------------------------------------------------------- the match measure


def test_a_line_heard_whole_matches_in_full():
    script = _build_numbers(LINE, "en")
    result = spoken_word_match_utils.measure_word_match(script_word_list=script, heard_word_list=list(script),
                                                        tolerated_word_set=frozenset())
    harness.check("every word is heard, nothing extra", (result.match_share, result.extra_share) == (1.0, 0.0),
                  str(result))


def test_a_skipped_sentence_and_a_line_said_twice_are_told_apart():
    script = _build_numbers(LINE, "en")
    skipped = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=_build_numbers("An eigenvector keeps its direction.", "en"),
        tolerated_word_set=frozenset())
    harness.check("half the words missing is a match share under one half", skipped.match_share < 0.5, str(skipped))
    harness.check("the missed words are named, in order",
                  skipped.missed_word_list == ("its", "eigenvalue", "says", "how", "much", "it", "stretches"),
                  str(skipped.missed_word_list))
    said_twice = spoken_word_match_utils.measure_word_match(script_word_list=script, heard_word_list=script + script,
                                                            tolerated_word_set=frozenset())
    harness.check("a line said twice has every word and as many extra words", (said_twice.match_share, said_twice.extra_share)
                  == (1.0, 1.0), str(said_twice))


def test_the_match_follows_the_order_of_the_words():
    script = _build_numbers("one two three four five six", "en")
    shuffled = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=list(reversed(script)), tolerated_word_set=frozenset())
    harness.check("words heard in the reverse order are mostly not heard in order", shuffled.match_share <= 0.5, str(shuffled))


def test_a_slightly_different_spelling_still_matches_and_a_garbled_word_does_not():
    script = _build_numbers("Its eigenvalue says how much it stretches.", "en")
    near = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=_build_numbers("Its eigenvalue says how much it stretch.", "en"),
        tolerated_word_set=frozenset())
    harness.check("stretch for stretches is heard", near.match_share == 1.0, str(near))
    garbled = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=_build_numbers("Its eigenvalue sees ow much it stretches.", "en"),
        tolerated_word_set=frozenset())
    harness.check("two words said as other words are two misses", garbled.match_share < 0.75 and garbled.extra_share == 0.0,
                  str(garbled))


def test_a_tolerated_word_heard_as_other_words_costs_nothing():
    script = _build_numbers("Today we meet the eigenvector, which keeps its direction.", "en")
    heard = _build_numbers("Today we meet the eye gun vector which keeps its direction.", "en")
    strict = spoken_word_match_utils.measure_word_match(script_word_list=script, heard_word_list=heard,
                                                        tolerated_word_set=frozenset())
    tolerant = spoken_word_match_utils.measure_word_match(script_word_list=script, heard_word_list=heard,
                                                          tolerated_word_set=frozenset({"eigenvector"}))
    harness.check("without the tolerance the garbled term is a miss and three extra words",
                  strict.match_share < 1.0 and strict.extra_share > 0.0, str(strict))
    harness.check("with it the line matches in full", (tolerant.match_share, tolerant.extra_share) == (1.0, 0.0), str(tolerant))


def test_an_empty_line_matches_whatever_is_heard_and_nothing_heard_misses_everything():
    harness.check("a line of no words has nothing to miss",
                  spoken_word_match_utils.measure_word_match(script_word_list=[], heard_word_list=["hello"],
                                                             tolerated_word_set=frozenset()).match_share == 1.0)
    silent = spoken_word_match_utils.measure_word_match(script_word_list=["hello", "there"], heard_word_list=[],
                                                        tolerated_word_set=frozenset())
    harness.check("nothing heard misses every word", (silent.match_share, silent.extra_share) == (0.0, 0.0), str(silent))


# ---------------------------------------------------------------- what the check tolerates


def test_a_term_a_listed_word_and_an_english_name_are_tolerated_and_a_german_noun_is_not():
    tolerated = voice_line_check_service.find_tolerated_words(
        text="Then Euler's formula uses the eigenvector of the CPU, and the term is a Gradient.", term="Gradient",
        language="en")
    harness.check("the animation's own term is tolerated", "gradient" in tolerated, str(sorted(tolerated)))
    harness.check("a word of the pronunciation list is tolerated", "eigenvector" in tolerated, str(sorted(tolerated)))
    harness.check("a name in the middle of a sentence and an acronym are tolerated",
                  {"euler's", "cpu"} <= tolerated, str(sorted(tolerated)))
    harness.check("the first word of a sentence and ordinary words are not tolerated",
                  not ({"then", "uses", "the"} & tolerated), str(sorted(tolerated)))
    german = voice_line_check_service.find_tolerated_words(text="Der Hund jagt die Katze durch den Garten.", term="",
                                                           language="de")
    harness.check("German nouns, which are all capitalised, are not names", german == frozenset(), str(sorted(german)))


# ---------------------------------------------------------------- the check against a server


def test_a_line_the_server_heard_whole_passes_and_the_recording_and_language_reach_it():
    with _serving_transcriber(_Transcriber([LINE])) as transcriber:
        result = voice_line_check_service.check_voice_line(
            audio_path=_write_recording(), text=LINE, term="", language="en", run_state=VoiceCheckRunState())
    harness.check("the line passes", result.state == voice_line_check_result.STATE_PASSED, str(result))
    harness.check("the server was asked once, in the line's language, with a WAV file",
                  (transcriber.language_list, transcriber.audio_start_list) == (["en"], [b"RIFF"]),
                  str((transcriber.language_list, transcriber.audio_start_list)))
    harness.check("the result keeps what was heard and the attempt it was", (result.heard_text, result.attempt_count)
                  == (LINE, 1), str(result))


def test_a_line_with_a_skipped_sentence_fails_and_names_the_missed_words():
    with _serving_transcriber(_Transcriber(["An eigenvector keeps its direction."])):
        result = voice_line_check_service.check_voice_line(
            audio_path=_write_recording(), text=LINE, term="", language="en", run_state=VoiceCheckRunState())
    harness.check("the line fails", result.state == voice_line_check_result.STATE_FAILED, str(result))
    harness.check("the detail names a missed word", "stretches" in result.detail, result.detail)
    harness.check("a listed word of the pronunciation list is not named, since it is never counted missed",
                  "eigenvalue" not in result.detail, result.detail)


def test_a_number_said_in_words_passes_against_the_digits_of_the_script():
    with _serving_transcriber(_Transcriber(["The test took forty seconds and cost three point five euros."])):
        result = voice_line_check_service.check_voice_line(
            audio_path=_write_recording(), text="The test took 40 seconds and cost 3.5 euros.", term="", language="en",
            run_state=VoiceCheckRunState())
    harness.check("40 and forty, 3.5 and three point five are the same", result.state == voice_line_check_result.STATE_PASSED,
                  str(result))
    with _serving_transcriber(_Transcriber(["Der Test dauerte vierzig Sekunden."])):
        german = voice_line_check_service.check_voice_line(
            audio_path=_write_recording(), text="Der Test dauerte 40 Sekunden.", term="", language="de",
            run_state=VoiceCheckRunState())
    harness.check("the same in German", german.state == voice_line_check_result.STATE_PASSED, str(german))


def test_a_server_that_does_not_answer_is_not_run_in_one_line_and_never_passed():
    run_state = VoiceCheckRunState()
    with _naming_transcription_url(_find_closed_port_url()):
        result = voice_line_check_service.check_voice_line(
            audio_path=_write_recording(), text=LINE, term="", language="en", run_state=run_state)
    harness.check("the state is its own word", result.state == voice_line_check_result.STATE_NOT_RUN
                  and result.state != voice_line_check_result.STATE_PASSED, str(result))
    harness.check("it says the server did not answer", "did not answer" in result.detail, result.detail)
    harness.check("the narration pass remembers why, so no other line asks again", run_state.not_run_detail == result.detail,
                  run_state.not_run_detail)
    with _serving_transcriber(_Transcriber([LINE])) as transcriber:
        later = voice_line_check_service.check_voice_line(
            audio_path=_write_recording(), text=LINE, term="", language="en", run_state=run_state)
    harness.check("a later line of the same pass is not run and asks nobody",
                  later.state == voice_line_check_result.STATE_NOT_RUN and transcriber.language_list == [],
                  str((later, transcriber.language_list)))


def test_no_server_named_is_not_run_and_names_the_setting():
    with _naming_transcription_url(""):
        result = voice_line_check_service.check_voice_line(
            audio_path=_write_recording(), text=LINE, term="", language="en",
            run_state=VoiceCheckRunState())
    harness.check("the state is not run", result.state == voice_line_check_result.STATE_NOT_RUN, str(result))
    harness.check("the detail names the setting to set", "providers.transcription.url" in result.detail, result.detail)


def test_a_result_is_written_for_the_timing_file_in_the_files_own_spelling():
    result = voice_line_check_service.check_voice_line(
        audio_path=_write_recording(), text=LINE, term="", language="en", run_state=VoiceCheckRunState(
            not_run_detail="no model server is named for transcription"))
    written = voice_line_check_service.build_result_dict(dataclasses.replace(result, attempt_count=2))
    harness.check("the written record names every part of the result",
                  written == {"state": "not_run", "attempts": 2, "matchShare": 0.0, "extraShare": 0.0, "heard": "",
                              "detail": "no model server is named for transcription"}, str(written))


# ---------------------------------------------------------------- the narration step speaks a failed line again


class _SpeedVoice:
    """An English voice that writes down the text and the speed of each call and answers a tone that lasts 1 s at speed 1."""

    def __init__(self) -> None:
        self.call_list: list[tuple[str, float]] = []

    def __call__(self,
                 text: str,
                 voice: str,
                 speed: float,
                 language: str,
                 mood: str) -> tuple[np.ndarray, int]:
        self.call_list.append((text, speed))
        count = int(RATE / speed)

        return (0.3 * np.sin(2 * np.pi * 220 * np.arange(count) / RATE)).astype(np.float32), RATE


@contextlib.contextmanager
def _speaking_with(voice: _SpeedVoice):
    """Make the English engine `voice` for the block, served by a model server, with its cache in a folder of its own."""

    old_engine, old_cache_dir = tts_service.ENGINES["chatterbox"], tts_service.CACHE_DIR
    tts_service.ENGINES["chatterbox"] = voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    with model_server_fakes.serving_speech_engines():
        try:
            yield voice
        finally:
            tts_service.ENGINES["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir


def _narrate_one_animation(animation: dict) -> dict:
    timing = narration_service.narrate_scene(scene={"id": "s01-a", "animations": [animation]}, language="en",
                                             output_root=Path(tempfile.mkdtemp()))

    return timing["animations"][0]


def test_a_line_whose_sentence_was_skipped_is_spoken_again_at_another_pace_and_the_good_saying_is_kept():
    voice = _SpeedVoice()
    with _speaking_with(voice), _serving_transcriber(_Transcriber(["An eigenvector keeps its direction.", LINE])) as server:
        animation = _narrate_one_animation({"text": LINE, "cue": "a row", "mood": "calm"})
    harness.check("the line was written down twice", len(server.language_list) == 2, str(server.language_list))
    harness.check("the second saying is the passing one, its attempt number kept",
                  (animation["voiceCheck"]["state"], animation["voiceCheck"]["attempts"]) == ("passed", 2),
                  str(animation["voiceCheck"]))
    harness.check("each of the two sentences was spoken at the pace, then again at 0.95 of it",
                  [speed for _, speed in voice.call_list] == [1.0, 1.0, 0.95, 0.95], str(voice.call_list))
    harness.check("the animation is the second saying, which lasts longer",
                  abs(animation["seconds"] - (2 / 0.95 + config.settings.narration.sentence_gap_s)) < 0.2,
                  str(animation["seconds"]))


def test_a_line_that_never_matches_fails_after_every_saying_and_keeps_going():
    voice = _SpeedVoice()
    skipped = "An eigenvector keeps its direction."
    with _speaking_with(voice), _serving_transcriber(_Transcriber([skipped])) as server:
        animation = _narrate_one_animation({"text": LINE, "cue": "a row", "mood": "calm"})
    harness.check("the line was said and written down three times (the first, and two more)", len(server.language_list) == 3,
                  str(server.language_list))
    harness.check("the state is failed, with the attempts and what was heard",
                  (animation["voiceCheck"]["state"], animation["voiceCheck"]["attempts"], animation["voiceCheck"]["heard"])
                  == ("failed", 3, skipped), str(animation["voiceCheck"]))
    harness.check("the paces are the first, 0.95 and 1.05", sorted({speed for _, speed in voice.call_list})
                  == [0.95, 1.0, 1.05], str(voice.call_list))
    harness.check("the animation still has its audio and timing", animation["seconds"] > 0, str(animation))


def test_a_term_line_is_spoken_again_with_every_piece_at_the_new_pace():
    voice = _SpeedVoice()
    text = "Today we meet the eigenvector, which keeps its direction."
    with _speaking_with(voice), _serving_transcriber(_Transcriber(["Today we meet", text])):
        animation = _narrate_one_animation({"text": text, "term": "eigenvector", "cue": "a row", "mood": "calm"})
    harness.check("the line passed on its second saying", animation["voiceCheck"]["attempts"] == 2
                  and animation["voiceCheck"]["state"] == "passed", str(animation["voiceCheck"]))
    harness.check("the words before the term, the term and the words after it were all spoken again at 0.95",
                  [speed for _, speed in voice.call_list].count(0.95) == 3, str(voice.call_list))


def test_a_line_heard_right_the_first_time_is_spoken_once_and_asked_once():
    voice = _SpeedVoice()
    with _speaking_with(voice), _serving_transcriber(_Transcriber([LINE])) as server:
        animation = _narrate_one_animation({"text": LINE, "cue": "a row", "mood": "calm"})
    harness.check("one asking, one saying", (len(server.language_list), {speed for _, speed in voice.call_list})
                  == (1, {1.0}), str((server.language_list, voice.call_list)))
    harness.check("the record says passed on the first saying", animation["voiceCheck"]["state"] == "passed"
                  and animation["voiceCheck"]["attempts"] == 1, str(animation["voiceCheck"]))


def test_with_the_server_down_the_line_is_kept_as_it_was_spoken_and_recorded_as_not_run():
    voice = _SpeedVoice()
    with _speaking_with(voice), _naming_transcription_url(_find_closed_port_url()):
        animation = _narrate_one_animation({"text": LINE, "cue": "a row", "mood": "calm"})
    harness.check("the line is recorded as not run, not as passed", animation["voiceCheck"]["state"] == "not_run",
                  str(animation["voiceCheck"]))
    harness.check("a line nobody could check is spoken once", {speed for _, speed in voice.call_list} == {1.0},
                  str(voice.call_list))


def test_with_the_check_switched_off_nobody_is_asked_and_the_timing_holds_no_check():
    voice = _SpeedVoice()
    settings = config.settings.narration.voice_line_check
    settings.is_on = False
    try:
        with _speaking_with(voice), _serving_transcriber(_Transcriber(["nothing"])) as server:
            animation = _narrate_one_animation({"text": LINE, "cue": "a row", "mood": "calm"})
    finally:
        settings.is_on = True
    harness.check("the server was never asked", server.language_list == [], str(server.language_list))
    harness.check("the animation holds no check record", "voiceCheck" not in animation, str(animation))


def test_the_console_lines_say_how_many_lines_were_heard_right_and_which_were_not():
    timing = {"scenes": [{"slug": "s01", "animations": [
        {"index": 1, "voiceCheck": {"state": "passed", "attempts": 1, "heard": "a", "detail": ""}},
        {"index": 2, "voiceCheck": {"state": "passed", "attempts": 2, "heard": "b", "detail": ""}},
        {"index": 3, "voiceCheck": {"state": "failed", "attempts": 3, "heard": "c d", "detail": "words not heard: e"}},
        {"index": 4}]}]}
    harness.check("the summary counts each state", voice_line_check_service.build_summary_line(timing)
                  == "voice-line check: 2 line(s) heard right (1 only after speaking again), 1 not heard right",
                  voice_line_check_service.build_summary_line(timing))
    harness.check("the failed line is named with what was heard", voice_line_check_service.find_failed_lines(timing)
                  == ['  s01 animation 3: words not heard: e (said 3 time(s); heard: "c d")'],
                  str(voice_line_check_service.find_failed_lines(timing)))
    not_run = {"scenes": [{"slug": "s01", "animations": [
        {"index": 1, "voiceCheck": {"state": "not_run", "attempts": 1, "heard": "", "detail": "nobody answered"}}]}]}
    harness.check("a pass that never ran says so in one line",
                  voice_line_check_service.build_summary_line(not_run)
                  == "voice-line check did not run (1 line(s) not checked): nobody answered",
                  voice_line_check_service.build_summary_line(not_run))
    harness.check("a timing with no check has no line", voice_line_check_service.build_summary_line(
        {"scenes": [{"slug": "s01", "animations": [{"index": 1}]}]}) == "")


def test_the_run_line_switches_the_check_with_a_flag_and_leaves_the_setting_when_it_has_none():
    parser = cli.build_parser()
    harness.check("no flag leaves the setting", parser.parse_args(["run", "--topic", "x", "--output", "x.mp4"])
                  .is_voice_check_on is None)
    harness.check("--no-voice-check switches it off", parser.parse_args(
        ["run", "--topic", "x", "--output", "x.mp4", "--no-voice-check"]).is_voice_check_on is False)
    harness.check("--voice-check switches it on", parser.parse_args(
        ["run", "--topic", "x", "--output", "x.mp4", "--voice-check"]).is_voice_check_on is True)
