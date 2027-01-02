"""The chalk drawing tool (`chalk_drawing`), read off the drawn page: a thing comes only at its word, the copies come one after the other, a wiped copy is
gone while its neighbours stay, a moved thing stands at its new place, and a ring closes round the copies it names alone."""

from support import harness
from support import page_probe

import config
from models.validation_report import ValidationReport
from schemas.visual_spec import SpecEvent
from services import web_template_contract_service

TOOL = "chalk_drawing"
SQUARE = "M 10 10 L 90 10 L 90 90 L 10 90 Z"
DATA = {"drawings": [{"id": "boxes", "strokes": [SQUARE], "x": 50, "y": 30, "size": 16, "copies": {"count": 8, "columns": 4}},
                     {"id": "sun", "strokes": [SQUARE, "M 30 50 L 70 50"], "x": 20, "y": 80, "size": 20, "shaded": True},
                     {"id": "dot", "strokes": [SQUARE], "x": 50, "y": 60, "size": 4}],
        "words": [{"id": "word", "text": "Gone", "x": 70, "y": 80}]}
READ_STATE = "return window.chalkState;"
PHONE_SIDE = 120                                               # a phone's player can cut this much off each side
SUBTITLE_TOP = 1500                                            # the subtitles of a tall video stand under this line


def _event(animation: int, action: str, *target_list: str, **field_dict: object) -> tuple[int, dict]:
    return animation, {"action": action, "targets": list(target_list), **field_dict}


def _read(event_list: list[tuple[int, dict]], *time_list: float, data: dict | None = None, resolution: tuple[int, int] = page_probe.TALL) -> list[dict]:
    """Give me what stands on the board at each second. A scene whose first sentence shows nothing is refused, so the dot is drawn there."""

    shown_list = event_list if any(animation == 1 for animation, _ in event_list) else [_event(1, "draw", "dot"), *event_list]
    case_list = [page_probe.make_case(TOOL, data or DATA, shown_list, READ_STATE, time=time, resolution=resolution) for time in time_list]

    return page_probe.probe(case_list)


def _pick(state: dict, piece_id: str) -> list[dict]:
    return [piece for piece in state["pieceList"] if piece["id"] == piece_id]


def test_the_contract_holds_and_the_program_knows_the_tool():
    contract = web_template_contract_service.load_web_template_contracts()[TOOL]
    report = ValidationReport(subject=TOOL)
    web_template_contract_service.check_scene(template=TOOL, scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes its own contract", report.ok, str(report.as_dict()))
    render = config.settings.render
    harness.check("it is offered in a tall and in a wide video, with no headline",
                  TOOL in render.tall_templates and TOOL not in render.tall_only_templates and TOOL in render.no_headline_templates)
    for action, spec in contract.actions.items():
        missing_list = [name for name in spec.get("event_fields", {}) if name not in SpecEvent.model_fields]
        harness.check(f"{action}: the program keeps every field of the action", not missing_list, str(missing_list))


def test_a_drawing_comes_at_its_word_and_its_copies_one_after_the_other():
    before, middle, after = _read([_event(2, "draw", "boxes", seconds=2)], 2.9, 4.1, 5.5)
    drawn_list = [[piece["drawn"] for piece in _pick(state, "boxes")] for state in (before, middle, after)]
    harness.check("nothing of it stands there before its word", set(drawn_list[0]) == {0}, str(drawn_list[0]))
    harness.check("the first copies are done while the last ones wait", drawn_list[1][0] == 1 and drawn_list[1][-1] == 0, str(drawn_list[1]))
    harness.check("all copies stand there at the end", set(drawn_list[2]) == {1}, str(drawn_list[2]))
    harness.check("a thing no `draw` names stands there from the start", _pick(before, "sun")[0]["drawn"] == 1 and _pick(before, "word")[0]["drawn"] == 1)


def test_only_the_named_copies_are_wiped_defect():
    # Defect: the program dropped the field `numbers` of an action, so wiping three copies of twenty wiped all twenty.
    # Fix: the event's schema holds `numbers`, and the page takes the named copies alone.
    [state] = _read([_event(1, "erase", "boxes", numbers=[2, 7])], page_probe.LATE)
    gone_list = [piece["number"] for piece in _pick(state, "boxes") if piece["shown"] < 0.1]
    harness.check("the two named copies are gone and the six others stay", gone_list == [2, 7], str(gone_list))


def test_a_wiped_thing_can_be_drawn_again_defect():
    # Defect: a sign that was wiped off the board never came back when a later sentence drew it again.
    # Fix: a `draw` of a wiped thing draws it anew over its ghost.
    event_list = [_event(1, "erase", "boxes", numbers=[2, 7]), _event(2, "draw", "boxes", numbers=[2], seconds=1)]
    wiped, drawn_anew = _read(event_list, 2.9, page_probe.LATE)
    for name, state, expected_list in (("before the second drawing", wiped, [2, 7]), ("after it", drawn_anew, [7])):
        gone_list = [piece["number"] for piece in _pick(state, "boxes") if piece["shown"] < 0.1]
        harness.check(f"the right copies are gone {name}", gone_list == expected_list, str(gone_list))
    harness.check("the copy drawn again is whole", _pick(drawn_anew, "boxes")[1]["drawn"] == 1)


def test_a_moved_thing_stands_at_its_new_place_and_a_wiped_one_is_wiped_there_defect():
    # Defect: the place of a move reached the page as no number, and the thing left the board at its top left corner.
    # Fix: the event's schema holds `x` and `y`.
    start, end = _read([_event(2, "move", "sun", x=70, y=60)], 1.0, page_probe.LATE)
    old, new = _pick(start, "sun")[0], _pick(end, "sun")[0]
    harness.check("it stands where it was before its word", round(old["x"]) == PHONE_SIDE + 168, str(old))
    harness.check("it stands at its new place", round(new["x"]) == PHONE_SIDE + 588 and round(new["y"]) == 240 + 756, str(new))


def test_several_moved_copies_keep_their_places_to_each_other():
    [state] = _read([_event(1, "move", "boxes", x=50, y=60)], page_probe.LATE)
    [still] = _read([], page_probe.LATE)
    shift_set = {(round(after["x"] - before["x"]), round(after["y"] - before["y"])) for before, after in zip(_pick(still, "boxes"), _pick(state, "boxes"))}
    harness.check("all copies moved the same way", len(shift_set) == 1, str(shift_set))


def test_a_ring_closes_and_everything_stays_in_a_phones_picture():
    during, after = _read([_event(2, "ring", "boxes", numbers=[1, 2, 3, 4])], 3.1, page_probe.LATE)
    harness.check("the ring closes after its word", during["ringCount"] == 0 and after["ringCount"] == 1, f"{during['ringCount']} {after['ringCount']}")
    for piece in after["pieceList"]:
        harness.check(f"{piece['id']} {piece['number']}: whole inside the part a phone shows",
                      piece["left"] >= PHONE_SIDE and piece["right"] <= 1080 - PHONE_SIDE and piece["bottom"] <= SUBTITLE_TOP, str(piece))


def test_a_ring_round_the_last_copy_left_is_a_wide_circle_defect():
    # Defect: a ring round the one candle left of a hundred hugged it and ran on past its start, so it looked like a knot.
    # Fix: only copies that still stand narrow the ring, and its line ends a little beside where it began.
    wipe_rest = _event(1, "erase", "boxes", numbers=[1, 3, 4, 5, 6, 7, 8])
    read_script = """const path = [...document.querySelectorAll("#ink path[stroke-dasharray]")].at(-1), box = path.getBBox(), length = path.getTotalLength();
                     const start = path.getPointAtLength(0), end = path.getPointAtLength(length);
                     return {width: box.width, height: box.height, overlap: end.x - start.x};"""
    ring = _event(2, "ring", "boxes", numbers=[2])
    case_list = [page_probe.make_case(TOOL, DATA, event_list, read_script, time=page_probe.LATE, resolution=page_probe.TALL)
                 for event_list in ([wipe_rest, ring], [_event(1, "draw", "dot"), ring])]
    alone, beside = page_probe.probe(case_list)
    copy_side = 840 * 0.16                                     # a copy of the boxes is 16 hundredths of a tall board wide
    harness.check("with its neighbours gone the ring has its full room", alone["width"] >= copy_side + 50, str(alone))
    harness.check("with its neighbours there it stays between them", beside["width"] <= copy_side * 1.3, str(beside))
    for name, found in (("alone", alone), ("beside others", beside)):
        harness.check(f"{name}: the line ends close to where it began", 0 < found["overlap"] < copy_side / 3, str(found))


def test_a_word_near_a_side_is_written_inside_the_part_a_phone_shows_defect():
    # Defect: a long word placed near the board's side ran into the 120 px a phone cuts off, and the video was refused after its voice was made.
    # Fix: the board moves such a word inwards, where it is written and where it is moved to; a word with room stays where it was put.
    data = {**DATA, "words": [{"id": "left", "text": "fool's gold", "x": 10, "y": 67, "size": 12}, {"id": "right", "text": "fool's gold", "x": 95, "y": 80, "size": 12},
                              {"id": "free", "text": "flint", "x": 50, "y": 9, "size": 12}]}
    [state] = _read([_event(2, "move", "free", x=99, y=9)], 2.0, data=data)
    [moved] = _read([_event(2, "move", "free", x=99, y=9)], page_probe.LATE, data=data)
    for name, shown in (("left", state), ("right", state), ("free", moved)):
        [word] = _pick(shown, name)
        harness.check(f"{name}: whole inside the part a phone shows", word["left"] >= PHONE_SIDE and word["right"] <= 1080 - PHONE_SIDE, str(word))
    harness.check("a word with room stands where it was put", abs(_pick(state, "free")[0]["x"] - 540) < 1, str(_pick(state, "free")))


def test_a_word_counts_as_shown_only_once_the_chalk_writes_it_defect():
    # Defect: a word still to be written counted as on the screen, so a label beside it was refused as lying over it before it came.
    # Fix: the word is hidden until the chalk begins it; the list read here is the one the layout check reads.
    read_script = "return D2V.listShownTexts().map(({text}) => text);"
    shown_list = [_event(1, "draw", "dot"), _event(2, "draw", "word", seconds=1)]
    case_list = [page_probe.make_case(TOOL, DATA, shown_list, read_script, time=time, resolution=page_probe.TALL) for time in (1.0, page_probe.LATE)]
    before, after = page_probe.probe(case_list)
    harness.check("before its word nobody can read it", before == [], str(before))
    harness.check("once it is written it is on the screen", after == ["Gone"], str(after))


def test_a_target_that_is_not_on_the_board_is_refused_by_name():
    case = page_probe.make_case(TOOL, DATA, [_event(1, "erase", "boxes", numbers=[9])], READ_STATE, resolution=page_probe.TALL)
    [result] = page_probe.probe_results([case])
    harness.check("the refusal names the drawing and the number", "boxes" in result.get("error", "") and "9" in result.get("error", ""), str(result)[:300])


def test_a_move_with_half_a_place_is_refused():
    case = page_probe.make_case(TOOL, DATA, [_event(1, "move", "sun", x=70)], READ_STATE, resolution=page_probe.TALL)
    [result] = page_probe.probe_results([case])
    harness.check("the refusal names the drawing and asks for both numbers", "sun" in result.get("error", "") and "both x and y" in result.get("error", ""), str(result)[:300])


def test_a_chalk_line_is_as_thick_in_a_wide_frame_as_in_a_tall_one_defect():
    # Defect: the line followed the board's width, so a wide board drew it twice as thick and a ring ran through the things it ringed.
    # Fix: the line follows the frame's short side.
    read_script = 'return Math.max(...[...document.querySelectorAll("#ink path[stroke-width]")].map((path) => path.getBoundingClientRect && Number(path.getAttribute("stroke-width")) * path.getCTM().a));'
    data = {"drawings": [{"id": "box", "strokes": [SQUARE], "x": 50, "y": 50, "size": 10}]}
    case_list = [page_probe.make_case(TOOL, data, [_event(1, "draw", "box")], read_script, resolution=resolution) for resolution in (page_probe.TALL, page_probe.WIDE)]
    tall_width, wide_width = page_probe.probe(case_list)
    harness.check("about the same width in both", abs(tall_width - wide_width) < 2, f"{tall_width} {wide_width}")


def test_an_arabic_word_is_written_from_the_right_and_a_wide_frame_holds_all():
    data = {**DATA, "words": [{"id": "word", "text": "إناث فقط", "x": 70, "y": 80}]}
    half_script = """const curtain = document.querySelector("#word-0 rect"), box = document.querySelector("text").getBBox();
                     return {left: Number(curtain.getAttribute("x")), width: Number(curtain.getAttribute("width")), box: {left: box.x, width: box.width}, state: window.chalkState};"""
    case = page_probe.make_case(TOOL, data, [_event(1, "draw", "word", seconds=2)], half_script, time=1.0, resolution=page_probe.WIDE)
    [found] = page_probe.probe([case])
    harness.check("half written, its right half is on the board", 0 < found["width"] < found["box"]["width"] and abs(found["left"] + found["width"] - found["box"]["left"] - found["box"]["width"]) < 1, str(found)[:300])
    harness.check("everything stands inside the wide frame", all(piece["left"] >= 0 and piece["right"] <= 1920 and piece["bottom"] <= 1080 for piece in found["state"]["pieceList"]), str(found["state"])[:400])
