"""A style that shows every quote with the large photo of the person who says it (`quote_shows_speaker_face`) has a quote
card refused before the build when it has no photo, or a photo too small to fill its part of the frame, since the card
then stands as bare words or with a small round face. The photos are flat pictures written by the test."""

import re
import tempfile
from pathlib import Path

from PIL import Image

import config
from support import harness

from services import quote_face_service, studio_project_service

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
        project = {"resolution": resolution, "concept": "who-is", "videoStyle": video_style, "scenes": [scene]}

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
