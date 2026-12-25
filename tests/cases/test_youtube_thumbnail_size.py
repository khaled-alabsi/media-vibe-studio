"""A thumbnail over YouTube's 2 MB goes up as a smaller copy, and every other one as it is."""

import importlib.util
import io
import os
import tempfile
from pathlib import Path
from types import ModuleType

from PIL import Image

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "youtube_upload.py"
YOUTUBE_LIMIT_BYTES = 2_097_152      # 2 MB, YouTube's documented limit for thumbnails.set


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("youtube_upload_thumbnail_under_test", SCRIPT_PATH)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)

    return script


def _save_noise_picture(size: tuple[int, int]) -> Path:
    """A picture of random points: a PNG of it is about as large as its raw points."""

    path = Path(tempfile.mkdtemp()) / "cover.png"
    noise_bytes = os.urandom(size[0] * size[1] * 3)
    Image.frombytes(mode="RGB", size=size, data=noise_bytes).save(path)

    return path


def test_a_tall_cover_over_two_megabytes_was_refused_by_youtube_defect():
    # Defect: ten songs' covers were PNG files over 2 MB, which YouTube refuses, so their Shorts would have kept a random frame as thumbnail.
    # Fix: such a picture goes up as a JPG of the same width and height, under the limit; the file itself stays as it is.
    path = _save_noise_picture(size=(1080, 1920))
    bytes_before = path.read_bytes()
    harness.check("the picture is over the limit", len(bytes_before) > YOUTUBE_LIMIT_BYTES)

    picture_bytes, picture_type = _load_script().read_thumbnail(image=path)

    harness.check("the copy is under the limit", len(picture_bytes) < YOUTUBE_LIMIT_BYTES, str(len(picture_bytes)))
    harness.check("it is named as a JPG", picture_type == "image/jpeg", picture_type)
    copy = Image.open(io.BytesIO(picture_bytes))
    harness.check("it is a JPG of the same size", (copy.format, copy.size) == ("JPEG", (1080, 1920)), f"{copy.format} {copy.size}")
    harness.check("the file is untouched", path.read_bytes() == bytes_before)


def test_a_picture_under_the_limit_goes_up_as_it_is():
    path = _save_noise_picture(size=(100, 100))

    picture_bytes, picture_type = _load_script().read_thumbnail(image=path)

    harness.check("the same bytes", picture_bytes == path.read_bytes())
    harness.check("named as a PNG", picture_type == "image/png", picture_type)
