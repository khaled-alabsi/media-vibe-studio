"""A dancer's standing picture gets room at both sides and stays the same in its middle."""

import sys
from pathlib import Path

from PIL import Image
from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import widen_start_picture

WALL, DRESS = (190, 195, 200), (10, 120, 70)


def _draw_dancer() -> Image.Image:
    picture = Image.new(mode="RGB", size=(576, 1024), color=WALL)
    picture.paste(DRESS, (200, 100, 376, 1000))

    return picture


def test_the_picture_gets_the_asked_shape_and_keeps_the_dancer():
    wide = widen_start_picture.widen_picture(picture=_draw_dancer(), shape=(832, 1024))
    harness.check("it has the asked shape", wide.size == (832, 1024), str(wide.size))
    harness.check("the dancer stands in the middle as before", wide.getpixel((128 + 288, 500)) == DRESS, str(wide.getpixel((416, 500))))
    harness.check("the dancer is no wider", wide.getpixel((128 + 190, 500)) == WALL, str(wide.getpixel((318, 500))))


def test_no_line_stands_where_the_picture_ended():
    wide = widen_start_picture.widen_picture(picture=_draw_dancer(), shape=(832, 1024))
    row = [wide.getpixel((x, 500))[0] for x in range(0, 300)]
    step = max(abs(one - two) for one, two in zip(row, row[1:]))
    harness.check("neighbours differ by one shade at most", step <= 1, str(step))


def test_room_above_moves_the_dancer_down_and_turns_nothing_round():
    high = widen_start_picture.add_room_above(picture=_draw_dancer(), share=0.25)
    harness.check("it is a quarter higher", high.size == (576, 1280), str(high.size))
    harness.check("the wall stands over her", high.getpixel((288, 340)) == WALL, str(high.getpixel((288, 340))))
    harness.check("she begins lower by the added room", high.getpixel((288, 360)) == DRESS and high.getpixel((205, 1250)) == DRESS, "")
    harness.check("her side stays her side", high.getpixel((190, 700)) == WALL and high.getpixel((380, 700)) == WALL, "")


def test_a_picture_that_is_wide_enough_is_refused():
    try:
        widen_start_picture.widen_picture(picture=Image.new(mode="RGB", size=(900, 1024), color=WALL), shape=(832, 1024))
        refusal = ""
    except SystemExit as stop:
        refusal = str(stop)
    harness.check("it says that the picture is wide enough", "already" in refusal, refusal)
