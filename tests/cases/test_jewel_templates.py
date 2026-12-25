"""The jewel case look's web templates (`jewel_roles`, `jewel_photo`, `jewel_necklace`, `jewel_quote`, `jewel_farewell`), read off the drawn
pages: every locket of a necklace of any size stands inside the frame with a readable year, a quote stays on its gold plate, the farewell's name
stands on the dark facets, and the last stone of the roles fills the frame. The contract cases need no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import web_template_contract_service

JEWEL_TOOL_LIST = ["jewel_roles", "jewel_photo", "jewel_necklace", "jewel_quote", "jewel_farewell"]
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
LOWEST_LINE = 1500                                             # and the subtitles' and buttons' room starts here
LOWEST_WHOLE_YEAR_LINE = 1575                                  # the pendant's year in the whole view comes nearer to the subtitles, never onto them
LEAST_CAPITAL_PX = 34
CAPITAL_SHARE = 0.7                                            # Cinzel: a capital's height, as a share of the letter size
READ_PLATES = """
const boxes = [...document.querySelectorAll('.jewel-plate')].filter((element) => getComputedStyle(element).visibility === 'visible' && Number(getComputedStyle(element).opacity) > 0.9)
  .map((element) => { const box = element.getBoundingClientRect();
                      return {text: element.textContent, left: box.left, top: box.top, right: box.right, bottom: box.bottom,
                              letterPx: parseFloat(getComputedStyle(element).fontSize) * new DOMMatrix(getComputedStyle(element).transform).d}; });
return {boxes, state: window.jewelNecklaceState};
"""


@lru_cache(maxsize=None)
def _write_photo(width: int, height: int) -> str:
    """Give me the path of a plain picture of this size."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}x{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(120, 110, 100)).save(path)

    return str(path)


@lru_cache(maxsize=None)
def _write_sign() -> str:
    """Give me the path of a small sign on a clear ground."""

    path = Path(tempfile.mkdtemp()) / "sign.png"
    sign = Image.new(mode="RGBA", size=(400, 400), color=(0, 0, 0, 0))
    sign.paste((220, 170, 60, 255), (100, 100, 300, 300))
    sign.save(path)

    return str(path)


def _make_frames(count: int) -> list[dict]:
    return [{"id": f"event-{number}", "src": _write_photo(1200, 2000), "year": 1950 + number, "caption": f"Place {number}"} for number in range(count)]


def _show(name: str, at: float = 0.0) -> dict:
    return {"action": "show", "targets": [name], "at": at}


def test_each_jewel_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in JEWEL_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))


def test_a_necklace_of_any_number_of_events_fills_the_frame_with_readable_years():
    """Integration: the whole necklace is seen at the end, each locket inside the frame and open, each year readable and inside the side margins."""

    for count in range(2, 10):
        frame_list = _make_frames(count)
        event_list = [(1 if number < count / 2 else 2, _show(frame["id"], round((number % (count / 2)) / (count / 2), 3))) for number, frame in enumerate(frame_list)]
        event_list.append((3, {"action": "whole", "targets": [], "at": 0.0}))
        [found] = page_probe.probe([page_probe.make_case("jewel_necklace", {"frames": frame_list}, event_list, READ_PLATES, resolution=page_probe.TALL)])
        harness.check(f"{count} events: the page is drawn", found is not None)
        if found is None:
            continue
        locket_list = found["state"]["locketList"]
        harness.check(f"{count} events: every locket is whole in the frame",
                      len(locket_list) == count and all(one["left"] >= 0 and one["top"] >= 0 and one["right"] <= 1080 and one["bottom"] <= 1920 for one in locket_list), str(locket_list)[:300])
        harness.check(f"{count} events: every locket is open", all(one["opened"] == 1 for one in locket_list), str(locket_list)[:300])
        overlap_list = [(one["id"], other["id"]) for number, one in enumerate(locket_list) for other in locket_list[number + 1:]
                        if one["left"] < other["right"] and other["left"] < one["right"] and one["top"] < other["bottom"] and other["top"] < one["bottom"]]
        harness.check(f"{count} events: no locket covers another", overlap_list == [], str(overlap_list))
        year_list = sorted(box["text"] for box in found["boxes"])
        harness.check(f"{count} events: every year stands on the necklace, and no place name", year_list == [str(frame["year"]) for frame in frame_list], str(year_list))
        harness.check(f"{count} events: every year is inside the side margins and above the subtitles",
                      all(box["left"] >= SIDE_MARGIN - 1 and box["right"] <= 1080 - SIDE_MARGIN + 1 and box["bottom"] <= LOWEST_WHOLE_YEAR_LINE for box in found["boxes"]), str(found["boxes"])[:600])
        harness.check(f"{count} events: the years' capitals are tall enough to read on a phone",
                      all(box["letterPx"] * CAPITAL_SHARE >= LEAST_CAPITAL_PX - 0.5 for box in found["boxes"]), str([box["letterPx"] for box in found["boxes"]]))


def test_a_locket_is_seen_whole_when_the_camera_stands_before_it():
    frame_list = _make_frames(5)
    script = "const state = window.jewelNecklaceState; return {visitedId: state.visitedId, locket: state.locketList.find((one) => one.id === state.visitedId)};"
    case_list = [page_probe.make_case("jewel_necklace", {"frames": frame_list}, [(1, _show("event-0")), (1, _show(frame["id"], 0.3))], script, time=2.9, resolution=page_probe.TALL)
                 for frame in frame_list[1:]]
    for frame, found in zip(frame_list[1:], page_probe.probe(case_list)):
        harness.check(f"the camera stands before {frame['id']}", found is not None and found["visitedId"] == frame["id"], str(found))
        locket = found["locket"]
        harness.check(f"{frame['id']}: its locket is seen whole", locket["left"] >= -1 and locket["right"] <= 1081 and locket["top"] >= -1 and locket["bottom"] <= 1921, str(locket))


def test_a_locket_s_year_waits_for_its_word():
    frame_list = _make_frames(4)
    case_list = [page_probe.make_case("jewel_necklace", {"frames": frame_list}, [(1, _show("event-0", 0.5))], READ_PLATES, time=time, resolution=page_probe.TALL) for time in (1.2, 2.4)]
    [before, after] = page_probe.probe(case_list)
    harness.check("no year stands before the voice says it", before["boxes"] == [], str(before["boxes"]))
    harness.check("the year stands once it is said", [box["text"] for box in after["boxes"]] == ["1950"], str(after["boxes"]))


def test_a_name_goes_above_the_faces_when_they_fill_the_lower_photo_defect():
    # The defect: a photo with three faces in its lower half was refused, although its upper half was free for the name.
    # The fix: a name that finds no place low on the photo is tried from its upper edge down.
    photo = _write_photo(1200, 2000)
    frame_list = [{"id": "one", "src": photo, "caption": "Ada Example"}, {"id": "two", "src": _write_photo(1200, 1900)}]
    case = page_probe.make_case("jewel_necklace", {"frames": frame_list}, [(1, _show("one")), (1, {"action": "caption", "targets": ["one"], "at": 0.1})], READ_PLATES, time=2.8,
                                resolution=page_probe.TALL)
    case["timeline"]["data"]["photo_faces"] = [{"src": photo, "faces": [{"x": 0.2, "y": 0.36, "w": 0.4, "h": 0.26}, {"x": 0.55, "y": 0.6, "w": 0.3, "h": 0.24}]}]
    [found] = page_probe.probe([case])
    [plate] = found["boxes"]
    [locket] = [one for one in found["state"]["locketList"] if one["id"] == "one"]
    harness.check("the name stands above both faces", all(plate["bottom"] < face["top"] for face in locket["faceBoxList"]), str(found)[:500])
    harness.check("the name stands on the photo", plate["top"] > locket["top"], str(found)[:500])


def test_the_words_of_a_quote_stand_on_the_gold_plate():
    script = ("const lines = [...document.querySelectorAll('#words > div')].map((one) => { const range = document.createRange(); range.selectNodeContents(one); return range.getBoundingClientRect(); });"
              "return {state: window.jewelQuoteState, top: Math.min(...lines.map((one) => one.top)), bottom: Math.max(...lines.map((one) => one.bottom)),"
              " left: Math.min(...lines.map((one) => one.left)), right: Math.max(...lines.map((one) => one.right))};")
    text_list = ["Be bold.", "I never learned to stand still, and I never wanted to.",
                 "I never learned to stand still, and I never wanted to, because the ones who stand still are the ones who are asked to leave when the music ends, and I love the music too much."]
    photo = _write_photo(1200, 2000)
    case_list = [page_probe.make_case("jewel_quote", {"src": photo, "text": text}, [(1, {"action": "show", "targets": []})], script, resolution=page_probe.TALL) for text in text_list]
    for text, found in zip(text_list, page_probe.probe(case_list)):
        name = f"{len(text)} letters"
        plate = found["state"]["plate"]
        harness.check(f"{name}: every line is there at the end", found["state"]["shownLineCount"] == len(found["state"]["lineList"]), str(found["state"]["lineList"]))
        harness.check(f"{name}: the words stand inside the plate", plate["left"] < found["left"] and found["right"] < plate["right"] and plate["top"] < found["top"]
                      and found["bottom"] < plate["bottom"], str(found)[:500])
        harness.check(f"{name}: the words stand in a Short's safe frame", found["left"] >= SIDE_MARGIN and found["right"] <= 1080 - SIDE_MARGIN and found["bottom"] <= LOWEST_LINE + 10, str(found)[:300])
        harness.check(f"{name}: the photo stands above the plate", found["state"]["photoBox"]["bottom"] <= plate["top"] + 60, str(found["state"]["photoBox"]))


def test_the_farewell_puts_the_name_on_the_dark_and_refuses_an_early_photo():
    data = {"src": _write_photo(1200, 2000), "name": "Ada Example", "born": 1931, "died": 2019, "place": "Lisbon", "photos": [{"id": "friend", "src": _write_photo(1200, 1400)}]}
    script = ("const pixels = document.getElementById('photoCanvas').getContext('2d').getImageData(540, 1420, 1, 1).data;"
              "return {state: window.jewelFarewellState, ground: [...pixels].slice(0, 3), shown: D2V.listShownTexts().map((one) => one.id)};")
    remember = (1, {"action": "remember", "targets": [], "at": 0.0})
    [start, end] = page_probe.probe([page_probe.make_case("jewel_farewell", data, [remember, (3, _show("friend"))], script, time=time, resolution=page_probe.TALL) for time in (0.0, page_probe.LATE)])
    harness.check("the photo fills the frame before the death is told, with no word on it", start["ground"] == [120, 110, 100] and start["shown"] == [], str(start)[:300])
    harness.check("the ground under the words is dark at the end", max(end["ground"]) < 60, str(end["ground"]))
    harness.check("the name, the years and the place stand there", end["shown"] == ["name", "years", "place"], str(end["shown"]))
    words = end["state"]["wordsBox"]
    harness.check("the words end above the subtitles", words["top"] + words["height"] <= LOWEST_LINE + 10, str(words))
    harness.check("the further photo is whole above them", end["state"]["photo"] == "friend" and end["state"]["came"] == 1, str(end["state"])[:200])
    [early] = page_probe.probe_results([page_probe.make_case("jewel_farewell", data, [remember, (1, _show("friend", 0.1))], script, resolution=page_probe.TALL)])
    harness.check("a photo shown while the facets still go dark is refused in words", "after the words of the death" in str(early.get("error")), str(early)[:300])


def test_the_role_stones_land_and_the_last_one_fills_the_frame():
    # a sign on a clear ground lies on its stone, a whole picture fills its stone
    frame_list = [{"id": f"role-{number}", "src": _write_sign() if number % 2 else _write_photo(1080, 1920)} for number in range(6)]
    case_list = [page_probe.make_case("jewel_roles", {"frames": frame_list}, [(1, {"action": "run", "targets": [], "seconds": 4})], "return window.jewelRolesState;", time=time,
                                      resolution=page_probe.TALL) for time in (0.0, 3.2, 4.5)]
    [start, full, opened] = page_probe.probe(case_list)
    harness.check("the case starts empty", start["landedCount"] == 0, str(start)[:200])
    harness.check("all six lie in the case before the last one opens", full["landedCount"] == 6 and full["opened"] == 0, str(full)[:200])
    harness.check("every stone is whole in the frame", all(one["left"] >= 0 and one["right"] <= 1080 and one["top"] >= 0 and one["bottom"] <= 1920 for one in full["stoneList"]), str(full["stoneList"])[:300])
    harness.check("signs and pictures are told apart", [one["isSign"] for one in full["stoneList"]] == [False, True] * 3, str(full["stoneList"])[:300])
    harness.check("then the last one fills the frame", opened["opened"] == 1, str(opened)[:200])


def test_the_words_on_a_photo_wait_for_their_moment():
    data = {"photos": [{"id": "face", "src": _write_photo(1200, 2000), "caption": "Ada Example"}, {"id": "stage", "src": _write_photo(1200, 1900)}]}
    event_list = [(1, _show("face")), (1, {"action": "caption", "targets": ["face"], "at": 0.6}), (2, _show("stage"))]
    [before, after, late] = page_probe.probe([page_probe.make_case("jewel_photo", data, event_list, "return window.jewelPhotoState;", time=time, resolution=page_probe.TALL)
                                              for time in (1.75, 2.9, page_probe.LATE)])
    harness.check("the photo is whole before its words come", before["photoId"] == "face" and before["came"] == 1 and before["words"] is None, str(before))
    harness.check("the words stand inside the side margins", after["words"] is not None and after["words"]["left"] >= SIDE_MARGIN
                  and after["words"]["right"] <= 1080 - SIDE_MARGIN, str(after))
    harness.check("the next photo takes the words away", late["photoId"] == "stage" and late["came"] == 1 and late["words"] is None, str(late))
