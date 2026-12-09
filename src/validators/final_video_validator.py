"""Validate the finished video from the facts the assembly measured into its report. A pure function over bytes."""

from __future__ import annotations

import json
from pathlib import Path

from models import output_contract
from models import output_kind
from models.validation_report import ValidationReport

SYNC_TOLERANCE_S = 0.1                                        # audio and video end within 100 ms of each other
ASSEMBLY_PHASE_NUMBER = output_contract.PHASE_NUMBERS["finalize"]  # the phase a missing report or video is fixed by
LOOP_SEAM_MAX_SHARE = 0.01                                  # a GIF's last picture may differ from the first (or the one before it) in 1% of its pixels


def _check_loop_seam(report: ValidationReport,
                     loop_seam: dict) -> None:
    """A GIF plays again from its first picture: its last picture must match the first (no jump when it starts again)
    and its last effect must have finished (no cut while it still moves)."""

    for code in ("GIF_LOOP_JUMP", "GIF_ENDS_MOVING"):
        report.mark_ran(code)
    if loop_seam["jumpShare"] > LOOP_SEAM_MAX_SHARE:
        report.add("GIF_LOOP_JUMP", f"the GIF's last picture differs from its first in {loop_seam['jumpShare']:.1%} of its "
                                    f"pixels, so the picture jumps each time it starts again",
                   fix="end the scene as it starts: take everything off the screen before it ends, or finish on the "
                       "picture it began with",
                   is_soft=True)
    if loop_seam["endMotionShare"] > LOOP_SEAM_MAX_SHARE:
        report.add("GIF_ENDS_MOVING", f"the GIF's last two pictures differ in {loop_seam['endMotionShare']:.1%} of their "
                                      f"pixels, so its last effect is cut while it still moves",
                   fix="let the last effect finish before the scene ends: start it earlier or make it shorter, then hold "
                       "the finished picture",
                   is_soft=True)


def _check_gif(report: ValidationReport,
               media: dict,
               planned: float,
               gif_width: int,
               loop_seam: dict | None) -> None:
    """A GIF: at the asked width, with frames, and as long as its clip within one of its own frames; and, when its
    export measured how it starts again, with no jump and no effect cut at its end."""

    video = media.get("video") or {}
    if video.get("codec") != "gif" or video.get("width") != gif_width or not video.get("frames"):
        report.add("VIDEO_FORMAT", f"the GIF is {video}", fix=f"write a GIF {gif_width} pixels wide with every frame")
    frame_seconds = 1.0 / max(float(video.get("fps", 0)), 1.0)    # one frame of the GIF's own rate
    if abs(planned - media.get("duration", 0)) > frame_seconds:
        report.add("VIDEO_LENGTH", f"the clip lasts {planned:.3f} s, the GIF {media.get('duration')} s",
                   fix="turn the whole clip into the GIF")
    # a report written before the export measured the seam has no `loopSeam`, and is not judged for it
    if loop_seam is not None:
        _check_loop_seam(report=report, loop_seam=loop_seam)


def _check_sound(report: ValidationReport,
                 media: dict,
                 is_voiced: bool) -> None:
    """A narrated video has one AAC track as long as its picture; any other kind has no sound track at all."""

    video = media.get("video") or {}
    audio = media.get("audioStreams", [])
    if not is_voiced:
        if audio:
            report.add("AUDIO_TRACK", f"the audio streams are {audio}", fix="write the video with no sound track")
        return
    if len(audio) != 1 or audio[0].get("codec") != "aac":
        report.add("AUDIO_TRACK", f"the audio streams are {audio}", fix="mux exactly one AAC narration track")
    elif abs(audio[0]["duration"] - video.get("duration", 0)) > SYNC_TOLERANCE_S:
        report.add("AV_SYNC", f"audio {audio[0]['duration']:.3f} s, video {video.get('duration', 0):.3f} s",
                   fix="lay each scene's narration under exactly its clip's frames")


def validate_final_video(paths,
                         width: int,
                         height: int,
                         fps: int,
                         gif_width: int) -> ValidationReport:
    """Judge the finished file: an MP4 is H.264 yuv420p at the asked size and rate, with one AAC track as long as the
    picture when narrated and none otherwise; a GIF is `gif_width` wide, as long as its clip and loops without a jump."""

    report = ValidationReport(subject=output_contract.SUMMARY_FILE)
    for code in ("C_MISSING", "VIDEO_FORMAT", "AUDIO_TRACK", "AV_SYNC", "VIDEO_LENGTH", "VIDEO_DECODE"):
        report.mark_ran(code)
    report_path = Path(paths.output_root) / output_contract.SUMMARY_FILE
    if not report_path.is_file():
        report.add("C_MISSING", f"phase {ASSEMBLY_PHASE_NUMBER} wrote no report", fix=f"run phase {ASSEMBLY_PHASE_NUMBER}")
        return report
    summary = json.loads(report_path.read_text(encoding="utf-8"))
    media = summary.get("media", {})
    video = media.get("video") or {}
    if not Path(summary.get("video", "")).is_file() or not media.get("ok"):
        report.add("C_MISSING", f"the video {summary.get('video')} is missing or unreadable",
                   fix=f"run phase {ASSEMBLY_PHASE_NUMBER} again")
        return report
    planned = sum(scene["seconds"] for scene in summary.get("scenes", []))
    is_gif = summary.get("format") == output_kind.GIF_FORMAT
    if is_gif:
        _check_gif(report=report, media=media, planned=planned, gif_width=gif_width,
                   loop_seam=summary.get("loopSeam"))
    else:
        wanted = {"codec": "h264", "pixFmt": "yuv420p", "width": width, "height": height}
        wrong = {key: video.get(key) for key, value in wanted.items() if video.get(key) != value}
        if wrong or abs(float(video.get("fps", 0)) - fps) > 0.01:
            report.add("VIDEO_FORMAT", f"the video stream is {wrong or video.get('fps')}",
                       fix=f"encode {wanted} at {fps} fps")
        # a report written before runs had kinds is a narrated video's
        is_voiced = summary.get("kind", output_kind.VIDEO) in output_kind.VOICED_KINDS
        _check_sound(report, media, is_voiced)
    # the assembly holds the last picture after the last scene and records the whole length, the hold included
    planned_with_ending = float(summary.get("totalSeconds") or planned)
    if not is_gif and abs(planned_with_ending - media.get("duration", 0)) > SYNC_TOLERANCE_S:
        report.add("VIDEO_LENGTH", f"the scenes and the ending hold add up to {planned_with_ending:.3f} s, the file lasts "
                                   f"{media.get('duration')} s",
                   fix="join every scene clip once, in order")
    if summary.get("decodeErrors"):
        report.add("VIDEO_DECODE", f"decoding the file reported: {summary['decodeErrors'][:200]}",
                   fix="assemble the video again")

    return report
