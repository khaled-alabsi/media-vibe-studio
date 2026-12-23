"""The line under a scene's title: a web tool's scene can carry a smaller line under its title ("Benchmarking", and under
it the models compared). Each case builds the scene a form would save, opens a tool's page in a browser through the page
probe (`support/web_page_probe.mjs`) and reads where the title and its line stand."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness
from support.page_probe import TALL, make_case, probe

import config
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "renderer"))
import event_timing  # noqa: E402  the renderer's own placing of each event's start second
import theme  # noqa: E402  the looks' colours

PROBE = Path(__file__).resolve().parent.parent / "support" / "web_page_probe.mjs"
ANIMATION_S = 2.0
WIDE_CONTENT_TOP_PX = 142                    # page_kit.js: where a wide video's content starts
LINE_WORDS = "Claude Haiku and Qwen3.6 IQ3_XXS"
DATA = {"sides": [{"id": "haiku", "name": "Claude Haiku"}, {"id": "qwen", "name": "Qwen3.6 IQ3_XXS"}]}
# what the page shows: the title's own text, the line's text, and the boxes of the title's first line and of the line
READ_HEADER = ("() => { const header = document.querySelector('.d2v-header'); const line = header.querySelector('.d2v-header-line'); "
               "const box = (element) => { const rect = element.getBoundingClientRect(); return [Math.round(rect.top), Math.round(rect.bottom)]; }; "
               "const range = document.createRange(); range.setStart(header.firstChild, 0); range.setEnd(header.firstChild, header.firstChild.length); "
               "const title = range.getBoundingClientRect(); "
               "return {title: header.firstChild.textContent, titleBox: [Math.round(title.top), Math.round(title.bottom)], "
               "line: line ? line.textContent : null, lineBox: line ? box(line) : null, "
               "contentTop: window.D2V.contentArea().top, "
               "sidesTop: Math.min(...[...document.querySelectorAll('.vs-side')].map((side) => Math.round(side.getBoundingClientRect().top)))}; }")
CONTENT_GAP_UNDER_LINE_PX = 32               # page_kit.js: the content starts this far under the line


def _compile(header_line: str) -> tuple[dict | None, object]:
    spec = {"template": "versus", "header": "Benchmarking", "header_line": header_line, "web_data": DATA,
            "animations": [{"animation": 1, "events": [{"action": "show"}]}]}
    animation_list = [{"index": 1, "start": 0.0, "end": ANIMATION_S}]

    return timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-versus", "animations": animation_list, "duration": ANIMATION_S + 0.5},
        (1920, 1080), 15)


def _probe_header(header_line: str) -> dict:
    timeline, report = _compile(header_line=header_line)
    assert timeline is not None and report.ok, report.render_summary()
    timeline = event_timing.place_event_starts(timeline=timeline)
    theme.apply_style("dark")
    style = dict(theme.STYLES["dark"])
    style["NAME"] = "dark"
    style["HEADER"] = theme.find_header_colour()
    job = {"templatesDir": str(config.WEB_TEMPLATES_DIR), "timeline": timeline, "style": style, "seek": 1.9,
           "expression": READ_HEADER}
    with tempfile.TemporaryDirectory() as folder:
        jobs_path = Path(folder) / "jobs.json"
        output_path = Path(folder) / "results.json"
        jobs_path.write_text(json.dumps([job]), encoding="utf-8")
        run = subprocess.run(["node", str(PROBE), "--jobs", str(jobs_path), "--output", str(output_path)],
                             capture_output=True, text=True, timeout=300, cwd=str(config.PLAYBOOK_ROOT))
        assert run.returncode == 0, run.stderr[-600:]
        (answer,) = json.loads(output_path.read_text(encoding="utf-8"))
    assert "error" not in answer, answer["error"]

    return answer["value"]


def test_a_line_under_the_title_stands_under_it_and_above_the_content() -> None:
    page = _probe_header(header_line=LINE_WORDS)
    harness.check("the title keeps its own words", page["title"] == "Benchmarking", str(page))
    harness.check("the line shows its words", page["line"] == LINE_WORDS, str(page))
    harness.check("the line stands under the title", page["lineBox"][0] >= page["titleBox"][1], str(page))
    harness.check("the line ends above the content", page["lineBox"][1] <= page["contentTop"], str(page))


def test_the_content_starts_well_under_the_line_defect() -> None:
    # The defect: the content started at 142 px whether or not the title had a line under it, so two contender cards
    # that fill the height put their names 14 px under the line, pressed against it. The content now starts 32 px
    # under the line.
    page = _probe_header(header_line=LINE_WORDS)
    harness.check("the content starts 32 px under the line",
                  page["contentTop"] >= page["lineBox"][1] + CONTENT_GAP_UNDER_LINE_PX - 1, str(page))
    harness.check("the contenders stand in the content, under the line",
                  page["sidesTop"] >= page["lineBox"][1] + CONTENT_GAP_UNDER_LINE_PX - 1, str(page))


def test_a_scene_with_no_line_draws_none_and_keeps_its_content_where_it_was() -> None:
    page = _probe_header(header_line="")
    harness.check("no line is drawn", page["line"] is None, str(page))
    harness.check("the content starts where it always did", page["contentTop"] == WIDE_CONTENT_TOP_PX, str(page))


def test_a_tall_title_ends_before_the_frame_edge_and_before_the_presenter_defect() -> None:
    # Defect: a tall title was kept on one line up to the frame's edge, so it ran under the presenter's round face, and a very long one left the frame.
    # Fix: it shrinks to the room it has, before her face too, and wraps when its smallest letters are still too wide.
    script = ("const header = document.querySelector('.d2v-header'); const {left, right, bottom} = header.getBoundingClientRect(); "
              "return {left, right, bottom, size: parseFloat(getComputedStyle(header).fontSize), contentTop: window.D2V.contentArea().top};")
    face = {"left": 784, "top": 220, "right": 984, "bottom": 420, "contentTop": 444, "titleRight": 760}
    medium, long_title = "How many cups sold on the busy street", "How many cups of coffee the four stands sold on the busy market street in June"
    case_list = []
    for title, presenter_face in (("Coffee", None), (medium, None), (long_title, None), ("Coffee", face), (medium, face), (long_title, face)):
        case = make_case("versus", DATA, [(1, {"action": "show"})], script, resolution=TALL)
        case["timeline"].update({"title": title} if presenter_face is None else {"title": title, "presenterFace": presenter_face})
        case_list.append((title, presenter_face, case))
    for (title, presenter_face, _), found in zip(case_list, probe([case for _, _, case in case_list])):
        if found:
            name = f"“{title[:24]}”{' beside her face' if presenter_face else ''}"
            harness.check(f"{name} ends in its room", found["right"] <= (face["titleRight"] if presenter_face else TALL[0] - 120) + 1, str(found))
            harness.check(f"{name} is readable and above the content", found["size"] >= 40 and found["bottom"] <= found["contentTop"] + 1, str(found))


def test_a_line_longer_than_60_characters_is_refused() -> None:
    timeline, report = _compile(header_line="x" * (timeline_compile_service.MAX_HEADER_LINE_CHARS + 1))
    detail_list = [finding.detail for finding in report.findings]
    harness.check("the scene is refused for its line", timeline is None or not report.ok, str(detail_list))
    harness.check("the refusal names the line", any("line under the header" in detail for detail in detail_list),
                  str(detail_list))
