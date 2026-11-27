"""Change the words a voice misreads into the respelling it reads right, in the text it is about to speak."""

from __future__ import annotations

import functools
import re

PLURAL_OR_POSSESSIVE = r"(s|['’]s)?"                          # "eigenvectors" and "eigenvector's" are the listed word too


def _build_respelling(match: re.Match,
                      respelling_dict: dict[str, str]) -> str:
    """Give me what replaces one matched word: its respelling, with a capital first letter when the word had one, and
    the plural s or 's it carried."""

    word = match.group(1)
    respelling = respelling_dict[word.lower()]
    if word[0].isupper():
        respelling = respelling[0].upper() + respelling[1:]

    return respelling + (match.group(2) or "")


def build_respelled_text(text: str,
                         respelling_dict: dict[str, str]) -> str:
    """Give me `text` with each listed word (a lower-case key of `respelling_dict`) said as its respelling: whole words
    only, in any capitals, with a plural s or 's kept."""

    if not respelling_dict:
        return text
    longest_first_list = sorted(respelling_dict, key=len, reverse=True)
    escaped_list = [re.escape(word) for word in longest_first_list]
    alternatives = "|".join(escaped_list)
    word_pattern = re.compile(rf"(?<!\w)({alternatives}){PLURAL_OR_POSSESSIVE}(?!\w)", re.IGNORECASE)
    build_respelling = functools.partial(_build_respelling, respelling_dict=respelling_dict)

    return word_pattern.sub(repl=build_respelling, string=text)
