"""Compare the words a voice was heard saying with the words of the line it was asked to say: the text is cut into words in
one spelling (no capitals, no accents, numbers as digits), and the words heard are laid against the line's words in order."""

from __future__ import annotations

import difflib
import functools
import re
import unicodedata

from models.word_match_result import WordMatchResult
from utils import spoken_number_utils

# a number written with its separators ("1,000", "3.5"), or a word of letters with its inner apostrophes ("doesn't")
WORD_PATTERN = re.compile(r"\d+(?:[.,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?|[^\W\d_]+(?:'[^\W\d_]+)*")
# the word for a percent or a currency sign: said in another place than the sign stands ("yuzde 40" in Turkish, "twelve
# million dollars" heard as "$12 million"), so it is left out of both
UNCOUNTED_WORD_SET = frozenset({"percent", "prozent", "yuzde", "dollar", "dollars", "euro", "euros"})
# the English ending of a number written as a place in a row ("28th", "1st"): taken off, so "28th" and "twenty-eighth" are 28
ENGLISH_ORDINAL_ENDING_PATTERN = re.compile(r"(?<=\d)(?:st|nd|rd|th)\b")
# the English ending of a decade written in digits ("1950s", "1950's", "80s"): taken off, so "1950s" and "nineteen fifties" are 1950
ENGLISH_DECADE_ENDING_PATTERN = re.compile(r"(?<=\d0)'?s\b")
# the small words the speech-to-text server drops or adds around a date or a name ("on the twenty-eighth of October" is
# written "on 28 October", "to the Bristol Old Vic" is written "to Bristol Old Vic"); a line that drops one is not counted
# missed (seen in a real build's 03_timing.json: "words not heard: the" on a line the voice said right). Languages not listed have none.
SKIPPABLE_WORD_DICT = {"en": frozenset({"the", "a", "an", "of"})}
SAME_WORD_RATIO = 0.8                                         # two spellings this alike are one word ("stretch", "stretches")
MIN_SPELLING_LENGTH = 4                                       # a shorter word is the same word only when spelt the same
TOLERATED_WORD_ALLOWANCE = 4                                  # the words a tolerated word may be heard as ("eye gun vector")


@functools.lru_cache(maxsize=None)
def _is_same_word(script_word: str,
                  heard_word: str) -> bool:
    """Say whether the word heard is the line's word: the same spelling, or a close one for words of four letters or more;
    numbers only the same."""

    if script_word == heard_word:
        return True
    if script_word[0].isdigit() or heard_word[0].isdigit():
        return False
    if min(len(script_word), len(heard_word)) < MIN_SPELLING_LENGTH:
        return False

    return difflib.SequenceMatcher(a=script_word, b=heard_word).ratio() >= SAME_WORD_RATIO


def _find_matched_pairs(script_word_list: list[str],
                        heard_word_list: list[str]) -> list[tuple[int, int]]:
    """Give me the longest run of the line's words that were heard in the same order, as (position in the line, position
    heard) pairs."""

    script_count, heard_count = len(script_word_list), len(heard_word_list)
    length_table = [[0] * (heard_count + 1) for _ in range(script_count + 1)]
    for script_position in range(script_count - 1, -1, -1):
        for heard_position in range(heard_count - 1, -1, -1):
            if _is_same_word(script_word=script_word_list[script_position], heard_word=heard_word_list[heard_position]):
                length_table[script_position][heard_position] = length_table[script_position + 1][heard_position + 1] + 1
            else:
                length_table[script_position][heard_position] = max(length_table[script_position + 1][heard_position],
                                                                    length_table[script_position][heard_position + 1])
    pair_list = []
    script_position, heard_position = 0, 0
    while script_position < script_count and heard_position < heard_count:
        if _is_same_word(script_word=script_word_list[script_position], heard_word=heard_word_list[heard_position]):
            pair_list.append((script_position, heard_position))
            script_position += 1
            heard_position += 1
        elif length_table[script_position + 1][heard_position] >= length_table[script_position][heard_position + 1]:
            script_position += 1
        else:
            heard_position += 1

    return pair_list


ARABIC_LETTER_FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})   # a speech reader writes one Arabic letter in several forms: the four alefs, the two yas and the two last letters of a word


def build_folded_text(text: str) -> str:
    """Give me the text in one spelling to compare in: no capitals and no accents ("Fünf" and "funf" are one word), "ß" as
    "ss", the apostrophes of both kinds as one, and the Arabic letters that are written in several forms as one."""

    prepared = text.replace("İ", "i").replace("ı", "i").replace("ß", "ss").replace("’", "'").replace("‘", "'")
    prepared = prepared.translate(ARABIC_LETTER_FOLD)
    decomposed = unicodedata.normalize("NFKD", prepared.casefold())

    return "".join(char for char in decomposed if not unicodedata.combining(char))


def build_word_list(text: str,
                    language: str) -> list[str]:
    """Give me the words of a line in the spelling the comparison reads: punctuation gone, the percent and currency words left out, and
    every number as digits ("forty", "40" and, in German, "vierzig" are all "40"; in English "twenty-eighth" and "28th" are
    "28", and "twenty eleven" and "2011" are "2011")."""

    folded_text = build_folded_text(text)
    if language == "en":
        folded_text = ENGLISH_ORDINAL_ENDING_PATTERN.sub("", folded_text)
        folded_text = ENGLISH_DECADE_ENDING_PATTERN.sub("", folded_text)
    word_list = [word for word in WORD_PATTERN.findall(folded_text) if word not in UNCOUNTED_WORD_SET]

    return spoken_number_utils.build_number_word_list(word_list=word_list, language=language)


def find_skippable_words(language: str) -> frozenset[str]:
    """Give me the small words of the language that a line may lose when it is written down again ("the", "of" in English);
    none for a language with no list."""

    return SKIPPABLE_WORD_DICT.get(language, frozenset())


def measure_word_match(script_word_list: list[str],
                       heard_word_list: list[str],
                       tolerated_word_set: frozenset[str],
                       skippable_word_set: frozenset[str]) -> WordMatchResult:
    """Give me how many of the line's words were heard in order, and how many words were heard beyond the line. A tolerated
    word (a name, a new term) is never counted missed, and its place in what was heard may hold up to four words; a
    skippable word (an article) is never counted missed either, and an extra one heard is counted like any extra word."""

    pair_list = _find_matched_pairs(script_word_list=script_word_list, heard_word_list=heard_word_list)
    matched_position_set = {script_position for script_position, _ in pair_list}
    counted_position_list = [position for position, word in enumerate(script_word_list)
                             if word not in tolerated_word_set and word not in skippable_word_set]
    missed_position_list = [position for position in counted_position_list if position not in matched_position_set]
    match_share = 1.0 if not counted_position_list else 1.0 - len(missed_position_list) / len(counted_position_list)

    # the words heard between two matched words that the line's words between them cannot account for are extra
    edge_list = [(-1, -1), *pair_list, (len(script_word_list), len(heard_word_list))]
    extra_count = 0
    for (previous_script, previous_heard), (next_script, next_heard) in zip(edge_list, edge_list[1:]):
        heard_between_count = next_heard - previous_heard - 1
        room_between_count = sum(TOLERATED_WORD_ALLOWANCE if script_word_list[position] in tolerated_word_set else 1
                                 for position in range(previous_script + 1, next_script))
        extra_count += max(0, heard_between_count - room_between_count)

    return WordMatchResult(match_share=match_share,
                           extra_share=extra_count / max(1, len(script_word_list)),
                           missed_word_list=tuple(script_word_list[position] for position in missed_position_list))
