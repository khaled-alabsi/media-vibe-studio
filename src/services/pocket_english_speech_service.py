"""How a line is asked of English Pocket TTS: which voices are its own, the speed a voice carries after its `@`, and the line's
numbers as words. The model server speaks it."""

from __future__ import annotations

import re

import config

VOICE_PREFIX = "pocket-"                                      # a voice the studio's page offers: `pocket-jean`, `pocket-copy`
COPY_VOICE = "pocket-copy"                                    # the voice that copies the recording the server's settings name
# a number standing on its own: "202", "1,280", "29.5", "48%", "1M"; never one inside a name ("Q3_K_XL", "v2.1")
SPOKEN_NUMBER = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(?!\d|,\d|\.\d)(%?)")
ONE_WORD_LIST = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
                 "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS_WORD_LIST = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
SCALE_WORD_LIST = [(1_000_000_000, "billion"), (1_000_000, "million"), (1_000, "thousand")]


class PocketEnglishUnavailable(RuntimeError):
    """The voice cannot speak this line: the message says why in plain words."""


def _say_below_thousand(value: int) -> str:
    hundreds, rest = divmod(value, 100)
    tens, ones = divmod(rest, 10)
    rest_words = ONE_WORD_LIST[rest] if rest < 20 else TENS_WORD_LIST[tens] + (f"-{ONE_WORD_LIST[ones]}" if ones else "")
    if not hundreds:
        return rest_words
    hundred_words = f"{ONE_WORD_LIST[hundreds]} hundred"

    return f"{hundred_words} and {rest_words}" if rest else hundred_words


def _say_whole_number(value: int) -> str:
    if value == 0:
        return ONE_WORD_LIST[0]
    word_list = []
    for scale, scale_word in SCALE_WORD_LIST:
        if value >= scale:
            count, value = divmod(value, scale)
            word_list.append(f"{_say_whole_number(value=count)} {scale_word}")
    if value:
        word_list.append(_say_below_thousand(value=value))

    return " ".join(word_list)


def _say_number_match(match: re.Match) -> str:
    whole_text, decimal_text, percent_sign = match.groups()
    words = _say_whole_number(value=int(whole_text.replace(",", "")))
    if decimal_text:
        words += " point " + " ".join(ONE_WORD_LIST[int(digit)] for digit in decimal_text)
    if percent_sign:
        words += " percent"
    # "1M" is said "one M": the letters after a number stay a word of their own
    if match.string[match.end():match.end() + 1].isalpha():
        words += " "

    return words


def build_spoken_text(text: str) -> str:
    """Give me `text` with every number written as words ("202" as "two hundred and two"): Pocket TTS says digits wrong
    ("202" came out "two", "29.5" "two nine"), and says number words right."""

    return SPOKEN_NUMBER.sub(repl=_say_number_match, string=text)


def is_pocket_english_voice(voice: str) -> bool:
    """Is `voice` one the studio's page offers for this engine (`pocket-jean`, `pocket-copy`)?"""

    return voice.startswith(VOICE_PREFIX)


def split_voice_speed(voice: str) -> tuple[str, float]:
    """Give me the voice without its speed and the speed factor it is spoken at: `pocket-copy@1.3` is the voice `pocket-copy`
    at 1.3 times the pace; a voice with no `@` speaks at 1.0, and `pocket-copy` at the settings' `cloneSpeed` (the owner asked
    for his own voice a bit faster)."""

    base, separator, text = voice.partition("@")
    if not separator:
        return voice, (config.settings.narration.pocket_english.clone_speed if base == COPY_VOICE else 1.0)
    try:
        factor = float(text)
    except ValueError:
        factor = 0.0
    if factor <= 0:
        raise PocketEnglishUnavailable(f"the speed after @ in {voice!r} must be a number above 0, such as {base}@1.15")

    return base, factor
