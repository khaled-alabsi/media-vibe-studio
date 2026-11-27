"""Validate the exported still picture of an image run from its PNG and the report phase 6 wrote. A pure function over
bytes on disk."""

from __future__ import annotations

import json
import struct
from pathlib import Path

from models import output_contract
from models.validation_report import ValidationReport

EXPORT_PHASE_NUMBER = output_contract.PHASE_NUMBERS["finalize"]  # the phase a missing or wrong picture is fixed by
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"                          # the eight bytes every PNG opens with
PNG_HEADER_BYTES = 24                                         # signature, the header's length and name, width, height
MIN_BRIGHTNESS_RANGE = 24                                     # darkest to brightest pixel, 0-255: a blank frame is ~0


def _read_png_size(path: Path) -> tuple[int, int] | None:
    """The PNG's width and height from its header, or None when the file is no PNG."""

    head = path.read_bytes()[:PNG_HEADER_BYTES]
    if len(head) < PNG_HEADER_BYTES or not head.startswith(PNG_SIGNATURE) or head[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", head[16:24])

    return width, height


def validate_still_image(paths,
                         width: int,
                         height: int) -> ValidationReport:
    """Judge the exported picture: a PNG of `width` x `height` that is not a blank frame."""

    report = ValidationReport(subject=output_contract.SUMMARY_FILE)
    for code in ("C_MISSING", "STILL_SIZE", "STILL_EMPTY"):
        report.mark_ran(code)
    report_path = Path(paths.output_root) / output_contract.SUMMARY_FILE
    if not report_path.is_file():
        report.add("C_MISSING", f"phase {EXPORT_PHASE_NUMBER} wrote no report", fix=f"run phase {EXPORT_PHASE_NUMBER}")
        return report
    summary = json.loads(report_path.read_text(encoding="utf-8"))
    picture = Path(summary.get("image", ""))
    if not picture.is_file():
        report.add("C_MISSING", f"the picture {summary.get('image')} is missing",
                   fix=f"run phase {EXPORT_PHASE_NUMBER} again")
        return report
    size = _read_png_size(picture)
    if size != (width, height):
        report.add("STILL_SIZE", f"the picture is {size or 'not a PNG'}, not {width} x {height}",
                   fix=f"save the scene's frame at full size, {width} x {height}")
    brightness_range = int(summary.get("brightnessRange", 0))
    if brightness_range < MIN_BRIGHTNESS_RANGE:
        report.add("STILL_EMPTY", f"the picture's darkest and brightest pixels lie {brightness_range} apart: it is "
                                  f"blank, or was cut in the closing fade",
                   fix="save the frame as the last animation settles, before the scene fades out")

    return report
