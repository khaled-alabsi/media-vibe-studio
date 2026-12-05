"""The icon library on disk: Tabler's outline icons (MIT), each with the words that find it, and the one call that
installs them from the package `fetch-assets` downloads.

A scene names an icon by its Tabler name ("server", "lock", "cloud"); the director finds names by word here. Every
icon is a stroke drawing on a 24 x 24 grid; the invisible frame path each file carries is dropped on install, so a
renderer that colours the strokes never draws it as a box.
"""

from __future__ import annotations

import io
import json
import re
import tarfile
from functools import lru_cache
from pathlib import Path

import config

ICON_ROOT = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "icons"   # gitignored; `fetch-assets` fills it
ICON_SET = "tabler"                                           # the folder the SVGs are written to
INDEX_FILE = "index.json"                                     # one entry per icon: name, category, tags
LICENSE_NOTE = "Tabler Icons 3.50.0, MIT License, https://tabler.io/icons"
PACK_SVG_DIR = "package/icons/outline/"                       # where the package keeps the outline SVGs
PACK_INDEX = "package/icons.json"                             # the package's own list of names, categories and tags
FRAME_PATH = re.compile(r'\s*<path stroke="none"[^>]*/>')     # the invisible 24 x 24 frame every Tabler file opens with
NAME_MATCH_SCORE = 10                                         # a word that is the icon's name, or part of it
TAG_MATCH_SCORE = 3                                           # a word among the icon's tags
CATEGORY_MATCH_SCORE = 1                                      # a word that is the icon's category
MENU_ICONS_PER_WORD = 2                                       # the best two icons each spoken word finds
MENU_LIMIT = 120                                              # a director's menu: the common icons plus the video's own
BRAND_PREFIX = "brand-"                                       # Tabler's brand logos
NUMBER_PREFIX = "number-"                                     # digit glyphs; a number is a label, never a picture
COMMON_ICONS = ("id-badge", "server", "database", "cloud", "network", "api", "cpu",
                "device-laptop", "device-mobile", "code", "terminal", "bug", "package", "brand-docker", "git-branch",
                "git-merge", "git-pull-request", "git-commit", "rocket", "settings", "tool", "lock", "key", "shield",
                "certificate", "mail", "message-circle", "bell", "file-text", "folder", "report-analytics", "tag",
                "list-check", "check", "alert-triangle", "search", "filter", "refresh", "arrows-exchange", "clock",
                "calendar", "chart-bar", "chart-line", "coin", "currency-dollar", "shopping-cart", "truck", "home",
                "building-bank", "world", "flask", "test-pipe", "book", "school", "bulb")  # always on the menu: the
                                                                                          # things explainers draw most
MENU_MIN_WORD_LENGTH = 4                                      # shorter words are mostly "the", "and", "into"
MENU_SKIP_WORDS = {"that", "this", "with", "from", "into", "than", "then", "they", "them", "their", "there", "where",
                   "when", "what", "which", "while", "every", "each", "your", "have", "will", "only", "also", "just",
                   "more", "most", "some", "same", "like", "make", "made", "takes", "take", "goes", "gets", "first",
                   "next", "last", "once", "both", "after", "before", "over", "under", "about", "because", "until"}

__all__ = ["ICON_ROOT", "LICENSE_NOTE", "install_pack", "is_installed", "is_icon_known", "build_icon_path",
           "find_icons", "build_icon_menu", "read_index", "is_person_icon"]


def is_installed() -> bool:
    return (ICON_ROOT / INDEX_FILE).is_file()


def install_pack(payload: bytes) -> int:
    """Write every outline SVG of the Tabler package (its frame path dropped) and the index; give me how many."""

    svg_dir = ICON_ROOT / ICON_SET
    svg_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as pack:
        package_index = json.load(pack.extractfile(PACK_INDEX))
        written = []
        for member in pack.getmembers():
            if not (member.isfile() and member.name.startswith(PACK_SVG_DIR) and member.name.endswith(".svg")):
                continue
            name = Path(member.name).stem
            svg_text = pack.extractfile(member).read().decode("utf-8")
            (svg_dir / f"{name}.svg").write_text(FRAME_PATH.sub("", svg_text, count=1), encoding="utf-8")
            written.append(name)
    entries = [{"name": name, "category": package_index.get(name, {}).get("category", ""),
                "tags": package_index.get(name, {}).get("tags", [])} for name in sorted(written)]
    (ICON_ROOT / "LICENSE.txt").write_text(LICENSE_NOTE + "\n", encoding="utf-8")
    partial = ICON_ROOT / (INDEX_FILE + ".partial")
    partial.write_text(json.dumps({"set": ICON_SET, "license": LICENSE_NOTE, "icons": entries}), encoding="utf-8")
    partial.replace(ICON_ROOT / INDEX_FILE)              # written last: its presence means the library is whole
    read_index.cache_clear()

    return len(entries)


def read_index() -> dict[str, dict]:
    """Every installed icon by name; empty when the library is not installed. A library installed later is seen at once."""

    if not is_installed():
        return {}

    return _load_index()


@lru_cache(maxsize=1)
def _load_index() -> dict[str, dict]:
    index = json.loads((ICON_ROOT / INDEX_FILE).read_text(encoding="utf-8"))

    return {entry["name"]: entry for entry in index["icons"]}


read_index.cache_clear = _load_index.cache_clear        # callers and tests clear the index through `read_index`


def is_icon_known(name: str) -> bool:
    return name in read_index()


# the owner's hard rule: a person is never an icon, in any template ("never use people as icons, never ever"); a
# person is a 3D person, a photo or a talking avatar face
PERSON_ICON_FIRST_WORDS = {"user", "users", "person", "people", "man", "woman", "friends", "mood", "gender", "face",
                           "old", "accessible", "disabled", "wheelchair", "walk", "run", "swimming", "yoga", "karate",
                           "pray", "stretching", "skateboarding", "ski", "trekking", "treadmill", "massage",
                           "physotherapist", "empathize", "meeple"}     # `mood-happy`, `walk`; never `device-tv-old`
# anywhere in the name: `calendar-user`, `message-user`, and a face on a thing (`calendar-smile`, `file-smile`): the
# owner's "never ever" covers a face as much as a figure
PERSON_ICON_WORDS = {"user", "users", "smile", "mood", "face"}
PERSON_ICON_NAMES = {"play-basketball", "play-football", "play-handball", "play-volleyball", "waterpolo",
                     "monkeybar", "fall",                      # sport figures whose names say no person
                     "id-badge", "id-badge-2", "id", "license"}  # a badge or card that draws a head and shoulders
PERSON_ICON_TAGS = {"person", "persons", "people", "man", "men", "woman", "women", "boy", "girl", "user", "users",
                    "avatar", "pedestrian", "elderly", "senior", "runner", "swimmer", "guy", "lady"}


def is_person_icon(name: str) -> bool:
    """Whether an icon draws a person or a face, by the words of its name or its tags; a brand's logo never does."""

    if name.startswith(BRAND_PREFIX):
        return False
    name_word_list = name.split("-")
    if name_word_list[0] in PERSON_ICON_FIRST_WORDS or set(name_word_list) & PERSON_ICON_WORDS:
        return True
    if name in PERSON_ICON_NAMES:
        return True
    tags = {str(tag).lower() for tag in (read_index().get(name, {}).get("tags") or [])}

    return bool(tags & PERSON_ICON_TAGS)


def build_icon_path(name: str) -> Path:
    return ICON_ROOT / ICON_SET / f"{name}.svg"


def build_icon_menu(texts: list[str],
                    per_word: int = MENU_ICONS_PER_WORD,
                    limit: int = MENU_LIMIT) -> list[str]:
    """The icons a video's own words find, in the order the words first appear: the names a director may choose from.
    Empty when the library is not installed."""

    menu: list[str] = [name for name in COMMON_ICONS if is_icon_known(name) and not is_person_icon(name)]
    seen_words: set[str] = set()
    # a brand is a name, written with a capital ("Docker", "LINE"); the plain word "line" or "counter" brought
    # `brand-line` and `brand-days-counter`
    capitalised = {word.lower() for word in re.findall(r"\b[A-Z][A-Za-z]+", " ".join(texts))}
    for word in re.findall(r"[a-z]+", " ".join(texts).lower()):
        if len(word) < MENU_MIN_WORD_LENGTH or word in seen_words or word in MENU_SKIP_WORDS:
            continue
        seen_words.add(word)
        # a brand's logo only when the word is the brand ("docker"), never because a tag matched ("couchsurfing")
        found = [name for name in find_icons(word, per_word + 2)
                 if (not name.startswith(BRAND_PREFIX) or (word in name.split("-") and word in capitalised))
                 and not name.startswith(NUMBER_PREFIX) and not is_person_icon(name)]
        # an icon named for the word ("gate" -> none, "branch" -> git-branch) before one a tag matched ("quality" ->
        # uhd); a word that names no icon brings at most one tag match
        named = [name for name in found if word in name.split("-")]
        menu.extend(name for name in (named[:per_word] or found[:1]) if name not in menu)
        if len(menu) >= limit:
            break

    return menu[:limit]


def find_icons(words: str,
               limit: int = 8) -> list[str]:
    """The icons that best match these words, best first: a word in the name counts most, then a tag, then the
    category."""

    query = [word for word in re.findall(r"[a-z0-9]+", words.lower()) if len(word) > 1]
    scores = {}
    for name, entry in read_index().items():
        name_parts = name.split("-")
        tags = {str(tag).lower() for tag in entry["tags"]}        # a few Tabler tags are numbers ("404")
        score = sum(NAME_MATCH_SCORE * (word in name_parts) + TAG_MATCH_SCORE * (word in tags)
                    + CATEGORY_MATCH_SCORE * (word == entry["category"].lower()) for word in query)
        if score:
            # a shorter name is the plainer icon: "server" before "server-bolt"
            scores[name] = (score, -len(name_parts))

    return sorted(scores, key=lambda name: scores[name], reverse=True)[:limit]
