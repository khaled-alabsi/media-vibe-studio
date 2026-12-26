"""The web templates of the speaking hands (`hands_quote`, `hands_wall`), read off the drawn pages: the person's words come up under their photo while they
are spoken, the viewer stands at the photo the voice speaks of, a hand is there only from its word on and never over the photo, and a plan the wall cannot
follow is refused by name. The contract and list cases need no page."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import highway_asset_files
from services import photo_face_service
from services import quote_face_service
from services import timeline_compile_service
from services import unchanged_picture_service
from services import web_template_contract_service

HANDS_TOOL_LIST = ["hands_quote", "hands_wall"]
SUBTITLE_TOP = 1660                                            # the subtitles of a tall video stand under this line, so the fingers show over it
SAFE_SIDE = 120                                                # a phone's player can cut this much off each side
FACE = {"x": 0.35, "y": 0.2, "w": 0.3, "h": 0.2}
QUOTE = "I've tried to show that the lowliest people frequently have the highest ideals."
READ_STATE = "return window.handsState;"


@lru_cache(maxsize=None)
def _write_picture(width: int, height: int) -> str:
    """Give me the path of a plain grey picture."""

    path = Path(tempfile.mkdtemp()) / f"picture-{width}-{height}.png"
    Image.new(mode="RGB", size=(width, height), color=(90, 90, 90)).save(path)

    return str(path)


def _event(animation: int, action: str, *target_list: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": list(target_list), "at": at}


def _make_case(tool: str, data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    """Give me a probe case of the tall frame, drawn in the quick way the layout checks use."""

    case = page_probe.make_case(tool, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)
    src_list = [data["src"]] if "src" in data else [photo["src"] for photo in data["photos"]]
    case["timeline"]["data"]["photo_faces"] = [{"src": src, "faces": [FACE]} for src in dict.fromkeys(src_list)]
    case["timeline"]["layoutOnly"] = True

    return case


def _make_quote(**extra: bool) -> dict:
    return {"src": _write_picture(1080, 1620), "words": QUOTE, **extra}


def _make_wall(**extra: str) -> dict:
    return {"photos": [{"id": name, "src": _write_picture(1080, 1620)} for name in ("hat", "young", "cap")], **extra}


def _read_hands(event_list: list[tuple[int, dict]], time_list: tuple[float, ...], **extra: str) -> list[dict]:
    """Give me what a viewer sees on the wall at each of these seconds."""

    return page_probe.probe([_make_case("hands_wall", _make_wall(**extra), event_list, time=time) for time in time_list])


def _list_signs(state: dict) -> dict[str, str]:
    return {hand["name"]: hand["sign"] for hand in state["handList"]}


def _check_hands_are_clear(state: dict) -> None:
    for hand in state["handList"]:
        harness.check(f"{hand['name']}: its fingers stay under the photo and over the subtitles", state["photo"]["bottom"] < hand["tip"] < SUBTITLE_TOP, str(state))
        harness.check(f"{hand['name']}: it stands clear of the band a phone cuts off", SAFE_SIDE <= hand["x"] <= 1080 - SAFE_SIDE, str(hand))


def test_each_hands_contract_holds_and_every_list_knows_its_tool():
    contract_dict = web_template_contract_service.load_web_template_contracts()
    render = config.settings.render
    for tool in HANDS_TOOL_LIST:
        contract = contract_dict[tool]
        report = ValidationReport(subject=tool)
        web_template_contract_service.check_scene(template=tool, scene_data=contract.example["data"], events=contract.example["events"], report=report)
        harness.check(f"{tool}: the example passes its own contract", report.ok, str(report.as_dict()))
        harness.check(f"{tool}: it is offered in a tall video alone and with no headline",
                      tool in render.tall_templates and tool in render.tall_only_templates and tool in render.no_headline_templates)
        harness.check(f"{tool}: the photo comes with the face found on it", tool in photo_face_service.FACE_READING_TOOLS)
    harness.check("the words under the photo need no subtitles over them", "hands_quote" in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the hands do not write what the voice says, so the subtitles stay", "hands_wall" not in finalize_run_node.WORD_WRITING_TEMPLATES)
    harness.check("the words follow the voice", "hands_quote" in timeline_compile_service.SPOKEN_WORD_TEMPLATES)
    harness.check("the words change the picture all the while", "hands_quote" in unchanged_picture_service.ALWAYS_CHANGING_TOOLS)
    harness.check("the words at the end are no second quotation", "hands_quote" in quote_face_service.OPENING_QUOTATION_TOOLS)
    target_list = [target for target, _, _ in highway_asset_files.HIGHWAY_FILES]
    harness.check("a new machine fetches both hands", {"highway/hands/right.glb", "highway/hands/left.glb"} <= set(target_list), str(target_list[-3:]))


def test_the_words_come_up_under_the_photo_in_the_frame_while_they_are_spoken():
    [first, middle, last] = page_probe.probe([_make_case("hands_quote", _make_quote(), [_event(1, "write")], time=time) for time in (0.0, 4.5, 8.9)])
    harness.check("the words come up one after the other", first["writtenCount"] <= 1 < middle["writtenCount"] < last["writtenCount"] == last["wordCount"], str(middle)[:300])
    harness.check("the whole quotation stands under the photo", " ".join(row["text"] for row in last["rowList"]) == f"“{QUOTE.replace(chr(39), '’')}”", str(last["rowList"]))
    harness.check("every line stands inside a phone's picture",
                  all(row["x"] >= SAFE_SIDE and row["x"] + row["width"] <= 1080 - SAFE_SIDE and row["y"] <= 1500 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the letters are large enough to read", all(row["size"] >= 40 for row in last["rowList"]), str(last["rowList"]))
    harness.check("the face is whole in the frame", last["photo"]["top"] <= FACE["y"] and last["photo"]["bottom"] >= FACE["y"] + FACE["h"], str(last["photo"]))


def test_the_frame_at_the_end_holds_every_word_from_its_first_moment():
    [first] = page_probe.probe([_make_case("hands_quote", _make_quote(still=True), [_event(1, "write")], time=0.0)])
    harness.check("all words stand there at once", first["writtenCount"] == first["wordCount"], str(first)[:300])


def test_the_viewer_stands_at_the_photo_the_voice_speaks_of():
    state_list = _read_hands(event_list=[_event(1, "show", "hat"), _event(2, "show", "young"), _event(3, "show", "cap")], time_list=(0.5, 5.5, 9.3))
    harness.check("the photos come in the order of the words", [state["photo"]["id"] for state in state_list] == ["hat", "young", "cap"], str(state_list))
    for state in state_list:
        photo = state["photo"]
        harness.check(f"{photo['id']}: it hangs whole inside a phone's picture", photo["left"] >= SAFE_SIDE and photo["right"] <= 1080 - SAFE_SIDE and photo["top"] > 0 and photo["bottom"] < SUBTITLE_TOP, str(photo))
        harness.check(f"{photo['id']}: no hand shows where nobody speaks of one", state["handList"] == [], str(state["handList"]))


def test_two_hands_speak_stiffen_and_get_help_in_that_order():
    event_list = [_event(1, "talk", at=0.2), _event(2, "stiffen", at=0.2), _event(3, "help", at=0.3)]
    state_list = _read_hands(event_list=event_list, time_list=(0.1, 3.0, 6.4, 9.6), spell="LON")
    harness.check("no hand before its word", state_list[0]["handList"] == [], str(state_list[0]))
    harness.check("both hands are up while they speak", set(_list_signs(state_list[1])) == {"right", "left"}, str(state_list[1]))
    harness.check("then both are stiff, and the sun is weaker", set(_list_signs(state_list[2]).values()) == {"locked"} and state_list[2]["lit"] < 1, str(state_list[2]))
    harness.check("then a small hand is beside the stiff one", set(_list_signs(state_list[3])) == {"left", "small_right"}, str(state_list[3]))
    for state in state_list[1:]:
        _check_hands_are_clear(state)


def test_the_hand_spells_the_letters_of_the_name():
    time_list = tuple(1.05 + 0.19 * k for k in range(9))
    seen_list = [_list_signs(state)["right"] for state in _read_hands(event_list=[_event(1, "talk")], time_list=time_list, spell="LON")]
    harness.check("L, O and N come one after the other", list(dict.fromkeys(sign for sign in seen_list if sign in "LON"))[:3] == ["L", "O", "N"], str(seen_list))


def test_a_hand_shows_the_number_of_fingers_the_voice_says():
    event_list = [_event(1, "raise_hand"), _event(2, "one_finger"), _event(2, "two_fingers", at=0.6), _event(3, "sink", at=0.0)]
    state_list = _read_hands(event_list=event_list, time_list=(2.5, 4.9, 6.6, 9.9))
    harness.check("it rests, shows one, then two", [_list_signs(state).get("right") for state in state_list[:3]] == ["rest", "one", "two"], str(state_list))
    harness.check("then it is gone and the sun is weak", state_list[3]["handList"] == [] and state_list[3]["lit"] < 0.8, str(state_list[3]))
    for state in state_list[:3]:
        _check_hands_are_clear(state)


def test_the_bird_flies_under_the_photo_and_two_people_share_a_sign():
    [bird] = _read_hands(event_list=[_event(1, "bird")], time_list=(9.5,))
    harness.check("two small hands make it", set(_list_signs(bird)) == {"small_right", "small_left"}, str(bird))
    harness.check("the wings stay under the photo", all(hand["tip"] > bird["photo"]["bottom"] for hand in bird["handList"]), str(bird))
    [both] = _read_hands(event_list=[_event(1, "both_one")], time_list=(4.0,))
    harness.check("both hands raise one finger", _list_signs(both) == {"right": "one", "left": "one"}, str(both))
    _check_hands_are_clear(both)


def test_a_plan_the_wall_cannot_follow_is_refused_by_name():
    refused_dict = {"help for hands that move": ([_event(1, "raise_hands"), _event(2, "help")], "cannot move"),
                    "hands that stiffen from nothing": ([_event(1, "stiffen")], "two hands"),
                    "a hand that sinks from nothing": ([_event(1, "sink")], "no hand that is up"),
                    "a photo shown twice": ([_event(1, "show", "young"), _event(2, "show", "cap"), _event(3, "show", "young")], "each photo once"),
                    "one more hand beside two": ([_event(1, "raise_hands"), _event(2, "raise_hand")], "another hand is up")}
    result_list = page_probe.probe_results([_make_case("hands_wall", _make_wall(), events) for events, _ in refused_dict.values()])
    for (name, (_, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
