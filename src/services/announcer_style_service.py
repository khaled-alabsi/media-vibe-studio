"""Announcer styles: the files of `assets/announcer-styles/` that say how an announcer opening is spoken and what sounds
play around it. A scene names one by its file's name (`arena-model-showdown`); its animations then each take one of the
style's kinds of line."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import config
from models.announcer_style import AnnouncerKindSpec
from models.announcer_style import AnnouncerStyleSpec
from models.announcer_style_errors import AnnouncerOpeningRefused
from models.announcer_style_errors import AnnouncerStyleUnknown
from services import music_bed_service

STYLE_DIR = config.PLAYBOOK_ROOT / "assets" / "announcer-styles"
SOUND_KIND = "announcer"                                      # the kind of the library's entries that a style's cues name


@lru_cache(maxsize=None)
def _read_style_file(path: Path) -> AnnouncerStyleSpec:
    return AnnouncerStyleSpec.model_validate(json.loads(path.read_text(encoding="utf-8")))


def list_styles() -> list[AnnouncerStyleSpec]:
    """Give me every style in the folder, in the order its menu shows them."""

    style_list = [_read_style_file(path) for path in sorted(STYLE_DIR.glob("*.json"))]

    return sorted(style_list, key=lambda style: style.place)


def list_style_ids() -> list[str]:
    """Give me the names of the styles, in the order its menu shows them."""

    return [style.id for style in list_styles()]


def load_style(name: str) -> AnnouncerStyleSpec:
    """Give me the style named `name`; one that is not in the folder is refused by name, with the ones there are."""

    path = STYLE_DIR / f"{name}.json"
    if not name or not path.is_file():
        raise AnnouncerStyleUnknown(f"there is no announcer style {name!r}: the ones there are are "
                                    f"{', '.join(list_style_ids())}")

    return _read_style_file(path)


def find_kind(style: AnnouncerStyleSpec,
              kind: str) -> AnnouncerKindSpec:
    """Give me the kind of line `kind` of the style; a kind it does not have is refused by name, with the ones it has."""

    for kind_spec in style.kinds:
        if kind_spec.id == kind:
            return kind_spec

    raise AnnouncerOpeningRefused(f"the announcer style {style.id!r} has no kind of line {kind!r}: its kinds are "
                                  f"{', '.join(kind_spec.id for kind_spec in style.kinds)}")


def find_sound_file(sound_id: str) -> Path:
    """Give me the file of the library's announcer sound `sound_id`; one the library lacks is refused by name."""

    sound_list = json.loads(music_bed_service.INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
    entry = next((sound for sound in sound_list if sound["id"] == sound_id and sound["kind"] == SOUND_KIND), None)
    if entry is None:
        raise AnnouncerOpeningRefused(f"the sound library has no announcer sound {sound_id!r}")
    sound_file = music_bed_service.SOUND_DIR / entry["file"]
    if not sound_file.is_file():
        raise AnnouncerOpeningRefused(f"the sound library lists {sound_id!r} but its file {entry['file']} is missing")

    return sound_file


def list_sound_ids(style: AnnouncerStyleSpec) -> list[str]:
    """Give me the library sounds the style's cues and music name, each once, in the order they first appear."""

    sound_id_list = [cue.sound for cue in style.sounds] + [cue.sound for cue in style.music]

    return [sound_id for position, sound_id in enumerate(sound_id_list) if sound_id not in sound_id_list[:position]]


def check_style_sounds(style: AnnouncerStyleSpec) -> None:
    """Refuse by name a style whose cues name a sound the library does not hold."""

    for sound_id in list_sound_ids(style=style):
        find_sound_file(sound_id=sound_id)


def build_menu_entries() -> list[dict]:
    """Give me the styles as the Studio's menus read them: each one's id, title, summary, and its kinds of line with what each
    is for."""

    return [{"id": style.id, "title": style.title, "summary": style.summary,
             "kinds": [{"id": kind.id, "title": kind.title, "useFor": kind.use_for} for kind in style.kinds]}
            for style in list_styles()]
