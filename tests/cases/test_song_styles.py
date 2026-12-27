"""The pages of the music styles name every saved song of their kind, and a list of new songs that repeats a song is refused, by the script
`scripts/song-making/song_styles.py`."""

import contextlib
import importlib.util
import io
import json
import tempfile
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "song-making" / "song_styles.py"
PAGE = "# Fast punk rock\n\nWritten by hand.\n\n## Songs so far\n\n<!-- songs -->\n<!-- end of songs -->\n"


def _load_script():
    """Give me the script loaded as a module."""

    spec = importlib.util.spec_from_file_location("song_styles_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _save_song(library: Path, song: str, title: str, seed: int, prompt: str, words: str) -> None:
    """Put a song into the library, its records laid out as the song maker writes them."""

    folder = library / song
    folder.mkdir(parents=True)
    record = (f"Song: {title}\nArtist: PJ ABSI\nGenre: Rock, fast punk rock for a marathon, 185 bpm\nVoices: woman\nSeed: {seed}\n\n"
              f"Prompt:\n{prompt}\n\nCommand:\nacemusic.exe run --seed {seed}\n")
    (folder / "prompt.txt").write_text(record, encoding="utf-8")
    (folder / "lyrics.txt").write_text(words, encoding="utf-8")


def _make_library() -> Path:
    """Give me a library of two songs in one style, with its page and what the owner said of one of them."""

    library = Path(tempfile.mkdtemp()) / "library"
    _save_song(library=library, song="late-run", title="Late Run", seed=11,
               prompt="fast punk rock, 185 bpm, very short intro of one coach whistle, racing drums",
               words="[Verse 1]\nEverybody left the stadium lights\nGo!\n")
    _save_song(library=library, song="bad-day", title="Bad Day, Good Legs", seed=12,
               prompt="fast punk rock, 190 bpm, very short intro of an alarm clock, racing drums",
               words="[Verse 1]\nThe coffee machine is on strike\nGo!\n")
    (library / "song-types.json").write_text(json.dumps({"Late Run": "Fast punk rock", "Bad Day, Good Legs": "Fast punk rock"}), encoding="utf-8")
    (library / "user-music-preference.md").write_text("| Song | Kind | Voice | His words |\n| --- | --- | --- | --- |\n"
                                                      "| First Song, Bad Day, Good Legs | punk | woman | \"I love it\" |\n", encoding="utf-8")
    (library / "styles").mkdir()
    (library / "styles" / "fast-punk-rock.md").write_text(PAGE, encoding="utf-8")

    return library


def _write_list(library: Path, line: str, words: str) -> Path:
    """Give me the drafts folder with a list of one new song in it."""

    drafts = library.parent / "drafts"
    drafts.mkdir()
    (drafts / "songs-new.txt").write_text(line + "\n", encoding="utf-8")
    song = line.split("|")[0]
    (drafts / f"{song}.lyrics.txt").write_text(words, encoding="utf-8")

    return drafts


def _run(argument_list: list) -> tuple[int, str]:
    """Give me the exit code and the printed text of the script."""

    script = _load_script()
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = script.main([str(argument) for argument in argument_list])

    return code, output.getvalue()


def test_a_style_page_names_each_of_its_songs_and_keeps_the_text_written_by_hand():
    library = _make_library()
    code, printed = _run(["write", library])
    page = (library / "styles" / "fast-punk-rock.md").read_text(encoding="utf-8")
    row_list = [line for line in page.splitlines() if line.startswith("| [")]
    harness.check("the run says it is done", code == 0 and "1 style" in printed, printed)
    harness.check("both songs have one row each", len(row_list) == 2, page)
    harness.check("the text by hand stays", "Written by hand." in page, page)
    harness.check("a row holds speed, seed, first sound, prompt, words and his word, also for a title with a comma",
                  row_list[0] == "| [Bad Day, Good Legs](../bad-day/) | for a marathon | 190 | an alarm clock | 12 | "
                                 "[prompt](../bad-day/prompt.txt) | [words](../bad-day/lyrics.txt) | \"I love it\" |", row_list[0])
    harness.check("a song he said nothing about has an empty last cell", row_list[1].endswith("| - |"), row_list[1])
    _run(["write", library])
    harness.check("a second run changes nothing", (library / "styles" / "fast-punk-rock.md").read_text(encoding="utf-8") == page)


def test_a_song_whose_style_has_no_page_is_named():
    library = _make_library()
    (library / "song-types.json").write_text(json.dumps({"Late Run": "Fast punk rock"}), encoding="utf-8")
    code, printed = _run(["write", library])
    harness.check("the song with no style is named", code == 1 and "Bad Day, Good Legs" in printed, printed)
    (library / "song-types.json").write_text(json.dumps({"Late Run": "Fast punk rock", "Bad Day, Good Legs": "Lo-fi"}), encoding="utf-8")
    code, printed = _run(["write", library])
    harness.check("the style with no page is named", code == 1 and "lo-fi.md" in printed, printed)


def test_a_new_song_that_repeats_a_saved_one_is_refused_with_what_it_repeats():
    line = "new-run|11|fast punk rock, 188 bpm, very short intro of one coach whistle, racing drums"
    library = _make_library()
    drafts = _write_list(library=library, line=line, words="[Verse 1]\nThe coffee machine is on strike!\nGo!\n")
    code, printed = _run(["check", drafts, "songs-new.txt", library])
    harness.check("it is refused", code == 1, printed)
    harness.check("the start number, the first sound and the line of words are named",
                  "start number 11 of late-run" in printed and "one coach whistle" in printed
                  and "the coffee machine is on strike" in printed, printed)


def test_a_new_song_of_the_same_kind_with_its_own_sound_and_words_goes_through():
    line = "new-run|13|fast punk rock, 185 bpm, very short intro of a bicycle bell, racing drums"
    library = _make_library()
    drafts = _write_list(library=library, line=line, words="[Verse 1]\nMy wheels are older than my mother\nGo!\n")
    code, printed = _run(["check", drafts, "songs-new.txt", library])
    harness.check("the same kind, speed and a short shout are no repeat", code == 0 and "ALL NEW: 1 song" in printed, printed)


def test_a_song_made_again_is_not_laid_beside_its_first_version():
    line = "late-run-short-intro|14|fast punk rock, 185 bpm, very short intro of one coach whistle, racing drums"
    library = _make_library()
    drafts = _write_list(library=library, line=line, words="[Verse 1]\nEverybody left the stadium lights\nGo!\n")
    code, printed = _run(["check", drafts, "songs-new.txt", library])
    harness.check("a new version of one song may keep its words and its first sound", code == 0, printed)
