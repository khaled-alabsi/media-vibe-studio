"""Every animation's real start and end is recorded beside the scene's clip, and an event that starts away from its
cue, or runs past its animation's narration, is a finding the repair loop gets."""

import json
import math
import sys
import tempfile
from pathlib import Path

from manim import Animation, Mobject, Wait

from support import harness

import config
from models import output_contract
from models.run_paths import RunPaths
from models.scene_check_request import SceneCheckRequest
from models.validation_report import ValidationReport
from services import animation_cue_check_service
from services import call_log_service
from services import record_file_service
from services import scene_build_service
from services import scene_render_service
from validators import scene_validator

# the renderer runs as its own process; its recorder and its scene base are called here with its folder on the path
sys.path.append(str(config.PLAYBOOK_ROOT / "renderer"))
import base_scene  # noqa: E402
import play_times  # noqa: E402

SLUG = "s02-cues"
FPS = 30
SPEC = {"template": "bullets", "header": "Points", "bullets": [{"id": "b1", "text": "one"}],
        "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["b1"]}]}]}
GOOD_CALL = {"response": {"outcome": "completed", "parsed": {"x": 1}, "finishReason": "stop", "text": "{}"}}


def _build_times(event_list: list[dict],
                 narration_start: float = 2.0,
                 narration_end: float = 6.0) -> dict:
    """The times file of a scene with one animation, built through the recorder the way the scene base builds it."""

    recorder = play_times.PlayRecorder(fps=FPS, duration_s=8.0)
    recorder.begin_animation(index=1, narration_start_s=narration_start, narration_end_s=narration_end)
    for event in event_list:
        recorder.record_play(event_list=[{"action": event["action"], "targets": event.get("targets", []),
                                          "start": event["cue"]}],
                             start_s=event["start"],
                             end_s=event["end"])

    return recorder.build_document(scene_end_s=8.0)


def _write_times(times: dict) -> Path:
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / animation_cue_check_service.TIMES_FILE).write_text(json.dumps(times), encoding="utf-8")

    return scene_dir


def _check_times(times: dict,
                 tolerance_s: float = 0.1) -> ValidationReport:
    report = ValidationReport("scene")
    animation_cue_check_service.add_cue_findings(report=report, scene_dir=_write_times(times), tolerance_s=tolerance_s)

    return report


def test_the_recorder_writes_each_events_cue_start_and_end_inside_its_animation():
    times = _build_times(event_list=[{"action": "show", "targets": ["b1"], "cue": 2.0, "start": 2.0, "end": 2.8},
                                     {"action": "highlight", "targets": ["b1"], "cue": 4.0, "start": 4.033,
                                      "end": 4.8}])
    animation = times["animations"][0]
    harness.check("the narration window of the animation", (animation["index"], animation["narrationStart"],
                                                            animation["narrationEnd"]) == (1, 2.0, 6.0), str(animation))
    harness.check("each event holds its cue, its real start and its real end",
                  animation["events"] == [{"action": "show", "targets": ["b1"], "cue": 2.0, "start": 2.0, "end": 2.8},
                                          {"action": "highlight", "targets": ["b1"], "cue": 4.0, "start": 4.033,
                                           "end": 4.8}], str(animation["events"]))
    harness.check("the scene's frame rate, narration length and real end are written",
                  (times["fps"], times["duration"], times["sceneEnd"]) == (FPS, 8.0, 8.0), str(times))


def test_an_event_on_its_cue_is_no_finding():
    report = _check_times(times=_build_times(event_list=[{"action": "show", "cue": 2.0, "start": 2.0, "end": 2.8},
                                                       {"action": "hide", "cue": 4.0, "start": 4.033, "end": 4.9}]))
    harness.check("no finding, both checks ran", report.ok and set(report.checks_run) == {"EVENT_OFF_CUE",
                                                                                          "EVENT_PAST_NARRATION"},
                  str(report.as_dict()))


def test_an_event_that_starts_later_than_its_cue_is_a_finding_that_says_how_late():
    report = _check_times(times=_build_times(event_list=[{"action": "highlight", "targets": ["b1"], "cue": 4.0,
                                                          "start": 4.5, "end": 5.3}]))
    harness.check("EVENT_OFF_CUE", harness.codes(report) == {"EVENT_OFF_CUE"}, str(report.as_dict()))
    detail = report.findings[0].detail
    harness.check("the detail names the animation, the event and both times",
                  "animation 1" in detail and "`highlight`" in detail and "4.50 s" in detail
                  and "0.50 s after" in detail and "4.00 s" in detail, detail)
    harness.check("the fix tells what to change in the spec", "`seconds`" in report.findings[0].fix,
                  report.findings[0].fix)


def test_an_event_that_starts_earlier_than_its_cue_is_a_finding_that_says_how_early():
    report = _check_times(times=_build_times(event_list=[{"action": "show", "cue": 4.0, "start": 3.7, "end": 4.5}]))
    harness.check("EVENT_OFF_CUE", harness.codes(report) == {"EVENT_OFF_CUE"}, str(report.as_dict()))
    harness.check("the detail says early", "0.30 s before" in report.findings[0].detail, report.findings[0].detail)


def test_a_start_within_the_tolerance_passes_and_the_tolerance_is_the_one_given():
    times = _build_times(event_list=[{"action": "show", "cue": 4.0, "start": 4.08, "end": 4.9}])
    harness.check("0.08 s late passes at 0.1 s", _check_times(times=times, tolerance_s=0.1).ok)
    harness.check("0.08 s late is a finding at 0.05 s",
                  harness.codes(_check_times(times=times, tolerance_s=0.05)) == {"EVENT_OFF_CUE"})


def test_an_event_that_runs_past_the_end_of_its_animations_narration_is_a_finding():
    report = _check_times(times=_build_times(event_list=[{"action": "send", "targets": ["a", "b"], "cue": 5.5,
                                                          "start": 5.5, "end": 6.9}]))
    harness.check("EVENT_PAST_NARRATION", harness.codes(report) == {"EVENT_PAST_NARRATION"}, str(report.as_dict()))
    detail = report.findings[0].detail
    harness.check("the detail names the event, where it ends and where the narration ends",
                  "`send`" in detail and "6.90 s" in detail and "0.90 s past" in detail and "6.00 s" in detail, detail)


def test_one_finding_per_animation_and_code_names_the_worst_event():
    report = _check_times(times=_build_times(event_list=[{"action": "show", "cue": 2.0, "start": 2.3, "end": 3.0},
                                                         {"action": "hide", "cue": 4.0, "start": 4.9, "end": 5.5},
                                                         {"action": "point", "cue": 5.0, "start": 5.4, "end": 6.0}]))
    harness.check("one EVENT_OFF_CUE for the animation", [finding.code for finding in report.findings]
                  == ["EVENT_OFF_CUE"], str(report.as_dict()))
    harness.check("it names the event that is furthest off", "`hide`" in report.findings[0].detail,
                  report.findings[0].detail)


def test_both_findings_are_soft_so_they_never_refuse_a_scene_on_their_own():
    # a timing slip is worth a repair, but a scene that still slips after its last attempt is kept, not thrown away
    report = _check_times(times=_build_times(event_list=[{"action": "show", "cue": 2.0, "start": 2.6, "end": 6.9}]))
    harness.check("both codes found", harness.codes(report) == {"EVENT_OFF_CUE", "EVENT_PAST_NARRATION"},
                  str(report.as_dict()))
    harness.check("every finding is soft", all(finding.is_soft for finding in report.findings), str(report.as_dict()))
    harness.check("the scene may stand", report.is_acceptable, str(report.as_dict()))


def test_a_scene_with_no_times_file_is_not_judged():
    # a web template's runner writes no times file: nothing was recorded, so nothing is found
    report = ValidationReport("scene")
    animation_cue_check_service.add_cue_findings(report=report, scene_dir=Path(tempfile.mkdtemp()), tolerance_s=0.1)
    harness.check("no finding and no check marked as run", report.ok and report.checks_run == [], str(report.as_dict()))


def test_the_tolerance_is_a_setting_of_a_tenth_of_a_second():
    harness.check("render.cue_tolerance_s", config.settings.render.cue_tolerance_s == 0.1,
                  str(config.settings.render.cue_tolerance_s))


def _build_scene_folder() -> RunPaths:
    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    for path, payload in ((call_log_service.build_call_log_path(paths, SLUG), GOOD_CALL),
                          (record_file_service.build_record_path(paths, SLUG), SPEC)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
    scene_dir = root / output_contract.SCENES_DIR_NAME / SLUG
    scene_dir.mkdir(parents=True, exist_ok=True)
    rendered = {"ok": True, "media": {"video": {"frames": 93}}}
    (scene_dir / scene_validator.RENDER_REPORT_FILE).write_text(json.dumps(rendered), encoding="utf-8")
    (scene_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(json.dumps({"snapshots": []}), encoding="utf-8")

    return paths


def test_a_cue_finding_written_into_the_compile_report_is_the_attempt_s_finding():
    paths = _build_scene_folder()
    scene_dir = paths.output_root / output_contract.SCENES_DIR_NAME / SLUG
    report = ValidationReport(SLUG)
    times = _build_times(event_list=[{"action": "highlight", "targets": ["b1"], "cue": 4.0, "start": 4.5, "end": 5.3}])
    (scene_dir / animation_cue_check_service.TIMES_FILE).write_text(json.dumps(times), encoding="utf-8")
    animation_cue_check_service.add_cue_findings(report=report, scene_dir=scene_dir, tolerance_s=0.1)
    (scene_dir / scene_validator.COMPILE_REPORT_FILE).write_text(json.dumps(report.as_dict()), encoding="utf-8")
    check = SceneCheckRequest(slug=SLUG, scene_duration=3.1, fps=30, min_text_px=24)
    judged = scene_validator.validate_scene(paths, check)
    harness.check("the validator refuses the attempt with the cue finding and its fix",
                  harness.codes(judged) == {"EVENT_OFF_CUE"} and judged.findings[0].fix != "", str(judged.as_dict()))


def test_the_times_file_is_kept_with_the_cached_clip_and_copied_back_from_the_cache():
    # a scene drawn again from an identical timeline copies its clip from the cache: its times go with it
    real_render, real_cache_dir = scene_render_service.render_scene, scene_build_service.RENDER_CACHE_DIR
    render_count = []

    def render_with_files(timeline_path: Path,
                          scene_dir: Path,
                          custom_code_path: Path | None = None) -> dict:
        render_count.append(1)
        for name in ("video.mp4", scene_validator.LAYOUT_REPORT_FILE, animation_cue_check_service.TIMES_FILE):
            (scene_dir / name).write_text("{}", encoding="utf-8")

        return {"ok": True, "exitCode": 0, "seconds": 0.1, "error": ""}

    scene_render_service.render_scene = render_with_files
    scene_build_service.RENDER_CACHE_DIR = Path(tempfile.mkdtemp())
    try:
        timeline = {"template": "bullets", "scene": SLUG}
        first_dir, second_dir = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        first = scene_build_service._render_with_cache(scene_dir=first_dir, timeline=timeline, custom_code=None)
        second = scene_build_service._render_with_cache(scene_dir=second_dir, timeline=timeline, custom_code=None)
    finally:
        scene_render_service.render_scene, scene_build_service.RENDER_CACHE_DIR = real_render, real_cache_dir
    harness.check("the first call renders, the second comes from the cache", (len(render_count), first["fromCache"],
                                                                              second["fromCache"]) == (1, False, True),
                  str((len(render_count), first, second)))
    harness.check("the cached scene folder holds the times file",
                  (second_dir / animation_cue_check_service.TIMES_FILE).is_file(),
                  str(sorted(path.name for path in second_dir.iterdir())))


class _ClockScene(base_scene.TimelineScene):
    """The scene base with its Manim parts replaced by a clock: each play lasts the frames Manim would draw for it."""

    clock_s = 0.0

    @property
    def time(self) -> float:
        return self.clock_s

    def play(self, *animations, run_time: float = 1.0, **kwargs) -> None:
        is_pause = len(animations) == 1 and isinstance(animations[0], Wait)
        # Manim draws ceil(run_time * fps) frames for a play, and int(run_time * fps) for a still pause
        frames = int(animations[0].run_time * self.fps) if is_pause else math.ceil(run_time * self.fps - 1e-9)
        self.clock_s = round(self.clock_s + frames / self.fps, 6)

    def on_show(self, event: dict) -> list:
        return [Animation(Mobject())]

    def record_event_snapshot(self, animation_index: int) -> None:
        """The layout probe reads a real camera; this test reads the clock only."""


def _play_on_the_clock(timeline: dict) -> dict:
    scene = object.__new__(_ClockScene)
    scene.timeline = timeline
    scene.fps = FPS
    scene.frames_done = 0
    scene.caption = None
    scene.play_recorder = play_times.PlayRecorder(fps=FPS, duration_s=timeline["duration"])
    for animation in timeline["animations"]:
        scene._play_animation(animation)

    return scene.play_recorder.build_document(scene_end_s=scene.time)


def test_the_scene_base_records_the_clock_at_which_each_event_really_played():
    timeline = {"fps": FPS, "duration": 6.0,
                "animations": [{"index": 1, "start": 0.0, "end": 3.0}, {"index": 2, "start": 3.0, "end": 6.0}],
                "events": [{"animation": 1, "action": "show", "targets": ["a"], "start": 0.0},
                           {"animation": 1, "action": "show", "targets": ["b"], "start": 1.5},
                           {"animation": 2, "action": "show", "targets": ["c"], "start": 4.0}]}
    times = _play_on_the_clock(timeline=timeline)
    starts = [[event["start"] for event in animation["events"]] for animation in times["animations"]]
    harness.check("each event starts on its cue, in its own animation", starts == [[0.0, 1.5], [4.0]], str(times))
    cues = [[event["cue"] for event in animation["events"]] for animation in times["animations"]]
    harness.check("the cue written is the start the timeline placed", cues == [[0.0, 1.5], [4.0]], str(cues))
    ends = [[event["end"] for event in animation["events"]] for animation in times["animations"]]
    harness.check("an event ends 0.8 s after it starts, the motion time of an event with no `seconds`",
                  ends == [[0.8, 2.3], [4.8]], str(ends))
    windows = [(animation["narrationStart"], animation["narrationEnd"]) for animation in times["animations"]]
    harness.check("the two narration windows are written", windows == [(0.0, 3.0), (3.0, 6.0)], str(times))


class _SlowClockScene(_ClockScene):
    """A scene whose every motion play is drawn 4 frames longer than the frames the scene base counted."""

    def play(self, *animations, run_time: float = 1.0, **kwargs) -> None:
        super().play(*animations, run_time=run_time)
        if not (len(animations) == 1 and isinstance(animations[0], Wait)):
            self.clock_s = round(self.clock_s + 4 / self.fps, 6)


def test_a_scene_whose_plays_run_longer_than_counted_is_recorded_and_refused():
    timeline = {"fps": FPS, "duration": 6.0, "animations": [{"index": 1, "start": 0.0, "end": 3.0}],
                "events": [{"animation": 1, "action": "show", "targets": ["a"], "start": 0.0},
                           {"animation": 1, "action": "show", "targets": ["b"], "start": 1.5}]}
    scene = object.__new__(_SlowClockScene)
    scene.timeline = timeline
    scene.fps = FPS
    scene.frames_done = 0
    scene.caption = None
    scene.play_recorder = play_times.PlayRecorder(fps=FPS, duration_s=6.0)
    scene._play_animation(timeline["animations"][0])
    times = scene.play_recorder.build_document(scene_end_s=scene.time)
    event_list = times["animations"][0]["events"]
    cue_and_start_list = [(event["cue"], event["start"]) for event in event_list]
    harness.check("the second event is recorded at the clock's 1.633 s, not at its cue of 1.5 s",
                  cue_and_start_list == [(0.0, 0.0), (1.5, 1.633)], str(event_list))
    report = _check_times(times=times)
    harness.check("EVENT_OFF_CUE: it started 0.13 s after its cue", harness.codes(report) == {"EVENT_OFF_CUE"}
                  and "0.13 s after" in report.findings[0].detail, str(report.as_dict()))
