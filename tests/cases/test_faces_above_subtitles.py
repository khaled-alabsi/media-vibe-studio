"""A wide video whose subtitles are drawn into the picture (`captionStrip` in the timeline) covers the photo's lower rows with words. The tools
that fill the frame with a photo (`year_ruler`, `depth_photo`, `footage_mix`) move it up until each face stands above those rows."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

SUBTITLE_TOP_PX = 851                                         # the row where a wide video's drawn-in subtitles start
EDGE_PX = 2                                                   # a chin may pass the row by this much (rounding)
LOW_FACE = {"x": 0.4, "y": 0.4, "w": 0.2, "h": 0.1}           # low in the part of the photo a wide frame shows
LARGE_FACE = {"x": 0.3, "y": 0.4, "w": 0.4, "h": 0.2}         # a large face in the photo's middle, still small enough to fill the frame
MIX_FACE = {"x": 0.4, "y": 0.5, "w": 0.2, "h": 0.15}
HIGH_FACE = {"x": 0.4, "y": 0.3, "w": 0.2, "h": 0.05}         # a face that stands above the subtitles by itself


@lru_cache(maxsize=None)
def _write_pictures() -> Path:
    """Give me a folder that holds `photo.png`, a tall photo, `other.png`, a second one, and `cutout.png`, the first one's cut-out."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(2400, 3600), color=(120, 90, 160)).save(folder / "photo.png")
    Image.new(mode="RGB", size=(2400, 3600), color=(90, 120, 160)).save(folder / "other.png")
    Image.new(mode="RGBA", size=(2400, 3600), color=(200, 150, 120, 255)).save(folder / "cutout.png")

    return folder


def _read_photo_place(template: str,
                      face: dict,
                      caption_strip: dict | None) -> dict:
    """Give me where `template` draws the photo in a wide frame at the scene's end ({"top", "height"}, in the frame's pixels), with `face`
    found on it and the subtitles in `caption_strip`."""

    photo = str(_write_pictures() / "photo.png")
    data_by_template = {
        "year_ruler": {"frames": [{"id": "one", "src": photo, "year": 1972}, {"id": "two", "src": str(_write_pictures() / "other.png"), "year": 1985}]},
        "depth_photo": {"src": photo, "cutout": {"src": str(_write_pictures() / "cutout.png")}, "face": face},
        "footage_mix": {"footage": [{"id": "one", "kind": "photo", "src": photo, "move": "push_in"}]}}
    event_by_template = {"year_ruler": {"action": "show", "targets": ["one"]}, "depth_photo": {"action": "pop", "targets": []},
                         "footage_mix": {"action": "show", "targets": ["one"]}}
    script_by_template = {
        "year_ruler": "const state = window.yearRulerState; return {top: state.photoArea.top + state.photo.top, height: state.photo.height};",
        "depth_photo": "const layer = window.depthState.personLayer; return {top: layer.top, height: layer.height};",
        "footage_mix": "const {rect} = window.footageMixState.layers[0]; return {top: rect.top, height: rect.height};"}
    case = page_probe.make_case(template, data_by_template[template], [(1, event_by_template[template])], script_by_template[template])
    case["timeline"]["captionStrip"] = caption_strip
    case["timeline"]["data"]["photo_faces"] = [{"src": photo, "faces": [face]}]
    result = page_probe.probe_results([case])[0]
    harness.check(f"{template}: the page draws the photo", bool(result.get("value")), str(result)[:400])

    return result["value"]


def test_a_drawn_in_subtitle_never_covers_a_face_in_a_wide_frame_defect():
    # Defect: in a wide video with drawn-in subtitles the words lay over a mouth or a chin, since the tools placed a photo as if the whole
    # frame were free. Fix: the photo moves up until the chin stands above the subtitles, as far as the hair and the photo's edge allow.
    for template, face in (("year_ruler", LOW_FACE), ("depth_photo", LARGE_FACE), ("footage_mix", MIX_FACE)):
        photo = _read_photo_place(template=template, face=face, caption_strip={"top": SUBTITLE_TOP_PX})
        chin = photo["top"] + (face["y"] + face["h"]) * photo["height"]
        forehead = photo["top"] + face["y"] * photo["height"]
        harness.check(f"{template}: the chin stands above the subtitles", chin <= SUBTITLE_TOP_PX + EDGE_PX, f"chin at row {chin:.0f}")
        harness.check(f"{template}: the forehead stays in the frame", forehead >= 0, f"forehead at row {forehead:.0f}")


def test_a_photo_stays_where_it_is_when_no_subtitle_would_cover_its_face():
    for template in ("year_ruler", "footage_mix"):
        with_words = _read_photo_place(template=template, face=HIGH_FACE, caption_strip={"top": SUBTITLE_TOP_PX})
        without_words = _read_photo_place(template=template, face=HIGH_FACE, caption_strip=None)
        harness.check(f"{template}: a face above the subtitles leaves the photo in its place", with_words == without_words, f"{with_words} {without_words}")
