"""What a scene's events may name while they are checked: the template, its ids by kind, and the state that grows."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class EventCheckState:
    template: str                                             # the template whose actions the events may use
    ids: dict[str, set[str]]                                  # kind -> ids; a log's `cell` set grows with each append
    rows: dict[str, int]                                      # a log's row -> its cell count so far
    x_range: list[float] | None                               # a plot's x range, where a trace may run
    members: dict[str, list[str]] = field(default_factory=dict)  # id -> what showing it shows too (a group's nodes)
    on_screen: set[str] = field(default_factory=set)          # what is on screen after the events checked so far
    pointer_rows: dict[str, str] = field(default_factory=dict)  # a log pointer -> the row it sits under now
