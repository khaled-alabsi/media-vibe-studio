"""A sign that the picture model painted wrong behind a subtitle gets its own letters back from a moment when no word covered it."""

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "video-text" / "carry_sign_back.py"
WIDTH, HEIGHT = 320, 200
SIGN = (slice(60, 90), slice(120, 220))                   # where the sign stands in the scene
STEP = 2                                                  # pixels the camera goes down from frame to frame


def _load_script():
    """Give me the script as a module."""

    sys.path.insert(0, str(SCRIPT_PATH.parent))
    try:
        spec = importlib.util.spec_from_file_location("carry_sign_back_under_test", SCRIPT_PATH)
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
    finally:
        sys.path.remove(str(SCRIPT_PATH.parent))

    return script


def _make_scene() -> np.ndarray:
    """Give me a scene with a sign, higher than a frame, so that the camera can move over it."""

    noise = np.random.default_rng(seed=5).integers(low=0, high=256, size=(HEIGHT + 40, WIDTH, 3), dtype=np.uint8)
    scene = cv2.normalize(cv2.GaussianBlur(noise, (0, 0), 2), None, 20, 230, cv2.NORM_MINMAX)
    scene[SIGN] = 150
    cv2.putText(scene, "CHAMBER", (124, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (30, 30, 30), 2)

    return scene


def test_the_letters_of_a_sign_were_broken_behind_a_subtitle_while_the_camera_moved_defect():
    # Defect: a subtitle stood over a sign while the camera moved, and the picture model painted shapes that are no letters in its place.
    # Fix: the sign is taken from the moment when it is free, moved as the camera moved, and laid only where the subtitle had covered it.
    script = _load_script()
    scene = _make_scene()
    true_list = [scene[STEP * number:STEP * number + HEIGHT].copy() for number in range(10)]
    clean_list, word_area_list = [], []
    for number, picture in enumerate(true_list):
        word_area = np.zeros((HEIGHT, WIDTH), bool)
        if number < 9:
            word_area[58:80, 130:210] = True
        broken = (picture * (0.9 if number < 5 else 1.0)).astype(np.uint8)        # the light of the scene changes too
        broken[word_area] = 0
        clean_list.append(broken)
        word_area_list.append(word_area)

    is_sign = np.zeros((HEIGHT, WIDTH), bool)
    is_sign[SIGN[0].start - 18:SIGN[0].stop - 18, SIGN[1]] = True
    carried_list = script.carry_sign(clean_list=clean_list, word_area_list=word_area_list, is_sign=is_sign)

    for number in (0, 4, 8):
        sign_here = (slice(SIGN[0].start - STEP * number, SIGN[0].stop - STEP * number), SIGN[1])
        light = 0.9 if number < 5 else 1.0
        difference = float(np.abs(carried_list[number][sign_here].astype(float) - true_list[number][sign_here] * light).mean())
        is_beside = np.ones((HEIGHT, WIDTH), bool)
        is_beside[sign_here] = False
        is_beside &= ~cv2.dilate(word_area_list[number].astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
        harness.check(f"frame {number} shows the sign's own letters", difference < 4, f"{difference:.1f} colour steps away")
        harness.check(f"frame {number} is untouched beside the sign",
                      np.array_equal(carried_list[number][is_beside], clean_list[number][is_beside]), "it was changed")


def test_a_sign_that_is_free_only_before_the_subtitle_is_carried_forward():
    script = _load_script()
    scene = _make_scene()
    true_list = [scene[STEP * number:STEP * number + HEIGHT].copy() for number in range(6)]
    word_area_list = [np.zeros((HEIGHT, WIDTH), bool) for _ in true_list]
    clean_list = [picture.copy() for picture in true_list]
    for clean, word_area in zip(clean_list[1:], word_area_list[1:]):
        word_area[58:80, 130:210] = True
        clean[word_area] = 0
    is_sign = np.zeros((HEIGHT, WIDTH), bool)
    is_sign[SIGN] = True

    carried_list = script.carry_sign(clean_list=clean_list, word_area_list=word_area_list, is_sign=is_sign, is_free_at_start=True)

    sign_at_end = (slice(SIGN[0].start - STEP * 5, SIGN[0].stop - STEP * 5), SIGN[1])
    difference = float(np.abs(carried_list[5][sign_at_end].astype(float) - true_list[5][sign_at_end]).mean())
    harness.check("the last frame shows the sign's own letters", difference < 4, f"{difference:.1f} colour steps away")
    harness.check("the pictures keep their order", np.array_equal(carried_list[0], clean_list[0]), "the first one is another one")


def test_a_rail_above_a_slanted_sign_was_torn_when_the_sign_was_carried_defect():
    # Defect: a slanted sign was taken with a rectangle, so a rail above it, at another depth, was moved with the sign and torn.
    # Fix: the sign is taken by its corners, and what lies outside them stays as it is.
    script = _load_script()
    corner_array = np.array([[100, 100], [200, 60], [200, 90], [100, 130]])

    is_sign = script.find_sign_area(corner_array=corner_array, height=HEIGHT, width=WIDTH)

    harness.check("the middle of the sign is taken", bool(is_sign[95, 150]), "it was left out")
    harness.check("the rail above the slanted sign is left out", not is_sign[65:75, 105:130].any(), "it was taken")
    harness.check("the ground below the slanted sign is left out", not is_sign[118:128, 170:195].any(), "it was taken")


def test_a_dark_piece_of_a_falling_disc_stood_on_a_plain_wall_behind_a_subtitle_defect():
    # Defect: a disc fell past just before a subtitle came, and a dark piece of it stood on the plain wall for two seconds.
    # Fix: the place is painted from the wall around it, and the wall beside it stays as it is.
    script = _load_script()
    wall = np.repeat(np.linspace(start=30, stop=90, num=WIDTH).astype(np.uint8)[None, :, None], HEIGHT, axis=0).repeat(3, axis=2)
    dirty = wall.copy()
    dirty[80:95, 150:190] = 5
    is_place = np.zeros((HEIGHT, WIDTH), bool)
    is_place[74:101, 144:196] = True

    [painted] = script.paint_plain_place(clean_list=[dirty], is_place=is_place)

    largest_difference = int(np.abs(painted.astype(int) - wall).max())
    harness.check("the wall is whole again", largest_difference < 8, f"{largest_difference} colour steps away")
    harness.check("the wall beside the place is untouched", np.array_equal(painted[~is_place], wall[~is_place]), "it was changed")


def test_a_bright_sign_without_a_word_on_it_was_refused_as_covered_defect():
    # Defect: small bright letters on a coloured plate ("PENDULUM WAVE") were refused as covered by a word, though none stood there. The tool read
    # the video with other colours than its clean copy was made with.
    # Fix: it reads the video with the same exact colours, so only a word makes the two differ.
    script = _load_script()
    drawing = script.replace_drawn_text
    folder = Path(tempfile.mkdtemp())
    video, clean_copy, out = folder / "video.mp4", folder / "clean.mkv", folder / "mended.mkv"
    plate = _make_scene()[:HEIGHT].copy()                 # the camera is followed by what stands around the plate
    plate[50:140, 110:235] = (110, 105, 40)
    cv2.putText(plate, "PENDULUM", (124, 82), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 230, 255), 1)
    cv2.putText(plate, "WAVE", (124, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    subprocess.run([drawing.FFMPEG, "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{WIDTH}x{HEIGHT}", "-r", "10", "-i", "-",
                    "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "12", str(video)], input=plate.tobytes() * 6, check=True)
    stream = drawing.open_frame_stream(video=video, picture_filter=f"scale={drawing.EXACT_COLOURS},format=bgr24", first_second=0.0, length=None)
    clean_list = [frame.copy() for [frame] in drawing.read_frame_lists(stream_list=[stream], width=WIDTH, height=HEIGHT)]
    stream.wait()
    clean_list[1][60:90, 120:220] = 0                     # where the picture model had painted something else behind a word
    list(drawing.keep_clean_copy(cleaned_frames=iter(clean_list), clean_copy=clean_copy, width=WIDTH, height=HEIGHT, frame_rate=10.0))

    refusal, frame_count = "", 0
    try:
        frame_count = script.mend_clean_copy(video=video,
                                             clean_copy=clean_copy,
                                             out=out,
                                             corner_array=np.array([[118, 60], [225, 60], [225, 135], [118, 135]]),
                                             frame_range=range(1, 5),
                                             is_free_at_start=False,
                                             is_plain=False)
    except SystemExit as error:
        refusal = str(error)

    harness.check("the free sign is not refused", refusal == "", refusal)
    harness.check("every frame is written", frame_count == 6, str(frame_count))


def test_a_sign_that_a_word_still_covers_at_the_chosen_moment_is_refused():
    script = _load_script()
    picture = _make_scene()[:HEIGHT]
    word_area = np.zeros((HEIGHT, WIDTH), bool)
    word_area[70:80, 130:150] = True
    is_sign = np.zeros((HEIGHT, WIDTH), bool)
    is_sign[SIGN] = True

    message = ""
    try:
        script.carry_sign(clean_list=[picture, picture], word_area_list=[word_area, word_area], is_sign=is_sign)
    except SystemExit as refusal:
        message = str(refusal)

    harness.check("the refusal says that a word covers the sign", "a word covers the sign" in message, message or "it was not refused")
