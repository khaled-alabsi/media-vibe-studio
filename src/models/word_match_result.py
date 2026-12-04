"""How well the words a voice was heard saying match the words of the line it was asked to say."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WordMatchResult:
    match_share: float                                        # the share of the line's words heard in order; 1.0 is every word
    extra_share: float                                        # the words heard beyond the line, as a share of the line's words
    missed_word_list: tuple[str, ...]                         # the line's words that were not heard, in order
