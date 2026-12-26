"""The night train look's web templates (`train_roles`, `train_photo`, `train_life`, `train_quote`, `train_farewell`), read off the drawn
pages: a station's signs stand inside the frame, no train rides between two photos of a journey, the words of a quote stand on the ticket,
and the farewell's name stands in the dark. The contract cases need no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from models.validation_report import ValidationReport
from services import web_template_contract_service

TRAIN_TOOL_LIST = ["train_roles", "train_photo", "train_life", "train_quote", "train_farewell"]
SIDE_MARGIN = 120                                              # what a phone's player cuts off each side of a tall video (constitution rule 8)
LOWEST_LINE = 1500                                             # and the subtitles' and buttons' room starts here
FILM_FOLDER = config.PLAYBOOK_ROOT / "assets" / "night-train"


@lru_cache(maxsize=None)
def _write_photo(width: int, height: int) -> str:
    """Give me the path of a plain picture of this size."""

    path = Path(tempfile.mkdtemp()) / f"photo-{width}x{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(120, 110, 100)).save(path)

    return str(path)


@lru_cache(maxsize=None)
def _write_thing() -> str:
    """Give me the path of a small thing on a clear ground."""

    path = Path(tempfile.mkdtemp()) / "thing.png"
    thing = Image.new(mode="RGBA", size=(400, 400), color=(0, 0, 0, 0))
    thing.paste((220, 170, 60, 255), (100, 100, 300, 300))
    thing.save(path)

    return str(path)


def _show(name: str, at: float = 0.0) -> dict:
    return {"action": "show", "targets": [name], "at": at}


def _caption(name: str, at: float = 0.0) -> dict:
    return {"action": "caption", "targets": [name], "at": at}


def test_each_train_contract_and_its_example_hold_together():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    for tool in TRAIN_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))


def test_every_film_the_train_pages_open_is_in_the_program():
    name_list = ["tunnel", "carriage", "front"]
    missing_list = [name for name in name_list if not (FILM_FOLDER / f"{name}.mp4").is_file()]
    harness.check("the tunnel and the carriage each have their film", missing_list == [], str(missing_list))


def test_no_train_rides_between_the_photos_of_a_journey_defect():
    # Defect: the train was seen riding through a new country before each photo, and the viewer asked what it means there.
    # Fix: a journey's photos follow each other directly in the light of the next lamp; the train rides once in a video, at the death.
    frame_list = [{"id": "start", "src": _write_photo(1200, 2000), "year": 1958, "caption": "Lisbon"}, {"id": "later", "src": _write_photo(1200, 1900), "year": 1972, "caption": "Rome"}]
    event_list = [(1, _show("start")), (1, _caption("start", 0.2)), (3, _show("later", 0.5))]
    script = "return window.trainLifeState;"
    [found] = page_probe.probe([page_probe.make_case("train_life", {"frames": frame_list}, event_list, script, resolution=page_probe.TALL)])
    later_start = found["stopList"][1]["start"]
    [before, coming] = page_probe.probe([page_probe.make_case("train_life", {"frames": frame_list}, event_list, script, time=later_start + shift, resolution=page_probe.TALL)
                                         for shift in (-1.0, 0.3)])
    harness.check("the photo before stands there until the next one comes", before["frameId"] == "start" and before["signList"] != [], str(before)[:300])
    harness.check("the next photo comes over it", coming["frameId"] == "later" and coming["under"] == "start", str(coming)[:300])
    ride_data = {"frames": [frame_list[0], {**frame_list[1], "ride": "river"}]}
    report = ValidationReport(subject="train_life")
    web_template_contract_service.check_scene(template="train_life", scene_data=ride_data, events=[{"animation": 1, **_show("start")}, {"animation": 3, **_show("later", 0.5)}], report=report)
    harness.check("a plan that asks for a ride between two photos is refused", not report.ok, str(report.as_dict()))


def test_the_signs_of_a_station_stand_inside_the_frame():
    frame_list = [{"id": f"event-{number}", "src": _write_photo(1200, 2000), "year": 1950 + number, "caption": "Stratford upon Avon"} for number in range(2)]
    event_list = [(1, _show("event-0")), (1, _caption("event-0", 0.3)), (3, _show("event-1")), (3, _caption("event-1", 0.3))]
    [found] = page_probe.probe([page_probe.make_case("train_life", {"frames": frame_list}, event_list, "return window.trainLifeState;", resolution=page_probe.TALL)])
    sign_list = found["signList"]
    harness.check("the last station's year and place both stand there", [sign["text"] for sign in sign_list] == ["1951", "Stratford upon Avon"], str(sign_list))
    harness.check("they stand inside the side margins and above the subtitles",
                  all(sign["left"] >= SIDE_MARGIN - 1 and sign["right"] <= 1080 - SIDE_MARGIN + 1 and sign["bottom"] <= LOWEST_LINE + 10 for sign in sign_list), str(sign_list))


def test_the_words_of_a_quote_stand_on_the_ticket():
    script = "return window.trainQuoteState;"
    text_list = ["Be bold.", "I never learned to stand still, and I never wanted to.",
                 "I never learned to stand still, and I never wanted to, because the ones who stand still are the ones who are asked to leave when the music ends, and I love the music too much."]
    photo = _write_photo(1200, 2000)
    case_list = [page_probe.make_case("train_quote", {"src": photo, "text": text}, [(1, {"action": "show", "targets": []})], script, resolution=page_probe.TALL) for text in text_list]
    for text, found in zip(text_list, page_probe.probe(case_list)):
        name = f"{len(text)} letters"
        harness.check(f"{name}: every word is on a line", " ".join(found["lineList"]).strip("“”") == text, str(found["lineList"]))
        ticket = found["ticket"]
        harness.check(f"{name}: the ticket is whole in the frame", ticket["left"] >= 0 and ticket["right"] <= 1080 and ticket["bottom"] <= LOWEST_LINE + 30, str(ticket))
        harness.check(f"{name}: the ticket is up and punched at the end", found["slid"] == 1 and found["isPunched"], str(found)[:200])


def test_the_farewell_puts_the_lamps_out_and_the_name_in_the_dark():
    data = {"src": _write_photo(1200, 2000), "name": "Ada Example", "born": 1931, "died": 2019, "place": "Lisbon", "photos": [{"id": "friend", "src": _write_photo(1200, 1400)}]}
    script = "return {state: window.trainFarewellState, shown: D2V.listShownTexts().map((one) => one.id)};"
    remember = (1, {"action": "remember", "targets": [], "at": 0.0})
    [start, end] = page_probe.probe([page_probe.make_case("train_farewell", data, [remember, (3, _show("friend"))], script, time=time, resolution=page_probe.TALL)
                                     for time in (0.5, page_probe.LATE)])
    harness.check("the train goes into the tunnel first, with no word on it", start["state"]["rideName"] == "tunnel" and start["shown"] == [], str(start)[:300])
    harness.check("every lamp is out at the end", end["state"]["lampList"] == [0, 0, 0], str(end["state"]["lampList"]))
    harness.check("the name, the years and the place stand there", end["shown"] == ["name", "years", "place"], str(end["shown"]))
    words = end["state"]["wordsBox"]
    harness.check("the words end above the subtitles", words["top"] + words["height"] <= LOWEST_LINE + 10, str(words))
    harness.check("the further photo came", end["state"]["photo"] == "friend", str(end["state"])[:200])


def test_a_friend_shown_after_the_death_stands_over_the_friend_s_own_name_defect():
    # Defect: the dead person's name and year stayed under the face of a friend shown after the death, so a viewer took the friend for the
    # one who died. Fix: a further photo of somebody else carries that person's name, which stands there alone while the photo does.
    photo_list = [{"id": "friend", "src": _write_photo(1200, 1400), "name": "Bo Friend"}, {"id": "stage", "src": _write_photo(1200, 1500)}]
    data = {"src": _write_photo(1200, 2000), "name": "Ada Example", "died": 2019, "photos": photo_list}
    event_list = [(1, {"action": "remember", "targets": [], "at": 0.0, "seconds": 1.2}), (2, _show("friend", 0.4)), (3, _show("stage", 0.3))]
    script = "return {photo: window.trainFarewellState.photo, shown: D2V.listShownTexts().map((one) => one.id)};"
    time_list = [6.2, page_probe.LATE]                         # two seconds after the friend came, and once the last photo stands
    [friend, later] = page_probe.probe([page_probe.make_case("train_farewell", data, event_list, script, time=time, resolution=page_probe.TALL) for time in time_list])
    harness.check("the friend stands over the friend's name alone", friend == {"photo": "friend", "shown": ["name:friend"]}, str(friend))
    harness.check("the name and the year come back with the next photo", later == {"photo": "stage", "shown": ["name", "years"]}, str(later))


def test_the_roles_stop_with_the_last_window_in_the_middle():
    for count in (4, 8):
        frame_list = [{"id": f"role-{number}", "src": _write_thing()} for number in range(count)]
        [found] = page_probe.probe([page_probe.make_case("train_roles", {"frames": frame_list}, [(1, {"action": "run", "targets": [], "seconds": 4})], "return window.trainRolesState;",
                                                         resolution=page_probe.TALL)])
        box = found["thingList"][-1]["box"]
        harness.check(f"{count} roles: the train stands at the end", found["isStanding"], str(found)[:300])
        harness.check(f"{count} roles: the best known one stands in the middle of the frame", box is not None and abs(box["left"] + box["width"] / 2 - 540) < 60, str(box))
