"""The fades at a scene's two ends: every web scene fades out to the page's background over its last moment (the page
kit's `TAIL_FADE_SECONDS`), and fades in from it over its first, so two scenes joined end to end pass through the
background instead of one cutting in at full light. Each case opens a tool's page in a browser through the page probe
(`support/page_probe.py`) and reads the stage's opacity at one moment. It starts a real browser, so a unit run lists
these cases as integration cases; run them directly, or with `D2V_PAGES_UNDER_TEST` set to the pages as they were
before the fix to see the defect case fail first."""

from support import harness
from support import page_probe

TAIL_FADE_SECONDS = 0.5             # page_kit.js: the scene's closing fade, and the opening fade of the same length
DATA = {"sides": [{"id": "haiku", "name": "Claude Haiku"}, {"id": "qwen", "name": "Qwen3.6 IQ3_XXS"}]}
EVENTS = [(1, {"action": "show"})]
READ_STAGE_OPACITY = "return Number(getComputedStyle(document.getElementById('stage')).opacity);"
DARK_OPACITY = 0.05                  # a stage drawn at this or less shows the background, not the scene
LIT_OPACITY = 0.98                   # a stage drawn at this or more is the scene at full light


def _read_stage_opacity_at(seconds_list: list[float]) -> list[float]:
    case_list = [page_probe.make_case("versus", DATA, EVENTS, READ_STAGE_OPACITY, time=seconds) for seconds in seconds_list]

    return page_probe.probe(case_list)


def test_a_scene_fades_in_from_the_background_at_its_start_defect():
    # Defect: every scene faded to black at its end, and the next scene started at full light in one frame, so each scene
    # change cut in hard (constitution rule 36); the rule check of a place Short named all five scene changes.
    # Fix: the page kit fades the stage in over the same seconds it fades it out.
    start, middle, settled = _read_stage_opacity_at([0.0, TAIL_FADE_SECONDS / 2, TAIL_FADE_SECONDS + 0.1])
    harness.check("the scene's first frame shows the background", start is not None and start <= DARK_OPACITY, str(start))
    harness.check("half way through the opening fade the scene is half lit",
                  middle is not None and DARK_OPACITY < middle < LIT_OPACITY, str(middle))
    harness.check("after the opening fade the scene is at full light", settled is not None and settled >= LIT_OPACITY,
                  str(settled))


def test_a_scene_still_fades_out_at_its_end():
    before_fade, end = _read_stage_opacity_at([page_probe.SCENE_SECONDS - TAIL_FADE_SECONDS - 0.1,
                                               page_probe.SCENE_SECONDS - 0.01])
    harness.check("before the closing fade the scene is at full light", before_fade is not None and before_fade >= LIT_OPACITY,
                  str(before_fade))
    harness.check("at the scene's end the stage is dark", end is not None and end <= DARK_OPACITY + 0.05, str(end))
