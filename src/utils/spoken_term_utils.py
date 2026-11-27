"""Find the new technical term an animation names in its text, and cut the text around it, for the script check and the
voice alike."""

from __future__ import annotations

import re

from models.term_split_result import TermSplitResult

# the punctuation right after a term is said with it, so "crema." is spoken with the falling voice of a sentence's end
TRAILING_PUNCTUATION = re.compile(r"[.!?,;:…]*")
SPOKEN_WORD = re.compile(r"\w")                               # a piece with no letter or digit has nothing to say


def split_at_term(text: str,
                  term: str) -> TermSplitResult | None:
    """Give me the animation's text cut at the first place the whole term is written: what comes before it, the term with
    the punctuation right after it, and what follows; None when the text never says the term as whole words."""

    if not term.strip():
        return None
    found = re.search(rf"(?<!\w){re.escape(term.strip())}(?!\w)", text)
    if found is None:
        return None
    punctuation_end = TRAILING_PUNCTUATION.match(text, found.end()).end()
    rest = text[punctuation_end:].strip()
    spoken_rest = rest if SPOKEN_WORD.search(rest) else ""

    return TermSplitResult(lead_in=text[:found.start()].strip(),
                           term=text[found.start():punctuation_end],
                           rest=spoken_rest)
