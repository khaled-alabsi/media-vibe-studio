"""The YouTube title of a song's video is the song's title and its artist, and a title that belongs to another song is refused."""

import subprocess
from pathlib import Path

from support import harness

TITLE_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "song-videos" / "build_song_video_title.sh"


def _run_title_script(song: str, song_title: str) -> tuple[int, str]:
    """Give me the exit status and the printed line for a song's folder name and its title."""

    outcome = subprocess.run(args=["bash", str(TITLE_SCRIPT), song, song_title], capture_output=True, text=True, check=False)

    return outcome.returncode, outcome.stdout.strip()


def test_a_title_with_an_abbreviation_is_taken_defect():
    # Defect: "Four A.M. Animal" was refused as the title of four-am-animal, and its video did not go up.
    # Fix: the full stops of an abbreviation count as nothing, like an apostrophe.
    exit_status, line = _run_title_script(song="four-am-animal", song_title="Four A.M. Animal")
    song_and_artist = line.split(" | ")[0]                    # the search words of its music type may follow
    harness.check("the title is printed with its full stops", (exit_status, song_and_artist) == (0, "Four A.M. Animal - PJ ABSI"), line)


def test_a_song_of_a_style_with_search_words_gets_them_behind_its_artist():
    exit_status, line = _run_title_script(song="rain-remembers-me", song_title="Rain Remembers Me")
    has_words = (TITLE_SCRIPT.parents[2] / "internal" / "works" / "song-library" / "style_search_words.py").is_file()
    wanted_line = "Rain Remembers Me - PJ ABSI | Working Music, Focus & Productivity Music" if has_words else "Rain Remembers Me - PJ ABSI"
    harness.check("the title ends on the style's search words", (exit_status, line) == (0, wanted_line), line)


def test_words_that_explain_the_video_are_refused():
    exit_status, line = _run_title_script(song="quit-tomorrow", song_title="Quit Tomorrow. A run at night")
    harness.check("more words than the song has are refused", exit_status == 1, line)
