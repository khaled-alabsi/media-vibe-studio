"""The lineup tool: three to five contenders in a row. Each case builds the scene a form would save, opens the tool's page in
a browser through the page probe (`support/web_page_probe.mjs`), seeks to a second and reads what the page shows."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness

import config
from models import video_format
from schemas.visual_spec import VisualSpec
from services import subtitle_image_service
from services import timeline_compile_service

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "renderer"))
import event_timing  # noqa: E402  the renderer's own placing of each event's start second
import theme  # noqa: E402  the looks' colours

PROBE = Path(__file__).resolve().parent.parent / "support" / "web_page_probe.mjs"
CAPTION_STRIP_TOP = subtitle_image_service.find_caption_strip_top(video_format.SHORTS)   # the row a Short's burnt captions start at, less a gap
TALL_TITLE_STRIP_BOTTOM = 340                                 # a tall frame's content area starts here (page_kit.js TALL_CONTENT_TOP_PX)
ANIMATION_S = 4.0
DATA = {"sides": [{"id": "haiku", "name": "Claude Haiku", "note": "In the cloud", "score_of": 14, "score": 13,
                   "result": "13 of 14 branches work"},
                  {"id": "qwen", "name": "Qwen3.6 IQ3_XXS", "note": "On my PC", "score_of": 14, "score": 0,
                   "result": "0 of 14 branches work", "result_kind": "bad"},
                  {"id": "next", "name": "The next model", "note": "Add its numbers"}],
        "stake": "Build a purchase-request app"}
# what the page shows: each side's box and its panel's height, the lit pips of each side, each medal's place
READ_PAGE = ("() => { const box = (element) => { const rect = element.getBoundingClientRect(); "
             "return [Math.round(rect.left), Math.round(rect.top), Math.round(rect.right), Math.round(rect.bottom)]; }; "
             "const sides = [...document.querySelectorAll('.ln-side')]; "
             "return {sides: sides.map(box), panels: sides.map((side) => box(side.querySelector('.ln-panel'))), "
             "pips: sides.map((side) => side.querySelectorAll('.ln-pip.is-on').length), "
             "medals: sides.map((side) => { const medal = side.querySelector('.ln-rank'); "
             "return medal && Number(getComputedStyle(medal).opacity) > 0.9 ? medal.textContent : null; }), "
             "stake: box(document.querySelector('.ln-stake'))}; }")


def _build_job(seek: float, data: dict = DATA, events: list | None = None, expression: str = READ_PAGE,
               look: str = "dark", film_path: Path | None = None, presenter_box: dict | None = None,
               resolution: tuple[int, int] = (1920, 1080)) -> dict:
    """Give me the page job of a lineup scene in `look`. With `film_path`, every side that has a recording plays that
    file; with `presenter_box`, the scene is laid out beside the presenter as a video with one is."""

    event_list = events or [[{"action": "show"}], [{"action": "result"}], [{"action": "rank"}]]
    spec = {"template": "lineup", "header": "Benchmarking", "web_data": data,
            "animations": [{"animation": index + 1, "events": event_list[index]} for index in range(3)]}
    animation_list = [{"index": index, "start": (index - 1) * ANIMATION_S, "end": index * ANIMATION_S} for index in (1, 2, 3)]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-lineup", "animations": animation_list, "duration": 3 * ANIMATION_S + 0.5},
        resolution, 15)
    assert timeline is not None and report.ok, report.render_summary()
    timeline = event_timing.place_event_starts(timeline=timeline)
    if film_path is not None:
        for side in timeline["data"]["sides"]:
            if side.get("src"):
                side["src"] = str(film_path)
    if presenter_box is not None:
        timeline["presenterBox"] = presenter_box
    theme.apply_style(look)
    style = dict(theme.STYLES[look])
    style["NAME"] = look
    style["HEADER"] = theme.find_header_colour()

    return {"templatesDir": str(config.WEB_TEMPLATES_DIR), "timeline": timeline, "style": style, "seek": seek,
            "expression": expression}


def _make_phone_film(folder: str) -> Path:
    """A moving test pattern in a phone's tall shape, 390 by 844, like a recording of an app on a phone."""

    path = Path(folder) / "phone.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=390x844:rate=30:duration=4",
                    "-pix_fmt", "yuv420p", str(path)], check=True, timeout=120)

    return path


def _probe(job_list: list[dict]) -> list:
    with tempfile.TemporaryDirectory() as folder:
        jobs_path = Path(folder) / "jobs.json"
        output_path = Path(folder) / "results.json"
        jobs_path.write_text(json.dumps(job_list), encoding="utf-8")
        run = subprocess.run(["node", str(PROBE), "--jobs", str(jobs_path), "--output", str(output_path)],
                             capture_output=True, text=True, timeout=300, cwd=str(config.PLAYBOOK_ROOT))
        assert run.returncode == 0, run.stderr[-600:]
        answer_list = json.loads(output_path.read_text(encoding="utf-8"))
    for answer in answer_list:
        assert "error" not in answer, answer["error"]

    return [answer["value"] for answer in answer_list]


READ_PARADE = ("() => ({sides: [...document.querySelectorAll('.ln-side')].map((side) => Number(getComputedStyle(side).opacity).toFixed(1)), "
               "chips: [...document.querySelectorAll('.ln-chip')].map((chip) => Number(getComputedStyle(chip).opacity).toFixed(1)), "
               "places: [...document.querySelectorAll('.ln-chip-place')].map((place) => place.textContent), "
               "widths: [...document.querySelectorAll('.ln-side')].map((side) => Math.round(side.getBoundingClientRect().width))})")


def test_a_parade_shows_one_side_at_a_time_full_width_and_the_chips_follow() -> None:
    data = {**DATA, "layout": "parade"}
    events = [[{"action": "show"}], [{"action": "show", "targets": ["qwen"]}], [{"action": "rank"}]]
    first, second, third = _probe([_build_job(seek=3.9, data=data, events=events, expression=READ_PARADE),
                                   _build_job(seek=7.9, data=data, events=events, expression=READ_PARADE),
                                   _build_job(seek=11.9, data=data, events=events, expression=READ_PARADE)])
    harness.check("at the start only the first side is on show", first["sides"] == ["1.0", "0.0", "0.0"], str(first))
    harness.check("each side takes more than half of the video's width", min(first["widths"]) > 1000, str(first))
    harness.check("after the show of the second side only it is on show, and its chip is lit",
                  second["sides"] == ["0.0", "1.0", "0.0"] and second["chips"][1] == "1.0" and second["chips"][0] != "1.0", str(second))
    harness.check("after the rank the chips of the scored sides hold their places",
                  third["places"] == ["1", "2", ""], str(third))


def test_a_slideshow_gives_the_picture_most_of_the_screen_with_recordings() -> None:
    side_list = [{**side, "src": "sample:screen-recording.mp4"} if index < 2 else side for index, side in enumerate(DATA["sides"])]
    data = {**DATA, "sides": side_list, "layout": "slideshow"}
    events = [[{"action": "show"}], [{"action": "result"}], [{"action": "rank"}]]
    expression = ("() => ({panels: [...document.querySelectorAll('.ln-panel')].map((panel) => { const rect = panel.getBoundingClientRect(); "
                  "return [Math.round(rect.width), Math.round(rect.height)]; }), stake: document.querySelectorAll('.ln-stake').length})")
    (page,) = _probe([_build_job(seek=3.9, data=data, events=events, expression=expression)])
    width, height = page["panels"][0]
    harness.check("a recording's picture is more than 1100 pixels wide and 700 high (a parade's is about 800 by 500)",
                  width > 1100 and height > 700, str(page))
    harness.check("a slideshow has no task line under the picture", page["stake"] == 0, str(page))


def test_the_arcade_look_draws_the_names_in_the_pixel_font() -> None:
    expression = ("() => ({font: getComputedStyle(document.querySelector('.ln-name')).fontFamily, "
                  "cls: document.getElementById('stage').className})")
    (page,) = _probe([_build_job(seek=3.9, data={**DATA, "arcade": True}, expression=expression)])
    harness.check("the names use Press Start 2P and the stage wears the arcade class",
                  "Press Start 2P" in page["font"] and "ln-arcade" in page["cls"], str(page))


def test_a_fullscreen_recording_fills_the_whole_frame() -> None:
    side_list = [{**side, "src": "sample:screen-recording.mp4"} for side in DATA["sides"]]
    data = {**DATA, "sides": side_list, "layout": "fullscreen"}
    expression = ("() => { const rect = document.querySelector('.ln-panel').getBoundingClientRect(); "
                  "return {panel: [Math.round(rect.left), Math.round(rect.top), Math.round(rect.right), Math.round(rect.bottom)]}; }")
    (page,) = _probe([_build_job(seek=3.9, data=data, expression=expression)])
    left, top, right, bottom = page["panel"]
    harness.check("the first recording covers the whole 1920 by 1080 frame", (left, top, right, bottom) == (0, 0, 1920, 1080), str(page))


def test_a_phone_film_in_a_fullscreen_lineup_of_a_short_is_shown_whole_on_a_blurred_copy_of_itself_defect() -> None:
    # The defect: a fullscreen lineup covered a Short's 1080 x 1920 frame with a phone film of 390 x 844 (object-fit: cover), so 9% of
    # the film's height was cut off at its top and bottom. The fix shows the whole film with a blurred, darkened copy of it playing in
    # sync behind it, and tells the layout check the size the film is drawn at, so a film shown cut would be reported. In a Short the
    # film is fitted into the band between the name's strip at the top and the caption strip at the bottom, so neither the name nor a
    # burnt caption lies on the game's screen.
    side_list = [{**side, "src": "sample:screen-recording.mp4"} for side in DATA["sides"]]
    data = {**DATA, "sides": side_list, "layout": "fullscreen"}
    expression = ("() => { const panel = document.querySelector('.ln-side .ln-panel'); const film = panel.querySelector(':scope > video'); "
                  "const backdrop = panel.querySelector('.d2v-film-backdrop video'); const name = document.querySelector('.ln-side .ln-name'); "
                  "return {isWhole: panel.classList.contains('is-whole'), fit: getComputedStyle(film).objectFit, "
                  "panel: [panel.offsetLeft, panel.offsetTop, panel.offsetLeft + panel.offsetWidth, panel.offsetTop + panel.offsetHeight], "
                  "name: [name.offsetTop, name.offsetTop + name.offsetHeight], "
                  "backdrop: backdrop ? {filter: getComputedStyle(backdrop).filter, second: backdrop.currentTime} : null, second: film.currentTime, "
                  "films: window.D2V.measureLayout().films}; }")
    with tempfile.TemporaryDirectory() as folder:
        film_path = _make_phone_film(folder)
        (tall,) = _probe([_build_job(seek=3.9, data=data, expression=expression, film_path=film_path, resolution=(1080, 1920))])
        no_captions_job = _build_job(seek=3.9, data=data, expression=expression, film_path=film_path, resolution=(1080, 1920))
        no_captions_job["timeline"]["captionStrip"] = None
        (no_captions,) = _probe([no_captions_job])
        (wide,) = _probe([_build_job(seek=3.9, data=data, expression=expression, film_path=film_path)])
        same_shape_path = Path(folder) / "wide.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=4",
                        "-pix_fmt", "yuv420p", str(same_shape_path)], check=True, timeout=120)
        (same_shape,) = _probe([_build_job(seek=3.9, data=data, expression=expression, film_path=same_shape_path)])

    harness.check("a Short that burns no captions gives the film the height down to the bottom", no_captions["panel"][3] == 1920, str(no_captions))
    harness.check("a phone film in a Short is shown whole, fitted into the frame", tall["isWhole"] and tall["fit"] == "contain", str(tall))
    harness.check("a blurred, darkened copy plays in sync behind it",
                  tall["backdrop"] is not None and "blur" in tall["backdrop"]["filter"] and abs(tall["backdrop"]["second"] - tall["second"]) < 0.05, str(tall))
    band_height = CAPTION_STRIP_TOP - TALL_TITLE_STRIP_BOTTOM
    harness.check("the film's band lies between the name's strip and the caption strip, and the name lies in the strip above it",
                  tall["panel"] == [0, TALL_TITLE_STRIP_BOTTOM, 1080, CAPTION_STRIP_TOP] and tall["name"][1] <= TALL_TITLE_STRIP_BOTTOM, str(tall))
    harness.check("the layout check is told the film is drawn whole, as large as the band allows, and the whole of it shows",
                  [film["recording"][1] for film in tall["films"]] == [band_height]
                  and abs(tall["films"][0]["recording"][0] - band_height * 390 / 844) < 1
                  and tall["films"][0]["box"] == [0, 0, 1080, band_height], str(tall["films"]))
    harness.check("a wide frame shows the phone film whole too, on a blurred copy of it", wide["isWhole"] and wide["fit"] == "contain" and wide["backdrop"] is not None, str(wide))
    harness.check("the layout check is told it is drawn 499 x 1080 and the whole of it shows",
                  wide["films"][0]["recording"][1] == 1080 and wide["films"][0]["box"] == [0, 0, 1920, 1080], str(wide["films"]))
    harness.check("a film within 5% of the frame's shape covers it, with no copy: 16:9 in a wide frame", same_shape["backdrop"] is None and same_shape["fit"] == "cover", str(same_shape))


def test_the_overview_puts_every_side_of_a_slideshow_in_a_small_square_of_one_screen() -> None:
    data = {**DATA, "layout": "slideshow"}
    events = [[{"action": "show"}], [{"action": "result"}], [{"action": "overview"}]]
    expression = ("() => ({sides: [...document.querySelectorAll('.ln-side')].map((side) => { const rect = side.getBoundingClientRect(); "
                  "return [Math.round(rect.left), Math.round(rect.top), Math.round(rect.right), Math.round(rect.bottom)]; }), "
                  "labels: [...document.querySelectorAll('.ln-over-label')].map((label) => Number(getComputedStyle(label).opacity))})")
    (page,) = _probe([_build_job(seek=11.4, data=data, events=events, expression=expression)])
    side_list = page["sides"]
    harness.check("every side is smaller than half the screen's width", all(side[2] - side[0] < 960 for side in side_list), str(page))
    harness.check("every side has its name under its square", all(opacity > 0.9 for opacity in page["labels"]), str(page))


def test_the_sides_stand_in_a_row_apart_and_their_pictures_are_equally_tall() -> None:
    (page,) = _probe([_build_job(seek=3.9)])
    side_list = page["sides"]
    harness.check("the three sides stand left to right without overlapping",
                  all(side_list[index][2] <= side_list[index + 1][0] for index in range(2)), str(page))
    heights = {panel[3] - panel[1] for panel in page["panels"]}
    harness.check("the three pictures are equally tall, also the one of a side with no pips and no result",
                  len(heights) == 1, str(page["panels"]))
    harness.check("the stake stands under every side", page["stake"][1] >= max(side[3] for side in side_list), str(page))


def test_a_card_beside_two_recordings_takes_the_recordings_size_defect() -> None:
    # The defect: a recording's picture took its own shape and a card filled the column's whole height, so the card
    # stood taller and the pips and the badges of the columns did not line up.
    side_list = [{**side, "src": "sample:screen-recording.mp4"} if index < 2 else side for index, side in enumerate(DATA["sides"])]
    (page,) = _probe([_build_job(seek=3.9, data={**DATA, "sides": side_list})])
    width_list = [panel[2] - panel[0] for panel in page["panels"]]
    height_list = [panel[3] - panel[1] for panel in page["panels"]]
    harness.check("the two recordings and the card have the same size, to a pixel of rounding",
                  max(width_list) - min(width_list) <= 1 and max(height_list) - min(height_list) <= 1, str(page["panels"]))


def _read_colour(text: str) -> tuple[int, int, int]:
    """Give me the red, green and blue of a browser's `rgb(r, g, b)` colour text."""

    red, green, blue = (int(part) for part in text[text.index("(") + 1:text.index(")")].split(",")[:3])

    return red, green, blue


def test_a_good_and_a_bad_result_stamp_look_different_in_the_whiteboard_look_defect() -> None:
    # The defect: in the whiteboard look the accent and the cross-out colour are the same red, so a good result and a
    # bad one got the same red stamp and red pips, and only the tick and the cross told them apart. The fix draws a good
    # result in the look's green and keeps red for a bad one, and puts a few sparkles on the good stamp only.
    expression = ("() => [...document.querySelectorAll('.ln-side')].slice(0, 2).map((side) => { const badge = side.querySelector('.ln-result'); "
                  "return {border: getComputedStyle(badge).borderTopColor, sign: getComputedStyle(side.querySelector('.ln-result-sign')).backgroundColor, "
                  "pip: getComputedStyle(side.querySelector('.ln-pip.is-on') || side.querySelector('.ln-pip')).borderTopColor, "
                  "sparkles: badge.querySelectorAll('.ln-sparkle').length}; })")
    (good, bad) = _probe([_build_job(seek=11.9, expression=expression, look="whiteboard")])[0]
    cross_hex = theme.STYLES["whiteboard"]["CROSS_OUT"]
    cross_out = (int(cross_hex[1:3], 16), int(cross_hex[3:5], 16), int(cross_hex[5:7], 16))
    red, green, blue = _read_colour(good["border"])
    harness.check("a good result's stamp is green: its green is well above its red and blue", green > red + 40 and green > blue + 40, str(good))
    harness.check("its tick disc and its lit pips are the same green", _read_colour(good["sign"]) == (red, green, blue)
                  and _read_colour(good["pip"]) == (red, green, blue), str(good))
    harness.check("a bad result's stamp stays in the look's red, the cross-out colour",
                  _read_colour(bad["border"]) == cross_out and _read_colour(bad["sign"]) == cross_out, str(bad))
    harness.check("the good stamp has a few sparkles and the bad one none", good["sparkles"] >= 4 and bad["sparkles"] == 0, str((good, bad)))


def test_a_good_stamp_pops_big_and_a_bad_one_droops_and_settles_tilted_defect() -> None:
    # The defect: both stamps came in with the same plain fade and scale, so a good result looked no happier than a bad
    # one. The fix pops the good stamp big and tilted and lets it settle straight, and lets the bad stamp sink in, sway
    # a few times with less and less swing, and settle a little tilted.
    seconds_list = [5.6 + step * 0.05 for step in range(37)] + [11.9]
    expression = ("async () => { const reads = []; for (const second of " + json.dumps(seconds_list) + ") { await window.D2V.seek(second); "
                  "reads.push([...document.querySelectorAll('.ln-result')].slice(0, 2).map((badge) => { "
                  "const matrix = new DOMMatrix(getComputedStyle(badge).transform); "
                  "return {scale: Math.hypot(matrix.a, matrix.b), turn: Math.atan2(matrix.b, matrix.a) * 180 / Math.PI}; })); } return reads; }")
    (read_list,) = _probe([_build_job(seek=3.9, expression=expression, look="whiteboard")])
    good_scale_list = [read[0]["scale"] for read in read_list]
    bad_scale_list = [read[1]["scale"] for read in read_list]
    good_turn_list = [read[0]["turn"] for read in read_list[:-1]]
    bad_turn_list = [read[1]["turn"] for read in read_list[:-1]]
    harness.check("the good stamp pops to more than 1.15 times its size", max(good_scale_list) > 1.15, str(max(good_scale_list)))
    harness.check("the bad stamp never pops past 1.06 times its size", max(bad_scale_list) < 1.06, str(max(bad_scale_list)))
    harness.check("the good stamp tilts during its pop and ends straight",
                  max(abs(turn) for turn in good_turn_list) > 3 and abs(read_list[-1][0]["turn"]) < 1.5,
                  f"{max(abs(turn) for turn in good_turn_list)} {read_list[-1][0]['turn']}")
    harness.check("the bad stamp sways both ways and ends tilted between 2 and 8 degrees",
                  min(bad_turn_list) < -1 and max(bad_turn_list) > 2 and 2 < read_list[-1][1]["turn"] < 8,
                  f"{min(bad_turn_list)} {max(bad_turn_list)} {read_list[-1][1]['turn']}")


READ_FILMS = ("() => { const box = (element) => { const rect = element.getBoundingClientRect(); "
              "return [Math.round(rect.left), Math.round(rect.top), Math.round(rect.right), Math.round(rect.bottom)]; }; "
              "const sides = [...document.querySelectorAll('.ln-side')]; "
              "return {panels: sides.map((side) => box(side.querySelector('.ln-panel'))), names: sides.map((side) => box(side.querySelector('.ln-name'))), "
              "badges: sides.slice(0, 2).map((side) => box(side.querySelector('.ln-result')))}; }")


def test_phone_films_in_a_row_are_tall_and_the_row_stands_in_the_middle_defect() -> None:
    # The defect: a tall phone film in a row of two or three sides was drawn only about 200 px wide and 435 px high, as
    # the pips, the badge and the note under it took the room. The fix lays the pips and the badge on the film's lower
    # edge and gives the film the height the names leave, about 60% of the frame, and the row of films stands centred in
    # the free part of the frame, also beside the presenter.
    side_list = [{**side, "src": "sample:screen-recording.mp4"} for side in DATA["sides"]]
    with tempfile.TemporaryDirectory() as folder:
        film = _make_phone_film(folder)
        three, two_beside_presenter = _probe([
            _build_job(seek=7.2, data={**DATA, "sides": side_list}, expression=READ_FILMS, film_path=film),
            _build_job(seek=7.2, data={**DATA, "sides": side_list[:2]}, expression=READ_FILMS, film_path=film,
                       presenter_box={"left": 1426, "top": 428, "right": 1920, "bottom": 922})])
    for name, page, free_left, free_right in (("three films", three, 99, 1821), ("two films beside the presenter", two_beside_presenter, 99, 1426)):
        height_list = [panel[3] - panel[1] for panel in page["panels"]]
        harness.check(f"{name}: each film is at least 55% of the 1080 px frame's height", min(height_list) >= 0.55 * 1080, str(page["panels"]))
        harness.check(f"{name}: each film keeps the phone's shape, 390 to 844",
                      all(abs((panel[2] - panel[0]) / (panel[3] - panel[1]) - 390 / 844) < 0.02 for panel in page["panels"]), str(page["panels"]))
        left = min(box[0] for box in page["panels"])
        right = max(box[2] for box in page["panels"])
        harness.check(f"{name}: the row of films' left gap and right gap to the free part are the same to 3 px",
                      abs((left - free_left) - (free_right - right)) <= 3, f"left {left}, right {right}, free {free_left} to {free_right}")
    harness.check("the first film's badge lies on the film, above its lower edge",
                  all(badge[1] >= panel[1] and badge[3] <= panel[3] for badge, panel in zip(three["badges"], three["panels"])),
                  f"{three['badges']} {three['panels']}")


FIVE_SIDES = [{"id": f"side{at}", "name": name, "note": "On my PC", "score_of": 14, "score": 13 - at, "result": f"{13 - at} of 14 work"}
              for at, name in enumerate(("Claude Haiku", "Qwen3.6 IQ3_XXS", "Gemma 4", "The next model", "One more model"))]


def test_the_lights_of_five_contenders_stand_on_one_line_defect() -> None:
    # The defect: with five contenders the last light of each fell on a second line. Fix: the lights share the card's width.
    read_lights = ("() => [...document.querySelectorAll('.ln-side')].map((side) => { const lights = [...side.querySelectorAll('.ln-pip')].map((pip) => pip.getBoundingClientRect()); "
                   "const card = side.querySelector('.ln-panel').getBoundingClientRect(); "
                   "return {lines: new Set(lights.map((light) => Math.round(light.top))).size, share: (lights[lights.length - 1].right - lights[0].left) / card.width}; })")
    many = [{**side, "score_of": 30} for side in FIVE_SIDES]
    for name, side_list in (("14 lights", FIVE_SIDES), ("30 lights", many)):
        for found in _probe([_build_job(seek=2.0, data={"sides": side_list}, expression=read_lights)])[0]:
            harness.check(f"{name} stand on one line inside the card's width", found["lines"] == 1 and 0.7 <= found["share"] <= 1.01, str(found))


def test_a_contender_without_a_note_stands_as_tall_as_the_others_defect() -> None:
    # The defect: a contender with no line under its name (each new one) had a taller card than its neighbours.
    # Fix: beside contenders with such a line, its place stays free.
    read_cards = "() => [...document.querySelectorAll('.ln-panel')].map((panel) => Math.round(panel.getBoundingClientRect().height))"
    side_list = [{**FIVE_SIDES[0], "note": "In the cloud"}, {key: value for key, value in FIVE_SIDES[1].items() if key != "note"}]
    height_list = _probe([_build_job(seek=2.0, data={"sides": side_list}, expression=read_cards)])[0]
    harness.check("both cards are equally tall", height_list[0] == height_list[1], str(height_list))


def test_a_tall_row_stacks_the_contenders_and_every_word_is_readable_defect() -> None:
    # The defect: a lineup was offered for wide videos only, since its columns were 160 px narrow in a tall one.
    # Fix: in a tall video each contender is a row of its own, its picture on the left and its words on the right.
    read_rows = ("() => { const box = (element) => { const rect = element.getBoundingClientRect(); return {name: element.className + ' ' + element.textContent, left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom}; }; "
                 "const parts = [...document.querySelectorAll('.ln-name, .ln-pips, .ln-result, .ln-note, .ln-panel, .ln-stake')].filter((part) => getComputedStyle(part).visibility !== 'hidden' && getComputedStyle(part).display !== 'none'); const boxes = parts.map(box); "
                 "const lies = (a, b) => a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1; "
                 "return {letters: Math.min(...parts.filter((part) => part.matches('.ln-name, .ln-result, .ln-note')).map((part) => parseFloat(getComputedStyle(part).fontSize))), "
                 "covered: boxes.flatMap((a, at) => boxes.slice(at + 1).filter((b) => lies(a, b)).map((b) => a.name + ' / ' + b.name)), "
                 "outside: boxes.filter((one) => one.left < 118 || one.right > 962 || one.bottom > 1502).map((one) => one.name)}; }")
    recording = {"src": "sample:screen-recording.mp4"}
    stake = {"stake": "Build a purchase-request app"}
    case_list = {"two": FIVE_SIDES[:2], "three with a recording": [{**FIVE_SIDES[0], **recording}, *FIVE_SIDES[1:3]], "five": FIVE_SIDES}
    # the badges stand straight at the end of the last animation
    page_list = _probe([_build_job(seek=12.0, data={"sides": side_list, **stake}, expression=read_rows, resolution=(1080, 1920)) for side_list in case_list.values()])
    for name, found in zip(case_list, page_list):
        harness.check(f"{name}: letters of 34 px or more", found["letters"] >= 33.5, str(found["letters"]))
        harness.check(f"{name}: nothing lies on anything", found["covered"] == [], str(found["covered"]))
        harness.check(f"{name}: everything is inside the safe frame", found["outside"] == [], str(found["outside"]))


def test_the_pips_light_up_to_each_score_and_the_medals_follow_the_scores() -> None:
    before, after_result, after_rank = _probe([_build_job(seek=3.9), _build_job(seek=7.9), _build_job(seek=11.9)])
    harness.check("before the result no pip is lit", before["pips"] == [0, 0, 0], str(before))
    harness.check("after the result each side's pips are lit up to its score, a side with no score lights none",
                  after_result["pips"] == [13, 0, 0], str(after_result))
    harness.check("no medal is there before the rank", after_result["medals"] == [None, None, None], str(after_result))
    harness.check("after the rank the best side holds 1, the next 2, and a side with no score has no medal",
                  after_rank["medals"] == ["1", "2", None], str(after_rank))
