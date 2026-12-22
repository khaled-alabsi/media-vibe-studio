"""The `git_history` web template: branches before their first commit, fast-forwards, conflicts, and a layout that
fills the frame with readable, whole-word commit messages."""

import json
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness

import config
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import scene_render_service
from services import timeline_compile_service
from services import web_template_contract_service
from validators import scene_validator

CONTENT_TOP = 142                                             # page_kit.css .d2v-content, the frame under the title
CONTENT_BOTTOM = 965                                          # where the caption strip starts
CROSS_OUT_RGB = (248, 113, 113)                               # theme.CROSS_OUT of the default dark look
COLOUR_DISTANCE = 40                                          # a pixel this close to a colour is drawn in it
DRAWN_DISTANCE = 60                                           # a pixel this far from the background is drawn
DOT_LOOK_PX = 45                                              # half the square looked at round a commit's dot

# round 7's s03: a branch off main, a fix on main, then the merge
BRANCH_AND_MERGE = {"branches": ["main", "login-button"],
                    "commits": [{"id": "m1", "branch": "main", "message": "start the app"},
                                {"id": "m2", "branch": "main", "message": "add home page"},
                                {"id": "m3", "branch": "main", "message": "add settings"},
                                {"id": "b1", "branch": "login-button", "message": "button look", "parents": ["m3"]},
                                {"id": "b2", "branch": "login-button", "message": "click action"},
                                {"id": "m4", "branch": "main", "message": "fix typo", "parents": ["m3"]},
                                {"id": "m5", "branch": "main", "message": "merge login-button",
                                 "parents": ["m4", "b2"]}]}
# round 7's s04 told with the new actions: a branch made before its first commit, a fast-forward, a conflict resolved
FAST_FORWARD_AND_CONFLICT = {"branches": ["main", "feature", "colleague"],
                             "commits": [{"id": "m1", "branch": "main", "message": "add settings"},
                                         {"id": "f1", "branch": "feature", "message": "button look",
                                          "parents": ["m1"]},
                                         {"id": "f2", "branch": "feature", "message": "click action"},
                                         {"id": "o1", "branch": "colleague", "message": "title says Hello",
                                          "parents": ["f2"]},
                                         {"id": "m2", "branch": "main", "message": "title says Hi", "parents": ["f2"]},
                                         {"id": "m3", "branch": "main", "message": "keep Hello",
                                          "parents": ["m2", "o1"]}]}
FOUR_ANIMATIONS = [{"index": index + 1, "start": index * 3.0, "end": index * 3.0 + 2.6} for index in range(4)]


def _render(spec: dict,
            animations: list[dict],
            canvas: tuple[int, int] = (1920, 1080)) -> Path:
    """Compile and render a git_history scene at `canvas` through the program's own steps, and give me its folder."""

    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-git", "duration": animations[-1]["end"] + 0.6,
                                                                  "animations": animations}, canvas, 15)
    harness.check("the git scene compiles", report.ok, [finding.as_dict() for finding in report.findings])
    scene_dir = Path(tempfile.mkdtemp())
    if not report.ok:
        return scene_dir
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("the git scene renders", rendered["ok"], rendered["error"])

    return scene_dir


@lru_cache(maxsize=1)
def _render_branch_and_merge() -> Path:
    spec = {"template": "git_history", "header": "Your change on its own branch", "web_data": BRANCH_AND_MERGE,
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["m1", "m2", "m3"]},
                                             {"action": "head", "targets": ["m3"], "at": 0.4},
                                             {"action": "show", "targets": ["b1"], "at": 0.7}]},
                      {"animation": 2, "events": [{"action": "show", "targets": ["b2"]}]},
                      {"animation": 3, "events": [{"action": "show", "targets": ["m4"]}]},
                      {"animation": 4, "events": [{"action": "show", "targets": ["m5"]},
                                             {"action": "head", "targets": ["m5"], "at": 0.5}]}]}

    return _render(spec=spec, animations=FOUR_ANIMATIONS)


@lru_cache(maxsize=1)
def _render_fast_forward_and_conflict() -> Path:
    spec = {"template": "git_history", "header": "A fast-forward, then a clash", "web_data": FAST_FORWARD_AND_CONFLICT,
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["m1"]},
                                             {"action": "branch", "targets": ["main", "m1"]},
                                             {"action": "branch", "targets": ["feature", "m1"], "at": 0.5}]},
                      {"animation": 2, "events": [{"action": "show", "targets": ["f1", "f2"]},
                                             {"action": "fast_forward", "targets": ["main", "f2"], "at": 0.6}]},
                      {"animation": 3, "events": [{"action": "show", "targets": ["o1", "m2"]},
                                             {"action": "conflict", "targets": ["m2", "o1"], "at": 0.6}]},
                      {"animation": 4, "events": [{"action": "show", "targets": ["m3"]}]}]}

    return _render(spec=spec, animations=FOUR_ANIMATIONS)


def _read_snapshots(scene_dir: Path) -> list[dict]:
    """Give me, per animation's end, the boxes of the texts shown then, by text id."""

    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))

    return [{text["id"]: text for text in snapshot["texts"]} for snapshot in layout["snapshots"]]


def _find_centre_x(box: list[float]) -> float:
    return (box[0] + box[2]) / 2


def _find_dot_centre(message_box: list[float],
                     lane_name_box: list[float]) -> tuple[float, float]:
    """Give me where a commit's dot stands: over its message, at the height of its lane's name."""

    return _find_centre_x(message_box), (lane_name_box[1] + lane_name_box[3]) / 2


def _count_drawn_pixels(frame_path: Path,
                        centre: tuple[float, float]) -> int:
    """Give me how many pixels of the square round `centre` differ from the frame's background (its top-left pixel)."""

    pixels = np.asarray(Image.open(frame_path).convert("RGB")).astype(float)
    background = pixels[5, 5]
    x, y = (int(round(value)) for value in centre)
    square = pixels[y - DOT_LOOK_PX:y + DOT_LOOK_PX, x - DOT_LOOK_PX:x + DOT_LOOK_PX]

    return int((np.sqrt(((square - background) ** 2).sum(axis=2)) > DRAWN_DISTANCE).sum())


def _count_pixels_near(frame_path: Path,
                       centre: tuple[float, float],
                       colour: tuple[int, int, int]) -> int:
    pixels = np.asarray(Image.open(frame_path).convert("RGB")).astype(float)
    x, y = (int(round(value)) for value in centre)
    square = pixels[y - DOT_LOOK_PX:y + DOT_LOOK_PX, x - DOT_LOOK_PX:x + DOT_LOOK_PX]

    return int((np.sqrt(((square - np.array(colour, dtype=float)) ** 2).sum(axis=2)) < COLOUR_DISTANCE).sum())


def test_a_commit_not_shown_yet_draws_no_dot_or_link_defect():
    # Defect: in round 7's s03, a small purple dot stood where the second branch commit would come, an animation before it
    # was shown: the hidden line to it still drew its round end. Fix: a commit's lines are hidden until it shows.
    scene_dir = _render_branch_and_merge()
    snapshots = _read_snapshots(scene_dir=scene_dir)
    keyframes = sorted((scene_dir / "keyframes").glob("t*.png"))
    harness.check("one snapshot and one keyframe per animation", len(snapshots) == 4 and len(keyframes) == 4,
                  f"{len(snapshots)} snapshots, {len(keyframes)} keyframes")
    if len(snapshots) != 4 or len(keyframes) != 4:
        return
    b2_dot = _find_dot_centre(message_box=snapshots[1]["commit:b2"]["box"],
                              lane_name_box=snapshots[1]["branch:login-button"]["box"])
    harness.check("b2's place shows nothing at animation 1's end, and its dot at animation 2's",
                  _count_drawn_pixels(frame_path=keyframes[0], centre=b2_dot) == 0
                  and _count_drawn_pixels(frame_path=keyframes[1], centre=b2_dot) > 200,
                  f"animation 1: {_count_drawn_pixels(frame_path=keyframes[0], centre=b2_dot)}, "
                  f"animation 2: {_count_drawn_pixels(frame_path=keyframes[1], centre=b2_dot)} drawn pixels at {b2_dot}")


def test_the_graph_fills_the_frame_with_readable_messages_defect():
    # Defect: round 7's two-lane history sat in the top half of the frame with its lower third empty, and its commit
    # messages were 22 px. Fix: lanes, columns and dots are sized to fill the space between the title and the
    # caption strip, and messages are 30 px, down to 24 px only where a long word needs it.
    scene_dir = _render_branch_and_merge()
    texts = _read_snapshots(scene_dir=scene_dir)[-1]
    graph_boxes = [text["box"] for text_id, text in texts.items() if text_id != "header"]
    top = min(box[1] for box in graph_boxes)
    bottom = max(box[3] for box in graph_boxes)
    harness.check("the graph reaches into the lowest fifth of the space under the title, and stays above the captions",
                  bottom > CONTENT_BOTTOM - (CONTENT_BOTTOM - CONTENT_TOP) / 5 and bottom <= CONTENT_BOTTOM
                  and top >= CONTENT_TOP, f"graph from {top} to {bottom}")
    message_heights = {text_id: text["lineHeightPx"] for text_id, text in texts.items()
                       if text_id.startswith("commit:")}
    harness.check("every commit message is at least 28 px type (a 33.6 px line)",
                  len(message_heights) == 7 and min(message_heights.values()) >= 33.5, str(message_heights))
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("no text is too small, cut or on another", report.ok, report.render_summary())


def test_a_hyphenated_word_in_a_message_is_never_split_defect():
    # Defect: "merge login-button" wrapped after its hyphen, "login-" over "button". Fix: a message wraps only between
    # words, and a word too wide for its column makes the message's type smaller instead.
    data = {"branches": ["main"], "commits": [{"id": "c1", "branch": "main", "message": "start"},
                                              {"id": "c2", "branch": "main", "message": "fast-forward-merge"},
                                              {"id": "c3", "branch": "main", "message": "release"}]}
    spec = {"template": "git_history", "header": "One word", "web_data": data,
            "animations": [{"animation": 1, "events": [{"action": "show"}]}]}
    scene_dir = _render(spec=spec, animations=[{"index": 1, "start": 0.0, "end": 2.4}])
    message = _read_snapshots(scene_dir=scene_dir)[-1].get("commit:c2")
    line_count = round((message["box"][3] - message["box"][1]) / message["lineHeightPx"]) if message else None
    harness.check("the one-word message stands on one line", line_count == 1, str(message))


def test_a_branch_made_before_its_first_commit_shows_its_name_where_it_starts_defect():
    # Defect: a branch could not be shown before its first commit, so a scene saying "make a branch, then commit on
    # it" drew nothing for the branch until its commit came. Fix: the `branch` action puts the branch's name as a tag
    # on the commit it starts from, and its lane's name at the left.
    scene_dir = _render_fast_forward_and_conflict()
    first = _read_snapshots(scene_dir=scene_dir)[0]
    harness.check("at animation 1's end the feature branch's tag and lane name show, and none of its commits",
                  {"tag:feature", "branch:feature", "tag:main"} <= set(first)
                  and not any(text_id in first for text_id in ("commit:f1", "commit:f2")), str(sorted(first)))
    if "tag:feature" not in first or "commit:m1" not in first:
        return
    tag_box = first["tag:feature"]["box"]
    message_box = first["commit:m1"]["box"]
    harness.check("the tag stands above the commit it starts from",
                  abs(_find_centre_x(tag_box) - _find_centre_x(message_box)) < 4 and tag_box[3] < message_box[1],
                  f"tag {tag_box}, m1's message {message_box}")


def test_a_fast_forward_moves_the_branch_name_and_draws_no_commit_defect():
    # Defect: a fast-forward could not be drawn, so round 7 drew a made-up commit on main joined to the branch's tip.
    # Fix: the `fast_forward` action slides the branch's name tag to the later commit, and draws no commit.
    scene_dir = _render_fast_forward_and_conflict()
    snapshots = _read_snapshots(scene_dir=scene_dir)
    first, second = snapshots[0], snapshots[1]
    harness.check("main's tag stands over m1, then over f2",
                  "tag:main" in first and "tag:main" in second
                  and abs(_find_centre_x(first["tag:main"]["box"]) - _find_centre_x(first["commit:m1"]["box"])) < 4
                  and abs(_find_centre_x(second["tag:main"]["box"]) - _find_centre_x(second["commit:f2"]["box"])) < 4,
                  f"{first.get('tag:main')}, {second.get('tag:main')}")
    commit_ids = sorted(text_id for text_id in second if text_id.startswith("commit:"))
    harness.check("the fast-forward adds no commit", commit_ids == ["commit:f1", "commit:f2", "commit:m1"],
                  str(commit_ids))
    harness.check("main's tag and feature's tag on one commit do not overlap",
                  second["tag:main"]["box"][3] <= second["tag:feature"]["box"][1]
                  or second["tag:feature"]["box"][3] <= second["tag:main"]["box"][1], str(second))


def test_a_merge_stopped_by_a_conflict_draws_no_merge_commit_until_resolved_defect():
    # Defect: round 7 could only draw a conflict as a finished merge commit labelled "conflict", which says the merge
    # happened. Fix: the `conflict` action rings both clashing commits red and stands a "conflict" mark where the
    # merge would go; the commit later shown in that column resolves it and the mark goes.
    scene_dir = _render_fast_forward_and_conflict()
    snapshots = _read_snapshots(scene_dir=scene_dir)
    keyframes = sorted((scene_dir / "keyframes").glob("t*.png"))
    third, fourth = snapshots[2], snapshots[3]
    harness.check("at animation 3's end the conflict mark shows and no merge commit",
                  "conflict:m2+o1" in third and "commit:m3" not in third, str(sorted(third)))
    harness.check("at animation 4's end the merge commit shows in the mark's column, and the mark is gone",
                  "commit:m3" in fourth and "conflict:m2+o1" not in fourth
                  and "conflict:m2+o1" in third
                  and abs(_find_centre_x(third["conflict:m2+o1"]["box"]) - _find_centre_x(fourth["commit:m3"]["box"]))
                  < 4, f"{third.get('conflict:m2+o1')}, {fourth.get('commit:m3')}")
    m2_dot = _find_dot_centre(message_box=third["commit:m2"]["box"], lane_name_box=third["branch:main"]["box"])
    red_by_animation = {animation: _count_pixels_near(frame_path=keyframes[animation - 1], centre=m2_dot, colour=CROSS_OUT_RGB)
                   for animation in (2, 3, 4)}
    harness.check("m2 is ringed red while the conflict stands, and not before or after",
                  red_by_animation[3] > 200 and red_by_animation[2] == 0 and red_by_animation[4] < 20, str(red_by_animation))


def test_a_branch_name_moving_on_in_a_tall_frame_never_crosses_a_message_defect():
    # Defect: in a tall frame the branch names stand on a line above each commit's message, and a name moving on to a
    # later commit glided straight down over the messages between ("search" over "add search box"), refused as two
    # texts overlapping. Fix: in a tall frame a moving name leaves its place and comes in at the new one.
    contract = json.loads((config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "git_history.contract.json")
                          .read_text(encoding="utf-8"))
    example = contract["example"]
    animation_number_list = sorted({event["animation"] for event in example["events"]})
    animation_spec_list = [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                  for event in example["events"] if event["animation"] == number]}
                      for number in animation_number_list]
    spec = {"template": "git_history", "header": "Git history", "web_data": example["data"], "animations": animation_spec_list}
    # Defect: on the whole tall screen three tags on one commit (HEAD, search, main) ran into the band a phone cuts off. Fix: the tags are
    # written smaller when they would not fit side by side. Each animation lasts 4 s here, long enough to read what it brings.
    animations = [{"index": number, "start": 4.0 * (number - 1), "end": 4.0 * number} for number in animation_number_list]
    scene_dir = _render(spec=spec, animations=animations, canvas=(1080, 1920))
    report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    place_faults = [finding.as_dict() for finding in report.findings if finding.code != "TEXT_READ_TOO_SHORT"]   # how long words stay is the scene's own timing
    harness.check("no text overlaps another in the tall frame, and none stands where a phone cuts", place_faults == [], str(place_faults)[:800])


def test_the_new_actions_name_only_the_scenes_branches_and_commits():
    contract = web_template_contract_service.load_web_template_contracts()["git_history"]
    for events, expected in (([{"animation": 1, "action": "branch", "targets": ["main", "c1"]}], []),
                             ([{"animation": 1, "action": "branch", "targets": ["hotfix", "c1"]}], ["EVENT_TARGET_UNKNOWN"]),
                             ([{"animation": 1, "action": "fast_forward", "targets": ["search", "c9"]}],
                              ["EVENT_TARGET_UNKNOWN"]),
                             ([{"animation": 1, "action": "conflict", "targets": ["c4", "c3"]}], [])):
        report = ValidationReport(subject="git_history")
        web_template_contract_service.check_scene(template="git_history", scene_data=contract.example["data"],
                                                  events=events, report=report)
        harness.check(f"{events[0]['action']} {events[0]['targets']} gives {expected or 'no finding'}",
                      [finding.code for finding in report.findings] == expected, report.findings)
