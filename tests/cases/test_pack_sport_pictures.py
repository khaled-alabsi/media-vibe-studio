"""The photo of a place with its lamps off gets the night colour of the same photo with its lamps on."""

import sys
from pathlib import Path

import numpy as np

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import pack_sport_pictures

TEAL_NIGHT, INDIGO_NIGHT, LAMP = (10, 60, 90), (12, 18, 85), (255, 230, 150)


def _draw_place(night: tuple[int, int, int],
                has_light: bool) -> np.ndarray:
    """Give me a night sky with a black rock on the left and a lamp on the right."""

    place = np.full(shape=(90, 160, 3), fill_value=night, dtype=np.uint8)
    place[:, :50] = 2
    place[20:40, 120:140] = LAMP if has_light else (40, 70, 80)

    return place


def test_the_dark_photo_has_the_same_night_as_the_lit_one_defect():
    # Defect: the dark photo's night was teal and the lit one's indigo, so in a film a teal disc stood in the sky round every lamp that was off.
    # Now the dark photo is packed with the lit photo's night colour, and its lamps stay off.
    dark, lit = _draw_place(night=TEAL_NIGHT, has_light=False), _draw_place(night=INDIGO_NIGHT, has_light=True)
    matched = pack_sport_pictures.match_night(dark=dark, lit=lit)
    harness.check("the sky is within two steps of the lit photo's sky", np.abs(matched[60, 100].astype(int) - INDIGO_NIGHT).max() <= 2, str(matched[60, 100]))
    harness.check("the lamp is still off", matched[30, 130].max() < 90, str(matched[30, 130]))
    harness.check("the rock is still black", matched[:, :50].max() <= 4, str(matched[:, :50].max()))


def test_a_dark_photo_made_from_the_lit_one_has_every_lamp_off_defect():
    # Defect: the picture model's dark twin of a street kept some lamps on, hung a moon in the sky and left the lamps' colours on the wet ground.
    # Now a list can have the dark photo made from the lit one: the lamps are dim and grey, and what no lamp lights stays as it was.
    lit = _draw_place(night=INDIGO_NIGHT, has_light=True)
    dark = pack_sport_pictures.switch_lamps_off(lit=lit)
    lamp, sky = dark[30, 130].astype(int), dark[60, 100].astype(int)
    harness.check("the lamp is off", lamp.max() < 80, str(lamp))
    harness.check("the lamp's warm colour is gone", lamp[0] <= lamp[2], str(lamp))
    harness.check("the lamp is still seen as a thing before the sky", lamp.sum() > sky.sum(), f"{lamp} {sky}")
    harness.check("the sky stays blue and gets no lighter", sky[2] > sky[0] and sky.max() <= max(INDIGO_NIGHT), str(sky))
    harness.check("the rock is still black", dark[:, :40].max() <= 14, str(dark[:, :40].max()))


def test_a_place_with_its_fires_out_differs_from_the_lit_one_in_the_fires_alone_defect():
    # Defect: a hill's lit photo held smoke that its dark twin did not have, so in a film the equalizer switched on upright strips of smoke with hard edges.
    # Now a list can have the fires alone taken out of the lit photo: the sky, the hill and all haze are the same pixels in both.
    lit = np.full(shape=(200, 400, 3), fill_value=INDIGO_NIGHT, dtype=np.uint8)
    lit[80:] = (14, 16, 22)
    haze, fire = (90, 95, 110), (255, 170, 60)
    lit[100:120, 50:120] = haze
    lit[150:154, 200:204] = fire
    lit[80:83, 300:360:6] = fire      # a row of fires along the top of the hill, right under the sky
    dark = pack_sport_pictures.put_fires_out(lit=lit)
    harness.check("no sky runs into the top of the hill", dark[80:86, 290:370].max() <= 25, str(dark[80:86, 290:370].max()))
    harness.check("the fire is as dark as the hill round it", np.abs(dark[152, 202].astype(int) - (14, 16, 22)).max() <= 3, str(dark[152, 202]))
    harness.check("the haze is the same", (dark[100:120, 50:120] == haze).all(), str(dark[110, 80]))
    harness.check("the sky is the same", (dark[:80] == INDIGO_NIGHT).all(), str(dark[40, 40]))


def test_a_house_without_its_lamplight_keeps_its_evening_light_defect():
    # Defect: the dark photo of a lit car park had a darker sky and darker walls than the lit one, so in a film both switched on in upright strips with the lamps.
    # Now a list can have the lamplight alone taken off: sky and walls are the same pixels in both, and a ceiling the lamps light goes dark in its own shape.
    sky, wall, ceiling, lamp = (0, 90, 95), (60, 105, 100), (110, 95, 30), (255, 235, 120)
    lit = np.full(shape=(200, 400, 3), fill_value=sky, dtype=np.uint8)
    lit[60:80], lit[80:120], lit[90:94, 100:140] = wall, ceiling, lamp
    lit[91:93, 101:139] = (255, 252, 240)      # the middle of a tube is nearly white
    dark = pack_sport_pictures.take_lamplight_off(lit=lit).astype(int)
    harness.check("the sky is the same", (dark[:60] == sky).all(), str(dark[30, 30]))
    harness.check("the wall is the same", (dark[60:80] == wall).all(), str(dark[70, 30]))
    harness.check("the ceiling is dark and no longer yellow", dark[110, 30].max() <= 35 and dark[110, 30, 0] <= dark[110, 30, 2], str(dark[110, 30]))
    harness.check("the lamp is off", dark[90:94, 100:140].max() < 80, str(dark[92, 120]))


def test_small_fires_get_a_larger_flame_and_light_the_ground_round_them():
    lit = np.full(shape=(400, 800, 3), fill_value=INDIGO_NIGHT, dtype=np.uint8)
    lit[160:] = (14, 16, 22)
    lit[300:302, 400:402] = (200, 90, 30)
    lit[160:162, 600:602] = (200, 90, 30)      # on the ridge, right under the sky
    glowing = pack_sport_pictures.make_fires_glow(lit=lit, strength=1.0).astype(int)
    harness.check("the sky over the ridge stays", (glowing[:160] == INDIGO_NIGHT).all(), str(glowing[158, 600]))
    harness.check("the flame is brighter", glowing[300, 400].sum() > 320, str(glowing[300, 400]))
    harness.check("the flame is larger", glowing[300, 403, 0] > 60, str(glowing[300, 403]))
    harness.check("the ground beside it is warm", glowing[300, 412, 0] > 16, str(glowing[300, 412]))
    harness.check("the ground far from it stays", np.abs(glowing[380, 700] - (14, 16, 22)).max() <= 1, str(glowing[380, 700]))


def test_two_photos_with_nothing_in_common_are_refused():
    is_refused = False
    try:
        pack_sport_pictures.match_night(dark=np.zeros(shape=(40, 40, 3), dtype=np.uint8), lit=np.full(shape=(40, 40, 3), fill_value=250, dtype=np.uint8))
    except SystemExit as stopped:
        is_refused = "night" in str(stopped)
    harness.check("the packer says that it found no night to compare", is_refused)
