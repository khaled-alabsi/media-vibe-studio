"""The frames of talking clips, read in the order a video plays them."""

from __future__ import annotations

import cv2
import numpy as np

SEEK_AHEAD_FRAMES = 4                                         # a clip is read on from where it is when the next frame is this near


class ClipFrameStore:
    """The frames of the talking clips, each read in order as the video plays and the last one kept; and the listening
    clips, each read whole once and played as a loop."""

    def __init__(self) -> None:
        self._capture_dict: dict[str, cv2.VideoCapture] = {}
        self._last_dict: dict[str, tuple[int, np.ndarray]] = {}
        self._loop_dict: dict[str, tuple[float, list[np.ndarray]]] = {}   # a loop's clip is read whole, once

    def read_frame(self,
                   clip: str,
                   seconds: float) -> np.ndarray:
        """Give me the frame of `clip` that shows `seconds` into it; the clip's last frame when it is shorter."""

        capture = self._capture_dict.get(clip)
        if capture is None:
            capture = cv2.VideoCapture(clip)
            if not capture.isOpened():
                raise RuntimeError(f"the talking clip {clip} cannot be opened")
            self._capture_dict[clip] = capture
        count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        wanted = min(max(0, int(seconds * capture.get(cv2.CAP_PROP_FPS))), count - 1)
        last_index, last_frame = self._last_dict.get(clip, (-1, None))
        if wanted == last_index:
            return last_frame
        if not last_index < wanted <= last_index + SEEK_AHEAD_FRAMES:
            capture.set(cv2.CAP_PROP_POS_FRAMES, wanted)
            last_index = wanted - 1
        frame = last_frame
        for index in range(last_index + 1, wanted + 1):
            is_read, frame = capture.read()
            if not is_read:
                raise RuntimeError(f"frame {index} of the talking clip {clip} cannot be read")
        self._last_dict[clip] = (wanted, frame)

        return frame

    def _read_all_frames(self,
                         clip: str) -> tuple[float, list[np.ndarray]]:
        """Give me the frame rate of the short clip `clip` and every one of its frames."""

        capture = cv2.VideoCapture(clip)
        if not capture.isOpened():
            raise RuntimeError(f"the listening clip {clip} cannot be opened")
        fps = capture.get(cv2.CAP_PROP_FPS)
        frame_list = []
        while True:
            is_read, frame = capture.read()
            if not is_read:
                break
            frame_list.append(frame)
        capture.release()
        if not frame_list:
            raise RuntimeError(f"the listening clip {clip} has no frame")

        return fps, frame_list

    def read_looped_frame(self,
                          clip: str,
                          seconds: float) -> np.ndarray:
        """Give me the frame `seconds` into a loop made of the short clip `clip` played forward and then backward, again
        and again: its first frame at 0, its last one half a round later."""

        if clip not in self._loop_dict:
            self._loop_dict[clip] = self._read_all_frames(clip)
        fps, frame_list = self._loop_dict[clip]
        count = len(frame_list)
        if count == 1:
            return frame_list[0]
        round_frames = 2 * (count - 1)                          # forward over every frame, back to the first
        index = int(max(0.0, seconds) * fps) % round_frames
        if index >= count:
            index = round_frames - index

        return frame_list[index]

    def close(self) -> None:
        """Let go of every clip that was opened."""

        for capture in self._capture_dict.values():
            capture.release()
        self._loop_dict.clear()
