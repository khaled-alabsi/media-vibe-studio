"""The `gold_disc_wall` web template, a singer's works as a wall of real gold record awards: its contract and example
hold together, every tool list knows it, and its page shows only the plates it has named, close, for any number of
works."""

from support import harness
from support import page_probe

import config
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "gold_disc_wall.html"
DATA = {"genre": "rock", "artist": "Queen",
        "records": [{"id": "killer", "title": "Killer Queen", "year": 1974},
                    {"id": "rhapsody", "title": "Bohemian Rhapsody", "year": 1975},
                    {"id": "somebody", "title": "Somebody to Love", "year": 1976},
                    {"id": "champions", "title": "We Are the Champions", "year": 1977},
                    {"id": "dontstop", "title": "Don't Stop Me Now", "year": 1978}]}
ANIMATION_SECONDS = 3.5
SCENE_SECONDS = 21.0
# the plates' words the scene check reads (the test's own scene title is left out)
READ_SCRIPT = ("return {...window.goldDiscWallState, shownIdList: window.D2V.listShownTexts().map((shown) => shown.id)"
               ".filter((id) => id.startsWith('plate:'))};")


def _read_page(time: float,
               data: dict = DATA,
               script: str = READ_SCRIPT) -> dict | None:
    """Open the page on its works named one after another, 3.5 seconds apart, seek to `time` and give me its state."""

    record_count = len(data["records"])
    animation_list = [{"index": number, "start": ANIMATION_SECONDS * (number - 1),
                       "end": SCENE_SECONDS if number == record_count else ANIMATION_SECONDS * number}
                      for number in range(1, record_count + 1)]
    spec = {"template": "gold_disc_wall", "header": "Songs", "web_data": data,
            "animations": [{"animation": number, "events": [{"action": "award", "targets": [record["id"]], "at": 0.0}]}
                           for number, record in enumerate(data["records"], start=1)]}
    plan = ScenePlanRequest(template="gold_disc_wall", cast_dict={}, on_screen_dict={}, resource_dir=config.PLAYBOOK_ROOT)
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s03-songs", "duration": SCENE_SECONDS, "animations": animation_list},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the songs scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()

    return page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                              "expression": f"async () => {{{script}}}"}])[0]


def test_the_gold_disc_wall_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["gold_disc_wall"]
    report = ValidationReport(subject="gold_disc_wall")
    web_template_contract_service.check_scene(template="gold_disc_wall", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's one action is award", sorted(contract.actions) == ["award"], str(sorted(contract.actions)))
    harness.check("the page has a branch for award", '"award"' in PAGE.read_text(encoding="utf-8"))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("gold_disc_wall is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "gold_disc_wall" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("gold_disc_wall is offered in a tall video", "gold_disc_wall" in config.settings.render.tall_templates)
    harness.check("the tool index names gold_disc_wall", "- `gold_disc_wall`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_only_a_certified_work_hangs_as_a_gold_or_platinum_record_defect():
    # The defect: every work on the wall hung as a gold record award, whatever it had earned, so a song with no gold record
    # looked like one; the owner: "if it's got no reward, you should just show it as a normal ... CD player or a tape".
    # The fix draws a work as a gold or a platinum record only when its `certified` says so, and as a plain black record
    # otherwise.
    data = {"genre": "country", "artist": "Example Singer",
            "records": [{"id": "golden", "title": "Golden Song", "year": 1974, "certified": "gold"},
                        {"id": "silver", "title": "Silver Song", "year": 1977, "certified": "platinum"},
                        {"id": "plain", "title": "Plain Song", "year": 1980}]}
    script = ("return Object.fromEntries([...document.querySelectorAll('.disc')]"
              ".map((disc) => [disc.dataset.certified, getComputedStyle(disc).filter]));")
    contract = web_template_contract_service.load_web_template_contracts()["gold_disc_wall"]
    report = ValidationReport(subject="gold_disc_wall")

    filter_by_kind = _read_page(time=12.0, data=data, script=script)
    web_template_contract_service.check_scene(template="gold_disc_wall", scene_data=data, events=contract.example["events"][:0],
                                              report=report)

    harness.check("the contract takes a certification per work", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("every work's disc says its certification", sorted(filter_by_kind or {}) == ["gold", "none", "platinum"],
                  str(filter_by_kind))
    harness.check("a gold record keeps its gold colour", "grayscale" not in (filter_by_kind or {}).get("gold", "grayscale"),
                  str(filter_by_kind))
    harness.check("a platinum record is drawn without colour", "grayscale(1)" in (filter_by_kind or {}).get("platinum", ""),
                  str(filter_by_kind))
    harness.check("a work with no certification is a plain dark record", "grayscale(1)" in (filter_by_kind or {}).get("none", "")
                  and "brightness(0.2" in (filter_by_kind or {}).get("none", ""), str(filter_by_kind))


def test_the_words_on_screen_are_the_named_works_plate_only_and_the_camera_is_close_on_it():
    # The scene check reads every word the page registers; plates not yet named, and plates the close camera cuts or
    # leaves out of the frame, must not count as words on screen.
    state = _read_page(time=1.6)   # the plate is engraved; the camera rests on it until it glides on at 1.9 s
    harness.check("only the first work is lit", state["lit"]["killer"] == 1 and state["lit"]["rhapsody"] == 0, str(state["lit"]))
    harness.check("the words the scene check reads are the first plate's only", state["shownIdList"] == ["plate:killer"], str(state["shownIdList"]))
    harness.check("the camera is close on the award, larger than the wall's own size", state["camera"]["zoom"] > 1, str(state["camera"]))


LATE_LAST_SONG = {"duration": 12.05, "animations": [{"index": 1, "start": 0.0, "end": 4.88}, {"index": 2, "start": 5.78, "end": 10.25}],
                  "award_at": [0.4, 0.5]}   # a singer Short's wall: the second song named at 8.0 s, the scene's end at 12.05 s


def test_a_wall_whose_last_song_comes_late_still_zooms_out_to_the_whole_wall_defect():
    # Defect: a two-record wall whose last song was named 4 s before the scene's end never showed the whole wall, since the
    # zoom out waited 2.5 s on the last song first and then found no room; the style asks for the whole wall at the end.
    # Fix: the wait on the last song shortens, down to LIT_BEFORE_WHOLE_MIN_SECONDS, so the zoom out fits.
    data = {"genre": "pop", "artist": "Ada Example",
            "records": [{"id": "first", "title": "Laughter Example", "year": 1975}, {"id": "second", "title": "Second Example", "year": 1975}]}
    spec = {"template": "gold_disc_wall", "header": "Songs", "web_data": data,
            "animations": [{"animation": number, "events": [{"action": "award", "targets": [record["id"]], "at": at}]}
                           for number, (record, at) in enumerate(zip(data["records"], LATE_LAST_SONG["award_at"]), start=1)]}
    plan = ScenePlanRequest(template="gold_disc_wall", cast_dict={}, on_screen_dict={}, resource_dir=config.PLAYBOOK_ROOT)
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s05-songs", "duration": LATE_LAST_SONG["duration"],
                                                                  "animations": LATE_LAST_SONG["animations"]},
                                                                 page_probe.TALL, 15, plan)
    harness.check("the late songs scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    end = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": LATE_LAST_SONG["duration"] - 0.5,
                             "expression": "async () => window.goldDiscWallState"}])[0]
    harness.check("the scene has its zoom out to the whole wall", end["hasWhole"] is True, str(end))
    harness.check("half a second before the end the camera shows the whole wall", end["camera"]["zoom"] <= end["wholeZoom"] * 1.01,
                  f"camera {end['camera']}, whole wall at zoom {end['wholeZoom']}")


# where the ink of the first plate's title ends and where its year's ink begins, in pixels of the plate, and the room of one title line
INK_SCRIPT = ("const pen = document.createElement('canvas').getContext('2d');"
              "const measure = (element) => { const style = getComputedStyle(element); pen.font = `${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;"
              " const ink = pen.measureText(element.textContent), line = parseFloat(style.lineHeight);"
              " const lastBaseline = element.offsetTop + element.offsetHeight - line + (line - ink.fontBoundingBoxAscent - ink.fontBoundingBoxDescent) / 2"
              " + ink.fontBoundingBoxAscent;"
              " return {line, lastBaseline, ascent: ink.actualBoundingBoxAscent, descent: ink.actualBoundingBoxDescent}; };"
              "const title = measure(document.querySelector('.title')), year = measure(document.querySelector('.year'));"
              "return {titleEnd: title.lastBaseline + title.descent, yearStart: year.lastBaseline - year.ascent, line: title.line, "
              "ink: title.ascent + title.descent, rows: Math.round(document.querySelector('.title').offsetHeight / title.line)};")
INK_ROOM_PX = 8      # clear metal between a title's lowest letter tail and the year under it


def test_a_plates_title_never_runs_into_its_year_defect():
    # Defect: a singer Short's plate "California Girls" in the script font of pop had the tail of its "g" run into "1965", and its
    # "f" into the line below, since each line got only its font size as room.
    # Fix: the page gives each title line the room of its letters' ink, and puts the year under the lowest tail.
    data = {"genre": "pop", "artist": "Example Band", "records": [{"id": "girls", "title": "California Girls", "year": 1965, "certified": "platinum"},
                                                                    {"id": "second", "title": "Second Example", "year": 1988}]}
    ink = _read_page(time=2.0, data=data, script=INK_SCRIPT)
    harness.check("the title stands on two lines", ink["rows"] == 2, str(ink))
    harness.check("the year starts below the title's lowest tail", ink["yearStart"] - ink["titleEnd"] >= INK_ROOM_PX, str(ink))
    harness.check("a title line has the room its letters need", ink["line"] >= ink["ink"], str(ink))


SIDE_BAND_PX = 120   # a phone's player cuts this much off each side of a tall picture
AWARD_SCRIPT = ("return {boxes: [...document.querySelectorAll('.award')].map((award) => { const box = award.getBoundingClientRect(); "
                "return [box.left, box.right, box.top, box.bottom]; }), "
                "moments: [1, 2, 3].map((number) => window.D2V.findAnimationMoment(number, number * 3.5)), lit: window.goldDiscWallState.lit};")


def test_the_whole_wall_at_the_end_shows_every_one_of_six_records_defect():
    # Defect: with six works the view of the whole wall cut four of them off at the sides.
    # Fix: the records hang closer, in two parts at most, and the last view is as wide as all of them.
    data = {**DATA, "records": [*DATA["records"], {"id": "radio", "title": "Radio Ga Ga", "year": 1984}]}
    end = _read_page(time=SCENE_SECONDS - 0.5, data=data, script=AWARD_SCRIPT)
    harness.check("six records hang on the wall", len(end["boxes"]) == 6, str(end["boxes"]))
    outside_list = [box for box in end["boxes"] if box[0] < SIDE_BAND_PX - 1 or box[1] > page_probe.TALL[0] - SIDE_BAND_PX + 1
                    or box[2] < 0 or box[3] > page_probe.TALL[1]]
    harness.check("every record stands inside the part a phone shows", outside_list == [], str(outside_list))


def test_a_chosen_animation_shows_its_own_record_and_not_the_way_to_the_next_defect():
    # Defect: an animation chosen in the Studio was shown at its last moment, when the camera was already on its way to the next record.
    # Fix: the page names the second its own record stands lit in the middle.
    first_moment = _read_page(time=1.0, script=AWARD_SCRIPT)["moments"][0]
    harness.check("the first animation is shown before the camera leaves", first_moment < ANIMATION_SECONDS - 0.5, str(first_moment))
    shown = _read_page(time=first_moment, script=AWARD_SCRIPT)
    middle = (shown["boxes"][0][0] + shown["boxes"][0][1]) / 2
    harness.check("the first record is lit then", shown["lit"]["killer"] == 1, str(shown["lit"]))
    harness.check("the first record stands in the middle then", abs(middle - page_probe.TALL[0] / 2) < 60, str(middle))


def test_more_works_than_one_part_holds_go_on_a_second_part_and_the_end_zooms_out():
    # The owner: "what if some singer in the future have more than three, four, five? ... make the tool support zoom out
    # and go left and right as a [chalk]board".
    fourth, end = _read_page(time=12.0), _read_page(time=SCENE_SECONDS - 0.5)   # the fourth is named at 10.5 s
    harness.check("five works make two parts of the wall", fourth["parts"] == 2, str(fourth["parts"]))
    harness.check("the camera went right to the second part for the fourth work", fourth["camera"]["x"] > 1500, str(fourth["camera"]))
    harness.check("the fourth work's plate is the words on screen", fourth["shownIdList"] == ["plate:champions"], str(fourth["shownIdList"]))
    harness.check("at the end the camera has zoomed out from the close view", end["camera"]["zoom"] < fourth["camera"]["zoom"] * 0.6,
                  f"{end['camera']} / {fourth['camera']}")
