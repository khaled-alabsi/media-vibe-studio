"""A film clip whose own picture carries empty bands at two opposite sides (an old 4:3 film saved inside a wide file) is
refused before the build, since every scene shows it with those bands beside the picture. The clips are a second of
noise written by the test."""

import tempfile
from pathlib import Path

import cv2
import numpy as np

from support import harness

from services import clip_band_service, studio_project_service

FRAME_SIZE = (320, 180)                                   # the test clips' width and height in pixels
FRAMES_PER_SECOND = 10                                    # their frame rate
BAND_PX = 40                                              # the band at each side of the banded clip, 12.5% of its width


def _write_clip(path: Path,
                side_band_px: int = 0,
                top_band_px: int = 0) -> None:
    """Write one second of grainy picture into `path`, with a flat dark band of `side_band_px` at the left and the right,
    and one of `top_band_px` at the top only."""

    width, height = FRAME_SIZE
    random = np.random.default_rng(seed=7)
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), FRAMES_PER_SECOND, FRAME_SIZE)
    for _ in range(FRAMES_PER_SECOND):
        frame = random.integers(low=40, high=220, size=(height, width, 3), dtype=np.uint8)
        frame = cv2.blur(frame, (9, 9))               # soft blobs survive the codec, where pixel noise would not
        if side_band_px:
            frame[:, :side_band_px] = 16
            frame[:, width - side_band_px:] = 16
        if top_band_px:
            frame[:top_band_px, :] = 16
        writer.write(frame)
    writer.release()


def _list_refusals(file_list: list[str],
                   resolution: tuple[int, int] = (1920, 1080),
                   tool: str = "footage_mix") -> list[str]:
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        _write_clip(path=media_dir / "old-film.mp4", side_band_px=BAND_PX)
        _write_clip(path=media_dir / "full-frame.mp4")
        _write_clip(path=media_dir / "night-sky.mp4", top_band_px=BAND_PX)
        (media_dir / "photo.jpg").write_bytes(b"not a clip")
        scene = {"id": "s01", "template": tool, "data": {"footage": [f"resource:{name}" for name in file_list]}}
        project = {"resolution": list(resolution), "scenes": [scene]}

        return studio_project_service.list_banded_clip_refusals(project=project, media_dir=media_dir)


def test_a_clip_with_bands_inside_its_own_picture_is_refused_defect():
    # The defect: two old 4:3 films saved inside wide files were shown in a wide video with a dark band of 225 px at each
    # side of the picture, through three builds, and nothing refused them.
    # The fix measures every clip a project shows and refuses one with a flat band at two opposite sides.
    refusal_list = _list_refusals(file_list=["old-film.mp4", "full-frame.mp4", "photo.jpg"])

    harness.check("the banded clip is refused, alone", len(refusal_list) == 1 and "'old-film.mp4'" in refusal_list[0],
                  str(refusal_list))
    harness.check("the refusal says where the bands are and what to do",
                  "left and right" in refusal_list[0] and "cut the bands off" in refusal_list[0], str(refusal_list))


def test_a_place_videos_film_narrower_than_the_screen_is_refused_defect():
    # The defect: a long place video played a film whose shape was narrower than the screen (71:45 in a 16:9 video), so it
    # stood between two blurred bands and its date tag stood on the band; the owner: "it look out of the image".
    # The fix: a place style's workflow sets `films_fill_the_frame`, and the build refuses a film a scene plays over the
    # whole video whose shape is not the video's.
    with tempfile.TemporaryDirectory() as folder:
        media_dir = Path(folder)
        _write_clip(path=media_dir / "wide-film.mp4")
        writer = cv2.VideoWriter(str(media_dir / "narrow-film.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), FRAMES_PER_SECOND, (284, 180))
        for _ in range(FRAMES_PER_SECOND):
            writer.write(np.full((180, 284, 3), 120, dtype=np.uint8))
        writer.release()
        scene_list = [{"id": f"s0{index}", "template": "screen_recording", "data": {"src": f"resource:{name}", "layout": "full"}}
                      for index, name in enumerate(("wide-film.mp4", "narrow-film.mp4"), start=1)]
        project = {"resolution": [1920, 1080], "playbook": "who-is", "videoStyle": "who-is-place_long_15", "scenes": scene_list}
        refusal_list = studio_project_service.list_banded_clip_refusals(project=project, media_dir=media_dir)
        harness.check("the narrow film is refused, alone, with its scene and what to do",
                      len(refusal_list) == 1 and "'narrow-film.mp4'" in refusal_list[0] and "'s02'" in refusal_list[0]
                      and "cut a copy" in refusal_list[0], str(refusal_list))
        cropped_scene = {**scene_list[1], "data": {**scene_list[1]["data"], "crop": {"x": 0, "y": 0.0563, "width": 1, "height": 0.8875}}}
        harness.check("the same film cropped to the video's shape passes",
                      studio_project_service.list_banded_clip_refusals(project={**project, "scenes": [cropped_scene]},
                                                                       media_dir=media_dir) == [], "")
        harness.check("a project of no style may show a narrower recording whole",
                      studio_project_service.list_banded_clip_refusals(project={**project, "playbook": "", "videoStyle": ""},
                                                                       media_dir=media_dir) == [], "")


def test_a_dark_flat_part_at_one_side_only_is_part_of_the_picture():
    refusal_list = _list_refusals(file_list=["night-sky.mp4", "full-frame.mp4"])

    harness.check("a clip that is flat and dark at its top only is not refused", refusal_list == [], str(refusal_list))


def test_bands_a_tall_frame_cuts_off_and_a_game_tools_recording_are_left_alone():
    tall_list = _list_refusals(file_list=["old-film.mp4"], resolution=(1080, 1920))
    harness.check("a tall video shows the middle of a wide clip, so its side bands never show", tall_list == [],
                  str(tall_list))
    game_list = _list_refusals(file_list=["old-film.mp4"], tool="screen_recording")
    harness.check("a game tool cuts its own area out of a recording", game_list == [], str(game_list))


def test_a_clip_that_is_not_there_is_left_to_the_check_that_names_missing_files():
    refusal_list = clip_band_service.list_refusals(used_file_list=["gone.mp4"], media_dir=Path("/nonexistent-folder"),
                                                   frame_aspect=16 / 9)

    harness.check("a missing clip has no bands to measure", refusal_list == [], str(refusal_list))
