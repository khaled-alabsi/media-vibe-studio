"""The words drawn into a finished video come off its picture, and nothing of another shot or of the old words stays in their place."""

import collections
import importlib.util
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "video-text" / "replace_drawn_text.py"
WIDTH, HEIGHT = 160, 120
WORD = (slice(50, 62), slice(40, 120))                    # where the letters stand


def _load_script():
    """Give me the script as a module."""

    spec = importlib.util.spec_from_file_location("replace_drawn_text_under_test", SCRIPT_PATH)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    return script


class _FlatPainter:
    """Stands in for the picture model: paints every hole black and remembers how many pixels it was asked for."""

    def __init__(self) -> None:
        self.pixel_count_list = []

    def fill(self, picture: np.ndarray, is_missing: np.ndarray) -> None:
        picture[is_missing] = 0
        self.pixel_count_list.append(int(is_missing.sum()))


def _clean_frames(script, picture_list: list, has_word_list: list, filler: _FlatPainter | None = None) -> list:
    """Give me every frame without its words, cleaned in the order and with the queue the script itself uses."""

    words_on_black = np.zeros((HEIGHT, WIDTH, 3), np.uint8)
    words_on_white = np.full((HEIGHT, WIDTH, 3), 255, np.uint8)
    word_on_black, word_on_white = words_on_black.copy(), words_on_white.copy()
    word_on_black[WORD] = 240
    word_on_white[WORD] = 240

    uncovered_list = []
    for picture, has_word in zip(picture_list, has_word_list):
        frame = picture.copy()
        if has_word:
            frame[WORD] = 240
        uncovered_list.append(script.uncover_frame(frame=frame,
                                                   words_on_black=word_on_black if has_word else words_on_black,
                                                   words_on_white=word_on_white if has_word else words_on_white))

    return _clean_uncovered_frames(script=script, uncovered_list=uncovered_list, filler=filler)


def _clean_uncovered_frames(script, uncovered_list: list, filler: _FlatPainter | None = None) -> list:
    """Give me every uncovered frame cleaned, in the order and with the queue the script itself uses."""

    shot_counter = script.ShotCounter()
    place_counter = script.PlaceCounter()
    frame_queue = collections.deque()
    for uncovered, is_covered, cover in uncovered_list:
        shot_number = shot_counter.count_frame(picture=uncovered, is_covered=is_covered)
        place_number = place_counter.count_frame(picture=uncovered, cover=cover, shot_number=shot_number)
        frame_queue.append((uncovered, is_covered, cover, shot_number, place_number))

    known = script.KnownPicture(width=WIDTH, height=HEIGHT)
    cleaned_list = []
    while frame_queue:
        known.start_shot(shot_number=frame_queue[0][3])
        known.start_place(place_number=frame_queue[0][4])
        cleaned_list.append(script.clean_frame(frame_queue=frame_queue, known=known, filler=filler))
        picture, is_covered, cover, _, _ = frame_queue.popleft()
        known.remember_frame(picture=picture, is_covered=is_covered, cover=cover)

    return cleaned_list


def test_a_label_over_a_whole_dark_shot_left_strips_of_the_shots_beside_it_defect():
    # The defect: a label that stands from a shot's first frame to its last was filled with the pixels of the shot before, since two
    # dark shots differ too little around it: black strips in the shape of the old letters stood behind the new label.
    # The fix: a pixel is only ever taken from a frame of the same shot; a pixel no frame of the shot shows is painted from its neighbours.
    script = _load_script()
    shot_before = np.full((HEIGHT, WIDTH, 3), 40, np.uint8)
    shot_before[WORD] = 0
    shot_before[80:] = 90
    shot = np.full((HEIGHT, WIDTH, 3), 44, np.uint8)
    shot_after = shot_before.copy()

    cleaned_list = _clean_frames(script=script,
                                 picture_list=[shot_before] * 6 + [shot] * 8 + [shot_after] * 12,
                                 has_word_list=[False] * 6 + [True] * 8 + [False] * 12)

    for number in range(6, 14):
        difference = int(np.abs(cleaned_list[number][WORD].astype(int) - 44).max())
        harness.check(f"frame {number} holds its own shot's colour behind the word", difference <= 2, f"{difference} colour steps away")


def test_a_word_that_comes_and_goes_inside_a_shot_is_filled_with_what_stood_there():
    script = _load_script()
    shot = np.full((HEIGHT, WIDTH, 3), 60, np.uint8)
    shot[WORD[0], 70:90] = 200                            # a bright thing that stands only behind the word

    for name, has_word_list in (("seen before the word", [False] * 4 + [True] * 6), ("seen after the word", [True] * 6 + [False] * 6)):
        cleaned_list = _clean_frames(script=script,
                                     picture_list=[shot] * len(has_word_list),
                                     has_word_list=has_word_list)
        for number, cleaned in enumerate(cleaned_list):
            harness.check(f"{name}: frame {number} is the picture itself", np.array_equal(cleaned, shot), "it differs")


def test_a_wall_whose_light_changes_kept_pale_blocks_behind_a_subtitle_defect():
    # The defect: the pixels behind a subtitle came from the last frame that showed them, and while the wall behind slowly got darker they
    # kept their old light: pale blocks in the shape of the old words.
    # The fix: a pixel taken from another frame moves by the mean change of the picture around it.
    script = _load_script()
    picture_list = [np.full((HEIGHT, WIDTH, 3), 90 - step // 3, np.uint8) for step in range(24)]
    for picture in picture_list:
        picture[WORD[0], 70:90] += 40                     # something that stands only behind the word, and changes with the wall

    cleaned_list = _clean_frames(script=script,
                                 picture_list=picture_list,
                                 has_word_list=[False] * 4 + [True] * 20)

    for number, cleaned in enumerate(cleaned_list):
        difference = int(np.abs(cleaned.astype(int) - picture_list[number]).max())
        harness.check(f"frame {number} has the light of its own moment", difference <= 1, f"{difference} colour steps away")


def test_a_moving_camera_left_a_smeared_band_under_the_words_defect():
    # The defect: while the camera moves, no other frame shows the same thing at the same place, so all that stood under a subtitle was
    # painted from its neighbours: a smeared band across marbles, a railing or a machine.
    # The fix: the camera's move to a near frame is measured beside the words, and that frame, shifted by it, gives what the words hide.
    script = _load_script()
    noise = np.random.default_rng(seed=5).integers(low=0, high=256, size=(HEIGHT + 200, WIDTH, 3), dtype=np.uint8)
    scene = cv2.normalize(cv2.GaussianBlur(noise, (0, 0), 3), None, 80, 170, cv2.NORM_MINMAX)
    picture_list = [scene[3 * step:3 * step + HEIGHT].copy() for step in range(16)]

    cleaned_list = _clean_frames(script=script, picture_list=picture_list, has_word_list=[True] * 16)

    for number in (0, 8, 15):
        difference = float(np.abs(cleaned_list[number][WORD].astype(int) - picture_list[number][WORD]).mean())
        harness.check(f"frame {number} shows the scene under the word", difference < 3, f"{difference:.1f} colour steps away")


def test_patches_stood_where_a_subtitle_always_covers_a_moving_picture_defect():
    # Defect: where the camera moves and one subtitle follows the other, no frame shows what is behind them, and the video showed torn patches
    # put together from other frames.
    # Fix: with a picture model at hand, all that the words cover there is painted by it; a picture that stands still never needs it.
    script = _load_script()
    noise = np.random.default_rng(seed=5).integers(low=0, high=256, size=(HEIGHT + 200, WIDTH, 3), dtype=np.uint8)
    scene = cv2.normalize(cv2.GaussianBlur(noise, (0, 0), 3), None, 80, 170, cv2.NORM_MINMAX)
    moving_list = [scene[3 * step:3 * step + HEIGHT].copy() for step in range(10)]
    still_list = [scene[:HEIGHT].copy() for _ in range(10)]
    word_size = scene[WORD][..., 0].size

    moving_painter, still_painter = _FlatPainter(), _FlatPainter()
    moving_cleaned_list = _clean_frames(script=script, picture_list=moving_list, has_word_list=[True] * 10, filler=moving_painter)
    still_cleaned_list = _clean_frames(script=script, picture_list=still_list, has_word_list=[False] * 3 + [True] * 7, filler=still_painter)

    fewest = min(moving_painter.pixel_count_list, default=0)
    difference = int(np.abs(still_cleaned_list[5].astype(int) - still_list[5]).max())
    harness.check("each frame of the moving picture is painted once", len(moving_painter.pixel_count_list) == 10, str(moving_painter.pixel_count_list))
    harness.check("the whole word is painted", fewest >= word_size, f"{fewest} of {word_size} pixels")
    harness.check("what the painter made is in the video", moving_cleaned_list[5][WORD].max() == 0, str(moving_cleaned_list[5][WORD].max()))
    harness.check("the picture beside the word stays", np.array_equal(moving_cleaned_list[5][:40], moving_list[5][:40]), "it was changed")
    harness.check("a still picture is not painted", still_painter.pixel_count_list == [], str(still_painter.pixel_count_list))
    harness.check("a still picture comes from its own frames", difference <= 1, f"{difference} colour steps away")


def test_torn_strips_of_another_moment_stood_in_a_dark_scene_with_a_moving_camera_defect():
    # Defect: in a dark scene all colours are close to each other, so the picture of another moment passed as the same one while the camera moved:
    # torn strips of a table's edge stood where the old subtitle had been.
    # Fix: a pixel of another frame is taken only where the change around it is even, as a still picture's is; the picture model paints the rest.
    script = _load_script()
    noise = np.random.default_rng(seed=5).integers(low=0, high=256, size=(HEIGHT + 200, WIDTH, 3), dtype=np.uint8)
    scene = cv2.normalize(cv2.GaussianBlur(noise, (0, 0), 3), None, 4, 30, cv2.NORM_MINMAX)
    moving_list = [scene[3 * step:3 * step + HEIGHT].copy() for step in range(12)]
    grain = np.random.default_rng(seed=6)
    still_list = [(scene[:HEIGHT] + grain.integers(low=0, high=3, size=(HEIGHT, WIDTH, 3))).astype(np.uint8) for _ in range(12)]
    has_word_list = [False] * 3 + [True] * 6 + [False] * 3
    word_size = scene[WORD][..., 0].size

    moving_painter, still_painter = _FlatPainter(), _FlatPainter()
    _clean_frames(script=script, picture_list=moving_list, has_word_list=has_word_list, filler=moving_painter)
    _clean_frames(script=script, picture_list=still_list, has_word_list=has_word_list, filler=still_painter)

    fewest = min(moving_painter.pixel_count_list, default=0)
    harness.check("each frame with a word is painted", len(moving_painter.pixel_count_list) == 6, str(moving_painter.pixel_count_list))
    harness.check("the whole word is painted", fewest >= word_size, f"{fewest} of {word_size} pixels")
    harness.check("a still dark picture with film grain is not painted", still_painter.pixel_count_list == [], str(still_painter.pixel_count_list))


def test_patches_of_an_earlier_moment_stood_behind_a_title_while_the_camera_crept_defect():
    # Defect: the camera crept by about a pixel a second, too little for the colours around a letter to differ much, so pixels from seconds before
    # passed as the same picture: pieces of a wall's dark joint stood beside the joint, in the shape of the old letters.
    # Fix: the camera's move since the pixels were seen is measured, and after one pixel of it nothing is taken from that moment any more.
    script = _load_script()
    noise = np.random.default_rng(seed=5).integers(low=0, high=256, size=(HEIGHT, WIDTH + 60, 3), dtype=np.uint8)
    scene = cv2.normalize(cv2.GaussianBlur(noise, (0, 0), 5), None, 60, 200, cv2.NORM_MINMAX)
    creeping_list = [scene[:, step:step + WIDTH].copy() for step in range(14)]
    has_word_list = [False] * 3 + [True] * 11
    word_size = scene[WORD][..., 0].size

    painter = _FlatPainter()
    cleaned_list = _clean_frames(script=script, picture_list=creeping_list, has_word_list=has_word_list, filler=painter)

    for number in range(5, 14):
        painted_count = int((cleaned_list[number][WORD].max(axis=2) == 0).sum())
        harness.check(f"frame {number} takes nothing from another place", painted_count == word_size, f"{painted_count} of {word_size} pixels painted")


def test_thin_lines_of_the_old_letters_stayed_around_the_painted_place_defect():
    # Defect: the see-through outline and shadow of the letters were calculated back, not painted, and the video's compression left thin dark
    # lines in the shape of the old words.
    # Fix: the painted place takes the outline and the shadow in, and leaves a wide see-through plate behind the words as it is.
    script = _load_script()
    is_covered = np.zeros((HEIGHT, WIDTH), bool)
    is_covered[WORD] = True
    outline = (slice(44, 68), slice(34, 126))
    cover = np.zeros((HEIGHT, WIDTH), np.uint8)
    cover[outline] = 120
    plate = np.full((HEIGHT, WIDTH), 120, np.uint8)

    is_painted = script.find_letters_with_outline(is_covered=is_covered, cover=cover)
    is_painted_on_plate = script.find_letters_with_outline(is_covered=is_covered, cover=plate)

    harness.check("the whole outline is painted", bool(is_painted[outline].all()), f"{int(is_painted[outline].sum())} pixels")
    harness.check("nothing beside the outline is painted", int(is_painted.sum()) == is_painted[outline].size, f"{int(is_painted.sum())} pixels")
    harness.check("a plate far from the words stays", not is_painted_on_plate[:30].any(), f"{int(is_painted_on_plate[:30].sum())} pixels")


def test_three_drawings_side_by_side_ran_out_of_memory_defect():
    # Defect: three videos drawn side by side needed more than 6 GB, and the system stopped them half drawn.
    # Fix: each of the 60 frames held in memory keeps its cover in one byte a pixel, where it took four.
    script = _load_script()
    picture = np.full((HEIGHT, WIDTH, 3), 100, np.uint8)
    word_on_black = np.zeros((HEIGHT, WIDTH, 3), np.uint8)
    word_on_white = np.full((HEIGHT, WIDTH, 3), 255, np.uint8)
    word_on_white[WORD] = 128                                       # a shadow that covers about half
    shadowed = picture.copy()
    shadowed[WORD] = 50

    frame_list = [[shadowed, word_on_black, word_on_white], [picture, word_on_black, np.full_like(picture, 255)]]
    own_list = list(script.uncover_all_frames(frame_list_stream=iter(frame_list), cover_room=0))
    hand_list = list(script.uncover_all_frames(frame_list_stream=iter(frame_list), cover_room=5))
    byte_list = [cover.nbytes for _, _, cover in own_list + hand_list]
    difference = int(np.abs(own_list[0][0].astype(int) - picture).max())

    harness.check("a frame's cover takes one byte a pixel", byte_list == [HEIGHT * WIDTH] * 4, str(byte_list))
    harness.check("half a cover is kept as half of the steps", own_list[0][2][WORD].max() == 127, str(own_list[0][2][WORD].max()))
    harness.check("the picture under the shadow is calculated back", difference <= 1, f"{difference} colour steps away")


def test_a_second_language_gets_the_very_same_clean_picture_from_its_copy():
    script = _load_script()
    noise = np.random.default_rng(seed=7).integers(low=0, high=256, size=(6, HEIGHT, WIDTH, 3), dtype=np.uint8)
    clean_copy = Path(tempfile.mkdtemp()) / "clean.mkv"

    keeping = script.keep_clean_copy(cleaned_frames=iter(noise), clean_copy=clean_copy, width=WIDTH, height=HEIGHT, frame_rate=30.0)
    first_list = [next(keeping) for _ in range(5)]
    is_there_too_early = clean_copy.is_file()
    first_list.extend(keeping)
    read_list = list(script.read_clean_copy(clean_copy=clean_copy, width=WIDTH, height=HEIGHT))

    harness.check("every frame is passed on", np.array_equal(np.stack(first_list), noise), f"{len(first_list)} frames")
    harness.check("a half kept copy never counts as the copy", not is_there_too_early, "the file was there before the last frame")
    harness.check("the copy gives the same frames to the last bit", len(read_list) == 6 and np.array_equal(np.stack(read_list), noise), f"{len(read_list)} frames")


def test_words_written_by_hand_cover_the_room_and_the_frame_around_them():
    script = _load_script()
    shot = np.full((HEIGHT, WIDTH, 3), 60, np.uint8)
    black, white = np.zeros_like(shot), np.full_like(shot, 255)
    word_on_black, word_on_white = black.copy(), white.copy()
    word_on_black[WORD] = 240
    word_on_white[WORD] = 240
    frame_list = [[shot, black, white]] * 3 + [[shot, word_on_black, word_on_white]] * 2 + [[shot, black, white]] * 3

    uncovered_list = list(script.uncover_all_frames(frame_list_stream=iter(frame_list), cover_room=5))
    has_cover_list = [bool(is_covered.any()) for _, is_covered, _ in uncovered_list]
    row_list, column_list = np.where(uncovered_list[3][1])
    box = (row_list.min(), row_list.max(), column_list.min(), column_list.max())

    harness.check("no frame is lost", len(uncovered_list) == 8, str(len(uncovered_list)))
    harness.check("one frame before and after counts too", has_cover_list == [False, False, True, True, True, True, False, False], str(has_cover_list))
    harness.check("5 pixels around the word are covered", box == (45, 66, 35, 124), str(box))
    harness.check("the picture itself stays as it is", np.array_equal(uncovered_list[3][0], shot), "it was changed")


def test_a_subtitle_shown_a_frame_too_early_or_late_stayed_under_the_new_words_defect():
    # Defect: a video showed a subtitle two frames before its file says so, or one frame after its end. That frame passed for a clean one, and its
    # letters were copied over the whole subtitle, so "That's one of our loops." stood under the Arabic words for a second.
    # Fix: two frames around the moment a word comes or goes, its place counts as covered whole, so such a frame is cleaned and never copied from.
    script = _load_script()
    wall = np.full((HEIGHT, WIDTH, 3), 60, np.uint8)
    black, white = np.zeros_like(wall), np.full_like(wall, 255)
    word_on_black, word_on_white = black.copy(), white.copy()
    word_on_black[WORD] = 240
    word_on_white[WORD] = 240
    with_word = wall.copy()
    with_word[WORD] = 240
    shown_list = [4, *range(6, 11), 12, 13]               # the file says 6 to 12; the picture shows the word at 4 and 13 too, and not at 11
    frame_list = []
    for number in range(20):
        frame = with_word if number in shown_list else wall
        words = [word_on_black, word_on_white] if 6 <= number <= 12 else [black, white]
        frame_list.append([frame.copy(), *words])

    uncovered_list = list(script.uncover_all_frames(frame_list_stream=iter(frame_list), cover_room=0))
    has_cover_list = [number for number, (_, is_covered, _) in enumerate(uncovered_list) if is_covered.any()]
    cleaned_list = _clean_uncovered_frames(script=script, uncovered_list=uncovered_list)
    farthest_list = [int(np.abs(cleaned.astype(int) - wall).max()) for cleaned in cleaned_list]

    harness.check("no frame is lost", len(cleaned_list) == 20, str(len(cleaned_list)))
    harness.check("two frames before and after count as covered", has_cover_list == list(range(4, 15)), str(has_cover_list))
    harness.check("no frame shows a letter", max(farthest_list) <= 1, str(farthest_list))


def test_a_video_s_own_subtitle_file_asks_for_no_room():
    script = _load_script()
    folder = Path(tempfile.mkdtemp())
    own_file, hand_file = folder / "own.ass", folder / "hand.ass"
    own_file.write_text("[Script Info]\nPlayResX: 1080\n\n[Events]\nDialogue: 0,0:00:00.00,0:00:01.00,Speech,,0,0,0,,CoverRoom: 9\n", encoding="utf-8")
    hand_file.write_text("[Script Info]\nPlayResX: 1080\nCoverRoom: 6\n", encoding="utf-8")

    harness.check("the video's own file covers its words alone", script.read_cover_room(own_file) == 0, str(script.read_cover_room(own_file)))
    harness.check("the hand-written file asks for 6 pixels", script.read_cover_room(hand_file) == 6, str(script.read_cover_room(hand_file)))


def test_words_in_a_font_nobody_has_stayed_on_the_video_defect():
    # The defect: a subtitle file named a font that the font folder did not hold, ffmpeg drew nothing for it, and the video was written
    # with its English words still on it and no new ones.
    # The fix: every font an event uses is looked for first, its bold too, and a missing one stops the run with its name.
    script = _load_script()
    subtitle_file = Path(tempfile.mkdtemp()) / "words.ass"
    subtitle_file.write_text("[V4+ Styles]\n"
                             "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold\n"
                             "Style: Speech,DejaVu Sans,56,&H0,&H0,&H0,&H0,-1\n"
                             "Style: Label,Nowhere Sans,56,&H0,&H0,&H0,&H0,0\n"
                             "Style: Unused,Other Sans,56,&H0,&H0,&H0,&H0,0\n"
                             "Style: Thin,STIXNonUnicode,56,&H0,&H0,&H0,&H0,-1\n"
                             "[Events]\n"
                             "Dialogue: 0,0:00:00.00,0:00:01.00,Speech,,0,0,0,,One\n"
                             "Dialogue: 0,0:00:00.00,0:00:01.00,Label,,0,0,0,,Two, three\n"
                             "Dialogue: 0,0:00:00.00,0:00:01.00,Speech,,0,0,0,,{\\fnThird Sans\\fs20}Four\n", encoding="utf-8")

    missing_list = script.find_missing_fonts(subtitle_file=subtitle_file, font_dir=script.FONT_DIR)

    harness.check("the two missing fonts in use are named", missing_list == ["Nowhere Sans", "Third Sans"], str(missing_list))


def test_a_bold_word_needs_a_bold_font_file():
    script = _load_script()
    folder = Path(tempfile.mkdtemp())
    (folder / "DejaVuSans.ttf").write_bytes((script.FONT_DIR / "DejaVuSans.ttf").read_bytes())
    subtitle_file = folder / "words.ass"
    subtitle_file.write_text("Style: Speech,DejaVu Sans,56,&H0,&H0,&H0,&H0,-1\n"
                             "Dialogue: 0,0:00:00.00,0:00:01.00,Speech,,0,0,0,,One\n", encoding="utf-8")

    missing_list = script.find_missing_fonts(subtitle_file=subtitle_file, font_dir=folder)

    harness.check("the bold file is asked for", missing_list == ["DejaVu Sans, bold"], str(missing_list))


def test_an_english_title_in_italics_shone_through_the_new_one_defect():
    # Defect: a title was drawn in Noto Serif Italic, the font folder held the upright file only, and ffmpeg slanted that one with other letter
    # widths, so the letters it covered were not the ones on the video and half of the English title stayed.
    # Fix: a word in italics asks for the italic file of its font, and the run stops with its name when it is missing.
    script = _load_script()
    folder = Path(tempfile.mkdtemp())
    subtitle_file = folder / "words.ass"
    subtitle_file.write_text("Style: Title,DejaVu Sans,56,&H0,&H0,&H0,&H0,0,-1\n"
                             "Style: Loud,DejaVu Sans,56,&H0,&H0,&H0,&H0,-1,-1\n"
                             "Dialogue: 0,0:00:00.00,0:00:01.00,Title,,0,0,0,,One\n"
                             "Dialogue: 0,0:00:00.00,0:00:01.00,Loud,,0,0,0,,Two\n", encoding="utf-8")

    missing_list_dict = {}
    for font_file in ["DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf"]:
        (folder / font_file).write_bytes((script.FONT_DIR / font_file).read_bytes())
        missing_list_dict[font_file] = script.find_missing_fonts(subtitle_file=subtitle_file, font_dir=folder)

    both_missing = ["DejaVu Sans, italic", "DejaVu Sans, bold italic"]
    harness.check("upright files alone are not enough", missing_list_dict["DejaVuSans-Bold.ttf"] == both_missing, str(missing_list_dict))
    harness.check("the italic file is enough for the title", missing_list_dict["DejaVuSans-Oblique.ttf"] == both_missing[1:], str(missing_list_dict))
    harness.check("with all four files nothing is missing", missing_list_dict["DejaVuSans-BoldOblique.ttf"] == [], str(missing_list_dict))


def _write_plates(subtitle_file: Path, colour_list: list[tuple[int, int, int]]) -> None:
    """Write a subtitle file that draws one plate of 40 x 120 pixels for each colour (red, green, blue), side by side."""

    line_list = [f"[Script Info]\nPlayResX: {WIDTH}\nPlayResY: {HEIGHT}\n\n[V4+ Styles]",
                 "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Italic, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, "
                 "MarginV",
                 "Style: Plate,DejaVu Sans,20,&H0,&H0,&H0,0,0,1,0,0,7,0,0,0\n\n[Events]",
                 "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for number, (red, green, blue) in enumerate(colour_list):
        tags = f"\\pos({40 * number},0)\\1c&H{blue:02X}{green:02X}{red:02X}&\\p1"
        line_list.append(f"Dialogue: 0,0:00:00.00,0:00:09.00,Plate,,0,0,0,,{{{tags}}}m 0 0 l 40 0 40 120 0 120")
    subtitle_file.write_text("\n".join(line_list) + "\n", encoding="utf-8")


def test_white_words_came_out_grey_and_their_shadows_left_dark_shapes_defect():
    # Defect: ffmpeg draws words on a red-green-blue picture 16 steps too light in the dark and 20 too dark in the light. The new white words were
    # grey, black ones too. The old words were drawn the same way to calculate the picture behind them, so behind a see-through shadow it came
    # out 18 steps too dark, in the shape of the old letters.
    # Fix: words are drawn on a picture in the form a video has, where ffmpeg gives them their own colour.
    script = _load_script()
    folder = Path(tempfile.mkdtemp())
    colour_list = [(255, 255, 255), (0, 0, 0), (244, 218, 188), (110, 120, 128)]      # no strong red: see TO_VIDEO_COLOURS
    subtitle_file = folder / "plates.ass"
    video = folder / "grey.mp4"
    subprocess.run([script.FFMPEG, "-v", "error", "-f", "lavfi", "-i", f"color=c=0x282828:s={WIDTH}x{HEIGHT}:r=10:d=0.5", "-f", "lavfi", "-i",
                    "anullsrc=d=0.5", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video)], check=True)

    # 1. The colours of the words that are written.
    _write_plates(subtitle_file=subtitle_file, colour_list=colour_list)
    writer = script.open_writer(out=folder / "out.mp4", width=WIDTH, height=HEIGHT, frame_rate=10.0, new_text=subtitle_file,
                                font_dir=script.FONT_DIR, sound=video, first_second=0.0)
    for _ in range(5):
        writer.stdin.write(np.full((HEIGHT, WIDTH, 3), 40, np.uint8).tobytes())
    writer.stdin.close()
    writer.wait()
    written = next(script.read_clean_copy(clean_copy=folder / "out.mp4", width=WIDTH, height=HEIGHT))

    # 2. The colours of the words that are taken off.
    streams = [script.open_frame_stream(video=video, picture_filter=picture_filter, first_second=0.0, length=None)
               for picture_filter in script.build_words_alone_filters(subtitle_file=subtitle_file, font_dir=script.FONT_DIR)]
    on_black, on_white = next(script.read_frame_lists(stream_list=streams, width=WIDTH, height=HEIGHT))

    for number, colour in enumerate(colour_list):
        place = (60, 40 * number + 20)
        for name, picture in [("written", written), ("taken off on black", on_black), ("taken off on white", on_white)]:
            difference = int(np.abs(picture[place].astype(int) - colour[::-1]).max())
            harness.check(f"the plate {colour} {name} has its own colour", difference <= 4, f"{difference} colour steps away")


def test_a_cut_between_two_dark_shots_begins_a_shot_and_a_moving_camera_does_not():
    script = _load_script()
    dark, less_dark = np.full((HEIGHT, WIDTH, 3), 20, np.uint8), np.full((HEIGHT, WIDTH, 3), 28, np.uint8)
    no_word = np.zeros((HEIGHT, WIDTH), bool)
    cut_counter = script.ShotCounter()
    cut_number_list = [cut_counter.count_frame(picture=picture, is_covered=no_word) for picture in [dark, dark, less_dark, less_dark]]

    moving_counter = script.ShotCounter()
    moving_picture_list = [np.full((HEIGHT, WIDTH, 3), 20 + 3 * step, np.uint8) for step in range(12)]
    moving_number_list = [moving_counter.count_frame(picture=picture, is_covered=no_word) for picture in moving_picture_list]

    noise = np.random.default_rng(seed=7).integers(low=0, high=256, size=(HEIGHT * 8, WIDTH * 4, 3), dtype=np.uint8)
    scene = cv2.normalize(cv2.GaussianBlur(noise, (0, 0), 9), None, 0, 255, cv2.NORM_MINMAX)
    fast_counter = script.ShotCounter()
    is_shown = np.zeros((HEIGHT * 4, WIDTH * 4), bool)
    fast_picture_list = [scene[12 * step:12 * step + HEIGHT * 4].copy() for step in range(6)] + [scene[::-1][:HEIGHT * 4].copy()]
    fast_number_list = [fast_counter.count_frame(picture=picture, is_covered=is_shown) for picture in fast_picture_list]

    harness.check("a fast camera over a rough scene stays in one shot, and the cut after it is seen", fast_number_list == [0] * 6 + [1], str(fast_number_list))
    harness.check("the cut begins shot 1", cut_number_list == [0, 0, 1, 1], str(cut_number_list))
    harness.check("the moving camera stays in one shot", moving_number_list == [0] * 12, str(moving_number_list))
