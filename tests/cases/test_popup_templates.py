"""The pop-up book look's web templates (`popup_roles`, `popup_photo`, `popup_life`, `popup_quote`, `popup_farewell`), read off the drawn pages:
the last page of a life of any size holds every event whole with a readable year, words stay inside a Short's safe frame and off the faces, and
each paper waits for its word. The contract cases need no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.validation_report import ValidationReport
from services import web_template_contract_service

POPUP_TOOL_LIST = ["popup_roles", "popup_photo", "popup_life", "popup_quote", "popup_farewell"]
SCENERY_LIST = ["space", "west", "city", "night", "sea", "sky", "country", "snow", "stage"]
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
LOWEST_LINE = 1500                                             # and the subtitles' and buttons' room starts here
LEAST_CAPITAL_PX = 34
CAPITAL_SHARE = 0.7                                            # Lilita One: a capital's height, as a share of the letter size
READ_BOARDS = """
const boxes = [...document.querySelectorAll('.popup-board, .popup-ribbon-word')].filter((element) => getComputedStyle(element).visibility === 'visible')
  .map((element) => { const range = document.createRange(); range.selectNodeContents(element); const box = range.getBoundingClientRect();
                      return {text: element.textContent, left: box.left, top: box.top, right: box.right, bottom: box.bottom, letterPx: parseFloat(getComputedStyle(element).fontSize)}; });
return {boxes, state: window.popupLifeState};
"""


@lru_cache(maxsize=None)
def _write_photo(width: int, height: int) -> str:
    """Give me the path of a plain picture of this size."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}x{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(120, 110, 100)).save(path)

    return str(path)


@lru_cache(maxsize=None)
def _write_figure() -> str:
    """Give me the path of a cut-out shape on a clear ground."""

    path = Path(tempfile.mkdtemp()) / "figure.png"
    figure = Image.new(mode="RGBA", size=(600, 800), color=(0, 0, 0, 0))
    figure.paste((90, 80, 70, 255), (100, 60, 500, 800))
    figure.save(path)

    return str(path)


def _make_frames(count: int) -> list[dict]:
    """Give me `count` events, cut-out people and whole photos in turn, each in another scenery."""

    return [{"id": f"event-{number}", "src": _write_figure() if number % 2 else _write_photo(1200, 1600), "year": 1950 + number, "caption": f"Place {number}",
             "scenery": SCENERY_LIST[number % len(SCENERY_LIST)]} for number in range(count)]


def _show(name: str, at: float = 0.0) -> dict:
    return {"action": "show", "targets": [name], "at": at}


def _is_in_safe_frame(box: dict) -> bool:
    return box["left"] >= SIDE_MARGIN - 1 and box["right"] <= 1080 - SIDE_MARGIN + 1 and box["bottom"] <= LOWEST_LINE + 10


def test_each_popup_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in POPUP_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))


def test_the_last_page_holds_a_life_of_any_number_of_events():
    """Integration: every event's card is whole in the frame, none covers another, and each year is readable inside the safe frame."""

    for count in range(2, 10):
        frame_list = _make_frames(count)
        event_list = [(1 if number < count / 2 else 2, _show(frame["id"], round((number % (count / 2)) / (count / 2), 3))) for number, frame in enumerate(frame_list)]
        event_list.append((3, {"action": "whole", "targets": [], "at": 0.0}))
        [found] = page_probe.probe([page_probe.make_case("popup_life", {"frames": frame_list}, event_list, READ_BOARDS, resolution=page_probe.TALL)])
        harness.check(f"{count} events: the page is drawn", found is not None)
        if found is None:
            continue
        card_list = found["state"]["cardList"]
        harness.check(f"{count} events: every card is whole in the frame",
                      len(card_list) == count and all(one["left"] >= 0 and one["top"] >= 0 and one["right"] <= 1080 and one["bottom"] <= 1920 for one in card_list), str(card_list)[:400])
        overlap_list = [(one["id"], other["id"]) for number, one in enumerate(card_list) for other in card_list[number + 1:]
                        if one["left"] < other["right"] and other["left"] < one["right"] and one["top"] < other["bottom"] and other["top"] < one["bottom"]]
        harness.check(f"{count} events: no card covers another", overlap_list == [], str(overlap_list))
        year_list = sorted(box["text"] for box in found["boxes"])
        harness.check(f"{count} events: every year stands on the page, and no caption", year_list == [str(frame["year"]) for frame in frame_list], str(year_list))
        harness.check(f"{count} events: every year is in the safe frame", all(_is_in_safe_frame(box) for box in found["boxes"]), str(found["boxes"])[:600])
        harness.check(f"{count} events: the years are tall enough to read on a phone",
                      all(box["letterPx"] * CAPITAL_SHARE >= LEAST_CAPITAL_PX - 0.5 for box in found["boxes"]), str([box["letterPx"] for box in found["boxes"]]))


def test_an_event_s_page_shows_the_person_its_year_and_its_caption():
    frame_list = _make_frames(len(SCENERY_LIST))
    case_list = [page_probe.make_case("popup_life", {"frames": frame_list}, [(1, _show("event-0")), (2, _show(frame["id"])), (2, {"action": "caption", "targets": [frame["id"]], "at": 0.3})],
                                      READ_BOARDS, time=5.9, resolution=page_probe.TALL) for frame in frame_list[1:]]
    for frame, found in zip(frame_list[1:], page_probe.probe(case_list)):
        name = f"{frame['scenery']}, {'a cut-out' if frame['src'].endswith('figure.png') else 'a whole photo'}"
        harness.check(f"{name}: its page is open", found is not None and found["state"]["visitedId"] == frame["id"], str(found)[:300])
        person = found["state"]["person"]
        harness.check(f"{name}: the person is whole in the frame", person["left"] >= 0 and person["right"] <= 1080 and person["top"] >= 0 and person["bottom"] <= 1920, str(person))
        harness.check(f"{name}: the year and the caption stand there", sorted(box["text"] for box in found["boxes"]) == sorted([str(frame["year"]), frame["caption"]]), str(found["boxes"]))
        harness.check(f"{name}: both are in the safe frame", all(_is_in_safe_frame(box) for box in found["boxes"]), str(found["boxes"]))


def test_a_year_waits_for_its_word():
    frame_list = _make_frames(3)
    [before, after] = page_probe.probe([page_probe.make_case("popup_life", {"frames": frame_list}, [(1, _show("event-0", 0.5))], READ_BOARDS, time=time, resolution=page_probe.TALL)
                                        for time in (1.2, 2.8)])
    harness.check("no year stands before the voice says it", before["boxes"] == [], str(before["boxes"]))
    harness.check("the year stands once it is said", [box["text"] for box in after["boxes"]] == ["1950"], str(after["boxes"]))


def test_a_quote_unfolds_under_the_photo():
    script = ("const lines = [...document.querySelectorAll('.strip > span')].map((one) => one.getBoundingClientRect());"
              "return {state: window.popupQuoteState, shown: D2V.listShownTexts().map((one) => one.id), top: Math.min(...lines.map((one) => one.top)), bottom: Math.max(...lines.map((one) => one.bottom)),"
              " left: Math.min(...lines.map((one) => one.left)), right: Math.max(...lines.map((one) => one.right))};")
    text_list = ["Be bold.", "I never learned to stand still, and I never wanted to.",
                 "I never learned to stand still, and I never wanted to, because the ones who stand still are the ones who are asked to leave when the music ends, and I love the music too much."]
    case_list = [page_probe.make_case("popup_quote", {"src": _write_photo(1200, 1600), "text": text}, [(1, {"action": "show", "targets": []})], script, resolution=page_probe.TALL) for text in text_list]
    for text, found in zip(text_list, page_probe.probe(case_list)):
        name = f"{len(text)} letters"
        harness.check(f"{name}: every fold is open at the end", found["state"]["openLineCount"] == len(found["state"]["lineList"]), str(found["state"]["lineList"]))
        harness.check(f"{name}: the words stand in a Short's safe frame", _is_in_safe_frame(found), str(found)[:300])
        harness.check(f"{name}: the scene check reads each line's letters, never the paper strip", found["shown"] == [f"quote-{number + 1}" for number in range(len(found["state"]["lineList"]))], str(found["shown"]))
        harness.check(f"{name}: the photo stands above them", found["state"]["photoBox"]["bottom"] <= found["top"], str(found)[:500])


def test_the_farewell_stands_the_sign_up_after_the_death_and_refuses_an_early_photo():
    data = {"src": _write_figure(), "name": "Ada Example", "born": 1931, "died": 2019, "place": "Lisbon", "photos": [{"id": "friend", "src": _write_photo(1200, 1400)}]}
    script = "return {state: window.popupFarewellState, shown: D2V.listShownTexts().map((one) => one.id)};"
    remember = (1, {"action": "remember", "targets": [], "at": 0.3})
    [start, end] = page_probe.probe([page_probe.make_case("popup_farewell", data, [remember, (3, _show("friend"))], script, time=time, resolution=page_probe.TALL) for time in (0.6, page_probe.LATE)])
    harness.check("no word stands before the death is told", start["shown"] == [] and not start["state"]["isSignUp"], str(start)[:300])
    harness.check("the name, the years and the place stand there at the end", end["shown"] == ["name", "years", "place"], str(end["shown"]))
    harness.check("the sign ends above the subtitles", end["state"]["sign"]["bottom"] <= LOWEST_LINE + 10, str(end["state"]["sign"]))
    harness.check("the further photo stands in the person's place", end["state"]["photo"] == "friend", str(end["state"])[:200])
    [early] = page_probe.probe_results([page_probe.make_case("popup_farewell", data, [remember, (1, _show("friend", 0.4))], script, resolution=page_probe.TALL)])
    harness.check("a photo shown while the scenery still folds is refused in words", "after the words of the death" in str(early.get("error")), str(early)[:300])


def test_every_role_gets_its_page_and_its_act():
    act_list = ["fly", "roll", "loop", "drive", "jump", "shake"]
    frame_list = [{"id": f"role-{act}", "src": _write_figure(), "scenery": SCENERY_LIST[number], "act": act} for number, act in enumerate(act_list)]
    case_list = [page_probe.make_case("popup_roles", {"frames": frame_list}, [(1, {"action": "run", "targets": [], "seconds": 6})], "return window.popupRolesState;", time=number + 0.95,
                                      resolution=page_probe.TALL) for number in range(len(act_list))]
    for act, found in zip(act_list, page_probe.probe(case_list)):
        harness.check(f"{act}: its page is open at its time", found["shownId"] == f"role-{act}", str(found)[:200])
        thing = found["thing"]
        harness.check(f"{act}: the thing is inside the frame", thing["left"] >= -60 and thing["right"] <= 1140 and thing["top"] >= 0 and thing["bottom"] <= 1920, str(thing))


def test_the_pulled_tab_and_the_ribbon_keep_off_the_side_edges():
    data = {"photos": [{"id": "face", "src": _write_figure()}, {"id": "stage", "src": _write_photo(1200, 1400), "caption": "Ada Example"}]}
    event_list = [(1, _show("face")), (2, _show("stage")), (3, {"action": "caption", "targets": ["stage"], "at": 0.0})]
    script = "const tab = document.getElementById('pull').getBoundingClientRect(); return {...window.popupPhotoState, tab: {left: tab.left, right: tab.right}};"
    [first, turned, late] = page_probe.probe([page_probe.make_case("popup_photo", data, event_list, script, time=time, resolution=page_probe.TALL) for time in (2.0, 5.0, page_probe.LATE)])
    harness.check("the first photo stands before the tab is pulled", first["photoId"] == "face" and first["words"] is None, str(first)[:300])
    harness.check("the tab turns the next photo up", turned["photoId"] == "stage" and turned["came"] == 1 and turned["words"] is None, str(turned)[:300])
    harness.check("the tab moved out", turned["tab"]["left"] > first["tab"]["left"] + 40, str([first["tab"], turned["tab"]]))
    harness.check("its word keeps off the edge a phone's player cuts off", late["tab"]["right"] <= 1080 - SIDE_MARGIN + 1, str(late["tab"]))
    harness.check("the ribbon stands in the safe frame", late["words"] is not None and _is_in_safe_frame(late["words"]), str(late["words"]))
