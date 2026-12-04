"""Cut the black seconds off the start of a screen recording, so a scene never opens on a black picture.

A recording made by the browser starts with a black picture until its first frame is drawn; played as a scene, the
viewer sees a second of black. The copy a build uses starts at the first lit frame; the kept recording is not changed."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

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
    give me how many seconds were cut."""

    lead = find_black_lead_seconds(source)
    if lead < BLACK_MIN_SECONDS or lead > BLACK_MAX_SECONDS:
        target.write_bytes(source.read_bytes())
        return 0.0
    completed = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{lead:.3f}", "-i", str(source), "-an",
                                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(target)],
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=TRIM_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"cutting the black start off {source.name} failed: {completed.stderr.strip()[-400:]}")

    return lead
