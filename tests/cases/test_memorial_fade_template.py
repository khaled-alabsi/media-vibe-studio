"""The `memorial_fade` web template: while the name, the years and the place rise in on the paper, no line's box ever lies
over another line's, since the scene check reads the boxes of words a mask still hides and refuses them as laid over each
other."""

import tempfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

from support import harness
from support import page_probe

from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service

DATA = {"src": "resource:photo.png", "face": {"x": 0.35, "y": 0.12, "w": 0.3, "h": 0.25}, "name": "Ada Example", "died": 2016,
        "place": "Connecticut"}
ANIMATION_SECONDS = 9.0
REMEMBER_AT = 0.33
READ_SCRIPT = """
return [...document.querySelectorAll("#words .line > div")].map((element) => {
  const box = element.getBoundingClientRect();
  return {text: element.textContent, top: box.top, bottom: box.bottom};
});
"""


@lru_cache(maxsize=None)
def _write_photo() -> Path:
    """Give me a folder that holds `photo.png`, a tall picture of 1200 by 2000 pixels."""

    folder = Path(tempfile.mkdtemp())
    Image.new(mode="RGB", size=(1200, 2000), color=(120, 110, 100)).save(folder / "photo.png")

    return folder


def _compile() -> tuple[dict | None, ValidationReport]:
    """Compile a `memorial_fade` scene of one animation, `remember` a third of the way in."""

    spec = {"template": "memorial_fade", "header": "", "web_data": DATA,
            "animations": [{"animation": 1, "events": [{"action": "remember", "targets": [], "at": REMEMBER_AT}]}]}
    plan = ScenePlanRequest(template="memorial_fade", cast_dict={}, on_screen_dict={}, resource_dir=_write_photo())
    scene = {"slug": "s01-death", "duration": ANIMATION_SECONDS + 0.6, "animations": [{"index": 1, "start": 0.0, "end": ANIMATION_SECONDS}]}

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, page_probe.TALL, 15, plan)


def test_no_rising_line_of_words_lies_over_another_line_at_any_moment_defect():
    # Defect: each line rose from 110% of its own height below its place, so while the years still rose their box lay
    # over the place's; a Short's death scene was refused "'2016' overlaps 'Connecticut'" whenever its animation ended
    # before the words were all in. Fix: a line rises a quarter of its height, and a clip opens it from its top down.
    timeline, report = _compile()
    harness.check("the scene compiles", report.ok and timeline is not None, str([finding.as_dict() for finding in report.findings]))
    placed = page_probe.event_timing.place_event_starts(timeline=timeline)
    page_probe.theme.apply_style(page_probe.STYLE_NAME)
    look = dict(page_probe.theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = page_probe.theme.find_header_colour()
    time_list = [round(5.0 + 0.1 * step, 2) for step in range(30)]
    state_list = page_probe.probe([{"templatesDir": str(page_probe.PAGES), "timeline": placed, "style": look, "seek": time,
                                    "expression": f"async () => {{{READ_SCRIPT}}}"} for time in time_list])
    overlap_list = []
    for time, line_list in zip(time_list, state_list):
        harness.check(f"the page draws at {time} s", line_list is not None, str(line_list))
        for upper, lower in zip(line_list, line_list[1:]):
            if upper["bottom"] > lower["top"] + 0.5:
                overlap_list.append(f"{time} s: {upper['text']!r} over {lower['text']!r}")
    harness.check("no line's box lies over the next line's while the words rise", overlap_list == [], str(overlap_list[:5]))
