"""A tall video (YouTube Short) is watched with the sound off, so its spoken lines are burnt into the picture by default.
Wide videos keep their own choice. Nothing is rendered: the decision and the cues are checked on plain values."""

from support import harness

import config
from graph.nodes import finalize_run_node
from models import output_kind
from models import video_format
from utils import srt_utils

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


def test_each_spoken_line_is_a_caption_timed_to_its_audio_in_a_later_scene():
    scene_start = 31.5
    cue_list = srt_utils.build_cues(TALL_LINE_LIST, scene_start)
    harness.check("each short line is one caption", [cue["text"] for cue in cue_list]
                  == [line["text"] for line in TALL_LINE_LIST], str(cue_list))
    harness.check("each caption starts when its line starts, shifted by the scene's start",
                  [cue["start"] for cue in cue_list] == [31.5, 33.9], str([cue["start"] for cue in cue_list]))
    harness.check("each caption ends when its line ends",
                  [cue["end"] for cue in cue_list] == [33.9, 36.5], str([cue["end"] for cue in cue_list]))


def test_a_tall_caption_lies_in_the_bottom_band_and_leaves_the_middle_free():
    video = config.settings.video
    band_bottom = video.shorts_caption_top_px + 2 * video.shorts_caption_px * 1.25 + 2 * 18   # two lines, with padding
    harness.check("the caption band starts under the middle of the screen",
                  video.shorts_caption_top_px >= video.shorts_height * 0.8, str(video.shorts_caption_top_px))
    harness.check("a two-line caption stays inside the screen", band_bottom <= video.shorts_height, str(band_bottom))
