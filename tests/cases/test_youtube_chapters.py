"""A description's list of times goes up only in a form YouTube shows as chapters."""

import importlib.util
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "youtube_upload.py"


def _find_refusal(description: str) -> str:
    """Give me the refusal text of the check every upload and update runs, or an empty text when the description may go up."""

    spec = importlib.util.spec_from_file_location("youtube_upload_under_test", SCRIPT_PATH)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    script.os.environ["YT_CHECKED"] = "yes"
    try:
        script._require_checked_description(title="Venom - PJ ABSI",
                                            description=description)
    except SystemExit as stop:
        return str(stop.code)
    finally:
        del script.os.environ["YT_CHECKED"]

    return ""


def test_a_chapter_under_ten_seconds_went_up_and_youtube_showed_no_chapters_defect():
    # The defect: song descriptions went up with two chapters 7 to 9 seconds apart, and YouTube then shows no chapters at all.
    # The fix: every upload and every update refuses such a list and names the chapter that is too short.
    short_refusal = _find_refusal("A song.\n\n0:00 One note\n0:14 The drop\n0:22 Every face lights up\n1:45 The lasers\n")
    fitting_refusal = _find_refusal("A song.\n\n0:00 One note\n0:12 The drop\n0:22 Every face lights up\n1:02:05 The end\n")

    harness.check("the short chapter is refused by its time", "the chapter at 0:14 lasts 8 seconds" in short_refusal, short_refusal)
    harness.check("chapters of 10 seconds and more may go up", fitting_refusal == "", fitting_refusal)


def test_a_list_of_times_starts_at_zero_and_has_three_chapters_or_is_left_out():
    late_refusal = _find_refusal("0:05 One\n0:30 Two\n1:00 Three\n")
    few_refusal = _find_refusal("0:00 One\n0:30 Two\n")
    plain_refusal = _find_refusal("A song of 3:05 minutes, with no list of times.\n")

    harness.check("a list that starts late is refused", "does not start at 0:00" in late_refusal, late_refusal)
    harness.check("two chapters are refused", "lists 2 times" in few_refusal, few_refusal)
    harness.check("a time inside a sentence is no chapter", plain_refusal == "", plain_refusal)
