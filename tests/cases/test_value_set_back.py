"""The commit-time warning for a value set back to one it had before reads the staged change's number lines."""

from __future__ import annotations

import importlib.util

from support import harness

import config

SCRIPT_FILE = config.PLAYBOOK_ROOT / "scripts" / "check_value_set_back.py"


def _load_script():
    spec = importlib.util.spec_from_file_location("check_value_set_back", SCRIPT_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def test_a_staged_number_change_is_found_with_its_old_value():
    # The subtitles' row went 1690, then 1364, then back to 1690; the owner asked for a warning when a value goes back.
    script = _load_script()
    diff_text = "\n".join(["diff --git a/src/config.py b/src/config.py", "--- a/src/config.py", "+++ b/src/config.py",
                           "@@ -217 +217 @@", "-    shorts_caption_top_px: int = 1364", "+    shorts_caption_top_px: int = 1690",
                           "--- a/x.json", "+++ b/x.json", "@@ -1 +1 @@", '-  "top": 3,', '+  "top": 3,'])
    found = script._list_changed_numbers(diff_text)
    harness.check("the row's change from 1364 to 1690 is found, and a line whose number did not change is not",
                  found == [("src/config.py", "shorts_caption_top_px", "1364", "shorts_caption_top_px: int = 1690")], str(found))


def test_a_number_written_another_way_is_no_change_defect():
    # Defect: a Studio sample saved again wrote "at": 0.0 where it had "at": 0, and the commit printed a warning for each that 0
    # went "back" to 0.0. Fix: the numbers are compared as numbers, so 0 and 0.0 are the same value.
    script = _load_script()
    diff_text = "\n".join(["--- a/p.json", "+++ b/p.json", "@@ -1 +1 @@", '-  "at": 0,', '+  "at": 0.0,',
                           '-  "x": 0.5,', '+  "x": 0.05,'])
    found = script._list_changed_numbers(diff_text)
    harness.check("0 written as 0.0 is not found, and 0.5 changed to 0.05 still is",
                  found == [("p.json", '"x"', "0.5", '"x": 0.05,')], str(found))
