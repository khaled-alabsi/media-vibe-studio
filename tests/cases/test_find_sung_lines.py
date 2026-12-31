"""The second at which each line of a song is sung comes from the words a speech reader heard, not from the song's score."""

import sys
from pathlib import Path

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import find_sung_lines

LYRICS = """[Verse 1]
I keep a lamp on the edge

[Chorus]
Two suns, one river
Look how the colours run

[Final Chorus]
Two suns, one river
Nobody sets alone
"""


def _hear_line(line: str, start: float) -> list[tuple[str, float]]:
    """Give me the words of a line as heard, half a second apart."""

    return [(word, start + 0.5 * place) for place, word in enumerate(line.split())]


def test_words_are_joined_from_the_readers_pieces() -> None:
    """The reader's file holds pieces of words; a new word has a space before it, and a sentence begins a new word."""

    heard_dict = {"sentences": [{"tokens": [{"text": " Look", "start": 1.0}, {"text": " colo", "start": 1.5}, {"text": "urs,", "start": 1.7}]},
                                {"tokens": [{"text": "I", "start": 3.0}, {"text": "'m", "start": 3.1}, {"text": ".", "start": 3.2}]}]}
    word_list = find_sung_lines.join_tokens(heard_dict)
    harness.check("the pieces of a word stand together, with the second of the first one", word_list == [("look", 1.0), ("colours", 1.5), ("im", 3.0)], str(word_list))


def test_each_line_gets_its_second() -> None:
    """Each line gets the second of its first word, and a chorus that comes again gets its own second."""

    heard_list = [*_hear_line(line="i keep a lamp on the edge", start=23.7), *_hear_line(line="two suns one river", start=65.0),
                  *_hear_line(line="look how the colours run", start=68.7), *_hear_line(line="two suns one river", start=155.0),
                  *_hear_line(line="nobody sets alone", start=163.9)]
    second_list = [second for _, second in find_sung_lines.match_lines(lyrics=LYRICS, heard_list=heard_list)]
    harness.check("the verse, both choruses and the last line", second_list == ["", "23.7", "", "65.0", "68.7", "", "155.0", "163.9"], str(second_list))


def test_a_repeated_chorus_heard_with_errors_keeps_its_second_defect() -> None:
    """Two choruses with misheard words between them keep their own seconds."""

    # What was wrong: a song's whole last chorus got no second, since its longest equal piece was laid on an earlier chorus.
    # What changed: the pairs of words are chosen for the whole song at once.
    heard_list = [*_hear_line(line="i keep a lamp", start=23.7), *_hear_line(line="two sons one", start=65.0), *_hear_line(line="look how the colors grown", start=68.7),
                  *_hear_line(line="two suns one river", start=155.0), *_hear_line(line="nobody sets her own", start=163.9)]
    second_list = [second for _, second in find_sung_lines.match_lines(lyrics=LYRICS, heard_list=heard_list)]
    harness.check("the first chorus is not lost, and the last one stands at its own second", second_list == ["", "23.7", "", "65.0", "68.7", "", "155.0", "163.9"], str(second_list))


def test_a_line_that_was_hardly_heard_is_named() -> None:
    """A line whose first word was missed gets a second worked out from a later word, and a line nobody heard gets a question mark."""

    heard_list = [("a", 24.6), ("lamp", 25.0), ("on", 25.4), ("the", 25.8)]
    second_list = [second for _, second in find_sung_lines.match_lines(lyrics=LYRICS, heard_list=heard_list)]
    harness.check("the verse begins two words before `a`", second_list[1] == "~23.7", str(second_list))
    harness.check("the lines nobody heard are marked", second_list[3:5] == ["?", "?"] and second_list[6:] == ["?", "?"], str(second_list))
