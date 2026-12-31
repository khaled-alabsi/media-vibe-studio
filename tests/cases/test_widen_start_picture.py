"""A dancer's standing picture gets more studio wall and stays the same in its middle."""

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import widen_start_picture

WALL, DRESS = (190, 195, 200), (10, 120, 70)


def _draw_dancer() -> Image.Image:
    picture = Image.new(mode="RGB", size=(576, 1024), color=WALL)
    picture.paste(DRESS, (200, 100, 376, 1000))

    return picture


def _is_wall(point: tuple[int, int, int]) -> bool:
    return all(abs(one - two) <= 10 for one, two in zip(point, WALL))


def test_the_picture_gets_the_asked_shape_and_keeps_the_dancer():
    wide = widen_start_picture.give_room(picture=_draw_dancer(), shape=(832, 1024))
    harness.check("it has the asked shape", wide.size == (832, 1024), str(wide.size))
    harness.check("the dancer stands in the middle as before", wide.getpixel((416, 500)) == DRESS, str(wide.getpixel((416, 500))))
    harness.check("the dancer is no wider", _is_wall(wide.getpixel((318, 500))), str(wide.getpixel((318, 500))))


def test_room_above_moves_the_dancer_down():
    high = widen_start_picture.give_room(picture=_draw_dancer(), shape=(832, 1024), share_above=0.25)
    middle = high.width // 2
    harness.check("it is a quarter higher", high.size == (1040, 1280), str(high.size))
    harness.check("the wall stands over her", _is_wall(high.getpixel((middle, 340))), str(high.getpixel((middle, 340))))
    harness.check("she begins lower by the added room", high.getpixel((middle, 360)) == DRESS and high.getpixel((middle, 1250)) == DRESS, "")


def test_the_new_wall_holds_no_stripes_defect():
    # Defect: the new wall was the last points of the picture drawn out to stripes; the video model took it for a stretched edge and drew her hand out along it.
    # Fix: the new wall has uneven light and grain, so that no row of it is the same from left to right.
    picture = Image.effect_noise(size=(576, 1024), sigma=30).convert("RGB")        # an edge with strong differences from row to row
    wall = np.asarray(widen_start_picture.give_room(picture=picture, shape=(832, 1024)), dtype=float)[:, :120].mean(axis=2)
    row_step = np.abs(np.diff(wall.mean(axis=1))).max()
    harness.check("the light changes softly from row to row", row_step < 1.5, f"{row_step:.2f}")
    harness.check("no row is one flat line", wall.std(axis=1).min() > 0.4, f"{wall.std(axis=1).min():.2f}")


def test_no_line_stands_where_the_picture_ended():
    wide = np.asarray(widen_start_picture.give_room(picture=_draw_dancer(), shape=(832, 1024)), dtype=float)[:, :300].mean(axis=(0, 2))
    step = np.abs(np.diff(wide)).max()
    harness.check("neighbouring columns differ by less than one shade", step < 1, f"{step:.2f}")


def test_the_wall_darkens_on_outside_the_picture_defect():
    # Defect: a studio wall that gets darker towards the picture's edge stopped doing so where the picture ended, and one saw a lighter frame round the dancer.
    # Fix: the new wall goes on from the light all along the edge and darkens on, less and less.
    width, height = 576, 1024
    across, down = np.meshgrid(np.arange(width), np.arange(height))
    cells_from_edge = np.minimum(np.minimum(across, width - 1 - across), down) / 6
    shade = 200 - 0.5 * np.clip(20 - cells_from_edge, 0, None)
    picture = Image.fromarray(np.repeat(shade[:, :, None], 3, axis=2).round().astype(np.uint8))
    high = np.asarray(widen_start_picture.give_room(picture=picture, shape=(832, 1024), share_above=0.16), dtype=float).mean(axis=2)
    beside, above = (high.shape[1] - width) // 2, high.shape[0] - height
    middle_row, middle_column = high[600:760].mean(axis=0), high[:, beside + 200:beside + 376].mean(axis=1)
    side_step = middle_row[beside + 30:beside + 60].mean() - middle_row[beside - 60:beside - 30].mean()
    top_step = middle_column[above + 30:above + 60].mean() - middle_column[above - 60:above - 30].mean()
    harness.check("the wall beside goes on a little darker than the edge", 2 < side_step < 9, f"{side_step:.1f}")
    harness.check("the wall above goes on a little darker than the edge", 2 < top_step < 9, f"{top_step:.1f}")


def test_a_picture_that_is_wide_enough_is_refused():
    try:
        widen_start_picture.give_room(picture=Image.new(mode="RGB", size=(900, 1024), color=WALL), shape=(832, 1024))
        refusal = ""
    except SystemExit as stop:
        refusal = str(stop)
    harness.check("it says that the picture is wide enough", "already" in refusal, refusal)
