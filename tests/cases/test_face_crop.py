"""A face of the library can carry a crop box: FlashHead is fed the square of the picture where the head fills about 60%
of the width, and each talking frame is pasted back into the whole picture through a soft ellipse round the head. The
face model is faked: no test loads it. The owner chose this way ("5+2") over the plain face picture for sharper eyes,
lips and beard, with no face restorer."""

import contextlib
import hashlib
import io
import json
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
import soundfile

from support import harness
from support import model_server_fakes

from models.face_crop_errors import FaceCropError
from models.face_crop_spec import FaceCropSpec
from services import face_crop_service
from services import presenter_service

PICTURE_SIDE = 1024                                           # the klein pictures the faces are drawn at
CROP = FaceCropSpec(left=128, top=15, side=760, head_center_x=508, head_center_y=392, head_radius_x=240,
                    head_radius_y=365)                        # the numbers of the owner's chosen clip
CROP_CREDIT = {"left": 128, "top": 15, "side": 760, "head_center_x": 508, "head_center_y": 392,
               "head_radius_x": 240, "head_radius_y": 365}
BACKGROUND = (40, 40, 40)                                     # BGR: the picture outside the head
HEAD_COLOUR = (200, 120, 60)                                  # BGR: the picture's head, the crop's middle
FRAME_COLOUR = (0, 255, 0)                                    # BGR: a talking frame, all green


def _build_picture() -> np.ndarray:
    """A 1024 picture: dark everywhere, a blue-ish square on the head's ellipse, and a red mark at the crop's corner."""

    picture = np.full(shape=(PICTURE_SIDE, PICTURE_SIDE, 3), fill_value=BACKGROUND, dtype=np.uint8)
    picture[300:480, 450:560] = HEAD_COLOUR
    picture[CROP.top:CROP.top + 10, CROP.left:CROP.left + 10] = (0, 0, 255)

    return picture


def _write_faces(faces_dir: Path,
                 name: str,
                 credit: dict) -> Path:
    """A faces folder whose `local/` holds the face `name` with the credits entry `credit`."""

    local_dir = faces_dir / presenter_service.LOCAL_FACES_FOLDER
    local_dir.mkdir(parents=True)
    face_path = local_dir / f"{name}.png"
    cv2.imwrite(str(face_path), _build_picture())
    (faces_dir / "credits.json").write_text("{}", encoding="utf-8")
    (local_dir / "credits.json").write_text(json.dumps({f"{name}.png": credit}), encoding="utf-8")

    return face_path


def _make_green_clip(output_path: Path) -> None:
    """Plays FlashHead: a green 64 by 64 square for one second at 25 frames a second."""

    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x00FF00:s=64x64:r=25:d=1.0",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(output_path)], check=True)


@contextlib.contextmanager
def _serving_faces_dir(faces_dir: Path):
    previous_dir, presenter_service.FACES_DIR = presenter_service.FACES_DIR, faces_dir
    try:
        yield
    finally:
        presenter_service.FACES_DIR = previous_dir


def test_a_crop_box_is_read_from_the_credits_and_a_face_without_one_has_none():
    harness.check("a credits entry with no crop gives none", face_crop_service.read_face_crop(credit={"fits": "x"}) is None, "")
    harness.check("a credits entry with a crop gives its box and ellipse",
                  face_crop_service.read_face_crop(credit={"crop": CROP_CREDIT}) == CROP, "")
    root = Path(tempfile.mkdtemp())
    face_path = _write_faces(faces_dir=root, name="presenter-close", credit={"crop": CROP_CREDIT})
    with _serving_faces_dir(root):
        harness.check("a face of the local folder is a face of the library",
                      "presenter-close" in presenter_service.list_face_names(), str(presenter_service.list_face_names()))
        harness.check("a face is found in the local folder", presenter_service.find_face("presenter-close") == face_path, "")
        harness.check("the face's crop box is found from its picture",
                      presenter_service.find_face_crop(face_path=face_path) == CROP, "")
        harness.check("a photo given by its path has no crop box",
                      presenter_service.find_face_crop(face_path=root / "elsewhere" / "presenter-close.png") is None, "")
    man = presenter_service.find_face("man")
    harness.check("a face of the library with no crop box has none", presenter_service.find_face_crop(face_path=man) is None, "")


def test_the_face_square_is_the_crop_box_of_the_picture_at_512():
    square = face_crop_service.build_face_square(picture=_build_picture(), face_crop=CROP)
    harness.check("the square is 512 by 512", square.shape == (512, 512, 3), str(square.shape))
    harness.check("the crop's corner mark is at the square's corner", tuple(square[2, 2]) == (0, 0, 255), str(square[2, 2]))
    harness.check("the picture outside the box is not in the square", tuple(square[500, 500]) == BACKGROUND, str(square[500, 500]))
    # the head block (rows 300-480, columns 450-560 of the picture) lies at rows 192-313, columns 217-291 of the square
    harness.check("the head block is where the crop box puts it", tuple(square[250, 250]) == HEAD_COLOUR, str(square[250, 250]))
    outside = FaceCropSpec(left=900, top=15, side=760, head_center_x=508, head_center_y=392, head_radius_x=240,
                           head_radius_y=365)
    try:
        face_crop_service.build_face_square(picture=_build_picture(), face_crop=outside)
        refusal = ""
    except FaceCropError as refused:
        refusal = str(refused)
    harness.check("a box that leaves the picture is refused by name", "900" in refusal and "1024" in refusal, refusal)


def test_the_head_mask_is_a_soft_ellipse_inside_the_crop_box():
    mask = face_crop_service.build_head_mask(picture_shape=(PICTURE_SIDE, PICTURE_SIDE, 3), face_crop=CROP)
    harness.check("the mask has the picture's size and one channel", mask.shape == (PICTURE_SIDE, PICTURE_SIDE, 1), str(mask.shape))
    harness.check("the head's centre is fully taken from the frame", float(mask[392, 508, 0]) > 0.999, str(mask[392, 508, 0]))
    harness.check("the crop's corner, outside the ellipse, is fully the picture", float(mask[20, 135, 0]) < 0.001, str(mask[20, 135, 0]))
    harness.check("nothing outside the box is taken from the frame", float(mask[:, :CROP.left].max()) == 0.0
                  and float(mask[:CROP.top].max()) == 0.0, "")
    edge_value = float(mask[392, 508 + CROP.head_radius_x, 0])
    harness.check("the ellipse's edge is soft, between 0 and 1", 0.2 < edge_value < 0.8, str(edge_value))


def test_a_pasted_frame_has_the_pictures_size_and_changes_only_the_head():
    picture = _build_picture()
    head_mask = face_crop_service.build_head_mask(picture_shape=picture.shape, face_crop=CROP)
    frame = np.full(shape=(512, 512, 3), fill_value=FRAME_COLOUR, dtype=np.uint8)
    pasted = face_crop_service.build_pasted_frame(frame=frame, picture=picture, head_mask=head_mask, face_crop=CROP)
    harness.check("the pasted frame is as big as the picture, not as big as FlashHead's frame",
                  pasted.shape == picture.shape and pasted.dtype == np.uint8, str(pasted.shape))
    harness.check("the head's centre shows the talking frame", tuple(pasted[392, 508]) == FRAME_COLOUR, str(pasted[392, 508]))
    harness.check("the crop's corner, outside the ellipse, is the picture", tuple(pasted[20, 135]) == (0, 0, 255),
                  str(pasted[20, 135]))
    outside = np.ones(shape=picture.shape[:2], dtype=bool)
    outside[CROP.top:CROP.top + CROP.side, CROP.left:CROP.left + CROP.side] = False
    harness.check("every pixel outside the crop box is the picture's own", bool((pasted[outside] == picture[outside]).all()), "")
    harness.check("the picture handed in is not changed", bool((picture == _build_picture()).all()), "")


def test_the_clip_cache_key_holds_the_crop_box_and_the_picture():
    root = Path(tempfile.mkdtemp())
    audio = root / "03_audio" / "s01-a" / "scene.wav"
    audio.parent.mkdir(parents=True)
    soundfile.write(audio, np.zeros(24000, dtype=np.float32), 24000)
    moved_credit = dict(CROP_CREDIT, left=140)
    face_dir = Path(tempfile.mkdtemp())
    face_path = _write_faces(faces_dir=face_dir, name="presenter-close", credit={"crop": CROP_CREDIT})
    cache_dir = root / "presenter"
    with _serving_faces_dir(face_dir):
        path = presenter_service.find_scene_clip_path(face_path=face_path, audio_path=audio, cache_dir=cache_dir)
        (face_dir / presenter_service.LOCAL_FACES_FOLDER / "credits.json").write_text(
            json.dumps({"presenter-close.png": {"crop": moved_credit}}), encoding="utf-8")
        moved_path = presenter_service.find_scene_clip_path(face_path=face_path, audio_path=audio, cache_dir=cache_dir)
        (face_dir / presenter_service.LOCAL_FACES_FOLDER / "credits.json").write_text(
            json.dumps({"presenter-close.png": {"fits": "no crop any more"}}), encoding="utf-8")
        plain_path = presenter_service.find_scene_clip_path(face_path=face_path, audio_path=audio, cache_dir=cache_dir)
        cv2.imwrite(str(face_path), np.full(shape=(PICTURE_SIDE, PICTURE_SIDE, 3), fill_value=90, dtype=np.uint8))
        (face_dir / presenter_service.LOCAL_FACES_FOLDER / "credits.json").write_text(
            json.dumps({"presenter-close.png": {"crop": CROP_CREDIT}}), encoding="utf-8")
        other_picture_path = presenter_service.find_scene_clip_path(face_path=face_path, audio_path=audio, cache_dir=cache_dir)
    harness.check("moving the crop box makes another clip", path != moved_path, f"{path.name} {moved_path.name}")
    harness.check("dropping the crop box makes another clip", path != plain_path and moved_path != plain_path, plain_path.name)
    harness.check("another picture under the same box makes another clip", path != other_picture_path, other_picture_path.name)
    man = presenter_service.find_face("man")
    plain_fingerprint = hashlib.sha256(man.read_bytes() + audio.read_bytes()).hexdigest()[:20]
    harness.check("a face with no crop box keeps the clip name it always had",
                  presenter_service.find_scene_clip_path(face_path=man, audio_path=audio, cache_dir=cache_dir).name
                  == f"s01-a-{plain_fingerprint}.mp4", "")


def test_a_pasted_clip_keeps_the_colours_of_the_picture_outside_the_head_defect():
    # Defect: the pasted clip came out about 1.7 levels darker in blue than the picture it keeps outside the head, so the
    # frame no longer matched the experiment's clip. Fix: the frames go to FFmpeg as RGB pictures, which it converts
    # without the shift it makes on BGR ones.
    root = Path(tempfile.mkdtemp())
    picture = np.full(shape=(PICTURE_SIDE, PICTURE_SIDE, 3), fill_value=(120, 60, 200), dtype=np.uint8)
    picture_path = root / "face.png"
    cv2.imwrite(str(picture_path), picture)
    flashhead_clip_path = root / "flashhead.mp4"
    _make_green_clip(output_path=flashhead_clip_path)
    clip_path = root / "clip.mp4"
    frame_count = face_crop_service.write_pasted_clip(flashhead_clip_path=flashhead_clip_path, picture_path=picture_path,
                                                      face_crop=CROP, clip_path=clip_path)
    capture = cv2.VideoCapture(str(clip_path))
    is_read, frame = capture.read()
    capture.release()
    harness.check("the clip has the 25 frames of FlashHead's clip", frame_count == 25, str(frame_count))
    outside_pixel = frame[900, 900].astype(int)
    harness.check("a pixel outside the head keeps the picture's colour within one level",
                  bool((np.abs(outside_pixel - np.array([120, 60, 200])) <= 1).all()), str(outside_pixel))


def test_a_face_with_a_crop_box_makes_a_clip_of_its_pictures_size_through_the_server():
    root = Path(tempfile.mkdtemp())
    audio = root / "03_audio" / "s02-b" / "scene.wav"
    audio.parent.mkdir(parents=True)
    soundfile.write(audio, np.zeros(24000, dtype=np.float32), 24000)
    face_dir = Path(tempfile.mkdtemp())
    face_path = _write_faces(faces_dir=face_dir, name="presenter-close", credit={"crop": CROP_CREDIT})
    served = []

    def maker(served_face_path, audio_path, output_path):
        served.append(cv2.imread(str(served_face_path)).shape)
        _make_green_clip(output_path=output_path)

    with _serving_faces_dir(face_dir), contextlib.redirect_stdout(io.StringIO()) as printed:
        with model_server_fakes.serving_presenter(maker):
            clip = presenter_service.build_scene_clip(face_path=face_path, audio_path=audio, cache_dir=root / "presenter")
            again = presenter_service.build_scene_clip(face_path=face_path, audio_path=audio, cache_dir=root / "presenter")
    harness.check("the server was given the 512 square, not the whole picture", served == [(512, 512, 3)], str(served))
    harness.check("the clip is made once and kept", clip == again and len(served) == 1, str(served))
    capture = cv2.VideoCapture(str(clip))
    is_read, first_frame = capture.read()
    capture.release()
    harness.check("the clip kept is as big as the picture", is_read and first_frame.shape == (PICTURE_SIDE, PICTURE_SIDE, 3),
                  str(first_frame.shape if is_read else "unreadable"))
    harness.check("the head shows the talking frame and the rest the picture",
                  int(first_frame[392, 508, 1]) > 200 and abs(int(first_frame[900, 900, 0]) - BACKGROUND[0]) < 6,
                  f"{first_frame[392, 508]} {first_frame[900, 900]}")
    harness.check("the run prints the FlashHead seconds and the paste-back seconds",
                  "FlashHead" in printed.getvalue() and "pasted back" in printed.getvalue(), printed.getvalue())
