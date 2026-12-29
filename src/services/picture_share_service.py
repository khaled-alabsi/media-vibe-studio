"""Finds the pictures a video would share with another finished video, so that two videos of one person never look like one.
The finished videos are the Studio's samples: every finished video is kept as one (constitution rule 39)."""

from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path

from models.picture_share_result import PictureShareResult
from services import photo_repeat_service

PROJECT_FILE = "project.json"
SECOND_USE_KEY = "planned_second_use"   # in a project's picture: why a photo of one earlier video is shown once more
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


def _find_allowed_second_uses(project: dict,
                              earlier_video_list: list[PictureShareResult]) -> set[str]:
    """Give me the file of each photo the project plans to show a second time, with its reason, and that only one earlier video
    shows; the versions of one video (another channel, another language of its subtitles) count as one."""

    planned_file_set = {str(picture.get("file")) for picture in project.get("pictures") or []
                        if str(picture.get(SECOND_USE_KEY) or "").strip()}
    allowed_file_set = set()
    for file_name in planned_file_set:
        word_set_list = [video.word_set for video in earlier_video_list if file_name in video.shared_file_list]
        if not word_set_list:
            continue                                         # no earlier video shows it, so there is nothing to allow
        is_one_video = all(is_same_video(word_set=word_set_list[0], other_word_set=word_set) for word_set in word_set_list[1:])
        if is_one_video:
            allowed_file_set.add(file_name)

    return allowed_file_set


def list_refusals(project: dict,
                  sample_folder: Path) -> list[str]:
    """Give me one sentence for each finished video in `sample_folder` that shows a picture this project shows too, except a
    picture the project plans to show a second and last time."""

    # 1. find the other finished videos that show a photo of this project
    source_dict = _find_shown_sources(project)
    word_set = list_words(project)
    earlier_video_list = []
    for sample_file in sorted(sample_folder.glob(f"*/{PROJECT_FILE}")):
        sample = json.loads(sample_file.read_text(encoding="utf-8"))
        shared_file_list = sorted(source_dict[photo] for photo in _find_shown_sources(sample) if photo in source_dict)
        sample_word_set = list_words(sample)
        if shared_file_list and not is_same_video(word_set=word_set, other_word_set=sample_word_set):
            earlier_video_list.append(PictureShareResult(name=str(sample.get("name")),
                                                         word_set=sample_word_set,
                                                         shared_file_list=shared_file_list))

    # 2. refuse each shared photo that is no planned second use
    allowed_file_set = _find_allowed_second_uses(project=project, earlier_video_list=earlier_video_list)
    refusal_list = []
    for video in earlier_video_list:
        refused_file_list = [file_name for file_name in video.shared_file_list if file_name not in allowed_file_set]
        if refused_file_list:
            refusal_list.append(f"{len(refused_file_list)} of the pictures stand in the finished video {video.name!r} too "
                                f"({', '.join(refused_file_list)}): give this video pictures of its own (constitution rule 28), from "
                                "other years and other photographers, and search for more when the list is too short. When the search "
                                f"finds no other, a photo only one earlier video shows may come once more: write why into its "
                                f"`{SECOND_USE_KEY}` in the project's `pictures`")

    return refusal_list
