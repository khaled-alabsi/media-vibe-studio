"""A new music track for the sound library: what it is named, the feeling it follows and what the music model is told."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LibraryTrackSpec:
    track_id: str                                             # the name a project's `music` holds, also the file's name
    title: str                                                # what a person reads in the library
    feeling: str                                              # the story's feeling in one word: the music follows it
    mood: str                                                 # what is heard and which story it fits, for the next maker who looks for music
    description: str                                          # the instruments, the pace and the colour, for the music model
    seconds: float                                            # how long the track lasts
