"""When what a sentence shows is on screen: the parts one event names come in within a short window after it starts, and
the first sentence's picture is on screen from the scene's first moments even when the voice starts later. Each case
opens a tool's page in a browser through the page probe (`support/page_probe.py`), seeks to a second and reads the cards."""

from support import harness
from support import page_probe

from schemas.visual_spec import VisualSpec
from services import timeline_compile_service

import event_timing  # the page probe put the renderer's folder on the path
import theme

CARD_OPACITIES = "const cards = [...document.querySelectorAll('.pp-card')]; return cards.map((card) => Number(getComputedStyle(card).opacity));"
FOUR_STEPS = {"steps": [{"id": "ask", "title": "Request"}, {"id": "plan", "title": "Plan"}, {"id": "build", "title": "Build"},
                        {"id": "film", "title": "Film"}], "camera_zoom": 0}


def _build_late_voice_case(first_start: float,
                           seek: float) -> dict:
    """Give me a process path scene whose first sentence starts at `first_start` s and shows the first step, and whose
    second sentence, 3 s later, shows the second; read at `seek` s."""

    spec = {"template": "process_path", "header": "How it was made", "web_data": FOUR_STEPS,
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["ask"], "at": 0.0}]},
                           {"animation": 2, "events": [{"action": "show", "targets": ["plan"], "at": 0.0}]}]}
    animation_list = [{"index": 1, "start": first_start, "end": first_start + 2.0},
                      {"index": 2, "start": first_start + 3.0, "end": first_start + 5.0}]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-late-voice", "duration": first_start + 6.0, "animations": animation_list},
        page_probe.WIDE, 15)
    harness.check("the late voice scene compiles", report.ok, str([finding.as_dict() for finding in report.findings]))
    theme.apply_style(page_probe.STYLE_NAME)
    look = dict(theme.STYLES[page_probe.STYLE_NAME])
    look["NAME"] = page_probe.STYLE_NAME
    look["HEADER"] = theme.find_header_colour()

    return {"templatesDir": str(page_probe.PAGES), "timeline": event_timing.place_event_starts(timeline=timeline), "style": look,
            "seek": seek, "expression": f"async () => {{{CARD_OPACITIES}}}"}


def test_the_cards_one_event_names_are_all_in_within_a_second_of_its_start_defect() -> None:
    # The defect: a sentence that named four cards brought them in 0.75 s apart, so the fourth came 2.3 s after the
    # sentence began. The fix: the parts of one event come in within 0.6 s of each other, whatever their number.
    case = page_probe.make_case(template="process_path", data=FOUR_STEPS, time=1.4,
                                event_list=[(1, {"action": "show", "targets": ["ask", "plan", "build", "film"]})],
                                script=CARD_OPACITIES)
    own_step = page_probe.make_case(template="process_path", data=FOUR_STEPS, time=1.4,
                                    event_list=[(1, {"action": "show", "targets": ["ask", "plan", "build", "film"], "step": 0.75})],
                                    script=CARD_OPACITIES)

    opacities, own_step_opacities = page_probe.probe([case, own_step])

    harness.check("1.4 s after the sentence starts, all four cards are on screen",
                  opacities is not None and all(opacity > 0.95 for opacity in opacities), str(opacities))
    harness.check("a `step` the teacher gave is kept: with 0.75 s the fourth card is not on screen yet",
                  own_step_opacities is not None and own_step_opacities[3] < 0.05, str(own_step_opacities))


def test_the_picture_of_the_first_sentence_is_on_screen_while_the_voice_is_still_silent_defect() -> None:
    # The defect: a video opens with 2 s of silence before the first word, and the first card came in only with that
    # word, so the first 2.5 s of the video showed an empty page. The fix: what the first sentence shows with its first
    # word starts in the scene's first moments; the second sentence's card still comes with its own words.
    before_the_voice, quick_voice, second_card = page_probe.probe([
        _build_late_voice_case(first_start=2.05, seek=1.2),
        _build_late_voice_case(first_start=0.05, seek=0.05),
        _build_late_voice_case(first_start=2.05, seek=3.0),
    ])

    harness.check("1.2 s in, 0.85 s before the first word, the first card is already shown",
                  before_the_voice is not None and before_the_voice[0] > 0.95, str(before_the_voice))
    harness.check("a voice that starts at once starts the card with its first word: nothing is shown at 0.05 s",
                  quick_voice is not None and quick_voice[0] < 0.05, str(quick_voice))
    harness.check("the second sentence's card is not shown before its words, 3 s in",
                  second_card is not None and second_card[1] < 0.05 and second_card[0] > 0.95, str(second_card))
