"""The `transcript_quote` web template: its contract and example hold together, every tool list knows it, and the quote's
words have no field, since the subtitles show them. On the page, the strip comes up at `mark` and stands inside the
Short's safe frame under the chin; the source types in as the strip rises (or earlier, at `source`) and shows whole, on two lines no smaller than
a phone reads; a source too long for the strip and a photo whose chin comes down to the strip are each refused by name."""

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

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "transcript_quote.html"
SAFE_BOTTOM_PX = 420                                          # a Short keeps its content this far above the frame's bottom
LEAST_TEXT_PX = 34                                            # the least a phone reads in a Short
FACE = {"x": 0.4, "y": 0.12, "w": 0.2, "h": 0.2}              # a head in the upper half of a tall photo
LOW_FACE = {"x": 0.4, "y": 0.45, "w": 0.2, "h": 0.25}         # a chin at 70% of the height, below the strip's top
SOURCE = "Radio interview · 1999 · London"
ANIMATION_SECONDS = 3.0
READ_SCRIPT = """
const strip = document.getElementById("strip");
const source = document.getElementById("source");
const box = strip.getBoundingClientRect();
const lineList = [...source.querySelectorAll(".line")].map((line) => ({text: line.textContent, size: parseFloat(getComputedStyle(line).fontSize),
                                                                     isWhole: line.scrollWidth <= line.clientWidth + 1}));
return {state: window.transcriptQuoteState, isStripShown: getComputedStyle(strip).visibility === "visible",
        strip: {top: box.top, bottom: box.bottom}, isSourceWhole: source.scrollWidth <= source.clientWidth + 1, lines: lineList};
"""


@lru_cache(maxsize=None)
def _write_photo() -> Path:
    """Give me a folder that holds `photo.png`, a tall picture of 1080 by 1920 pixels."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1080, 1920), color=(90, 110, 140)).save(folder / "photo.png")

    return folder


def _compile(face: dict,
             source: str) -> tuple[dict | None, ValidationReport]:
    """Compile a tall `transcript_quote` scene of two sentences: `mark` on the first, `source` on the second."""

    animation_list = [{"index": number, "start": ANIMATION_SECONDS * (number - 1), "end": ANIMATION_SECONDS * number} for number in (1, 2)]
    spec_animation_list = [{"animation": 1, "events": [{"action": "mark", "targets": []}]},
                           {"animation": 2, "events": [{"action": "source", "targets": []}]}]
    spec = {"template": "transcript_quote", "header": "", "web_data": {"src": "resource:photo.png", "face": face, "source": source},
            "animations": spec_animation_list}
    plan = ScenePlanRequest(template="transcript_quote", cast_dict={}, on_screen_dict={}, resource_dir=_write_photo())
    scene = {"slug": "s01-quote", "duration": 2 * ANIMATION_SECONDS + 0.6, "animations": animation_list}

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, page_probe.TALL, 15, plan)


def _read_pages(face: dict,
                source: str,
                time_list: list[float]) -> list[dict]:
    """Open the page on a scene with `face` and `source`, seek to each of `time_list` and give me what it drew, or the page's error."""

    timeline, report = _compile(face=face, source=source)
    harness.check("the scene compiles", report.ok and timeline is not None, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    case_list = [{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                  "expression": f"async () => {{{READ_SCRIPT}}}"} for time in time_list]

    return page_probe.probe_results(case_list)


def test_the_contract_and_example_hold_together_every_tool_list_knows_it_and_the_quotes_words_have_no_field():
    contract = web_template_contract_service.load_web_template_contracts()["transcript_quote"]
    report = ValidationReport(subject="transcript_quote")
    web_template_contract_service.check_scene(template="transcript_quote", scene_data=contract.example["data"],
                                              events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the actions are mark and source", sorted(contract.actions) == ["mark", "source"], str(sorted(contract.actions)))
    page_text = PAGE.read_text(encoding="utf-8")
    harness.check("the page has a branch for each action", all(f'"{action}"' in page_text for action in contract.actions), str(contract.actions))
    field_list = sorted(contract.data_schema["properties"])
    harness.check("the data holds the photo, the face and the source, and no field for the quote's words, which the subtitles show",
                  field_list == ["face", "source", "src"], str(field_list))
    harness.check("the contract tells the scene designer to read the face box off the photo", "photo" in contract.design_notes[0],
                  str(contract.design_notes))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("transcript_quote is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "transcript_quote" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("transcript_quote is offered in a tall video", "transcript_quote" in config.settings.render.tall_templates)
    harness.check("the tool index names transcript_quote", "- `transcript_quote`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))


def test_the_strip_comes_up_inside_the_safe_frame_under_the_chin_and_the_source_types_in_as_it_rises_never_leaving_it_empty_defect():
    # Defect: the source typed in only at its own `source` event, a sentence after `mark`, so two quotation Shorts showed a
    # strip with nothing but its quotation mark for 2.4 s and 3.6 s while the words were spoken. Fix: the source types in
    # the moment the strip has risen; a `source` event only brings it in earlier.
    rising, risen, typed = _read_pages(face=FACE, source=SOURCE, time_list=[0.2, 1.2, 5.5])
    harness.check("every moment draws", all("value" in result for result in (rising, risen, typed)), str([rising, risen, typed])[:600])
    harness.check("while the strip rises nothing of the source is typed yet", rising["value"]["state"]["typed"] < 1,
                  str(rising["value"]["state"]))
    risen_value = risen["value"]
    harness.check("a second after mark, a sentence before `source`, the strip is shown with its source typed whole",
                  risen_value["isStripShown"] and risen_value["state"]["typed"] == 1, str(risen_value["state"]))
    harness.check("the strip stands inside the Short's safe frame", risen_value["strip"]["bottom"] <= page_probe.TALL[1] - SAFE_BOTTOM_PX + 1,
                  str(risen_value["strip"]))
    harness.check("the strip stands under the chin", risen_value["strip"]["top"] > risen_value["state"]["chinY"], str(risen_value))
    harness.check("the source stays typed whole to the scene's end", typed["value"]["state"]["typed"] == 1, str(typed["value"]["state"]))


def test_the_source_shows_whole_on_two_lines_no_smaller_than_a_phone_reads_defect():
    # Defect: on the tall preview the source "Radio interview · 1999 · London" stood on one line wider than the strip, and
    # "London" was cut off. Fix: the source stands on two lines, its kind, then the year and the place, each shrunk to fit.
    result = _read_pages(face=FACE, source=SOURCE, time_list=[5.5])[0]
    value = result["value"]
    harness.check("the whole source fits the strip", value["isSourceWhole"], str(value))
    harness.check("the source stands on two lines, its kind first, then the year and the place",
                  [line["text"] for line in value["lines"]] == ["Radio interview", "1999 · London"], str(value["lines"]))
    harness.check(f"each line shows whole at {LEAST_TEXT_PX} px or more",
                  all(line["isWhole"] and line["size"] >= LEAST_TEXT_PX for line in value["lines"]), str(value["lines"]))


def test_a_source_too_long_for_the_strip_and_a_chin_down_at_the_strip_are_each_refused_by_name():
    long_result = _read_pages(face=FACE, source="Acceptance speech, Academy Awards · 2004 · LA", time_list=[5.5])[0]
    harness.check("a source line too long at 34 px is refused, and the refusal names the line",
                  "Acceptance speech, Academy Awards" in long_result.get("error", ""), str(long_result)[:400])
    low_result = _read_pages(face=LOW_FACE, source=SOURCE, time_list=[5.5])[0]
    harness.check("a photo whose chin stands below the strip's top is refused, and the refusal says to choose a portrait with the head higher",
                  "head higher" in low_result.get("error", ""), str(low_result)[:400])
