"""The retired-names upgrade: old saved JSON keys are renamed to the new ones, values stay as they are."""

from __future__ import annotations

from support import harness

from utils import retired_names_utils


def test_old_keys_are_renamed_through_dicts_and_lists():
    saved = {"scenes": [{"slug": "s01", "beats": [{"beat_number": 1, "text": "Hello"}, {"beat_number": 2}]}]}
    upgraded = retired_names_utils.upgrade_retired_names(saved)
    expected = {"scenes": [{"slug": "s01", "animations": [{"animation_number": 1, "text": "Hello"},
                                                          {"animation_number": 2}]}]}
    harness.check("old keys are renamed at every depth", upgraded == expected, str(upgraded))


def test_the_input_is_not_changed_and_values_are_untouched():
    saved = {"beat": {"beats": "a text that says beats"}}
    upgraded = retired_names_utils.upgrade_retired_names(saved)
    harness.check("the input keeps its old keys", saved == {"beat": {"beats": "a text that says beats"}}, str(saved))
    harness.check("a value holding an old word stays as it is",
                  upgraded == {"animation": {"animations": "a text that says beats"}}, str(upgraded))


def test_the_new_key_wins_when_both_are_present():
    for saved in ({"beats": [1], "animations": [2]}, {"animations": [2], "beats": [1]}):
        upgraded = retired_names_utils.upgrade_retired_names(saved)
        harness.check(f"the new key's value is kept when the keys come as {list(saved)}", upgraded == {"animations": [2]},
                      str(upgraded))


def test_new_data_passes_through_unchanged():
    new = {"animations": [{"animation_number": 1}], "n": 3, "flag": None}
    upgraded = retired_names_utils.upgrade_retired_names(new)
    harness.check("data with no old key comes back equal", upgraded == new, str(upgraded))


def test_a_project_saved_with_a_concept_and_a_taste_opens_with_its_playbook_and_type():
    saved = {"concept": "who-is", "videoStyle": "who-is-actor", "taste": "film-set", "tasteReason": "he lived on film sets"}
    upgraded = retired_names_utils.upgrade_retired_names(saved)
    expected = {"playbook": "who-is", "videoStyle": "who-is-actor", "videoType": "film-set", "videoTypeReason": "he lived on film sets"}
    harness.check("the old names of the playbook and the type are read as the new ones", upgraded == expected, str(upgraded))


def test_the_list_names_the_six_retired_keys():
    harness.check("the six retired keys and their new names",
                  retired_names_utils.RETIRED_KEYS == {"beats": "animations", "beat": "animation",
                                                       "beat_number": "animation_number", "concept": "playbook",
                                                       "taste": "videoType", "tasteReason": "videoTypeReason"},
                  str(retired_names_utils.RETIRED_KEYS))
