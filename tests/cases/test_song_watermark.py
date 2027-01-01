"""A song's video whose picture shows the artist's name goes up without a watermark, and one that shows it nowhere keeps it."""

import sys
import tempfile
from pathlib import Path

from support import harness

SCRIPT_FOLDER = Path(__file__).resolve().parents[2] / "scripts" / "song-videos"
sys.path[:0] = [str(SCRIPT_FOLDER)]

import song_watermark  # noqa: E402  (its folder is on the search path only now)

FONT_CREDIT = "Inter (SIL Open Font License 1.1), in the watermark."


def _write_scene_folder(folder: Path) -> None:
    """Write one picture that draws the name in a file it imports from an imported file, and one that draws it nowhere."""

    (folder / "scenes").mkdir()
    (folder / "kit").mkdir()
    (folder / "scenes" / "named.js").write_text('import * as THREE from "three";\nimport {build} from "../kit/stage.js";\n', encoding="utf-8")
    (folder / "scenes" / "bare.js").write_text('import {read} from "../kit/song.js";\n', encoding="utf-8")
    (folder / "scenes" / "told.js").write_text("// no PJ ABSI here, he is not in this picture\nexport const one = 1;\n", encoding="utf-8")
    (folder / "kit" / "stage.js").write_text('import {\n  paint,\n} from "./name.js";\nimport "./song.js";\n', encoding="utf-8")
    (folder / "kit" / "name.js").write_text('import "./stage.js";\npen.fillText("PJ ABSI", 0, 0);\n', encoding="utf-8")
    (folder / "kit" / "song.js").write_text("export const read = 1;\n", encoding="utf-8")


def test_a_picture_that_shows_the_artist_name_needs_no_watermark():
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        _write_scene_folder(folder=folder)
        answer_dict = {name: song_watermark.is_watermark_needed(effect_name=name, visualizer_folder=folder) for name in ("named", "bare", "told")}
    harness.check("the name in an imported file counts", answer_dict["named"] is False, str(answer_dict))
    harness.check("a picture with no name keeps the watermark", answer_dict["bare"] is True, str(answer_dict))
    harness.check("the name in a comment alone is no name in the picture", answer_dict["told"] is True, str(answer_dict))


def test_a_name_drawn_on_two_lines_needs_no_watermark_defect():
    # Defect: three pictures that write PJ over ABSI would have got the watermark MVS beside the artist's name.
    # Fix: each word of the name drawn by itself counts as the name.
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        _write_scene_folder(folder=folder)
        (folder / "scenes" / "stamp.js").write_text('pen.fillText("PJ", 0, 0);\npen.fillText("ABSI", 0, 90);\n', encoding="utf-8")
        (folder / "scenes" / "half.js").write_text('pen.fillText("PJ", 0, 0);\n', encoding="utf-8")
        answer_dict = {name: song_watermark.is_watermark_needed(effect_name=name, visualizer_folder=folder) for name in ("stamp", "half")}
    harness.check("both words count as the name, one word does not", answer_dict == {"stamp": False, "half": True}, str(answer_dict))


def test_a_picture_that_does_not_exist_is_refused():
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        _write_scene_folder(folder=folder)
        refusal = ""
        try:
            song_watermark.is_watermark_needed(effect_name="misspelled", visualizer_folder=folder)
        except FileNotFoundError as error:
            refusal = str(error)
    harness.check("a misspelled picture is no silent yes or no", "misspelled" in refusal, refusal)


def test_a_text_without_the_watermark_names_no_font_of_it():
    text = f"Voice: none.\nFonts: {FONT_CREDIT}\n\nDISCLAIMER"
    harness.check("a line with the watermark's font alone leaves",
                  song_watermark.remove_watermark_credit(text=text) == "Voice: none.\n\nDISCLAIMER",
                  song_watermark.remove_watermark_credit(text=text))


def test_every_upload_script_asks_whether_the_watermark_is_needed():
    for script_name in ("upload_long_song.sh", "upload_loved_song.sh", "post_song_on_tiktok.sh", "release_accepted_song.sh"):
        script_text = (SCRIPT_FOLDER / script_name).read_text(encoding="utf-8")
        harness.check(f"{script_name} asks", "song_watermark.py needed" in script_text.replace('"', ""), script_name)
