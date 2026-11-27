"""The tall check reads a frame's pixels: a 9:16 screen whose picture fills its height is tall, a band in its middle is
not, and a wide screen is never tall. Frames are drawn here; nothing is rendered."""

import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from support import harness

from cli import tall_check_command
from models import video_format
from services import tall_check_service
from services import video_format_service

NAVY = (14, 22, 40)
WHITE = (240, 240, 240)


def _draw_screen(size: tuple[int, int],
                 picture_rows: tuple[int, int]) -> Image.Image:
    """A screen of the background colour with a picture (text-like stripes) between the two rows given."""

    screen = Image.new("RGB", size, NAVY)
    draw = ImageDraw.Draw(screen)
    for top in range(picture_rows[0], picture_rows[1], 60):
        draw.rectangle([80, top, size[0] - 80, min(top + 30, picture_rows[1])], fill=WHITE)

    return screen


def test_a_scene_in_the_middle_band_of_a_tall_screen_is_not_tall_defect():
    # Defect: scenes drawn 1080 x 1040 sat in the middle of the 1920 px screen with plain colour above and below, and
    # were reported to the owner as tall; the owner had to say it each time. Fix: a check that reads the pixels.
    band = tall_check_service.measure_frame(_draw_screen(size=(1080, 1920), picture_rows=(460, 1500)))
    harness.check("a 1040 px picture in the middle of a 1920 px screen is not tall",
                  band.is_tall_screen and not band.is_filled, f"{band.largest_share:.2f} {band.block_list}")
    full = tall_check_service.measure_frame(_draw_screen(size=(1080, 1920), picture_rows=(250, 1700)))
    harness.check("a picture from row 250 to 1700 fills the tall screen", full.is_filled,
                  f"{full.largest_share:.2f} {full.block_list}")
    wide = tall_check_service.measure_frame(_draw_screen(size=(1920, 1080), picture_rows=(40, 1040)))
    harness.check("a wide screen is never tall, however full", not wide.is_tall_screen and not wide.is_filled)


def test_a_scene_clip_alone_is_judged_on_the_tall_screen_it_stands_on():
    # a tall scene full but for its 40 px background edges fills the screen; one filled in its middle half does not
    scene_size = video_format_service.read_scene_canvas(video_format.SHORTS)
    with tempfile.TemporaryDirectory() as work_dir:
        full_still, half_still = Path(work_dir) / "full.png", Path(work_dir) / "half.png"
        _draw_screen(size=scene_size, picture_rows=(40, scene_size[1] - 40)).save(full_still)
        _draw_screen(size=scene_size, picture_rows=(scene_size[1] // 4, scene_size[1] * 3 // 4)).save(half_still)
        full = tall_check_service.check_file(full_still)
        half = tall_check_service.check_file(half_still)
    frame = full.frame_list[0][1]
    harness.check("a full scene still is measured on the 1080 x 1920 screen and is tall",
                  (frame.width, frame.height) == (1080, 1920) and full.is_tall,
                  f"{frame.width} x {frame.height}, {frame.largest_share:.2f}")
    harness.check("a scene filled only in its middle half is not tall", not half.is_tall,
                  f"{half.frame_list[0][1].largest_share:.2f}")


def test_the_check_tall_command_exits_1_for_a_band_and_2_for_a_missing_file():
    with tempfile.TemporaryDirectory() as work_dir:
        band = Path(work_dir) / "band.png"
        _draw_screen(size=(1080, 1920), picture_rows=(460, 1500)).save(band)
        band_code = tall_check_command.cmd_check_tall(argparse.Namespace(paths=[band]))
        missing_code = tall_check_command.cmd_check_tall(argparse.Namespace(paths=[Path(work_dir) / "none.mp4"]))
    harness.check("a band is NOT TALL (exit 1) and a missing file exits 2", band_code == 1 and missing_code == 2,
                  f"{band_code} {missing_code}")


def _draw_photo_screen(photo_bottom: int) -> Image.Image:
    """A cream screen with a photo-like picture (a colour ramp, every pixel off the background) from the top down to
    `photo_bottom`, and a dark caption box burned over the bottom as the assembly burns one."""

    screen = Image.new("RGB", (1080, 1920), (246, 242, 232))
    draw = ImageDraw.Draw(screen)
    for row in range(photo_bottom):
        draw.line([(0, row), (1079, row)], fill=(120 + row % 80, 90, 60))
    draw.rectangle([170, 1540, 910, 1795], fill=(60, 64, 76))

    return screen


def test_a_photo_that_stops_before_the_screens_bottom_is_not_tall_defect():
    # Defect: a title's photo stopped 230 px above the screen's bottom and left a cream strip under it; the check
    # passed the frame (94% filled) since the caption box joined the photo into one block, and the owner saw the strip
    # at once. Fix: a picture covering the frame must reach the top and bottom edges.
    short = tall_check_service.measure_frame(_draw_photo_screen(photo_bottom=1690))
    harness.check("a photo ending at row 1690 over a 1920 px screen is not tall",
                  short.has_edge_gap and not short.is_filled, f"gap {short.edge_gap_px} {short.block_list}")
    full = tall_check_service.measure_frame(_draw_photo_screen(photo_bottom=1920))
    harness.check("a photo down to the bottom edge, the caption over it, is tall",
                  not full.has_edge_gap and full.is_filled, f"gap {full.edge_gap_px} {full.block_list}")
    card = tall_check_service.measure_frame(_draw_screen(size=(1080, 1920), picture_rows=(250, 1700)))
    harness.check("words on the background colour, with no photo, keep their margins", not card.has_edge_gap,
                  f"gap {card.edge_gap_px}")
    # a 3D field's flat grass runs from its middle to the bottom edge: the grass is the frame's most common colour, so
    # the rows of grass alone read as empty, yet the picture covers the screen
    field = Image.new("RGB", (1080, 1920), (140, 180, 110))
    draw = ImageDraw.Draw(field)
    for row in range(800):
        draw.line([(0, row), (1079, row)], fill=(200, 220, 240 - row % 40))
    for left in range(60, 1000, 220):
        draw.rectangle([left, 900, left + 90, 1300], fill=(60, 120, 110))
    grass = tall_check_service.measure_frame(field)
    harness.check("a picture whose own grass runs to the bottom edge has no strip", not grass.has_edge_gap,
                  f"gap {grass.edge_gap_px} {grass.block_list}")


def test_a_caption_and_a_route_strip_apart_from_the_scene_do_not_make_it_tall():
    screen = _draw_screen(size=(1080, 1920), picture_rows=(500, 1400))
    draw = ImageDraw.Draw(screen)
    draw.rectangle([100, 280, 980, 360], fill=WHITE)                # a route strip above the scene
    draw.rectangle([100, 1560, 980, 1640], fill=WHITE)              # a caption under it
    result = tall_check_service.measure_frame(screen)
    harness.check("the strip and the caption stand as blocks of their own; the scene alone is judged",
                  len(result.block_list) == 3 and not result.is_filled, f"{result.block_list}")


def _write_video(work_dir: Path,
                 name: str,
                 part_list: list[tuple[tuple[int, int], int]]) -> Path:
    """A 1080 x 1920 video of the screens `_draw_screen` makes, each as (picture rows, whole seconds on screen)."""

    still_list = []
    for number, (rows, seconds) in enumerate(part_list):
        still = work_dir / f"{name}-{number}.png"
        _draw_screen(size=(1080, 1920), picture_rows=rows).save(still)
        still_list.append((still, seconds))
    command = ["ffmpeg", "-v", "error", "-y"]
    for still, seconds in still_list:
        command += ["-loop", "1", "-framerate", "5", "-t", str(seconds), "-i", str(still)]
    video = work_dir / f"{name}.mp4"
    command += ["-filter_complex", f"concat=n={len(still_list)}:v=1:a=0,format=yuv420p", "-c:v", "libx264", str(video)]
    subprocess.run(command, check=True)

    return video


def test_a_scene_s_first_moments_with_little_drawn_do_not_make_a_tall_video_not_tall_defect():
    # Defect: the check judged the frames at 0.5 s, 2.5 s, ... of the video, and a scene that draws its picture up in its
    # first second or two (a title before the rest) was one sampled frame with little on it: NOT TALL for a video whose
    # picture filled the screen in every scene. Fix: a sample that does not fill the screen is judged by the fullest
    # frame of the next two seconds; a scene that stays a band is still one.
    with tempfile.TemporaryDirectory() as work_dir:
        folder = Path(work_dir)
        starts = _write_video(folder, "starts", [((250, 1700), 4), ((250, 400), 1), ((250, 1700), 5)])
        band = _write_video(folder, "band", [((250, 1700), 4), ((460, 1500), 6)])
        starting = tall_check_service.check_file(starts)
        staying = tall_check_service.check_file(band)
    harness.check("a scene that has little drawn at its first second and fills the screen by the third is tall",
                  starting.is_tall, starting.render_report())
    harness.check("a scene that stays a band for six seconds is not tall", not staying.is_tall, staying.render_report())
