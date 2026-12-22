"""Check a spoken line: the speech-to-text server writes down what the voice said, and the words are compared with the words of
the script line it was made from, so a voice that skipped, repeated or garbled words is found while the line can still be
spoken again. A server that cannot be asked is its own state (`not_run`), never a pass, and the run goes on."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import config
from models import voice_line_check_result
from models.model_endpoint_errors import ModelEndpointError
from models.voice_line_check_result import VoiceCheckRunState
from models.voice_line_check_result import VoiceLineCheckResult
from models.word_match_result import WordMatchResult
from services import model_endpoint_client
from services import pronunciation_service
from services import transcription_wire_service
from utils import spoken_word_match_utils

TRANSCRIPTION_KIND = "transcription"                          # the kind of model server that writes a recording down
LETTER_WORD_PATTERN = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")   # a word of letters, with its inner apostrophes
SENTENCE_END_MARKS = ".!?:…"                                  # the word after one of these opens a sentence, and its capital says nothing
CAPITALISED_NOUN_LANGUAGES = ("de",)                          # every noun starts with a capital: a capital says nothing about a name
HEARD_CACHE_DIR = config.PLAYBOOK_ROOT / ".cache" / "voice-line-check"   # what a server wrote down, one file per recording
SHOWN_HEARD_CHARS = 120                                      # how much of what was heard a log line shows
FINISHED_LINE_MARKS = (".", "!", "?")                        # a line written with one of these at its end is a finished sentence
UNFINISHED_HEARD_MARKS = (",", ";", ":", "-", "–", "—")      # speech-to-text ends on one of these when the sentence seems to go on
CLOSING_QUOTE_MARKS = "\"'”’"                                # a mark after the sentence's own end mark, which says nothing about its end


def _find_listed_word_set(language: str) -> frozenset[str]:
    """Give me the words of the language's pronunciation list, in the spelling the comparison reads."""

    listed_word_set = set()
    for listed_word in pronunciation_service.find_respellings(language):
        listed_word_set.update(spoken_word_match_utils.build_word_list(text=listed_word, language=language))

    return frozenset(listed_word_set)


def _find_name_word_set(text: str,
                        language: str) -> frozenset[str]:
    """Give me the words written with a capital inside a sentence (a name, an acronym), which speech-to-text writes in many
    ways; none for a language whose nouns all have one."""

    if language in CAPITALISED_NOUN_LANGUAGES:
        return frozenset()
    name_word_set = set()
    for found in LETTER_WORD_PATTERN.finditer(text):
        word = found.group()
        before = text[:found.start()].rstrip()
        is_sentence_start = not before or before[-1] in SENTENCE_END_MARKS
        if word[0].isupper() and len(word) > 1 and not word.startswith(("I'", "I’")) and not is_sentence_start:
            name_word_set.update(spoken_word_match_utils.build_word_list(text=word, language=language))

    return frozenset(name_word_set)


def _build_failure_detail(match: WordMatchResult,
                          max_extra_share: float) -> str:
    """Give me one sentence saying what was wrong with the words heard: which words were missed, and how many extra words
    were heard."""

    part_list = []
    if match.missed_word_list:
        part_list.append("words not heard: " + ", ".join(match.missed_word_list))
    if match.extra_share > max_extra_share:
        part_list.append(f"{match.extra_share:.0%} more words heard than the line has")

    return "; ".join(part_list)


def _build_heard_file(audio_bytes: bytes,
                      language: str,
                      endpoint: str) -> Path:
    """Give me the file that keeps what `endpoint` wrote down from this recording in this language."""

    key = hashlib.sha256(audio_bytes + f"|{language}|{endpoint}".encode("utf-8")).hexdigest()

    return HEARD_CACHE_DIR / f"{key}.txt"


def _build_not_run_result(detail: str) -> VoiceLineCheckResult:
    return VoiceLineCheckResult(state=voice_line_check_result.STATE_NOT_RUN, attempt_count=1, match_share=0.0,
                                extra_share=0.0, heard_text="", detail=detail)


def _list_checked_animations(timing: dict) -> list[tuple[str, dict]]:
    """Give me every animation of the timing that carries a check record, with its scene's slug, in order."""

    return [(scene["slug"], animation) for scene in timing["scenes"] for animation in scene["animations"]
            if "voiceCheck" in animation]


def find_tolerated_words(text: str,
                         term: str,
                         language: str) -> frozenset[str]:
    """Give me the words of the line that are never counted missed: the animation's new term, the words of the language's
    pronunciation list (the voice is given another spelling of them), and names and acronyms written with a capital inside a
    sentence (not in German, where every noun has one)."""

    term_word_set = set(spoken_word_match_utils.build_word_list(text=term, language=language))
    listed_word_set = _find_listed_word_set(language=language)
    name_word_set = _find_name_word_set(text=text, language=language)
    tolerated_word_set = term_word_set | name_word_set
    for script_word in spoken_word_match_utils.build_word_list(text=text, language=language):
        # the pronunciation list covers a plural and a possessive of a listed word too
        stem_list = [script_word, script_word.removesuffix("'s"), script_word.removesuffix("s")]
        if any(stem in listed_word_set for stem in stem_list):
            tolerated_word_set.add(script_word)

    return frozenset(tolerated_word_set)


def check_voice_line(audio_path: Path,
                     text: str,
                     term: str,
                     language: str,
                     run_state: VoiceCheckRunState) -> VoiceLineCheckResult:
    """Give me what the check found for one spoken line (as its first saying): its recording written down by the
    transcription server, and the words heard compared with `text`. When no server is named or nobody answers, the line is
    `not_run` with the reason, and `run_state` remembers it so no other line of the pass asks again."""

    # 0. a language the server's speech-to-text misreads is not asked: its lines would fail whatever the voice said
    if language in config.settings.narration.voice_line_check.unreadable_languages:
        return _build_not_run_result(detail=f"the speech-to-text server misreads language {language}, so its lines are read back by a person")

    # 1. a pass that already learned the server cannot be asked does not ask for each line
    if run_state.not_run_detail:
        return _build_not_run_result(detail=run_state.not_run_detail)
    endpoint_list = model_endpoint_client.find_endpoints(kind=TRANSCRIPTION_KIND)
    if not endpoint_list:
        run_state.not_run_detail = model_endpoint_client.describe_missing_url(kind=TRANSCRIPTION_KIND)

        return _build_not_run_result(detail=run_state.not_run_detail)

    # 2. the server writes the recording down, once per recording: a build of unchanged lines reads what it wrote last time
    #    (a place Short's rebuild waited 35 minutes for 32 such lines behind another job's pictures); nobody answering ends
    #    the check for the pass, a refusal of this one recording only for this line
    audio_bytes = audio_path.read_bytes()
    heard_file = _build_heard_file(audio_bytes=audio_bytes, language=language, endpoint=str(endpoint_list[0]))
    if heard_file.is_file():
        heard_text = heard_file.read_text(encoding="utf-8")
    else:
        try:
            heard_text = transcription_wire_service.get_transcription(endpoint=endpoint_list[0], audio_bytes=audio_bytes,
                                                                      language=language)
        except ModelEndpointError as not_written:
            if not_written.status is None:
                run_state.not_run_detail = str(not_written)

            return _build_not_run_result(detail=str(not_written))
        heard_file.parent.mkdir(parents=True, exist_ok=True)
        heard_file.write_text(heard_text, encoding="utf-8")

    # 3. the words heard against the words of the line, in order
    script_word_list = spoken_word_match_utils.build_word_list(text=text, language=language)
    heard_word_list = spoken_word_match_utils.build_word_list(text=heard_text, language=language)
    tolerated_word_set = find_tolerated_words(text=text, term=term, language=language)
    skippable_word_set = spoken_word_match_utils.find_skippable_words(language=language)
    match = spoken_word_match_utils.measure_word_match(script_word_list=script_word_list,
                                                       heard_word_list=heard_word_list,
                                                       tolerated_word_set=tolerated_word_set,
                                                       skippable_word_set=skippable_word_set)
    settings = config.settings.narration.voice_line_check
    is_heard_right = match.match_share >= settings.min_match_share and match.extra_share <= settings.max_extra_share
    state = voice_line_check_result.STATE_PASSED if is_heard_right else voice_line_check_result.STATE_FAILED
    detail = "" if is_heard_right else _build_failure_detail(match=match, max_extra_share=settings.max_extra_share)

    return VoiceLineCheckResult(state=state, attempt_count=1, match_share=match.match_share,
                                extra_share=match.extra_share, heard_text=heard_text.strip(), detail=detail)


def build_result_dict(result: VoiceLineCheckResult) -> dict:
    """Give me the check's result as the record phase 3's timing file keeps beside the animation it checked."""

    return {"state": result.state, "attempts": result.attempt_count, "matchShare": round(result.match_share, 3),
            "extraShare": round(result.extra_share, 3), "heard": result.heard_text, "detail": result.detail}


def build_summary_line(timing: dict) -> str:
    """Give me one line for the console saying how many spoken lines were heard right, how many only after speaking again,
    how many never, and how many were not checked and why; "" when the timing holds no check."""

    checked_list = _list_checked_animations(timing=timing)
    if not checked_list:
        return ""
    record_list = [animation["voiceCheck"] for _, animation in checked_list]
    passed_list = [record for record in record_list if record["state"] == voice_line_check_result.STATE_PASSED]
    failed_list = [record for record in record_list if record["state"] == voice_line_check_result.STATE_FAILED]
    not_run_list = [record for record in record_list if record["state"] == voice_line_check_result.STATE_NOT_RUN]
    respoken_count = len([record for record in passed_list if record["attempts"] > 1])
    if not passed_list and not failed_list:
        return f"voice-line check did not run ({len(not_run_list)} line(s) not checked): {not_run_list[0]['detail']}"
    line = (f"voice-line check: {len(passed_list)} line(s) heard right ({respoken_count} only after speaking again), "
            f"{len(failed_list)} not heard right")
    if not_run_list:
        line += f", {len(not_run_list)} not checked: {not_run_list[0]['detail']}"

    return line


def find_failed_lines(timing: dict) -> list[str]:
    """Give me one console line for each spoken line that still did not match after every saying: its scene, its animation,
    what was wrong and what was heard."""

    note_list = []
    for slug, animation in _list_checked_animations(timing=timing):
        record = animation["voiceCheck"]
        if record["state"] == voice_line_check_result.STATE_FAILED:
            note_list.append(f"  {slug} animation {animation['index']}: {record['detail']} (said {record['attempts']} time(s); "
                             f"heard: \"{record['heard'][:SHOWN_HEARD_CHARS]}\")")

    return note_list


def find_unfinished_lines(timing: dict) -> list[str]:
    """Give me one console line for each spoken line whose words end a sentence and were heard as a sentence that goes on
    ("told the paper that in 2006,"): its words are read aloud again before the drawing. It is a note, never a refusal."""

    note_list = []
    for slug, animation in _list_checked_animations(timing=timing):
        written_text = animation["text"].strip().rstrip(CLOSING_QUOTE_MARKS)
        heard_text = animation["voiceCheck"]["heard"].strip().rstrip(CLOSING_QUOTE_MARKS)
        if written_text.endswith(FINISHED_LINE_MARKS) and heard_text.endswith(UNFINISHED_HEARD_MARKS):
            note_list.append(f"  {slug} animation {animation['index']}: sounds unfinished, read its words aloud again "
                             f"(heard: \"...{heard_text[-SHOWN_HEARD_CHARS:]}\")")

    return note_list
