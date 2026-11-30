"""When each event of an animation starts: spread across the animation's speaking time in written order, or where its `at` says."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness

import config
from schemas.visual_spec import VisualSpec
from services import scene_render_service
from services import timeline_compile_service
from validators import scene_validator

# the renderer runs as its own process; its event placement is a pure function, called here with its folder on the path
sys.path.append(str(config.PLAYBOOK_ROOT / "renderer"))
import event_timing  # noqa: E402


def _place_one_animation(events: list[dict],
                    start: float = 2.0,
                    end: float = 10.0) -> list[float]:
    """Give me the start of each event of one animation that runs from `start` to `end`, in the events' order."""

    timeline = {"animations": [{"index": 1, "start": start, "end": end}],
                "events": [{"animation": 1, **event} for event in events]}
    placed = event_timing.place_event_starts(timeline=timeline)

    return [event["start"] for event in placed["events"]]


def test_an_animations_events_are_spread_across_its_speaking_time_in_their_order():
    starts = _place_one_animation(events=[{"action": "highlight", "targets": [3]}, {"action": "cross_out", "targets": [0]},
                                     {"action": "point", "targets": ["low", 4]}])
    harness.check("event k of 3 starts k/3 into the animation", starts == [2.0, 4.667, 7.333], str(starts))
    harness.check("one event starts with its animation", _place_one_animation(events=[{"action": "show"}]) == [2.0])


def test_an_events_at_places_it_and_the_events_without_one_spread_around_it():
    starts = _place_one_animation(events=[{"action": "show"}, {"action": "highlight", "at": 0.75}, {"action": "hide"}])
    harness.check("the second at 3/4 of the animation, the third halfway from there to the end",
                  starts == [2.0, 8.0, 9.0], str(starts))
    starts = _place_one_animation(events=[{"action": "show"}, {"action": "highlight"}, {"action": "hide", "at": 0.5}])
    harness.check("the one between the start and an `at` of 1/2 comes at 1/4", starts == [2.0, 4.0, 6.0], str(starts))
    harness.check("an `at` on the first event delays it", _place_one_animation(events=[{"action": "show", "at": 0.25}]) == [4.0])


def test_a_caption_starts_with_its_animation_and_a_show_the_compile_added_starts_with_its_event():
    starts = _place_one_animation(events=[{"action": "show", "targets": ["a"]}, {"action": "caption", "text": "words"},
                                     {"action": "show", "targets": ["b"], "joins_next": True},
                                     {"action": "send", "from": "a", "to": "b"}])
    harness.check("a caption takes no turn; the added show starts with the send, halfway", starts == [2.0, 2.0, 6.0, 6.0],
                  str(starts))


def test_a_show_the_compile_adds_for_an_event_is_marked_to_start_with_it():
    spec = {"template": "diagram", "header": "Added shows",
            "diagram_source": "flowchart LR\n  A[One] --> B[Two]",
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["A"]},
                                             {"action": "send", "from": "A", "to": "B"}]}]}
    scene = {"slug": "s01-added", "duration": 4.3, "animations": [{"index": 1, "start": 0.0, "end": 4.0}]}
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (480, 270), 15)
    harness.check("compiles", report.ok, str(report.as_dict()))
    added = [event for event in timeline["events"] if event.get("joins_next")]
    harness.check("the show of B and its arrow the send needs joins the send", len(added) == 1
                  and timeline["events"][timeline["events"].index(added[0]) + 1]["action"] == "send",
                  str(timeline["events"]))
    starts = [event["start"] for event in event_timing.place_event_starts(timeline=timeline)["events"]]
    harness.check("show A at 0, the added show and the send both halfway through the animation",
                  starts == [0.0, 2.0, 2.0], str(starts))


def _render(spec: dict,
            animations: list[dict],
            duration: float,
            resolution: tuple[int, int]) -> Path:
    """Compile and render a scene through the program's own steps, and give me its folder."""

    scene = {"slug": "s01-timing", "duration": duration, "animations": animations}
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, resolution, 15)
    harness.check(f"{spec['template']} compiles", report.ok, str(report.as_dict()))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check(f"{spec['template']} renders", rendered["ok"], rendered["error"])

    return scene_dir


def _find_box(scene_dir: Path,
              text_id: str) -> list[float]:
    """Give me a text's box, [left, top, right, bottom] in pixels, at the scene's last animation end."""

    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    boxes = {text["id"]: text["box"] for text in layout["snapshots"][-1]["texts"]}
    harness.check(f"the layout report holds {text_id}", text_id in boxes, str(sorted(boxes)))

    return boxes.get(text_id, [0.0, 0.0, 1.0, 1.0])


def _cut_box(scene_dir: Path,
             second: float,
             box: list[float]) -> np.ndarray:
    """Give me the grey levels inside a box of the video's frame at `second`."""

    frame_path = scene_dir / f"frame-{second:.2f}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{second:.3f}", "-i", str(scene_dir / "video.mp4"),
                    "-frames:v", "1", str(frame_path)], check=True)
    left, top, right, bottom = (int(round(value)) for value in box)
    grey = np.asarray(Image.open(frame_path).convert("L")).astype(float)

    return grey[top:bottom, left:right]


def test_a_manim_animation_shows_its_second_step_halfway_through_its_words_not_after_its_first_defect():
    # Defect: Manim played an animation's events one after another from the animation's start, each 0.8 s, so an animation that names
    # two steps showed the second 0.8 s in, long before its words. Fix: event k of n starts k/n into the animation.
    spec = {"template": "bullets", "header": "Two steps",
            "bullets": [{"id": "a", "text": "First step"}, {"id": "b", "text": "Second step"}],
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["a"]}, {"action": "show", "targets": ["b"]}]}]}
    scene_dir = _render(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 4.0}], duration=4.6, resolution=(960, 540))
    box = _find_box(scene_dir=scene_dir, text_id="item:b")
    # the second of two events starts halfway through the 4 s animation: 2 s
    ink_early, ink_late = (float(_cut_box(scene_dir=scene_dir, second=second, box=box).std()) for second in (1.2, 3.6))
    harness.check("1.2 s in, the second step is not drawn yet; 3.6 s in, it is",
                  ink_early < 3.0 and ink_late > 3 * max(ink_early, 1.0),
                  f"ink spread at 1.2 s {ink_early:.1f}, at 3.6 s {ink_late:.1f}")


COUNTER_DRAWN_AGAIN_CODE = """from manim import FadeIn, FadeOut


class Scene(CustomScene):
    def setup_scene(self):
        self.looks = self.make_counter(2)
        self.next_looks = self.make_counter(3)

    def make_counter(self, count):
        counter = self.label("Looks: " + str(count))
        counter.move_to([3, 2, 0])
        return counter

    def animation_1(self):
        return [[FadeIn(self.looks)], [FadeIn(self.next_looks)], [FadeOut(self.looks)]]
"""
COUNTER_MOVED_CODE = """from manim import FadeIn, Transform


class Scene(CustomScene):
    def setup_scene(self):
        self.looks = self.make_counter(0)

    def make_counter(self, count):
        counter = self.label("Looks: " + str(count))
        counter.move_to([3, 2, 0])
        return counter

    def animation_1(self):
        return [[FadeIn(self.looks)], [Transform(self.looks, self.make_counter(1))],
                [Transform(self.looks, self.make_counter(2))], [Transform(self.looks, self.make_counter(3))]]
"""


def _render_custom(code: str) -> Path:
    """Render model-written scene code over one 4 s animation, as the program does, and give me its folder."""

    scene_dir = Path(tempfile.mkdtemp())
    timeline = {"scene": "s01-looks", "template": "custom", "title": "Counting looks", "resolution": [960, 540],
                "fps": 15, "duration": 4.6, "animations": [{"index": 1, "start": 0.0, "end": 4.0}], "data": {},
                "events": [{"animation": 1, "action": "custom_animation", "index": 1, "seconds": 3.6}]}
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    (scene_dir / "custom_scene.py").write_text(code, encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir,
                                                 custom_code_path=scene_dir / "custom_scene.py")
    harness.check("the custom scene renders", rendered["ok"], rendered["error"])

    return scene_dir


def test_a_counter_drawn_again_inside_an_animation_is_refused_and_one_moved_in_place_passes_defect():
    # Defect: model-written code drew each new "Looks: N" as a new text, so "Looks: 2" and "Looks: 3" stood on each
    # other for 4 s inside an animation, and the scene passed: the overlap check read only the animation's end, where one was
    # left. Fix: each step of an animation notes its texts as it ends (`eventSnapshots`), and the overlap check reads them.
    if shutil.which("sandbox-exec") is None:
        # model-written scene code runs only in macOS's sandbox; on Windows and Linux the program refuses it by name
        harness.check("skipped: custom scene code needs macOS's sandbox-exec", True)
        return
    drawn_again_dir = _render_custom(code=COUNTER_DRAWN_AGAIN_CODE)
    animation_end = json.loads((drawn_again_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    counters = [text["text"] for text in animation_end["snapshots"][-1]["texts"] if text["text"].startswith("Looks")]
    harness.check("at the animation's end one counter is left", counters == ["Looks: 3"], str(counters))
    drawn_again = scene_validator.validate_layout_file(drawn_again_dir, 12)
    harness.check("counters drawn over each other inside the animation are refused",
                  harness.codes(drawn_again) == {"TEXT_OVERLAP"}
                  and "inside the animation" in drawn_again.findings[0].detail, drawn_again.render_summary())
    moved_dir = _render_custom(code=COUNTER_MOVED_CODE)
    moved = scene_validator.validate_layout_file(moved_dir, 12)
    harness.check("one counter changed in place passes", moved.ok, moved.render_summary())
    layout = json.loads((moved_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    times = [snapshot["time"] for snapshot in layout["eventSnapshots"]]
    harness.check("the three steps before the last one note their texts as they end", len(times) == 3
                  and all(0.0 < time < 4.0 for time in times) and times == sorted(times), str(times))


def test_a_template_animation_notes_its_texts_after_its_first_event_before_the_second_starts():
    spec = {"template": "bullets", "header": "Two steps",
            "bullets": [{"id": "a", "text": "First step"}, {"id": "b", "text": "Second step"}],
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["a"]}, {"action": "show", "targets": ["b"]}]}]}
    scene_dir = _render(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 4.0}], duration=4.6, resolution=(960, 540))
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    inside = [(snapshot["animation"], snapshot["time"], sorted(text["id"] for text in snapshot["texts"]))
              for snapshot in layout["eventSnapshots"]]
    harness.check("one snapshot inside the animation: the first step shown, the second not yet, before 2 s",
                  len(inside) == 1 and inside[0][0] == 1 and inside[0][1] < 2.0
                  and "item:a" in inside[0][2] and "item:b" not in inside[0][2], str(inside))


def test_a_web_animation_notes_its_texts_just_before_its_next_event_starts():
    spec = {"template": "data_structure", "header": "Move the middle",
            "web_data": {"kind": "array", "values": [4, 9, 15, 23, 42], "show_indexes": False},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": []},
                                             {"action": "point", "targets": ["mid", 2]},
                                             {"action": "point", "targets": ["mid", 4]}]}]}
    scene_dir = _render(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 6.0}], duration=6.6,
                        resolution=(1920, 1080))
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    times = [snapshot["time"] for snapshot in layout["eventSnapshots"]]
    # a 6 s animation spreads its three events over it: the second at 2 s, the third at 4 s
    harness.check("just before the second and the third event (2 s and 4 s)", times == [1.9, 3.9], str(times))
    boxes = {text["id"]: text["box"] for text in layout["eventSnapshots"][-1]["texts"]}
    pointer_centre = (boxes["pointer:mid"][0] + boxes["pointer:mid"][2]) / 2
    cell_centre = (boxes["cell:3"][0] + boxes["cell:3"][2]) / 2       # the page counts its cells from 1
    harness.check("before the third event, `mid` still stands above position 2", abs(pointer_centre - cell_centre) < 4,
                  f"pointer {pointer_centre}, cell {cell_centre}")


def test_a_web_animation_crosses_out_the_dropped_half_after_lighting_the_middle_not_with_it_defect():
    # Defect: a binary search's step animation lit the middle and crossed out the dropped half within half a second of an
    # 8 s animation, before the narration gave the reason: every web event started at its animation's start. Fix: the animation's
    # events are spread across it in their order, so the crossing out comes halfway.
    spec = {"template": "data_structure", "header": "Drop the left half",
            "web_data": {"kind": "array", "values": [4, 9, 15, 23, 42], "show_indexes": False},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": []}]},
                      {"animation": 2, "events": [{"action": "highlight", "targets": [2]},
                                             {"action": "cross_out", "targets": [0, 1]}]}]}
    animations = [{"index": 1, "start": 0.0, "end": 1.8}, {"index": 2, "start": 2.0, "end": 6.0}]
    scene_dir = _render(spec=spec, animations=animations, duration=6.6, resolution=(1920, 1080))
    box = _find_box(scene_dir=scene_dir, text_id="cell:1")    # the page counts its cells from 1
    before, early, late = (_cut_box(scene_dir=scene_dir, second=second, box=box) for second in (1.7, 3.0, 5.8))
    change_early = float(np.abs(early - before).mean())
    change_late = float(np.abs(late - before).mean())
    harness.check("1 s into the animation the first cell is untouched; near its end it is crossed out",
                  change_early < 1.0 and change_late > 5.0,
                  f"change at 3.0 s {change_early:.2f}, at 5.8 s {change_late:.2f}")
