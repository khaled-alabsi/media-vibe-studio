"""Write the numbers of a line as digits, so "forty", "40" and "vierzig" are one word when a spoken line is compared with
the script's: English, German and Turkish number words (a run of them is one number: "one hundred and five" is 105; English
ordinals such as "twenty-eighth" are 28; a year said in two parts, "twenty eleven", is 2011, and "nineteen fifties" 1950) and digits written the way each
language writes them ("3.5" in English, "3,5" and "1.000" in German and Turkish)."""

from __future__ import annotations

from decimal import Decimal
from decimal import InvalidOperation

KIND_VALUE = "value"                                          # a number that stands alone or adds to the number before it: five, twenty
KIND_HUNDRED = "hundred"                                      # makes the number before it a hundred times larger
KIND_SCALE = "scale"                                          # a thousand, a million: closes the number before it into the total
KIND_AND = "and"                                              # English "one hundred and five"
KIND_POINT = "point"                                          # the decimal marker said as a word: "three point five"
KIND_ORDINAL = "ordinal"                                      # a number said as its place in a row ("eighth"): adds to the number before it and ends the number
KIND_DECADE = "decade"                                        # ten years named by their first ("fifties"): may be a year's second part ("nineteen fifties") and ends the number
COMMA_DECIMAL_LANGUAGES = ("de", "tr")                        # write 3,5 and 1.000; English writes 3.5 and 1,000
YEAR_FIRST_PART = range(11, 21)                               # "nineteen eighty four" and "twenty twenty": a year read in two parts
YEAR_SECOND_PART = (20, 30, 40, 50, 60, 70, 80, 90)
YEAR_TEEN_FIRST_PART = range(18, 21)                          # "eighteen ten", "nineteen eleven" and "twenty fourteen": a year 1810 to 2019 whose second part is a teen
YEAR_TEEN_SECOND_PART = range(10, 20)

# the English ordinal words up to the ninetieth; "twenty-eighth" is the tens word and this one, so 28
ENGLISH_ORDINAL_DICT = {
    "first": (KIND_ORDINAL, 1), "second": (KIND_ORDINAL, 2), "third": (KIND_ORDINAL, 3), "fourth": (KIND_ORDINAL, 4),
    "fifth": (KIND_ORDINAL, 5), "sixth": (KIND_ORDINAL, 6), "seventh": (KIND_ORDINAL, 7), "eighth": (KIND_ORDINAL, 8),
    "ninth": (KIND_ORDINAL, 9), "tenth": (KIND_ORDINAL, 10), "eleventh": (KIND_ORDINAL, 11),
    "twelfth": (KIND_ORDINAL, 12), "thirteenth": (KIND_ORDINAL, 13), "fourteenth": (KIND_ORDINAL, 14),
    "fifteenth": (KIND_ORDINAL, 15), "sixteenth": (KIND_ORDINAL, 16), "seventeenth": (KIND_ORDINAL, 17),
    "eighteenth": (KIND_ORDINAL, 18), "nineteenth": (KIND_ORDINAL, 19), "twentieth": (KIND_ORDINAL, 20),
    "thirtieth": (KIND_ORDINAL, 30), "fortieth": (KIND_ORDINAL, 40), "fiftieth": (KIND_ORDINAL, 50),
    "sixtieth": (KIND_ORDINAL, 60), "seventieth": (KIND_ORDINAL, 70), "eightieth": (KIND_ORDINAL, 80),
    "ninetieth": (KIND_ORDINAL, 90)}
# the English decade words; "nineteen fifties" is 1950, the number left of the digits "1950s"
ENGLISH_DECADE_DICT = {
    "twenties": (KIND_DECADE, 20), "thirties": (KIND_DECADE, 30), "forties": (KIND_DECADE, 40),
    "fifties": (KIND_DECADE, 50), "sixties": (KIND_DECADE, 60), "seventies": (KIND_DECADE, 70),
    "eighties": (KIND_DECADE, 80), "nineties": (KIND_DECADE, 90)}

# the number words of each language in the folded spelling of `spoken_word_match_utils` (no capitals, no accents)
ENGLISH_WORD_DICT = {
    **ENGLISH_ORDINAL_DICT,
    **ENGLISH_DECADE_DICT,
    "zero": (KIND_VALUE, 0), "one": (KIND_VALUE, 1), "two": (KIND_VALUE, 2), "three": (KIND_VALUE, 3),
    "four": (KIND_VALUE, 4), "five": (KIND_VALUE, 5), "six": (KIND_VALUE, 6), "seven": (KIND_VALUE, 7),
    "eight": (KIND_VALUE, 8), "nine": (KIND_VALUE, 9), "ten": (KIND_VALUE, 10), "eleven": (KIND_VALUE, 11),
    "twelve": (KIND_VALUE, 12), "thirteen": (KIND_VALUE, 13), "fourteen": (KIND_VALUE, 14), "fifteen": (KIND_VALUE, 15),
    "sixteen": (KIND_VALUE, 16), "seventeen": (KIND_VALUE, 17), "eighteen": (KIND_VALUE, 18),
    "nineteen": (KIND_VALUE, 19), "twenty": (KIND_VALUE, 20), "thirty": (KIND_VALUE, 30), "forty": (KIND_VALUE, 40),
    "fifty": (KIND_VALUE, 50), "sixty": (KIND_VALUE, 60), "seventy": (KIND_VALUE, 70), "eighty": (KIND_VALUE, 80),
    "ninety": (KIND_VALUE, 90), "hundred": (KIND_HUNDRED, 100), "thousand": (KIND_SCALE, 1000),
    "million": (KIND_SCALE, 1000000), "billion": (KIND_SCALE, 1000000000), "and": (KIND_AND, 0),
    "point": (KIND_POINT, 0)}
TURKISH_WORD_DICT = {
    "sifir": (KIND_VALUE, 0), "bir": (KIND_VALUE, 1), "iki": (KIND_VALUE, 2), "uc": (KIND_VALUE, 3),
    "dort": (KIND_VALUE, 4), "bes": (KIND_VALUE, 5), "alti": (KIND_VALUE, 6), "yedi": (KIND_VALUE, 7),
    "sekiz": (KIND_VALUE, 8), "dokuz": (KIND_VALUE, 9), "on": (KIND_VALUE, 10), "yirmi": (KIND_VALUE, 20),
    "otuz": (KIND_VALUE, 30), "kirk": (KIND_VALUE, 40), "elli": (KIND_VALUE, 50), "altmis": (KIND_VALUE, 60),
    "yetmis": (KIND_VALUE, 70), "seksen": (KIND_VALUE, 80), "doksan": (KIND_VALUE, 90), "yuz": (KIND_HUNDRED, 100),
    "bin": (KIND_SCALE, 1000), "milyon": (KIND_SCALE, 1000000), "milyar": (KIND_SCALE, 1000000000),
    "virgul": (KIND_POINT, 0)}
# German writes a number as one word ("einundzwanzig", "zweitausendfunfhundert"), so only the parts are listed; "ein" is
# an article as a word of its own and is a number only inside a longer one
GERMAN_STANDALONE_DICT = {
    "hundert": (KIND_HUNDRED, 100), "tausend": (KIND_SCALE, 1000), "million": (KIND_SCALE, 1000000),
    "millionen": (KIND_SCALE, 1000000), "milliarde": (KIND_SCALE, 1000000000),
    "milliarden": (KIND_SCALE, 1000000000), "komma": (KIND_POINT, 0)}
GERMAN_SMALL_DICT = {
    "null": 0, "eins": 1, "zwei": 2, "drei": 3, "vier": 4, "funf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9,
    "zehn": 10, "elf": 11, "zwolf": 12, "dreizehn": 13, "vierzehn": 14, "funfzehn": 15, "sechzehn": 16,
    "siebzehn": 17, "achtzehn": 18, "neunzehn": 19}
GERMAN_TENS_DICT = {"zwanzig": 20, "dreissig": 30, "vierzig": 40, "funfzig": 50, "sechzig": 60, "siebzig": 70,
                    "achtzig": 80, "neunzig": 90}
GERMAN_UNIT_DICT = {"ein": 1, "zwei": 2, "drei": 3, "vier": 4, "funf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9}


def _read_german_below_hundred(word: str) -> int | None:
    """Give me the value of a German word under a hundred ("dreizehn", "vierzig", "einundzwanzig"); None when it is not one."""

    if word in GERMAN_SMALL_DICT:
        return GERMAN_SMALL_DICT[word]
    if word in GERMAN_TENS_DICT:
        return GERMAN_TENS_DICT[word]
    unit, _, tens = word.partition("und")
    if unit in GERMAN_UNIT_DICT and tens in GERMAN_TENS_DICT:
        return GERMAN_TENS_DICT[tens] + GERMAN_UNIT_DICT[unit]

    return None


def _read_german_below_thousand(word: str) -> int | None:
    """Give me the value of a German word under a thousand ("hundert", "dreihundert", "einhundertzwanzig"); None when it
    is not one."""

    if "hundert" not in word:
        return _read_german_below_hundred(word)
    before, _, after = word.partition("hundert")
    hundreds = 1 if not before else GERMAN_UNIT_DICT.get(before)
    rest = after.removeprefix("und")
    tens_and_units = 0 if not rest else _read_german_below_hundred(rest)
    if hundreds is None or tens_and_units is None:
        return None

    return hundreds * 100 + tens_and_units


def _read_german_number(word: str) -> int | None:
    """Give me the value of a German number written as one word ("vierzig", "zweitausendfunfhundert"); None when the word
    is not one."""

    if "tausend" not in word:
        return _read_german_below_thousand(word)
    before, _, after = word.partition("tausend")
    thousands = 1 if not before else _read_german_below_thousand(before)
    rest = 0 if not after else _read_german_below_thousand(after)
    if thousands is None or rest is None:
        return None

    return thousands * 1000 + rest


def _find_word_kind(word: str,
                   language: str) -> tuple[str, int] | None:
    """Give me what a word is in a number (its kind and its value), or None when it is no number word of `language`."""

    if language == "en":
        return ENGLISH_WORD_DICT.get(word)
    if language == "tr":
        return TURKISH_WORD_DICT.get(word)
    if language == "de":
        if word in GERMAN_STANDALONE_DICT:
            return GERMAN_STANDALONE_DICT[word]
        german_number = _read_german_number(word)

        return None if german_number is None else (KIND_VALUE, german_number)

    return None


def _read_digit_token(token: str,
                      language: str) -> Decimal:
    """Give me the value of digits written the way `language` writes them: "3.5" and "1,000" in English, "3,5" and "1.000" in
    German and Turkish. A separator that does not stand before three digits is a decimal point."""

    thousands_mark, decimal_mark = (".", ",") if language in COMMA_DECIMAL_LANGUAGES else (",", ".")
    whole, fraction = token, ""
    if decimal_mark in token:
        whole, _, fraction = token.rpartition(decimal_mark)
        whole = whole.replace(thousands_mark, "")
    elif thousands_mark in token:
        group_list = token.split(thousands_mark)
        if all(len(group) == 3 for group in group_list[1:]):
            whole = "".join(group_list)
        else:
            whole, fraction = group_list[0], "".join(group_list[1:])
    try:
        return Decimal(f"{whole}.{fraction}" if fraction else whole)
    except InvalidOperation:
        return Decimal(0)


def _write_number(number: Decimal) -> str:
    """Give me a number as the one text every spelling of it gets: no trailing zeros, no exponent."""

    return format(number.normalize(), "f")


def _find_smallest_place(number: Decimal) -> Decimal:
    """Give me the smallest place a whole number has a digit in (1, 10, 100, ...), the number a word may be added to only if
    it is smaller than that: a number with decimals has no place a word may be added to (1), and zero none (0)."""

    if number == 0:
        return Decimal(0)
    place = Decimal(1)
    if number % 1 != 0:
        return place
    while number % (place * 10) == 0:
        place *= 10

    return place


def _is_year_second_part(first: Decimal,
                         second: Decimal) -> bool:
    """Say whether `second` ends a year said in two parts after `first`: a tens word ("nineteen eighty", "twenty twenty") or,
    for the years 1810 to 2019, a teen ("twenty eleven"); the units come after it ("twenty twenty six")."""

    if int(first) not in YEAR_FIRST_PART:
        return False
    if int(second) in YEAR_SECOND_PART:
        return True

    return int(first) in YEAR_TEEN_FIRST_PART and int(second) in YEAR_TEEN_SECOND_PART


def _find_next_kind(word_list: list[str],
                    index: int,
                    language: str) -> str:
    """Give me the kind of the number word after the word at `index`; "" when no word follows or it is no number word."""

    if index + 1 >= len(word_list):
        return ""
    classified = _find_word_kind(word=word_list[index + 1], language=language)

    return "" if classified is None else classified[0]


def _read_fraction(word_list: list[str],
                   start: int,
                   language: str) -> tuple[str, int]:
    """Give me the digits spoken one by one from `start` ("one four" after "point" is "14") and the position after them."""

    digit_list = []
    index = start
    while index < len(word_list):
        word = word_list[index]
        classified = _find_word_kind(word=word, language=language)
        if word.isdigit() and len(word) == 1:
            digit_list.append(word)
        elif classified is not None and classified[0] == KIND_VALUE and classified[1] < 10:
            digit_list.append(str(classified[1]))
        else:
            break
        index += 1

    return "".join(digit_list), index


def _read_number(word_list: list[str],
                 start: int,
                 language: str) -> tuple[str | None, int]:
    """Give me the number the words from `start` say as one value (digits as text) and the position after its words; None
    when the word at `start` starts no number. Digits written beside a hundred or a thousand join it ("3 million");
    digits beside other number words are a number of their own."""

    total, current, year_prefix = Decimal(0), Decimal(0), Decimal(0)
    index, last_kind = start, ""
    is_started = False
    while index < len(word_list):
        word = word_list[index]
        is_digits = word[0].isdigit()
        classified = (KIND_VALUE, _read_digit_token(token=word, language=language)) if is_digits \
            else _find_word_kind(word=word, language=language)
        if classified is None:
            break
        kind, part = classified[0], Decimal(classified[1])
        if kind in (KIND_VALUE, KIND_ORDINAL, KIND_DECADE):
            if is_digits and is_started:
                break
            if is_digits and _find_next_kind(word_list=word_list, index=index, language=language) not in (KIND_HUNDRED,
                                                                                                          KIND_SCALE):
                # digits beside no hundred or thousand are a number of their own, whatever number words stand beside them
                return _write_number(part), index + 1
            if not is_started or (current == 0 and last_kind == KIND_SCALE):
                current = part
            elif part < _find_smallest_place(current):
                current += part
            elif kind != KIND_ORDINAL and year_prefix == 0 and _is_year_second_part(first=current, second=part):
                year_prefix, current = current * 100, part
            else:
                break
        elif kind == KIND_HUNDRED:
            if current >= 100:
                break
            current = max(current, Decimal(1)) * 100
        elif kind == KIND_SCALE:
            total += max(current, Decimal(1)) * part
            current = Decimal(0)
        elif kind == KIND_AND:
            is_between_parts = last_kind in (KIND_HUNDRED, KIND_SCALE) \
                and _find_next_kind(word_list=word_list, index=index, language=language) in (KIND_VALUE, KIND_ORDINAL)
            if not is_between_parts:
                break
        else:
            fraction, after = _read_fraction(word_list=word_list, start=index + 1, language=language)
            if not is_started or not fraction:
                break
            return _write_number(Decimal(f"{total + current + year_prefix}.{fraction}")), after
        is_started = True
        last_kind = kind
        index += 1
        if kind in (KIND_ORDINAL, KIND_DECADE):
            break
    if not is_started:
        return None, start

    return _write_number(total + current + year_prefix), index


def build_number_word_list(word_list: list[str],
                           language: str) -> list[str]:
    """Give me the words with every number, in digits or in number words, as one word of digits: "one hundred and five" and
    "105" both come back as "105". Digits are read for every language; number words only for English, German and Turkish."""

    built_list = []
    index = 0
    while index < len(word_list):
        word = word_list[index]
        number, after = _read_number(word_list=word_list, start=index, language=language)
        if number is None:
            built_list.append(word)
            index += 1
        else:
            built_list.append(number)
            index = after

    return built_list
