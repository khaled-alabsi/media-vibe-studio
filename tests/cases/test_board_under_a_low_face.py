"""The two openings whose board or bar stands under the chin (`set_take`, `stage_bar`), on a photo whose face stands low in it.
Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support.page_probe import TALL, make_case, probe, probe_results

LOW_FACE = {"x": 0.35, "y": 0.5, "w": 0.3, "h": 0.22}               # its chin stands at 72% of the photo's height
FACE_AT_THE_EDGE = {"x": 0.35, "y": 0.7, "w": 0.3, "h": 0.23}       # its chin stands at 93%: no closer view leaves room under it
ROW_LIST = [{"id": "role", "label": "Known as", "text": "the captain"}, {"id": "boy", "label": "As a boy", "text": "a newspaper seller"},
            {"id": "name", "label": "Name", "text": "Ada Example", "big": True}]
READ_BOARD = "const state = window.setTakeState; return {chin: state.photoRect.top + CHIN * state.photoRect.height, top: state.slate.top, rect: state.photoRect};"
READ_BAR = """
  const state = window.stageBarState;
  const box = document.getElementById("photo").style;
  const [, height] = box.backgroundSize.split(" ").map(parseFloat);
  const [, top] = box.backgroundPosition.split(" ").map(parseFloat);
  return {chin: top + CHIN * height, top: state.bar.top, rect: {top, height}};
"""


@lru_cache(maxsize=None)
def _write_photo() -> str:
    """Give me the path of a tall plain photo; the tests say where its face is."""

    path = Path(tempfile.mkdtemp()) / "portrait.png"
    Image.new(mode="RGB", size=(1080, 1920), color=(120, 90, 160)).save(path)

    return str(path)


def _make_opening(tool: str, face: dict, time: float) -> dict:
    """Give me the case that reads where the chin and the board (or the bar) stand at `time`."""

    script = (READ_BOARD if tool == "set_take" else READ_BAR).replace("CHIN", str(face["y"] + face["h"]))
    if tool == "set_take":
        return make_case(tool, {"src": _write_photo(), "face": face, "rows": ROW_LIST}, [(1, {"action": "slate"})], script, time=time, resolution=TALL)
    data = {"src": _write_photo(), "face": face, "genre": "pop", "song": "Summer Rain", "name": "Ada Example",
            "shots": [{"src": _write_photo(), "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}}]}

    return make_case(tool, data, [(1, {"action": "bar"})], script, time=time, resolution=TALL)


def test_a_photo_whose_face_stands_low_is_drawn_closer_so_the_chin_stays_free_defect():
    # Defect: a photo with the face in its lower half stopped the whole scene, and three rows on the clapperboard covered the chin.
    # Fix: the photo is drawn as much closer as lifts the chin over the board or the bar, from the scene's start to its end.
    place_list = [(tool, time) for tool in ("set_take", "stage_bar") for time in (0.1, 3.0, 5.9)]
    found_list = probe([_make_opening(tool, LOW_FACE, time) for tool, time in place_list])
    for (tool, time), found in zip(place_list, found_list):
        if found is None:
            harness.check(f"the scene is drawn ({tool} at {time} s)", False, "the page refused the photo")
            continue
        harness.check(f"the chin stands above the board ({tool} at {time} s)", found["chin"] < found["top"], str(found))
        harness.check(f"the photo still fills the frame ({tool} at {time} s)",
                      found["rect"]["top"] <= 0.5 and found["rect"]["top"] + found["rect"]["height"] >= TALL[1] - 0.5, str(found))


def test_a_photo_with_no_room_under_the_face_is_refused_in_plain_words_defect():
    # Defect: the refusal named the photo's file and counted rows and pixels of the frame. Fix: it says what is missing and which photo to choose.
    for tool, result in zip(("set_take", "stage_bar"), probe_results([_make_opening(tool, FACE_AT_THE_EDGE, 1.0) for tool in ("set_take", "stage_bar")])):
        error = result.get("error", "")
        harness.check(f"the refusal says what to choose ({tool})", "Choose a photo with the head higher up" in error, error[:300])
        harness.check(f"it names no file, row or pixel ({tool})", not any(word in error.split("\n")[0] for word in ("portrait.png", " row ", " px")), error[:300])
