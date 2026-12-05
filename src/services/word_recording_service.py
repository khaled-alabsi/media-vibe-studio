"""Real recordings of single words said by a native speaker, from Lingua Libre on Wikimedia Commons (free, with
credit): a line of one word in a voice that has a speaker set in `narration.word_speakers` is played from that
speaker's recording, since every synthetic voice the owner heard sounded broken or foreign on a word said alone.

A recording is fetched once, the first time a video needs it, and kept with its credit in `WORDS_DIR`; a word the
speaker never recorded gives None, and the line is spoken by the voice as before.
"""

from __future__ import annotations

import json
import re
import ssl
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path

import certifi

import config
from services import wikimedia_commons_service

__all__ = ["WORDS_DIR", "find_single_word", "find_word_recording", "set_url_reader"]

WORDS_DIR = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "words"
CREDITS_NAME = "credits.json"
FETCH_TIMEOUT_S = 30
# Lingua Libre names each file "LL-<the language's Wikidata id> (<its ISO 639-3 code>)-<speaker>-<word>.wav"
LINGUA_LIBRE_LANGUAGES = {"de": "Q188 (deu)", "en": "Q1860 (eng)", "fr": "Q150 (fra)", "es": "Q1321 (spa)",
                          "it": "Q652 (ita)", "tr": "Q256 (tur)", "ar": "Q13955 (ara)"}
# the marks around a word said alone ("Wir!", "„ihr“"), never part of the word
WORD_MARKS = ".,!?;:…\"'„“”‚‘’«»()-–— "
WORD_PATTERN = re.compile(r"[^\W\d_]+")
# about -40 dB: quieter than this at the start and the end of a recording is the room before and after the word
EDGE_SILENCE_FILTER = ("silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.05,"
                       "areverse,silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.05,areverse")


def _read_url(url: str) -> bytes:
    # certifi's bundle: a python.org Python on macOS refuses every HTTPS download without it
    context = ssl.create_default_context(cafile=certifi.where())
    request = urllib.request.Request(url, headers={"User-Agent": wikimedia_commons_service.USER_AGENT})
    with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT_S, context=context) as response:
        return response.read()


_url_reader: Callable[[str], bytes] = _read_url


def set_url_reader(reader: Callable[[str], bytes]) -> Callable[[str], bytes]:
    """Make every download go through `reader` (a test's stand-in for the network); give me the reader it replaces."""

    global _url_reader
    replaced = _url_reader
    _url_reader = reader

    return replaced


def _build_transcoded_url(file_url: str) -> str:
    """Give me the address of the MP3 Commons makes of a recording: Commons refuses most downloads of the original
    files from one address ("too many requests") and points to these copies."""

    match = re.fullmatch(r"(https://upload\.wikimedia\.org/wikipedia/commons)/([0-9a-f])/([0-9a-f]{2})/([^/?]+)",
                         file_url.split("?")[0])
    if match is None:
        raise ValueError(f"not a Commons file address: {file_url}")
    root, first, pair, name = match.groups()

    return f"{root}/transcoded/{first}/{pair}/{name}/{name}.mp3"


def _find_commons_file(language: str,
                       speaker: str,
                       word: str) -> dict | None:
    """Give me the Commons file of `speaker` saying `word` (its address and credit), or None when they never recorded
    it. Lingua Libre keeps a word's own spelling, so a noun is "Haus" and a pronoun "wir"."""

    spelling_list = list(dict.fromkeys([word, word.lower(), word.capitalize()]))
    title_list = [f"File:LL-{LINGUA_LIBRE_LANGUAGES[language]}-{speaker}-{spelling}.wav" for spelling in spelling_list]
    query = urllib.parse.urlencode({"action": "query", "format": "json", "titles": "|".join(title_list),
                                    "prop": "imageinfo", "iiprop": "url|extmetadata"})
    answer = json.loads(_url_reader(f"{wikimedia_commons_service.API_URL}?{query}").decode("utf-8"))
    found_by_title = {page["title"]: page for page in answer.get("query", {}).get("pages", {}).values()
                      if page.get("imageinfo")}
    for title in title_list:
        page = found_by_title.get(title)
        if page is None:
            continue
        info = page["imageinfo"][0]
        metadata = info.get("extmetadata") or {}
        licence = str((metadata.get("LicenseShortName") or {}).get("value") or "")

        return {"title": title, "file_url": info["url"], "page_url": info.get("descriptionurl", ""),
                "licence": licence,
                "credit": f"\"{title[5:]}\" by {speaker}, Lingua Libre / Wikimedia Commons, {licence}"}

    return None


def _write_recording(mp3_bytes: bytes,
                     target: Path) -> None:
    """Write the recording as a mono WAV, the room's silence before and after the word taken off."""

    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".partial.wav")
    command = ["ffmpeg", "-y", "-loglevel", "error", "-f", "mp3", "-i", "pipe:0", "-af", EDGE_SILENCE_FILTER,
               "-ac", "1", "-c:a", "pcm_s16le", str(partial)]
    subprocess.run(args=command, input=mp3_bytes, check=True, capture_output=True)
    partial.replace(target)


def _record_credit(folder: Path,
                   word_file_name: str,
                   found: dict) -> None:
    credits_path = folder / CREDITS_NAME
    credit_dict = json.loads(credits_path.read_text(encoding="utf-8")) if credits_path.is_file() else {}
    credit_dict[word_file_name] = found
    credits_path.write_text(json.dumps(credit_dict, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def find_single_word(text: str) -> str | None:
    """Give me the word a line says when it says exactly one word ("Wir!" gives "wir" as written: "Wir"), else None."""

    stripped_text = text.strip(WORD_MARKS)
    if WORD_PATTERN.fullmatch(stripped_text) is None:
        return None

    return stripped_text


def find_word_recording(language: str,
                        speaker: str,
                        word: str) -> Path | None:
    """Give me the WAV of `speaker` saying `word` in `language`, fetched once and kept with its credit; None when the
    speaker never recorded the word, the language has no Lingua Libre code, or Commons cannot be reached now."""

    if language not in LINGUA_LIBRE_LANGUAGES:
        return None
    folder = WORDS_DIR / language / speaker
    target = folder / f"{word.lower()}.wav"
    if target.is_file():
        return target
    missing_mark = folder / f"{word.lower()}.missing"
    if missing_mark.is_file():
        return None

    # 1. the file on Commons; a word the speaker never recorded is marked, so it is not asked for again
    try:
        found = _find_commons_file(language=language, speaker=speaker, word=word)
        if found is None:
            folder.mkdir(parents=True, exist_ok=True)
            missing_mark.write_text("", encoding="utf-8")
            return None
        mp3_bytes = _url_reader(_build_transcoded_url(found["file_url"]))
    # no network, or Commons refusing for now: the line is spoken by the voice, and the next video asks again
    except (OSError, ValueError) as error:          # a refused connection, a timeout, a cut-off reply or an unreadable answer
        print(f"note: no recording of {speaker} saying {word!r} now ({error}); the voice says it")
        return None

    # 2. the recording and its credit beside it
    _write_recording(mp3_bytes=mp3_bytes, target=target)
    _record_credit(folder=folder, word_file_name=target.name, found=found)

    return target
