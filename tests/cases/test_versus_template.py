"""The versus tool: two contenders face to face. Each case builds the scene a form would save, opens the tool's page in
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
ANIMATION_S = 2.0
DATA = {"sides": [{"id": "haiku", "name": "Claude Haiku", "note": "In the cloud", "result": "Every page works"},
                  {"id": "qwen", "name": "Qwen3.6 IQ3_XXS", "note": "On my PC", "result": "Submit does nothing",
                   "result_kind": "bad"}],
        "stake": "Build a purchase-request app"}
# what the page shows: each side's box, the word between and the stake, which side is lit, which badges are seen
READ_PAGE = ("() => { const box = (element) => { const rect = element.getBoundingClientRect(); "
             "return [Math.round(rect.left), Math.round(rect.top), Math.round(rect.right), Math.round(rect.bottom)]; }; "
             "const sides = [...document.querySelectorAll('.vs-side')]; "
             "return {sides: sides.map(box), between: box(document.querySelector('.vs-between')), "
             "stake: box(document.querySelector('.vs-stake')), "
             "lit: sides.filter((side) => side.classList.contains('is-lit')).map((side) => side.dataset.side), "
             "results: [...document.querySelectorAll('.vs-result')].map((badge) => Number(getComputedStyle(badge).opacity) > 0.9)}; }")


READ_PANELS = ("() => [...document.querySelectorAll('.vs-panel')].map((panel) => { const rect = panel.getBoundingClientRect(); "
               "return [Math.round(rect.width), Math.round(rect.height)]; })")
RECORDING_SHAPE = 1440 / 900                 # the sample recording's own width to height
# each side's picture and badge: their boxes, top and bottom
READ_BADGES = ("() => [...document.querySelectorAll('.vs-side')].map((side) => { const box = (element) => { "
               "const rect = element.getBoundingClientRect(); return [Math.round(rect.top), Math.round(rect.bottom)]; }; "
               "return {panel: box(side.querySelector('.vs-panel')), badge: box(side.querySelector('.vs-result'))}; })")


def _build_job(resolution: tuple[int, int], seek: float, data: dict = DATA, expression: str = READ_PAGE) -> dict:
    spec = {"template": "versus", "header": "Benchmarking", "web_data": data,
            "animations": [{"animation": 1, "events": [{"action": "show"}]},
                           {"animation": 2, "events": [{"action": "result"}]},
                           {"animation": 3, "events": [{"action": "highlight", "targets": ["haiku"]}]}]}
    animation_list = [{"index": index, "start": (index - 1) * ANIMATION_S, "end": index * ANIMATION_S} for index in (1, 2, 3)]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-versus", "animations": animation_list, "duration": 3 * ANIMATION_S + 0.5},
        resolution, 15)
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


def _is_apart(first: list[int], second: list[int]) -> bool:
    return first[2] <= second[0] or second[2] <= first[0] or first[3] <= second[1] or second[3] <= first[1]


def test_the_two_sides_stand_apart_with_the_word_between_them_wide_and_tall() -> None:
    wide, tall = _probe([_build_job(resolution=(1920, 1080), seek=1.9), _build_job(resolution=(1080, 1920), seek=1.9)])
    for name, page, axis in (("wide", wide, 0), ("tall", tall, 1)):
        left, right = page["sides"]
        harness.check(f"{name}: the two sides do not overlap", _is_apart(left, right), str(page))
        middle = (page["between"][axis] + page["between"][axis + 2]) / 2
        harness.check(f"{name}: the word between stands between the sides",
                      left[axis + 2] <= middle <= right[axis], str(page))
        harness.check(f"{name}: the stake stands under both sides", page["stake"][1] >= max(left[3], right[3]), str(page))


def test_a_show_that_names_the_word_between_and_the_stake_is_accepted_defect() -> None:
    # The defect: the page offers `between` and `stake` as targets of show, and the scene check then refused the scene
    # ("versus: `show` names between"): it knew only the ids of the scene's data, not the names the tool offers itself.
    spec = {"template": "versus", "header": "Benchmarking", "web_data": DATA,
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["haiku"]}]},
                           {"animation": 2, "events": [{"action": "show", "targets": ["between", "qwen"]}]},
                           {"animation": 3, "events": [{"action": "show", "targets": ["stake"]}]}]}
    animation_list = [{"index": index, "start": (index - 1) * ANIMATION_S, "end": index * ANIMATION_S} for index in (1, 2, 3)]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-versus", "animations": animation_list, "duration": 3 * ANIMATION_S + 0.5},
        (1920, 1080), 15)
    harness.check("the scene is accepted", timeline is not None and report.ok, report.render_summary())
    # the other side: a name that is neither an id of the data nor one the tool offers is still refused
    wrong_spec = {**spec, "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["nobody"]}]}]}
    _, wrong_report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(wrong_spec), {"slug": "s01-versus", "animations": animation_list[:1], "duration": ANIMATION_S + 0.5},
        (1920, 1080), 15)
    wrong_detail_list = [finding.detail for finding in wrong_report.findings]
    harness.check("a show naming an unknown part is refused", any("names nobody" in detail for detail in wrong_detail_list),
                  str(wrong_detail_list))


def test_two_recordings_in_a_wide_video_are_large_and_have_no_black_band_defect() -> None:
    # The defect: each recording's panel filled its side's whole height, so a 1440 x 900 recording in a wide video sat
    # in a nearly square box with black bands above and below it, and the room for the VS took 16% of the width. A
    # recording's panel now takes the recording's own shape, and the VS takes 11%.
    data = {**DATA, "sides": [{**side, "src": "sample:screen-recording.mp4"} for side in DATA["sides"]]}
    (panel_list,) = _probe([_build_job(resolution=(1920, 1080), seek=1.9, data=data, expression=READ_PANELS)])
    for width, height in panel_list:
        harness.check("a recording's panel has the recording's own shape", abs(width / height - RECORDING_SHAPE) < 0.02,
                      str(panel_list))
        # before: 723 of 1920 pixels (37.7%); now 766 (39.9%)
        harness.check("a recording spans at least 39% of the video's width", width >= 0.39 * 1920, str(panel_list))


def test_in_a_tall_video_the_badge_stands_under_the_picture_and_in_a_wide_one_on_it_defect() -> None:
    # The defect: in a tall video each side's picture is small, and the badge on its lower edge covered the card's
    # letters and most of the recording, its words broken over three lines. A tall video now puts the badge under the
    # picture; a wide one keeps it on the picture's lower edge.
    data = {**DATA, "sides": [DATA["sides"][0], {**DATA["sides"][1], "src": "sample:screen-recording.mp4"}]}
    tall, wide = _probe([_build_job(resolution=(1080, 1920), seek=3.9, data=data, expression=READ_BADGES),
                         _build_job(resolution=(1920, 1080), seek=3.9, data=data, expression=READ_BADGES)])
    for side in tall:
        harness.check("tall: the badge stands under the picture", side["badge"][0] >= side["panel"][1], str(tall))
        # one line of 48 px words is about 80 px high with its padding; three lines were 190
        harness.check("tall: the badge's words stay on one line", side["badge"][1] - side["badge"][0] < 110, str(tall))
    for side in wide:
        harness.check("wide: the badge stands on the picture's lower edge",
                      side["panel"][0] < side["badge"][0] and side["badge"][1] <= side["panel"][1], str(wide))


def test_a_tall_video_gives_the_recording_the_room_and_the_word_between_its_own_defect() -> None:
    # The defect: in a tall video the recording was a thumbnail 270 px wide, and the VS lay on the words above and under it.
    # Fix: a side's badge and its line share one row, a card beside a recording leaves the recording the height, and the VS has a gap of its own.
    read_words = ("() => { const box = (element) => { const rect = element.getBoundingClientRect(); return {left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom}; }; "
                  "const vs = box(document.querySelector('.vs-between')); const lies = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom; "
                  "return {width: Math.round(document.querySelector('.vs-panel.is-recording').getBoundingClientRect().width), "
                  "covered: [...document.querySelectorAll('.vs-name, .vs-note, .vs-result, .vs-panel')].filter((part) => lies(box(part), vs)).map((part) => part.className)}; }")
    recording = {"src": "sample:screen-recording.mp4"}
    one, both = _probe([_build_job(resolution=(1080, 1920), seek=3.9, expression=read_words, data={**DATA, "sides": side_list})
                        for side_list in ([DATA["sides"][0], {**DATA["sides"][1], **recording}], [{**side, **recording} for side in DATA["sides"]])])
    harness.check("a recording beside a card spans more than half of the screen", one["width"] > 540, str(one))
    harness.check("each of two recordings spans more than a third of the screen", both["width"] > 360, str(both))
    harness.check("the word between lies on nothing", one["covered"] == [] and both["covered"] == [], str([one, both]))


def test_the_results_come_on_with_result_and_only_the_named_side_is_lit() -> None:
    before, result, lit = _probe([_build_job(resolution=(1920, 1080), seek=1.9),
                                   _build_job(resolution=(1920, 1080), seek=3.9),
                                   _build_job(resolution=(1920, 1080), seek=5.9)])
    harness.check("no badge shows before the result", before["results"] == [False, False], str(before))
    harness.check("both badges show after the result", result["results"] == [True, True], str(result))
    harness.check("no side is lit before the highlight", result["lit"] == [], str(result))
    harness.check("only Claude Haiku is lit after the highlight", lit["lit"] == ["haiku"], str(lit))
