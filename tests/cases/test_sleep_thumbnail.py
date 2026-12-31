"""The thumbnail of a sleep video is a picture of the video itself, lit up so far that one sees it small."""

import sys
from pathlib import Path

from PIL import Image
from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import draw_sleep_thumbnail


def test_a_dark_picture_is_lit_up_and_keeps_its_parts():
    dark = Image.new(mode="RGB", size=(1920, 1080), color=(10, 20, 40))
    dark.paste(im=(160, 120, 60), box=(1400, 600, 1800, 1000))
    drawn = draw_sleep_thumbnail.light_up(picture=dark)
    night, lamp = drawn.getpixel((100, 100)), drawn.getpixel((1066, 533))
    harness.check("the size of a thumbnail", drawn.size == (1280, 720), str(drawn.size))
    harness.check("the night is brighter and still dark", 20 < night[2] <= 68 and night[2] > 40, str(night))
    harness.check("the lamp is brighter and in its place", lamp[0] > 200, str(lamp))


def test_a_bright_picture_stays_as_it_is():
    bright = Image.new(mode="RGB", size=(1280, 720), color=(250, 240, 230))
    harness.check("nothing is lifted", draw_sleep_thumbnail.find_lift(picture=bright) == 1.0, str(draw_sleep_thumbnail.find_lift(picture=bright)))


def test_a_black_picture_is_not_lifted_without_end():
    black = Image.new(mode="RGB", size=(1280, 720), color=(2, 2, 2))
    harness.check("the lift has an end", draw_sleep_thumbnail.find_lift(picture=black) == draw_sleep_thumbnail.MOST_LIFT, str(draw_sleep_thumbnail.find_lift(picture=black)))
