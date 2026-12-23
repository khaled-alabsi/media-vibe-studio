"""The `record_crate` web template, a singer's works as plain records in a crate: its contract and example hold together, and every tool
list knows it."""

from support import harness
from support import page_probe

import config
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "record_crate.html"
DATA = {"genre": "rock", "records": [{"id": "first", "title": "Bohemian Rhapsody", "year": 1975},
                                     {"id": "second", "title": "Somebody to Love", "year": 1976},
                                     {"id": "third", "title": "We Are the Champions", "year": 1977}]}
READ_SCRIPT = ("return {...window.recordCrateState, shownIdList: window.D2V.listShownTexts().map((shown) => shown.id), "
               "transforms: [...document.querySelectorAll('.sleeveBox')].map((box) => box.style.transform)};")


def _read_page(time: float) -> dict | None:
    """Open the page on three records pulled one after another, 4 seconds apart, seek to `time` and give me the page's state."""

    animation_list = [{"index": number, "start": 4.0 * (number - 1), "end": 4.0 * number} for number in (1, 2, 3)]
    spec = {"template": "record_crate", "header": "Songs", "web_data": DATA,
            "animations": [{"animation": number, "events": [{"action": "pull", "targets": [record["id"]], "at": 0.0}]}
                           for number, record in enumerate(DATA["records"], start=1)]}
    plan = ScenePlanRequest(template="record_crate", cast_dict={}, on_screen_dict={}, resource_dir=config.PLAYBOOK_ROOT)
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s03-songs", "duration": 12.4, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the songs scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{READ_SCRIPT}}}"}])[0]


def test_the_record_crate_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["record_crate"]
    report = ValidationReport(subject="record_crate")
    web_template_contract_service.check_scene(template="record_crate", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's one action is pull", sorted(contract.actions) == ["pull"], str(sorted(contract.actions)))
    harness.check("the page has a branch for pull", '"pull"' in PAGE.read_text(encoding="utf-8"))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("record_crate is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "record_crate" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("record_crate is offered in a tall video", "record_crate" in config.settings.render.tall_templates)
    harness.check("the tool index names record_crate", "- `record_crate`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_the_words_of_sleeves_still_in_the_crate_are_hidden_so_they_never_count_as_words_on_screen_defect():
    # Defect: the titles and years of the sleeves still standing in the crate, drawn behind its planks, counted as words on screen, and
    # the scene check refused the scene for words cut by the frame and over each other. Fix: a sleeve shows its words only while it is up.
    state = _read_page(time=1.5)
    harness.check("the first record stands pulled up", state["up"]["first"] == 1, str(state["up"]))
    harness.check("the two records still in the crate are down", state["up"]["second"] == 0 and state["up"]["third"] == 0, str(state["up"]))
    sleeve_id_list = [text_id for text_id in state["shownIdList"] if text_id.startswith("sleeve:")]
    harness.check("the words the scene check reads are the pulled sleeve's only", sleeve_id_list == ["sleeve:first"], str(state["shownIdList"]))


CRATE_SCRIPT = """
const rect = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, top: box.top, right: box.right, bottom: box.bottom}; };
return {sleeves: [...document.querySelectorAll(".sleeve")].map((sleeve) => ({...rect(sleeve), colour: getComputedStyle(sleeve).backgroundColor})),
        titles: [...document.querySelectorAll(".sleeve .title")].map((title) => ({...rect(title), wide: title.scrollWidth, room: title.clientWidth}))};
"""


def _read_crate(record_list: list[dict]) -> dict | None:
    """Pull the first of `record_list` out of the crate in a wide frame, and give me where its sleeves and titles stand."""

    case = page_probe.make_case(template="record_crate", data={"genre": "rock", "records": record_list},
                                event_list=[(1, {"action": "pull", "targets": [record_list[0]["id"]]})], script=CRATE_SCRIPT, time=2.5,
                                resolution=page_probe.WIDE)

    return page_probe.probe([case])[0]


def test_a_wide_frame_shows_the_pulled_sleeve_whole_and_the_next_one_in_the_crate_defect():
    # Defect: in a wide video one sleeve filled the picture, with no crate and no other record. Fix: a wide frame has a layout of its own.
    pulled, waiting = _read_crate(record_list=DATA["records"])["sleeves"][:2]
    height = page_probe.WIDE[1]
    harness.check("the pulled sleeve stands whole in the frame", pulled["top"] >= 0 and pulled["bottom"] <= height, str(pulled))
    harness.check("the top of the next sleeve is seen under it", pulled["bottom"] < waiting["top"] < height, f"{pulled} / {waiting}")


def test_a_sleeve_keeps_its_named_colour_at_any_place_and_a_long_word_fits_it_defect():
    # Defect: a record moved in the list changed the colour of its sleeve, and one long word ran off the sleeve.
    # Fix: a record holds its colour by name, and the letters shrink until the longest word fits.
    green = {"id": "green", "title": "Donaudampfschifffahrt", "year": 1980, "colour": "green"}
    first = _read_crate(record_list=[green, *DATA["records"][:2]])
    last = _read_crate(record_list=[*DATA["records"][:2], green])
    harness.check("the sleeve is green at the front", first["sleeves"][0]["colour"] == page_probe.rgb("#0f8a5f"), str(first["sleeves"]))
    harness.check("the sleeve is green at the back", last["sleeves"][2]["colour"] == page_probe.rgb("#0f8a5f"), str(last["sleeves"]))
    title, sleeve = first["titles"][0], first["sleeves"][0]
    harness.check("the long word ends on its sleeve", title["wide"] <= title["room"] + 1 and title["right"] <= sleeve["right"] + 1, f"{title} / {sleeve}")


def test_a_pulled_sleeve_keeps_moving_while_it_stands_so_a_long_line_never_sits_over_a_still_picture_defect():
    # Defect: a pulled sleeve stood still until the next pull, and a draft held one record unchanged for 16 seconds under
    # one long line. Fix: while it stands, the sleeve comes slowly closer and turns its tilt, until the next pull.
    early, late = _read_page(time=1.2)["transforms"], _read_page(time=3.8)["transforms"]
    harness.check("the standing sleeve moved between two moments of its stand", early[0] != late[0], f"{early[0]} / {late[0]}")
    harness.check("the sleeves in the crate did not move", early[1:] == late[1:], f"{early[1:]} / {late[1:]}")
