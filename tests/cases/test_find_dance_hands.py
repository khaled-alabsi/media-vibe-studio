"""The hands of a dancer are found in the masks of a clip, for sparks that trail behind them."""

import json
import sys
import tempfile
from pathlib import Path
from unittest import mock

import cv2
import numpy as np
from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import find_dance_hands

WIDTH, HEIGHT = 300, 500


def _draw_dancer(left_hand: tuple[int, int],
                 right_hand: tuple[int, int],
                 skirt_half_width: int = 20) -> np.ndarray:
    """Draw the mask of a dancer from pixel 100 to pixel 480, with straight arms from the shoulders to the given points."""

    mask = np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
    cv2.circle(mask, (150, 118), 18, 255, -1)
    cv2.rectangle(mask, (132, 136), (168, 300), 255, -1)
    cv2.rectangle(mask, (150 - skirt_half_width, 300), (150 + skirt_half_width, 480), 255, -1)
    cv2.line(mask, (140, 150), left_hand, 255, 8)
    cv2.line(mask, (160, 150), right_hand, 255, 8)

    return mask


def _check_place(label: str, found: list[float], pixel: tuple[int, int]) -> None:
    wanted = (pixel[0] / WIDTH, 1 - pixel[1] / HEIGHT)
    is_near = abs(found[0] - wanted[0]) < 0.04 and abs(found[1] - wanted[1]) < 0.04
    harness.check(label, is_near, f"{found} is not near {wanted}")


def test_a_hand_at_the_side_and_a_hand_over_the_head_are_found():
    hands = find_dance_hands.find_hands(mask=_draw_dancer(left_hand=(50, 170), right_hand=(200, 40)))
    _check_place(label="the left hand", found=hands[:2], pixel=(50, 170))
    _check_place(label="the raised right hand", found=hands[2:], pixel=(200, 40))


def test_a_flying_skirt_is_no_hand_defect():
    # Defect: a skirt that flew wider than the arms was taken for a hand, and the sparks came out of the dress.
    # Fix: only the upper body is searched.
    hands = find_dance_hands.find_hands(mask=_draw_dancer(left_hand=(80, 190), right_hand=(220, 190), skirt_half_width=140))
    _check_place(label="the left hand", found=hands[:2], pixel=(80, 190))
    _check_place(label="the right hand", found=hands[2:], pixel=(220, 190))


def test_the_head_is_no_hand_when_both_arms_hang_low_defect():
    # Defect: with both hands below the shoulders the top of the head counted as both hands, and the sparks came out of the hair.
    # Fix: a point's way is measured from the shoulders, and a way up counts less than a way out to the side.
    hands = find_dance_hands.find_hands(mask=_draw_dancer(left_hand=(75, 230), right_hand=(225, 230)))
    _check_place(label="the left hand", found=hands[:2], pixel=(75, 230))
    _check_place(label="the right hand", found=hands[2:], pixel=(225, 230))


def test_arms_close_to_the_body_give_no_hand_defect():
    # Defect: with an arm hanging straight down before her body her hair counted as the hand, and the sparks swarmed round her head.
    # Fix: a point over the shoulders and close to her middle is no hand, and that side holds nothing for this moment.
    hands = find_dance_hands.find_hands(mask=_draw_dancer(left_hand=(145, 280), right_hand=(230, 190)))
    harness.check("no left hand", hands[:2] == [None, None], str(hands))
    _check_place(label="the right hand", found=hands[2:], pixel=(230, 190))


SKIN, HAIR, SILK, WALL = (170, 195, 235), (150, 200, 225), (20, 80, 170), (150, 145, 145)          # blue, green, red


def _paint_dancer(hand_list: list[tuple[int, int]], hair: tuple[int, int, int] = HAIR) -> tuple[np.ndarray, np.ndarray]:
    """Give the mask and the picture of a dancer in a copper dress with long sleeves, with hair, face, neck, feet and the given bare hands."""

    mask = _draw_dancer(left_hand=(60, 260), right_hand=(240, 150))
    picture = np.full((HEIGHT, WIDTH, 3), WALL, dtype=np.uint8)
    picture[mask > 0] = SILK
    cv2.circle(picture, (150, 116), 18, hair, -1)
    cv2.circle(picture, (150, 120), 11, SKIN, -1)
    cv2.rectangle(picture, (142, 137), (158, 148), SKIN, -1)
    for place in [*hand_list, (140, 474), (160, 474)]:
        cv2.circle(mask, place, 9, 255, -1)
        cv2.circle(picture, place, 9, SKIN, -1)

    return mask, picture


def test_a_hand_that_hangs_low_out_of_a_wide_sleeve_is_found_defect():
    # Defect: a dancer filmed down to the hips had her hands lower than the upper body that was searched, so the sparks lay on her shoulders.
    # Fix: with the picture beside the mask the hands are the bare skin outside of her face.
    for hair in (HAIR, (30, 30, 35)):
        mask, picture = _paint_dancer(hand_list=[(60, 260), (240, 150)], hair=hair)
        hands = find_dance_hands.find_hands(mask=mask, picture=picture)
        _check_place(label="the low left hand", found=hands[:2], pixel=(57, 262))
        _check_place(label="the right hand", found=hands[2:], pixel=(243, 150))


def test_a_hidden_hand_gives_no_place_and_a_hand_before_the_body_does_defect():
    # Defect: a hand on her stomach lies inside the outline, and her shoulder was taken for it.
    # Fix: skin is found inside the outline too, and a hand nobody sees stands as null, never as her face or neck.
    mask, picture = _paint_dancer(hand_list=[(140, 230)])
    hands = find_dance_hands.find_hands(mask=mask, picture=picture)
    _check_place(label="the hand on her stomach", found=hands[:2], pixel=(138, 232))
    harness.check("the right hand is hidden", hands[2:] == [None, None], str(hands))
    mask, picture = _paint_dancer(hand_list=[])
    hands = find_dance_hands.find_hands(mask=mask, picture=picture)
    harness.check("nothing but her face and neck", hands == [None] * 4, str(hands))


def test_a_bent_arm_ends_at_the_fingers_and_not_at_the_elbow_defect():
    # Defect: with raised forearms her elbows lay further from her shoulders than her fingers, and the sparks came out of the sleeves' edges.
    # Fix: a hand ends where the bare skin is furthest from the cloth.
    mask, picture = _paint_dancer(hand_list=[])
    cv2.line(mask, (240, 150), (205, 100), 255, 14)
    cv2.line(picture, (240, 150), (205, 100), SKIN, 14)
    cv2.circle(picture, (240, 150), 12, SILK, -1)
    cv2.circle(mask, (240, 150), 12, 255, -1)
    hands = find_dance_hands.find_hands(mask=mask, picture=picture)
    _check_place(label="the raised right hand", found=hands[2:], pixel=(204, 98))


def test_one_hand_seen_in_two_pieces_is_not_both_hands_defect():
    # Defect: fingers in a shadow parted a hand into two places, and both hands lay on the same one while the other hand had no sparks.
    # Fix: the second hand is looked for on her other side, and on the same side only a hand's length away from the first.
    for finger_place in ((62, 262), (75, 200)):
        mask, picture = _paint_dancer(hand_list=[(40, 262), finger_place, (225, 160)])
        hands = find_dance_hands.find_hands(mask=mask, picture=picture)
        _check_place(label="the left hand", found=hands[:2], pixel=(38, 262))
        _check_place(label="the right hand", found=hands[2:], pixel=(227, 160))
    mask, picture = _paint_dancer(hand_list=[(40, 262), (62, 262)])
    hands = find_dance_hands.find_hands(mask=mask, picture=picture)
    harness.check("one hand in two pieces is one hand", hands[2:] == [None, None], str(hands))


def test_a_place_that_is_a_hand_for_a_moment_only_is_forgotten_defect():
    # Defect: her cheek counted as a hand for three points while hair covered the rest of her face, and sparks flew across her face.
    # Fix: a way of a hand that lasts less than half a second is taken out.
    hand_way = [[round(0.2 + 0.02 * number, 3), 0.5] for number in range(12)]
    cheek_way = [[None, None]] * 3 + [[0.5, 0.8]] * 3 + [[0.8, 0.6]] * 6
    track_list = [left + right for left, right in zip(hand_way, cheek_way)]
    clean_list = find_dance_hands.forget_short_ways(track_list=track_list)
    harness.check("the left hand stays", [hands[:2] for hands in clean_list] == hand_way, str(clean_list))
    harness.check("the cheek is gone", [hands[2:] for hands in clean_list] == [[None, None]] * 6 + [[0.8, 0.6]] * 6, str(clean_list))


def test_every_third_frame_gives_hands_and_an_empty_one_keeps_the_last():
    with tempfile.TemporaryDirectory() as folder_name:
        mask_folder = Path(folder_name) / "rise-masks"
        mask_folder.mkdir()
        dancer, nobody = _draw_dancer(left_hand=(50, 170), right_hand=(250, 170)), np.zeros((HEIGHT, WIDTH), dtype=np.uint8)
        for number in range(7):
            cv2.imwrite(str(mask_folder / f"{number:04d}.png"), nobody if number == 3 else dancer)
        with mock.patch.object(find_dance_hands, "read_fps", return_value=24.0):
            track_list = find_dance_hands.follow_hands(folder=Path(folder_name), clip_id="rise")
        with mock.patch.object(find_dance_hands, "read_fps", return_value=48.0):
            slow_track_list = find_dance_hands.follow_hands(folder=Path(folder_name), clip_id="rise")
    harness.check("frames 0, 3 and 6", len(track_list) == 3, str(len(track_list)))
    harness.check("the empty frame keeps the hands before it", track_list[1] == track_list[0], str(track_list))
    harness.check("frames 0 and 6 of a clip with 48 frames a second", len(slow_track_list) == 2, str(len(slow_track_list)))


def test_the_scene_file_holds_the_named_dances():
    with tempfile.TemporaryDirectory() as folder_name:
        folder, kit_path = Path(folder_name), Path(folder_name) / "garden-hands.js"
        for clip_id in ("rise", "solo"):
            (folder / f"{clip_id}-masks").mkdir()
            cv2.imwrite(str(folder / f"{clip_id}-masks" / "0000.png"), _draw_dancer(left_hand=(50, 170), right_hand=(250, 170)))
        with mock.patch.object(find_dance_hands, "read_fps", return_value=24.0), \
                mock.patch.object(sys, "argv", ["find_dance_hands.py", folder_name, "rise", "solo", "--into", str(kit_path)]):
            find_dance_hands.main()
        kit_text = kit_path.read_text(encoding="utf-8")
    hand_dict = json.loads(kit_text.split("HAND_DICT = ")[1].replace(",\n};", "\n}"))
    harness.check("both dances with one point each", {name: len(track) for name, track in hand_dict.items()} == {"rise": 1, "solo": 1}, kit_text)


def test_a_dance_found_later_joins_the_dances_in_the_scene_file_defect():
    # Defect: each run wrote the scene's file new, so the clips and masks of all dances of a film had to stay on the disk until its last one, and it ran full.
    # Fix: a run adds its dances to the ones in the file, and a dance found again replaces its first way. A file with no dance yet, `{}`, is filled.
    with tempfile.TemporaryDirectory() as folder_name:
        folder, kit_path = Path(folder_name), Path(folder_name) / "garden-hands.js"
        kit_path.write_text("// Empty until the first dance is packed\nexport const HAND_DICT = {};\n", encoding="utf-8")
        for clip_id, left_hand, kept in (("rise", (50, 170), ["rise"]), ("solo", (60, 190), ["rise", "solo"]), ("rise", (80, 190), ["rise", "solo"])):
            mask_folder = folder / f"{clip_id}-masks"
            mask_folder.mkdir(exist_ok=True)
            cv2.imwrite(str(mask_folder / "0000.png"), _draw_dancer(left_hand=left_hand, right_hand=(250, 170)))
            with mock.patch.object(find_dance_hands, "read_fps", return_value=24.0), \
                    mock.patch.object(sys, "argv", ["find_dance_hands.py", folder_name, clip_id, "--into", str(kit_path)]):
                find_dance_hands.main()
            hand_dict = json.loads(kit_path.read_text(encoding="utf-8").split("HAND_DICT = ")[1].replace(",\n};", "\n}"))
            harness.check(f"the dances after {clip_id}", list(hand_dict) == kept, str(list(hand_dict)))
            _check_place(label=f"the left hand of {clip_id}", found=hand_dict[clip_id][0][:2], pixel=left_hand)
