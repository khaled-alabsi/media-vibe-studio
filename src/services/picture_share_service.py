"""Finds the pictures a video would share with another finished video, so that two videos of one person never look like one.
The finished videos are the Studio's samples: every finished video is kept as one (constitution rule 39)."""

from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path

from services import photo_repeat_service

PROJECT_FILE = "project.json"
# The page a picture's credit names: every cut made here has the same. An address with no page after the site's name (a map site's
# own address, under every picture from space) does not say which picture it is, so it does not count.
SOURCE_ADDRESS = re.compile(r"https?://[^\s|/]+/[^\s|]+")
# The page of a whole collection of satellite pictures: every picture cut from it has this address, so it does not count either.
COLLECTION_PAGE = re.compile(r"https?://registry\.opendata\.aws/")
# A licence's own page stands under every picture given with that licence, so it names no picture: the credit's next address does.
LICENCE_PAGE = re.compile(r"https?://creativecommons\.org/")
# Commons keeps cropped copies of one photo under pages of their own, and each copy's name still holds the photo's Flickr number.
FLICKR_NUMBER = re.compile(r"(?<!\d)\d{10,11}(?!\d)")
WORD = re.compile(r"[a-z']{4,}")                              # a shorter word ("the", "and") stands in every script
# Two projects whose words overlap this much are versions of one video. Measured on the samples on 2026-12-23: versions of one
# video shared 0.64 to 1.00 of the shorter script's words, different videos with a picture in common 0.50 at most.
SAME_VIDEO_WORD_SHARE = 0.60


def list_words(project: dict) -> set[str]:
    """Give me the different words the video speaks."""

    line_list = [str(animation.get("words") or "") for scene in project.get("scenes") or [] for animation in scene.get("animations") or []]

    return set(WORD.findall(" ".join(line_list).lower()))


def is_same_video(word_set: set[str],
                  other_word_set: set[str]) -> bool:
    """Tell me whether the two scripts are versions of one video: another voice, other subtitles, a few other words."""

    shorter_count = min(len(word_set), len(other_word_set))

    return shorter_count > 0 and len(word_set & other_word_set) / shorter_count >= SAME_VIDEO_WORD_SHARE


def _identify_photo(address: str) -> str:
    """Give me what is the same for every copy of the photo at this page: its Flickr number, or the page when it names none."""

    page = urllib.parse.unquote(address)                     # one page is written with %27 in one credit and with ' in another
    flickr_number = FLICKR_NUMBER.search(page)

    return flickr_number.group() if flickr_number else page


def _find_shown_sources(project: dict) -> dict[str, str]:
    """Give me what identifies each photo the scenes show, with the file's name; a photo with no page in its credit is left out,
    and so is a film: often one free film of a person is all there is."""

    scene_text = json.dumps(project.get("scenes") or [], ensure_ascii=False)
    source_dict = {}
    for picture in project.get("pictures") or []:
        file_name = str(picture.get("file") or "")
        address_list = SOURCE_ADDRESS.finditer(str(picture.get("credit") or ""))
        address = next((found for found in address_list if not LICENCE_PAGE.match(found.group())), None)
        if address and COLLECTION_PAGE.match(address.group()):
            continue
        if address and file_name in scene_text and Path(file_name).suffix.lower() in photo_repeat_service.PHOTO_SUFFIXES:
            source_dict[_identify_photo(address=address.group())] = file_name

    return source_dict


def list_refusals(project: dict,
                  sample_folder: Path) -> list[str]:
    """Give me one sentence for each finished video in `sample_folder` that shows a picture this project shows too."""

    source_dict = _find_shown_sources(project)
    word_set = list_words(project)
    refusal_list = []
    for sample_file in sorted(sample_folder.glob(f"*/{PROJECT_FILE}")):
        sample = json.loads(sample_file.read_text(encoding="utf-8"))
        shared_list = sorted(source_dict[photo] for photo in _find_shown_sources(sample) if photo in source_dict)
        if not shared_list or is_same_video(word_set=word_set, other_word_set=list_words(sample)):
            continue
        refusal_list.append(f"{len(shared_list)} of the pictures stand in the finished video {sample.get('name')!r} too "
                            f"({', '.join(shared_list)}): give this video pictures of its own (constitution rule 28), from other years "
                            "and other photographers, and search for more when the list is too short")

    return refusal_list
