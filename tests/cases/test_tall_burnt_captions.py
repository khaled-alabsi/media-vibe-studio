"""A tall video (YouTube Short) is watched with the sound off, so its spoken lines are burnt into the picture by default.
Wide videos keep their own choice. Nothing is rendered: the decision and the cues are checked on plain values."""

import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness

import config
from graph.nodes import finalize_run_node
from models import output_kind
from models import video_format
from services import run_input_service
from services import studio_project_service
from services import subtitle_image_service
from services import tts_service
from utils import srt_utils

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import project_store  # noqa: E402  the studio's own project file writer

TALL_LINE_LIST = [
    {"text": "This game was built in one go.", "start": 0.0, "end": 2.4},
    {"text": "Watch how the paddle follows the ball.", "start": 2.4, "end": 5.0},
]


def test_a_tall_video_burns_its_spoken_lines_into_the_picture_by_default():
    video = config.settings.video
    burns = finalize_run_node.should_burn_captions(run_input={"hasCaptions": True}, kind=output_kind.VIDEO,
                                                   video_settings=video, video_format_name=video_format.SHORTS)
    harness.check("a narrated tall video with the shipped settings burns its captions", burns is True, str(burns))
    harness.check("the shipped settings turn the tall captions on", video.shorts_burn_captions is True,
                  str(video.shorts_burn_captions))


def test_no_captions_still_keeps_a_tall_video_clear_of_words():
    video = config.settings.video
    burns = finalize_run_node.should_burn_captions(run_input={"hasCaptions": False}, kind=output_kind.VIDEO,
                                                   video_settings=video, video_format_name=video_format.SHORTS)
    harness.check("`--no-captions` leaves the tall video's picture without words", burns is False, str(burns))
    own_choice = video.model_copy(update={"shorts_burn_captions": False})
    burns = finalize_run_node.should_burn_captions(run_input={"hasCaptions": True}, kind=output_kind.VIDEO,
                                                   video_settings=own_choice, video_format_name=video_format.SHORTS)
    harness.check("a machine's own `shortsBurnCaptions false` still leaves the tall picture without words",
                  burns is False, str(burns))


def test_a_shorts_caption_keeps_every_letter_out_of_the_side_band_a_phone_cuts_defect():
    # Defect: a place Short's subtitle line started at x 115, inside the 120 px side band a phone's player cuts off
    # (constitution rule 8), since a line wrapped by its letter count alone can be wider than the safe frame. Fix: a
    # Short's line too wide for the safe frame wraps shorter.
    video = config.settings.video
    work_dir = Path(tempfile.mkdtemp())
    cue = {"text": "WWWWWWWWW " * 5 + "Wide letters fill a line.", "start": 0.0, "end": 2.0}
    subtitle_image_service.build_subtitle_overlay([cue], 2.0, work_dir, video_format.SHORTS)
    with Image.open(work_dir / "subtitle-images" / "cue-001.png") as picture:
        pixels = np.asarray(picture.convert("RGBA")).astype(int)
    letters = (pixels[:, :, 0] > 200) & (pixels[:, :, 3] > 200)
    columns = np.nonzero(letters.any(axis=0))[0]
    harness.check("the cue drew letters", columns.size > 0)
    harness.check("no letter lies in the side band",
                  columns.min() >= video.shorts_safe_side_px
                  and columns.max() < video.shorts_width - video.shorts_safe_side_px,
                  f"letters from x {columns.min()} to {columns.max()}")


def test_words_without_a_box_stand_on_the_picture_with_a_shadow_defect():
    # Defect: discovery videos wore the dark box of the actor videos under their words; the owner: "why you using same actor design for
    # discovery videos". Fix: with `has_box` off the words are white and larger, with a soft shadow and no box behind them.
    video = config.settings.video
    picture_dict = {}
    for has_box in (True, False):
        picture_path = Path(tempfile.mkdtemp()) / "cue.png"
        subtitle_image_service._draw_cue("The ground gave way.", video.shorts_width, video.shorts_height, picture_path, text_px=video.shorts_caption_px,
                                         line_chars=video.shorts_caption_chars, top_px=video.shorts_caption_top_px, side_px=video.shorts_safe_side_px,
                                         has_box=has_box)
        picture_dict[has_box] = np.asarray(Image.open(picture_path).convert("RGBA")).astype(int)
    is_box_pixel_dict = {has_box: (pixels[:, :, :3] == subtitle_image_service.BAND_COLOR[:3]).all(axis=2) & (pixels[:, :, 3] == subtitle_image_service.BAND_COLOR[3])
                         for has_box, pixels in picture_dict.items()}
    harness.check("the boxed words have the dark box", is_box_pixel_dict[True].sum() > 5000, str(is_box_pixel_dict[True].sum()))
    harness.check("the other words have no pixel of it", is_box_pixel_dict[False].sum() == 0, str(is_box_pixel_dict[False].sum()))
    letters_dict = {has_box: (pixels[:, :, :3].min(axis=2) > 235) & (pixels[:, :, 3] > 240) for has_box, pixels in picture_dict.items()}
    widths = {has_box: np.ptp(np.nonzero(letters.any(axis=0))[0]) for has_box, letters in letters_dict.items()}
    harness.check("they are larger than the boxed ones", widths[False] > widths[True], str(widths))
    row_list = np.nonzero(letters_dict[False].any(axis=1))[0]
    row, left = int(row_list[len(row_list) // 2]), int(np.nonzero(letters_dict[False][row_list[len(row_list) // 2]])[0][0])
    beside = picture_dict[False][row, left - 8]
    harness.check("a dark shadow lies right beside the letters", beside[3] > 120 and beside[:3].max() < 60, str(beside))
    harness.check("the shadow fades to nothing far from the words", picture_dict[False][row, 10, 3] == 0, str(picture_dict[False][row, 10]))


def test_a_wide_video_is_unchanged():
    video = config.settings.video
    wide_narrated = finalize_run_node.should_burn_captions(run_input={"hasCaptions": True}, kind=output_kind.VIDEO,
                                                           video_settings=video,
                                                           video_format_name=video_format.LANDSCAPE)
    harness.check("a wide narrated video follows `video.burnSubtitles` (off), not the tall setting",
                  wide_narrated is video.burn_subtitles and wide_narrated is False, str(wide_narrated))
    wide_silent = finalize_run_node.should_burn_captions(run_input={"hasCaptions": True}, kind=output_kind.SILENT,
                                                         video_settings=video,
                                                         video_format_name=video_format.LANDSCAPE)
    harness.check("a wide silent video still shows its captions", wide_silent is True, str(wide_silent))
    wide_silent_without = finalize_run_node.should_burn_captions(run_input={"hasCaptions": False},
                                                                 kind=output_kind.SILENT, video_settings=video,
                                                                 video_format_name=video_format.LANDSCAPE)
    harness.check("a wide silent video with `--no-captions` shows none", wide_silent_without is False,
                  str(wide_silent_without))


def test_a_wide_project_that_asks_for_burnt_subtitles_gets_them_in_the_picture_defect():
    # Defect: the long Bikini Atoll video for the Atlas of Everything channel was built with its German subtitles only as a
    # track inside the file, which YouTube does not show, so a viewer saw no German at all. Fix: a Studio project's
    # `burnSubtitles` goes into the run's input, and a wide narrated video with it burns its subtitles into the picture.
    video = config.settings.video
    burns = finalize_run_node.should_burn_captions(run_input={"hasCaptions": True, "burnSubtitles": True},
                                                   kind=output_kind.VIDEO, video_settings=video,
                                                   video_format_name=video_format.LANDSCAPE)
    harness.check("a wide narrated video whose project asks for burnt subtitles burns them", burns is True, str(burns))
    project = project_store.create_project(Path(tempfile.mkdtemp()), "Atoll", "long", "admin")
    project["scenes"][0]["animations"] = [{"words": "An atoll.", "mood": "neutral", "events": []}]
    for asked, expected in ((True, True), (None, False)):
        project.pop("burnSubtitles", None)
        if asked is not None:
            project["burnSubtitles"] = asked
        output_file = Path(tempfile.mkdtemp()) / "video.mp4"
        studio_project_service.write_run_folder(project, output_file, "studio-build")
        run_input = run_input_service.read_run_input(output_file.with_suffix(""))
        harness.check(f"a project with burnSubtitles {asked} gives the run burnSubtitles {expected}",
                      run_input.get("burnSubtitles", False) is expected, str(run_input.get("burnSubtitles")))


def test_each_spoken_line_is_a_caption_timed_to_its_audio_in_a_later_scene():
    scene_start = 31.5
    cue_list = srt_utils.build_cues(TALL_LINE_LIST, scene_start)
    harness.check("each short line is one caption", [cue["text"] for cue in cue_list]
                  == [line["text"] for line in TALL_LINE_LIST], str(cue_list))
    harness.check("each caption starts when its line starts, shifted by the scene's start",
                  [cue["start"] for cue in cue_list] == [31.5, 33.9], str([cue["start"] for cue in cue_list]))
    harness.check("each caption ends when its line ends",
                  [cue["end"] for cue in cue_list] == [33.9, 36.5], str([cue["end"] for cue in cue_list]))


def test_a_german_date_is_not_cut_after_its_day_number_defect():
    # Defect: a German subtitle broke after "als er am 12." and showed "Dezember" in the next caption, as if the day's
    # number ended a sentence. Fix: a caption and a spoken sentence never break between a day's number and its month.
    german = "Er war noch mit Faith verheiratet, als er am 12. Dezember 2026 im Alter von 87 Jahren starb."
    cue_list = srt_utils.build_cues(animations=[{"text": german, "start": 0.0, "end": 6.0}], offset=0.0)
    harness.check("the day stays with its month in one caption",
                  any("am 12. Dezember" in cue["text"] for cue in cue_list), str([cue["text"] for cue in cue_list]))
    sentence_list = tts_service.split_sentences(text="Er starb am 12. März. Er wurde 87. Er war verheiratet.")
    harness.check("the spoken German line is cut at its sentences only",
                  sentence_list == ["Er starb am 12. März.", "Er wurde 87.", "Er war verheiratet."], str(sentence_list))


def test_a_tall_caption_lies_at_the_bottom_of_the_picture_defect():
    # Defect: the captions were moved up to row 1364, about 70% of the height, to keep clear of the YouTube app's buttons,
    # and the owner, sending a screenshot: "It is number ten that I ask for fix it ... The subtitles are always in the
    # bottom". Fix: the captions start in the bottom fifth of the picture, and this test fails the moment they move up.
    video = config.settings.video
    band_bottom = video.shorts_caption_top_px + 2 * video.shorts_caption_px * 1.25 + 2 * 18   # two lines, with padding
    harness.check("the caption band starts in the bottom fifth of the screen",
                  video.shorts_caption_top_px >= video.shorts_height * 0.8, str(video.shorts_caption_top_px))
    harness.check("a two-line caption stays inside the screen", band_bottom <= video.shorts_height, str(band_bottom))


def test_subtitles_are_small_and_use_the_width_of_the_picture_defect():
    # Defect: a Short's subtitles broke after 42 letters of 40 px, a narrow block in the middle of the picture; the owner: "I want
    # a smaller font and wider text ... it's not using the whole space in widths". Fix: smaller letters and longer lines, a wide
    # video's too.
    video = config.settings.video
    spoken = "In nineteen fifty-one, after a few beers with friends, he joined the Air Force"
    for name, width, layout in (("a Short", video.shorts_width, {"text_px": video.shorts_caption_px,
                                                                 "line_chars": video.shorts_caption_chars,
                                                                 "top_px": video.shorts_caption_top_px}),
                                ("a wide video", 1920, {})):
        height = video.shorts_height if layout else 1080
        picture_path = Path(tempfile.mkdtemp()) / "cue.png"
        subtitle_image_service._draw_cue(spoken, width, height, picture_path, **layout)
        alpha = np.asarray(Image.open(picture_path).convert("RGBA"))[:, :, 3]
        column_list = np.flatnonzero(alpha.max(axis=0) > 0)
        row_list = np.flatnonzero(alpha.max(axis=1) > 0)
        band_width = int(column_list[-1] - column_list[0])
        if layout:
            harness.check(f"{name}: the letters are 36 px", video.shorts_caption_px == 36, str(video.shorts_caption_px))
            harness.check(f"{name}: a long line uses most of the width", band_width >= 0.7 * width, str(band_width))
            harness.check(f"{name}: it stays 100 px in from the sides", column_list[0] >= 100, str(column_list[0]))
        else:
            harness.check(f"{name}: a 78-letter line is not broken in two", len(row_list) < 100, f"{len(row_list)} rows")


def test_a_short_is_not_built_when_its_subtitles_are_moved_up_defect():
    # The owner: "a mechanic that rejects building the video when the title is not at the bottom". With the captions' row
    # moved up, a Short's build is refused before any scene is drawn, and drawing its captions raises.
    from services import studio_project_service
    saved = config.settings.video
    config.settings.video = saved.model_copy(update={"shorts_caption_top_px": 1364})
    try:
        refusal_list = studio_project_service.list_tall_template_refusals({"kind": "short", "scenes": []})
        try:
            subtitle_image_service.build_subtitle_overlay(cues=[], total_seconds=1.0, work_dir=Path(tempfile.mkdtemp()),
                                                          video_format_name=video_format.SHORTS)
            raised = ""
        except ValueError as refused:
            raised = str(refused)
    finally:
        config.settings.video = saved
    harness.check("a Short with its subtitles at row 1364 is refused before it is built",
                  any("subtitles of a Short" in line for line in refusal_list), str(refusal_list))
    harness.check("drawing a Short's subtitles at row 1364 stops with an error", "row 1364" in raised, raised)
    harness.check("a Short with its subtitles at the bottom is not refused",
                  studio_project_service.list_tall_template_refusals({"kind": "short", "scenes": []}) == [])


def test_a_film_shown_whole_keeps_above_the_tallest_caption_band_the_assembly_draws_defect():
    # Defect: a phone film in a Short lay under the burnt captions (a dark band from row 1690, two lines), so a basket and the
    # game's buttons were hidden. Fix: the scene is told the row where the tallest band starts (less a gap), taken from the same
    # measure the drawing of a caption uses, and fits the film above it.
    video = config.settings.video
    two_lines = " ".join(["Ågjpqy|É" * 5] * 2)
    picture_path = Path(tempfile.mkdtemp()) / "cue.png"
    subtitle_image_service._draw_cue(two_lines, video.shorts_width, video.shorts_height, picture_path, text_px=video.shorts_caption_px,
                                     line_chars=video.shorts_caption_chars, top_px=video.shorts_caption_top_px)
    alpha = np.asarray(Image.open(picture_path).convert("RGBA"))[:, :, 3]
    rows = np.flatnonzero(alpha.max(axis=1) > 0)
    strip_top = subtitle_image_service.find_caption_strip_top(video_format.SHORTS)
    harness.check("the drawn two-line caption has two lines of text", two_lines.count(" ") == 1 and len(rows) > 0, str(len(rows)))
    harness.check("the strip starts above the caption's first drawn row", strip_top < int(rows[0]), f"{strip_top} / {rows[0]}")
    harness.check("the strip starts a small gap above the band's top row", strip_top == video.shorts_caption_top_px - subtitle_image_service.CAPTION_GAP_PX,
                  str(strip_top))
    harness.check("the drawn band ends inside the picture, so the strip down to the bottom holds it", int(rows[-1]) < video.shorts_height,
                  str(rows[-1]))
    measured_top, measured_bottom = subtitle_image_service.measure_tallest_caption_band(video_format.SHORTS)
    harness.check("the measured tallest band holds the drawn one", measured_top <= rows[0] and rows[-1] <= measured_bottom + 1,
                  f"{measured_top}-{measured_bottom} / {rows[0]}-{rows[-1]}")


def test_a_scene_is_told_where_the_captions_start_only_when_the_video_burns_them():
    burning = subtitle_image_service.find_scene_caption_strip(is_burning_captions=True, video_format_name=video_format.SHORTS)
    silent = subtitle_image_service.find_scene_caption_strip(is_burning_captions=False, video_format_name=video_format.SHORTS)
    wide = subtitle_image_service.find_scene_caption_strip(is_burning_captions=True, video_format_name=video_format.LANDSCAPE)
    harness.check("a Short that burns captions keeps its film above row 1674", burning == {"top": 1674}, str(burning))
    harness.check("a video that burns none tells the scene so", silent is None, str(silent))
    harness.check("a wide video that burns captions has its strip over the wide band's rows (below the video's middle)",
                  wide is not None and 0.7 * 1080 < wide["top"] < 1080, str(wide))
