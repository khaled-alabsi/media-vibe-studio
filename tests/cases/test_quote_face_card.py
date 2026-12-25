"""The quote of the `text_card` web template with the photo of who said the words: the photo fills the frame until the words
come; then, in a tall video, it moves up and the words stand under it, and in a wide video it keeps the left part and the words
stand beside it, large, clear of the subtitles. A photo too small for that stays the round face on the card. The page runs in
a real browser, so these cases run with `--integration`."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

SUBTITLE_TOP_PX = 1674                                        # the burned-in subtitles start on this row of the tall frame
WIDE_CONTENT_BOTTOM_PX = 965                                  # page_kit.js: the wide frame's 1080 rows less WIDE_CONTENT_BOTTOM_MARGIN_PX
READ_SCRIPT = """
const readBox = (selector) => {
  const element = document.querySelector(selector);
  if (!element) { return null; }
  const box = element.getBoundingClientRect();
  return {left: box.left, top: box.top, width: box.width, height: box.height, bottom: box.bottom,
          opacity: Number(getComputedStyle(element).opacity), font: parseFloat(getComputedStyle(element).fontSize)};
};
return {photo: readBox('.quote-photo'), round: readBox('.quote-face'), text: readBox('.quote-text'), author: readBox('.quote-author')};
"""

READ_SHOWN_FACE_SCRIPT = """
const box = document.querySelector('.quote-photo').getBoundingClientRect();
const style = getComputedStyle(document.querySelector('.quote-photo img'));
const [x, y] = style.objectPosition.split(' ').map((share) => parseFloat(share) / 100);
return {width: box.width, height: box.height, x, y, scale: new DOMMatrix(style.transform).a};
"""


@lru_cache(maxsize=None)
def _write_photo(width: int,
                 height: int) -> Path:
    """Give me a photo of `width` by `height` pixels."""

    photo_file = Path(tempfile.mkdtemp()) / "face.png"
    Image.new(mode="RGB", size=(width, height), color=(150, 110, 90)).save(photo_file)

    return photo_file


def _read_quote(photo_size: tuple[int, int],
                text: str,
                resolution: tuple[int, int] = page_probe.TALL) -> list[dict]:
    """Give me what the page of a quote shows before its words (second 1.5) and after its author (second 8.7)."""

    data = {"kind": "quote", "text": text, "author": "Ada Example, 1931", "face": {"src": str(_write_photo(*photo_size))}}
    event_list = [(1, {"action": "show", "targets": [], "at": 0.8}), (2, {"action": "author", "targets": [], "at": 0.5})]
    case_list = [page_probe.make_case(template="text_card", data=data, event_list=event_list, script=READ_SCRIPT, time=time,
                                      resolution=resolution) for time in (1.5, page_probe.LATE)]

    return page_probe.probe(case_list)


def test_a_tall_quotes_face_fills_the_frame_until_its_words_come_defect():
    # Defect: a quote in a tall video was a small round face on a card that stood empty for as long as the voice led into the
    # quote, with black above and below it.
    # Fix: the face photo fills the frame, and moves up as the words come in large under it.
    for text in ("I'm not afraid to die, but it would annoy me.", "word " * 35 + "end."):
        before, after = _read_quote(photo_size=(982, 1307), text=text)
        harness.check("before its words the photo fills the whole frame",
                      before["photo"]["width"] >= 1079 and before["photo"]["height"] >= 1919 and before["photo"]["opacity"] > 0.99,
                      str(before))
        harness.check("the words are not on the photo before they are said", before["text"]["opacity"] == 0, str(before["text"]))
        harness.check("then it keeps the upper half", 900 <= after["photo"]["bottom"] <= 1150, str(after["photo"]))
        harness.check("the words are at least 50 px large", after["text"]["font"] >= 50 and after["text"]["opacity"] > 0.99,
                      str(after["text"]))
        harness.check("they stand under the photo", after["text"]["top"] >= after["photo"]["bottom"] - 1, str(after))
        harness.check("who said them stands over the subtitles", after["author"]["bottom"] <= SUBTITLE_TOP_PX, str(after["author"]))


def test_a_wide_quotes_face_fills_the_frame_then_stands_large_beside_its_words_defect():
    # Defect: a quote in a wide video showed who said it as a small round face over small words on a card, with the rest of
    # the frame empty, where a tall video showed the photo large.
    # Fix: the face photo fills the wide frame while the voice leads in, then keeps its left part, and the words come in large
    # beside it.
    frame_width, frame_height = page_probe.WIDE
    for text in ("I'm not afraid to die, but it would annoy me.", "word " * 35 + "end."):
        before, after = _read_quote(photo_size=(1297, 1686), text=text, resolution=page_probe.WIDE)
        harness.check("no round face is drawn", after["round"] is None, str(after["round"]))
        harness.check("before its words the photo fills the whole wide frame",
                      before["photo"] is not None and before["photo"]["width"] >= frame_width - 1
                      and before["photo"]["height"] >= frame_height - 1 and before["photo"]["opacity"] > 0.99, str(before))
        harness.check("the words are not on the photo before they are said", before["text"]["opacity"] == 0, str(before["text"]))
        harness.check("then it keeps the left part, the frame's whole height",
                      0.38 * frame_width <= after["photo"]["width"] <= 0.5 * frame_width
                      and after["photo"]["left"] == 0 and after["photo"]["height"] >= frame_height - 1, str(after["photo"]))
        harness.check("the words are at least 50 px large", after["text"]["font"] >= 50 and after["text"]["opacity"] > 0.99,
                      str(after["text"]))
        harness.check("they stand beside the photo", after["text"]["left"] >= after["photo"]["left"] + after["photo"]["width"] - 1,
                      str(after))
        harness.check("who said them stands over the subtitles", after["author"]["bottom"] <= WIDE_CONTENT_BOTTOM_PX,
                      str(after["author"]))


def _read_shown_faces(photo_size: tuple[int, int],
                      face: dict) -> list[dict]:
    """Give me the row and the column (px) of each side of `face` in the wide frame, before the quote's words and after them,
    with the size of the box the photo is seen through."""

    photo_file = str(_write_photo(*photo_size))
    data = {"kind": "quote", "text": "Well begun is half done.", "author": "Ada Example, 1931", "face": {"src": photo_file},
            "photo_faces": [{"src": photo_file, "faces": [face]}]}
    event_list = [(1, {"action": "show", "targets": [], "at": 0.8}), (2, {"action": "author", "targets": [], "at": 0.5})]
    case_list = [page_probe.make_case(template="text_card", data=data, event_list=event_list, script=READ_SHOWN_FACE_SCRIPT, time=time,
                                      resolution=page_probe.WIDE) for time in (1.5, page_probe.LATE)]
    face_place_list = []
    for shown in page_probe.probe(case_list):
        scale = shown["scale"] * max(shown["width"] / photo_size[0], shown["height"] / photo_size[1])
        left = (shown["width"] - photo_size[0] * scale) * shown["x"]
        top = (shown["height"] - photo_size[1] * scale) * shown["y"]
        face_place_list.append({"width": shown["width"], "height": shown["height"],
                                "left": left + face["x"] * photo_size[0] * scale,
                                "right": left + (face["x"] + face["w"]) * photo_size[0] * scale,
                                "top": top + face["y"] * photo_size[1] * scale,
                                "bottom": top + (face["y"] + face["h"]) * photo_size[1] * scale})

    return face_place_list


def test_a_wide_quote_never_cuts_the_head_of_who_said_it_defect():
    # Defect: a wide video's quote filled the frame with a tall portrait while the voice led in, so the frame cut off the top of
    # the person's head; a face at the side of a wide photo was cut once the photo kept the left part.
    # Fix: a portrait whose head does not fit the frame stands whole in the left part from the start, and the photo is placed by
    # the face the program found on it.
    case_dict = {"a tall portrait": ((1600, 1974), {"x": 0.25, "y": 0.06, "w": 0.61, "h": 0.50}),
                 "a wide photo with its face at the right": ((1920, 1080), {"x": 0.72, "y": 0.10, "w": 0.18, "h": 0.42}),
                 "a wide photo with its face at the top": ((1600, 1200), {"x": 0.40, "y": 0.03, "w": 0.20, "h": 0.40})}
    for name, (photo_size, face) in case_dict.items():
        for moment, place in zip(("before the words", "after the words"), _read_shown_faces(photo_size=photo_size, face=face)):
            is_whole = (place["left"] >= -1 and place["right"] <= place["width"] + 1
                        and place["top"] >= -1 and place["bottom"] <= place["height"] + 1)
            harness.check(f"{name}: the face is whole {moment}", is_whole, str(place))


def test_a_portrait_beside_the_words_place_has_a_soft_edge_from_the_start_defect():
    # Defect: a wide quote's portrait that stands in the left part from the start ended in a hard cut against the black half
    # until the words came. Fix: its edge melts into the background from the first picture on.
    photo_file = str(_write_photo(1600, 1974))
    data = {"kind": "quote", "text": "Well begun is half done.", "author": "Ada Example, 1931", "face": {"src": photo_file},
            "photo_faces": [{"src": photo_file, "faces": [{"x": 0.25, "y": 0.06, "w": 0.61, "h": 0.50}]}]}
    event_list = [(1, {"action": "show", "targets": [], "at": 0.8}), (2, {"action": "author", "targets": [], "at": 0.5})]
    read_edge = 'return parseFloat(document.querySelector(".quote-photo").style.getPropertyValue("--soft-edge"));'
    case_list = [page_probe.make_case(template="text_card", data=data, event_list=event_list, script=read_edge, time=time,
                                      resolution=page_probe.WIDE) for time in (0.5, page_probe.LATE)]
    before, after = page_probe.probe(case_list)
    harness.check("the edge is soft before the words come", before is not None and before >= 100, str(before))
    harness.check("the edge stays as soft once they stand", before == after, f"{before} {after}")


def test_a_wide_face_photo_too_small_for_its_part_of_the_frame_stays_round():
    before, after = _read_quote(photo_size=(400, 400), text="Well begun is half done.", resolution=page_probe.WIDE)
    harness.check("no large photo is drawn", after["photo"] is None, str(after["photo"]))
    harness.check("the round face shows before the words", before["round"] is not None and before["round"]["opacity"] > 0.99,
                  str(before["round"]))


def test_a_face_photo_too_small_for_the_frame_stays_round():
    before, after = _read_quote(photo_size=(400, 400), text="Well begun is half done.")
    harness.check("no large photo is drawn", after["photo"] is None, str(after["photo"]))
    harness.check("the round face shows before the words", before["round"] is not None and before["round"]["opacity"] > 0.99,
                  str(before["round"]))
