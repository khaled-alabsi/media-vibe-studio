"""Give a sign in a video its own letters back where a subtitle had covered it.

replace_drawn_text.py paints what an old subtitle hid while the camera moved, and the picture model cannot paint letters: a sign behind the subtitle
comes out as broken shapes. This tool takes the sign from a later moment, when no word covers it any more, moves it as the camera moved and lays it only
where the subtitle had been. Afterwards, draw every language again on the mended clean copy.

  python carry_sign_back.py <video.mp4> <clean.mkv> <mended.mkv> --box <x> <y> <width> <height> --from <second> --to <second>
The box holds the sign in the frame at --to, where it must be free of words. All frames from --from to --to must be one shot.
Look at the mended copy, then put it in the place of the clean copy.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np

import replace_drawn_text

CHANGE_OF_A_WORD = 8            # colour steps between the video and its clean copy; less is the compression
ROOM_AROUND_A_WORD = 9          # pixels, for the soft edge of its shadow
ROOM_AROUND_THE_SIGN = 200      # pixels that are looked at beside the box, to follow the camera
SMALLEST_AGREED_SHARE = 0.3     # of the followed points that must move alike


def find_word_area(frame: np.ndarray, clean: np.ndarray) -> np.ndarray:
    """Give me the pixels that a word had covered."""

    is_changed = cv2.absdiff(frame, clean).max(axis=2) > CHANGE_OF_A_WORD

    return cv2.dilate(is_changed.astype(np.uint8), np.ones((ROOM_AROUND_A_WORD, ROOM_AROUND_A_WORD), np.uint8)).astype(bool)


def lay_sign(picture: np.ndarray,
             word_area: np.ndarray,
             sign_picture: np.ndarray,
             is_sign: np.ndarray,
             move: np.ndarray) -> np.ndarray:
    """Give me a picture with the moved sign in it, in the picture's own light, only where a word had been."""

    height, width = word_area.shape
    moved_picture = cv2.warpPerspective(sign_picture, move, (width, height), flags=cv2.INTER_CUBIC).astype(np.float32)
    is_moved_sign = cv2.warpPerspective(is_sign.astype(np.uint8), move, (width, height), flags=cv2.INTER_NEAREST).astype(bool)
    is_seen = is_moved_sign & ~word_area
    if is_seen.any():
        moved_picture *= (picture[is_seen].mean(axis=0) + 1) / (moved_picture[is_seen].mean(axis=0) + 1)

    weight = cv2.GaussianBlur((is_moved_sign & word_area).astype(np.float32), (5, 5), 0) * is_moved_sign
    mixed = picture + (moved_picture - picture) * weight[..., None]

    return np.clip(mixed, 0, 255).round().astype(np.uint8)


def carry_sign(clean_list: list[np.ndarray],
               word_area_list: list[np.ndarray],
               box: tuple[slice, slice]) -> list[np.ndarray]:
    """Give me all pictures with the sign that stands in the box of the last one laid where words had covered it."""

    # 1. Take the sign and the clear points around it from the last picture.
    sign_picture, last_word_area = clean_list[-1], word_area_list[-1]
    if last_word_area[box].any():
        raise SystemExit("a word covers the sign at the chosen moment: choose a later --to or a smaller box")
    is_sign = np.zeros(last_word_area.shape, bool)
    is_sign[box] = True
    grey = cv2.cvtColor(sign_picture, cv2.COLOR_BGR2GRAY)
    may_look = cv2.erode((~last_word_area).astype(np.uint8), np.ones((9, 9), np.uint8))
    point_array = cv2.goodFeaturesToTrack(grey, maxCorners=400, qualityLevel=0.005, minDistance=7, mask=may_look)
    if point_array is None:
        raise SystemExit("nothing around the sign can be followed")

    # 2. Follow the camera back, picture by picture, each time from where the next one was.
    carried_list = [sign_picture]
    move = np.eye(3)
    for number in range(len(clean_list) - 2, -1, -1):
        found_move = replace_drawn_text.find_camera_move(grey=grey,
                                                         point_array=point_array,
                                                         other_picture=clean_list[number],
                                                         is_other_hidden=word_area_list[number],
                                                         guessed_move=move,
                                                         smallest_agreed_share=SMALLEST_AGREED_SHARE)
        if found_move is None:
            raise SystemExit(f"the camera could not be followed to picture {number} of {len(clean_list)}: choose a later --from")
        move = found_move
        carried_list.append(lay_sign(picture=clean_list[number],
                                     word_area=word_area_list[number],
                                     sign_picture=sign_picture,
                                     is_sign=is_sign,
                                     move=move))

    return carried_list[::-1]


def mend_clean_copy(video: Path,
                    clean_copy: Path,
                    out: Path,
                    box: tuple[slice, slice],
                    frame_range: range) -> int:
    """Write the clean copy again with the sign mended, and give me the number of its frames."""

    width, height, frame_rate = replace_drawn_text.read_video_shape(video)
    rows, columns = box
    region = (slice(max(rows.start - ROOM_AROUND_THE_SIGN, 0), rows.stop + ROOM_AROUND_THE_SIGN),
              slice(max(columns.start - ROOM_AROUND_THE_SIGN, 0), columns.stop + ROOM_AROUND_THE_SIGN))
    box_in_region = (slice(rows.start - region[0].start, rows.stop - region[0].start),
                     slice(columns.start - region[1].start, columns.stop - region[1].start))

    # 1. Read the pictures around the sign, and mend them.
    clean_list, word_area_list = [], []
    stream = replace_drawn_text.open_frame_stream(video=video, picture_filter="format=bgr24", first_second=0.0, length=None)
    for number, clean in enumerate(replace_drawn_text.read_clean_copy(clean_copy=clean_copy, width=width, height=height)):
        frame = replace_drawn_text.read_frame(stream=stream, width=width, height=height)
        if number in frame_range:
            clean_list.append(clean[region].copy())
            word_area_list.append(find_word_area(frame=frame[region], clean=clean[region]))
    stream.wait()
    if len(clean_list) != len(frame_range):
        raise SystemExit("the video ends before --to")
    carried_list = carry_sign(clean_list=clean_list, word_area_list=word_area_list, box=box_in_region)

    # 2. Write every frame, the mended ones with their new part.
    def give_frames():
        for number, clean in enumerate(replace_drawn_text.read_clean_copy(clean_copy=clean_copy, width=width, height=height)):
            mended = clean.copy()
            if number in frame_range:
                mended[region] = carried_list[number - frame_range.start]
            yield mended

    frame_count = 0
    for _ in replace_drawn_text.keep_clean_copy(cleaned_frames=give_frames(), clean_copy=out, width=width, height=height, frame_rate=frame_rate):
        frame_count += 1

    return frame_count


def main() -> None:
    """Read the command line and mend the sign."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", type=Path)
    parser.add_argument("clean_copy", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--box", type=int, nargs=4, required=True, metavar=("X", "Y", "WIDTH", "HEIGHT"))
    parser.add_argument("--from", dest="first_second", type=float, required=True)
    parser.add_argument("--to", dest="last_second", type=float, required=True)
    arguments = parser.parse_args()
    if arguments.out.resolve() == arguments.clean_copy.resolve():
        raise SystemExit("write the mended copy to another file, and look at it before it takes the clean copy's place")

    _, _, frame_rate = replace_drawn_text.read_video_shape(arguments.video)
    left, top, box_width, box_height = arguments.box
    frame_range = range(round(arguments.first_second * frame_rate), round(arguments.last_second * frame_rate) + 1)
    frame_count = mend_clean_copy(video=arguments.video,
                                  clean_copy=arguments.clean_copy,
                                  out=arguments.out,
                                  box=(slice(top, top + box_height), slice(left, left + box_width)),
                                  frame_range=frame_range)
    print(f"{arguments.out}: {frame_count} frames, {len(frame_range)} with the sign mended")


if __name__ == "__main__":
    main()
