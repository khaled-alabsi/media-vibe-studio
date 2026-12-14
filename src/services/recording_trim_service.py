"""Cut the black seconds off the start of a screen recording, so a scene never opens on a black picture.

A recording made by the browser starts with a black picture until its first frame is drawn; played as a scene, the
viewer sees a second of black. The copy a build uses starts at the first lit frame; the kept recording is not changed.
A film with its own sound keeps its sound and its length, and shows its first lit frame while it was black."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from services import film_sound_service

BLACK_MIN_SECONDS = 0.2                                       # a black start shorter than this is not worth a re-encode
BLACK_MAX_SECONDS = 5.0                                       # a recording black for longer is not trimmed: it is not a black start
DETECT_TIMEOUT_S = 120
TRIM_TIMEOUT_S = 600
BLACK_START_PATTERN = re.compile(r"black_start:0(?:\.0+)?\s+black_end:([0-9.]+)")


def find_black_lead_seconds(recording: Path) -> float:
    """Give me how many seconds the recording starts black, 0 when its first picture is lit."""

    completed = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(recording), "-t", str(BLACK_MAX_SECONDS + 1),
                                "-vf", "blackdetect=d=0.1:pix_th=0.1", "-an", "-f", "null", "-"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=DETECT_TIMEOUT_S)
    match = BLACK_START_PATTERN.search(completed.stderr)

    return float(match.group(1)) if match else 0.0


def trim_black_lead(source: Path,
                    target: Path) -> float:
    """Write `target` as `source` without its black start (a plain copy when there is none, or it is not a start);
    give me how many seconds were cut, 0 for a film with its own sound, which keeps its length."""

    lead = find_black_lead_seconds(source)
    # written beside the target and moved onto it at the end: a failed or killed cut never leaves a half video that
    # later builds take for the finished one (the caller skips a target made from the source as it is now)
    part_file = target.with_name(f"{target.name}.part")
    try:
        if lead < BLACK_MIN_SECONDS or lead > BLACK_MAX_SECONDS:
            part_file.write_bytes(source.read_bytes())
            lead = 0.0
        else:
            if film_sound_service.has_audio_track(film_file=source):
                # the scene names seconds of this film and plays its sound, so nothing is taken off: its first lit
                # picture stands where it was black
                hold_filter = f"trim=start={lead:.3f},setpts=PTS-STARTPTS,tpad=start_mode=clone:start_duration={lead:.3f}"
                cut_arguments = ["-i", str(source), "-map", "0:v:0", "-map", "0:a:0", "-vf", hold_filter, "-c:a", "copy"]
                lead = 0.0
            else:
                cut_arguments = ["-ss", f"{lead:.3f}", "-i", str(source), "-an"]
            # the part file's ending names no film format, so the format is given for it
            completed = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *cut_arguments, "-c:v", "libx264",
                                        "-pix_fmt", "yuv420p", "-crf", "18", "-f", "mp4", str(part_file)],
                                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                                       timeout=TRIM_TIMEOUT_S)
            if completed.returncode != 0:
                raise RuntimeError(f"taking the black start off {source.name} failed: {completed.stderr.strip()[-400:]}")
        part_file.replace(target)
    finally:
        part_file.unlink(missing_ok=True)

    return lead
