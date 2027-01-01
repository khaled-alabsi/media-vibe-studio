"""Take the words that are drawn into a finished video off its picture, and draw other words in their place.

It needs the subtitle file (.ass) the words were drawn from. That file is drawn once on black and once on white, which gives
for every pixel how much of the picture the words cover:
  - a pixel the words cover in part (a shadow, a soft edge) is calculated back,
  - a pixel they cover whole comes from the nearest frame that shows it, where the picture around it did not change,
  - where the camera moves, it comes from a near frame that is shifted by the camera's move,
  - any other pixel is painted from its neighbours.

When the video's own subtitle file is lost, write one by hand from its frames and put the line "CoverRoom: 5" under its [Script Info]: every pixel
within 5 pixels and one frame of its words then counts as covered whole, so the words need not fit to the pixel.

Run from the program folder:
  .venv/bin/python scripts/video-text/replace_drawn_text.py <video.mp4> <drawn.ass> <out.mp4> [--new-text <new.ass>] [--sound <sound.wav>]
      [--fonts <folder with every font the .ass files name>] [--fill-model <big-lama.pt>] [--from <second>] [--seconds <length>]
      [--clean-copy <clean.mkv>]
With --clean-copy the picture without words is kept, and a second language only has its words drawn on it. Delete that file when the video, its .ass
file or this tool changes.
With --fill-model a picture model paints what no frame shows. Use it where the camera moves behind the words: there the rest leaves patches.
"""
from __future__ import annotations

import argparse
import collections
import importlib                                                  # the filler needs torch, which only its option asks for
import itertools
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import cv2
import imageio_ffmpeg
import matplotlib
import numpy as np
from fontTools import ttLib

if TYPE_CHECKING:
    from picture_filler import PictureFiller

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()                          # this build draws .ass files, Homebrew's does not
FONT_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"     # holds DejaVu Sans
FONT_NAME_ID_LIST = (1, 4, 6, 16)                                 # family, full name, PostScript name, typographic family: an .ass file may name any
LIGHTEST_BOLD = 600
EXACT_COLOURS = "flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic"   # without these flags ffmpeg makes the picture darker and greener
# Words are drawn between these two: on a red-green-blue picture ffmpeg's ass filter draws white as 235 and black as 16. A strong red or blue still
# differs a little from the .ass file's, since ffmpeg draws a file without a "YCbCr Matrix" line by the older standard bt601. The words on the video
# were drawn in the same way, so leave it.
TO_VIDEO_COLOURS = f"scale=out_color_matrix=bt709:out_range=tv:{EXACT_COLOURS}"
FROM_VIDEO_COLOURS = f"scale=in_color_matrix=bt709:in_range=tv:out_range=pc:{EXACT_COLOURS}"
FULL_COVER = 255                                             # how much the words cover of a pixel is kept in steps from 0 to this
COVER_FOR_ALL_OF_IT = 153                                       # above this, too little of the picture is left to calculate it back
COVER_THAT_LEAVES_A_TRACE = 8                                     # from here on a pixel calculated back is no true colour for another frame
COVER_OF_A_WHOLE_WORD = 230                                       # a word whose darkest part covers less than this is fading in or out
LONGEST_FADE = 14                                                 # frames
FRAMES_A_TIME_MISSES = 2                                          # a word can be seen so many frames before or after its time
NEW_SHOT_CHANGE = 12.0                                           # mean colour change from one frame to the next that says another shot begins
SMALL_NEW_SHOT_CHANGE = 4.0                                       # in a dark video this much says it too, when it is a jump against the frame before
JUMP_AGAINST_LAST_CHANGE = 4.0                                    # so many times the change before it is a jump
FRAMES_AHEAD = 60                                                # how far a covered pixel is looked for in later frames
LARGEST_CHANGE_AROUND = 7.0                                       # mean colour difference around a pixel up to which another frame may fill it
MOST_UNEVEN_CHANGE = 2.0                                          # colour steps by which the change around a pixel of a still picture varies at most
MOST_UNEVEN_SHARE = 0.3                                           # or this share of the picture's own contrast there, when that is more
AROUND_SIZE = 41                                                  # the pixels around it that are compared, in width and height
MOVE_ROOM = 120                                                   # pixels around the words in which the camera's move is read
MOVE_STEP = 3                                                     # every third frame before and after is tried as a moved one
MOVE_FRAMES = 15                                                  # so many of them on each side
FEWEST_POINTS = 12                                                # that must be followed from one frame to the other
AGREED_SHARE_TO_FILL = 0.3                                        # of these points that must move alike; things may move beside the camera
AGREED_SHARE_FOR_NO_CUT = 0.5                                     # of these points, to say that two frames show one scene
LARGEST_MOVE_AT_ONE_PLACE = 1.0                                   # pixels; a camera that went further shows the picture at another place
SHARE_THAT_SAYS_THE_CAMERA_MOVES = 0.1                            # of the covered pixels, when so many are at no place of another frame
OUTLINE_ROOM = 10                                                 # pixels around a letter in which its outline and shadow lie
FEWEST_PIXELS_WORTH_A_MOVE = 30
LONGEST_WAIT_FOR_SOUND = "1"                                      # seconds of raw pictures the encoder may hold; its own 10 fill a gigabyte
SCENE_SHRINK = 2                                                 # two frames are compared for a cut at a half of their size


def read_video_shape(video: Path) -> tuple[int, int, float]:
    """Give me the width, the height and the frames a second of a video."""

    capture = cv2.VideoCapture(str(video))
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_rate = capture.get(cv2.CAP_PROP_FPS)
    capture.release()
    if not width or not height or not frame_rate:
        raise SystemExit(f"cannot read the video {video}")

    return width, height, frame_rate


def build_ass_filter(subtitle_file: Path, font_dir: Path) -> str:
    """Give me the ffmpeg filter that draws a subtitle file."""

    for letter in "':,;[]\\":
        if letter in str(subtitle_file) or letter in str(font_dir):
            raise SystemExit(f"ffmpeg cannot take a path with {letter} in it: {subtitle_file}")

    return f"ass={subtitle_file}:fontsdir={font_dir}"


def build_words_alone_filters(subtitle_file: Path, font_dir: Path) -> list[str]:
    """Give me the two filters that draw a subtitle file once on black and once on white, in the video's size and at its times."""

    words = build_ass_filter(subtitle_file=subtitle_file, font_dir=font_dir)
    filter_list = []
    for ground in (0, 255):
        filter_list.append(f"format=gbrp,lutrgb=r={ground}:g={ground}:b={ground},{TO_VIDEO_COLOURS},format=yuv444p,{words},{FROM_VIDEO_COLOURS},format=bgr24")

    return filter_list


def load_font_files(font_dir: Path) -> dict[str, set[tuple[bool, bool]]]:
    """Give me every name of the fonts in a folder, in small letters, with whether each file that has it is bold and whether it is italic."""

    file_dict = collections.defaultdict(set)
    for font_file in sorted([*font_dir.glob("*.ttf"), *font_dir.glob("*.otf")]):
        font = ttLib.TTFont(file=font_file, lazy=True)
        is_bold = font["OS/2"].usWeightClass >= LIGHTEST_BOLD
        is_italic = font["post"].italicAngle != 0
        for record in font["name"].names:
            if record.nameID in FONT_NAME_ID_LIST:
                file_dict[record.toUnicode().lower()].add((is_bold, is_italic))
        font.close()

    return file_dict


def find_missing_fonts(subtitle_file: Path, font_dir: Path) -> list[str]:
    """Give me each font that a subtitle file's events are drawn in and the folder does not hold: ffmpeg draws no letter of it."""

    # 1. Read which font each event is drawn in: its style's, or the one its own tag names.
    style_dict = {}
    wanted_set = set()
    for line in subtitle_file.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("Style:"):
            field_list = [field.strip() for field in line.removeprefix("Style:").split(",")]
            is_italic = len(field_list) > 8 and field_list[8] not in ("0", "")
            style_dict[field_list[0]] = (field_list[1], field_list[7] not in ("0", ""), is_italic)
        elif line.startswith("Dialogue:"):
            field_list = line.split(",", 9)
            wanted_set.add(style_dict[field_list[3].strip()])
            wanted_set.update((tag_font.strip(), False, False) for tag_font in re.findall(pattern=r"\\fn([^\\}]+)", string=field_list[9]))

    # 2. Look for each, and for its bold or italic file when it is drawn so: ffmpeg would thicken or slant another file, with other letter widths.
    file_dict = load_font_files(font_dir)
    missing_list = []
    for font_name, is_bold, is_italic in sorted(wanted_set):
        kind_set = file_dict.get(font_name.lower())
        if kind_set is None:
            missing_list.append(font_name)
            continue
        has_file = any((has_bold or not is_bold) and (has_italic or not is_italic) for has_bold, has_italic in kind_set)
        if not has_file:
            kind = " ".join(word for word, is_wanted in [("bold", is_bold), ("italic", is_italic)] if is_wanted)
            missing_list.append(f"{font_name}, {kind}")

    return missing_list


def read_cover_room(subtitle_file: Path) -> int:
    """Give me how many pixels around its words a subtitle file written by hand asks to cover, 0 for a video's own file."""

    found = re.search(pattern=r"^CoverRoom:\s*(\d+)\s*$", string=subtitle_file.read_text(encoding="utf-8-sig"), flags=re.MULTILINE)

    return int(found[1]) if found else 0


def open_frame_stream(video: Path,
                      picture_filter: str,
                      first_second: float,
                      length: float | None) -> subprocess.Popen:
    """Open a stream of a video's frames as raw pixels, drawn through a filter, with the video's own times kept."""

    # The cut stands behind the filter, so the words are drawn at their time in the whole video.
    end = f":end={first_second + length}" if length else ""
    command = [FFMPEG, "-v", "error", "-threads", "2", "-i", str(video),
               "-vf", f"{picture_filter},trim=start={first_second}{end}",
               "-an", "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]

    return subprocess.Popen(command, stdout=subprocess.PIPE)


def read_frame(stream: subprocess.Popen,
               width: int,
               height: int) -> np.ndarray | None:
    """Give me the next frame of a stream, or None when it has ended."""

    raw = stream.stdout.read(width * height * 3)
    if len(raw) < width * height * 3:
        return None

    return np.frombuffer(raw, np.uint8).reshape(height, width, 3)


def uncover_frame(frame: np.ndarray,
                  words_on_black: np.ndarray,
                  words_on_white: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Give me the frame with every partly covered pixel calculated back, which pixels the words cover whole, and how much they cover of each."""

    cover = FULL_COVER - (words_on_white.astype(np.int16) - words_on_black)   # 0 where there are no words, all where nothing of the picture is left
    cover = cover.clip(0, FULL_COVER).astype(np.uint8)
    most_cover = cover.max(axis=2)
    is_touched = most_cover > 1
    if not is_touched.any():
        return frame, np.zeros(frame.shape[:2], bool), most_cover

    left_share = 1 - cover.astype(np.float32) / FULL_COVER
    smallest_share = 1 - COVER_FOR_ALL_OF_IT / FULL_COVER
    behind = (frame.astype(np.float32) - words_on_black) / left_share.clip(smallest_share, 1)   # picture = (frame - words) / (1 - cover)
    uncovered = np.where(is_touched[..., None], behind.clip(0, 255), frame).astype(np.uint8)
    cover_around = cv2.dilate(most_cover, np.ones((5, 5), np.uint8))
    is_covered = cover_around > COVER_FOR_ALL_OF_IT

    return uncovered, is_covered, cover_around


def find_words_with_room(words_on_black: np.ndarray,
                         words_on_white: np.ndarray,
                         cover_room: int) -> np.ndarray:
    """Give me every pixel that lies on a word or within the room around it."""

    cover = 255 - (words_on_white.astype(np.int16) - words_on_black).min(axis=2)
    is_word = (cover > 5).astype(np.uint8)
    size = 2 * cover_room + 1

    return cv2.dilate(is_word, np.ones((size, size), np.uint8)) > 0


def cover_words_that_come_or_go(uncovered_frames: Iterator[tuple[np.ndarray, np.ndarray, np.ndarray]]) -> Iterator[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Give me every uncovered frame, where the place of a word that comes or goes within two frames counts as covered whole.

    A video can show a word two frames before or after the time in its subtitle file, or leave it out for a frame beside that time.
    """

    near_list = collections.deque()                          # the frames around the one that is given, each with the place of its letters
    waiting_count = 0                                        # so many of them, at the end, were not given yet
    for uncovered in itertools.chain(uncovered_frames, [None] * FRAMES_A_TIME_MISSES):
        if uncovered is not None:
            _, is_covered, cover = uncovered
            near_list.append((uncovered, find_letters_with_outline(is_covered=is_covered, cover=cover) if is_covered.any() else is_covered))
            waiting_count += 1
            if waiting_count <= FRAMES_A_TIME_MISSES:
                continue
        elif waiting_count == 0:
            return

        place = len(near_list) - waiting_count
        letters_list = [letters for _, letters in itertools.islice(near_list, max(0, place - FRAMES_A_TIME_MISSES), place + FRAMES_A_TIME_MISSES + 1)]
        picture, is_covered, cover = near_list[place][0]
        if any(letters.any() for letters in letters_list):
            is_changing = np.logical_or.reduce(letters_list) & ~np.logical_and.reduce(letters_list)
            is_covered = is_covered | is_changing
            cover = np.where(is_changing, np.uint8(FULL_COVER), cover)
        yield picture, is_covered, cover

        waiting_count -= 1
        while len(near_list) - waiting_count > FRAMES_A_TIME_MISSES:
            near_list.popleft()


def uncover_all_frames(frame_list_stream: Iterator[list[np.ndarray]],
                       cover_room: int) -> Iterator[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Give me every frame uncovered. With a room, the words of the frame before and after count too, since times written by hand miss by a frame."""

    if cover_room == 0:
        uncovered_frames = (uncover_frame(frame=frame, words_on_black=words_on_black, words_on_white=words_on_white)
                            for frame, words_on_black, words_on_white in frame_list_stream)
        yield from cover_words_that_come_or_go(uncovered_frames=uncovered_frames)
        return

    waiting_frame, waiting_words, earlier_words = None, None, None
    for frame, words_on_black, words_on_white in frame_list_stream:
        words = find_words_with_room(words_on_black=words_on_black, words_on_white=words_on_white, cover_room=cover_room)
        if waiting_frame is not None:
            is_covered = earlier_words | waiting_words | words
            yield waiting_frame, is_covered, is_covered * np.uint8(FULL_COVER)
        earlier_words = words if waiting_words is None else waiting_words
        waiting_frame, waiting_words = frame, words
    if waiting_frame is not None:
        is_covered = earlier_words | waiting_words
        yield waiting_frame, is_covered, is_covered * np.uint8(FULL_COVER)


def calculate_unevenness(values: np.ndarray, can_compare: np.ndarray, compared_share: np.ndarray) -> np.ndarray:
    """Give me by how many colour steps the values around each pixel differ from their own mean, over the pixels that can be compared."""

    size = (AROUND_SIZE, AROUND_SIZE)
    share = np.maximum(compared_share, 1e-6)[..., None]
    mean_around = cv2.boxFilter(values * can_compare[..., None], -1, size) / share
    mean_square_around = cv2.boxFilter(values * values * can_compare[..., None], -1, size) / share
    variance = np.maximum(mean_square_around - mean_around ** 2, 0)

    return np.sqrt(variance.mean(axis=2))


def fill_from_other_frame(picture: np.ndarray,
                          is_missing: np.ndarray,
                          is_covered: np.ndarray,
                          other_picture: np.ndarray,
                          is_other_known: np.ndarray,
                          must_stand_still: bool = False) -> None:
    """Fill the missing pixels from another frame, in place, where the picture around them is the same in both.

    A wall whose light slowly changes is a little brighter or darker there, so each pixel moves by the mean change around it.
    In a dark scene all colours are close, so a small change does not say that the picture stands still: with must_stand_still the change must
    be even too.
    """

    can_compare = (~is_covered & is_other_known).astype(np.float32)
    change = (picture.astype(np.float32) - other_picture.astype(np.float32)) * can_compare[..., None]
    size = (AROUND_SIZE, AROUND_SIZE)
    compared_share = cv2.boxFilter(can_compare, -1, size)
    change_around = cv2.boxFilter(np.abs(change).mean(axis=2), -1, size) / np.maximum(compared_share, 1e-6)
    is_filled = is_missing & is_other_known & (compared_share > 0.08) & (change_around < LARGEST_CHANGE_AROUND)
    if must_stand_still and is_filled.any():
        uneven_change = calculate_unevenness(values=change, can_compare=can_compare, compared_share=compared_share)
        contrast = calculate_unevenness(values=picture.astype(np.float32), can_compare=can_compare, compared_share=compared_share)
        is_filled &= uneven_change < np.maximum(MOST_UNEVEN_CHANGE, MOST_UNEVEN_SHARE * contrast)
    if not is_filled.any():
        return

    mean_change = cv2.boxFilter(change, -1, size) / np.maximum(compared_share, 1e-6)[..., None]
    picture[is_filled] = (other_picture[is_filled] + mean_change[is_filled]).round().clip(0, 255).astype(np.uint8)
    is_missing[is_filled] = False


def find_camera_move(grey: np.ndarray,
                     point_array: np.ndarray,
                     other_picture: np.ndarray,
                     is_other_hidden: np.ndarray,
                     guessed_move: np.ndarray,
                     smallest_agreed_share: float) -> np.ndarray | None:
    """Give me how the camera moved from a grey picture to another one of the same shot, as the matrix that takes a point of it to the other, or None."""

    # 1. Follow the picture's clear points to the other one, from where the guess puts them.
    other_grey = cv2.cvtColor(other_picture, cv2.COLOR_BGR2GRAY)
    first_guess = cv2.perspectiveTransform(point_array, guessed_move).astype(np.float32)
    found_array, is_found, _ = cv2.calcOpticalFlowPyrLK(grey, other_grey, point_array, first_guess,
                                                        winSize=(21, 21), maxLevel=3, flags=cv2.OPTFLOW_USE_INITIAL_FLOW)

    # 2. Leave out a point that was lost or landed on a word.
    column_array, row_array = found_array[:, 0].round().astype(int).T
    height, width = grey.shape
    is_good = (is_found[:, 0] == 1) & (row_array >= 0) & (row_array < height) & (column_array >= 0) & (column_array < width)
    is_good[is_good] &= ~is_other_hidden[row_array[is_good], column_array[is_good]]
    if is_good.sum() < FEWEST_POINTS:
        return None

    # 3. Take the one move that most points agree on.
    move, is_agreed = cv2.findHomography(point_array[is_good], found_array[is_good], cv2.USAC_FAST, 1.5, maxIters=500, confidence=0.99)
    if move is None or is_agreed.sum() < FEWEST_POINTS or is_agreed.mean() < smallest_agreed_share:
        return None

    return move


def split_into_lines(is_missing: np.ndarray) -> list[tuple[slice, slice]]:
    """Give me one box for each group of missing pixels that stands apart from the others in height, with the room the camera's move is read in."""

    row_list = np.where(is_missing.any(axis=1))[0]
    group_list = np.split(row_list, np.where(np.diff(row_list) > MOVE_ROOM)[0] + 1)
    box_list = []
    for group in group_list:
        column_list = np.where(is_missing[group[0]:group[-1] + 1].any(axis=0))[0]
        rows = slice(max(group[0] - MOVE_ROOM, 0), group[-1] + MOVE_ROOM)
        columns = slice(max(column_list[0] - MOVE_ROOM, 0), column_list[-1] + MOVE_ROOM)
        box_list.append((rows, columns))

    return box_list


def fill_from_moved_frames(picture: np.ndarray,
                           is_missing: np.ndarray,
                           is_covered: np.ndarray,
                           near_list: list[tuple[int, np.ndarray, np.ndarray]]) -> None:
    """Fill the missing pixels, in place, from the frames near this one, each shifted by the camera's move to it.

    Each near frame comes with its side, -1 for an earlier and 1 for a later one, its picture and the pixels no word touched.
    """

    warp = cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP
    for box in split_into_lines(is_missing):
        # 1. Find the clear points beside the words.
        part, is_part_missing, is_part_covered = picture[box], is_missing[box], is_covered[box]
        grey = cv2.cvtColor(part, cv2.COLOR_BGR2GRAY)
        may_look = cv2.erode((~is_part_covered).astype(np.uint8), np.ones((9, 9), np.uint8))
        point_array = cv2.goodFeaturesToTrack(grey, maxCorners=200, qualityLevel=0.01, minDistance=7, mask=may_look)
        if point_array is None or len(point_array) < FEWEST_POINTS:
            continue

        # 2. Go outwards on both sides, until nothing is missing. The camera is guessed to go on as it went from the last frame to this one.
        last_move_dict = {-1: np.eye(3), 1: np.eye(3)}
        step_dict = {-1: np.eye(3), 1: np.eye(3)}
        for side, near_picture, is_near_untouched in near_list:
            if is_part_missing.sum() < FEWEST_PIXELS_WORTH_A_MOVE:
                break
            other_part, is_other_known = near_picture[box], is_near_untouched[box]
            guessed_move = step_dict[side] @ last_move_dict[side]
            move = find_camera_move(grey=grey,
                                    point_array=point_array,
                                    other_picture=other_part,
                                    is_other_hidden=~is_other_known,
                                    guessed_move=guessed_move,
                                    smallest_agreed_share=AGREED_SHARE_TO_FILL)
            if move is None:
                last_move_dict[side] = guessed_move
                continue
            step_dict[side] = move @ np.linalg.inv(last_move_dict[side])
            is_first = np.array_equal(step_dict[-side], np.eye(3))
            if is_first:
                step_dict[-side] = np.linalg.inv(step_dict[side])
            last_move_dict[side] = move

            # 3. Shift the other frame, only when it shows something that is missing, and only around that.
            size = (part.shape[1], part.shape[0])
            is_moved_known = cv2.warpPerspective(is_other_known.astype(np.uint8) * 255, move, size, flags=warp) > 252
            if (is_part_missing & is_moved_known).sum() < FEWEST_PIXELS_WORTH_A_MOVE:
                continue
            around = find_text_box(is_part_missing)
            moved_part = cv2.warpPerspective(other_part, move, size, flags=warp)
            fill_from_other_frame(picture=part[around],
                                  is_missing=is_part_missing[around],
                                  is_covered=is_part_covered[around],
                                  other_picture=moved_part[around],
                                  is_other_known=is_moved_known[around])


def find_text_box(is_covered: np.ndarray) -> tuple[slice, slice]:
    """Give me the part of the frame that holds all covered pixels, with room around it."""

    room = AROUND_SIZE
    row_list = np.where(is_covered.any(axis=1))[0]
    column_list = np.where(is_covered.any(axis=0))[0]
    rows = slice(max(row_list[0] - room, 0), row_list[-1] + room)
    columns = slice(max(column_list[0] - room, 0), column_list[-1] + room)

    return rows, columns


class ShotCounter:
    """The number of the shot each frame belongs to, counted from the jumps between the frames."""

    def __init__(self) -> None:
        self.shot_number = 0
        self.last_small = None
        self.last_is_shown = None
        self.last_picture = None
        self.last_is_covered = None
        self.last_change = float("inf")          # the first change has none before it, so a camera that moves from the start is no jump

    def is_same_scene(self, picture: np.ndarray, is_covered: np.ndarray) -> bool:
        """Tell me whether a camera's move joins this frame to the last one, which no cut has."""

        size = (picture.shape[1] // SCENE_SHRINK, picture.shape[0] // SCENE_SHRINK)
        hidden_list = [cv2.resize(mask.astype(np.uint8), size, interpolation=cv2.INTER_AREA) > 0 for mask in [self.last_is_covered, is_covered]]
        last_part, part = [cv2.resize(whole, size, interpolation=cv2.INTER_AREA) for whole in [self.last_picture, picture]]
        grey = cv2.cvtColor(last_part, cv2.COLOR_BGR2GRAY)
        may_look = (~hidden_list[0]).astype(np.uint8)
        point_array = cv2.goodFeaturesToTrack(grey, maxCorners=200, qualityLevel=0.01, minDistance=7, mask=may_look)
        if point_array is None or len(point_array) < FEWEST_POINTS:
            return False
        move = find_camera_move(grey=grey,
                                point_array=point_array,
                                other_picture=part,
                                is_other_hidden=hidden_list[1],
                                guessed_move=np.eye(3),
                                smallest_agreed_share=AGREED_SHARE_FOR_NO_CUT)

        return move is not None

    def count_frame(self, picture: np.ndarray, is_covered: np.ndarray) -> int:
        """Give me the number of the shot this frame belongs to, judged by what no word covers, so a word that appears is no cut."""

        small = cv2.resize(picture, (64, 64), interpolation=cv2.INTER_AREA).astype(np.float32)
        is_shown = cv2.resize(is_covered.astype(np.float32), (64, 64), interpolation=cv2.INTER_AREA) == 0
        if self.last_small is not None and (is_shown & self.last_is_shown).any():
            change = float(np.abs(small - self.last_small)[is_shown & self.last_is_shown].mean())
            is_jump = change > SMALL_NEW_SHOT_CHANGE and change > JUMP_AGAINST_LAST_CHANGE * self.last_change
            if (change > NEW_SHOT_CHANGE or is_jump) and not self.is_same_scene(picture=picture, is_covered=is_covered):
                self.shot_number += 1
            self.last_change = change
        self.last_small = small
        self.last_is_shown = is_shown
        self.last_picture = picture
        self.last_is_covered = is_covered

        return self.shot_number


class PlaceCounter:
    """The number of the place the camera stands at in each frame: two frames with one number show the picture around the words at the same place."""

    def __init__(self) -> None:
        self.place_number = 0
        self.shot_number = 0
        self.word_area = None                    # where the last words stood
        self.first_picture = None                # of this place, with the pixels no word touched
        self.is_first_untouched = None

    def has_camera_moved(self, picture: np.ndarray, is_untouched: np.ndarray) -> bool:
        """Tell me whether the picture around the words stands further than a pixel from where this place's first frame showed it."""

        for box in split_into_lines(self.word_area):
            part = picture[box]
            grey = cv2.cvtColor(part, cv2.COLOR_BGR2GRAY)
            may_look = cv2.erode(is_untouched[box].astype(np.uint8), np.ones((9, 9), np.uint8))
            point_array = cv2.goodFeaturesToTrack(grey, maxCorners=200, qualityLevel=0.01, minDistance=7, mask=may_look)
            if point_array is None or len(point_array) < FEWEST_POINTS:
                continue
            move = find_camera_move(grey=grey,
                                    point_array=point_array,
                                    other_picture=self.first_picture[box],
                                    is_other_hidden=~self.is_first_untouched[box],
                                    guessed_move=np.eye(3),
                                    smallest_agreed_share=AGREED_SHARE_TO_FILL)
            if move is None:
                continue
            distance_array = np.linalg.norm(cv2.perspectiveTransform(point_array, move) - point_array, axis=2)
            if np.median(distance_array) > LARGEST_MOVE_AT_ONE_PLACE:
                return True

        return False

    def count_frame(self,
                    picture: np.ndarray,
                    cover: np.ndarray,
                    shot_number: int) -> int:
        """Give me the number of the place this frame is seen from. A new shot is a new place."""

        is_untouched = cover < COVER_THAT_LEAVES_A_TRACE
        if not is_untouched.all():
            self.word_area = ~is_untouched
        is_new_shot = shot_number != self.shot_number
        has_moved = not is_new_shot and self.word_area is not None and self.first_picture is not None
        has_moved = has_moved and self.has_camera_moved(picture=picture, is_untouched=is_untouched)
        if is_new_shot or has_moved:
            self.place_number += 1
            self.shot_number = shot_number
        if is_new_shot or has_moved or self.word_area is None or self.first_picture is None:
            self.first_picture = picture
            self.is_first_untouched = is_untouched

        return self.place_number


class KnownPicture:
    """The newest colour of each pixel that no word touched, and beside it the least covered one since then, calculated back.

    A colour calculated back from under a half faded word still carries a trace of it, so it is used only where no untouched one is found.
    Both hold one shot only: a dark shot looks enough like the next dark one that its pixels would be taken for the picture behind the words.
    """

    def __init__(self, width: int, height: int) -> None:
        self.picture = np.zeros((height, width, 3), np.float32)
        self.is_known = np.zeros((height, width), bool)
        self.last_picture = None
        self.was_untouched = np.zeros((height, width), bool)
        self.guess = np.zeros((height, width, 3), np.float32)
        self.guess_cover = np.full((height, width), FULL_COVER, np.uint8)
        self.frames_since_covered = np.full((height, width), LONGEST_FADE, np.uint8)
        self.shot_number = 0
        self.place_number = 0
        self.earlier_frames: collections.deque = collections.deque(maxlen=MOVE_FRAMES)   # every third one, with the pixels no word touched
        self.frame_count = 0

    def start_shot(self, shot_number: int) -> None:
        """Forget what the last shot showed when another one begins."""

        if shot_number != self.shot_number:
            self.is_known[:] = False
            self.guess_cover[:] = FULL_COVER
            self.frames_since_covered[:] = LONGEST_FADE
            self.last_picture = None
            self.earlier_frames.clear()
            self.shot_number = shot_number

    def start_place(self, place_number: int) -> None:
        """Forget every colour that was seen before the camera moved on."""

        if place_number != self.place_number:
            self.is_known[:] = False
            self.guess_cover[:] = FULL_COVER
            self.place_number = place_number

    def follow_light(self, picture: np.ndarray, is_untouched: np.ndarray) -> None:
        """Move every colour that lies under a word now by the mean change around it since the last frame, as the wall's light changes."""

        is_hidden = ~is_untouched & (self.is_known | (self.guess_cover < FULL_COVER))
        if self.last_picture is None or not is_hidden.any():
            return

        box = find_text_box(is_hidden)
        can_compare = (is_untouched[box] & self.was_untouched[box]).astype(np.float32)
        if not can_compare.any():
            return
        change = (picture[box].astype(np.float32) - self.last_picture[box]) * can_compare[..., None]
        size = (AROUND_SIZE, AROUND_SIZE)
        compared_share = cv2.boxFilter(can_compare, -1, size)[..., None]
        mean_in_box = change.sum(axis=(0, 1)) / can_compare.sum()
        mean_around = cv2.boxFilter(change, -1, size) / np.maximum(compared_share, 1e-6)
        mean_change = np.where(compared_share > 0.02, mean_around, mean_in_box) * is_hidden[box][..., None]
        self.picture[box] += mean_change
        self.guess[box] += mean_change

    def remember_frame(self,
                       picture: np.ndarray,
                       is_covered: np.ndarray,
                       cover: np.ndarray) -> None:
        """Take what a frame shows by itself."""

        self.frames_since_covered = np.minimum(self.frames_since_covered + 1, LONGEST_FADE).astype(np.uint8)
        self.frames_since_covered[is_covered] = 0

        is_untouched = cover < COVER_THAT_LEAVES_A_TRACE
        self.follow_light(picture=picture, is_untouched=is_untouched)
        self.last_picture = picture
        self.was_untouched = is_untouched
        if self.frame_count % MOVE_STEP == 0:
            self.earlier_frames.append((picture, is_untouched))
        self.frame_count += 1
        np.copyto(self.picture, picture, where=is_untouched[..., None])
        self.is_known |= is_untouched
        self.guess_cover[is_untouched] = FULL_COVER

        is_better = ~is_untouched & (cover < COVER_FOR_ALL_OF_IT) & (cover < self.guess_cover)
        self.guess[is_better] = picture[is_better]
        self.guess_cover[is_better] = cover[is_better]


def find_fading_pixels(frame_queue: collections.deque, frames_since_covered: np.ndarray) -> np.ndarray:
    """Give me the pixels of the queue's first frame that lie under a word on its way in or out."""

    _, is_covered, cover, shot_number, _ = frame_queue[0]
    is_half_covered = (cover > COVER_THAT_LEAVES_A_TRACE) & ~is_covered
    if not is_half_covered.any():
        return is_half_covered

    is_covered_soon = frames_since_covered < LONGEST_FADE
    for step in range(1, min(LONGEST_FADE, len(frame_queue)), 2):
        if frame_queue[step][3] != shot_number:
            break
        is_covered_soon = is_covered_soon | frame_queue[step][1]
    most_cover_near = cv2.dilate(cover, np.ones((AROUND_SIZE, AROUND_SIZE), np.uint8))

    return is_half_covered & is_covered_soon & (most_cover_near < COVER_OF_A_WHOLE_WORD)


def find_letters_with_outline(is_covered: np.ndarray, cover: np.ndarray) -> np.ndarray:
    """Give me the covered pixels with the see-through outline and shadow around them, and nothing of a wide see-through plate further off."""

    size = 2 * OUTLINE_ROOM + 1
    is_near_letter = cv2.dilate(is_covered.astype(np.uint8), np.ones((size, size), np.uint8)) > 0

    return is_covered | (is_near_letter & (cover >= COVER_THAT_LEAVES_A_TRACE))


def clean_frame(frame_queue: collections.deque,
                known: KnownPicture,
                filler: PictureFiller | None = None) -> np.ndarray:
    """Give me the queue's first frame with nothing of the words left on it. A filler paints what no frame shows."""

    picture, is_covered, _, shot_number, place_number = frame_queue[0]
    is_fading = find_fading_pixels(frame_queue=frame_queue, frames_since_covered=known.frames_since_covered)
    is_unsure = is_covered | is_fading
    if not is_unsure.any():
        return picture

    # 1. Work only on the part that holds the words.
    box = find_text_box(is_unsure)
    part = picture[box].copy()
    is_part_covered = is_unsure[box]
    is_missing = is_part_covered.copy()

    # 2. Take the covered pixels from the last frame that showed them, then from the next ones, as long as the camera stands at the same place.
    fill_from_other_frame(picture=part,
                          is_missing=is_missing,
                          is_covered=is_part_covered,
                          other_picture=known.picture[box],
                          is_other_known=known.is_known[box],
                          must_stand_still=filler is not None)
    for step in range(4, len(frame_queue), 4):
        later_picture, _, later_cover, _, later_place_number = frame_queue[step]
        if not is_missing.any() or later_place_number != place_number:
            break
        fill_from_other_frame(picture=part,
                              is_missing=is_missing,
                              is_covered=is_part_covered,
                              other_picture=later_picture[box],
                              is_other_known=later_cover[box] < COVER_THAT_LEAVES_A_TRACE,
                              must_stand_still=filler is not None)

    is_missing &= is_covered[box]            # a fading pixel keeps its calculated colour
    if filler and is_missing.any():
        # 3a. Where much is missing the camera moves, so what was found at the same place is wrong too: let the filler paint all of it.
        if is_missing.sum() > SHARE_THAT_SAYS_THE_CAMERA_MOVES * is_covered[box].sum():
            cleaned = picture.copy()
            is_whole_missing = find_letters_with_outline(is_covered=is_covered, cover=frame_queue[0][2])
        else:
            cleaned = picture.copy()
            cleaned[box] = part
            is_whole_missing = np.zeros(is_covered.shape, bool)
            is_whole_missing[box] = is_missing
        for line_box in split_into_lines(is_whole_missing):
            filler.fill(picture=cleaned[line_box], is_missing=is_whole_missing[line_box])

        return cleaned

    # 3b. Without a filler, take the rest from the frames near this one, shifted by the camera's move, the nearest first.
    if is_missing.any():
        whole = picture.copy()
        whole[box] = part
        is_whole_missing = np.zeros(is_covered.shape, bool)
        is_whole_missing[box] = is_missing
        later_list = []
        for step in range(MOVE_STEP, min(MOVE_STEP * MOVE_FRAMES + 1, len(frame_queue)), MOVE_STEP):
            later_picture, _, later_cover, later_shot_number, _ = frame_queue[step]
            if later_shot_number != shot_number:
                break
            later_list.append((1, later_picture, later_cover < COVER_THAT_LEAVES_A_TRACE))
        earlier_list = [(-1, earlier_picture, is_untouched) for earlier_picture, is_untouched in reversed(known.earlier_frames)]
        near_list = [near for pair in itertools.zip_longest(earlier_list, later_list) for near in pair if near is not None]
        fill_from_moved_frames(picture=whole,
                               is_missing=is_whole_missing,
                               is_covered=is_unsure,
                               near_list=near_list)
        part, is_missing = whole[box], is_whole_missing[box]

    # 4. Take the rest from the moment the words covered least, and paint what no frame shows.
    if is_missing.any():
        fill_from_other_frame(picture=part,
                              is_missing=is_missing,
                              is_covered=is_part_covered,
                              other_picture=known.guess[box],
                              is_other_known=known.guess_cover[box] < COVER_FOR_ALL_OF_IT)
    if is_missing.any():
        part = cv2.inpaint(part, is_missing.astype(np.uint8), 5, cv2.INPAINT_NS)   # INPAINT_TELEA makes an even area up to 3 steps brighter
    cleaned = picture.copy()
    cleaned[box] = part

    return cleaned


def open_writer(out: Path,
                width: int,
                height: int,
                frame_rate: float,
                new_text: Path | None,
                font_dir: Path,
                sound: Path,
                first_second: float) -> subprocess.Popen:
    """Open the encoder that draws the new words on the cleaned frames and adds the sound."""

    filter_list = [TO_VIDEO_COLOURS, "format=yuv420p"]
    if new_text:
        words = build_ass_filter(subtitle_file=new_text, font_dir=font_dir)
        filter_list.extend([f"setpts=PTS+{first_second}/TB", words, "setpts=PTS-STARTPTS"])
    command = [FFMPEG, "-v", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", f"{frame_rate}", "-i", "-",
               "-ss", str(first_second), "-i", str(sound),
               "-map", "0:v", "-map", "1:a:0", "-vf", ",".join(filter_list),
               "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-threads", "4",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
               "-shortest", "-shortest_buf_duration", LONGEST_WAIT_FOR_SOUND, str(out)]

    return subprocess.Popen(command, stdin=subprocess.PIPE)


def read_frame_lists(stream_list: list[subprocess.Popen],
                     width: int,
                     height: int) -> Iterator[list[np.ndarray]]:
    """Give me the frames of all streams side by side, until one of them ends."""

    while True:
        frame_list = [read_frame(stream=stream, width=width, height=height) for stream in stream_list]
        if any(frame is None for frame in frame_list):
            return
        yield frame_list


def clean_all_frames(video: Path,
                     drawn_text: Path,
                     font_dir: Path,
                     width: int,
                     height: int,
                     first_second: float,
                     length: float | None,
                     filler: PictureFiller | None) -> Iterator[np.ndarray]:
    """Give me every frame of the video with its drawn words taken off."""

    filter_list = [f"scale={EXACT_COLOURS},format=bgr24", *build_words_alone_filters(subtitle_file=drawn_text, font_dir=font_dir)]
    stream_list = []
    for picture_filter in filter_list:
        stream_list.append(open_frame_stream(video=video,
                                             picture_filter=picture_filter,
                                             first_second=first_second,
                                             length=length))

    frame_queue: collections.deque = collections.deque()
    known = KnownPicture(width=width, height=height)
    shot_counter = ShotCounter()
    place_counter = PlaceCounter()
    uncovered_frames = uncover_all_frames(frame_list_stream=read_frame_lists(stream_list=stream_list, width=width, height=height),
                                          cover_room=read_cover_room(drawn_text))
    has_more = True
    while has_more or frame_queue:
        # 1. Keep the queue full, so a covered pixel can be found in later frames.
        while has_more and len(frame_queue) < FRAMES_AHEAD:
            uncovered = next(uncovered_frames, None)
            if uncovered is None:
                has_more = False
            else:
                picture, is_covered, cover = uncovered
                shot_number = shot_counter.count_frame(picture=picture, is_covered=is_covered)
                place_number = place_counter.count_frame(picture=picture, cover=cover, shot_number=shot_number)
                frame_queue.append((picture, is_covered, cover, shot_number, place_number))
        if not frame_queue:
            break

        # 2. Clean the first frame and give it.
        known.start_shot(shot_number=frame_queue[0][3])
        known.start_place(place_number=frame_queue[0][4])
        yield clean_frame(frame_queue=frame_queue, known=known, filler=filler)

        # 3. Remember what this frame shows by itself.
        picture, is_covered, cover, _, _ = frame_queue.popleft()
        known.remember_frame(picture=picture, is_covered=is_covered, cover=cover)

    for stream in stream_list:
        if stream.wait() != 0:
            raise SystemExit(f"a stream of {video} failed")


def read_clean_copy(clean_copy: Path, width: int, height: int) -> Iterator[np.ndarray]:
    """Give me every frame of a kept clean picture."""

    stream = open_frame_stream(video=clean_copy, picture_filter="format=bgr24", first_second=0.0, length=None)
    for [frame] in read_frame_lists(stream_list=[stream], width=width, height=height):
        yield frame
    if stream.wait() != 0:
        raise SystemExit(f"{clean_copy} cannot be read")


def keep_clean_copy(cleaned_frames: Iterator[np.ndarray],
                    clean_copy: Path,
                    width: int,
                    height: int,
                    frame_rate: float) -> Iterator[np.ndarray]:
    """Pass every clean frame on, and keep them all in a file without any loss. The file gets its name only when it is whole."""

    unfinished = clean_copy.with_suffix(".part.mkv")
    command = [FFMPEG, "-v", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", f"{frame_rate}", "-i", "-",
               "-c:v", "libx264rgb", "-qp", "0", "-preset", "ultrafast", "-threads", "2", str(unfinished)]
    keeper = subprocess.Popen(command, stdin=subprocess.PIPE)
    for frame in cleaned_frames:
        keeper.stdin.write(frame.tobytes())
        yield frame
    keeper.stdin.close()
    if keeper.wait() != 0:
        raise SystemExit(f"the encoder failed on {unfinished}")
    unfinished.rename(clean_copy)


def replace_drawn_text(video: Path,
                       drawn_text: Path,
                       out: Path,
                       new_text: Path | None = None,
                       font_dir: Path = FONT_DIR,
                       sound: Path | None = None,
                       first_second: float = 0.0,
                       length: float | None = None,
                       filler: PictureFiller | None = None,
                       clean_copy: Path | None = None) -> int:
    """Write the video with its drawn words taken off and the new ones in their place, and give me the count of frames."""

    # 1. Refuse what cannot be drawn right.
    if clean_copy and (first_second or length):
        raise SystemExit("a clean copy holds the whole video: leave out --from and --seconds, or --clean-copy")
    for subtitle_file in [drawn_text, new_text]:
        missing_list = find_missing_fonts(subtitle_file=subtitle_file, font_dir=font_dir) if subtitle_file else []
        if missing_list:
            raise SystemExit(f"{subtitle_file} is drawn in fonts that {font_dir} does not hold: {'; '.join(missing_list)}")

    # 2. Take the clean picture from its copy, or clean it now.
    width, height, frame_rate = read_video_shape(video)
    if clean_copy and clean_copy.is_file():
        cleaned_frames = read_clean_copy(clean_copy=clean_copy, width=width, height=height)
    else:
        cleaned_frames = clean_all_frames(video=video,
                                          drawn_text=drawn_text,
                                          font_dir=font_dir,
                                          width=width,
                                          height=height,
                                          first_second=first_second,
                                          length=length,
                                          filler=filler)
        if clean_copy:
            cleaned_frames = keep_clean_copy(cleaned_frames=cleaned_frames,
                                             clean_copy=clean_copy,
                                             width=width,
                                             height=height,
                                             frame_rate=frame_rate)

    # 3. Draw the new words on it.
    writer = open_writer(out=out,
                         width=width,
                         height=height,
                         frame_rate=frame_rate,
                         new_text=new_text,
                         font_dir=font_dir,
                         sound=sound or video,
                         first_second=first_second)
    frame_count = 0
    for cleaned in cleaned_frames:
        writer.stdin.write(cleaned.tobytes())
        frame_count += 1
    writer.stdin.close()
    if writer.wait() != 0:
        raise SystemExit(f"the encoder failed on {out}")

    return frame_count


def main() -> None:
    """Read the command line and replace the words."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", type=Path)
    parser.add_argument("drawn_text", type=Path, help="the .ass file the video's words were drawn from")
    parser.add_argument("out", type=Path)
    parser.add_argument("--new-text", type=Path, help="the .ass file with the words to draw instead")
    parser.add_argument("--fonts", type=Path, default=FONT_DIR, help="a folder with every font the .ass files name; without it DejaVu Sans is there")
    parser.add_argument("--sound", type=Path, help="the new sound; without it the video keeps its own")
    parser.add_argument("--from", dest="first_second", type=float, default=0.0, help="start at this second, for a short test")
    parser.add_argument("--seconds", type=float, help="stop after this many seconds, for a short test")
    parser.add_argument("--fill-model", type=Path, help="big-lama.pt (see picture_filler.py): paints what no frame shows, as behind words over a moving camera")
    parser.add_argument("--fill-shrink", type=int, default=1, help="2 lets that model paint at half the size, about four times as fast")
    parser.add_argument("--clean-copy", type=Path, help="an .mkv file: read the picture without words from it, or keep it there when it is missing")
    arguments = parser.parse_args()

    filler = None
    has_clean_copy = bool(arguments.clean_copy) and arguments.clean_copy.is_file()
    if arguments.fill_model and not has_clean_copy:
        filler = importlib.import_module("picture_filler").PictureFiller(model_file=arguments.fill_model, shrink=arguments.fill_shrink)
    frame_count = replace_drawn_text(video=arguments.video,
                                     drawn_text=arguments.drawn_text,
                                     out=arguments.out,
                                     new_text=arguments.new_text,
                                     font_dir=arguments.fonts,
                                     sound=arguments.sound,
                                     first_second=arguments.first_second,
                                     length=arguments.seconds,
                                     filler=filler,
                                     clean_copy=arguments.clean_copy)
    print(f"{arguments.out}: {frame_count} frames")


if __name__ == "__main__":
    main()
