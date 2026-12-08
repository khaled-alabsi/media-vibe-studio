"""The crop-and-paste-back way of making a face talk. FlashHead sees a face best when the head fills about 60% of its
512 by 512 picture; a face picture shows head and shoulders and more, so a face that carries a crop box
(`FaceCropSpec`, in its credits) is cut to that square, FlashHead makes the square talk, and each talking frame is pasted
back into the whole picture through a soft ellipse round the head. Everything outside the ellipse stays the picture's
own sharp pixels. No face restorer is used. The way was chosen from the experiment in
`temp/recording-concept/avatar-talk/quality/results.md` (the "5+2" clip)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import cv2
import numpy as np

from models.face_crop_errors import FaceCropError
from models.face_crop_spec import FaceCropSpec

FLASHHEAD_SIDE = 512                                          # FlashHead's picture and frame: the Apple port takes 384 or 512, and 512 is its most (quality/results.md, "resolution")
FEATHER_SIGMA = 22                                            # how soft the ellipse's edge is, in the face picture's pixels: `post_process.py` of the same experiment
CRF = "18"                                                    # the quality of the written clip, as every clip of the program
FFMPEG_TIMEOUT_S = 600                                        # the wait for the encoder to finish a clip of a few seconds


def _read_picture(picture_path: Path) -> np.ndarray:
    picture = cv2.imread(str(picture_path), cv2.IMREAD_COLOR)
    if picture is None:
        raise FaceCropError(f"the face picture {picture_path} cannot be read")

    return picture


def _check_box_inside(picture_shape: tuple[int, ...],
                      face_crop: FaceCropSpec) -> None:
    height, width = picture_shape[:2]
    is_inside = (face_crop.side > 0 and face_crop.left >= 0 and face_crop.top >= 0
                 and face_crop.left + face_crop.side <= width and face_crop.top + face_crop.side <= height)
    if not is_inside:
        raise FaceCropError(f"the crop box (left {face_crop.left}, top {face_crop.top}, side {face_crop.side}) is not "
                            f"inside the face picture, which is {width} by {height} pixels")


def _write_clip(frame_iterator,
                width: int,
                height: int,
                fps: float,
                clip_path: Path) -> int:
    """Write the frames (BGR pictures of `width` by `height`) as a silent H.264 clip into `clip_path`, through one FFmpeg;
    give me how many frames it took. FFmpeg is given RGB pictures: it makes the blue of a BGR picture about 1.7 levels
    darker in the clip."""

    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
               "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", CRF, "-pix_fmt", "yuv420p", str(clip_path)]
    writer = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    frame_count = 0
    try:
        for frame in frame_iterator:
            writer.stdin.write(cv2.cvtColor(src=frame, code=cv2.COLOR_BGR2RGB).tobytes())
            frame_count += 1
        writer.stdin.close()
        error_text = writer.stderr.read().decode(errors="replace").strip()
    except BaseException:
        writer.kill()
        raise
    finally:
        writer.stderr.close()
        return_code = writer.wait(timeout=FFMPEG_TIMEOUT_S)
    if return_code != 0:
        raise FaceCropError(f"ffmpeg could not write the clip {clip_path.name}: {error_text[:600]}")

    return frame_count


def _read_frames(capture: cv2.VideoCapture):
    while True:
        is_read, frame = capture.read()
        if not is_read:
            return
        yield frame


def read_face_crop(credit: dict) -> FaceCropSpec | None:
    """Give me the crop box a face's credits entry carries under `crop`; none for a face whose entry has none."""

    crop_dict = credit.get("crop")
    if not crop_dict:
        return None

    return FaceCropSpec(**crop_dict)


def build_face_square(picture: np.ndarray,
                    face_crop: FaceCropSpec) -> np.ndarray:
    """Give me the square of the picture the crop box names, as the 512 by 512 picture FlashHead is fed. FaceCropError
    naming the box when it is not inside the picture."""

    _check_box_inside(picture_shape=picture.shape, face_crop=face_crop)
    square = picture[face_crop.top:face_crop.top + face_crop.side, face_crop.left:face_crop.left + face_crop.side]
    interpolation = cv2.INTER_AREA if face_crop.side > FLASHHEAD_SIDE else cv2.INTER_CUBIC

    return cv2.resize(src=square, dsize=(FLASHHEAD_SIDE, FLASHHEAD_SIDE), interpolation=interpolation)


def write_face_square(picture_path: Path,
                      face_crop: FaceCropSpec,
                      square_path: Path) -> None:
    """Write the 512 by 512 square of the picture at `picture_path` that the crop box names into `square_path`."""

    square = build_face_square(picture=_read_picture(picture_path=picture_path), face_crop=face_crop)
    cv2.imwrite(str(square_path), square)


def build_head_mask(picture_shape: tuple[int, ...],
                    face_crop: FaceCropSpec) -> np.ndarray:
    """Give me, for every pixel of the picture, how much of the talking frame shows there (0 to 1, shape height by width
    by 1): a soft ellipse round the head, and nothing outside the crop box."""

    height, width = picture_shape[:2]
    ellipse_mask = np.zeros(shape=(height, width), dtype=np.float32)
    cv2.ellipse(img=ellipse_mask, center=(face_crop.head_center_x, face_crop.head_center_y),
                axes=(face_crop.head_radius_x, face_crop.head_radius_y), angle=0, startAngle=0, endAngle=360,
                color=1.0, thickness=-1)
    soft_mask = cv2.GaussianBlur(src=ellipse_mask, ksize=(0, 0), sigmaX=FEATHER_SIGMA)
    box_mask = np.zeros(shape=(height, width), dtype=np.float32)
    box_mask[face_crop.top:face_crop.top + face_crop.side, face_crop.left:face_crop.left + face_crop.side] = 1.0

    return (soft_mask * box_mask)[:, :, None]


def build_pasted_frame(frame: np.ndarray,
                     picture: np.ndarray,
                     head_mask: np.ndarray,
                     face_crop: FaceCropSpec) -> np.ndarray:
    """Give me the picture with the head showing the talking `frame` (FlashHead's square, any size): the frame is made as
    big as the crop box and blended in through `head_mask`; every pixel outside the box is the picture's own."""

    box_rows = slice(face_crop.top, face_crop.top + face_crop.side)
    box_columns = slice(face_crop.left, face_crop.left + face_crop.side)
    interpolation = cv2.INTER_AREA if face_crop.side < frame.shape[0] else cv2.INTER_CUBIC
    frame_in_box = cv2.resize(src=frame.astype(np.float32), dsize=(face_crop.side, face_crop.side),
                              interpolation=interpolation)
    picture_in_box = picture[box_rows, box_columns].astype(np.float32)
    mask_in_box = head_mask[box_rows, box_columns]
    kept_part = picture_in_box * (1 - mask_in_box)                # the picture, where the ellipse is not
    shown_part = frame_in_box * mask_in_box                       # the talking frame, where it is
    pasted = picture.copy()
    pasted[box_rows, box_columns] = np.rint(np.clip(kept_part + shown_part, 0, 255)).astype(np.uint8)

    return pasted


def write_pasted_clip(flashhead_clip_path: Path,
                    picture_path: Path,
                    face_crop: FaceCropSpec,
                    clip_path: Path) -> int:
    """Write into `clip_path` the silent clip of FlashHead's square at `flashhead_clip_path` pasted frame by frame into
    the picture at `picture_path`, as big as the picture; the file is there whole or not at all. Give me how many frames
    it holds. FaceCropError naming what cannot be read or written."""

    picture = _read_picture(picture_path=picture_path)
    _check_box_inside(picture_shape=picture.shape, face_crop=face_crop)
    head_mask = build_head_mask(picture_shape=picture.shape, face_crop=face_crop)
    capture = cv2.VideoCapture(str(flashhead_clip_path))
    if not capture.isOpened():
        raise FaceCropError(f"the clip {flashhead_clip_path} cannot be read")
    fps = capture.get(cv2.CAP_PROP_FPS)
    pasted_frame_iterator = (build_pasted_frame(frame=frame, picture=picture, head_mask=head_mask, face_crop=face_crop)
                             for frame in _read_frames(capture=capture))
    part_path = clip_path.with_name(f"{clip_path.stem}.part.mp4")
    try:
        frame_count = _write_clip(frame_iterator=pasted_frame_iterator, width=picture.shape[1], height=picture.shape[0],
                                  fps=fps, clip_path=part_path)
        if frame_count == 0:
            raise FaceCropError(f"the clip {flashhead_clip_path} has no frame")
        os.replace(part_path, clip_path)
    finally:
        capture.release()
        part_path.unlink(missing_ok=True)

    return frame_count
