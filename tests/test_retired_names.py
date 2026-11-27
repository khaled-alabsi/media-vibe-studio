"""The retired-names upgrade: old saved JSON keys are renamed to the new ones, values stay as they are."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import retired_names_service  # noqa: E402


def test_old_keys_are_renamed_through_dicts_and_lists():
    saved = {"scenes": [{"slug": "s01", "beats": [{"beat_number": 1, "text": "Hello"}, {"beat_number": 2}]}]}
    upgraded = retired_names_service.upgrade_retired_names(saved)
    assert upgraded == {"scenes": [{"slug": "s01", "animations": [{"animation_number": 1, "text": "Hello"},
                                                                  {"animation_number": 2}]}]}


def test_the_input_is_not_changed_and_values_are_untouched():
    saved = {"beat": {"beats": "a text that says beats"}}
    upgraded = retired_names_service.upgrade_retired_names(saved)
    assert saved == {"beat": {"beats": "a text that says beats"}}
    assert upgraded == {"animation": {"animations": "a text that says beats"}}


def test_the_new_key_wins_when_both_are_present():
    assert retired_names_service.upgrade_retired_names({"beats": [1], "animations": [2]}) == {"animations": [2]}
    assert retired_names_service.upgrade_retired_names({"animations": [2], "beats": [1]}) == {"animations": [2]}


def test_new_data_passes_through_unchanged():
    new = {"animations": [{"animation_number": 1}], "n": 3, "flag": None}
    assert retired_names_service.upgrade_retired_names(new) == new


def test_the_list_names_the_three_retired_keys():
    assert retired_names_service.RETIRED_KEYS == {"beats": "animations", "beat": "animation", "beat_number": "animation_number"}
