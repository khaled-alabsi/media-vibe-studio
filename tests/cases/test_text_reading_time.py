"""Reading time of a web template's texts: every text must stay on the screen for (characters / 15) + 1.5 seconds. The
page runner writes which texts were on the screen when (`shownTexts` in the layout report); the scene validator judges
it. The unit cases hand it a report in the shape the runner writes; the one integration case renders a real scene."""

import json
import logging
import tempfile
from pathlib import Path
from types import SimpleNamespace

from support import harness

from schemas.visual_spec import VisualSpec
from services import scene_build_service
from services import scene_render_service
from services import timeline_compile_service
from validators import scene_validator

SLUG = "s03-reading"
SAMPLE_GAP_S = 0.1667                                         # the runner's gap between two samples at 30 fps
SCENE_S = 8.0
SENTENCE = "Client sends a SYN to the server"                 # 26 characters without spaces: 3.2 s to read


def _shown(words: dict[str, str],
           change_list: list[tuple[float, list[str]]],
           end_s: float = SCENE_S) -> dict:
    """The `shownTexts` entry of a layout report: the moments the set of shown ids changed, and what each id said."""

    return {"stepSeconds": SAMPLE_GAP_S, "endSeconds": end_s, "words": words,
            "changes": [{"time": time, "ids": id_list} for time, id_list in change_list]}


def _judge(shown: dict | None,
           template: str = ""):
    """Write a layout report holding `shown` (none: the shape of a Manim scene's report), and the scene's template when
    given, and judge it."""

    scene_dir = Path(tempfile.mkdtemp()) / SLUG
    scene_dir.mkdir(parents=True)
    if template:
        (scene_dir / "timeline.json").write_text(json.dumps({"template": template}), encoding="utf-8")
    layout = {"snapshots": [], "crossings": []}
    if shown is not None:
        layout["shownTexts"] = shown
    (scene_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(json.dumps(layout), encoding="utf-8")

    return scene_validator.validate_layout_file(scene_dir, 24)


def test_a_text_that_leaves_before_it_can_be_read_is_refused_with_how_long_it_stayed_and_needs():
    shown = _shown({"label:a": SENTENCE}, [(0.0, []), (2.0, ["label:a"]), (3.0, [])])
    report = _judge(shown)
    harness.check("the short stay is refused under its own code", harness.codes(report) == {"TEXT_READ_TOO_SHORT"},
                  str(harness.codes(report)))
    harness.check("the finding names the words, how long they stayed and how long they need",
                  report.findings[0].detail == "'Client sends a SYN to the server' is on the screen for 1.0 s from "
                  "2.0 s, but its 26 characters need 3.2 s to read", report.findings[0].detail)
    harness.check("the finding says what to do", "keep the words on the screen longer" in report.findings[0].fix
                  and "shorten them" in report.findings[0].fix, report.findings[0].fix)
    harness.check("the check is listed as run", "TEXT_READ_TOO_SHORT" in report.checks_run, str(report.checks_run))


def test_a_text_that_stays_long_enough_passes():
    shown = _shown({"label:a": SENTENCE}, [(0.0, []), (2.0, ["label:a"]), (6.0, [])])
    harness.check("four seconds for 26 characters passes", _judge(shown).ok, str(_judge(shown).as_dict()))


def test_the_gap_between_two_samples_of_the_page_never_refuses_a_text_that_stayed_the_time_it_needs():
    # 26 characters need 3.233 s; the page is sampled every 0.167 s, so a stay measured as 3.1 s may have been 3.27 s
    barely = _shown({"label:a": SENTENCE}, [(0.0, []), (2.0, ["label:a"]), (5.1, [])])
    clearly_short = _shown({"label:a": SENTENCE}, [(0.0, []), (2.0, ["label:a"]), (4.9, [])])
    harness.check("3.1 s measured is within one gap of 3.23 s and passes", _judge(barely).ok)
    harness.check("2.9 s measured is refused", harness.codes(_judge(clearly_short)) == {"TEXT_READ_TOO_SHORT"})


def test_a_number_or_a_sign_passing_by_is_never_refused():
    shown = _shown({"counter": "1.234", "sign": "→", "range": "12 / 40"},
                   [(0.0, ["counter", "sign", "range"]), (0.4, [])])
    harness.check("words with no letter are looked at, not read", _judge(shown).ok, str(_judge(shown).as_dict()))


def test_the_photo_credits_are_never_refused():
    credits = "Photo by Jane Doe, CC BY 2.0 · Photo by John Roe, CC BY-SA 4.0"
    shown = _shown({"credits": credits}, [(0.0, ["credits"]), (1.0, [])])
    harness.check("the credits' line is there for the licence", _judge(shown).ok)


def test_a_text_is_judged_by_its_longest_stay_and_a_text_that_stays_to_the_end_is_counted_to_the_end():
    twice_long = _shown({"label:a": SENTENCE}, [(0.0, ["label:a"]), (1.0, []), (3.0, ["label:a"]), (7.0, [])])
    twice_short = _shown({"label:a": SENTENCE}, [(0.0, ["label:a"]), (1.0, []), (3.0, ["label:a"]), (4.0, [])])
    to_the_end = _shown({"label:a": SENTENCE}, [(0.0, []), (4.0, ["label:a"])])
    late_to_the_end = _shown({"label:a": SENTENCE}, [(0.0, []), (7.5, ["label:a"])])
    harness.check("one long stay among short ones passes", _judge(twice_long).ok)
    harness.check("two short stays are refused", harness.codes(_judge(twice_short)) == {"TEXT_READ_TOO_SHORT"})
    harness.check("four seconds up to the scene's end passes", _judge(to_the_end).ok)
    harness.check("half a second up to the scene's end is refused",
                  harness.codes(_judge(late_to_the_end)) == {"TEXT_READ_TOO_SHORT"})


def test_each_short_text_is_one_finding_and_a_text_with_other_letters_is_counted_the_same_way():
    shown = _shown({"label:a": SENTENCE, "label:b": "ışık şiir", "label:c": "Der Server antwortet"},
                   [(0.0, ["label:a", "label:b"]), (1.0, ["label:c"]), (7.0, [])])
    report = _judge(shown)
    names = sorted(finding.detail.split(" is on the screen")[0] for finding in report.findings)
    harness.check("the Turkish text and the sentence are refused, the German one stays long enough",
                  names == ["'Client sends a SYN to the server'", "'ışık şiir'"], str(names))


def test_kinetic_text_flashes_its_spoken_phrases_and_is_not_judged_for_reading_time():
    shown = _shown({"phrase:1": SENTENCE}, [(0.0, ["phrase:1"]), (0.8, [])])
    harness.check("another template is refused for the same flash", not _judge(shown, template="versus").ok)
    report = _judge(shown, template="kinetic_text")
    harness.check("kinetic_text passes and the check is not listed as run",
                  report.ok and "TEXT_READ_TOO_SHORT" not in report.checks_run, str(report.as_dict()))


def test_a_reading_finding_is_soft_so_a_scene_that_cannot_be_helped_still_stands():
    report = _judge(_shown({"label:a": SENTENCE}, [(0.0, ["label:a"]), (1.0, [])]))
    harness.check("the scene is refused for a repair", not report.ok)
    harness.check("but a last attempt that carries only this finding is acceptable", report.is_acceptable)


def test_a_report_with_no_list_of_shown_texts_is_not_judged_for_reading_time():
    report = _judge(None)
    harness.check("a Manim scene's report passes", report.ok, str(report.as_dict()))
    harness.check("and the check is not listed as run", "TEXT_READ_TOO_SHORT" not in report.checks_run,
                  str(report.checks_run))


def test_a_scene_with_only_a_soft_finding_still_goes_to_the_reviewer_defect():
    # Defect: the review was skipped for every scene whose text check had any finding, so a scene that held only a
    # soft finding (a text gone too soon to read) was never looked at by the reviewer. Fix: only a finding that refuses
    # the scene (not a soft one) skips the review.
    root = Path(tempfile.mkdtemp())
    scene_dir = root / "05_scenes" / SLUG
    scene_dir.mkdir(parents=True)
    layout = {"snapshots": [], "shownTexts": _shown({"label:a": SENTENCE}, [(0.0, ["label:a"]), (1.0, [])])}
    (scene_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(json.dumps(layout), encoding="utf-8")
    asked = []
    context = SimpleNamespace(paths=SimpleNamespace(output_root=root), log=logging.getLogger("reading-time-test"))
    request = SimpleNamespace(inputs={"slug": SLUG, "timing": {"duration": 3.1}})
    outcome = {"ok": True, "media": {"video": {"frames": 93}}}
    original = scene_build_service._review_scene
    scene_build_service._review_scene = lambda ctx, scene_dir, scene_timing, request: asked.append(scene_dir.name)
    try:
        scene_build_service.review_rendered_scene(context, request, outcome)
    finally:
        scene_build_service._review_scene = original
    harness.check("the reviewer is asked about the scene", asked == [SLUG], str(asked))


def test_a_real_render_reports_the_texts_on_the_screen_and_the_check_reads_them():
    """Integration: a scene rendered for real writes `shownTexts`, and its title is on the screen from the first moment."""

    spec = {"template": "versus", "header": "Benchmarking",
            "web_data": {"sides": [{"id": "haiku", "name": "Claude Haiku"}, {"id": "qwen", "name": "Qwen3.6 IQ3_XXS"}]},
            "animations": [{"animation": 1, "events": [{"action": "show"}]}]}
    timeline, compile_report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": SLUG, "animations": [{"index": 1, "start": 0.0, "end": 2.0}],
                                          "duration": 2.5}, (1920, 1080), 15)
    harness.check("the scene compiles", timeline is not None and compile_report.ok, compile_report.render_summary())
    work_dir = Path(tempfile.mkdtemp())
    timeline["layoutOnly"] = True
    (work_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=work_dir / "timeline.json", scene_dir=work_dir)
    harness.check("the scene renders", rendered["ok"], str(rendered.get("error", ""))[-300:])
    layout = json.loads((work_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    shown = layout["shownTexts"]
    harness.check("the page's samples are five frames apart at the scene's frame rate",
                  abs(shown["stepSeconds"] - 5 / timeline["fps"]) < 0.001 and shown["endSeconds"] > 2.0, str(shown)[:300])
    harness.check("the title's words are recorded", shown["words"].get("header") == "Benchmarking", str(shown["words"]))
    harness.check("the title is on the screen in the first samples",
                  any("header" in change["ids"] for change in shown["changes"][:2]), str(shown["changes"][:3]))
