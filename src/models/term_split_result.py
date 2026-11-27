"""An animation's text cut at its new technical term: the voice says the three parts apart, the term with an effect."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TermSplitResult:
    lead_in: str                                              # what is said before the term; empty when it opens the animation
    term: str                                                 # the term as written, with the punctuation right after it
    rest: str                                                 # what is said after the term; empty when nothing is left
