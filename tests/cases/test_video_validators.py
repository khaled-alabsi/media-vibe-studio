"""The scene, timing and final-video validators: every code fires on the file shape that should trip it."""

import json
import tempfile
import types
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness

import config
from models import output_contract
from models import validation_report
from models.attempt_request import AttemptRequest
from models.run_input_request import RunInputRequest
from models.run_paths import RunPaths
from models.scene_check_request import SceneCheckRequest
from prompts import outline_messages
from services import call_log_service
from steps import chain_dispatch_service
from services import narration_service
from services import picture_hold_service
from services import record_file_service
from services import run_input_service
from steps import validation_service
from models.ignore_list import IgnoreList
from validators import final_video_validator
from validators import outline_validator
from validators import scene_validator
from validators import script_validator
from validators import still_image_validator
from validators import timing_validator

SLUG = "s02-x"
SPEC = {"template": "bullets", "header": "Points", "bullets": [{"id": "b1", "text": "one"}],
        "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["b1"]}]}]}
GOOD_CALL = {"response": {"outcome": "completed", "parsed": {"x": 1}, "finishReason": "stop", "text": "{}"}}


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _build_scene_folder(layout_texts: list[dict] | None = None, frames: int = 93, review: dict | None = None):
    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    _write(call_log_service.build_call_log_path(paths, SLUG), GOOD_CALL)
    _write(record_file_service.build_record_path(paths, SLUG), SPEC)
    scene_dir = root / output_contract.SCENES_DIR_NAME / SLUG
    _write(scene_dir / scene_validator.COMPILE_REPORT_FILE, {"findings": []})
    _write(scene_dir / scene_validator.RENDER_REPORT_FILE, {"ok": True, "media": {"video": {"frames": frames}}})
    texts = layout_texts if layout_texts is not None else [{"id": "item:b1", "text": "one", "box": [100, 100, 300, 140],
                                                            "lineHeightPx": 40}]
    _write(scene_dir / scene_validator.LAYOUT_REPORT_FILE,
           {"snapshots": [{"animation": 1, "frame": {"width": 1920, "height": 1080}, "texts": texts}]})
    if review is not None:
        _write(scene_dir / scene_validator.REVIEW_FILE, review)

    return paths


def _check(paths):
    return scene_validator.validate_scene(paths, SceneCheckRequest(slug=SLUG, scene_duration=3.1, fps=30, min_text_px=24))


def test_the_narration_s_language_is_told_apart_for_english_german_and_turkish():
    samples = {"en": "The city is old and it is in the south of the country.",
               "de": "Die Stadt ist alt und liegt im Süden des Landes.",
               "tr": "Hatay bir ildir ve en eski şehirlerden biri bu bölgededir."}
    found = {language: script_validator._detect_language(text) for language, text in samples.items()}
    harness.check("each sample reads as its own language", found == {"en": "en", "de": "de", "tr": "tr"}, str(found))


def test_a_clean_scene_passes():
    report = _check(_build_scene_folder())
    harness.check("clean", report.ok, str(report.as_dict()))


def test_each_layout_fault_has_its_code():
    off = {"id": "a", "text": "edge", "box": [1890, 100, 1990, 140], "lineHeightPx": 40}
    small = {"id": "b", "text": "tiny", "box": [100, 300, 150, 312], "lineHeightPx": 12}
    first = {"id": "c", "text": "left", "box": [500, 500, 700, 540], "lineHeightPx": 40}
    second = {"id": "d", "text": "right", "box": [520, 505, 720, 545], "lineHeightPx": 40}
    codes = harness.codes(_check(_build_scene_folder([off, small, first, second])))
    harness.check("off frame, too small, overlap", {"TEXT_OFF_FRAME", "TEXT_TOO_SMALL", "TEXT_OVERLAP"} <= codes, str(codes))


def test_words_wider_than_the_column_the_page_gave_them_are_reported_as_text_overflow_defect():
    # Defect: words that ran out of the column they belong in (a unit past its half of a block, into the next number) were not
    # reported, since the block cut them off at an edge the check does not know. Fix: a text may carry its `column` (the box it must
    # stay in) and words reaching past it are reported as TEXT_OVERFLOW, naming the words; words inside it are not.
    inside = {"id": "unit:a:0", "text": "of 28 unit tests", "box": [100, 300, 220, 340], "lineHeightPx": 40, "column": [100, 290, 230, 400]}
    past_right = {"id": "unit:a:1", "text": "of 27 checklist items", "box": [300, 300, 450, 340], "lineHeightPx": 40, "column": [300, 290, 430, 400]}
    past_left = {"id": "unit:a:2", "text": "left overrun", "box": [590, 500, 700, 540], "lineHeightPx": 40, "column": [600, 490, 720, 600]}
    no_column = {"id": "label:a", "text": "free words", "box": [900, 300, 1400, 340], "lineHeightPx": 40}

    found = [finding for finding in _check(_build_scene_folder([inside, past_right, past_left, no_column])).findings
             if finding.code == "TEXT_OVERFLOW"]

    harness.check("the two overrunning texts are reported, each by its words",
                  len(found) == 2 and "of 27 checklist items" in found[0].detail and "left overrun" in found[1].detail,
                  str([finding.detail for finding in found]))
    harness.check("a text inside its column and a text with no column are not reported",
                  all("of 28 unit tests" not in finding.detail and "free words" not in finding.detail for finding in found))


def test_two_drawn_effects_covering_each_other_are_reported_with_both_ids_defect():
    # Defect: two toasts a canvas page drew over each other passed the scene check with no finding, since the check read only
    # texts and pictures. Fix: the layout carries each shown effect's box (`effectBoxes`) and two that cover each other are
    # reported as EFFECTS_OVERLAP, naming both and telling what to change; effects standing apart are not.
    def check_effects(effect_box_list: list[dict]) -> list:
        scene_dir = Path(tempfile.mkdtemp())
        _write(scene_dir / scene_validator.LAYOUT_REPORT_FILE,
               {"snapshots": [{"animation": 1, "frame": {"width": 1920, "height": 1080}, "texts": [],
                               "effectBoxes": effect_box_list}]})

        return scene_validator.validate_layout_file(scene_dir, 24).findings

    left = {"id": "win-a", "box": [100, 600, 1000, 800]}
    right_over_left = {"id": "win-b", "box": [800, 620, 1700, 820]}
    right_apart = {"id": "win-c", "box": [1000, 600, 1800, 800]}
    found = check_effects([left, right_over_left])
    harness.check("two toasts over each other give one finding of the code EFFECTS_OVERLAP",
                  [finding.code for finding in found] == ["EFFECTS_OVERLAP"], str([finding.as_dict() for finding in found]))
    harness.check("it names both effects", "'win-a'" in found[0].detail and "'win-b'" in found[0].detail, found[0].detail)
    harness.check("it says what to change", "`scale`" in found[0].fix and "`x`" in found[0].fix, found[0].fix)
    # Defect: the advice said "lower the scene's `scale`" while the scale's least is 1, and badges keep one box size whatever
    # their words, so a scene of three badges in a row could not be mended by it. The advice now moves them into rows.
    harness.check("it never asks for a smaller scale", "lower the scene's `scale`" not in found[0].fix, found[0].fix)
    harness.check("it says how many badges stand side by side", "at most two" in found[0].fix, found[0].fix)
    harness.check("two toasts standing apart give no finding", check_effects([left, right_apart]) == [])
    # Defect: two badges covering the top eighth of a "LEVEL UP!" title (12.5% of its box) passed and its letters were cut in
    # the video; badges stacked edge to edge (3 to 6%) still pass.
    title = {"id": "level", "box": [678, 372, 1242, 456]}
    badge_over_title = {"id": "medal", "box": [228, 186, 1008, 390]}
    harness.check("badges over the top of a title are reported",
                  [finding.code for finding in check_effects([title, badge_over_title])] == ["EFFECTS_OVERLAP"])
    stacked_top = {"id": "q2", "box": [280, 896, 800, 1032]}
    stacked_next = {"id": "q3", "box": [280, 1028, 800, 1164]}
    harness.check("badges stacked edge to edge give no finding", check_effects([stacked_top, stacked_next]) == [])
    harness.check("one effect alone gives no finding", check_effects([left]) == [])


def test_the_steps_of_one_board_drawing_never_count_as_words_over_each_other_defect():
    # Defect: a board's 2D plot drawn one arrow an animation (`pl`, `pl:2` ... `pl:6`) was refused 11 times as "'plot'
    # overlaps 'plot'", since each step reports its own box inside the same plot. Fix: steps of one cell are one
    # drawing; two different cells over each other are still refused.
    axes = {"id": "cell:pl", "text": "plot", "box": [200, 400, 900, 1000], "lineHeightPx": 40}
    arrow = {"id": "cell:pl:2", "text": "plot", "box": [250, 700, 700, 950], "lineHeightPx": 40}
    other = {"id": "cell:sum", "text": "3 + 2 = 5", "box": [260, 710, 690, 940], "lineHeightPx": 40}
    harness.check("a plot's step inside its own axes passes",
                  "TEXT_OVERLAP" not in harness.codes(_check(_build_scene_folder([axes, arrow]))))
    harness.check("another cell written over the plot is refused",
                  "TEXT_OVERLAP" in harness.codes(_check(_build_scene_folder([axes, other]))))


def test_small_text_in_a_log_points_at_the_label_length_rule():
    small = {"id": "b", "text": "a long cell label", "box": [100, 300, 150, 312], "lineHeightPx": 12}
    scene_dir = Path(_build_scene_folder([small]).output_root) / output_contract.SCENES_DIR_NAME / SLUG
    (scene_dir / "timeline.json").write_text(json.dumps({"template": "log"}), encoding="utf-8")
    fixes = [finding.fix for finding in scene_validator.validate_layout_file(scene_dir, 24).findings]
    harness.check("the fix names the catalogue's label length rule, not the general words",
                  fixes == [scene_validator.SMALL_TEXT_FIX_BY_TEMPLATE["log"]], str(fixes))


def test_two_texts_drawn_over_each_other_inside_an_animation_are_refused_though_the_animation_ends_clean_defect():
    # Defect: a scene drew "Looks: 2" and "Looks: 3" over each other for 4 s inside an animation and passed, since the
    # overlap check read only each animation's end. Fix: the renderers note the texts as each event inside an animation ends
    # (`eventSnapshots`), and the overlap check reads those too.
    clean_dir = Path(_build_scene_folder().output_root) / output_contract.SCENES_DIR_NAME / SLUG
    frame = {"width": 1920, "height": 1080}
    counter = {"id": "custom:8:Looks: 4", "text": "Looks: 4", "box": [1377, 214, 1677, 271], "lineHeightPx": 40}
    second_look = {**counter, "id": "custom:8:Looks: 2", "text": "Looks: 2"}
    third_look = {**counter, "id": "custom:8:Looks: 3", "text": "Looks: 3", "box": [1379, 214, 1675, 271]}
    pointer = {"id": "custom:4:high", "text": "high", "box": [863, 295, 948, 338], "lineHeightPx": 40}
    animation_end = {"animation": 1, "time": 5.9, "frame": frame, "texts": [counter, pointer]}
    for inside, expected in (([second_look, pointer], set()), ([second_look, third_look, pointer], {"TEXT_OVERLAP"})):
        layout = {"snapshots": [animation_end], "eventSnapshots": [{"animation": 1, "time": 2.4, "frame": frame, "texts": inside}]}
        (clean_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(json.dumps(layout), encoding="utf-8")
        report = scene_validator.validate_layout_file(clean_dir, 24)
        harness.check(f"{len(inside)} texts inside the animation give {expected or 'nothing'}",
                      harness.codes(report) == expected, report.render_summary())
    harness.check("the finding says it is inside the animation, and when", "animation 1 at 2.4 s, inside the animation: 'Looks: 2' "
                  "overlaps 'Looks: 3'" in report.findings[0].detail, report.findings[0].detail)


def test_a_moving_object_that_passes_over_a_text_is_refused():
    clean_dir = Path(_build_scene_folder().output_root) / output_contract.SCENES_DIR_NAME / SLUG
    layout = {"snapshots": [], "crossings": [{"time": 3.5, "mover": "cup", "text": "label:laptop",
                                              "words": "Build server"}]}
    (clean_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(json.dumps(layout), encoding="utf-8")
    report = scene_validator.validate_layout_file(clean_dir, 24)
    harness.check("a crossing with no measured length is refused", harness.codes(report) == {"MOTION_CROSSES_TEXT"},
                  str(harness.codes(report)))
    harness.check("the finding names the object and the words", "'cup' covers 'Build server'"
                  in report.findings[0].detail, report.findings[0].detail)


def test_a_picture_passing_over_words_for_a_moment_passes_and_one_sitting_on_them_is_refused_defect():
    # Defect: every refusal of three videos' moving scenes was a crossing, most of them a hop passing a name for a
    # moment, and a scene was blocked after six. Fix: only a crossing of one second or more refuses (half a second,
    # until a creative scene was refused for a 0.7 s hop), and the finding says where the words stand.
    clean_dir = Path(_build_scene_folder().output_root) / output_contract.SCENES_DIR_NAME / SLUG
    brief = {"time": 3.5, "until": 3.67, "seconds": 0.33, "mover": "cup", "text": "label:a", "words": "Build server",
             "textBox": [800, 600, 200, 40]}
    hop = {**brief, "until": 4.2, "seconds": 0.7}
    long = {**brief, "until": 5.0, "seconds": 1.67}
    for crossing, expected in ((brief, set()), (hop, set()), (long, {"MOTION_CROSSES_TEXT"})):
        (clean_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(
            json.dumps({"snapshots": [], "crossings": [crossing]}), encoding="utf-8")
        report = scene_validator.validate_layout_file(clean_dir, 24)
        harness.check(f"a crossing of {crossing['seconds']} s gives {expected or 'nothing'}",
                      harness.codes(report) == expected, report.render_summary())
    harness.check("the refusal says when and where", "from 3.5 s to 5.0 s" in report.findings[0].detail
                  and "x 800 to 1000, y 600 to 640" in report.findings[0].detail, report.findings[0].detail)


def test_an_object_resting_on_words_is_told_to_end_elsewhere_and_a_passing_one_to_take_another_path_defect():
    # Defect: round 12's repair worker was told "move it along another path" for a picture that came to rest on a name
    # for 8 seconds; its reasoning shows it worked out by hand where a path passes and never saw the picture stops
    # there, so the next attempt placed the same resting place. Fix: a crossing of 3 s or more says it rests there.
    clean_dir = Path(_build_scene_folder().output_root) / output_contract.SCENES_DIR_NAME / SLUG
    crossing = {"time": 13.5, "until": 21.5, "seconds": 8.0, "mover": "grabber", "text": "label:q1",
                "words": "Quadrant 1", "textBox": [627, 648, 147, 34]}
    passing = {**crossing, "time": 3.5, "until": 5.0, "seconds": 1.5}
    fixes = []
    for one in (crossing, passing):
        (clean_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(
            json.dumps({"snapshots": [], "crossings": [one]}), encoding="utf-8")
        fixes.append(scene_validator.validate_layout_file(clean_dir, 24).findings[0].fix)
    harness.check("a picture resting on words is told its last place is the fault",
                  "comes to rest on them" in fixes[0] and "end it at another place" in fixes[0], fixes[0])
    harness.check("a picture passing over words is told to take another path", "another path (`via`" in fixes[1],
                  fixes[1])
    # Defect: the same repair worker was told only where the words stand, so it moved a picture that never moved and
    # never saw where the covering picture stood. Fix: the finding names the covering picture's own place.
    with_box = {**crossing, "moverBox": [510, 360, 380, 280]}
    (clean_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(
        json.dumps({"snapshots": [], "crossings": [with_box]}), encoding="utf-8")
    detail = scene_validator.validate_layout_file(clean_dir, 24).findings[0].detail
    harness.check("the finding names where the covering picture stands", "'grabber' stands at x 510 to 890, y 360 to "
                  "640 then" in detail, detail)


def test_a_speech_bubble_over_a_name_is_refused_with_a_fix_for_a_bubble_defect():
    # Defect: a speech bubble shows for a moment inside an animation, so the animation-end check never saw one cover a name.
    # Fix: the page samples bubbles with the moving pictures; the finding names whose bubble it is and how to free it.
    clean_dir = Path(_build_scene_folder().output_root) / output_contract.SCENES_DIR_NAME / SLUG
    crossing = {"time": 10.67, "until": 12.33, "seconds": 1.67, "mover": "say:lena:1", "text": "label:bar1",
                "words": "90 bars a year!", "textBox": [560, 420, 180, 40]}
    (clean_dir / scene_validator.LAYOUT_REPORT_FILE).write_text(
        json.dumps({"snapshots": [], "crossings": [crossing]}), encoding="utf-8")
    report = scene_validator.validate_layout_file(clean_dir, 24)
    harness.check("refused, naming the speaker's bubble and a fix that moves the speaker or the words",
                  harness.codes(report) == {"MOTION_CROSSES_TEXT"}
                  and "the speech bubble of 'lena' covers '90 bars a year!'" in report.findings[0].detail
                  and "`via`" not in report.findings[0].fix and "'lena'" in report.findings[0].fix,
                  report.render_summary())


def test_the_text_check_alone_tells_whether_the_reviewer_is_worth_asking():
    clean_dir = Path(_build_scene_folder().output_root) / output_contract.SCENES_DIR_NAME / SLUG
    small = {"id": "b", "text": "tiny", "box": [100, 300, 150, 312], "lineHeightPx": 12}
    small_dir = Path(_build_scene_folder([small]).output_root) / output_contract.SCENES_DIR_NAME / SLUG
    harness.check("clean text: the reviewer is asked", scene_validator.validate_layout_file(clean_dir, 24).ok)
    harness.check("text too small: refused before any review",
                  harness.codes(scene_validator.validate_layout_file(small_dir, 24)) == {"TEXT_TOO_SMALL"})
    near = {"id": "c", "text": "nearly", "box": [100, 300, 150, 324], "lineHeightPx": 23.9}
    near_dir = Path(_build_scene_folder([near]).output_root) / output_contract.SCENES_DIR_NAME / SLUG
    harness.check("23.9 px against a limit of 24 passes: a pixel the eye cannot see",
                  scene_validator.validate_layout_file(near_dir, 24).ok,
                  str(harness.codes(scene_validator.validate_layout_file(near_dir, 24))))


def test_a_clip_five_frames_long_is_caught_before_the_reviewer_is_paid_for_defect():
    # Defect: a clip 310 frames long for 305 of narration was reviewed first and refused on its length after.
    harness.check("305 frames for 10.167 s: right", scene_validator.is_clip_length_right(305, 30, 10.167))
    harness.check("310 frames for 10.167 s: wrong", not scene_validator.is_clip_length_right(310, 30, 10.167))


def test_a_zoom_that_moves_shown_labels_out_of_view_passes_and_a_label_first_shown_out_of_view_does_not_defect():
    # Defect: every zoom was rejected, because the labels the zoom moved out of view ("Producer") counted as cut off.
    # Fix: a label wholly outside the picture is a finding only in the animation it first appears in; a cut label always is.
    paths = _build_scene_folder()
    producer_before = {"id": "node:P", "text": "Producer", "box": [431, 544, 653, 583], "lineHeightPx": 39}
    producer_zoomed = {"id": "node:P", "text": "Producer", "box": [-1068, 563, -280, 701], "lineHeightPx": 138}
    focused = {"id": "node:P0", "text": "P0", "box": [855, 484, 1065, 623], "lineHeightPx": 139}
    new_outside = {"id": "node:R0", "text": "Off 0", "box": [2143, -244, 2565, -100], "lineHeightPx": 144}
    frame = {"width": 1920, "height": 1080}
    _write(paths.output_root / output_contract.SCENES_DIR_NAME / SLUG / scene_validator.LAYOUT_REPORT_FILE,
           {"snapshots": [{"animation": 1, "frame": frame, "texts": [producer_before]},
                          {"animation": 2, "frame": frame, "texts": [producer_zoomed, focused, new_outside]}]})
    details = [finding.detail for finding in _check(paths).findings if finding.code == "TEXT_OFF_FRAME"]
    harness.check("only the label first shown out of view", len(details) == 1 and "Off 0" in details[0], str(details))


def test_an_empty_form_field_is_not_a_text_shown_outside_the_picture_defect():
    # Defect: an app screen's email field, empty until a later animation types into it, measured as a 0 x 0 box at the
    # frame's corner and was refused as "'' is shown outside the picture", in a wide and a tall frame alike. Fix: an
    # empty text draws nothing, so the layout check leaves it out; a text with words outside the picture still fails.
    paths = _build_scene_folder()
    empty_field = {"id": "element:email", "text": "", "box": [0, 0, 0, 0], "lineHeightPx": 36}
    heading = {"id": "element:h", "text": "Welcome back", "box": [99, 267, 430, 323], "lineHeightPx": 40}
    new_outside = {"id": "element:x", "text": "Off", "box": [2143, -244, 2565, -100], "lineHeightPx": 40}
    frame = {"width": 1080, "height": 1040}
    _write(paths.output_root / output_contract.SCENES_DIR_NAME / SLUG / scene_validator.LAYOUT_REPORT_FILE,
           {"snapshots": [{"animation": 1, "frame": frame, "texts": [empty_field, heading]},
                          {"animation": 2, "frame": frame, "texts": [new_outside]}]})
    details = [finding.detail for finding in _check(paths).findings if finding.code == "TEXT_OFF_FRAME"]
    harness.check("only the text with words outside the picture", len(details) == 1 and "Off" in details[0],
                  str(details))


def test_a_zoom_that_crops_an_earlier_label_at_the_edge_passes_and_a_new_cut_label_does_not_defect():
    # Defect: a zoom onto a group pushed an earlier label ("Producer") half past the left edge and the scene was
    # refused, though a camera move crops like that by nature. Fix: a label the camera moved since the last animation is not
    # a layout fault; a label first shown cut by the edge still is.
    paths = _build_scene_folder()
    frame = {"width": 1920, "height": 1080}
    producer_before = {"id": "node:Producer", "text": "Producer", "box": [156, 567, 378, 606], "lineHeightPx": 39}
    producer_cropped = {"id": "node:Producer", "text": "Producer", "box": [-227, 569, 30, 614], "lineHeightPx": 45}
    new_cut = {"id": "node:Log", "text": "Log", "box": [1890, 432, 1990, 490], "lineHeightPx": 58}
    _write(paths.output_root / output_contract.SCENES_DIR_NAME / SLUG / scene_validator.LAYOUT_REPORT_FILE,
           {"snapshots": [{"animation": 1, "frame": frame, "texts": [producer_before]},
                          {"animation": 2, "frame": frame, "texts": [producer_cropped, new_cut]}]})
    details = [finding.detail for finding in _check(paths).findings if finding.code == "TEXT_OFF_FRAME"]
    harness.check("only the new label cut by the edge", len(details) == 1 and "Log" in details[0], str(details))


def test_words_in_the_side_band_a_phone_cuts_off_a_tall_frame_are_refused_defect():
    # Defect: TikTok and YouTube enlarge a tall video to fill a taller phone screen and cut about 100 px off each side; a
    # reel's year at x 100 passed the check, which only refused words within 8 px of the edge, and was hardly seen on the
    # phone. Fix: in a tall frame whose page names its side band, words reaching into that band are refused as
    # TEXT_IN_PHONE_CUT; words inside it, words in a wide frame and words the camera moved there pass.
    paths = _build_scene_folder()
    tall = {"width": 1080, "height": 1920, "phoneSideBandPx": 120}
    wide = {"width": 1920, "height": 1080}
    year = {"id": "year:a", "text": "1981", "box": [100, 300, 270, 360], "lineHeightPx": 57}
    caption = {"id": "caption:a", "text": "Queen Street", "box": [300, 1400, 960, 1460], "lineHeightPx": 57}
    right_label = {"id": "label:b", "text": "Burbank", "box": [700, 900, 975, 960], "lineHeightPx": 57}
    zoomed_before = {"id": "label:c", "text": "Winnetka", "box": [400, 600, 700, 660], "lineHeightPx": 57}
    zoomed_after = {"id": "label:c", "text": "Winnetka", "box": [40, 600, 520, 700], "lineHeightPx": 90}
    wide_year = {"id": "year:w", "text": "1990", "box": [60, 300, 230, 360], "lineHeightPx": 57}
    _write(paths.output_root / output_contract.SCENES_DIR_NAME / SLUG / scene_validator.LAYOUT_REPORT_FILE,
           {"snapshots": [{"animation": 1, "frame": tall, "texts": [year, caption, right_label, zoomed_before]},
                          {"animation": 2, "frame": tall, "texts": [zoomed_after]},
                          {"animation": 3, "frame": wide, "texts": [wide_year]}]})
    details = [finding.detail for finding in _check(paths).findings if finding.code == "TEXT_IN_PHONE_CUT"]
    harness.check("the year at x 100 and the label reaching x 975 are refused, nothing else",
                  len(details) == 2 and "1981" in details[0] and "Burbank" in details[1], str(details))


def test_words_that_lie_on_a_face_are_refused_defect():
    # Defect: a Short wrote the names of two people across their own faces, since a name stands at the top left when the
    # scene does not say where, and every check passed. Fix: the page tells where the photo's faces stand, and words that
    # lie on one are refused as TEXT_ON_FACE, each once; words below the chin, words whose edge only touches the face's box
    # and words over a face far smaller than they are pass.
    paths = _build_scene_folder()
    frame = {"width": 1080, "height": 1920, "phoneSideBandPx": 120}
    face_list = [{"box": [150, 100, 900, 1000]}, {"box": [500, 1410, 530, 1445]}]
    name = {"id": "text:a", "text": "Tiger Chen", "box": [120, 120, 520, 200], "lineHeightPx": 64}
    below = {"id": "text:b", "text": "Below the chin", "box": [120, 1200, 520, 1280], "lineHeightPx": 64}
    touching = {"id": "text:c", "text": "Touching", "box": [120, 995, 520, 1075], "lineHeightPx": 64}
    crowd = {"id": "text:d", "text": "Over a crowd", "box": [300, 1400, 800, 1480], "lineHeightPx": 64}
    _write(paths.output_root / output_contract.SCENES_DIR_NAME / SLUG / scene_validator.LAYOUT_REPORT_FILE,
           {"snapshots": [{"animation": 1, "frame": frame, "texts": [below, touching, crowd], "faces": face_list}],
            "eventSnapshots": [{"animation": 1, "time": time, "frame": frame, "texts": [name], "faces": face_list} for time in (1.0, 2.0)]})
    details = [finding.detail for finding in _check(paths).findings if finding.code == "TEXT_ON_FACE"]
    harness.check("only the name on the large face is refused, once", len(details) == 1 and "Tiger Chen" in details[0], str(details))


def test_a_major_fault_the_reviewer_sees_again_refuses_the_scene_again_defect():
    # Defect: a tall video's scene was refused once for a woman floating in the air, and the repair's major fault after
    # it was only "kept on record", so the scene went into the video with it. Fix: every major fault refuses the attempt.
    paths = _build_scene_folder(review={"issues": [{"animation": 2, "kind": "other", "severity": "major",
                                                    "detail": "the key bowl is as wide as Tom's chest"}], "summary": "s"})
    run_dir = Path(tempfile.mkdtemp())
    _write(run_dir / "work" / SLUG / "attempt-1" / "validation.json", {"findings": [{"code": "VISUAL_ISSUE"}]})
    warning_list: list[str] = []
    ctx = types.SimpleNamespace(paths=paths, run_dir=run_dir, log=types.SimpleNamespace(warning=warning_list.append))
    request = AttemptRequest(job_kind="enhance", attempt=2, repository=paths.output_root, module="m", paths=paths,
                             ignore=IgnoreList(), inputs={"slug": SLUG, "timing": {"duration": 93 / config.settings.video.fps}},
                             findings=[{"code": "VISUAL_ISSUE", "detail": "animation 2: Lena floats", "fix": "f"}])
    report = validation_service.validate(ctx, request)
    harness.check("the repaired scene is refused for the reviewer's new major fault",
                  [finding.code for finding in report.findings] == ["VISUAL_ISSUE"]
                  and "key bowl" in report.findings[0].detail, str(report.as_dict()))


def test_a_clip_longer_than_its_narration_is_refused():
    codes = harness.codes(_check(_build_scene_folder(frames=120)))
    harness.check("DURATION_MISMATCH", codes == {"DURATION_MISMATCH"}, str(codes))


def test_a_scene_that_holds_one_picture_unchanged_past_ten_seconds_is_refused_defect():
    # Defect: a place Short showed one fountain photo for 23 s; its camera moved at every sentence, but to boxes that
    # showed almost the same tall view, and every check passed until a rule checker read the built video's frames. Fix:
    # the scene check reads the rendered clip each second and refuses a stretch over 10 s that hardly changes.
    import subprocess
    for name, colours, is_refused in (("held", ["0x405060"] * 3, True), ("moving", ["0x405060", "0xd0b080", "0x203020"], False)):
        paths = _build_scene_folder(frames=420)
        clip = Path(paths.output_root) / output_contract.SCENES_DIR_NAME / SLUG / "video.mp4"
        inputs = []
        for colour in colours:
            inputs += ["-f", "lavfi", "-i", f"color=c={colour}:s=108x192:r=30:d=4.667"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
                        "".join(f"[{index}:v]" for index in range(3)) + "concat=n=3:v=1[v]", "-map", "[v]",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip)], check=True)
        report = scene_validator.validate_scene(paths, SceneCheckRequest(slug=SLUG, scene_duration=14.0, fps=30, min_text_px=24))
        codes = harness.codes(report)
        harness.check(f"{name}: refused as held only when the picture stays the same",
                      ("PICTURE_HELD" in codes) is is_refused, str(report.as_dict()))
        _, held_s = picture_hold_service.find_longest_held_stretch(clip)
        harness.check(f"{name}: the held stretch is measured over the limit only when held",
                      (held_s > picture_hold_service.HELD_LIMIT_S) is is_refused, str(held_s))


def test_thin_chalk_lines_drawn_on_a_board_are_a_change_defect():
    # Defect: two chalkboard scenes drew something new at every sentence and were refused as one picture held for 18 and
    # 26 s, since thin lines hardly move the mean grey of the whole frame. Fix: on a board the check counts the points that
    # changed strongly. A photo keeps the old measure, where a caption is no change, and an empty board is still refused.
    import subprocess
    line_filter = ",".join(f"drawbox=x=35:y={100 + 60 * k}:w=200:h=4:color=white:t=fill:enable='gte(t,{4 * k + 3})'" for k in range(3))
    for name, template, picture_filter, is_refused in (("lines on a board", "chalk_drawing", line_filter, False),
                                                       ("lines on a photo", "spotlight_photo", line_filter, True),
                                                       ("a board with nothing new", "chalk_drawing", "null", True)):
        paths = _build_scene_folder(frames=420)
        scene_dir = Path(paths.output_root) / output_contract.SCENES_DIR_NAME / SLUG
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x405040:s=270x480:r=30:d=14", "-vf", picture_filter,
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(scene_dir / "video.mp4")], check=True)
        _write(scene_dir / "timeline.json", {"scene": SLUG, "template": template})
        report = scene_validator.validate_scene(paths, SceneCheckRequest(slug=SLUG, scene_duration=14.0, fps=30, min_text_px=24))
        harness.check(f"{name}: refused as held only when nothing new is seen",
                      ("PICTURE_HELD" in harness.codes(report)) is is_refused, str(report.as_dict()))


def test_a_persons_own_recording_playing_is_not_a_held_picture_defect():
    # Defect: an actor Short's scene held his clip's first picture under the narrator's lead-in, as rule 33 asks, then
    # played his own 8-second greeting from one still camera; the check read both as one picture held 17 s and refused
    # the scene. Fix: the seconds of a line marked as the person's own recording never count toward a held stretch.
    import subprocess
    for name, recording_span, is_refused in (("narrated", None, True), ("own voice", (5.0, 14.0), False)):
        paths = _build_scene_folder(frames=420)
        clip = Path(paths.output_root) / output_contract.SCENES_DIR_NAME / SLUG / "video.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x405060:s=108x192:r=30:d=14",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip)], check=True)
        animation_list = [{"index": 1, "start": 0.0, "end": 4.5}]
        if recording_span:
            animation_list.append({"index": 2, "start": recording_span[0], "end": 11.0, "isRecording": True})
        _write(Path(paths.output_root) / output_contract.TIMING_FILE,
               {"schemaVersion": 1, "scenes": [{"slug": SLUG, "duration": 14.0, "animations": animation_list}]})
        report = scene_validator.validate_scene(paths, SceneCheckRequest(slug=SLUG, scene_duration=14.0, fps=30, min_text_px=24))
        codes = harness.codes(report)
        harness.check(f"{name}: refused as held only when no own recording plays",
                      ("PICTURE_HELD" in codes) is is_refused, str(report.as_dict()))


def test_a_compile_finding_is_the_attempt_s_finding_and_stops_the_checks():
    paths = _build_scene_folder()
    scene_dir = paths.output_root / output_contract.SCENES_DIR_NAME / SLUG
    _write(scene_dir / scene_validator.COMPILE_REPORT_FILE,
           {"findings": [{"code": "DIAGRAM_SYNTAX", "detail": "line 2", "fix": "rewrite it"}]})
    report = _check(paths)
    harness.check("only the compile finding", harness.codes(report) == {"DIAGRAM_SYNTAX"}, str(report.as_dict()))
    harness.check("its fix travels", report.findings[0].fix == "rewrite it")


def test_a_failed_render_is_refused_with_its_error():
    paths = _build_scene_folder()
    _write(paths.output_root / output_contract.SCENES_DIR_NAME / SLUG / scene_validator.RENDER_REPORT_FILE,
           {"ok": False, "error": "LaTeX failed on line 1"})
    report = _check(paths)
    harness.check("RENDER_FAILED with the error", harness.codes(report) == {"RENDER_FAILED"}
                  and "LaTeX" in report.findings[0].detail, str(report.as_dict()))


def test_a_major_review_issue_rejects_and_a_minor_one_does_not():
    review = {"issues": [{"animation": 1, "kind": "overlap", "severity": "major", "detail": "labels collide"},
                         {"animation": 1, "kind": "clutter", "severity": "minor", "detail": "busy"}], "summary": "s"}
    harness.check("VISUAL_ISSUE for the major one only",
                  [f.code for f in _check(_build_scene_folder(review=review)).findings] == ["VISUAL_ISSUE"])
    minor_only = {"issues": [{"animation": 1, "kind": "clutter", "severity": "minor", "detail": "busy"}], "summary": "s"}
    harness.check("a minor issue alone is accepted", _check(_build_scene_folder(review=minor_only)).ok)


def test_a_malformed_spec_is_refused_before_anything_else():
    paths = _build_scene_folder()
    _write(record_file_service.build_record_path(paths, SLUG), {"template": "bullets"})
    harness.check("SPEC_SCHEMA", harness.codes(_check(paths)) == {"SPEC_SCHEMA"})


def _build_timing_folder(seconds: float,
                         text: str = "Orders wait in a line, in the order they arrived.",
                         hold: float = 0.0,
                         video_format: str = "landscape",
                         total_seconds: float | None = None,
                         voice: str = "kokoro",
                         longest_seconds: float = 0.0,
                         shortest_seconds: float = 0.0,
                         recording: str = "") -> RunPaths:
    """A run folder whose phase 3 spoke one animation of `seconds`; `total_seconds` is the narration's length the file
    states (the animation's own seconds when none is given), `voice` is `none` for a run with no voice, `recording` the
    person's own recorded voice the animation plays in place of the narrator."""

    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    _write(root / output_contract.INPUT_FILE, {"language": "en", "videoFormat": video_format, "longestSeconds": longest_seconds,
                                               "shortestSeconds": shortest_seconds})
    script_animation = {"text": text, "cue": "row", "hold": hold}
    if recording:
        script_animation["recording"] = recording
    _write(root / output_contract.SCRIPT_FILE, {"scenes": [{"id": "s01-a", "animations": [script_animation]}]})
    (root / "a.wav").write_bytes(b"RIFF")
    _write(root / output_contract.TIMING_FILE, {"voice": voice, "totalSeconds": total_seconds or seconds,
                                                "scenes": [{"slug": "s01-a", "audio": "a.wav", "animations": [
        {"index": 1, "start": 0.0, "end": seconds, "seconds": seconds, "words": len(text.split()), "text": text,
         "audio": "a.wav"}]}]})

    return paths


def test_the_timing_validator_accepts_a_believable_pace_and_refuses_a_cut_animation():
    harness.check("49 characters in 2.6 s passes", timing_validator.validate_timing_file(_build_timing_folder(2.6)).ok)
    harness.check("in 0.9 s is a skipped-words pace",
                  harness.codes(timing_validator.validate_timing_file(_build_timing_folder(0.9))) == {"TIMING_PACE"})
    harness.check("in 0.2 s is a cut animation too",
                  "TIMING_ANIMATION" in harness.codes(timing_validator.validate_timing_file(_build_timing_folder(0.2))))


def test_a_video_whose_narration_passes_its_styles_longest_length_is_refused_in_phase_3_defect():
    # Defect: a long place video whose style allows 15 minutes had 1149 s of narration; phase 3 only warned and the build
    # drew on toward a 19-minute video. Fix: the timing check refuses a spoken narration longer than the run's
    # `longestSeconds`, which the Studio takes from the style's `longest_video_seconds`.
    over = timing_validator.validate_timing_file(_build_timing_folder(2.6, total_seconds=1149.0, longest_seconds=900.0))
    harness.check("1149 s against a style's 900 s is refused for its length", harness.codes(over) == {"TIMING_STYLE_LENGTH"},
                  over.render_summary())
    harness.check("the finding names the length and the limit, and sends the work back to the script",
                  "1149" in over.findings[0].detail and "900" in over.findings[0].detail
                  and "go back to phase 2" in over.findings[0].fix, f"{over.findings[0].detail} {over.findings[0].fix}")
    harness.check("it is a hard finding, never one a last attempt may keep", not over.is_acceptable)
    harness.check("850 s against 900 s passes",
                  timing_validator.validate_timing_file(_build_timing_folder(2.6, total_seconds=850.0, longest_seconds=900.0)).ok)
    harness.check("a run whose style names no longest length passes at any length",
                  timing_validator.validate_timing_file(_build_timing_folder(2.6, total_seconds=1149.0)).ok)


def test_a_video_whose_narration_falls_short_of_its_styles_shortest_length_is_refused_in_phase_3_defect():
    # Defect: a long place video whose style asks for at least 13 minutes had 748 s of narration; phase 3 only said "621 s
    # was asked" and the build drew 7 scenes for 15 minutes toward a 12-minute video. Fix: the timing check refuses a
    # spoken narration shorter than the run's `shortestSeconds`, which the Studio takes from `shortest_video_seconds`.
    under = timing_validator.validate_timing_file(_build_timing_folder(2.6, total_seconds=748.0, shortest_seconds=780.0))
    harness.check("748 s against a style's 780 s is refused for its length", harness.codes(under) == {"TIMING_STYLE_SHORT"},
                  under.render_summary())
    harness.check("the finding names the length and the least, and sends the work back to the script for more events",
                  "748" in under.findings[0].detail and "780" in under.findings[0].detail
                  and "go back to phase 2" in under.findings[0].fix and "never slow the voice" in under.findings[0].fix,
                  f"{under.findings[0].detail} {under.findings[0].fix}")
    harness.check("it is a hard finding, never one a last attempt may keep", not under.is_acceptable)
    harness.check("810 s against 780 s passes",
                  timing_validator.validate_timing_file(_build_timing_folder(2.6, total_seconds=810.0, shortest_seconds=780.0)).ok)
    harness.check("a run whose style names no shortest length passes at any length",
                  timing_validator.validate_timing_file(_build_timing_folder(2.6, total_seconds=40.0)).ok)


def test_a_short_whose_spoken_narration_reaches_the_shorts_limit_is_refused_in_phase_3_defect():
    # Defect: a Short with 203.2 s of spoken narration was accepted by phase 3 and the run called it complete, though a
    # video of 180 s or more is no Short. Fix: the timing check refuses a spoken tall video whose narration lasts
    # `video.shortsMaxSeconds` or more, and says what to do.
    over = timing_validator.validate_timing_file(_build_timing_folder(2.6, video_format="shorts", total_seconds=203.2))
    harness.check("a Short of 203.2 s is refused for its length alone", harness.codes(over) == {"TIMING_SHORTS_LENGTH"},
                  over.render_summary())
    harness.check("the finding names the length and the limit",
                  "203.2 s" in over.findings[0].detail and "a Short is under 180 s" in over.findings[0].detail,
                  over.findings[0].detail)
    harness.check("the finding sends the work back to the script", "go back to phase 2" in over.findings[0].fix,
                  over.findings[0].fix)
    harness.check("it is a hard finding, never one a last attempt may keep", not over.is_acceptable)
    harness.check("a Short of 178.4 s passes",
                  timing_validator.validate_timing_file(_build_timing_folder(2.6, video_format="shorts", total_seconds=178.4)).ok)
    harness.check("a Short of exactly 180 s is not under 180 s",
                  harness.codes(timing_validator.validate_timing_file(
                      _build_timing_folder(2.6, video_format="shorts", total_seconds=180.0))) == {"TIMING_SHORTS_LENGTH"})
    harness.check("a wide video of 203.2 s passes",
                  timing_validator.validate_timing_file(_build_timing_folder(2.6, total_seconds=203.2)).ok)
    harness.check("a Short with no voice has no narration to refuse",
                  timing_validator.validate_timing_file(_build_timing_folder(2.6, video_format="shorts", total_seconds=203.2,
                                                                             voice="none")).ok)
    saved_video = config.settings.video
    config.settings.video = saved_video.model_copy(update={"shorts_max_seconds": 240.0})
    try:
        harness.check("the limit is the one setting: at 240 s a Short of 203.2 s passes",
                      timing_validator.validate_timing_file(
                          _build_timing_folder(2.6, video_format="shorts", total_seconds=203.2)).ok)
    finally:
        config.settings.video = saved_video


def test_a_short_whose_held_last_picture_passes_the_limit_is_refused_in_phase_3_defect():
    # Defect: a narration of 179.8 s passed as a Short, though the finished video holds its last picture 1.5 s longer and lasts 181.3 s.
    # Fix: the timing check counts the held last picture, so the narration must last under 178.5 s.
    over = timing_validator.validate_timing_file(_build_timing_folder(2.6, video_format="shorts", total_seconds=179.8))
    harness.check("a narration of 179.8 s is refused", harness.codes(over) == {"TIMING_SHORTS_LENGTH"}, over.render_summary())
    harness.check("the fix names the most a narration may last", "178.5 s" in over.findings[0].fix, over.findings[0].fix)
    at_limit = timing_validator.validate_timing_file(_build_timing_folder(2.6, video_format="shorts", total_seconds=178.5))
    harness.check("a narration of exactly 178.5 s is refused", harness.codes(at_limit) == {"TIMING_SHORTS_LENGTH"}, at_limit.render_summary())


def test_a_worked_steps_hold_is_not_counted_as_slow_speech_defect():
    # Defect: a lesson's voice phase was refused twice for slow animations: each worked step's 1.5 s pause after its words
    # counted as speaking time. Fix: the pace is judged on the animation's seconds without its hold.
    long_text = "Orders wait in a line, in the order they arrived, and the cook takes the first."
    harness.check("78 characters in 6.0 s with a 1.5 s hold passes",
                  timing_validator.validate_timing_file(_build_timing_folder(6.0, long_text, hold=1.5)).ok)
    harness.check("the same animation with no hold is a stall",
                  harness.codes(timing_validator.validate_timing_file(_build_timing_folder(9.5, long_text)))
                  == {"TIMING_PACE"})


def test_a_short_animation_is_never_refused_for_being_slow_defect():
    # Defect: round 13's script was refused for "Phase One is the outline." (25 characters in 3.0 s, 8.4 a second): a short
    # animation is slow by its lead-in and pause alone. Fix: only an animation of 40 characters or more is judged for being slow.
    short = "Phase One is the outline."
    harness.check("25 characters in 3.0 s passes",
                  timing_validator.validate_timing_file(_build_timing_folder(3.0, short)).ok)
    long_text = "Orders wait in a line, in the order they arrived, and the cook takes the first."
    harness.check("78 characters in 9.5 s is still a stall",
                  harness.codes(timing_validator.validate_timing_file(_build_timing_folder(9.5, long_text)))
                  == {"TIMING_PACE"})
    harness.check("a short animation that is too fast is still refused",
                  harness.codes(timing_validator.validate_timing_file(_build_timing_folder(0.5, short)))
                  == {"TIMING_PACE"})


def test_a_persons_own_recording_is_never_refused_for_its_pace_defect():
    # Defect: a long actor video stopped after its whole voice step because the actor's own 17.9 s recording, which holds
    # a 4 s pause for the audience's laughter, read 8.0 characters a second. Fix: the pace check judges only the
    # narrator's spoken lines; a line that plays a person's recording keeps that person's own pace.
    words = ("That largely what I would be remembered for would be sitting in a large chair saying, engage. "
             "Or make it so. That would be fine by me.")
    harness.check("the recording with its pause passes",
                  timing_validator.validate_timing_file(_build_timing_folder(
                      17.9, words, recording="resource:talk.mp4@19.3-37.2")).ok)
    harness.check("the same words spoken that slowly by the narrator are still a stall",
                  harness.codes(timing_validator.validate_timing_file(_build_timing_folder(17.9, words)))
                  == {"TIMING_PACE"})


def test_sentence_pauses_and_spoken_numbers_are_not_counted_as_slow_speech_defect():
    # Defect: a Short's voice was refused as too slow for a line of speeds ("Q2_0 wrote 72.6 tokens a second.", 7.9
    # characters a second) though the voice was right: the pause after each sentence and the number's spoken words
    # ("seventy-two point six") counted against it. Fix: the pace is judged on the words as spoken, without the pauses.
    speeds = "Here it is with a short prompt. It wrote 72.6 tokens. Then 41.3 tokens. And then 25.1 tokens a second."
    harness.check("four sentences with three speeds in 11.5 s pass (102 raw characters read 8.9 a second)",
                  timing_validator.validate_timing_file(_build_timing_folder(11.5, speeds)).ok)
    harness.check("the same words in 30 s are still a stall",
                  harness.codes(timing_validator.validate_timing_file(_build_timing_folder(30.0, speeds)))
                  == {"TIMING_PACE"})


def _build_final_folder(media: dict, scenes_seconds: float = 10.0, decode: str = "",
                        kind_fields: dict | None = None) -> RunPaths:
    root = Path(tempfile.mkdtemp())
    video = root / "v.mp4"
    video.write_bytes(b"x")
    _write(root / output_contract.SUMMARY_FILE, {"video": str(video), "scenes": [{"seconds": scenes_seconds}],
                                                 "media": media, "decodeErrors": decode, **(kind_fields or {})})

    return RunPaths(repository=root, module="m", output_root_override=root)


GOOD_MEDIA = {"ok": True, "duration": 10.0, "video": {"codec": "h264", "pixFmt": "yuv420p", "width": 1920,
                                                     "height": 1080, "fps": 30.0, "duration": 10.0},
              "audioStreams": [{"codec": "aac", "sampleRate": 48000, "duration": 10.0}]}


def _judge_final(paths: RunPaths) -> set[str]:
    return harness.codes(final_video_validator.validate_final_video(paths, 1920, 1080, 30, 960))


def test_the_final_video_checks():
    harness.check("a good file passes", _judge_final(_build_final_folder(GOOD_MEDIA)) == set())
    wrong_size = {**GOOD_MEDIA, "video": {**GOOD_MEDIA["video"], "width": 1280}}
    harness.check("VIDEO_FORMAT", "VIDEO_FORMAT" in _judge_final(_build_final_folder(wrong_size)))
    drift = {**GOOD_MEDIA, "audioStreams": [{"codec": "aac", "sampleRate": 48000, "duration": 9.5}]}
    harness.check("AV_SYNC", "AV_SYNC" in _judge_final(_build_final_folder(drift)))
    harness.check("VIDEO_LENGTH", "VIDEO_LENGTH" in _judge_final(_build_final_folder(GOOD_MEDIA, 12.0)))
    harness.check("VIDEO_DECODE", "VIDEO_DECODE" in _judge_final(_build_final_folder(GOOD_MEDIA, decode="bad frame")))


def test_the_ending_hold_counts_in_the_video_length_defect():
    held_media = {**GOOD_MEDIA, "duration": 11.5, "video": {**GOOD_MEDIA["video"], "duration": 11.5},
                  "audioStreams": [{"codec": "aac", "sampleRate": 48000, "duration": 11.5}]}
    harness.check("a file with the scenes and the 1.5 s ending passes",
                  "VIDEO_LENGTH" not in _judge_final(_build_final_folder(held_media, kind_fields={"totalSeconds": 11.5})))
    harness.check("a file that stops at the last scene, with no ending, is refused",
                  "VIDEO_LENGTH" in _judge_final(_build_final_folder(GOOD_MEDIA, kind_fields={"totalSeconds": 11.5})))


SILENT_MEDIA = {**GOOD_MEDIA, "audioStreams": []}


def test_a_video_without_a_voice_passes_with_no_sound_track_and_is_refused_with_one():
    for kind in ("silent", "animation"):
        harness.check(f"{kind}: no sound track passes",
                      _judge_final(_build_final_folder(SILENT_MEDIA, kind_fields={"kind": kind})) == set())
        harness.check(f"{kind}: a sound track is refused",
                      _judge_final(_build_final_folder(GOOD_MEDIA, kind_fields={"kind": kind})) == {"AUDIO_TRACK"})
    harness.check("a narrated video with no sound track is refused",
                  "AUDIO_TRACK" in _judge_final(_build_final_folder(SILENT_MEDIA, kind_fields={"kind": "video"})))
    harness.check("a report from before kinds is judged as a narrated video",
                  "AUDIO_TRACK" in _judge_final(_build_final_folder(SILENT_MEDIA)))


GIF_MEDIA = {"ok": True, "duration": 8.6, "audioStreams": [],
             "video": {"codec": "gif", "pixFmt": "bgra", "width": 960, "height": 540, "fps": 15.0, "frames": 129,
                       "duration": 8.6}}
GIF_FIELDS = {"kind": "animation", "format": "gif"}


def test_an_animations_gif_is_judged_by_its_width_frames_and_length():
    harness.check("a GIF as long as its clip passes",
                  _judge_final(_build_final_folder(GIF_MEDIA, 8.6, kind_fields=GIF_FIELDS)) == set())
    harness.check("one GIF frame short still passes",
                  _judge_final(_build_final_folder({**GIF_MEDIA, "duration": 8.55}, 8.6, kind_fields=GIF_FIELDS))
                  == set())
    harness.check("half a second short is refused", _judge_final(
        _build_final_folder({**GIF_MEDIA, "duration": 8.1}, 8.6, kind_fields=GIF_FIELDS)) == {"VIDEO_LENGTH"})
    no_frames = {**GIF_MEDIA, "video": {**GIF_MEDIA["video"], "frames": 0}}
    harness.check("a GIF with no frames is refused",
                  "VIDEO_FORMAT" in _judge_final(_build_final_folder(no_frames, 8.6, kind_fields=GIF_FIELDS)))
    wide = {**GIF_MEDIA, "video": {**GIF_MEDIA["video"], "width": 1920}}
    harness.check("a GIF at the wrong width is refused",
                  "VIDEO_FORMAT" in _judge_final(_build_final_folder(wide, 8.6, kind_fields=GIF_FIELDS)))


def _build_still_folder(size: tuple[int, int] | None,
                        brightness_range: int) -> RunPaths:
    root = Path(tempfile.mkdtemp())
    picture = root / "kafka.png"
    if size is not None:
        canvas = np.zeros((size[1], size[0]), dtype=np.uint8)
        canvas[: size[1] // 2] = 200
        Image.fromarray(canvas).save(picture)
    _write(root / output_contract.SUMMARY_FILE, {"kind": "image", "image": str(picture), "source": "clip",
                                                 "seconds": 7.85, "brightnessRange": brightness_range})

    return RunPaths(repository=root, module="m", output_root_override=root)


def _judge_still(paths: RunPaths) -> set[str]:
    return harness.codes(still_image_validator.validate_still_image(paths, 1920, 1080))


def test_the_still_check_refuses_a_missing_a_wrong_sized_and_a_blank_picture():
    harness.check("a full-size picture with something on it passes",
                  _judge_still(_build_still_folder((1920, 1080), 200)) == set())
    harness.check("no picture", _judge_still(_build_still_folder(None, 200)) == {"C_MISSING"})
    harness.check("a picture at the reviewer's size",
                  _judge_still(_build_still_folder((960, 540), 200)) == {"STILL_SIZE"})
    harness.check("a blank picture", _judge_still(_build_still_folder((1920, 1080), 0)) == {"STILL_EMPTY"})
    not_png = _build_still_folder((1920, 1080), 200)
    (Path(not_png.output_root) / "kafka.png").write_bytes(b"GIF89a" + b"\x00" * 40)
    harness.check("a file that is no PNG", _judge_still(not_png) == {"STILL_SIZE"})


INTRODUCTION_PLAN = {"question": "Have you ever wondered where your coffee goes?",
                     "situation": "You pay at the counter, and soon a cup has your name on it.",
                     "topic": "Behind it is the café's order system: a cashier, a ticket rail and a barista.",
                     "promise": "Let us follow one order to the cup."}


def _build_outline_folder(kind: str,
                          scenes: list[dict],
                          duration_s: float,
                          introduction: dict | None = INTRODUCTION_PLAN,
                          agenda: dict | None = None,
                          is_duration_hard: bool = False,
                          video_format: str = "landscape") -> RunPaths:
    """A run input of `kind` and the outline a planner's answer becomes, written by the production writers."""

    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    request = RunInputRequest(topic="How a coffee order flows", document=None, duration_s=duration_s, language="en",
                              output_file=root / "coffee.png", output_kind=kind, is_duration_hard=is_duration_hard,
                              video_format=video_format)
    run_input_service.write_run_input(root, request)
    answer = {"title": "Coffee", "audience": "customers", "learning_goals": ["follow an order"],
              "introduction": introduction, "agenda": agenda, "scenes": scenes}
    chain_dispatch_service.RECORD_WRITERS["outline"](
        AttemptRequest(job_kind="outline", attempt=1, repository=root, module="m", paths=paths, ignore=IgnoreList()),
        answer)

    return paths


def _build_scene(number: int,
                 role: str,
                 target_seconds: float) -> dict:
    return {"id": f"s{number:02d}-order-path", "title": "The order's path", "role": role,
            "goal": "The viewer sees the order's path.", "context": "After the scene before it, the order goes on.",
            "visual_kind": "diagram", "target_seconds": target_seconds}


def _calculate_role_seconds(role: str) -> float:
    """The seconds a plan gives a scene of this role: room for an intro's four sentences and an agenda's stops."""

    return {"intro": 15.0, "agenda": 15.0}.get(role, 10.0)


def _judge_outline(paths: RunPaths) -> set[str]:
    run_input = run_input_service.read_run_input(paths.output_root)

    return harness.codes(outline_validator.validate_outline_file(paths, run_input, ["diagram", "title", "bullets",
                                                                                    "agenda"]))


def test_an_image_or_an_animation_outline_is_exactly_one_body_scene():
    harness.check("image: one body scene with no length passes",
                  _judge_outline(_build_outline_folder("image", [_build_scene(1, "body", 0)], 0.0)) == set())
    two = [_build_scene(1, "body", 0), _build_scene(2, "body", 0)]
    harness.check("image: two scenes are refused", "OUTLINE_SCENE_COUNT" in _judge_outline(
        _build_outline_folder("image", two, 0.0)))
    harness.check("image: an intro is refused", "OUTLINE_ROLES" in _judge_outline(
        _build_outline_folder("image", [_build_scene(1, "intro", 0)], 0.0)))
    harness.check("animation: one body scene of the asked length passes",
                  _judge_outline(_build_outline_folder("animation", [_build_scene(1, "body", 10)], 10.0)) == set())
    harness.check("animation: a scene far from the asked length passes", _judge_outline(
        _build_outline_folder("animation", [_build_scene(1, "body", 30)], 10.0)) == set())
    harness.check("video: one body scene is refused as unframed, and not as too few scenes",
                  _judge_outline(_build_outline_folder("video", [_build_scene(1, "body", 10)], 10.0))
                  == {"OUTLINE_ROLES"})


def test_an_outline_with_an_intro_plans_how_the_video_opens_defect():
    # Defect: a video opened on one sentence and went straight into explaining; the owner heard no introduction.
    # Fix: the planner plans the introduction (a question, the everyday situation, what the video shows) and an
    # outline with an intro scene and no such plan is refused.
    scenes = [_build_scene(1, "intro", 15), _build_scene(2, "body", 30), _build_scene(3, "body", 30),
              _build_scene(4, "summary", 15)]
    harness.check("a framed video with its introduction plan passes",
                  "OUTLINE_INTRO" not in _judge_outline(_build_outline_folder("video", scenes, 90.0)))
    harness.check("a framed video with no plan is refused",
                  "OUTLINE_INTRO" in _judge_outline(_build_outline_folder("video", scenes, 90.0, introduction=None)))
    statement = {**INTRODUCTION_PLAN, "question": "Coffee goes a long way."}
    harness.check("a question that asks nothing is refused",
                  "OUTLINE_INTRO" in _judge_outline(_build_outline_folder("video", scenes, 90.0, introduction=statement)))
    harness.check("one picture needs no plan", "OUTLINE_INTRO" not in _judge_outline(
        _build_outline_folder("image", [_build_scene(1, "body", 0)], 0.0, introduction=None)))


def _build_agenda_outline(body_count: int,
                          stop_scene_lists: list[list[str]],
                          label: str = "A stop",
                          has_agenda_scene: bool = True) -> RunPaths:
    """A framed video of `body_count` body scenes, its agenda scene second, and an agenda whose stops cover the given
    scene ids."""

    roles = ["intro", *(["agenda"] if has_agenda_scene else []), *(["body"] * body_count), "summary"]
    scenes = [{**_build_scene(number, role, _calculate_role_seconds(role)), "id": f"s{number:02d}-part",
               "visual_kind": "agenda" if role == "agenda" else "diagram"}
              for number, role in enumerate(roles, start=1)]
    agenda = {"stops": [{"label": label, "scenes": scene_list} for scene_list in stop_scene_lists]}
    asked_seconds = sum(_calculate_role_seconds(role) for role in roles)

    return _build_outline_folder("video", scenes, asked_seconds, agenda=agenda)


def test_two_body_scenes_make_an_agenda_of_two_stops_defect():
    # Defect: an owner's request asked for exactly two body scenes, so the agenda could hold two stops at most, and the
    # plan was refused for "the agenda has 2 stops" whatever it did. Fix: with fewer than three body scenes, one stop
    # per body scene is enough; with three or more, two stops are still too few.
    two_of_two = [["s03-part"], ["s04-part"]]
    harness.check("two stops over two body scenes pass", _judge_outline(_build_agenda_outline(2, two_of_two)) == set(),
                  str(_judge_outline(_build_agenda_outline(2, two_of_two))))
    two_of_three = [["s03-part", "s04-part"], ["s05-part"]]
    harness.check("two stops over three body scenes are still refused",
                  "OUTLINE_AGENDA" in _judge_outline(_build_agenda_outline(3, two_of_three)))


def test_an_outline_with_an_intro_plans_an_agenda_of_three_to_five_stops():
    # The owner asked for the video's stops shown as a route right after the intro: the planner plans 3 to 5 stops
    # that cover the body scenes in order, and the agenda scene that shows them, second.
    three = [["s03-part"], ["s04-part"], ["s05-part"]]
    harness.check("three stops over three body scenes pass", _judge_outline(_build_agenda_outline(3, three)) == set(),
                  str(_judge_outline(_build_agenda_outline(3, three))))
    with_summary = [["s03-part"], ["s04-part"], ["s05-part", "s06-part"]]
    harness.check("the summary may close the last stop",
                  _judge_outline(_build_agenda_outline(3, with_summary)) == set())
    harness.check("no agenda plan is refused", "OUTLINE_AGENDA" in _judge_outline(_build_agenda_outline(3, [])))
    harness.check("two stops are refused", "OUTLINE_AGENDA" in _judge_outline(
        _build_agenda_outline(3, [["s03-part"], ["s04-part", "s05-part"]])))
    six = [[f"s{number:02d}-part"] for number in range(3, 9)]
    harness.check("six stops are refused", "OUTLINE_AGENDA" in _judge_outline(_build_agenda_outline(6, six)))
    five = [[f"s{number:02d}-part"] for number in range(3, 7)] + [["s07-part", "s08-part"]]
    harness.check("five stops pass", _judge_outline(_build_agenda_outline(6, five)) == set())
    harness.check("a label of 25 characters is cut to 24 by the outline's writer and passes",
                  _judge_outline(_build_agenda_outline(3, three, label="x" * (outline_validator.MAX_STOP_CHARS + 1)))
                  == set())
    harness.check("stops out of order are refused", "OUTLINE_AGENDA" in _judge_outline(
        _build_agenda_outline(3, [["s04-part"], ["s03-part"], ["s05-part"]])))
    harness.check("a body scene no stop covers is refused", "OUTLINE_AGENDA" in _judge_outline(
        _build_agenda_outline(4, three)))
    harness.check("one picture needs no agenda", "OUTLINE_AGENDA" not in _judge_outline(
        _build_outline_folder("image", [_build_scene(1, "body", 0)], 0.0, introduction=None)))


def test_a_lesson_with_no_roadmap_passes_without_an_agenda_defect():
    # Defect: the owner asked a language lesson to name its topic and start teaching, with no roadmap; the plan was
    # refused for "the outline has an intro and no agenda scene" whatever it did. Fix: the agenda is the planner's
    # choice; only an agenda scene with no stops is refused.
    no_roadmap = _build_agenda_outline(3, [], has_agenda_scene=False)
    harness.check("an intro with no agenda scene and no stops passes", _judge_outline(no_roadmap) == set(),
                  str(_judge_outline(no_roadmap)))


def test_only_the_agenda_scene_is_drawn_as_an_agenda_and_it_comes_second():
    three = [["s03-part"], ["s04-part"], ["s05-part"]]
    paths = _build_agenda_outline(3, three)
    outline = json.loads(Path(paths.loop_items).read_text(encoding="utf-8"))
    outline["items"][2]["kind"] = "agenda"
    Path(paths.loop_items).write_text(json.dumps(outline), encoding="utf-8")
    harness.check("a body scene drawn as an agenda is refused", "OUTLINE_AGENDA" in _judge_outline(paths))
    outline["items"][2]["kind"] = "diagram"
    outline["items"][1], outline["items"][2] = outline["items"][2], outline["items"][1]
    Path(paths.loop_items).write_text(json.dumps(outline), encoding="utf-8")
    harness.check("an agenda scene third is refused", "OUTLINE_ROLES" in _judge_outline(paths))


def test_a_face_the_planner_names_must_be_one_the_program_can_find():
    three = [["s03-part"], ["s04-part"], ["s05-part"]]
    paths = _build_agenda_outline(3, three)
    outline = json.loads(Path(paths.loop_items).read_text(encoding="utf-8"))
    for presenter, expected in (("nobody", {"OUTLINE_PRESENTER"}), ("", set()), ("young-man-finn", set()),
                                ("man", set())):
        outline["presenter"] = presenter
        Path(paths.loop_items).write_text(json.dumps(outline), encoding="utf-8")
        harness.check(f"the planner's face {presenter!r} is judged {sorted(expected) or 'fine'}",
                      _judge_outline(paths) == expected, str(_judge_outline(paths)))
    outline["presenter"] = "nobody"
    Path(paths.loop_items).write_text(json.dumps(outline), encoding="utf-8")
    run_input = run_input_service.read_run_input(paths.output_root)
    report = outline_validator.validate_outline_file(paths, run_input, ["diagram", "title", "bullets", "agenda"])
    harness.check("the refusal names the faces to choose from", "young-man-finn" in report.findings[0].fix,
                  report.findings[0].fix)


def test_a_planned_scene_with_no_context_is_refused_defect():
    # Defect: a quote card came two scenes after its story with nothing before it, and the owner: "It was just out of
    # context". The plan never said what the viewer had to know before each scene.
    # Fix: every planned scene gives its `context`, and the plan is refused with a scene that has none (rule 43).
    roles = ["intro", "body", "summary"]
    scenes = [_build_scene(number=number, role=role, target_seconds=_calculate_role_seconds(role))
              for number, role in enumerate(roles, start=1)]
    scenes[1] = {**scenes[1], "context": ""}
    paths = _build_outline_folder(kind="video",
                                  scenes=scenes,
                                  duration_s=35.0)
    run_input = run_input_service.read_run_input(paths.output_root)
    report = outline_validator.validate_outline_file(paths, run_input, ["diagram", "title", "bullets", "agenda"])
    context_finding_list = [finding for finding in report.findings if finding.code == "OUTLINE_CONTEXT"]
    harness.check("only the scene with no context is refused for it",
                  [finding.detail for finding in context_finding_list] == ["`s02-order-path` has no context"],
                  report.render_summary())
    harness.check("the fix names the rule", "rule 43" in context_finding_list[0].fix if context_finding_list else False,
                  report.render_summary())


def test_an_outline_of_more_than_three_slides_is_refused_defect():
    # Defect: a video was planned as six word-only scenes out of twelve and looked like a slide deck. Fix: an outline
    # with more than three such scenes is refused, naming them, with the moving templates to use instead.
    kinds = ["title", "agenda", "number", "compare", "table", "map", "bullets"]
    roles = ["intro", "agenda", "body", "body", "body", "body", "summary"]
    agenda = {"stops": [{"label": "Part one", "scenes": ["s03-part"]}, {"label": "Part two", "scenes": ["s04-part"]},
                        {"label": "Part three", "scenes": ["s05-part", "s06-part"]}]}
    scenes = [{**_build_scene(index + 1, role, _calculate_role_seconds(role)), "visual_kind": kind, "id": f"s{index + 1:02d}-part"}
              for index, (kind, role) in enumerate(zip(kinds, roles))]
    paths = _build_outline_folder("video", scenes, 75.0, agenda=agenda)
    run_input = run_input_service.read_run_input(paths.output_root)
    report = outline_validator.validate_outline_file(paths, run_input, list(set(kinds)))
    harness.check("five slides are refused", harness.codes(report) == {"OUTLINE_SLIDES"}, report.render_summary())
    harness.check("the finding names them", "s03-part" in report.findings[0].detail, report.findings[0].detail)
    kinds[2:4] = ["unit_chart", "motion"]
    scenes = [{**_build_scene(index + 1, role, _calculate_role_seconds(role)), "visual_kind": kind, "id": f"s{index + 1:02d}-part"}
              for index, (kind, role) in enumerate(zip(kinds, roles))]
    paths = _build_outline_folder("video", scenes, 75.0, agenda=agenda)
    run_input = run_input_service.read_run_input(paths.output_root)
    harness.check("three slides pass", outline_validator.validate_outline_file(paths, run_input, list(set(kinds))).ok)


def _judge_script_report(kind: str,
                         animation_texts: list[str],
                         characters: list[dict] | None = None,
                         speakers: list[str] | None = None,
                         terms: list[str] | None = None,
                         is_duration_hard: bool = False,
                         video_format: str = "landscape",
                         recorded_texts: list[str] | None = None):
    paths = _build_outline_folder(kind, [_build_scene(1, "body", 10)], 10.0, is_duration_hard=is_duration_hard,
                                  video_format=video_format)
    if recorded_texts is not None:
        recorded_animations = [{"text": text} for text in recorded_texts]
        _write(Path(paths.output_root) / output_contract.TIMING_FILE,
               {"totalSeconds": 178.7, "scenes": [{"slug": "s01-order-path", "animations": recorded_animations}]})
    animations = [{"text": text, "cue": "the cashier appears"} for text in animation_texts]
    for animation, speaker in zip(animations, speakers or []):
        animation["speaker"] = speaker
    for animation, term in zip(animations, terms or []):
        animation["term"] = term
    _write(Path(paths.output_root) / output_contract.SCRIPT_FILE, {"characters": characters or [],
                                                                   "scenes": [{"id": "s01-order-path",
                                                                               "animations": animations}]})
    run_input = run_input_service.read_run_input(paths.output_root)

    return script_validator.validate_script_file(paths, run_input)


def _judge_script(kind: str,
                  animation_texts: list[str],
                  characters: list[dict] | None = None,
                  speakers: list[str] | None = None,
                  terms: list[str] | None = None,
                  is_duration_hard: bool = False,
                  video_format: str = "landscape") -> set[str]:
    return harness.codes(_judge_script_report(kind=kind,
                                              animation_texts=animation_texts,
                                              characters=characters,
                                              speakers=speakers,
                                              terms=terms,
                                              is_duration_hard=is_duration_hard,
                                              video_format=video_format))


KITCHEN_SENTENCE = "The cashier sends the order to the kitchen."   # 8 words, 43 characters


def test_a_shorts_script_whose_narration_would_reach_the_shorts_limit_is_refused_in_phase_2_defect():
    # Defect: a Short's script of 512 words was accepted in phase 2 and phase 3 spoke it as 203.2 s, though a Short is
    # under 180 s; nothing sent it back. Fix: in the tall format, a spoken script whose narration at the voice's estimated
    # pace would reach `video.shortsMaxSeconds` is refused, naming its words and the most words that fit.
    long_text = " ".join([KITCHEN_SENTENCE] * 30)               # 240 words, 1,319 characters
    text_list = [long_text] * 3                                 # 720 words, 3,957 characters
    report = _judge_script_report("video", text_list, video_format="shorts")
    finding_list = [finding for finding in report.findings if finding.code == "SCRIPT_SHORTS_LENGTH"]
    harness.check("the Short's script is refused for its length alone", harness.codes(report) == {"SCRIPT_SHORTS_LENGTH"},
                  report.render_summary())
    harness.check("it is a hard finding: the script goes back to the scriptwriter", not report.is_acceptable)
    narration = config.settings.narration
    chars_per_second = narration.chars_per_second["en"]
    quiet_seconds = 2 * narration.animation_gap_s + narration.tail_s + narration.lead_in_s    # 2 gaps, the tail, the opening
    narration_limit = config.settings.video.shorts_max_seconds - 1.5    # the finished video holds its last picture 1.5 s longer
    most_chars = (narration_limit - quiet_seconds) * chars_per_second
    most_words = int(720 * most_chars / 3957)
    harness.check("the finding names the script's 720 words and the 180 s limit",
                  "720 words" in finding_list[0].detail and "a Short is under 180 s" in finding_list[0].detail,
                  finding_list[0].detail)
    harness.check(f"the finding names the most words that fit, {most_words}", f"at most {most_words} words" in finding_list[0].fix,
                  finding_list[0].fix)
    harness.check("the same words in a wide video pass",
                  _judge_script("video", text_list, video_format="landscape") == set())
    harness.check("a Short of 3 animations of 10 sentences is about 91 s and passes",
                  _judge_script("video", [" ".join([KITCHEN_SENTENCE] * 10)] * 3, video_format="shorts") == set())
    harness.check("a Short with no voice has no narration to estimate",
                  _judge_script("silent", text_list, video_format="shorts") == set())
    saved_video = config.settings.video
    config.settings.video = saved_video.model_copy(update={"shorts_max_seconds": 300.0})
    try:
        harness.check("the limit is the one setting: at 300 s the 720 words pass",
                      _judge_script("video", text_list, video_format="shorts") == set())
    finally:
        config.settings.video = saved_video
    # Defect: a Michael Caine Short of 437 words, spoken at 1.1 by its profile, measured 178.7 s, but the check took the
    # voice's own pace, estimated 194.5 s and refused the script. Fix: the estimate speaks at the profile's speed.
    near_limit_text_list = [" ".join([KITCHEN_SENTENCE] * 22)] * 3   # about 193 s at the voice's own pace
    harness.check("a Short estimated over the limit at the voice's own pace is refused",
                  _judge_script("video", near_limit_text_list, video_format="shorts") == {"SCRIPT_SHORTS_LENGTH"})
    saved_narration = config.settings.narration
    config.settings.narration = saved_narration.model_copy(update={"language_speeds": {"en": 1.25}})
    try:
        harness.check("the pace follows the profile's speed: 1.25 times the voice's own characters a second",
                      abs(narration_service.build_pace("en").chars_per_second - saved_narration.chars_per_second["en"] * 1.25)
                      < 1e-9)
        harness.check("the same Short spoken at 1.25 fits under the limit and passes",
                      _judge_script("video", near_limit_text_list, video_format="shorts") == set())
    finally:
        config.settings.narration = saved_narration
    # Defect: on a resume, the same Caine script, already recorded at 178.7 s, was estimated at 180.4 s and refused before
    # any scene was drawn. Fix: once the voice is recorded for exactly these words, the measured length is judged in phase 3.
    harness.check("a Short whose voice is recorded for exactly its words is not estimated again",
                  harness.codes(_judge_script_report("video", near_limit_text_list, video_format="shorts",
                                                     recorded_texts=near_limit_text_list)) == set())
    changed_text_list = near_limit_text_list[:2] + [near_limit_text_list[2] + " " + KITCHEN_SENTENCE]
    harness.check("a Short whose words changed since the recording is estimated and refused",
                  harness.codes(_judge_script_report("video", changed_text_list, video_format="shorts",
                                                     recorded_texts=near_limit_text_list)) == {"SCRIPT_SHORTS_LENGTH"})


def test_an_introduction_of_one_sentence_is_refused_defect():
    # Defect: a video's introduction was one sentence ending on a question, and the next scene started explaining at
    # once; the owner heard a video with no introduction. Fix: an intro of a spoken video has at least three animations.
    lines = ["Have you ever wondered how a letter finds one house among millions?",
             "You drop it in a box on your street, and two days later it is at your aunt's door.",
             "Behind it is the postal system: every address has a postal code, and sorting centres read it.",
             "Let's follow one letter on its whole trip."]

    def judge(texts: list[str], kind: str) -> set[str]:
        report = validation_report.ValidationReport(subject="script")
        scene = {"id": "s01-intro", "animations": [{"text": text, "cue": "a letter in a box"} for text in texts]}
        script_validator._check_scene(report=report, scene=scene, item={"slug": "s01-intro", "role": "intro"},
                                      kind=kind)
        return harness.codes(report)

    harness.check("an intro of one animation is refused", "SCRIPT_INTRO" in judge(lines[:1], "video"))
    harness.check("an intro of three animations, the field never named, is refused",
                  "SCRIPT_INTRO" in judge(lines[:2] + lines[3:], "video"))
    harness.check("an intro of four animations passes", "SCRIPT_INTRO" not in judge(lines, "video"))
    harness.check("an image's intro is not held to it", "SCRIPT_INTRO" not in judge(lines[:1], "image"))


def test_english_is_planned_at_the_pace_a_whole_english_video_speaks_defect():
    # Defect: a 90 s English video ran 109 s; English was planned at 15.0 characters a second, a number never measured
    # on a whole video with the slowed lead-in before a term.
    # Fix: the pace is measured on a whole video's narrator animations: round 10's TCP handshake spoke 1340 characters in
    # 85.586 s (`03_timing.json`, each animation's text over its `seconds`), and the plan's speech time is within 2% of it.
    spoken_characters, spoken_seconds = 1340, 85.586
    planned_seconds = spoken_characters / narration_service.build_pace("en").chars_per_second
    harness.check("the planned speech time is within 2% of what the voice took",
                  abs(planned_seconds - spoken_seconds) <= 0.02 * spoken_seconds,
                  f"planned {planned_seconds:.1f} s, spoken {spoken_seconds} s")


def test_german_is_planned_at_the_pace_between_its_two_whole_videos_defect():
    # Defect: a 45 s German video came out 53.3 s: German was planned at 17.5 characters a second, the pace of one whole
    # video (a city budget, 17.7), and the next whole German video spoke 15.77.
    # Fix: the pace is the middle of the two whole videos' paces, 16.7.
    pace = narration_service.build_pace("de").chars_per_second
    harness.check("German's pace lies between its two whole videos', nearer neither than 0.1 to their middle",
                  15.77 < pace < 17.7 and abs(pace - (15.77 + 17.7) / 2) <= 0.1, f"{pace}")


def test_the_planner_is_told_the_scenes_add_up_to_the_length_less_the_opening_silence_defect():
    # Defect: the planner was told the scenes add up to the video's whole length (45 s), while a spoken video also holds
    # 2 s of silence before its first word, so a plan that followed the line ran 2 s over before any pace error.
    # Fix: the line asks for the length less that silence for a spoken video; a silent one has none.
    lead_in = config.settings.narration.lead_in_s
    spoken = outline_messages._render_length_line({"durationSeconds": 45, "outputKind": "video"})
    hard = outline_messages._render_length_line({"durationSeconds": 45, "outputKind": "video", "isDurationHard": True})
    silent = outline_messages._render_length_line({"durationSeconds": 45, "outputKind": "silent"})
    harness.check("a spoken video's wish asks for scenes adding up to 43 s", "add up to about 43" in spoken, spoken)
    harness.check("a spoken video's hard length asks for scenes adding up to 43 s", "add up to about 43" in hard, hard)
    harness.check("a silent video's scenes add up to its whole 45 s", "add up to about 45" in silent, silent)
    harness.check("the silence taken off is the one the validators count", lead_in == 2.0, f"{lead_in}")


ROUND_12_TARGETS = (10.0, 2.0, 9.0, 9.0, 9.0, 6.0)   # round 12's 45 s plan: intro, agenda, three body, summary


def _build_round_12_outline(targets: tuple[float, ...],
                            is_duration_hard: bool = False) -> RunPaths:
    """A 45 s spoken video shaped like round 12's: an intro, the agenda, three body scenes and a summary."""

    roles = ["intro", "agenda", "body", "body", "body", "summary"]
    scenes = [{**_build_scene(number, role, target), "id": f"s{number:02d}-part",
               "visual_kind": "agenda" if role == "agenda" else "diagram"}
              for number, (role, target) in enumerate(zip(roles, targets), start=1)]
    agenda = {"stops": [{"label": "A stop", "scenes": [f"s{number:02d}-part"]} for number in (3, 4, 5)]}

    return _build_outline_folder("video", scenes, 45.0, agenda=agenda, is_duration_hard=is_duration_hard)


def _judge_round_12_outline(targets: tuple[float, ...],
                            is_duration_hard: bool) -> set[str]:
    return _judge_outline(_build_round_12_outline(targets, is_duration_hard))


def test_an_about_length_never_refuses_a_plan_or_a_script_and_a_hard_length_does_defect():
    # Defect: round 12 asked for 45 s and was refused for its length again and again (a 10 s intro, a 2 s agenda, a
    # script 10 s over) until the run failed after six refusals, though the length was only a wish.
    # Fix: `--about-duration` is told to the workers and never checked; `--duration` is a hard length and keeps the
    # plan and script length checks.
    harness.check("about length: round 12's plan, a 10 s intro and a 2 s agenda for 45 s, passes",
                  _judge_round_12_outline(ROUND_12_TARGETS, False) == set())
    harness.check("about length: a plan whose scenes add up to twice the asked length passes",
                  _judge_round_12_outline((20.0, 10.0, 20.0, 20.0, 20.0, 10.0), False) == set())
    harness.check("hard length: round 12's plan is refused for its length",
                  "OUTLINE_DURATION" in _judge_round_12_outline(ROUND_12_TARGETS, True))
    harness.check("hard length: a plan with a 15 s intro and an 8 s agenda passes",
                  "OUTLINE_DURATION" not in _judge_round_12_outline((15.0, 8.0, 6.0, 6.0, 5.0, 4.0), True))
    short, long_animation = ["The cashier sends the order."], " ".join(["The cashier sends the order to the kitchen."] * 3)
    harness.check("about length: a video's script of one short animation passes", _judge_script("video", short) == set())
    harness.check("about length: a video's script of six long animations for a 10 s scene passes",
                  _judge_script("video", [long_animation] * 6) == set())
    harness.check("about length: a silent video's script of one short animation passes",
                  _judge_script("silent", short) == set())
    harness.check("hard length: a video's script of one short animation is refused for its length",
                  {"SCRIPT_SCENE_LENGTH", "SCRIPT_TOTAL_LENGTH"} <= _judge_script("video", short, is_duration_hard=True))
    harness.check("hard length: a silent video's script of one short animation is refused for its length",
                  {"SCRIPT_SCENE_LENGTH", "SCRIPT_TOTAL_LENGTH"} <= _judge_script("silent", short,
                                                                                   is_duration_hard=True))


def test_a_taste_finding_is_soft_and_a_finding_that_breaks_the_video_is_hard_defect():
    # Defect: a plan or a script refused again and again for a matter of taste (a length, a slide count, a short intro)
    # ended the whole run as failed. Fix: those findings are marked soft, so the last attempt is accepted with them,
    # while a finding that breaks the video (a digit the voice reads badly, a scene the script lacks) stays hard.
    paths = _build_round_12_outline(ROUND_12_TARGETS, True)
    run_input = run_input_service.read_run_input(paths.output_root)
    outline_report = outline_validator.validate_outline_file(paths, run_input, ["diagram", "title", "bullets", "agenda"])
    harness.check("a plan refused only for its length is soft", not outline_report.ok and outline_report.is_acceptable,
                  outline_report.render_summary())
    length_report = _judge_script_report("video", ["The cashier sends the order."], is_duration_hard=True)
    harness.check("a script refused only for its length is soft", not length_report.ok and length_report.is_acceptable,
                  length_report.render_summary())
    digits_report = _judge_script_report("video", ["The cashier takes 12 orders."], is_duration_hard=True)
    harness.check("a script with a digit in it is hard", not digits_report.is_acceptable, digits_report.render_summary())
    harness.check("a soft finding says so in its record",
                  all(finding.get("soft") for finding in length_report.as_dict()["findings"]))


def test_an_image_or_an_animation_script_has_no_length_to_keep():
    short = ["The cashier sends the order."]
    for kind in ("image", "animation"):
        harness.check(f"{kind}: a script far shorter than the length passes", _judge_script(kind, short) == set())
    harness.check("image: three animations pass", _judge_script("image", short * 3) == set())
    harness.check("image: four animations are refused", _judge_script("image", short * 4) == {"SCRIPT_ANIMATIONS"})
    harness.check("animation kind: six animations pass", _judge_script("animation", short * 6) == set())


def test_an_animation_is_never_refused_for_its_words_or_sentences_only_for_being_empty_defect():
    # Defect: a lively script ("Wait... older than Rome? Really!") and an animation of five short sentences were refused for
    # counting too many sentences, and an animation of 41 words for counting too many words, though a longer animation breaks
    # nothing. Fix: an animation is refused only when it has no words.
    harness.check("four short sentences pass", _judge_script("image", ["Wait... Older than Rome? Really! Yes."]) == set())
    harness.check("five sentences pass", _judge_script("image", ["One. Two. Three. Four. Five."]) == set())
    six_short = "So, unsorted data? Go linear. Sorted? Binary. Many lookups? A hash table."
    harness.check("six short sentences pass", _judge_script("image", [six_short]) == set())
    long_animation = " ".join(["The cashier sends the order to the kitchen."] * 6)
    harness.check("an animation of forty-eight words passes", _judge_script("image", [long_animation]) == set())
    harness.check("an animation with no words is refused", "SCRIPT_ANIMATION_LENGTH" in _judge_script("image", ["   "]))


def test_an_animation_is_said_by_the_narrator_or_a_named_character():
    lines = ["The cashier sends the order.", "Where is my coffee?"]
    ayse = [{"id": "ayse", "name": "Ayşe", "voice": "female"}]
    harness.check("a character's line passes", _judge_script("image", lines, ayse, ["narrator", "ayse"]) == set())
    harness.check("a speaker nobody named is refused",
                  _judge_script("image", lines, ayse, ["narrator", "mehmet"]) == {"SCRIPT_SPEAKER"})
    four = [{"id": f"c{number}", "name": f"C{number}", "voice": "male"} for number in range(4)]
    harness.check("four characters pass: the count is told to the scriptwriter and never checked",
                  _judge_script("image", lines, four) == set())
    twice = [{"id": "c0", "name": "C0", "voice": "male"}, {"id": "c0", "name": "C1", "voice": "female"}]
    harness.check("two characters with one id are refused", _judge_script("image", lines, twice) == {"SCRIPT_SPEAKER"})


def test_a_native_character_says_a_lesson_s_words_in_its_own_language_defect():
    # Defect: a run spoke one language, so an English lesson about German pronouns could only have its German words
    # said by the English voice. Fix: a character may carry its own `language`; its lines are left out of the
    # narration's language check, and a language no voice speaks is refused by name.
    lines = ["In German, the word for I is short.", "Ich. Ich bin müde, und das ist nicht gut.",
             "Ich means I, and you say it about yourself."]
    jonas = [{"id": "jonas", "name": "Jonas", "voice": "male", "language": "de"}]
    harness.check("an English lesson with a German native's line passes",
                  _judge_script("image", lines, jonas, ["narrator", "jonas", "narrator"]) == set())
    klingon = [{"id": "kor", "name": "Kor", "voice": "male", "language": "tlh"}]
    harness.check("a language no voice speaks is refused",
                  _judge_script("image", lines, klingon, ["narrator", "kor", "narrator"]) == {"SCRIPT_SPEAKER"})
    german_narration = ["Ich bin müde, und das ist nicht gut.", "Die Stadt ist mit dem Zug zu erreichen."]
    harness.check("the narrator's own lines in German are still refused in an English video",
                  "SCRIPT_LANGUAGE" in _judge_script("image", german_narration, jonas, ["narrator", "narrator"]))


def test_a_script_marks_no_term_for_the_echo_voice():
    # a Caine biography marked six words for the echo voice ("evacuee", "prefab"); the owner had the echo removed
    lines = ["The foam on top keeps the coffee warm.", "And the name is... crema."]
    harness.check("an animation with no term passes", _judge_script("image", lines) == set())
    harness.check("one marked term is refused", _judge_script("image", lines, terms=["", "crema"]) == {"SCRIPT_TERM"})
    two_terms = ["The holder is the portafilter.", "And the name is... crema."]
    harness.check("two marked terms are refused",
                  _judge_script("image", two_terms, terms=["portafilter", "crema"]) == {"SCRIPT_TERM"})
    report = _judge_script_report("image", lines, terms=["", "crema"])
    harness.check("the fix names the field", all("`term`" in finding.fix for finding in report.findings),
                  report.render_summary())


def test_a_name_with_a_digit_inside_it_is_no_number_defect():
    # Defect: round 13's script about D2V was refused three times for writing "D2V" and "MP4", names a voice spells out.
    # Fix: only digits standing alone, as a number, are refused.
    harness.check("D2V, MP4, 3D and 5G pass", _judge_script("image", ["D2V makes an MP4 in 3D over 5G."]) == set())
    harness.check("a year, a count and a percentage are refused",
                  all("SCRIPT_DIGITS" in _judge_script("image", [text]) for text in
                      ("It began in 2026.", "It has 12 workers.", "It saves 50% of time.", "That is 3.5 hours.")))


def test_a_number_written_in_digits_is_refused_in_the_script_not_after_the_voice_spoke_it_defect():
    # Defect: an animation holding "1,383,319" passed the script check, then the spoken animation ran far slower than its
    # characters promised and phase 3 refused it, where no retry could help. Fix: the script check refuses digits.
    harness.check("digits are refused", "SCRIPT_DIGITS" in _judge_script("image", ["The city has 1,383,319 people."]))
    harness.check("the same number in words passes",
                  _judge_script("image", ["The city has about one point four million people."]) == set())
