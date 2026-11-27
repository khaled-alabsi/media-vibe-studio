"""The pronunciation list: the words an English voice misreads and the respelling it reads right, kept per language in
`assets/pronunciations/<language>.json` and applied to the text a voice is about to speak, never to the subtitles or the
picture text."""

from __future__ import annotations

import json
from pathlib import Path

import config
from models.pronunciation_errors import PronunciationListError
from utils import pronunciation_utils

PRONUNCIATION_DIR = config.PLAYBOOK_ROOT / "assets" / "pronunciations"   # one `<language>.json` per language
WORDS_KEY = "words"                                                       # the file's lower-case word -> respelling map


def _read_respelling_dict(path: Path) -> dict[str, str]:
    """Give me the word -> respelling map of one list file, refusing by name a word that is not lower case or a respelling
    that is not a text."""

    file_content = json.loads(path.read_text(encoding="utf-8"))
    respelling_dict = file_content.get(WORDS_KEY)
    if not isinstance(respelling_dict, dict):
        raise PronunciationListError(f"{path.name} has no `{WORDS_KEY}` object of words and their respellings")
    for word, respelling in respelling_dict.items():
        if not word.strip() or word != word.lower():
            raise PronunciationListError(f"{path.name}: the word {word!r} must be written in lower case")
        if not isinstance(respelling, str) or not respelling.strip():
            raise PronunciationListError(f"{path.name}: the word {word!r} has no respelling")

    return respelling_dict


def find_respellings(language: str) -> dict[str, str]:
    """Give me the word -> respelling map of a language; empty when the language has no list."""

    path = PRONUNCIATION_DIR / f"{language}.json"
    if not path.is_file():
        return {}

    return _read_respelling_dict(path)


def build_voice_text(text: str,
                     language: str) -> str:
    """Give me `text` with every word of the language's pronunciation list replaced by its respelling, to hand to a voice."""

    return pronunciation_utils.build_respelled_text(text=text, respelling_dict=find_respellings(language))
