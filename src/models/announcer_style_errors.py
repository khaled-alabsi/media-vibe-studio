"""Why an announcer style or an announcer opening could not be used."""

from __future__ import annotations


class AnnouncerStyleUnknown(RuntimeError):
    """A scene names an announcer style that has no file in `assets/announcer-styles/`; the message names it and lists the
    ones there are."""


class AnnouncerOpeningRefused(RuntimeError):
    """An opening cannot be made as written: a line with a kind the style does not have, a name that is not in its line's
    words, a sound the library lacks. The message says which line and what to change."""
