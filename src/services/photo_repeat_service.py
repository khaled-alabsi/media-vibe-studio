"""Finds one photo used too often in a video: the same file, cuts of one source photo, and colour photos of one shoot
(the same clothes and background), which a viewer sees as one picture."""

import itertools
from pathlib import Path

import numpy as np
from PIL import Image

MAX_USES_OF_ONE_PHOTO = 2          # the owner: "one photo can be maximal used two times" (constitution rule 28)
# Two colour photos whose colour counts overlap this much are one shoot. Measured on the photos of the Studio projects in
# output/: at 0.80 every match was one shoot or one photo; a talk's photos scored 0.65 to 0.91.
LIKE_SHOOT_SHARE = 0.80
MIN_COLOUR_SATURATION = 25         # mean saturation (of 255) below which a photo is grey: grey photos of different things scored 0.94
# Brightness (of 255) from which a pixel's colour is measured: four enlarged black-and-white portraits had a mean saturation of
# 64 to 83 with their black areas counted, and 1.2 to 2.7 without them.
MIN_COLOUR_BRIGHTNESS = 32
# A black-and-white photo toned brown or yellow has one hue: its pixels' hues point the same way (1 is all in one direction). Measured on
# 1,239 photos of the Studio projects: toned prints 0.9956 and more, the first colour portrait 0.990. Three different old prints toned alike
# were refused as one shoot.
ONE_HUE_SHARE = 0.995
MEASURE_SIDE_PX = 128              # a photo's side for the colour count
COLOUR_BINS = (12, 4, 4)           # hue, saturation and brightness steps of the colour count
PHOTO_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")


def _measure_colours(path: Path) -> np.ndarray | None:
    """Give me the share of the photo's pixels in each colour step, None for a grey photo, one toned in a single hue, or a file that is
    not there."""

    if not path.is_file():
        return None
    with Image.open(path) as image:
        pixel_array = np.asarray(image.convert("RGB").resize((MEASURE_SIDE_PX, MEASURE_SIDE_PX)).convert("HSV"))
    # a black pixel a hair off grey reads as strong colour, though a viewer sees black
    is_visible_array = pixel_array[:, :, 2] >= MIN_COLOUR_BRIGHTNESS
    visible_saturation_array = pixel_array[:, :, 1][is_visible_array].astype(float)
    if visible_saturation_array.size == 0 or visible_saturation_array.mean() < MIN_COLOUR_SATURATION:
        return None
    hue_angle_array = pixel_array[:, :, 0][is_visible_array] / 256 * 2 * np.pi
    one_hue_share = abs((visible_saturation_array * np.exp(1j * hue_angle_array)).sum()) / visible_saturation_array.sum()
    if one_hue_share >= ONE_HUE_SHARE:
        return None
    count_array, _ = np.histogramdd(sample=pixel_array.reshape(-1, 3), bins=COLOUR_BINS, range=((0, 256),) * 3)

    return count_array / count_array.sum()


def _is_too_large_to_read(path: Path) -> bool:
    """Tell me whether the photo has more pixels than the picture library reads, so no check can look at it."""

    if not path.is_file():
        return False
    try:
        with Image.open(path):
            return False
    except Image.DecompressionBombError:    # the library refuses such a photo; the refusal names it instead
        return True


def _find_alike_pairs(file_list: list[str],
                      source_dict: dict[str, str],
                      drawn_set: set[str],
                      space_set: set[str],
                      media_dir: Path) -> set[frozenset[str]]:
    """Give me the pairs of different files that are one photo."""

    colour_dict = {file: None if file in drawn_set else _measure_colours(media_dir / file) for file in file_list}
    pair_set = set()
    for first, second in itertools.combinations(file_list, 2):
        has_one_source = bool(source_dict.get(first)) and source_dict.get(first) == source_dict.get(second)
        # pictures from space of one place share the land's colours at every width, and a fall shows each once
        is_space_pair = first in space_set and second in space_set
        has_colours = colour_dict[first] is not None and colour_dict[second] is not None and not is_space_pair
        is_one_shoot = has_colours and np.minimum(colour_dict[first], colour_dict[second]).sum() >= LIKE_SHOOT_SHARE
        if has_one_source or is_one_shoot:
            pair_set.add(frozenset((first, second)))

    return pair_set


def list_refusals(used_file_list: list[str],
                  picture_list: list[dict],
                  space_set: set[str],
                  media_dir: Path) -> list[str]:
    """Give me one sentence for each photo the video shows more often than it may. `used_file_list` names a file once per
    place it is shown, `picture_list` is the project's `pictures`, `space_set` the pictures from space a fall goes
    through (never one shoot by their colours), `media_dir` holds the files."""

    photo_list = [file for file in used_file_list if Path(file).suffix.lower() in PHOTO_SUFFIXES]
    source_dict = {}
    for picture in picture_list:
        page = str(picture.get("credit") or "").rsplit(" | ", 1)[-1]
        if page.startswith("http"):
            source_dict[picture.get("file")] = page
    drawn_set = {picture.get("file") for picture in picture_list if picture.get("drawn")}
    too_large_list = [file for file in dict.fromkeys(photo_list) if _is_too_large_to_read(path=media_dir / file)]
    refusal_list = [f"the photo {file} is too large for the build to read (more than "
                    f"{2 * Image.MAX_IMAGE_PIXELS // 1_000_000} million pixels): cut it to the part the video shows"
                    for file in too_large_list]
    file_list = [file for file in dict.fromkeys(photo_list) if file not in too_large_list]
    pair_set = _find_alike_pairs(file_list=file_list,
                                 source_dict=source_dict,
                                 drawn_set=drawn_set,
                                 space_set=space_set,
                                 media_dir=media_dir)

    # one group per file (every place showing that photo), the largest first, so one shoot is named once
    group_list = [[used for used in photo_list if used == file or frozenset((used, file)) in pair_set] for file in file_list]
    named_set: set[str] = set()
    for group in sorted(group_list, key=len, reverse=True):
        if len(group) <= MAX_USES_OF_ONE_PHOTO or named_set.intersection(group):
            continue
        named_set.update(group)
        names = ", ".join(dict.fromkeys(group))
        refusal_list.append(f"the same photo comes {len(group)} times ({names}): one photo is used twice at the most, and "
                            "pictures of one shoot with the same clothes and background are one photo; search the internet "
                            "for other photos (constitution rule 28)")

    return refusal_list
