"""Is a video or a picture really tall: a 9:16 screen whose picture fills its height, never a band in its middle.

A frame's content is every pixel that differs from the frame's background colour (its most common colour); content
rows closer than BLOCK_GAP_PX join one block, so a route strip at the top and captions at the bottom stand as blocks of
their own beside the scene. TALL or NOT TALL is read from the largest block: the picture a viewer looks at."""

from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

import config
from models import video_format
from services import video_assembly_service
from services import video_format_service

__all__ = ["TallFrameResult", "TallCheckResult", "measure_frame", "check_file"]

TALL_RATIO = 9 / 16                                           # width over height of a tall screen
RATIO_TOLERANCE = 0.01
CONTENT_COLOUR_DISTANCE = 40.0                                # a pixel this far from the background colour is content
# a row with this many content pixels holds content: a share of the width (11 px at 1 %) left out the rows a sequence's
# two lifelines or a tree's branches cross, and split a picture drawn down the whole frame into small blocks
CONTENT_ROW_PIXELS = 4
# a row inside a panel holds content too: a table's row band, 17 colour steps lighter than the background, was counted as
# empty and split the table into pieces; a quarter of a row this far from the background is a panel's row
PANEL_COLOUR_DISTANCE = 12.0
PANEL_ROW_SHARE = 0.25
EDGE_COLUMNS = 12                                             # the frame's background is read in this many edge columns
# content rows closer than this belong to one block: 80 px split a big title's lines, 100 px apart, into four blocks; a
# space of 6% of the screen reads as spacing, a wider one as a hole in the picture
BLOCK_GAP_PX = 120
TALL_FILL_SHARE = 0.60                                        # the largest block covers this share of the height
# A picture must reach the screen's top and bottom edges: a title's photo stopped 230 px above the bottom, a cream strip
# the owner saw at once, and the frame still passed, its caption box joining the photo into one tall block. An empty
# band at an edge is such a strip when its colour is nearly absent from the picture beside it; a 3D field whose own
# grass runs to the bottom shows that colour all over its picture, and is no strip
STRIP_COLOUR_SHARE = 0.10
EDGE_GAP_PX = 24                                              # empty rows between a picture and an edge allowed
SAMPLE_EVERY_S = 2.0                                          # a video is judged on one frame every this many seconds
# A scene draws its picture up in its first seconds (a title card before its bullets, a figure's first line), so a frame
# sampled there holds little and reads as a band. A sample that does not fill the screen is looked at again each
# SETTLE_STEP_S seconds for SETTLE_WINDOW_S seconds, and the fullest frame of those stands for it: a scene that really
# is a band stays one, as no frame of its seconds fills the screen.
SETTLE_STEP_S = 1.0
SETTLE_WINDOW_S = 2.0
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass(frozen=True)
class TallFrameResult:
    """One frame's measure: its size, its content blocks as (top row, bottom row), and the largest block's share."""

    width: int
    height: int
    block_list: list[tuple[int, int]]
    largest_share: float
    edge_gap_px: int = 0                                      # empty rows between a full-screen picture and an edge

    @property
    def is_tall_screen(self) -> bool:
        return abs(self.width / self.height - TALL_RATIO) <= RATIO_TOLERANCE

    @property
    def has_edge_gap(self) -> bool:
        return self.edge_gap_px > EDGE_GAP_PX

    @property
    def is_filled(self) -> bool:
        return self.is_tall_screen and self.largest_share >= TALL_FILL_SHARE and not self.has_edge_gap


@dataclass
class TallCheckResult:
    """A file's measure: each sampled frame by its time in seconds, and whether every frame is tall and filled."""

    path: Path
    frame_list: list[tuple[float, TallFrameResult]] = field(default_factory=list)

    @property
    def is_tall(self) -> bool:
        return bool(self.frame_list) and all(frame.is_filled for _, frame in self.frame_list)

    def render_report(self) -> str:
        """Give me the report a person reads: TALL or NOT TALL first, then one line per sampled frame."""

        filled_count = sum(1 for _, frame in self.frame_list if frame.is_filled)
        first = self.frame_list[0][1] if self.frame_list else None
        tall_word = "TALL" if self.is_tall else "NOT TALL"
        line_list = [f"{tall_word}: {self.path.name}, {first.width} x {first.height}" if first else f"{tall_word}: no frame",
                     f"  frames whose picture fills at least {TALL_FILL_SHARE:.0%} of the height: "
                     f"{filled_count}/{len(self.frame_list)}"]
        for seconds, frame in self.frame_list:
            block_text = ", ".join(f"rows {top}-{bottom}" for top, bottom in frame.block_list) or "no content"
            gap_text = (f"; the picture stops {frame.edge_gap_px} px before the screen's edge, an empty strip"
                        if frame.has_edge_gap else "")
            line_list.append(f"  {seconds:6.1f} s: picture fills {frame.largest_share:.0%} of the height "
                             f"({'9:16' if frame.is_tall_screen else 'not 9:16'}); {block_text}{gap_text}")

        return "\n".join(line_list)


def _find_background_colour(pixels: np.ndarray) -> np.ndarray:
    """The most common colour of the frame's left and right edge columns, counted on colours rounded to steps of 8 so
    noise does not split it. The whole frame's most common colour was a terminal's dark inside once its window grew
    large, and the real background then counted as content from top to bottom."""

    edge_pixels = np.concatenate([pixels[:, :EDGE_COLUMNS], pixels[:, -EDGE_COLUMNS:]], axis=1)
    rounded = (edge_pixels // 8).reshape(-1, 3)
    colours, counts = np.unique(rounded, axis=0, return_counts=True)

    return colours[counts.argmax()].astype(float) * 8 + 4


def measure_frame(picture: Image.Image) -> TallFrameResult:
    """Give me one frame's content blocks and how much of its height the largest one covers."""

    pixels = np.asarray(picture.convert("RGB"), dtype=np.int16)
    height, width = pixels.shape[:2]
    background = _find_background_colour(pixels)
    distance = np.sqrt(((pixels.astype(float) - background) ** 2).sum(axis=2))
    is_drawn_row_array = (distance > CONTENT_COLOUR_DISTANCE).sum(axis=1) >= CONTENT_ROW_PIXELS
    is_panel_row_array = (distance > PANEL_COLOUR_DISTANCE).mean(axis=1) >= PANEL_ROW_SHARE
    content_row_array = is_drawn_row_array | is_panel_row_array
    block_list: list[tuple[int, int]] = []
    for row in np.flatnonzero(content_row_array):
        if block_list and row - block_list[-1][1] <= BLOCK_GAP_PX:
            block_list[-1] = (block_list[-1][0], int(row))
        else:
            block_list.append((int(row), int(row)))
    largest = max((bottom - top + 1 for top, bottom in block_list), default=0)

    # an empty band at the top or the bottom edge is a strip when its colour is nearly absent from the rest of the frame
    is_background_array = distance <= CONTENT_COLOUR_DISTANCE
    content_rows = np.flatnonzero(content_row_array)
    edge_gap_px = 0
    if content_rows.size:
        top_band, bottom_band = int(content_rows[0]), int(height - 1 - content_rows[-1])
        if top_band and is_background_array[top_band:].mean() < STRIP_COLOUR_SHARE:
            edge_gap_px = top_band
        if bottom_band and is_background_array[:height - bottom_band].mean() < STRIP_COLOUR_SHARE:
            edge_gap_px = max(edge_gap_px, bottom_band)

    return TallFrameResult(width=width, height=height, block_list=block_list, largest_share=largest / height,
                           edge_gap_px=edge_gap_px)


def _read_duration(path: Path) -> float:
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)

    return float(json.loads(probe.stdout)["format"]["duration"])


def _measure_still(still: Path) -> TallFrameResult:
    """Measure a still as the viewer sees it: a tall scene's own frame (1080 x 1400) is first put on the tall screen
    as the assembly puts it, since a scene clip alone is never 9:16."""

    with Image.open(still) as picture:
        size = picture.size
    if size != video_format_service.read_scene_canvas(video_format.SHORTS):
        return measure_frame(Image.open(still))
    screen = still.with_name(f"{still.stem}-on-screen.png")
    canvas_filter = video_assembly_service.build_tall_canvas_filter(config.settings.video)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(still), "-filter_complex", canvas_filter, "-map", "[base]",
                    "-frames:v", "1", str(screen)], check=True)

    return measure_frame(Image.open(screen))


def _measure_video_frame(path: Path,
                         seconds: float,
                         work_dir: Path) -> TallFrameResult | None:
    """Give me the tall measure of the video's frame at `seconds`, or None when the video has no frame there."""

    still = work_dir / f"{seconds:.1f}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{seconds:.2f}", "-i", str(path), "-frames:v", "1",
                    str(still)], check=True)

    return _measure_still(still) if still.is_file() else None


def _pick_settled_sample(path: Path,
                   seconds: float,
                   frame: TallFrameResult,
                   duration: float,
                   work_dir: Path) -> tuple[float, TallFrameResult]:
    """Give me the sample at `seconds` as (time, frame): the frame itself when it fills the screen, else the fullest
    frame of the next SETTLE_WINDOW_S seconds, since a scene's first moments have little drawn yet."""

    best = (seconds, frame)
    later = seconds + SETTLE_STEP_S
    while not best[1].is_filled and later <= seconds + SETTLE_WINDOW_S and later < duration:
        later_frame = _measure_video_frame(path=path, seconds=later, work_dir=work_dir)
        if later_frame is None:
            break
        if later_frame.is_filled or later_frame.largest_share > best[1].largest_share:
            best = (later, later_frame)
        later += SETTLE_STEP_S

    return best


def check_file(path: Path) -> TallCheckResult:
    """Give me the tall check of a picture, or of a video on one frame every SAMPLE_EVERY_S seconds, each judged on its
    settled picture (`_pick_settled_sample`); a tall scene's own clip or still is judged on the tall screen it will stand on."""

    result = TallCheckResult(path=path)
    with tempfile.TemporaryDirectory() as work_dir:
        if path.suffix.lower() in IMAGE_SUFFIXES:
            still = Path(work_dir) / f"still{path.suffix.lower()}"
            still.write_bytes(path.read_bytes())
            result.frame_list.append((0.0, _measure_still(still)))
            return result
        duration = _read_duration(path)
        seconds = min(0.5, duration / 2)
        while seconds < duration:
            frame = _measure_video_frame(path=path, seconds=seconds, work_dir=Path(work_dir))
            if frame is None:
                # the container's length can run past its last frame: a sample there has no picture, and ends here
                break
            result.frame_list.append(_pick_settled_sample(path=path, seconds=seconds, frame=frame, duration=duration,
                                                    work_dir=Path(work_dir)))
            seconds += SAMPLE_EVERY_S

    return result
