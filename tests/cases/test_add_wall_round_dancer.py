"""A dancer's start picture gets more wall over and beside her, and is refused when something of her touches its edge."""

import sys
from pathlib import Path

import numpy as np

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import add_wall_round_dancer

DRESS = (160, 60, 20)


def _draw_dancer() -> np.ndarray:
    """Give me a wall that grows lighter to the right, with a dress that stands at the lower edge and touches no other one."""

    shade_array = np.linspace(start=100, stop=140, num=200)[None, :, None]
    picture = np.broadcast_to(shade_array, shape=(200, 200, 3)).astype(np.uint8).copy()
    picture[20:, 60:140] = DRESS

    return picture


def test_she_is_smaller_and_stands_at_the_lower_edge():
    wider = add_wall_round_dancer.add_wall(picture=_draw_dancer(), share=0.8)
    dress_rows, dress_columns = np.nonzero(np.abs(wider.astype(int) - DRESS).max(axis=2) < 12)
    place = (dress_rows.min(), dress_rows.max(), dress_columns.min(), dress_columns.max())
    distance = np.abs(np.array(place) - (56, 199, 68, 131)).max()
    harness.check("the picture keeps its size", wider.shape == (200, 200, 3), str(wider.shape))
    harness.check("the dress has four fifths of its size and ends at the lower edge", distance <= 1, str(place))


def test_the_new_wall_has_the_colour_of_the_old_one():
    wider = add_wall_round_dancer.add_wall(picture=_draw_dancer(), share=0.8).astype(int)
    left, right, top = wider[150, 5, 0], wider[150, 194, 0], wider[5, 100, 0]
    harness.check("left, right and top go on in the wall's shades", abs(left - 102) <= 4 and abs(right - 138) <= 4 and abs(top - 120) <= 4, f"{left} {right} {top}")
    largest_step = np.abs(np.diff(wider[:30, :, 0], axis=1)).max()
    harness.check("no streak stands in the wall over her", largest_step <= 4, str(largest_step))


def test_a_sleeve_at_the_side_is_refused():
    picture = _draw_dancer()
    picture[90:130, :70] = DRESS
    message = ""
    try:
        add_wall_round_dancer.add_wall(picture=picture, share=0.8)
    except ValueError as error:
        message = str(error)
    harness.check("the picture is refused by what is wrong with it", "touches the picture's top or side" in message, message)
