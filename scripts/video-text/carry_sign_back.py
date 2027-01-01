"""Give a sign in a video its own letters back where a subtitle had covered it.

replace_drawn_text.py paints what an old subtitle hid while the camera moved, and the picture model cannot paint letters: a sign behind the subtitle
comes out as broken shapes. This tool takes the sign from a later moment, when no word covers it any more, moves it as the camera moved and lays it only
where the subtitle had been. Afterwards, draw every language again on the mended clean copy.

  python carry_sign_back.py <video.mp4> <clean.mkv> <mended.mkv> --corners <x> <y> <x> <y> <x> <y> ... --from <second> --to <second>
The corners go round the sign in the frame at --to, where it must be free of words. Leave out what stands nearer or farther than the sign (a rail
above it): it moves another way, and would be torn. All frames from --from to --to must be one shot.
A plain wall gives nothing to follow. Where something that passed behind the words was kept on it, use --plain: the place inside the corners is painted
from the wall around it in every frame from --from to --to, and nothing is carried.
With --free-at-start the sign is free at --from instead, and is carried forward; the corners then go round it in that frame.
Look at the mended copy, then put it in the place of the clean copy.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np

import replace_drawn_text

CHANGE_OF_A_WORD = 8            # colour steps between the video and its clean copy; less is the compression
ROOM_AROUND_A_WORD = 9          # pixels, for the soft edge of its shadow
ROOM_AROUND_THE_SIGN = 200      # pixels that are looked at beside the sign, to follow the camera
SMALLEST_AGREED_SHARE = 0.3     # of the followed points that must move alike
PAINT_RADIUS = 5                # pixels around a plain place that its paint is taken from


def find_word_area(frame: np.ndarray, clean: np.ndarray) -> np.ndarray:
    """Give me the pixels that a word had covered."""

    is_changed = cv2.absdiff(frame, clean).max(axis=2) > CHANGE_OF_A_WORD

    return cv2.dilate(is_changed.astype(np.uint8), np.ones((ROOM_AROUND_A_WORD, ROOM_AROUND_A_WORD), np.uint8)).astype(bool)


def find_sign_area(corner_array: np.ndarray, height: int, width: int) -> np.ndarray:
    """Give me the pixels inside the sign's corners."""

    area = np.zeros((height, width), np.uint8)
    cv2.fillPoly(area, [corner_array.astype(np.int32)], 1)

    return area.astype(bool)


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
               is_sign: np.ndarray,
               is_free_at_start: bool = False) -> list[np.ndarray]:
    """Give me all pictures with the sign of the last one, or of the first one, laid where words had covered it."""

    # 0. A sign that is free at the start is carried the same way, with the pictures in the other order.
    if is_free_at_start:
        return carry_sign(clean_list=clean_list[::-1], word_area_list=word_area_list[::-1], is_sign=is_sign)[::-1]

    # 1. Take the sign and the clear points around it from the last picture.
    sign_picture, last_word_area = clean_list[-1], word_area_list[-1]
    if last_word_area[is_sign].any():
        raise SystemExit("a word covers the sign at the chosen moment: choose a later --to or closer corners")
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


def paint_plain_place(clean_list: list[np.ndarray], is_place: np.ndarray) -> list[np.ndarray]:
    """Give me all pictures with a place on a plain wall painted from the wall around it."""

    return [cv2.inpaint(clean, is_place.astype(np.uint8), PAINT_RADIUS, cv2.INPAINT_NS) for clean in clean_list]


def mend_clean_copy(video: Path,
                    clean_copy: Path,
                    out: Path,
                    corner_array: np.ndarray,
                    frame_range: range,
                    is_free_at_start: bool,
                    is_plain: bool) -> int:
    """Write the clean copy again with the sign mended, and give me the number of its frames."""

    width, height, frame_rate = replace_drawn_text.read_video_shape(video)
    left, top = np.maximum(corner_array.min(axis=0) - ROOM_AROUND_THE_SIGN, 0)
    right, bottom = np.minimum(corner_array.max(axis=0) + ROOM_AROUND_THE_SIGN, (width, height))
    region = (slice(top, bottom), slice(left, right))
    is_sign = find_sign_area(corner_array=corner_array, height=height, width=width)[region]

    # 1. Read the pictures around the sign, and mend them.
    clean_list, word_area_list = [], []
    exact_picture = f"scale={replace_drawn_text.EXACT_COLOURS},format=bgr24"        # as the clean copy was read, or bright letters look changed
    stream = replace_drawn_text.open_frame_stream(video=video, picture_filter=exact_picture, first_second=0.0, length=None)
    for number, clean in enumerate(replace_drawn_text.read_clean_copy(clean_copy=clean_copy, width=width, height=height)):
        frame = replace_drawn_text.read_frame(stream=stream, width=width, height=height)
        if number in frame_range:
            clean_list.append(clean[region].copy())
            word_area_list.append(find_word_area(frame=frame[region], clean=clean[region]))
    stream.wait()
    if len(clean_list) != len(frame_range):
        raise SystemExit("the video ends before --to")
    if is_plain:
        carried_list = paint_plain_place(clean_list=clean_list, is_place=is_sign)
    else:
        carried_list = carry_sign(clean_list=clean_list,
                                  word_area_list=word_area_list,
                                  is_sign=is_sign,
                                  is_free_at_start=is_free_at_start)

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
    parser.add_argument("--corners", type=int, nargs="+", required=True, help="x y x y x y ..., three corners or more, in order round the sign")
    parser.add_argument("--from", dest="first_second", type=float, required=True)
    parser.add_argument("--to", dest="last_second", type=float, required=True)
    parser.add_argument("--free-at-start", action="store_true", help="the sign is free of words at --from, not at --to")
    parser.add_argument("--plain", action="store_true", help="paint the place from the plain wall around it, and carry nothing")
    arguments = parser.parse_args()
    if arguments.out.resolve() == arguments.clean_copy.resolve():
        raise SystemExit("write the mended copy to another file, and look at it before it takes the clean copy's place")
    if len(arguments.corners) < 6 or len(arguments.corners) % 2:
        raise SystemExit("--corners takes an x and a y for each corner, and at least three corners")

    _, _, frame_rate = replace_drawn_text.read_video_shape(arguments.video)
    frame_range = range(round(arguments.first_second * frame_rate), round(arguments.last_second * frame_rate) + 1)
    frame_count = mend_clean_copy(video=arguments.video,
                                  clean_copy=arguments.clean_copy,
                                  out=arguments.out,
                                  corner_array=np.array(arguments.corners).reshape(-1, 2),
                                  frame_range=frame_range,
                                  is_free_at_start=arguments.free_at_start,
                                  is_plain=arguments.plain)
    print(f"{arguments.out}: {frame_count} frames, {len(frame_range)} with the sign mended")


if __name__ == "__main__":
    main()
