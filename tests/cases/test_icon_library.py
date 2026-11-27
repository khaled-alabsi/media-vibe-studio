"""The icon library: installed from the package with its frame path dropped, and found by the words a scene uses."""

import io
import json
import tarfile
import tempfile
from pathlib import Path

from support import harness

from services import icon_library_service

FRAME = '<path stroke="none" d="M0 0h24v24H0z" fill="none"/>'


def _svg(body: str) -> str:
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor">\n  {FRAME}\n  {body}\n</svg>\n'


def _build_pack() -> bytes:
    """A tiny Tabler-shaped package: three outline icons, one filled icon that must be skipped, and the index."""

    files = {"package/icons.json": json.dumps({
                 "server": {"category": "Devices", "tags": ["storage", "hosting", 404]},
                 "server-bolt": {"category": "Devices", "tags": ["power"]},
                 "lock": {"category": "System", "tags": ["padlock", "security"]},
                 "brand-surfhost": {"category": "Brand", "tags": ["server", "hosting"]}}),
             "package/icons/outline/brand-surfhost.svg": _svg('<path d="M2 2h3"/>'),
             "package/icons/outline/server.svg": _svg('<path d="M3 7h18"/>'),
             "package/icons/outline/server-bolt.svg": _svg('<path d="M3 9h18"/>'),
             "package/icons/outline/lock.svg": _svg('<path d="M5 13h14"/>'),
             "package/icons/filled/lock.svg": _svg('<path d="M1 1h1"/>')}
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as pack:
        for name, text in files.items():
            data = text.encode("utf-8")
            info = tarfile.TarInfo(name)
            info.size = len(data)
            pack.addfile(info, io.BytesIO(data))

    return buffer.getvalue()


def _install_into_temp() -> Path:
    root = Path(tempfile.mkdtemp())
    icon_library_service.ICON_ROOT = root
    icon_library_service.read_index.cache_clear()
    count = icon_library_service.install_pack(_build_pack())
    harness.check("four outline icons installed, the filled one skipped", count == 4, str(count))

    return root


def test_installed_icons_keep_their_strokes_and_lose_the_invisible_frame():
    saved = icon_library_service.ICON_ROOT
    try:
        _install_into_temp()
        server = icon_library_service.build_icon_path("server").read_text(encoding="utf-8")
        harness.check("the frame path is gone", 'stroke="none"' not in server, server)
        harness.check("the drawing stays", '<path d="M3 7h18"/>' in server, server)
        harness.check("the library says it is installed", icon_library_service.is_installed())
        harness.check("a known name is known, an invented one is not",
                      icon_library_service.is_icon_known("lock") and not icon_library_service.is_icon_known("waiter"))
    finally:
        icon_library_service.ICON_ROOT = saved
        icon_library_service.read_index.cache_clear()


def test_words_find_icons_by_name_first_then_tags_and_the_plainer_name_wins():
    saved = icon_library_service.ICON_ROOT
    try:
        _install_into_temp()
        harness.check("a tag finds its icon", icon_library_service.find_icons("padlock") == ["lock"],
                      str(icon_library_service.find_icons("padlock")))
        harness.check("the plain server comes before server-bolt",
                      icon_library_service.find_icons("server")[:2] == ["server", "server-bolt"],
                      str(icon_library_service.find_icons("server")))
        harness.check("a numeric tag does not break the search", icon_library_service.find_icons("404") == ["server"],
                      str(icon_library_service.find_icons("404")))
        harness.check("a word nothing matches finds nothing", icon_library_service.find_icons("kitchen") == [])
    finally:
        icon_library_service.ICON_ROOT = saved
        icon_library_service.read_index.cache_clear()


def test_the_menu_holds_the_common_icons_and_the_words_icons_but_no_brand_a_tag_matched():
    saved = icon_library_service.ICON_ROOT
    try:
        _install_into_temp()
        menu = icon_library_service.build_icon_menu(["The server keeps every secure padlock."])
        harness.check("a common icon the library holds leads the menu", menu[0] in ("server", "lock"), str(menu))
        harness.check("the words find their icons", {"server", "lock"} <= set(menu), str(menu))
        harness.check("a brand logo only a tag matched is left out", "brand-surfhost" not in menu, str(menu))
        harness.check("a common icon the library lacks is left out", "rocket" not in menu, str(menu))
        # defect: the plain words "line" and "counter" brought brand logos; a brand is a name, written capitalised
        plain = icon_library_service.build_icon_menu(["we pay surfhost to keep the server up"])
        harness.check("a brand's word written plain brings no logo", "brand-surfhost" not in plain, str(plain))
        named = icon_library_service.build_icon_menu(["We pay Surfhost to keep the server up"])
        harness.check("the brand written as a name brings its logo", "brand-surfhost" in named, str(named))
    finally:
        icon_library_service.ICON_ROOT = saved
        icon_library_service.read_index.cache_clear()


def _install_icon_index(icon_index: dict[str, dict]) -> None:
    """Install a Tabler-shaped package holding one outline icon per entry of this index into a fresh folder."""

    files = {"package/icons.json": json.dumps(icon_index),
             **{f"package/icons/outline/{name}.svg": _svg('<path d="M3 7h18"/>') for name in icon_index}}
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as pack:
        for name, text in files.items():
            data = text.encode("utf-8")
            info = tarfile.TarInfo(name)
            info.size = len(data)
            pack.addfile(info, io.BytesIO(data))
    icon_library_service.ICON_ROOT = Path(tempfile.mkdtemp())
    icon_library_service.read_index.cache_clear()
    icon_library_service.install_pack(buffer.getvalue())


PEOPLE_AND_THINGS_INDEX = {"user": {"category": "System", "tags": ["person", "account"]},
                           "users": {"category": "System", "tags": ["people", "group"]},
                           "man": {"category": "", "tags": ["male", "gender"]},
                           "mood-happy": {"category": "Mood", "tags": ["smile", "emoji"]},
                           "calendar-user": {"category": "System", "tags": ["date", "meeting"]},
                           "address-book": {"category": "", "tags": ["contact", "person"]},
                           "key": {"category": "", "tags": ["password", "login"]},
                           "calendar": {"category": "System", "tags": ["date", "day"]},
                           "building-bank": {"category": "Buildings", "tags": ["money", "finance"]},
                           "device-mobile": {"category": "Devices", "tags": ["phone", "smartphone"]},
                           "manual-gearbox": {"category": "Vehicles", "tags": ["car", "drive"]},
                           "device-tv-old": {"category": "Devices", "tags": ["screen", "television"]},
                           "brand-chatter": {"category": "Brand", "tags": ["people", "team"]}}


def test_an_icon_of_a_person_a_face_or_a_group_counts_as_a_person():
    saved = icon_library_service.ICON_ROOT
    try:
        _install_icon_index(PEOPLE_AND_THINGS_INDEX)
        people = {"user", "users", "man", "mood-happy", "calendar-user", "address-book"}
        verdicts = {name: icon_library_service.is_person_icon(name) for name in PEOPLE_AND_THINGS_INDEX}
        harness.check("a person, a group, a face and a person on a thing count as people, by name or by tag",
                      {name for name, is_person in verdicts.items() if is_person} == people, str(verdicts))
        harness.check("a word that only starts like one (`manual`, `old` at the end) and a brand's logo do not",
                      not any(verdicts[name] for name in ("manual-gearbox", "device-tv-old", "brand-chatter")),
                      str(verdicts))
    finally:
        icon_library_service.ICON_ROOT = saved
        icon_library_service.read_index.cache_clear()


def test_the_directors_menu_never_offers_a_person_icon():
    saved = icon_library_service.ICON_ROOT
    try:
        _install_icon_index(PEOPLE_AND_THINGS_INDEX)
        menu = icon_library_service.build_icon_menu(["The user, a happy man, keeps the key to the bank calendar."])
        harness.check("the things the words name are offered", {"key", "calendar", "building-bank"} <= set(menu),
                      str(menu))
        harness.check("no person, group or face is offered", not any(icon_library_service.is_person_icon(name)
                                                                   for name in menu), str(menu))
    finally:
        icon_library_service.ICON_ROOT = saved
        icon_library_service.read_index.cache_clear()


def test_without_the_library_nothing_is_known_and_nothing_breaks():
    saved = icon_library_service.ICON_ROOT
    try:
        icon_library_service.ICON_ROOT = Path(tempfile.mkdtemp())
        icon_library_service.read_index.cache_clear()
        harness.check("not installed", not icon_library_service.is_installed())
        harness.check("no icon is known", not icon_library_service.is_icon_known("server"))
        harness.check("a search finds nothing", icon_library_service.find_icons("server") == [])
    finally:
        icon_library_service.ICON_ROOT = saved
        icon_library_service.read_index.cache_clear()
