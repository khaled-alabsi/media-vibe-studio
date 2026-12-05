"""Announcer styles: the files of `assets/announcer-styles/`. A style loads, every sound it names is in the sound library with its
licence, a misspelled key is refused, and the menu entries carry what the page shows."""

from __future__ import annotations

import json

from pydantic import ValidationError

from support import harness

from models.announcer_style import AnnouncerStyleSpec
from models.announcer_style_errors import AnnouncerOpeningRefused
from models.announcer_style_errors import AnnouncerStyleUnknown
from services import announcer_style_service
from services import music_bed_service

STYLE_ID = "arena-model-showdown"
KIND_ID_LIST = ["hush", "rising", "louder", "corner", "name"]


def _read_library() -> list[dict]:
    return json.loads(music_bed_service.INDEX_FILE.read_text(encoding="utf-8"))["sounds"]


def test_the_arena_style_loads_with_its_voice_and_its_five_kinds_of_line_in_the_order_the_page_offers_them():
    style = announcer_style_service.load_style(STYLE_ID)
    harness.check("the style is listed", STYLE_ID in announcer_style_service.list_style_ids(), str(announcer_style_service.list_style_ids()))
    harness.check("it speaks with ZONOS3-Mini's Thaddeus", (style.voice.engine, style.voice.voice) == ("zonos3", "Thaddeus"), str(style.voice))
    harness.check("its kinds are hush, rising, louder, corner, name", [kind.id for kind in style.kinds] == KIND_ID_LIST,
                  str([kind.id for kind in style.kinds]))
    harness.check("every kind has voice numbers, a seed and a one-line use", all(kind.controls and kind.seed and kind.use_for for kind in style.kinds))
    name_kind = announcer_style_service.find_kind(style, "name")
    harness.check("the name kind puts its own numbers on the shouted name", name_kind.span_controls.get("emphasis_nv_nodur.emphasis") == 4.5,
                  str(name_kind.span_controls))


def test_every_sound_the_style_names_is_in_the_library_with_its_file_and_its_licence():
    style = announcer_style_service.load_style(STYLE_ID)
    library = {entry["id"]: entry for entry in _read_library()}
    sound_id_list = announcer_style_service.list_sound_ids(style)
    harness.check("the style names 12 distinct library entries: 11 sounds and the entrance music", len(sound_id_list) == 12,
                  str(len(sound_id_list)))
    for sound_id in sound_id_list:
        entry = library.get(sound_id)
        harness.check(f"{sound_id} is in the library as an announcer sound", entry is not None and entry["kind"] == "announcer", str(entry))
        harness.check(f"{sound_id} has its licence and where it came from", bool(entry and entry.get("licence") and entry.get("licence_url")
                                                                                 and entry.get("author") and entry.get("source_url")), str(entry))
        harness.check(f"{sound_id} has its file", announcer_style_service.find_sound_file(sound_id).is_file())
    announcer_style_service.check_style_sounds(style)


def test_a_sound_the_library_lacks_and_a_style_or_a_kind_that_does_not_exist_are_refused_by_name():
    for call, name in ((lambda: announcer_style_service.find_sound_file("announcer-no-such-sound"), "announcer-no-such-sound"),
                       (lambda: announcer_style_service.load_style("no-such-style"), "no-such-style"),
                       (lambda: announcer_style_service.find_kind(announcer_style_service.load_style(STYLE_ID), "mumble"), "mumble")):
        try:
            call()
            harness.check(f"{name} is refused", False, "it was found")
        except (AnnouncerOpeningRefused, AnnouncerStyleUnknown) as refused:
            harness.check(f"{name} is refused and named", name in str(refused), str(refused))


def test_a_misspelled_key_in_a_style_file_is_an_error_not_something_skipped():
    style_text = (announcer_style_service.STYLE_DIR / f"{STYLE_ID}.json").read_text(encoding="utf-8")
    broken = json.loads(style_text)
    broken["kinds"][0]["controlz"] = broken["kinds"][0].pop("controls")
    try:
        AnnouncerStyleSpec.model_validate(broken)
        harness.check("a misspelled key is refused", False, "it was read")
    except ValidationError as refused:
        harness.check("a misspelled key is refused and named", "controlz" in str(refused), str(refused)[:300])
    harness.check("the file as it stands is read", AnnouncerStyleSpec.model_validate(json.loads(style_text)).id == STYLE_ID)


def test_the_menu_entries_carry_each_style_and_its_kinds_as_the_page_reads_them():
    entry_list = announcer_style_service.build_menu_entries()
    entry = next(entry for entry in entry_list if entry["id"] == STYLE_ID)
    harness.check("the entry has a title and a summary", bool(entry["title"] and entry["summary"]), str(entry)[:200])
    harness.check("the entry lists the kinds with what each is for", [kind["id"] for kind in entry["kinds"]] == KIND_ID_LIST
                  and all(kind["title"] and kind["useFor"] for kind in entry["kinds"]), str(entry["kinds"])[:300])
