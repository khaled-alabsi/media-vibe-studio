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
