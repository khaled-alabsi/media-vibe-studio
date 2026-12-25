"""The `tour_photos` web template, a singer's life photo after photo with a backstage pass for the year and the place: its contract and
example hold together, and every tool list knows it."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service
from validators import scene_validator

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "tour_photos.html"
DATA = {"genre": "rock", "stops": [
    {"id": "born", "src": "resource:one.png", "year": 1946, "place": "Lisbon", "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}},
    {"id": "band", "src": "resource:two.png", "year": 1970, "place": "London", "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}}]}
READ_SCRIPT = ("return {...window.tourPhotosState, passVisibility: document.getElementById('pass').style.visibility, "
               "layout: await window.D2V.measureLayout()};")


@lru_cache(maxsize=None)
def _write_photos() -> Path:
    """Give me a folder that holds two tall photos, `one.png` and `two.png`."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1200, 1800), color=(120, 90, 160)).save(folder / "one.png")
    Image.new(mode="RGB", size=(1200, 1800), color=(40, 60, 90)).save(folder / "two.png")

    return folder


def _read_pages(time_list: list[float],
                first_sentence_end: float = 8.0,
                second_sentence_start: float = 8.0) -> list[dict | None]:

    """Open the page on two stops, 8 seconds each unless told otherwise, seek to each of `time_list` and give me the page's state at each."""

    animation_list = [{"index": 1, "start": 0.0, "end": first_sentence_end}, {"index": 2, "start": second_sentence_start, "end": 16.0}]
    spec = {"template": "tour_photos", "header": "Life", "web_data": DATA,
            "animations": [{"animation": 1, "events": [{"action": "stop", "targets": ["born"], "at": 0.0}]},
                           {"animation": 2, "events": [{"action": "stop", "targets": ["band"], "at": 0.0}]}]}
    plan = ScenePlanRequest(template="tour_photos", cast_dict={}, on_screen_dict={}, resource_dir=_write_photos())
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s02-life", "duration": 16.4, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the life scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{READ_SCRIPT}}}"} for time in time_list])


TWO_PEOPLE_DATA = {"genre": "rock", "stops": [
    {"id": "pair", "src": "resource:pair.png", "year": 1985, "place": "London", "from": {"x": 0.3, "y": 0.4}, "to": {"x": 0.4, "y": 0.5}},
    {"id": "after", "src": "resource:after.png", "year": 1986, "place": "Munich", "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}}]}
TWO_FACE_LIST = [{"x": 0.10, "y": 0.20, "w": 0.10, "h": 0.15},     # the larger face, on the left
                 {"x": 0.72, "y": 0.25, "w": 0.06, "h": 0.09}]     # a smaller one, far right


AIMED_DATA = {"genre": "country", "stops": [
    {"id": "pair", "src": "resource:pair.png", "year": 1966, "place": "Georgia", "from": {"x": 0.25, "y": 0.3}, "to": {"x": 0.3, "y": 0.35}},
    {"id": "after", "src": "resource:after.png", "year": 1967, "place": "Nashville", "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}}]}
AIMED_FACE_LIST = [{"x": 0.62, "y": 0.30, "w": 0.08, "h": 0.12},   # the larger face, far right: the husband
                   {"x": 0.20, "y": 0.25, "w": 0.06, "h": 0.09}]   # a smaller face, on the left, where the camera is aimed: the singer


def _read_two_people_pages(time_list: list[float],
                           data: dict = TWO_PEOPLE_DATA,
                           face_list: list[dict] = TWO_FACE_LIST) -> list[dict | None]:
    """Open the page on one stop of a wide photo of two people with the faces `face_list`, and give me its state."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(2400, 1600), color=(120, 90, 160)).save(folder / "pair.png")
    Image.new(mode="RGB", size=(1200, 1800), color=(40, 60, 90)).save(folder / "after.png")
    spec = {"template": "tour_photos", "header": "Life", "web_data": data,
            "animations": [{"animation": 1, "events": [{"action": "stop", "targets": ["pair"], "at": 0.0}]},
                           {"animation": 2, "events": [{"action": "stop", "targets": ["after"], "at": 0.0}]}]}
    plan = ScenePlanRequest(template="tour_photos", cast_dict={}, on_screen_dict={}, resource_dir=folder)
    animation_list = [{"index": 1, "start": 0.0, "end": 8.0}, {"index": 2, "start": 8.0, "end": 16.0}]
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s02-life", "duration": 16.4, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the scene of two people compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    # the faces as the program's face search hands them to the page (a plain test picture holds none it could find)
    timeline["data"]["photo_faces"] = [{"src": timeline["data"]["stops"][0]["src"], "faces": face_list}]
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{READ_SCRIPT}}}"} for time in time_list])


def test_a_face_of_a_photo_of_two_people_is_never_cut_by_the_frame_defect():
    # Defect: a singer video's life scene filled the tall frame from a wide photo of two people, and its camera stopped
    # with a face cut at the frame's edge; the owner: "I only want to see the nose of someone ... then zoom to his lips".
    # Fix: the page reads the faces the program found and holds the camera so every face it shows stays whole.
    time_list = [0.5, 2.0, 4.0, 6.0, 7.9]                      # the pair's stop, before the move to the next photo at 8 s
    for time, result in zip(time_list, _read_two_people_pages(time_list=time_list)):
        photo = result["photo"]
        frame = result["frame"]
        for number, face in enumerate(TWO_FACE_LIST):
            left = photo["left"] + face["x"] * photo["width"]
            right = photo["left"] + (face["x"] + face["w"]) * photo["width"]
            top = photo["top"] + face["y"] * photo["height"]
            bottom = photo["top"] + (face["y"] + face["h"]) * photo["height"]
            is_whole = left >= 0 and right <= frame["width"] and top >= 0 and bottom <= frame["height"]
            is_out = right <= 0 or left >= frame["width"] or bottom <= 0 or top >= frame["height"]
            harness.check(f"at {time} s face {number + 1} is whole in the frame or wholly out of it", is_whole or is_out,
                          f"face from {left:.0f} to {right:.0f} px across, {top:.0f} to {bottom:.0f} px down, frame {frame}")
            if number == 0:
                harness.check(f"at {time} s the larger face is whole in the frame", is_whole, f"face from {left:.0f} to {right:.0f} px across")


def test_the_face_the_camera_is_aimed_at_stays_whole_though_another_face_of_the_photo_is_larger_defect():
    # Defect: a singer Short's life scene aimed its camera at the singer on a photo of her with her husband, and the camera
    # showed only him for the whole stop, since the page kept the photo's largest face and left hers out.
    # Fix: the page keeps the face nearest the point the plan aims the camera at, so the plan decides whose face is shown.
    time_list = [0.5, 4.0, 7.9]
    for time, result in zip(time_list, _read_two_people_pages(time_list=time_list, data=AIMED_DATA, face_list=AIMED_FACE_LIST)):
        photo = result["photo"]
        frame = result["frame"]
        face = AIMED_FACE_LIST[1]
        left = photo["left"] + face["x"] * photo["width"]
        right = photo["left"] + (face["x"] + face["w"]) * photo["width"]
        top = photo["top"] + face["y"] * photo["height"]
        bottom = photo["top"] + (face["y"] + face["h"]) * photo["height"]
        is_whole = left >= 0 and right <= frame["width"] and top >= 0 and bottom <= frame["height"]
        harness.check(f"at {time} s the face the camera is aimed at is whole in the frame", is_whole,
                      f"face from {left:.0f} to {right:.0f} px across, {top:.0f} to {bottom:.0f} px down, frame {frame}")


CROWD_DATA = {"genre": "pop", "stops": [
    {"id": "pair", "src": "resource:pair.png", "year": 1964, "place": "New York", "from": {"x": 0.68, "y": 0.45}, "to": {"x": 0.72, "y": 0.45}},
    {"id": "after", "src": "resource:after.png", "year": 1965, "place": "London", "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}}]}
CROWD_FACE_LIST = [{"x": x, "y": y, "w": w, "h": h} for x, y, w, h in [      # the faces found on a wide airport crowd photo
    (0.29, 0.34, 0.07, 0.13), (0.58, 0.35, 0.07, 0.12), (0.06, 0.28, 0.06, 0.12), (0.07, 0.38, 0.07, 0.12),
    (0.73, 0.46, 0.06, 0.11), (0.03, 0.18, 0.06, 0.10), (0.26, 0.17, 0.05, 0.10), (0.11, 0.16, 0.05, 0.09),
    (0.73, 0.23, 0.05, 0.09), (0.83, 0.11, 0.05, 0.08), (0.66, 0.17, 0.04, 0.08), (0.89, 0.22, 0.04, 0.08),
    (0.56, 0.16, 0.04, 0.08), (0.49, 0.10, 0.04, 0.07), (0.70, 0.06, 0.03, 0.06)]]


NO_YEAR_DATA = {"genre": "pop", "stops": [
    {"id": "pair", "src": "resource:pair.png", "year": 1962, "place": "", "from": {"x": 0.3, "y": 0.4}, "to": {"x": 0.4, "y": 0.5}},
    {"id": "after", "src": "resource:after.png", "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}}]}


def test_a_photo_whose_sentence_says_no_year_gets_no_pass_defect():
    # Defect: every stop had to carry a year, so a photo whose sentence said none got a pass with a year the voice never
    # said ("1958" over "At nineteen he wanted to record his own songs").
    # Fix: a stop may leave its year out, and no pass drops in over that photo.
    with_year, without_year = _read_two_people_pages(time_list=[1.5, 10.0], data=NO_YEAR_DATA, face_list=TWO_FACE_LIST)
    harness.check("the photo with a year shows its pass", with_year["passVisibility"] == "visible", str(with_year["passVisibility"]))
    harness.check("the photo with no year shows no pass", without_year["passVisibility"] == "hidden", str(without_year["passVisibility"]))
    harness.check("the second photo is on screen then", without_year["stopNumber"] == 2, str(without_year["stopNumber"]))


def test_a_crowd_photo_whose_faces_leave_no_place_with_full_room_is_drawn_with_less_room_defect():
    # Defect: a singer Short's stop on a wide crowd photo (15 faces) stopped the whole scene with "Cannot read properties of
    # null (reading 'part')", since no camera place kept every face whole, with its room for hair and chin, or wholly out.
    # Fix: the page narrows the room round every face step by step until a place exists, and refuses by name when none does.
    time_list = [0.5, 4.0, 7.9]
    for time, result in zip(time_list, _read_two_people_pages(time_list=time_list, data=CROWD_DATA, face_list=CROWD_FACE_LIST)):
        harness.check(f"at {time} s the crowd photo's stop draws", result is not None and "photo" in result, str(result)[:300])
        photo = result["photo"]
        frame = result["frame"]
        for number, face in enumerate(CROWD_FACE_LIST):
            left = photo["left"] + face["x"] * photo["width"]
            right = photo["left"] + (face["x"] + face["w"]) * photo["width"]
            is_whole = left >= 0 and right <= frame["width"]
            is_out = right <= 0 or left >= frame["width"]
            harness.check(f"at {time} s crowd face {number + 1} is whole across the frame or wholly out of it", is_whole or is_out,
                          f"face from {left:.0f} to {right:.0f} px across, frame {frame}")


FACE_UNDER_PASS_DATA = {"genre": "pop", "stops": [
    {"id": "pair", "src": "resource:pair.png", "year": 1961, "from": {"x": 0.3, "y": 0.5}, "to": {"x": 0.3, "y": 0.5}},
    {"id": "after", "src": "resource:after.png", "from": {"x": 0.5, "y": 0.4}, "to": {"x": 0.5, "y": 0.5}}]}
FACE_UNDER_PASS_LIST = [{"x": 0.16, "y": 0.03, "w": 0.06, "h": 0.09}]      # a tall man's face at the photo's top, on the left


def test_the_pass_never_hangs_over_a_face_defect():
    # Defect: a singer Short's life scene hung the pass with "1961" over the singer's own face, since the pass always fell in
    # at the same place near the left edge; the owner: "Never write on people's faces".
    # Fix: the page moves the pass along the top edge to the first place where it covers no face while it hangs.
    time_list = [1.0, 2.0, 3.0]
    for time, result in zip(time_list, _read_two_people_pages(time_list=time_list, data=FACE_UNDER_PASS_DATA, face_list=FACE_UNDER_PASS_LIST)):
        photo = result["photo"]
        hanging = result["pass"]
        face = FACE_UNDER_PASS_LIST[0]
        left = photo["left"] + face["x"] * photo["width"]
        right = left + face["w"] * photo["width"]
        top = photo["top"] + face["y"] * photo["height"]
        is_clear = hanging["left"] >= right or hanging["left"] + hanging["width"] <= left or hanging["height"] <= top
        harness.check(f"at {time} s the pass hangs in the frame", hanging["inShare"] > 0 and hanging["left"] >= 120
                      and hanging["left"] + hanging["width"] <= result["frame"]["width"] - 120, str(hanging))
        harness.check(f"at {time} s the pass covers no part of the face", is_clear,
                      f"face from {left:.0f} to {right:.0f} px across and from {top:.0f} px down, pass {hanging}")


def test_the_tour_photos_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["tour_photos"]
    report = ValidationReport(subject="tour_photos")
    web_template_contract_service.check_scene(template="tour_photos", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's one action is stop", sorted(contract.actions) == ["stop"], str(sorted(contract.actions)))
    harness.check("the page has a branch for stop", '"stop"' in PAGE.read_text(encoding="utf-8"))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("tour_photos is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "tour_photos" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("tour_photos is offered in a tall video", "tour_photos" in config.settings.render.tall_templates)
    harness.check("the tool index names tour_photos", "- `tour_photos`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_a_pass_pulled_up_out_of_the_frame_is_hidden_so_its_words_never_count_outside_the_picture_defect():
    # Defect: the pass's year and place stayed visible above the frame once pulled up, and the scene check refused the
    # scene for words shown outside the picture. Fix: the page hides the pass whenever it is wholly out of the frame.
    hanging, pulled_up = _read_pages(time_list=[2.0, 7.0])
    harness.check("while it hangs in the frame the pass is visible", hanging["pass"]["inShare"] > 0 and hanging["passVisibility"] == "visible",
                  f"{hanging['pass']}, {hanging['passVisibility']}")
    harness.check("once pulled up out of the frame the pass is hidden", pulled_up["pass"]["inShare"] == 0 and pulled_up["passVisibility"] == "hidden",
                  f"{pulled_up['pass']}, {pulled_up['passVisibility']}")


def test_the_words_of_a_hanging_pass_start_below_the_frame_edge_so_the_scene_check_reads_them_inside_defect():
    # Defect: the scene check refused a singer's life scene ("'1966Georgia' is cut by the frame edge") whenever its
    # layout moment caught a pass, since the page measured the pass with its strap, which hangs from the frame's top edge.
    # Fix: the page measures only the pass's card, where its year and place are written.
    hanging = _read_pages(time_list=[2.0])[0]
    pass_box_list = [text["box"] for text in hanging["layout"]["texts"] if text["id"] == "pass"]
    harness.check("the hanging pass is measured once", len(pass_box_list) == 1, str(hanging["layout"]["texts"]))
    harness.check("its words start below the frame's top edge", pass_box_list[0][1] >= scene_validator.FRAME_MARGIN_PX,
                  str(pass_box_list))


def test_a_pass_is_never_on_its_way_up_while_a_sentence_ends_defect():
    # Defect: a singer's life scene was refused ("'1984Michael Jackson' is cut by the frame edge") when a sentence ended in the
    # 0.3 s in which the pass is pulled up, since the scene check looks at the picture 0.1 s before each sentence's end.
    # Fix: the pass hangs on until that sentence has ended, or is gone before its end when the next photo comes at once.
    check_time = 3.35
    held = _read_pages(time_list=[check_time, 4.0], first_sentence_end=3.45)
    harness.check("the pass still hangs whole as the sentence ends", held[0]["pass"]["inShare"] == 1, str(held[0]["pass"]))
    harness.check("it is pulled up after the sentence", held[1]["passVisibility"] == "hidden", str(held[1]["pass"]))
    gone = _read_pages(time_list=[2.0, check_time], first_sentence_end=3.45, second_sentence_start=3.5)
    harness.check("a pass whose photo leaves at once hangs before that", gone[0]["pass"]["inShare"] == 1, str(gone[0]["pass"]))
    harness.check("and is gone before the sentence ends", gone[1]["passVisibility"] == "hidden", str(gone[1]["pass"]))
