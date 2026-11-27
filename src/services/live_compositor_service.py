"""Draw a tall video's live moves: the picture comes in frame by frame from one FFmpeg, each face's talking clip (or, while
another face speaks, its listening loop) is laid in its window as `live_layout_service` says for that moment (full,
shrinking, growing, swiped to, split), and the frames
go out to another FFmpeg that encodes them. The windows move by the frame, which FFmpeg's own overlay cannot do for a
window whose size and round corners change at once."""

from __future__ import annotations

import subprocess
import tempfile
from functools import lru_cache

import cv2
import numpy as np

from models.live_plan import LivePlanSpec, ScreenSpec, WindowState
from services import live_layout_service
from services.clip_frame_service import ClipFrameStore

RAW_OPTIONS = ["-f", "rawvideo", "-pix_fmt", "bgr24"]         # how the two FFmpegs hand frames to this module


@lru_cache(maxsize=64)
def _build_mask(width: int,
                height: int,
                radius_tenths: int) -> np.ndarray:
    """Give me how much of each pixel of a `width` x `height` window shows, 0 to 1, with corners of the radius (in tenths
    of a pixel; half the shorter side makes a circle) and a soft one-pixel edge."""

    radius = min(radius_tenths / 10, width / 2, height / 2)
    x_offset = np.arange(width, dtype=np.float32)[None, :] + 0.5 - width / 2
    y_offset = np.arange(height, dtype=np.float32)[:, None] + 0.5 - height / 2
    x_excess = np.abs(x_offset) - (width / 2 - radius)         # how far past the straight part of the edge, sideways
    y_excess = np.abs(y_offset) - (height / 2 - radius)
    outside = np.hypot(np.maximum(x_excess, 0), np.maximum(y_excess, 0))
    inside = np.minimum(np.maximum(x_excess, y_excess), 0)
    distance = outside + inside - radius                       # negative inside the shape, positive outside it

    return np.clip(0.5 - distance, 0, 1)[:, :, None]


def _build_window_picture(clip_frame: np.ndarray,
                        state: WindowState,
                        size: tuple[int, int],
                        window_size: tuple[int, int]) -> np.ndarray:
    """Give me what a window shows: the middle of the face's clip, as wide and high as the window over its zoom, scaled
    to the window. The clip is laid across the screen's width; a window taller than that grows the clip until it covers
    the window's height, so a face that fills the tall screen is the face from edge to edge, its sides cut, and a face
    growing to fill it zooms smoothly. (A blurred copy above and below the square once read as a broken crop.)"""

    screen_width, screen_height = size
    window_width, window_height = window_size
    clip_height, clip_width = clip_frame.shape[:2]
    crop_width = min(state.width / state.zoom, screen_width)
    crop_height = min(state.height / state.zoom, screen_height)
    scale = max(screen_width / clip_width, crop_height / clip_height)      # screen pixels per clip pixel
    centre_x, centre_y = clip_width / 2, clip_height / 2
    half_width = min(clip_width, crop_width / scale) / 2
    half_height = min(clip_height, crop_height / scale) / 2
    left, top = max(0, round(centre_x - half_width)), max(0, round(centre_y - half_height))
    right = min(clip_width, max(left + 1, round(centre_x + half_width)))
    bottom = min(clip_height, max(top + 1, round(centre_y + half_height)))
    is_shrinking = (right - left) > window_width
    cut = clip_frame[top:bottom, left:right]

    return cv2.resize(cut, (window_width, window_height),
                      interpolation=cv2.INTER_AREA if is_shrinking else cv2.INTER_CUBIC)


def _draw_window(canvas: np.ndarray,
                 clip_frame: np.ndarray,
                 state: WindowState) -> None:
    """Draw one face's window onto `canvas`, with its round corners and its visibility."""

    screen_height, screen_width = canvas.shape[:2]
    window_width, window_height = max(1, round(state.width)), max(1, round(state.height))
    picture = _build_window_picture(clip_frame=clip_frame, state=state, size=(screen_width, screen_height),
                                  window_size=(window_width, window_height))
    left, top = round(state.left), round(state.top)
    visible_left, visible_top = max(0, left), max(0, top)
    visible_right, visible_bottom = min(screen_width, left + window_width), min(screen_height, top + window_height)
    if visible_right <= visible_left or visible_bottom <= visible_top:
        return
    picture = picture[visible_top - top:visible_bottom - top, visible_left - left:visible_right - left]
    region = canvas[visible_top:visible_bottom, visible_left:visible_right]
    has_corners = state.radius > 0.5
    if not has_corners and state.alpha >= 1.0:
        region[:] = picture

        return
    weight = state.alpha
    if has_corners:
        mask = _build_mask(width=window_width, height=window_height, radius_tenths=round(state.radius * 10))
        weight = mask[visible_top - top:visible_bottom - top, visible_left - left:visible_right - left] * state.alpha
    region[:] = (region + (picture.astype(np.float32) - region) * weight).astype(np.uint8)


def _draw_screen(base_frame: np.ndarray,
                 screen: ScreenSpec,
                 clip_frames: ClipFrameStore) -> np.ndarray:
    """Give me the picture of one screen: the video's picture with each window drawn over it."""

    canvas = base_frame.copy()
    for item in screen.item_list:
        if item.is_listening:
            clip_frame = clip_frames.read_looped_frame(clip=item.clip, seconds=item.clip_seconds)
        else:
            clip_frame = clip_frames.read_frame(clip=item.clip, seconds=item.clip_seconds)
        _draw_window(canvas=canvas, clip_frame=clip_frame, state=item.state)

    return canvas


def _draw_moved_picture(target: np.ndarray,
                 screen_picture: np.ndarray,
                 offset: tuple[int, int]) -> None:
    """Put `screen_picture` onto `target` moved by `offset` pixels; the part moved off the edge is cut away."""

    height, width = target.shape[:2]
    offset_x, offset_y = offset
    target_left, target_top = max(0, offset_x), max(0, offset_y)
    target_right, target_bottom = min(width, width + offset_x), min(height, height + offset_y)
    if target_right <= target_left or target_bottom <= target_top:
        return
    target[target_top:target_bottom, target_left:target_right] = screen_picture[
        target_top - offset_y:target_bottom - offset_y, target_left - offset_x:target_right - offset_x]


def build_frame(base_frame: np.ndarray,
                plan: LivePlanSpec,
                seconds: float,
                clip_frames: ClipFrameStore) -> np.ndarray:
    """Give me the frame the video shows `seconds` into it: `base_frame` with the live windows of that moment."""

    layout = live_layout_service.find_frame_layout(plan=plan, seconds=seconds)
    if len(layout.screen_list) == 1 and not layout.screen_list[0].item_list:
        return base_frame
    if len(layout.screen_list) == 1:
        return _draw_screen(base_frame=base_frame, screen=layout.screen_list[0], clip_frames=clip_frames)
    frame = np.zeros_like(base_frame)
    for screen in layout.screen_list:
        _draw_moved_picture(target=frame, offset=screen.offset,
                     screen_picture=_draw_screen(base_frame=base_frame, screen=screen, clip_frames=clip_frames))

    return frame


def draw_live_moves(reader_command: list[str],
                         writer_command: list[str],
                         plan: LivePlanSpec,
                         fps: float) -> int:
    """Run `reader_command` (an FFmpeg that writes the video's picture as `RAW_OPTIONS` frames to its output) and
    `writer_command` (an FFmpeg that reads such frames from its input and writes the file), put every live move of
    `plan` into the frames between them, and give me how many frames went through."""

    width, height = plan.screen
    frame_bytes = width * height * 3
    clip_frames = ClipFrameStore()
    frame_count = 0
    with tempfile.TemporaryFile() as reader_log, tempfile.TemporaryFile() as writer_log:
        reader = subprocess.Popen(reader_command, stdout=subprocess.PIPE, stderr=reader_log)
        writer = subprocess.Popen(writer_command, stdin=subprocess.PIPE, stderr=writer_log)
        try:
            while True:
                data = reader.stdout.read(frame_bytes)
                if len(data) < frame_bytes:
                    break
                base_frame = np.frombuffer(data, dtype=np.uint8).reshape(height, width, 3)
                frame = build_frame(base_frame=base_frame, plan=plan, seconds=frame_count / fps,
                                    clip_frames=clip_frames)
                writer.stdin.write(frame.tobytes())
                frame_count += 1
            writer.stdin.close()
        except BaseException:
            reader.kill()
            writer.kill()
            raise
        finally:
            clip_frames.close()
            reader.stdout.close()
            reader_code, writer_code = reader.wait(), writer.wait()
        if reader_code != 0 or writer_code != 0:
            reader_log.seek(0)
            writer_log.seek(0)
            raise RuntimeError(f"ffmpeg failed while the live moves were drawn: "
                               f"{(reader_log.read() + writer_log.read()).decode(errors='replace').strip()[:600]}")

    return frame_count
