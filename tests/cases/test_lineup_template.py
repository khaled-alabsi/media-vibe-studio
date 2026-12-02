"""The lineup tool: three to five contenders in a row. Each case builds the scene a form would save, opens the tool's page in
a browser through the page probe (`support/web_page_probe.mjs`), seeks to a second and reads what the page shows."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness

import config
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "renderer"))
import event_timing  # noqa: E402  the renderer's own placing of each event's start second
import theme  # noqa: E402  the looks' colours

PROBE = Path(__file__).resolve().parent.parent / "support" / "web_page_probe.mjs"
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


def _build_job(seek: float, data: dict = DATA, events: list | None = None, expression: str = READ_PAGE) -> dict:
    event_list = events or [[{"action": "show"}], [{"action": "result"}], [{"action": "rank"}]]
    spec = {"template": "lineup", "header": "Benchmarking", "web_data": data,
            "animations": [{"animation": index + 1, "events": event_list[index]} for index in range(3)]}
    animation_list = [{"index": index, "start": (index - 1) * ANIMATION_S, "end": index * ANIMATION_S} for index in (1, 2, 3)]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-lineup", "animations": animation_list, "duration": 3 * ANIMATION_S + 0.5},
        (1920, 1080), 15)
    assert timeline is not None and report.ok, report.render_summary()
    timeline = event_timing.place_event_starts(timeline=timeline)
    theme.apply_style("dark")
    style = dict(theme.STYLES["dark"])
    style["NAME"] = "dark"
    style["HEADER"] = theme.find_header_colour()

    return {"templatesDir": str(config.WEB_TEMPLATES_DIR), "timeline": timeline, "style": style, "seek": seek,
            "expression": expression}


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


def test_the_pips_light_up_to_each_score_and_the_medals_follow_the_scores() -> None:
    before, after_result, after_rank = _probe([_build_job(seek=3.9), _build_job(seek=7.9), _build_job(seek=11.9)])
    harness.check("before the result no pip is lit", before["pips"] == [0, 0, 0], str(before))
    harness.check("after the result each side's pips are lit up to its score, a side with no score lights none",
                  after_result["pips"] == [13, 0, 0], str(after_result))
    harness.check("no medal is there before the rank", after_result["medals"] == [None, None, None], str(after_result))
    harness.check("after the rank the best side holds 1, the next 2, and a side with no score has no medal",
                  after_rank["medals"] == ["1", "2", None], str(after_rank))
