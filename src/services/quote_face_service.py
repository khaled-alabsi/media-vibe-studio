"""Check a video's quotation and the photo of the person who says it, before the build: that the photo is large enough, for
a style whose every quote shows it large, that no card or paper covers the person's face, and that the quotation comes once."""

from __future__ import annotations

import re
import textwrap
import unicodedata
from pathlib import Path

from PIL import Image

from services import photo_face_service
from services import subtitle_image_service

UNDER_CHIN_TOOLS = ("transcript_quote", "set_take")   # the tools that place a card or a board under the chin of `face`
CHIN_TOLERANCE_SHARE = 0.1               # a box may end this share of the face's height above the found chin: the found chin of a portrait whose card stood clear lay 0.054 too low
QUOTE_TOOL = "text_card"                 # the tool that draws a quote card
QUOTE_KIND = "quote"                     # its kind for a quote
RESOURCE_PREFIX = "resource:"            # a photo of the project, which can be measured now
TALL_PHOTO_SHARE = 0.53                  # text_card.html PHOTO_SHARE: the share of a tall frame's height the photo keeps
SIDE_PHOTO_SHARE = 0.44                  # text_card.html SIDE_PHOTO_SHARE: the share of a wide frame's width it keeps
QUOTE_SOFT_EDGE_PX = 240                 # text_card.html PHOTO_SOFT_EDGE_PX: the photo's lowest pixels, which melt into the paper under the words
QUOTE_PHOTO_GROWTH = 1.07                # text_card.html PHOTO_GROWTH: how much the photo grows over the scene
QUOTE_DEFAULT_FOCUS = 30                 # text_card.html: where a photo with no `focus` rests, in percent of what is cut off
MAX_FILL_SCALE = 2.0                     # page_kit.js MAX_FILL_SCALE: the most a photo may be enlarged to fill its part
BOARD_TOOL = "set_take"                  # the tool whose clapperboard comes up under the chin
SHORT_SAFE_BOTTOM_PX = 420               # set_take.html SAFE.bottom: a Short's safe frame ends this far above the frame's lower edge
BOARD_BELOW_SAFE_PX = 30                 # set_take.html BORDER_BELOW_SAFE_PX
LEAST_BOARD_ROOM_PX = 330               # set_take.html MIN_BOARD_ROOM_PX
BOARD_CHIN_GAP_PX = 24                   # set_take.html CHIN_GAP_PX
HAIR_ROOM_SHARE = 0.6                    # photo_camera_kit.js HAIR_ROOM_SHARE
FACE_SIDE_ROOM_SHARE = 0.3               # photo_camera_kit.js FACE_SIDE_ROOM_SHARE
QUOTATION_TOOL = "transcript_quote"    # the tool that writes the quotation a video opens on
QUOTATION_SAFE_BOTTOM_TALL_PX = 420      # transcript_quote.html SAFE_BOTTOM.tall: the card stands this far above a tall frame's lower edge
QUOTATION_SAFE_BOTTOM_WIDE_PX = 80       # transcript_quote.html SAFE_BOTTOM.wide
QUOTATION_SAFE_LEFT_PX = 120             # transcript_quote.html SAFE_LEFT: the card keeps this far from each side
QUOTATION_CHIN_GAP_PX = 30               # transcript_quote.html CHIN_GAP_PX
QUOTATION_LEAST_WORDS_PX = 36            # transcript_quote.html WORDS_PX.least: the smallest size of the words
QUOTATION_PADDING_HEIGHT_PX = 58         # transcript_quote.html #card padding, top and bottom together
QUOTATION_PADDING_SIDE_PX = 36           # transcript_quote.html #card padding, one side
QUOTATION_LINE_HEIGHT = 1.2              # transcript_quote.html #words font: a line's height as a multiple of the words' size
QUOTATION_PUSH_IN_SHARE = 0.05           # transcript_quote.html PUSH_IN_SHARE: how much the photo grows over the scene
QUOTATION_LETTER_WIDTH_PX = 768 / 41     # measured: at the smallest size a line of 768 px held 37 letters of a quotation and not the 42 with its next word
QUOTATION_WORD_COUNT = 4                 # a line of fewer words than this may stand in a quotation by chance
LINEN_TOOL = "thread_quote"              # the tool that stitches the opening's quotation into linen under the chin
BOOK_TOOL = "book_quote"                 # the tool that prints the opening's quotation in an old book
CARD_TOOL = "card_quote"                 # the tool that prints the opening's quotation on the person's playing card
GRAMOPHONE_TOOL = "gramophone_quote"     # the tool that writes the opening's quotation on the sleeve of the singer's own record
BOARDGAME_TOOL = "boardgame_quote"       # the tool that prints the opening's quotation on a card of an old board game
MEDAL_TOOL = "medal_quote"               # the tool that prints the opening's quotation on a card in the show case of the person's medals
HANDS_TOOL = "hands_quote"               # the tool that prints the opening's quotation under the photo on the wall of the speaking hands
WORKSHOP_TOOL = "workshop_quote"         # the tool that prints the opening's quotation under the photo on the print over a motorcycle
VERSE_TOOL = "verse_quote"               # the tool that writes the opening's quotation in pencil on the desk under the photo
WARDROBE_TOOL = "wardrobe_quote"         # the tool that weaves the opening's quotation into a label under the photo on a clothes hanger
MUSICBOX_TOOL = "musicbox_quote"         # the tool that punches the opening's quotation into the paper of a music box with the photo in its lid
OPENING_QUOTATION_TOOLS = (QUOTATION_TOOL, LINEN_TOOL, BOOK_TOOL, CARD_TOOL, GRAMOPHONE_TOOL, BOARDGAME_TOOL, MEDAL_TOOL, HANDS_TOOL, WORKSHOP_TOOL, VERSE_TOOL,
                           WARDROBE_TOOL, MUSICBOX_TOOL)  # the tools a video opens on a quotation with
LINEN_SIDE_PX = 140                      # thread_quote.html SIDE_PX
LINEN_WORDS_BOTTOM_PX = 1476             # thread_quote.html WORDS_BOTTOM_PX
LINEN_LOWEST_CHIN_PX = 830               # thread_quote.html LOWEST_CHIN_Y: the photo is moved up until the chin stands here, as far as it reaches
LINEN_CHIN_GAP_PX = 120                  # thread_quote.html LINE_UNDER_CHIN_PX
LINEN_LEAST_WORDS_PX = 50                # thread_quote.html WORDS_PX.least
LINEN_LINE_STEP = 1.25                  # thread_quote.html LINE_STEP
LINEN_ARABIC_LINE_STEP = 1.65            # thread_quote.html ARABIC_LINE_STEP
LINEN_CAPITAL_SHARE = 0.76              # thread_quote.html CAPITAL_SHARE
LINEN_LETTER_WIDTH_PX = 27               # measured: a line of 22 letters of the 68 px words took 806 px, so a letter of the smallest words takes 27
MEMORIAL_TOOL = "memorial_fade"         # the tool whose paper comes up over the photo's lower part, under the name
MEMORIAL_FACE_MIDDLE_SHARE = 0.26        # memorial_fade.html FACE_MIDDLE_Y_SHARE: where the face's middle rests in the frame
MEMORIAL_CHIN_SHARE = 0.44               # memorial_fade.html CHIN_MOST_SHARE: the photo is drawn smaller until the chin can end here
MEMORIAL_HAIR_SHARE = 0.35               # memorial_fade.html HAIR_SHARE: the hair stands this share of the face's height above it
MEMORIAL_PAPER_FULL_SHARE = 0.585        # memorial_fade.html PAPER_FULL_SHARE: the photo's lower edge stays under this line
MEMORIAL_LOWEST_CHIN_SHARE = 0.5        # a chin below this share of the frame's height lies in the paper, which shows from 0.46 and hides all from 0.585


def _find_needed_size(frame_width: int,
                      frame_height: int) -> tuple[int, int]:
    """Give me the least width and height a quote photo needs to fill its part of a frame of this size."""

    is_tall = frame_height > frame_width
    part_width = frame_width if is_tall else round(frame_width * SIDE_PHOTO_SHARE)
    part_height = round(frame_height * TALL_PHOTO_SHARE) if is_tall else frame_height

    return round(part_width / MAX_FILL_SCALE), round(part_height / MAX_FILL_SCALE)


def list_refusals(scene_list: list[dict],
                  media_dir: Path,
                  frame_width: int,
                  frame_height: int) -> list[str]:
    """Give me every quote card of `scene_list` that has no photo of its speaker, or a photo of the project in
    `media_dir` too small to fill its part of the frame, one sentence each."""

    needed_width, needed_height = _find_needed_size(frame_width=frame_width, frame_height=frame_height)
    refusal_list = []
    for scene in scene_list:
        data = scene.get("data") or {}
        if scene.get("template") != QUOTE_TOOL or data.get("kind") != QUOTE_KIND:
            continue
        face = data.get("face") or {}
        source = str(face.get("src") or "")
        if not source:
            refusal_list.append(f"the quote card {scene.get('id')!r} has no photo of the person who says the words, while "
                                "this style shows every quote with that person's photo large: add the card's `face` with "
                                f"a photo of them at least {needed_width} x {needed_height} pixels")
            continue
        if not source.startswith(RESOURCE_PREFIX):
            continue                                          # a photo still to be found: the photo search measures it
        name = source.removeprefix(RESOURCE_PREFIX)
        path = media_dir / name
        if not path.is_file():
            continue                                          # the check that names missing files refuses it
        with Image.open(path) as image:
            width, height = image.size
        if width < needed_width or height < needed_height:
            refusal_list.append(f"the quote card {scene.get('id')!r} shows {name!r}, which is {width} x {height} pixels: "
                                f"to fill its part of the frame it needs at least {needed_width} x {needed_height}, and "
                                "smaller it stands as a small round face; choose a larger photo of the person")

    return refusal_list


def list_covered_chin_refusals(scene_list: list[dict],
                               media_dir: Path) -> list[str]:
    """Give me every scene whose card or board would lie over the person's chin, since the face box it stands under ends
    above the chin the program finds on the photo in `media_dir`, one sentence each."""

    refusal_list = []
    for scene in scene_list:
        data = scene.get("data") or {}
        source = str(data.get("src") or "")
        box = data.get("face")
        if scene.get("template") not in UNDER_CHIN_TOOLS or not box or not source.startswith(RESOURCE_PREFIX):
            continue
        name = source.removeprefix(RESOURCE_PREFIX)
        path = media_dir / name
        if not path.is_file():
            continue                                          # the check that names missing files refuses it

        # the face found on the photo that the box is drawn round: the one whose middle lies inside the box
        box_right, box_bottom = box["x"] + box["w"], box["y"] + box["h"]
        found_list = [found for found in photo_face_service.find_photo_faces(photo=path)
                      if box["x"] <= found["x"] + found["w"] / 2 <= box_right and box["y"] <= found["y"] + found["h"] / 2 <= box_bottom]
        if not found_list:
            continue
        found = found_list[0]
        chin = found["y"] + found["h"]
        if chin - box_bottom > CHIN_TOLERANCE_SHARE * found["h"]:
            refusal_list.append(f"the scene {scene.get('id')!r}: its face box ends at {box_bottom:.2f} of the height of {name!r} and "
                                f"the chin stands at about {chin:.2f}, so what comes up under the box would lie over the chin: "
                                f"look at the photo and end the box at the chin")

    return refusal_list


def list_board_room_refusals(scene_list: list[dict],
                             media_dir: Path,
                             frame_width: int,
                             frame_height: int) -> list[str]:
    """Give me every clapperboard opening whose photo leaves no room for the board under the person's chin, one sentence each."""

    lowest_chin = frame_height - SHORT_SAFE_BOTTOM_PX + BOARD_BELOW_SAFE_PX - LEAST_BOARD_ROOM_PX - BOARD_CHIN_GAP_PX
    refusal_list = []
    for scene in scene_list:
        data = scene.get("data") or {}
        source = str(data.get("src") or "")
        box = data.get("face")
        if scene.get("template") != BOARD_TOOL or not box or not source.startswith(RESOURCE_PREFIX):
            continue
        name = source.removeprefix(RESOURCE_PREFIX)
        path = media_dir / name
        if not path.is_file():
            continue                                          # the check that names missing files refuses it
        with Image.open(path) as image:
            width, height = image.size

        # the page fills the frame, and draws the photo closer to lift a low chin, as far as the head with its hair has room
        fill_scale = max(frame_width / width, frame_height / height)
        needed_scale = (frame_height - lowest_chin) / (max(1 - box["y"] - box["h"], 0.001) * height)
        head_scale = min(frame_width / ((1 + 2 * FACE_SIDE_ROOM_SHARE) * box["w"] * width),
                         lowest_chin / ((1 + HAIR_ROOM_SHARE) * box["h"] * height))
        shown_height = height * max(fill_scale, min(needed_scale, MAX_FILL_SCALE, head_scale))
        chin_in_photo = (box["y"] + box["h"]) * shown_height
        photo_top = min((frame_height - shown_height) / 2, max(frame_height - shown_height, lowest_chin - chin_in_photo))
        if photo_top + chin_in_photo > lowest_chin + 0.5:     # half a pixel for the rounding, as on the page
            refusal_list.append(f"the scene {scene.get('id')!r}: the face on {name!r} leaves no room for the clapperboard under its "
                                f"chin, which would stand {round(photo_top + chin_in_photo - lowest_chin)} pixels too low: choose a "
                                "photo with a smaller face or with the head higher up")

    return refusal_list


def list_quotation_room_refusals(scene_list: list[dict],
                                 media_dir: Path,
                                 frame_width: int,
                                 frame_height: int) -> list[str]:
    """Give me every scene whose quotation is too long for the room under the person's chin on its photo, one sentence each."""

    is_tall = frame_height > frame_width
    card_bottom = frame_height - (QUOTATION_SAFE_BOTTOM_TALL_PX if is_tall else QUOTATION_SAFE_BOTTOM_WIDE_PX)
    line_width = frame_width - 2 * QUOTATION_SAFE_LEFT_PX - 2 * QUOTATION_PADDING_SIDE_PX
    letters_per_line = round(line_width / QUOTATION_LETTER_WIDTH_PX)
    refusal_list = []
    for scene in scene_list:
        data = scene.get("data") or {}
        source = str(data.get("src") or "")
        box = data.get("face")
        if scene.get("template") != QUOTATION_TOOL or not box or not source.startswith(RESOURCE_PREFIX):
            continue
        name = source.removeprefix(RESOURCE_PREFIX)
        path = media_dir / name
        if not path.is_file():
            continue                                          # the check that names missing files refuses it
        with Image.open(path) as image:
            width, height = image.size
        fill_scale = max(frame_width / width, frame_height / height)
        if fill_scale * (1 + QUOTATION_PUSH_IN_SHARE) > MAX_FILL_SCALE:
            continue                                          # a small photo stands as a print, whose place only the page knows

        # the photo fills the frame with its middle in the frame's middle, and the words stand at their smallest size
        shown_height = height * fill_scale
        chin = (frame_height - shown_height) / 2 + (box["y"] + box["h"]) * shown_height
        room = card_bottom - chin - QUOTATION_CHIN_GAP_PX
        line_count = len(textwrap.wrap(text=_drop_letter_marks(str(data.get("words") or "")), width=letters_per_line))
        needed_room = QUOTATION_PADDING_HEIGHT_PX + line_count * QUOTATION_LEAST_WORDS_PX * QUOTATION_LINE_HEIGHT
        if needed_room > room:
            refusal_list.append(f"the scene {scene.get('id')!r}: the quotation needs {round(needed_room)} pixels of height under the chin "
                                f"on {name!r} and has {max(round(room), 0)}: choose a photo with the head higher up or a wider cut of "
                                "this one, or cut the quotation to its strongest sentence")

    return refusal_list


def _drop_letter_marks(words: str) -> str:
    """Give me the words without the vowel marks over and under their letters, which take no width in a line."""

    return "".join(letter for letter in words if not unicodedata.combining(letter))


def count_linen_lines(words: str, frame_width: int) -> int:
    """Give me how many lines the words take when they are stitched at their smallest size."""

    return len(textwrap.wrap(text=_drop_letter_marks(words), width=(frame_width - 2 * LINEN_SIDE_PX) // LINEN_LETTER_WIDTH_PX))


def list_linen_room_refusals(scene_list: list[dict],
                             media_dir: Path,
                             frame_width: int,
                             frame_height: int) -> list[str]:
    """Give me every `thread_quote` scene whose words are too long for the linen under the chin the program finds on its photo, one
    sentence each. A photo on which it finds no face is left to the page."""

    refusal_list = []
    for scene in scene_list:
        data = scene.get("data") or {}
        source = str(data.get("src") or "")
        name = source.removeprefix(RESOURCE_PREFIX)
        if scene.get("template") != LINEN_TOOL or not source.startswith(RESOURCE_PREFIX) or not (media_dir / name).is_file():
            continue                                          # the check that names missing files refuses a missing one
        found_list = photo_face_service.find_photo_faces(photo=media_dir / name)
        if not found_list:
            continue
        with Image.open(media_dir / name) as image:
            width, height = image.size

        # the page draws the photo closer and moves it up until the chin stands high enough, as far as the head has room
        face = found_list[0]
        chin_share = face["y"] + face["h"]
        fill_scale = max(frame_width / width, frame_height / height)
        needed_scale = (frame_height - LINEN_LOWEST_CHIN_PX) / (max(1 - chin_share, 0.001) * height)
        head_scale = min(frame_width / ((1 + 2 * FACE_SIDE_ROOM_SHARE) * face["w"] * width),
                         LINEN_LOWEST_CHIN_PX / ((1 + HAIR_ROOM_SHARE) * face["h"] * height))
        shown_height = height * max(fill_scale, min(needed_scale, MAX_FILL_SCALE, head_scale))
        photo_top = min((frame_height - shown_height) / 2, max(frame_height - shown_height, LINEN_LOWEST_CHIN_PX - chin_share * shown_height))
        room = LINEN_WORDS_BOTTOM_PX - LINEN_CHIN_GAP_PX - photo_top - chin_share * shown_height
        words = str(data.get("words") or "")
        line_count = count_linen_lines(words=words, frame_width=frame_width)
        line_step = LINEN_ARABIC_LINE_STEP if subtitle_image_service.ARABIC_LETTER_PATTERN.search(words) else LINEN_LINE_STEP
        needed_room = ((line_count - 1) * line_step +LINEN_CAPITAL_SHARE) * LINEN_LEAST_WORDS_PX
        if needed_room > room:
            refusal_list.append(f"the scene {scene.get('id')!r}: the stitched quotation needs {round(needed_room)} pixels of linen under the "
                                f"chin on {name!r} and has {max(round(room), 0)}: choose a photo with the head higher up or a wider cut of "
                                "this one, or cut the quotation to its strongest sentence")

    return refusal_list


def _read_plain_words(text: str) -> str:
    """Give me the words of `text` in small letters with one space between them and no marks, so two spellings compare."""

    return " ".join(re.findall(r"[^\W_]+", text.lower()))


def list_repeated_quotation_refusals(scene_list: list[dict]) -> list[str]:
    """Give me every scene that speaks the quotation of an earlier opening scene (`OPENING_QUOTATION_TOOLS`) again, or writes it again on a
    card that is not the silent `still` card of the ending, one sentence each."""

    refusal_list = []
    quotation_list: list[str] = []
    for scene in scene_list:
        card_words = _read_plain_words(str((scene.get("data") or {}).get("words") or ""))
        is_still = (scene.get("data") or {}).get("still") is True
        spoken_list = [_read_plain_words(str(animation.get("words") or "")) for animation in scene.get("animations", [])]
        said_list = spoken_list if is_still else [card_words] + spoken_list
        is_repeated = any(len(said.split()) >= QUOTATION_WORD_COUNT and said in quotation
                          for said in said_list for quotation in quotation_list)
        if is_repeated:
            refusal_list.append(f"the scene {scene.get('id')!r} shows or says the quotation of the opening again: a quotation is "
                                "said once, and comes back once at the end as a silent `still` card; say in one or two sentences "
                                "that this is why the person said it")
        if is_still and card_words not in quotation_list:
            refusal_list.append(f"the scene {scene.get('id')!r} is a silent `still` card whose words are not the opening's: "
                                "it brings the opening's words back, word for word")
        if scene.get("template") in OPENING_QUOTATION_TOOLS and card_words:
            quotation_list.append(card_words)

    return refusal_list


def _find_papered_quote_refusal(scene: dict,
                                media_dir: Path,
                                frame_width: int,
                                frame_height: int) -> str:
    """Give me the sentence that refuses a tall frame's quote card whose paper would hide the speaker's chin, or no words when
    the chin stands clear, when the program finds no face on the photo, or when the scene is no such card."""

    data = scene.get("data") or {}
    face = data.get("face") or {}
    source = str(face.get("src") or "")
    is_quote_card = scene.get("template") == QUOTE_TOOL and data.get("kind") == QUOTE_KIND
    name = source.removeprefix(RESOURCE_PREFIX)
    if not is_quote_card or frame_width >= frame_height or not source.startswith(RESOURCE_PREFIX) or not (media_dir / name).is_file():
        return ""
    found_list = photo_face_service.find_photo_faces(photo=media_dir / name)
    if not found_list:
        return ""
    with Image.open(media_dir / name) as image:
        width, height = image.size

    # the photo fills the part it keeps, rests at its focus, and grows from there until the scene ends
    part_height = frame_height * TALL_PHOTO_SHARE
    shown_height = height * max(frame_width / width, part_height / height)
    focus_share = face.get("focus", QUOTE_DEFAULT_FOCUS) / 100
    chin = (found_list[0]["y"] + found_list[0]["h"]) * shown_height - (shown_height - part_height) * focus_share
    grown_chin = part_height * focus_share + (chin - part_height * focus_share) * QUOTE_PHOTO_GROWTH
    lowest_chin = part_height - QUOTE_SOFT_EDGE_PX / 2        # from here down more than half of the photo is paper
    if grown_chin <= lowest_chin:
        return ""

    return (f"the quote card {scene.get('id')!r}: the chin on {name!r} comes to rest {round(grown_chin - lowest_chin)} pixels too low, "
            "where the paper under the words hides it: take a wider cut of the photo or one with the head higher up, or a larger "
            "`focus` when there is room above the hair")


def list_papered_face_refusals(scene_list: list[dict],
                               media_dir: Path,
                               frame_width: int,
                               frame_height: int) -> list[str]:
    """Give me every memorial scene and every quote card whose paper would hide the lower part of the person's face, one
    sentence each."""

    refusal_list = []
    for scene in scene_list:
        quote_refusal = _find_papered_quote_refusal(scene=scene,
                                                    media_dir=media_dir,
                                                    frame_width=frame_width,
                                                    frame_height=frame_height)
        refusal_list += [quote_refusal] if quote_refusal else []
        data = scene.get("data") or {}
        source = str(data.get("src") or "")
        box = data.get("face")
        if scene.get("template") != MEMORIAL_TOOL or not box or not source.startswith(RESOURCE_PREFIX):
            continue
        name = source.removeprefix(RESOURCE_PREFIX)
        path = media_dir / name
        if not path.is_file():
            continue                                          # the check that names missing files refuses it
        with Image.open(path) as image:
            width, height = image.size

        # the photo is drawn smaller until the head with its hair fits above the paper, and its lower edge stays under the paper
        hair_top = max(0, box["y"] - MEMORIAL_HAIR_SHARE * box["h"])
        chin = min(1, box["y"] + box["h"])
        fill_scale = max(frame_width / width, frame_height / height)
        head_scale = MEMORIAL_CHIN_SHARE * frame_height / ((chin - hair_top) * height)
        shown_height = height * min(fill_scale, MAX_FILL_SCALE, head_scale)
        wished_top = max(MEMORIAL_FACE_MIDDLE_SHARE * frame_height - (box["y"] + box["h"] / 2) * shown_height, -hair_top * shown_height)
        wished_top = min(wished_top, MEMORIAL_CHIN_SHARE * frame_height - chin * shown_height)
        highest_top = min(0, MEMORIAL_PAPER_FULL_SHARE * frame_height - shown_height)
        photo_top = min(0, max(highest_top, wished_top))
        chin_share = (photo_top + chin * shown_height) / frame_height
        if chin_share > MEMORIAL_LOWEST_CHIN_SHARE:
            refusal_list.append(f"the memorial scene {scene.get('id')!r}: the chin on {name!r} comes to rest at {chin_share:.2f} of the "
                                f"frame's height, where the paper under the name hides it (it must end above {MEMORIAL_LOWEST_CHIN_SHARE}): "
                                "choose a photo with more room under the chin, or a wider cut of this one")

    return refusal_list
