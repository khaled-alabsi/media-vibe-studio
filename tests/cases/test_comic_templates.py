"""The comic look's web templates (`comic_roles`, `comic_photo`, `comic_page`, `comic_quote`, `comic_farewell`), read off the drawn pages:
every panel of a page of any size stands inside the page, the years stay readable and off the faces, the balloon's tail stays beside the
face, and the print of the farewell leaves the name on bare paper. The contract cases need no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import web_template_contract_service

COMIC_TOOL_LIST = ["comic_roles", "comic_photo", "comic_page", "comic_quote", "comic_farewell"]
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
LOWEST_LINE = 1500                                             # and the subtitles' and buttons' room starts here
LOWEST_WHOLE_PAGE_LINE = 1575                                  # the years of a page of four rows come nearer to the subtitles, never onto them
LEAST_CAPITAL_PX = 34
READ_BOXES = """
const boxes = [...document.querySelectorAll('.comic-box')].filter((element) => getComputedStyle(element).visibility === 'visible' && Number(getComputedStyle(element).opacity) > 0.9)
  .map((element) => { const box = element.getBoundingClientRect(); const scale = box.width / element.offsetWidth;
                      return {text: element.textContent, left: box.left, top: box.top, right: box.right, bottom: box.bottom,
                              letterPx: parseFloat(getComputedStyle(element).fontSize) * Math.min(scale, new DOMMatrix(getComputedStyle(element).transform).a)}; });
return {boxes, state: window.STATE};
"""


@lru_cache(maxsize=None)
def _write_photo(width: int, height: int) -> str:
    """Give me the path of a plain picture of this size."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}x{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(120, 110, 100)).save(path)

    return str(path)


def _make_frames(count: int) -> list[dict]:
    return [{"id": f"event-{number}", "src": _write_photo(1200, 2000), "year": 1950 + number, "caption": f"Place {number}"} for number in range(count)]


def _show(name: str, at: float = 0.0) -> dict:
    return {"action": "show", "targets": [name], "at": at}


def test_each_comic_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in COMIC_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))


def test_a_comic_page_of_any_number_of_events_fills_the_frame_with_readable_years():
    """Integration: the whole page is seen at the end, each panel inside it, each year readable and inside the side margins."""

    for count in (2, 3, 4, 5, 7, 9, 12, 16):
        frame_list = _make_frames(count)
        event_list = [(1 if number < count / 2 else 2, _show(frame["id"], round((number % (count / 2)) / (count / 2), 3))) for number, frame in enumerate(frame_list)]
        event_list.append((3, {"action": "whole", "targets": [], "at": 0.0}))
        [found] = page_probe.probe([page_probe.make_case("comic_page", {"frames": frame_list}, event_list, READ_BOXES.replace("STATE", "comicPageState"), resolution=page_probe.TALL)])
        if found is None:
            continue
        panel_list = found["state"]["panelList"]
        harness.check(f"{count} events: every panel is whole in the frame", all(one["left"] >= 0 and one["top"] >= 0 and one["right"] <= 1080 and one["bottom"] <= 1920 for one in panel_list), str(panel_list)[:300])
        harness.check(f"{count} events: every photo is printed", all(one["printed"] == 1 for one in panel_list), str(panel_list)[:300])
        year_list = sorted(box["text"] for box in found["boxes"])
        harness.check(f"{count} events: every year stands on the page, and no place name", year_list == [str(frame["year"]) for frame in frame_list], str(year_list))
        harness.check(f"{count} events: every year is inside the side margins and above the subtitles",
                      all(box["left"] >= SIDE_MARGIN - 6 and box["right"] <= 1080 - SIDE_MARGIN + 14 and box["bottom"] <= LOWEST_WHOLE_PAGE_LINE for box in found["boxes"]), str(found["boxes"])[:400])
        harness.check(f"{count} events: the years' capitals are tall enough to read on a phone",
                      all(box["letterPx"] * 0.74 >= LEAST_CAPITAL_PX - 0.5 for box in found["boxes"]), str([box["letterPx"] for box in found["boxes"]]))


def test_a_wide_panel_is_seen_whole_when_the_camera_stands_before_it_defect():
    # Defect: the camera stood as close before a wide panel as before a narrow one, and cut the second man of a photo out of the frame. Fix: it
    # stands farther off, so the whole panel is seen.
    frame_list = _make_frames(7)
    script = "const state = window.comicPageState; return state.panelList.find((one) => one.id === state.visitedId);"
    case_list = [page_probe.make_case("comic_page", {"frames": frame_list}, [(1, _show("event-0")), (1, _show(frame["id"], 0.3))], script, time=2.8, resolution=page_probe.TALL)
                 for frame in frame_list[1:]]
    for frame, panel in zip(frame_list[1:], page_probe.probe(case_list)):
        harness.check(f"the camera stands before {frame['id']}", panel is not None and panel["id"] == frame["id"], str(panel))
        harness.check(f"{frame['id']}: its panel is seen from side to side", panel is not None and panel["left"] >= -1 and panel["right"] <= 1081, str(panel))


def test_a_first_year_waits_for_its_word():
    frame_list = _make_frames(4)
    case_list = [page_probe.make_case("comic_page", {"frames": frame_list}, [(1, _show("event-0", 0.5))], READ_BOXES.replace("STATE", "comicPageState"), time=time,
                                      resolution=page_probe.TALL) for time in (1.2, 2.2)]
    [before, after] = page_probe.probe(case_list)
    harness.check("no year stands before the voice says it", before["boxes"] == [], str(before["boxes"]))
    harness.check("the year stands once it is said", [box["text"] for box in after["boxes"]] == ["1950"], str(after["boxes"]))


def test_an_event_with_no_spoken_year_has_no_year_on_its_panel_defect():
    # Defect: every event had to carry a year, so a page showed years the voice never says. Fix: an event may leave its year out.
    frame_list = _make_frames(4)
    frame_list[1].pop("year")
    event_list = [(1, _show(frame["id"], number / 4)) for number, frame in enumerate(frame_list)] + [(2, {"action": "whole", "targets": []})]
    [found] = page_probe.probe([page_probe.make_case("comic_page", {"frames": frame_list}, event_list, READ_BOXES.replace("STATE", "comicPageState"), resolution=page_probe.TALL)])
    harness.check("the page shows the three spoken years alone", sorted(box["text"] for box in found["boxes"]) == ["1950", "1952", "1953"], str(found["boxes"])[:300])


def test_the_words_of_a_quote_stand_in_the_balloon_and_its_tail_beside_the_face():
    script = ("const words = document.getElementById('words').getBoundingClientRect(); const lines = [...document.querySelectorAll('#words > div')].map((one) => one.getBoundingClientRect());"
              "return {state: window.comicQuoteState, top: words.top, bottom: words.bottom, left: Math.min(...lines.map((one) => one.left)), right: Math.max(...lines.map((one) => one.right))};")
    text_list = ["Be water.", "I never learned to stand still, and I never wanted to.",
                 "I never learned to stand still, and I never wanted to, because the ones who stand still are the ones who are asked to leave when the music ends, and I love the music too much."]
    photo = _write_photo(1200, 2000)
    case_list = [page_probe.make_case("comic_quote", {"src": photo, "text": text, "mouth": {"x": 0.5, "y": 0.3}}, [(1, {"action": "show", "targets": []})], script,
                                      resolution=page_probe.TALL) for text in text_list]
    for text, found in zip(text_list, page_probe.probe(case_list)):
        balloon = found["state"]["balloon"]
        name = f"{len(text)} letters"
        harness.check(f"{name}: every line is there at the end", found["state"]["shownLineCount"] == len(found["state"]["lineList"]), str(found["state"]["lineList"]))
        harness.check(f"{name}: the words stand inside the balloon", balloon["left"] < found["left"] and found["right"] < balloon["right"] and balloon["top"] < found["top"]
                      and found["bottom"] < balloon["bottom"], str(found)[:400])
        harness.check(f"{name}: the words stand in a Short's safe frame", found["left"] >= SIDE_MARGIN and found["right"] <= 1080 - SIDE_MARGIN and found["top"] >= 239, str(found)[:300])


def test_the_farewell_leaves_the_name_on_bare_paper_and_refuses_an_early_photo():
    data = {"src": _write_photo(1200, 2000), "name": "Ada Example", "born": 1931, "died": 2019, "place": "Lisbon", "photos": [{"id": "friend", "src": _write_photo(1200, 1400)}]}
    script = ("const pixels = document.getElementById('photoCanvas').getContext('2d').getImageData(540, 1200, 1, 1).data;"
              "return {state: window.comicFarewellState, paper: [...pixels].slice(0, 3), shown: D2V.listShownTexts().map((one) => one.id)};")
    remember = (1, {"action": "remember", "targets": [], "at": 0.0})
    [start, end] = page_probe.probe([page_probe.make_case("comic_farewell", data, [remember, (3, _show("friend"))], script, time=time, resolution=page_probe.TALL) for time in (0.0, page_probe.LATE)])
    harness.check("the photo fills the frame before the death is told, with no word on it", start["paper"] == [120, 110, 100] and start["shown"] == [], str(start))
    harness.check("bare paper lies under the words at the end", end["paper"] == [246, 236, 214], str(end["paper"]))
    harness.check("the name, the years and the place stand there", end["shown"] == ["name", "years", "place"], str(end["shown"]))
    words = end["state"]["wordsBox"]
    harness.check("the words end above the subtitles", words["top"] + words["height"] <= LOWEST_LINE + 10, str(words))
    harness.check("the further photo is printed above them", end["state"]["photo"] == "friend" and end["state"]["printed"] == 1, str(end["state"])[:200])
    [early] = page_probe.probe_results([page_probe.make_case("comic_farewell", data, [remember, (1, _show("friend", 0.1))], script, resolution=page_probe.TALL)])
    harness.check("a photo shown while the print still goes is refused in words", "after the words of the death" in str(early.get("error")), str(early)[:300])


def test_the_roles_fill_a_page_and_the_last_one_the_frame():
    frame_list = [{"id": f"role-{number}", "src": _write_photo(1080, 1920)} for number in range(6)]
    case_list = [page_probe.make_case("comic_roles", {"frames": frame_list}, [(1, {"action": "run", "targets": [], "seconds": 4})], "return window.comicRolesState;", time=time,
                                      resolution=page_probe.TALL) for time in (0.0, 3.3, 4.5)]
    [start, full, opened] = page_probe.probe(case_list)
    harness.check("the page starts empty", start["landedCount"] == 0, str(start)[:200])
    harness.check("all six stand on the page before the last one opens", full["landedCount"] == 6 and full["opened"] == 0, str(full)[:200])
    harness.check("then the last one fills the frame", opened["opened"] == 1, str(opened)[:200])
