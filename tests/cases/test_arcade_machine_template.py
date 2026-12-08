"""The `arcade_machine` web template: its contract and example hold together, every tool list knows it, every action of the
contract has a branch in the page, the menu's words wait for their show, the highlight moves and a game's recording plays on
its select and stops on a back, the camera zooms onto the screen, the credit lines come in on their event, and a render of the
machine, wide and tall, keeps everything inside the frame with words a phone reads, and draws the menu, the film and the credit
screen as three different pictures."""

import json
import re
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness
from support import page_probe

import config
from models import video_format
from schemas.visual_spec import VisualSpec
from services import presenter_place_service
from services import scene_render_service
from services import subtitle_image_service
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service
from validators import scene_validator

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "arcade_machine.html"
FRAME_SIZE = {"wide": (1920, 1080), "tall": (1080, 1920)}
FPS = 15
CAPTION_STRIP_TOP = subtitle_image_service.find_caption_strip_top(video_format.SHORTS)   # the row a Short's burnt captions start at, less a gap
TALL_MIN_WORD_PX = 44                                         # the least a phone reads
TOLERANCE_S = 0.4                                             # how far a recording's second may be from the second its events give
EDGE_PX = 2                                                   # a box may stand this far outside the frame (anti-aliasing)
ZOOMED_SCREEN_MIN_SHARE = 0.80                                # the screen fills at least this share of the frame's width once the camera is on it
PHONE_FILM_MIN_WIDTH_SHARE = 0.98                             # a phone's recording on the zoomed screen of a tall video is at least this share of the frame wide
PHONE_FILM_MIN_HEIGHT_SHARE = 0.70                            # and at least this share of its height
MACHINE_MIN_SHARE = 0.90                                     # the whole machine fills at least this share of a wide frame's height or a tall frame's width
HIGHLIGHT_RGB = (255, 225, 77)                                # the colour of the chosen menu line (#ffe14d)
COLOUR_DISTANCE = 60
READ_SCRIPT = """
const shown = (element) => { let value = 1; for (let node = element; node && node !== document.body; node = node.parentElement) { value *= parseFloat(getComputedStyle(node).opacity); } return value; };
const rect = (element) => { const box = element.getBoundingClientRect(); return {left: box.left, top: box.top, right: box.right, bottom: box.bottom, width: box.width, height: box.height}; };
// how many of nine points inside the glass (its corners, edge middles and centre, each 40 px in) show the glass and nothing of the cabinet over it
const glassHits = () => {
  const box = document.querySelector(".am-glass").getBoundingClientRect();
  const pointList = [0, 0.5, 1].flatMap((across) => [0, 0.5, 1].map((down) => [box.left + 40 + across * (box.width - 80), box.top + 40 + down * (box.height - 80)]));
  return pointList.filter(([x, y]) => { const hit = document.elementFromPoint(x, y); return Boolean(hit && hit.closest(".am-glass")); }).length;
};
const lineList = [...document.querySelectorAll(".am-line")];
const bar =document.querySelector(".am-bar").getBoundingClientRect();
const barMiddle = (bar.top + bar.bottom) / 2;
const middles = lineList.map((line) => { const box = line.getBoundingClientRect(); return (box.top + box.bottom) / 2; });
const nearest = middles.map((middle) => Math.abs(middle - barMiddle)).reduce((best, gap, index, list) => (gap < list[best] ? index : best), 0);
return {lines: lineList.map(shown), lineText: lineList.map((line) => line.textContent), cursor: shown(document.querySelector(".am-bar")),
        cursorLine: nearest, marquee: shown(document.querySelector(".am-sign-text")), machine: shown(document.querySelector(".am-machine")),
        menu: shown(document.querySelector(".am-menu")), credits: shown(document.querySelector(".am-credits")),
        creditLines: [...document.querySelectorAll(".am-credit-line")].map(shown),
        creditText: [...document.querySelectorAll(".am-credit-line")].map((line) => line.textContent),
        inks: lineList.map((line) => getComputedStyle(line).color),
        marks: lineList.map((line) => { const mark = line.querySelector(".am-mark"); return mark ? {shown: shown(mark), verdict: mark.getAttribute("data-verdict"), shapes: mark.querySelectorAll("rect").length} : null; }),
        films: [...document.querySelectorAll(".am-film")].map(shown), videos: [...document.querySelectorAll("video")].map((video) => video.currentTime),
        glass: rect(document.querySelector(".am-glass")), machineBox: rect(document.querySelector(".am-machine")),
        glassHits: glassHits(), width: innerWidth, height: innerHeight};
"""


def _read_contract() -> object:
    return web_template_contract_service.load_web_template_contracts()["arcade_machine"]


def _make_data() -> dict:
    """Give me the contract example's data."""

    return json.loads(json.dumps(_read_contract().example["data"]))


def _event(animation: int,
           action: str,
           targets: list[str] | None = None,
           **more: object) -> tuple[int, dict]:
    return animation, {"action": action, **({"targets": targets} if targets is not None else {}), **more}


def _read_page(event_list: list[tuple[int, dict]],
               time: float,
               format_name: str = "wide",
               data: dict | None = None) -> dict | None:
    """Open the page on a scene of `event_list` (animation, event), seek to `time` and give me what it drew."""

    case = page_probe.make_case("arcade_machine", data or _make_data(), event_list, READ_SCRIPT, time=time, resolution=FRAME_SIZE[format_name])

    return page_probe.probe([case])[0]


def _is_inside(box: dict,
               width: float,
               height: float) -> bool:
    return box["left"] >= -EDGE_PX and box["top"] >= -EDGE_PX and box["right"] <= width + EDGE_PX and box["bottom"] <= height + EDGE_PX


def test_the_contract_is_registered_and_its_example_compiles():
    contract = _read_contract()
    harness.check("arcade_machine is a web template of the program", "arcade_machine" in config.WEB_TEMPLATE_NAMES)
    harness.check("arcade_machine is offered in a tall video", "arcade_machine" in config.settings.render.tall_templates)
    example = contract.example
    game_id_list = [game["id"] for game in example["data"]["games"]]
    harness.check("the example gives every game an id of its own", len(set(game_id_list)) == len(game_id_list), str(game_id_list))
    targeted = {target for event in example["events"] for target in event.get("targets", [])}
    harness.check("every game of the example is selected by an event", set(game_id_list) <= targeted, str(sorted(targeted)))
    harness.check("the example uses every action of the contract but look",
                  {event["action"] for event in example["events"]} == set(contract.actions) - {"look"},
                  str(sorted({event["action"] for event in example["events"]})))
    harness.check("the example has a credit screen and an event that shows it", "credit" in example["data"]
                  and any(event["action"] == "credits" for event in example["events"]), str(example["data"].keys()))
    number_list = sorted({event["animation"] for event in example["events"]})
    spec = {"template": "arcade_machine", "header": "Game night", "web_data": example["data"],
            "animations": [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                            for event in example["events"] if event["animation"] == number]}
                           for number in number_list]}
    scene = {"slug": "am-example", "duration": 4.0 * len(number_list) + 0.6,
             "animations": [{"index": number, "start": 4.0 * index, "end": 4.0 * index + 3.4} for index, number in enumerate(number_list)]}
    _, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene,
                                                          resolution=FRAME_SIZE["wide"], fps=FPS)
    harness.check("the contract's example compiles into a timeline", report.ok, report.render_summary())


def test_every_action_of_the_contract_has_a_branch_in_the_page():
    page_text = PAGE.read_text(encoding="utf-8")
    missing = [action for action in _read_contract().actions if not re.search(rf'event\.action === "{action}"', page_text)]
    harness.check("every action a scene can name is handled by the page", not missing, str(missing))


def test_the_tool_is_the_home_of_a_use_case_and_the_index_links_it():
    use_case_list = tool_index_service.load_use_cases()
    homes = [use_case.use_case_id for use_case in use_case_list if "arcade_machine" in [tool.tool for tool in use_case.tool_list]]
    harness.check("arcade_machine is the home of exactly one use case", len(homes) == 1, str(homes))
    index_text = (config.PLAYBOOK_ROOT / "agent-context" / "base" / "tool-index.md").read_text(encoding="utf-8")
    harness.check("the written tool index lists arcade_machine with its link", "- `arcade_machine`:" in index_text)


def test_the_words_of_the_machine_wait_for_the_show_that_names_them():
    # the menu's names, the sign's words and the machine itself are off until a show names them; a part no show names stands from the first frame
    hold = _event(1, "look", ["machine"])                  # animation 1 must hold an event; looking at the machine changes nothing
    event_list = [hold, _event(2, "show", ["machine", "marquee", "snake", "brick", "moon"])]
    early = _read_page(event_list=event_list, time=2.5)
    late = _read_page(event_list=event_list, time=8.7)
    unnamed = _read_page(event_list=[hold, _event(2, "show", ["machine", "snake"])], time=8.7)
    if not (early and late and unnamed):
        return
    harness.check("before the show the machine, the sign and every game name are off the screen",
                  early["machine"] < 0.05 and early["marquee"] < 0.05 and all(value < 0.05 for value in early["lines"]), str(early))
    harness.check("after the show the machine, the sign and the three game names are on the screen",
                  late["machine"] > 0.95 and late["marquee"] > 0.95 and all(value > 0.95 for value in late["lines"]),
                  f"{late['machine']} {late['marquee']} {late['lines']}")
    harness.check("the sign's words are the marquee of the data", late["lineText"] == [game["name"] for game in _make_data()["games"]],
                  str(late["lineText"]))
    harness.check("a show that names only the machine and one game leaves the other names off the screen",
                  unnamed["lines"][0] > 0.95 and unnamed["lines"][1] < 0.05 and unnamed["lines"][2] < 0.05, str(unnamed["lines"]))
    still = _read_page(event_list=[hold, _event(2, "show", ["moon"])], time=2.5)
    if still:
        harness.check("a part no show names stands from the first frame: the machine and its sign are there, the names are not",
                      still["machine"] > 0.95 and still["marquee"] > 0.95 and still["lines"][0] < 0.05 and still["lines"][2] < 0.05,
                      str(still))


def test_a_highlight_moves_the_cursor_to_the_named_game_and_leaves_the_menu_in_place():
    event_list = [_event(1, "show"), _event(2, "highlight", ["brick"])]
    before = _read_page(event_list=event_list, time=2.9)
    after = _read_page(event_list=event_list, time=5.8)
    if not (before and after):
        return
    harness.check("the cursor starts on the first game", before["cursorLine"] == 0, str(before["cursorLine"]))
    harness.check("after the highlight the cursor stands on the second game", after["cursorLine"] == 1, str(after["cursorLine"]))
    harness.check("the menu is still on the screen and no film is", after["menu"] > 0.95 and all(value < 0.05 for value in after["films"]),
                  f"{after['menu']} {after['films']}")


def _make_judged_data() -> dict:
    """Give me the example's data with the first game good, the second bad and the third without a result."""

    data = _make_data()
    for game, result in zip(data["games"], ["good", "bad", None]):
        game.pop("result", None)
        if result:
            game["result"] = result

    return data


def _read_colour(text: str) -> tuple[int, int, int]:
    """Give me the red, green and blue of a computed `rgb(...)` colour."""

    red, green, blue = (int(float(part)) for part in re.findall(r"[\d.]+", text)[:3])

    return red, green, blue


def test_the_contract_declares_the_result_of_a_game_and_the_judge_action():
    contract = _read_contract()
    result = contract.data_schema["properties"]["games"]["items"]["properties"].get("result", {})
    harness.check("a game can carry a result of good or bad", result.get("enum") == ["good", "bad"], str(result))
    harness.check("the contract declares a judge action that names games", "judge" in contract.actions
                  and contract.actions["judge"].get("target_ids") == "game", str(contract.actions.get("judge")))
    harness.check("the example gives a game a result and judges it", any("result" in game for game in contract.example["data"]["games"])
                  and any(event["action"] == "judge" for event in contract.example["events"]),
                  str(contract.example["events"]))


def test_a_judge_lights_each_named_game_green_or_amber_with_a_mark_and_leaves_a_game_without_a_result_alone():
    # animation 2 moves the cursor to the third game (no result), animation 3 judges all three
    data = _make_judged_data()
    base = [_event(1, "show"), _event(2, "highlight", ["moon"])]
    before = _read_page(event_list=base + [_event(3, "judge", ["snake", "brick", "moon"])], time=5.8, data=data)
    after = _read_page(event_list=base + [_event(3, "judge", ["snake", "brick", "moon"])], time=8.7, data=data)
    plain = _read_page(event_list=base + [_event(3, "highlight", ["moon"])], time=8.7, data=_make_data())
    if not (before and after and plain):
        return
    good, bad = _read_colour(after["inks"][0]), _read_colour(after["inks"][1])
    harness.check("before the judge no game has a mark on the menu", all(mark is None or mark["shown"] < 0.05 for mark in before["marks"]), str(before["marks"]))
    harness.check("after the judge the good game's name is green", good[1] > 190 and good[1] > good[0] + 40 and good[1] > good[2] + 20, str(after["inks"][0]))
    harness.check("after the judge the bad game's name is amber", bad[0] > 220 and bad[1] > 140 and bad[2] < 130 and bad[0] > bad[1] + 30, str(after["inks"][1]))
    harness.check("the good game has a check mark and the bad game a cross, both shown and drawn as shapes",
                  after["marks"][0]["verdict"] == "good" and after["marks"][0]["shown"] > 0.95 and after["marks"][0]["shapes"] > 4
                  and after["marks"][1]["verdict"] == "bad" and after["marks"][1]["shown"] > 0.95 and after["marks"][1]["shapes"] > 4, str(after["marks"]))
    harness.check("the game without a result is not lit and has no mark", after["inks"][2] == plain["inks"][2]
                  and (after["marks"][2] is None or (after["marks"][2]["verdict"] is None and after["marks"][2]["shown"] < 0.05)), f"{after['inks'][2]} {plain['inks'][2]} {after['marks'][2]}")
    harness.check("the judge changes no name's text and no other part of the menu", after["lineText"] == plain["lineText"] and after["menu"] > 0.95
                  and after["cursorLine"] == 2, f"{after['lineText']} {after['menu']} {after['cursorLine']}")


def test_a_judged_game_stays_lit_for_the_rest_of_the_scene_and_is_dark_on_the_bar_while_the_cursor_stands_on_it():
    # animation 2 moves the cursor to the second game (bad) and judges it, animation 3 moves the cursor away to the third game
    data = _make_judged_data()
    event_list = [_event(1, "show"), _event(2, "highlight", ["brick"]), _event(2, "judge", ["brick"]), _event(3, "highlight", ["moon"])]
    on_bar = _read_page(event_list=event_list, time=5.9, data=data)
    left = _read_page(event_list=event_list, time=8.7, data=data)
    last = _read_page(event_list=event_list, time=9.4, data=data)
    if not (on_bar and left and last):
        return
    dark, lit, still = _read_colour(on_bar["inks"][1]), _read_colour(left["inks"][1]), _read_colour(last["inks"][1])
    harness.check("on the bar the judged name is drawn dark so it reads on the yellow bar, with its mark", sum(dark) < 330 and on_bar["marks"][1]["shown"] > 0.95,
                  f"{on_bar['inks'][1]} {on_bar['marks'][1]}")
    harness.check("when the cursor moves on the judged name is amber", lit[0] > 220 and lit[1] > 140 and lit[2] < 130, str(left["inks"][1]))
    harness.check("the judged name is still amber until the scene's last moment (the whole menu then fades with the scene) and its mark is still there",
                  still == lit and left["marks"][1]["shown"] > 0.95 and last["marks"][1]["shown"] > 0.1, f"{last['inks'][1]} {last['marks'][1]}")


def test_a_scene_without_results_or_judge_draws_no_marks_and_keeps_the_menu_colours():
    data = _make_data()
    for game in data["games"]:
        game.pop("result", None)
    result = _read_page(event_list=[_event(1, "show"), _event(2, "highlight", ["brick"])], time=5.8, data=data)
    if not result:
        return
    harness.check("no game has a mark when no game has a result", all(mark is None for mark in result["marks"]), str(result["marks"]))
    harness.check("the lines keep the menu's two inks: the bar's dark and the cyan",
                  [_read_colour(ink) for ink in result["inks"]] == [(143, 243, 255), (27, 15, 46), (143, 243, 255)], str(result["inks"]))


def _check_select_and_back(format_name: str) -> None:
    # animation 1 shows the machine, 2 selects the first game (its film plays), 3 goes back to the menu
    event_list = [_event(1, "show"), _event(2, "select", ["snake"]), _event(3, "back")]
    menu = _read_page(event_list=event_list, time=2.9, format_name=format_name)
    playing = _read_page(event_list=event_list, time=5.6, format_name=format_name)
    early = _read_page(event_list=event_list, time=4.8, format_name=format_name)
    back = _read_page(event_list=event_list, time=8.7, format_name=format_name)
    if not (menu and playing and early and back):
        return
    width, height = menu["width"], menu["height"]
    harness.check(f"{format_name}: before the select the menu shows, no film does, and the film waits at its first picture",
                  menu["menu"] > 0.95 and all(value < 0.05 for value in menu["films"]) and abs(menu["videos"][0]) < 0.1, str(menu))
    harness.check(f"{format_name}: after the select the first game's film is on the screen and the menu has given way",
                  playing["films"][0] > 0.95 and playing["films"][1] < 0.05 and playing["menu"] < 0.05, f"{playing['films']} {playing['menu']}")
    harness.check(f"{format_name}: the film runs at its own speed once selected", 0.3 < playing["videos"][0] and abs((playing["videos"][0] - early["videos"][0]) - 0.8) < TOLERANCE_S,
                  f"{early['videos'][0]:.2f} s then {playing['videos'][0]:.2f} s")
    harness.check(f"{format_name}: the other games' films stand at their first picture", abs(playing["videos"][1] - 3.0) < 0.1 and abs(playing["videos"][2] - 6.0) < 0.1,
                  str(playing["videos"]))
    zoomed = playing["glass"]["width"] / width
    whole = menu["glass"]["width"] / width
    harness.check(f"{format_name}: the camera is on the screen once a game plays: it fills at least {ZOOMED_SCREEN_MIN_SHARE:.0%} of the frame's width",
                  zoomed >= ZOOMED_SCREEN_MIN_SHARE and _is_inside(playing["glass"], width, height), f"{zoomed:.2f}, {playing['glass']}")
    harness.check(f"{format_name}: on the menu the screen is smaller than when the film plays", whole < zoomed - 0.1, f"{whole:.2f} then {zoomed:.2f}")
    harness.check(f"{format_name}: a back brings the menu again, takes the film away and holds it where it stopped",
                  back["menu"] > 0.95 and all(value < 0.05 for value in back["films"]) and back["videos"][0] < playing["videos"][0] + 1.0
                  and back["videos"][0] > playing["videos"][0] - 0.2, f"{back['menu']} {back['films']} {back['videos']}")
    harness.check(f"{format_name}: a back zooms the camera out to the whole machine", abs(back["glass"]["width"] - menu["glass"]["width"]) < 4,
                  f"{back['glass']['width']:.0f} px then {menu['glass']['width']:.0f} px")


def test_a_select_plays_the_game_on_the_zoomed_screen_and_a_back_returns_to_the_menu_in_a_wide_video():
    _check_select_and_back(format_name="wide")


def test_a_select_plays_the_game_on_the_zoomed_screen_and_a_back_returns_to_the_menu_in_a_tall_video():
    _check_select_and_back(format_name="tall")


@lru_cache(maxsize=1)
def _make_phone_film() -> str:
    """Make a moving test pattern in a phone's tall shape, 390 by 844, like a recording of a game on a phone, and give me its path."""

    path = Path(tempfile.mkdtemp()) / "phone.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=390x844:rate=15:duration=10",
                    "-pix_fmt", "yuv420p", str(path)], check=True, timeout=120)

    return str(path)


def _make_phone_data() -> dict:
    """Give me the example's data with every game's recording a phone's."""

    data = _make_data()
    for game in data["games"]:
        game["src"] = _make_phone_film()

    return data


def test_a_phone_recording_fills_the_tall_frame_on_the_screen_and_the_menu_returns_on_a_back_defect():
    # The defect: in a tall video a game recorded on a phone (390 by 844) played in the machine's wide screen, which the camera
    # shows about 1000 px wide of the frame's 1080, so the phone's picture was a small crop of its middle and its words could not be read.
    # The fix: the screen grows, with the camera on it, to a tall screen as wide as the frame; a back shrinks it to the menu's screen again.
    data = _make_phone_data()
    event_list = [_event(1, "show"), _event(2, "select", ["snake"]), _event(3, "back")]
    menu = _read_page(event_list=event_list, time=2.9, format_name="tall", data=data)
    playing = _read_page(event_list=event_list, time=5.6, format_name="tall", data=data)
    back = _read_page(event_list=event_list, time=8.7, format_name="tall", data=data)
    if not (menu and playing and back):
        return
    width, height = playing["width"], playing["height"]
    glass = playing["glass"]
    harness.check(f"the phone's recording is on the screen and fills at least {PHONE_FILM_MIN_WIDTH_SHARE:.0%} of the tall frame's width",
                  playing["films"][0] > 0.95 and glass["width"] >= PHONE_FILM_MIN_WIDTH_SHARE * width, f"{glass['width']:.0f} px of {width}")
    harness.check(f"and at least {PHONE_FILM_MIN_HEIGHT_SHARE:.0%} of its height, inside the frame",
                  glass["height"] >= PHONE_FILM_MIN_HEIGHT_SHARE * height and _is_inside(glass, width, height), f"{glass}")
    harness.check("the screen is taller than wide, as the phone's recording is", glass["height"] > glass["width"], str(glass))
    harness.check(f"the big screen ends above row {CAPTION_STRIP_TOP}, where a Short's burnt captions start, so none lies on the game",
                  glass["bottom"] <= CAPTION_STRIP_TOP + EDGE_PX, f"{glass['bottom']:.0f}")
    harness.check("the machine's cabinet is not drawn over the big screen: every point inside it shows the screen", playing["glassHits"] == 9,
                  f"{playing['glassHits']} of 9")
    harness.check("on the menu the screen is the machine's own wide one, as before", menu["glass"]["width"] > menu["glass"]["height"]
                  and menu["glass"]["width"] < 0.85 * width, str(menu["glass"]))
    harness.check("a back brings the machine's own screen and the menu again", back["menu"] > 0.95 and all(value < 0.05 for value in back["films"])
                  and abs(back["glass"]["width"] - menu["glass"]["width"]) < 4 and abs(back["glass"]["height"] - menu["glass"]["height"]) < 4,
                  f"{back['menu']} {back['films']} {back['glass']} then {menu['glass']}")


WHOLE_FILM_SCRIPT = ("const film = [...document.querySelectorAll('.am-film')].find((one) => Number(getComputedStyle(one).opacity) > 0.9); "
                     "if (!film) { return null; } const backdrop = film.querySelector('.d2v-film-backdrop video'); const video = film.querySelector(':scope > video'); "
                     "return {isWhole: film.classList.contains('is-whole'), fit: getComputedStyle(video).objectFit, "
                     "backdrop: backdrop ? {filter: getComputedStyle(backdrop).filter, second: backdrop.currentTime} : null, second: video.currentTime, "
                     "films: window.D2V.measureLayout().films};")


def test_a_phone_recording_on_the_big_screen_of_a_tall_video_is_shown_whole_on_a_blurred_copy_of_itself_defect():
    # The defect: a phone's film (390 x 844) on the big screen of a Short covered the 1080 x 1920 glass (object-fit: cover), so 9% of its
    # height was cut off at the top and bottom. The fix fits the whole film into the glass with a blurred, darkened copy of it playing in
    # sync behind it, and tells the layout check the size the film is drawn at, so a film shown cut would be reported.
    event_list = [_event(1, "show"), _event(2, "select", ["snake"])]
    case = page_probe.make_case("arcade_machine", _make_phone_data(), event_list, WHOLE_FILM_SCRIPT, time=5.6, resolution=FRAME_SIZE["tall"])
    playing = page_probe.probe([case])[0]
    if not playing:
        return
    harness.check("the film is fitted into the glass whole", playing["isWhole"] and playing["fit"] == "contain", str(playing))
    harness.check("a blurred, darkened copy plays in sync behind it",
                  playing["backdrop"] is not None and "blur" in playing["backdrop"]["filter"] and abs(playing["backdrop"]["second"] - playing["second"]) < 0.05,
                  str(playing))
    film = playing["films"][0]
    harness.check("the layout check is told the film is drawn 887 high-fitted, wholly inside the box that shows it",
                  film["recording"][0] <= film["box"][2] - film["box"][0] + 1 and film["recording"][1] <= film["box"][3] - film["box"][1] + 1, str(playing["films"]))


def test_a_phone_recording_in_a_wide_video_and_a_wide_recording_in_a_tall_video_leave_the_screen_as_it_was():
    phone_in_wide = _read_page(event_list=[_event(1, "show"), _event(2, "select", ["snake"])], time=5.6, format_name="wide", data=_make_phone_data())
    wide_in_tall = _read_page(event_list=[_event(1, "show"), _event(2, "select", ["snake"])], time=5.6, format_name="tall")
    if not (phone_in_wide and wide_in_tall):
        return
    harness.check("a phone's recording in a wide video plays on the wide screen: it is wider than tall",
                  phone_in_wide["films"][0] > 0.95 and phone_in_wide["glass"]["width"] > phone_in_wide["glass"]["height"], str(phone_in_wide["glass"]))
    harness.check("a wide recording in a tall video plays on the wide screen: it is wider than tall, and the camera is on it",
                  wide_in_tall["films"][0] > 0.95 and wide_in_tall["glass"]["width"] > wide_in_tall["glass"]["height"]
                  and wide_in_tall["glass"]["width"] >= ZOOMED_SCREEN_MIN_SHARE * wide_in_tall["width"], str(wide_in_tall["glass"]))


def test_with_the_camera_set_to_still_a_select_leaves_the_machine_whole():
    data = _make_data()
    data["camera"] = "still"
    result = _read_page(event_list=[_event(1, "show"), _event(2, "select", ["snake"])], time=5.6, data=data)
    if not result:
        return
    harness.check("the film plays but the screen stays the size it has on the menu", result["films"][0] > 0.95 and result["glass"]["width"] / result["width"] < 0.5,
                  f"{result['films']} {result['glass']['width']:.0f}")


def test_a_look_moves_the_camera_onto_the_screen_and_back_out_to_the_machine():
    on = _read_page(event_list=[_event(1, "show"), _event(2, "look", ["screen"])], time=5.6)
    out = _read_page(event_list=[_event(1, "show"), _event(2, "look", ["screen"]), _event(3, "look", ["machine"])], time=8.7)
    if not (on and out):
        return
    harness.check("a look at the screen fills the frame with it", on["glass"]["width"] / on["width"] >= ZOOMED_SCREEN_MIN_SHARE, str(on["glass"]))
    harness.check("a look at the machine shows the whole machine again", out["glass"]["width"] / out["width"] < 0.6, str(out["glass"]))


def test_the_credit_lines_wait_for_their_event_and_then_fill_the_screen_in_turn():
    event_list = [_event(1, "show"), _event(2, "select", ["snake"]), _event(3, "credits")]
    before = _read_page(event_list=event_list, time=5.6)
    after = _read_page(event_list=event_list, time=8.7)
    if not (before and after):
        return
    credit_lines = _make_data()["credit"]["lines"]
    harness.check("before the credits event no credit line is on the screen", all(value < 0.05 for value in before["creditLines"]) and before["credits"] < 0.05,
                  str(before["creditLines"]))
    harness.check("after it every line of the credit is on the screen, in the words the data gave",
                  after["credits"] > 0.95 and all(value > 0.95 for value in after["creditLines"]) and after["creditText"] == credit_lines,
                  f"{after['creditLines']} {after['creditText']}")
    harness.check("the film and the menu have given way to the credit screen", all(value < 0.05 for value in after["films"]) and after["menu"] < 0.05,
                  f"{after['films']} {after['menu']}")


def test_the_machine_fills_a_wide_frame_in_height_and_a_tall_frame_in_width():
    wide = _read_page(event_list=[_event(1, "show")], time=2.9, format_name="wide")
    tall = _read_page(event_list=[_event(1, "show")], time=2.9, format_name="tall")
    if not (wide and tall):
        return
    visible_height = min(wide["machineBox"]["bottom"], wide["height"]) - max(wide["machineBox"]["top"], 0)
    harness.check(f"wide: the machine fills at least {MACHINE_MIN_SHARE:.0%} of the frame's height", visible_height >= MACHINE_MIN_SHARE * wide["height"],
                  f"{visible_height:.0f} of {wide['height']}")
    harness.check(f"tall: the machine is at least {MACHINE_MIN_SHARE:.0%} of the frame's width", tall["machineBox"]["width"] >= MACHINE_MIN_SHARE * tall["width"],
                  f"{tall['machineBox']['width']:.0f} of {tall['width']}")
    harness.check("wide: the machine is not wider than the frame", _is_inside({**wide["machineBox"], "top": 0, "bottom": 0}, wide["width"], wide["height"]), str(wide["machineBox"]))


@lru_cache(maxsize=2)
def _render_example(format_name: str) -> Path:
    """Render the contract's example through the program's own steps, with the keyframes and the layout report and no film, and give
    me the scene's folder."""

    example = _read_contract().example
    number_list = sorted({event["animation"] for event in example["events"]})
    spec = {"template": "arcade_machine", "header": "Game night", "web_data": example["data"],
            "animations": [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                            for event in example["events"] if event["animation"] == number]}
                           for number in number_list]}
    scene = {"slug": f"am-{format_name}", "duration": 3.0 * len(number_list) + 0.6,
             "animations": [{"index": number, "start": 3.0 * index, "end": 3.0 * (index + 1)} for index, number in enumerate(number_list)]}
    timeline, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene,
                                                                 resolution=FRAME_SIZE[format_name], fps=FPS)
    harness.check(f"the {format_name} arcade machine scene compiles", report.ok, report.render_summary())
    scene_dir = Path(tempfile.mkdtemp())
    if not report.ok:
        return scene_dir
    if format_name == "tall":
        timeline["presenterFace"] = presenter_place_service.find_scene_presenter_face(
            presenter="young-woman", format_name="shorts", kind_name="video", template="agenda")
    timeline["layoutOnly"] = True
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check(f"the {format_name} arcade machine scene renders", rendered["ok"], rendered["error"])

    return scene_dir


def _check_the_render(format_name: str) -> None:
    scene_dir = _render_example(format_name=format_name)
    keyframe_list = sorted((scene_dir / "keyframes").glob("t*.png"))
    if not keyframe_list:
        harness.check(f"the {format_name} arcade machine render left its keyframes", False, str(scene_dir))
        return
    animation_count = len({event["animation"] for event in _read_contract().example["events"]})
    harness.check(f"{format_name}: the render keeps one picture per animation", len(keyframe_list) == animation_count,
                  f"{len(keyframe_list)} of {animation_count}")
    last = np.asarray(Image.open(keyframe_list[-1]).convert("RGB")).astype(int)
    harness.check(f"{format_name}: the last picture is drawn, not an empty frame", float(last.std()) > 20.0, f"spread {last.std():.1f}")
    layout_report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check(f"{format_name}: the scene check finds no fault in the machine's layout", layout_report.ok,
                  str([(finding.code, finding.detail) for finding in layout_report.findings])[:800])
    text_list = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"][-1]["texts"]
    width, height = FRAME_SIZE[format_name]
    off_frame = [text["id"] for text in text_list if text["box"][3] > text["box"][1]
                 and (text["box"][0] < -EDGE_PX or text["box"][1] < -EDGE_PX or text["box"][2] > width + EDGE_PX or text["box"][3] > height + EDGE_PX)]
    harness.check(f"{format_name}: no word stands outside the frame", not off_frame, str(off_frame))
    if format_name == "tall":
        small_list = [f"{text['id']} {text['screenLineHeightPx'] / 1.2:.0f} px" for text in text_list
                      if text["id"] not in ("header", "credits") and text["text"] and text["box"][3] > text["box"][1]
                      and text["screenLineHeightPx"] / 1.2 < TALL_MIN_WORD_PX - 0.5]
        harness.check("tall: every word of the machine is at least 44 px, as a phone reads", not small_list, str(small_list))


def test_a_wide_render_keeps_everything_inside_the_frame_and_passes_the_layout_check():
    _check_the_render(format_name="wide")


def test_a_tall_render_keeps_everything_inside_the_frame_and_passes_the_layout_check():
    _check_the_render(format_name="tall")


def _count_pixels_near(pixels: np.ndarray,
                       box: list[float],
                       colour: tuple[int, int, int]) -> int:
    """Give me how many pixels inside a box of a frame are drawn in `colour`."""

    left, top, right, bottom = (int(round(value)) for value in box)
    window = pixels[max(top, 0):bottom, max(left, 0):right]

    return int((np.sqrt(((window - np.array(colour, dtype=float)) ** 2).sum(axis=2)) < COLOUR_DISTANCE).sum())


def _check_the_stills(format_name: str) -> None:
    # the example's animations: 1 shows the machine, 2 plays the first game, 3 goes back and highlights the second game, 4 plays it,
    # 5 goes back, 6 plays the third, 7 shows the credit screen
    scene_dir = _render_example(format_name=format_name)
    keyframe_list = sorted((scene_dir / "keyframes").glob("t*.png"))
    if len(keyframe_list) < 7:
        harness.check(f"{format_name}: the render left a picture for each animation of the example", False, str(len(keyframe_list)))
        return
    picture_list = [np.asarray(Image.open(path).convert("RGB")).astype(float) for path in keyframe_list]
    width, height = FRAME_SIZE[format_name]
    middle = (slice(height // 5, height * 4 // 5), slice(width // 5, width * 4 // 5))
    menu, film, credit = picture_list[2], picture_list[1], picture_list[6]
    distance = lambda first, second: float(np.abs(first[middle] - second[middle]).mean())
    harness.check(f"{format_name}: the menu, the film and the credit screen are three different pictures",
                  distance(menu, film) > 12 and distance(menu, credit) > 12 and distance(film, credit) > 12,
                  f"{distance(menu, film):.1f} {distance(menu, credit):.1f} {distance(film, credit):.1f}")
    text_list = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"][2]["texts"]
    line_box = {text["id"]: text["box"] for text in text_list if text["id"].startswith("game:")}
    harness.check(f"{format_name}: the menu's snapshot lists the three game names", sorted(line_box) == ["game:brick", "game:moon", "game:snake"], str(sorted(line_box)))
    if len(line_box) != 3:
        return
    around = lambda box: [box[0] - 20, box[1] - 6, box[2] + 20, box[3] + 6]
    chosen = _count_pixels_near(menu, around(line_box["game:brick"]), HIGHLIGHT_RGB)
    other = _count_pixels_near(menu, around(line_box["game:snake"]), HIGHLIGHT_RGB)
    harness.check(f"{format_name}: the second game's line is the one drawn in the highlight colour", chosen > 5 * max(other, 1) and chosen > 200,
                  f"second line {chosen} px, first line {other} px")
    film_pixels = film[middle]
    harness.check(f"{format_name}: the film fills the middle of the frame with its own picture, not the dark menu", float(film_pixels.std()) > 25.0 and float(film_pixels.mean()) > 35.0,
                  f"spread {film_pixels.std():.1f}, mean {film_pixels.mean():.1f}")
    credit_text = {text["id"]: text["box"] for text in json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))["snapshots"][6]["texts"]
                   if text["id"].startswith("credit:")}
    harness.check(f"{format_name}: the credit screen's snapshot lists the credit lines", len(credit_text) == len(_make_data()["credit"]["lines"]), str(sorted(credit_text)))


def test_a_wide_render_draws_the_menu_with_the_second_game_lit_the_film_and_the_credit_screen():
    _check_the_stills(format_name="wide")


def test_a_tall_render_draws_the_menu_with_the_second_game_lit_the_film_and_the_credit_screen():
    _check_the_stills(format_name="tall")
