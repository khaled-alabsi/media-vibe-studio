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
from model_server.host_device import HostDeviceSpec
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
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=HostDeviceSpec("cpu", "cpu"))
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
                 ("3.50", "3.5"), ("forty percent", "40%"),
                 ("one thousand dollars a week", "$1,000 a week"), ("twelve million dollars", "$12 million")]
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


def test_years_said_in_pairs_ordinals_and_ages_are_the_same_word_as_their_digits_defect():
    # Defect: "twenty eleven" was read as the two numbers 20 and 11, and "twenty-eighth" as 20 and a word, so a line the
    # voice said right failed against "2011" and "28" in what the speech-to-text server wrote.
    # Fix: a year said in two parts may end in a teen, and an English ordinal word or its digits ("28th") is its number.
    case_list = [("twenty eleven", "2011"), ("twenty ten", "2010"), ("twenty fourteen", "2014"), ("nineteen eleven", "1911"),
                 ("nineteen eighty-seven", "1987"), ("twenty twenty-six", "2026"), ("two thousand nine", "2009"),
                 ("eighty-six", "86"), ("the twenty-eighth", "the 28"), ("the twenty-eighth", "the 28th"),
                 ("the first", "the 1st"), ("the second", "the 2nd"), ("the third", "the 3rd"), ("the twentieth", "the 20th"),
                 ("the thirty-first", "the 31st"), ("one hundred and first", "101st"), ("the eleventh", "the 11th")]
    for spoken, written in case_list:
        harness.check(f"{spoken!r} and {written!r} are one value",
                      _build_numbers(spoken, "en") == _build_numbers(written, "en"),
                      f"{_build_numbers(spoken, 'en')} vs {_build_numbers(written, 'en')}")
    harness.check("an ordinal ends its number", _build_numbers("the eleventh twenty", "en") == ["the", "11", "20"],
                  str(_build_numbers("the eleventh twenty", "en")))
    harness.check("a countdown of teens is not a year", _build_numbers("twelve eleven ten", "en") == ["12", "11", "10"],
                  str(_build_numbers("twelve eleven ten", "en")))
    harness.check("a teen after a small number is not a year", _build_numbers("eleven twelve", "en") == ["11", "12"],
                  str(_build_numbers("eleven twelve", "en")))
    harness.check("a unit after a digit stays a word", _build_numbers("5 stars", "en") == ["5", "stars"],
                  str(_build_numbers("5 stars", "en")))
    harness.check("the ordinal ending is left only in English", _build_numbers("5th", "de") == ["5", "th"],
                  str(_build_numbers("5th", "de")))


def test_a_decade_said_in_words_is_the_same_word_as_its_digits_defect():
    # Defect: "nineteen fifties" was read as 19 and a word, so a line the voice said right failed against the "1950s" the
    # speech-to-text server wrote, and was spoken again three times for nothing.
    # Fix: an English decade word ends its number like an ordinal does, and the "s" after a decade's digits is taken off.
    case_list = [("nineteen fifties", "1950s"), ("nineteen fifties", "1950's"), ("the eighties", "the 80s"),
                 ("the late eighteen nineties", "the late 1890s"), ("in her twenties", "in her 20s")]
    for spoken, written in case_list:
        harness.check(f"{spoken!r} and {written!r} are one value",
                      _build_numbers(spoken, "en") == _build_numbers(written, "en"),
                      f"{_build_numbers(spoken, 'en')} vs {_build_numbers(written, 'en')}")
    harness.check("a decade is its first year", _build_numbers("the nineteen fifties", "en") == ["the", "1950"],
                  str(_build_numbers("the nineteen fifties", "en")))
    harness.check("a decade ends its number", _build_numbers("the fifties five men", "en") == ["the", "50", "5", "men"],
                  str(_build_numbers("the fifties five men", "en")))
    harness.check("a plural that is no decade stays a word",
                  _build_numbers("hundreds of families", "en") == ["hundreds", "of", "families"],
                  str(_build_numbers("hundreds of families", "en")))
    harness.check("the decade ending is left only in English", _build_numbers("50s", "de") == ["50", "s"],
                  str(_build_numbers("50s", "de")))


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
                                                        tolerated_word_set=frozenset(), skippable_word_set=frozenset())
    harness.check("every word is heard, nothing extra", (result.match_share, result.extra_share) == (1.0, 0.0),
                  str(result))


def test_a_skipped_sentence_and_a_line_said_twice_are_told_apart():
    script = _build_numbers(LINE, "en")
    skipped = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=_build_numbers("An eigenvector keeps its direction.", "en"),
        tolerated_word_set=frozenset(), skippable_word_set=frozenset())
    harness.check("half the words missing is a match share under one half", skipped.match_share < 0.5, str(skipped))
    harness.check("the missed words are named, in order",
                  skipped.missed_word_list == ("its", "eigenvalue", "says", "how", "much", "it", "stretches"),
                  str(skipped.missed_word_list))
    said_twice = spoken_word_match_utils.measure_word_match(script_word_list=script, heard_word_list=script + script,
                                                            tolerated_word_set=frozenset(), skippable_word_set=frozenset())
    harness.check("a line said twice has every word and as many extra words", (said_twice.match_share, said_twice.extra_share)
                  == (1.0, 1.0), str(said_twice))


def test_the_match_follows_the_order_of_the_words():
    script = _build_numbers("one two three four five six", "en")
    shuffled = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=list(reversed(script)), tolerated_word_set=frozenset(),
        skippable_word_set=frozenset())
    harness.check("words heard in the reverse order are mostly not heard in order", shuffled.match_share <= 0.5, str(shuffled))


def test_a_slightly_different_spelling_still_matches_and_a_garbled_word_does_not():
    script = _build_numbers("Its eigenvalue says how much it stretches.", "en")
    near = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=_build_numbers("Its eigenvalue says how much it stretch.", "en"),
        tolerated_word_set=frozenset(), skippable_word_set=frozenset())
    harness.check("stretch for stretches is heard", near.match_share == 1.0, str(near))
    garbled = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=_build_numbers("Its eigenvalue sees ow much it stretches.", "en"),
        tolerated_word_set=frozenset(), skippable_word_set=frozenset())
    harness.check("two words said as other words are two misses", garbled.match_share < 0.75 and garbled.extra_share == 0.0,
                  str(garbled))


def test_a_tolerated_word_heard_as_other_words_costs_nothing():
    script = _build_numbers("Today we meet the eigenvector, which keeps its direction.", "en")
    heard = _build_numbers("Today we meet the eye gun vector which keeps its direction.", "en")
    strict = spoken_word_match_utils.measure_word_match(script_word_list=script, heard_word_list=heard,
                                                        tolerated_word_set=frozenset(),
                                                        skippable_word_set=frozenset())
    tolerant = spoken_word_match_utils.measure_word_match(script_word_list=script, heard_word_list=heard,
                                                          tolerated_word_set=frozenset({"eigenvector"}),
                                                          skippable_word_set=frozenset())
    harness.check("without the tolerance the garbled term is a miss and three extra words",
                  strict.match_share < 1.0 and strict.extra_share > 0.0, str(strict))
    harness.check("with it the line matches in full", (tolerant.match_share, tolerant.extra_share) == (1.0, 0.0), str(tolerant))


def test_a_skippable_word_is_never_missed_but_another_word_is_and_an_extra_one_still_counts():
    script = _build_numbers("A grant took him to the school.", "en")
    skippable = spoken_word_match_utils.find_skippable_words(language="en")
    no_article = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=_build_numbers("Grant took him to school.", "en"),
        tolerated_word_set=frozenset(), skippable_word_set=skippable)
    harness.check("a line without its articles matches in full", (no_article.match_share, no_article.extra_share) == (1.0, 0.0),
                  str(no_article))
    no_content = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=_build_numbers("A took him to the school.", "en"),
        tolerated_word_set=frozenset(), skippable_word_set=skippable)
    harness.check("a line without a content word misses it", no_content.missed_word_list == ("grant",), str(no_content))
    strict = spoken_word_match_utils.measure_word_match(
        script_word_list=script, heard_word_list=_build_numbers("Grant took him to school.", "en"),
        tolerated_word_set=frozenset(), skippable_word_set=frozenset())
    harness.check("without the skippable words the missing articles are misses", strict.missed_word_list == ("a", "the"),
                  str(strict))
    added = spoken_word_match_utils.measure_word_match(
        script_word_list=_build_numbers("Grant took him.", "en"),
        heard_word_list=_build_numbers("The grant took him of the.", "en"), tolerated_word_set=frozenset(),
        skippable_word_set=skippable)
    harness.check("small words heard beyond the line are extra words", added.extra_share > 0.0, str(added))
    harness.check("German has no list", spoken_word_match_utils.find_skippable_words(language="de") == frozenset())


def test_an_empty_line_matches_whatever_is_heard_and_nothing_heard_misses_everything():
    harness.check("a line of no words has nothing to miss",
                  spoken_word_match_utils.measure_word_match(script_word_list=[], heard_word_list=["hello"],
                                                             tolerated_word_set=frozenset(),
                                                             skippable_word_set=frozenset()).match_share == 1.0)
    silent = spoken_word_match_utils.measure_word_match(script_word_list=["hello", "there"], heard_word_list=[],
                                                        tolerated_word_set=frozenset(), skippable_word_set=frozenset())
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


def test_a_recording_checked_before_is_not_sent_to_the_server_again_defect():
    # Defect: a rebuild whose 32 lines all came from the voice cache still sent each one to the speech-to-text server, and
    # waited 35 minutes behind another job's pictures there. Fix: what the server wrote down is kept per recording,
    # language and server; the same recording is compared again from it, with no call.
    saved_dir = voice_line_check_service.HEARD_CACHE_DIR
    voice_line_check_service.HEARD_CACHE_DIR = Path(tempfile.mkdtemp())
    try:
        recording = _write_recording()
        with _serving_transcriber(_Transcriber([LINE])) as transcriber:
            first = voice_line_check_service.check_voice_line(audio_path=recording, text=LINE, term="", language="en",
                                                              run_state=VoiceCheckRunState())
            second = voice_line_check_service.check_voice_line(audio_path=recording, text=LINE, term="", language="en",
                                                               run_state=VoiceCheckRunState())
            german = voice_line_check_service.check_voice_line(audio_path=recording, text=LINE, term="", language="de",
                                                               run_state=VoiceCheckRunState())
        harness.check("the server wrote the recording down once per language",
                      transcriber.language_list == ["en", "de"], str(transcriber.language_list))
        harness.check("the second check gives the first one's result",
                      (first.state, first.heard_text) == (second.state, second.heard_text)
                      and second.state == voice_line_check_result.STATE_PASSED, f"{first} {second}")
        harness.check("another language is its own check", german.heard_text == LINE, str(german))
    finally:
        voice_line_check_service.HEARD_CACHE_DIR = saved_dir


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


def _check_heard(text: str,
                 heard: str) -> voice_line_check_result.VoiceLineCheckResult:
    """Give me the English check's result for `text` when the server writes down `heard`."""

    with _serving_transcriber(_Transcriber([heard])):
        return voice_line_check_service.check_voice_line(
            audio_path=_write_recording(), text=text, term="", language="en", run_state=VoiceCheckRunState())


def test_a_line_spoken_right_passes_when_the_server_writes_its_numbers_and_small_words_its_own_way_defect():
    # Defect: a real build failed lines the voice said right, e.g. "words not heard: 20, 11" for "twenty eleven" written
    # "2011", and "words not heard: the" for a dropped "the"; the numbers were not read by value and a small word cost a miss.
    # Fix: years in two parts, ordinals and plain numbers are one value in either spelling, and a dropped article or "of" is no miss.
    case_list = [
        ("In twenty eleven, at the Cambridge Union, he told how that evening went.",
         "In 2011 at the Cambridge Union, he told how that evening went."),
        ("In twenty ten he was knighted at Buckingham Palace.", "In 2010, he was knighted at Buckingham Palace."),
        ("In twenty fourteen he and Ian McKellen played Waiting for Godot on Broadway.",
         "In 2014, he and Ian McKellen played Waiting for Godot on Broadway."),
        ("He died at his home in Los Angeles on the twenty-eighth of October, twenty twenty-six, aged eighty-six.",
         "He died at his home in Los Angeles on 28 October 2026, aged 86."),
        ("A grant took him to the Bristol Old Vic Theatre School.", "A grant took him to Bristol Old Vic Theatre School."),
        ("He joined the company in nineteen eighty-seven and left soon after.",
         "He joined the company in 1987 and left soon after."),
        ("The house was built in two thousand nine by a local firm.", "The house was built in 2009 by a local firm."),
        ("He died on the twenty-eighth of October.", "He died on the 28th of October.")]
    for text, heard in case_list:
        result = _check_heard(text=text, heard=heard)
        harness.check(f"{heard!r} passes against {text!r}", result.state == voice_line_check_result.STATE_PASSED, str(result))


def test_a_wrong_year_and_a_dropped_content_word_still_fail():
    wrong_year = _check_heard(text="In twenty twelve he was knighted at Buckingham Palace.",
                              heard="In 2011, he was knighted at Buckingham Palace.")
    harness.check("twenty twelve heard as 2011 fails and names the year",
                  wrong_year.state == voice_line_check_result.STATE_FAILED and "2012" in wrong_year.detail, str(wrong_year))
    wrong_day = _check_heard(text="He died on the twenty-eighth of October, aged eighty-six.",
                             heard="He died on 27 October, aged 86.")
    harness.check("the twenty-eighth heard as 27 fails and names the day",
                  wrong_day.state == voice_line_check_result.STATE_FAILED and "28" in wrong_day.detail, str(wrong_day))
    dropped = _check_heard(text="A grant took him to the Bristol Old Vic Theatre School.",
                           heard="A took him to the Bristol Old Vic Theatre School.")
    harness.check("a dropped content word fails and is named",
                  dropped.state == voice_line_check_result.STATE_FAILED and "grant" in dropped.detail, str(dropped))
    dropped_with_small_word = _check_heard(text="A grant took him to the Bristol Old Vic Theatre School.",
                                           heard="A took him to Bristol Old Vic Theatre School.")
    harness.check("a dropped content word fails also when a small word is dropped beside it",
                  dropped_with_small_word.state == voice_line_check_result.STATE_FAILED
                  and dropped_with_small_word.detail == "words not heard: grant", str(dropped_with_small_word))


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


def test_an_arabic_line_is_not_run_and_asks_nobody_because_the_server_misreads_arabic_defect():
    # Defect: the server's Whisper-small wrote Arabic lines that the voice spoke right as other words (3 of 5 right lines of
    # a place Short failed the check, one at 55% of its words), so every Arabic line was spoken again twice for nothing and
    # kept at another pace. Fix: a language of `voiceLineCheck.unreadableLanguages` (Arabic) is not run, with the reason,
    # and its lines are read back by a person with a reader that knows the language.
    run_state = VoiceCheckRunState()
    with _serving_transcriber(_Transcriber([LINE])) as transcriber:
        arabic = voice_line_check_service.check_voice_line(audio_path=_write_recording(), text=LINE, term="", language="ar",
                                                           run_state=run_state)
        english = voice_line_check_service.check_voice_line(audio_path=_write_recording(), text=LINE, term="", language="en",
                                                            run_state=run_state)
    harness.check("the Arabic line is not run and says why",
                  arabic.state == voice_line_check_result.STATE_NOT_RUN and "ar" in arabic.detail, str(arabic))
    harness.check("the server was asked for the English line only", transcriber.language_list == ["en"],
                  str(transcriber.language_list))
    harness.check("an English line of the same pass is still checked and passes",
                  english.state == voice_line_check_result.STATE_PASSED, str(english))
    harness.check("the pass does not remember the Arabic line as a server that cannot be asked", not run_state.not_run_detail,
                  run_state.not_run_detail)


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

    old_engine, old_cache_dir = model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR
    model_server_fakes.SPEAKER_DICT["chatterbox"] = voice
    tts_service.CACHE_DIR = Path(tempfile.mkdtemp())
    with model_server_fakes.serving_speech_engines():
        try:
            yield voice
        finally:
            model_server_fakes.SPEAKER_DICT["chatterbox"], tts_service.CACHE_DIR = old_engine, old_cache_dir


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


def test_a_finished_sentence_heard_as_one_that_goes_on_is_named():
    line_list = [("She told the paper that in two thousand six.", "She told the paper that in 2006,"),
                 ("She said these words in two thousand six.", "She said these words in 2006."),
                 ("\"I hope he is well.\"", "I hope he is well"),
                 ("First the red one,", "First the red one,")]
    timing = {"scenes": [{"slug": "s01", "animations": [
        {"index": index, "text": text, "voiceCheck": {"state": "passed", "attempts": 1, "heard": heard, "detail": ""}}
        for index, (text, heard) in enumerate(line_list, start=1)]}]}
    note_list = voice_line_check_service.find_unfinished_lines(timing)
    harness.check("only the sentence heard with a comma at its end is named",
                  note_list == ['  s01 animation 1: sounds unfinished, read its words aloud again '
                                '(heard: "...She told the paper that in 2006,")'], str(note_list))
    not_run = {"scenes": [{"slug": "s01", "animations": [
        {"index": 1, "text": "One.", "voiceCheck": {"state": "not_run", "attempts": 1, "heard": "", "detail": "x"}}]}]}
    harness.check("a line nobody wrote down is not named", voice_line_check_service.find_unfinished_lines(not_run) == [])


def test_the_run_line_switches_the_check_with_a_flag_and_leaves_the_setting_when_it_has_none():
    parser = cli.build_parser()
    harness.check("no flag leaves the setting", parser.parse_args(["run", "--topic", "x", "--output", "x.mp4"])
                  .is_voice_check_on is None)
    harness.check("--no-voice-check switches it off", parser.parse_args(
        ["run", "--topic", "x", "--output", "x.mp4", "--no-voice-check"]).is_voice_check_on is False)
    harness.check("--voice-check switches it on", parser.parse_args(
        ["run", "--topic", "x", "--output", "x.mp4", "--voice-check"]).is_voice_check_on is True)
