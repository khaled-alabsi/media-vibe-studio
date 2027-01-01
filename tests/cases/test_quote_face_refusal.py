"""A style that shows every quote with the large photo of the person who says it (`quote_shows_speaker_face`) has a quote
card refused before the build when it has no photo, or a photo too small to fill its part of the frame, since the card
then stands as bare words or with a small round face. The photos are flat pictures written by the test."""

import json
import re
import shutil
import tempfile
from pathlib import Path

from PIL import Image

import config
from support import harness

from services import photo_face_service, quote_face_service, studio_project_service

PORTRAIT_SAMPLE_DIR = config.PLAYBOOK_ROOT / "studio" / "samples" / "who-is-sam-neill"   # a sample with real portraits
PORTRAIT_NAME = "2022-knighthood-portrait.jpg"            # one face, about half the tall frame high
TALL = [1080, 1920]                                       # the Short's frame
WIDE = [1920, 1080]                                       # the long video's frame


def _write_photo(path: Path,
                 size: tuple[int, int]) -> None:
    """Write a grey picture of `size` into `path`."""

    Image.new(mode="RGB", size=size, color=(120, 120, 120)).save(path)


def _build_quote_scene(face: dict | None) -> dict:
    """Give me a quote card scene, with the speaker's `face` when one is given."""

    data = {"kind": "quote", "text": "I want to show my kids how you do this.", "author": "The actor, 2025"}
    if face is not None:
        data["face"] = face

    return {"id": "s04-his-words", "template": "text_card", "data": data}


def _list_refusals(scene: dict,
                   resolution: list[int] = TALL,
                   video_style: str = "who-is-actor") -> list[str]:
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        _write_photo(path=media_dir / "large.jpg", size=(800, 1200))
        _write_photo(path=media_dir / "small.jpg", size=(300, 400))
        project = {"resolution": resolution, "playbook": "who-is", "videoStyle": video_style, "scenes": [scene]}

        return studio_project_service.list_quote_face_refusals(project=project, media_dir=media_dir)


def test_a_quote_with_no_photo_of_its_speaker_is_refused_in_a_style_that_shows_it_defect():
    # The defect: an actor Short showed its quote as bare words on a black card, though the actor style shows every quote
    # with the large photo of the person who says it; nothing refused it, and the owner found it.
    # The fix: the style sets `quote_shows_speaker_face`, and the build refuses a quote card with no photo.
    refusal_list = _list_refusals(scene=_build_quote_scene(face=None))

    harness.check("the bare quote is refused, alone, naming its scene and what to add",
                  len(refusal_list) == 1 and "'s04-his-words'" in refusal_list[0] and "`face`" in refusal_list[0],
                  str(refusal_list))


def test_a_quote_photo_too_small_to_fill_its_part_of_the_frame_is_refused_defect():
    # The defect: the card shows a photo it would have to enlarge more than twice as a small round face, with no word.
    # The fix: the build measures the photo against the part of the frame the card gives it.
    tall_list = _list_refusals(scene=_build_quote_scene(face={"src": "resource:small.jpg"}))
    harness.check("a small photo is refused in the Short, with its size and the size it needs",
                  len(tall_list) == 1 and "'small.jpg'" in tall_list[0] and "300 x 400" in tall_list[0]
                  and "540 x 509" in tall_list[0], str(tall_list))
    wide_list = _list_refusals(scene=_build_quote_scene(face={"src": "resource:small.jpg"}), resolution=WIDE)
    harness.check("a small photo is refused in a wide video too", len(wide_list) == 1, str(wide_list))


def test_a_quote_with_a_large_photo_and_a_style_without_the_setting_pass():
    large_list = _list_refusals(scene=_build_quote_scene(face={"src": "resource:large.jpg"}))
    harness.check("a quote with a large photo of its speaker passes", large_list == [], str(large_list))
    search_list = _list_refusals(scene=_build_quote_scene(face={"src": "photo:the actor"}))
    harness.check("a photo still to be found is left to the photo search, which measures it", search_list == [],
                  str(search_list))
    other_list = _list_refusals(scene=_build_quote_scene(face=None), video_style="who-is-place")
    harness.check("a style that does not ask for the photo may show bare words", other_list == [], str(other_list))
    other_card = {**_build_quote_scene(face=None), "data": {"kind": "definition", "text": "ALS", "meaning": "a disease"}}
    harness.check("a card of another kind needs no photo", _list_refusals(scene=other_card) == [], "")


def _list_chin_refusals(template: str,
                        chin_moved_up: float) -> list[str]:
    """Give me the check's refusals of a scene whose face box ends this share of the photo above the chin of a real portrait."""

    digest_dict = json.loads((PORTRAIT_SAMPLE_DIR / "media.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        portrait = media_dir / PORTRAIT_NAME
        shutil.copyfile(PORTRAIT_SAMPLE_DIR.parent / "_media" / digest_dict[PORTRAIT_NAME], portrait)
        _write_photo(path=media_dir / "no-face.jpg", size=(800, 1200))
        found = photo_face_service.find_photo_faces(photo=portrait)[0]
        box = {**found, "h": found["h"] - chin_moved_up}
        scene_list = [{"id": f"s0{number}-words", "template": template, "data": {"src": f"resource:{name}", "face": box}}
                      for number, name in enumerate((PORTRAIT_NAME, "no-face.jpg"), start=1)]

        return studio_project_service.list_covered_chin_refusals(project={"scenes": scene_list}, media_dir=media_dir)


def test_a_face_box_that_ends_above_the_chin_is_refused_before_the_voice_defect():
    # The defect: a quotation Short's closing card lay over the person's chin, since the card stands under the face box its
    # maker typed and that box ended above the chin. The fix: the build finds the face on the photo itself and refuses a
    # box that ends above its chin, for each tool that places a card or a board under the chin.
    for template in quote_face_service.UNDER_CHIN_TOOLS:
        short_list = _list_chin_refusals(template=template, chin_moved_up=0.08)
        harness.check(f"{template}: a box that ends above the chin is refused, naming the scene and where the chin is",
                      len(short_list) == 1 and "'s01-words'" in short_list[0] and "chin" in short_list[0], str(short_list))
        right_list = _list_chin_refusals(template=template, chin_moved_up=0.0)
        harness.check(f"{template}: a box that ends at the chin passes, and so does a photo with no face found",
                      right_list == [], str(right_list))
    other_list = _list_chin_refusals(template="spotlight_photo", chin_moved_up=0.08)
    harness.check("a tool that lays nothing under the chin is not looked at", other_list == [], str(other_list))


def _list_board_refusals(face: dict,
                         template: str = "set_take") -> list[str]:
    """Give me the check's refusals of a clapperboard opening on a photo of 2304 x 3456 pixels with this face box."""

    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        _write_photo(path=media_dir / "portrait.jpg", size=(2304, 3456))
        project = {"resolution": TALL,
                   "scenes": [{"id": "s01-face", "template": template, "data": {"src": "resource:portrait.jpg", "face": face}}]}

        return studio_project_service.list_board_room_refusals(project=project, media_dir=media_dir)


def test_an_opening_face_too_large_for_the_clapperboard_is_refused_before_the_voice_defect():
    # The defect: an opening on a close portrait was refused by its page at the drawing ("no room under the face for the
    # clapperboard"), after the voice was made. The fix: the build works out where the page puts the chin and refuses it first.
    large_list = _list_board_refusals(face={"x": 0.2, "y": 0.15, "w": 0.64, "h": 0.5})
    harness.check("a face whose chin stands too low is refused, naming its scene and photo",
                  len(large_list) == 1 and "'s01-face'" in large_list[0] and "'portrait.jpg'" in large_list[0], str(large_list))
    high_list = _list_board_refusals(face={"x": 0.34, "y": 0.15, "w": 0.4, "h": 0.39})
    harness.check("a face whose chin stands above the board passes", high_list == [], str(high_list))
    lifted_list = _list_board_refusals(face={"x": 0.35, "y": 0.42, "w": 0.24, "h": 0.22})
    harness.check("a small face that stands low passes, since the page draws the photo closer and lifts it", lifted_list == [],
                  str(lifted_list))
    other_list = _list_board_refusals(face={"x": 0.2, "y": 0.15, "w": 0.64, "h": 0.5}, template="spotlight_photo")
    harness.check("a tool with no board is not looked at", other_list == [], str(other_list))


def _list_quotation_room_refusals(chin: float,
                                  words: str,
                                  template: str = "transcript_quote",
                                  photo_size: tuple[int, int] = (1350, 2400)) -> list[str]:
    """Give me the check's refusals of an opening that writes `words` under a chin at this share of the photo's height."""

    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        _write_photo(path=media_dir / "portrait.jpg", size=photo_size)
        data = {"src": "resource:portrait.jpg", "face": {"x": 0.2, "y": 0.1, "w": 0.6, "h": chin - 0.1}, "words": words}
        project = {"resolution": TALL, "scenes": [{"id": "s01-words", "template": template, "data": data}]}

        return studio_project_service.list_quotation_room_refusals(project=project, media_dir=media_dir)


def test_a_quotation_too_long_for_the_room_under_the_chin_is_refused_before_the_voice_defect():
    # The defect: a quotation Short's opening portrait held the chin at 0.69 of its height, and the page refused the words as
    # too long for the room under it only at the drawing, after the whole voice was made.
    # The fix: the build works out where the page puts the chin and how many lines the words need, and refuses it first.
    long_words = "Lots of competition in your business, just like in mine. ... Just remember, there's always room for one more good one."
    low_list = _list_quotation_room_refusals(chin=0.693, words=long_words)
    harness.check("a long quotation under a low chin is refused, naming its scene, its photo and the way out",
                  len(low_list) == 1 and "'s01-words'" in low_list[0] and "'portrait.jpg'" in low_list[0] and "higher up" in low_list[0],
                  str(low_list))
    short_list = _list_quotation_room_refusals(chin=0.693, words="Lots of competition in your business,")
    harness.check("the 37 letters the page has room for there pass", short_list == [], str(short_list))
    high_list = _list_quotation_room_refusals(chin=0.392, words=long_words)
    harness.check("the same quotation under a high chin passes", high_list == [], str(high_list))
    print_list = _list_quotation_room_refusals(chin=0.693, words=long_words, photo_size=(400, 700))
    harness.check("a small photo, which the page shows as a print, is left to the page", print_list == [], str(print_list))
    other_list = _list_quotation_room_refusals(chin=0.693, words=long_words, template="spotlight_photo")
    harness.check("a tool that writes no quotation is not looked at", other_list == [], str(other_list))


def test_the_quotation_room_check_measures_with_the_cards_own_numbers():
    # The check works out the card's room as the page does, so both must hold the same numbers.
    page_text = (config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "transcript_quote.html").read_text(encoding="utf-8")
    bottom_tall, bottom_wide = re.search(r"const SAFE_BOTTOM = \{tall: (\d+), wide: (\d+)\};", page_text).groups()
    padding_top, padding_side, padding_bottom = re.search(r"padding: (\d+)px (\d+)px (\d+)px \d+px;", page_text).groups()
    line_height = re.search(r"#words \{[^}]*font: italic 600 \d+px/([\d.]+)", page_text).group(1)
    page_dict = {"QUOTATION_SAFE_BOTTOM_TALL_PX": int(bottom_tall),
                 "QUOTATION_SAFE_BOTTOM_WIDE_PX": int(bottom_wide),
                 "QUOTATION_SAFE_LEFT_PX": int(re.search(r"const SAFE_LEFT = (\d+);", page_text).group(1)),
                 "QUOTATION_CHIN_GAP_PX": int(re.search(r"const CHIN_GAP_PX = (\d+);", page_text).group(1)),
                 "QUOTATION_LEAST_WORDS_PX": int(re.search(r"const WORDS_PX = \{most: \d+, least: (\d+)\};", page_text).group(1)),
                 "QUOTATION_PADDING_HEIGHT_PX": int(padding_top) + int(padding_bottom),
                 "QUOTATION_PADDING_SIDE_PX": int(padding_side),
                 "QUOTATION_LINE_HEIGHT": float(line_height),
                 "QUOTATION_PUSH_IN_SHARE": float(re.search(r"const PUSH_IN_SHARE = ([\d.]+);", page_text).group(1))}
    for name, page_value in page_dict.items():
        check_value = getattr(quote_face_service, name)
        harness.check(f"{name} is the page's", check_value == page_value, f"{check_value} against {page_value}")


def _list_memorial_refusals(face_top: float,
                            face_height: float,
                            size: tuple[int, int] = (1080, 1920),
                            template: str = "memorial_fade") -> list[str]:
    """Give me the check's refusals of a memorial scene whose face starts and ends at these shares of a photo of this size."""

    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        _write_photo(path=media_dir / "portrait.jpg", size=size)
        data = {"src": "resource:portrait.jpg", "face": {"x": 0.35, "y": face_top, "w": 0.3, "h": face_height}, "name": "The actor"}
        project = {"resolution": TALL, "scenes": [{"id": "s07-death", "template": template, "data": data}]}

        return studio_project_service.list_papered_face_refusals(project=project, media_dir=media_dir)


def test_a_memorial_whose_paper_hides_the_mouth_is_refused_before_the_voice_defect():
    # The defect: a memorial scene showed a drawing whose head filled the frame, so the paper that comes up under the name
    # hid the mouth and the chin, and half a face stood over the name. The fix: the build works out where the chin comes to
    # rest and refuses a photo whose chin lies in the paper.
    low_list = _list_memorial_refusals(face_top=0.4, face_height=0.6)
    harness.check("a chin at the photo's lower edge is refused, naming its scene and photo",
                  len(low_list) == 1 and "'s07-death'" in low_list[0] and "'portrait.jpg'" in low_list[0], str(low_list))
    small_list = _list_memorial_refusals(face_top=0.1, face_height=0.3)
    harness.check("a face that ends above the paper passes", small_list == [], str(small_list))
    other_list = _list_memorial_refusals(face_top=0.4, face_height=0.6, template="spotlight_photo")
    harness.check("a tool with no paper is not looked at", other_list == [], str(other_list))


def test_a_large_face_the_memorial_draws_smaller_is_not_refused_defect():
    # The defect: a wide photo with a large face was refused although the scene draws it smaller until the chin stands clear
    # of the paper. The fix: the check works out the photo's last size and place as the scene does.
    wide_list = _list_memorial_refusals(face_top=0.28, face_height=0.531, size=(2400, 1600))
    harness.check("a wide photo with a large face passes", wide_list == [], str(wide_list))
    tall_list = _list_memorial_refusals(face_top=0.1, face_height=0.6)
    harness.check("a tall photo with a large face passes", tall_list == [], str(tall_list))


def _list_quote_paper_refusals(crop_share: float,
                               resolution: list[int] = TALL) -> list[str]:
    """Give me the check's refusals of a quote card whose photo is the upper `crop_share` of a real tall portrait, so a smaller
    share shows a larger face that stands lower in the photo."""

    digest_dict = json.loads((PORTRAIT_SAMPLE_DIR / "media.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        with Image.open(PORTRAIT_SAMPLE_DIR.parent / "_media" / digest_dict[PORTRAIT_NAME]) as portrait:
            width, height = portrait.size
            left = round(width * (1 - crop_share) / 2)
            box = (left, 0, width - left, round(height * crop_share))
            portrait.convert("RGB").crop(box).save(media_dir / "speaker.jpg")
        project = {"resolution": resolution, "scenes": [_build_quote_scene(face={"src": "resource:speaker.jpg"})]}

        return studio_project_service.list_papered_face_refusals(project=project, media_dir=media_dir)


def test_a_quote_card_whose_paper_hides_the_mouth_is_refused_before_the_voice_defect():
    # The defect: a quote card's photo was cut closer round the face, so the paper that comes up under the words hid the
    # speaker's mouth and chin, and half a face stood over the quote. The check looked at the memorial's paper only.
    # The fix: the build finds the chin on the quote card's photo too, and refuses a photo whose chin lies in the paper.
    close_list = _list_quote_paper_refusals(crop_share=0.55)
    harness.check("a face that reaches into the paper is refused, naming its scene and photo",
                  len(close_list) == 1 and "'s04-his-words'" in close_list[0] and "'speaker.jpg'" in close_list[0], str(close_list))
    far_list = _list_quote_paper_refusals(crop_share=1.0)
    harness.check("a face that ends above the paper passes", far_list == [], str(far_list))
    wide_list = _list_quote_paper_refusals(crop_share=0.55, resolution=WIDE)
    harness.check("a wide frame's card has its words beside the photo, so nothing covers the chin", wide_list == [], str(wide_list))


def test_the_quote_paper_check_measures_with_the_cards_own_numbers():
    # The check works out where the chin comes to rest as the card does, so both must hold the same numbers.
    card_text = (config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "text_card.html").read_text(encoding="utf-8")
    soft_edge = int(re.search(r"const PHOTO_SOFT_EDGE_PX = (\d+);", card_text).group(1))
    growth = float(re.search(r"const PHOTO_GROWTH = ([\d.]+);", card_text).group(1))
    focus = int(re.search(r"objectPosition = `50% \$\{data\.face\.focus \?\? (\d+)\}%`", card_text).group(1))

    harness.check("the melting edge is the card's", quote_face_service.QUOTE_SOFT_EDGE_PX == soft_edge,
                  f"{quote_face_service.QUOTE_SOFT_EDGE_PX} against {soft_edge}")
    harness.check("the photo's growth is the card's", quote_face_service.QUOTE_PHOTO_GROWTH == growth,
                  f"{quote_face_service.QUOTE_PHOTO_GROWTH} against {growth}")
    harness.check("the place a photo with no `focus` rests at is the card's", quote_face_service.QUOTE_DEFAULT_FOCUS == focus,
                  f"{quote_face_service.QUOTE_DEFAULT_FOCUS} against {focus}")


def test_the_memorial_check_measures_with_the_tools_own_numbers():
    # The check works out the photo's place as the tool does, so both must hold the same numbers.
    page_text = (config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "memorial_fade.html").read_text(encoding="utf-8")
    face_middle = float(re.search(r"const FACE_MIDDLE_Y_SHARE = ([\d.]+);", page_text).group(1))
    paper_start = float(re.search(r"const PAPER_START_SHARE = ([\d.]+);", page_text).group(1))
    paper_full = float(re.search(r"const PAPER_FULL_SHARE = ([\d.]+);", page_text).group(1))

    harness.check("the face rests where the tool rests it", quote_face_service.MEMORIAL_FACE_MIDDLE_SHARE == face_middle,
                  f"{quote_face_service.MEMORIAL_FACE_MIDDLE_SHARE} against {face_middle}")
    page_dict = {"MEMORIAL_CHIN_SHARE": float(re.search(r"const CHIN_MOST_SHARE = ([\d.]+);", page_text).group(1)),
                 "MEMORIAL_HAIR_SHARE": float(re.search(r"const HAIR_SHARE = ([\d.]+);", page_text).group(1)),
                 "MEMORIAL_PAPER_FULL_SHARE": paper_full}
    for name, page_value in page_dict.items():
        check_value = getattr(quote_face_service, name)
        harness.check(f"{name} is the page's", check_value == page_value, f"{check_value} against {page_value}")
    harness.check("the lowest chin allowed lies where the paper only starts to show",
                  paper_start <= quote_face_service.MEMORIAL_LOWEST_CHIN_SHARE < (paper_start + paper_full) / 2,
                  f"{quote_face_service.MEMORIAL_LOWEST_CHIN_SHARE} against {paper_start} to {paper_full}")


def test_the_needed_size_follows_the_card_tool_and_the_page_kit():
    # The size the build asks for is the card's photo part enlarged at most as far as the page kit lets a photo grow;
    # when either number changes in the tool, the build must ask for the new size.
    card_text = (config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "text_card.html").read_text(encoding="utf-8")
    kit_text = (config.PLAYBOOK_ROOT / "renderer_web" / "kit" / "page_kit.js").read_text(encoding="utf-8")
    tall_share = float(re.search(r"const PHOTO_SHARE = ([\d.]+);", card_text).group(1))
    side_share = float(re.search(r"const SIDE_PHOTO_SHARE = ([\d.]+);", card_text).group(1))
    fill_scale = float(re.search(r"const MAX_FILL_SCALE = ([\d.]+);", kit_text).group(1))

    harness.check("the tall photo part is the card's", quote_face_service.TALL_PHOTO_SHARE == tall_share,
                  f"{quote_face_service.TALL_PHOTO_SHARE} against {tall_share}")
    harness.check("the wide photo part is the card's", quote_face_service.SIDE_PHOTO_SHARE == side_share,
                  f"{quote_face_service.SIDE_PHOTO_SHARE} against {side_share}")
    harness.check("the enlargement limit is the kit's", quote_face_service.MAX_FILL_SCALE == fill_scale,
                  f"{quote_face_service.MAX_FILL_SCALE} against {fill_scale}")
