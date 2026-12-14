"""A Studio project's kept pictures (`media/`) are copied into the run folder a build makes (`resources/`), where the scenes'
checks and the renderer read them. A picture the owner replaces under the same name is taken again by the next build; an
unchanged one is not copied again."""

import os
import tempfile
from pathlib import Path

from support import harness

from models import request_sections
from services import studio_project_service


def _make_project_and_run() -> tuple[Path, Path]:
    """Give me a project's media folder holding one picture, and the run folder of an earlier build that copied it."""

    root = Path(tempfile.mkdtemp())
    media_dir = root / "project" / "media"
    media_dir.mkdir(parents=True)
    (media_dir / "dive-region.jpg").write_bytes(b"old picture, 3000 px")
    output_root = root / "full" / "video-1"
    studio_project_service.copy_project_media(media_dir=media_dir, output_root=output_root)

    return media_dir, output_root


def test_a_picture_replaced_under_the_same_name_is_taken_again_by_the_next_build_defect():
    # Defect: the owner made a project's picture again at 4000 px under the same file name, built again, and the build drew
    # the old 3000 px copy, since a file whose name the run's copy already held was never copied again.
    # Fix: a file is copied again when its size or its modification time differs from the copy's.
    media_dir, output_root = _make_project_and_run()
    source = media_dir / "dive-region.jpg"
    source.write_bytes(b"new picture, made again at 4000 px")
    later = source.stat().st_mtime + 60
    os.utime(source, (later, later))

    copied = studio_project_service.copy_project_media(media_dir=media_dir, output_root=output_root)

    copy = output_root / request_sections.RUN_RESOURCES_DIR / "dive-region.jpg"
    harness.check("the replaced picture is copied again", copied == 1, str(copied))
    harness.check("the build's copy is the new picture", copy.read_bytes() == b"new picture, made again at 4000 px", str(copy.read_bytes()))


def test_a_picture_replaced_with_the_same_size_and_a_new_time_is_taken_again_defect():
    # Defect: the same as above, for a new picture of exactly the old one's size. Fix: a changed modification time is enough.
    media_dir, output_root = _make_project_and_run()
    source = media_dir / "dive-region.jpg"
    source.write_bytes(b"new picture, 3000 px")
    later = source.stat().st_mtime + 60
    os.utime(source, (later, later))

    studio_project_service.copy_project_media(media_dir=media_dir, output_root=output_root)

    copy = output_root / request_sections.RUN_RESOURCES_DIR / "dive-region.jpg"
    harness.check("the build's copy is the new picture of the same size", copy.read_bytes() == b"new picture, 3000 px", str(copy.read_bytes()))


def test_an_unchanged_picture_is_not_copied_again():
    media_dir, output_root = _make_project_and_run()

    copied = studio_project_service.copy_project_media(media_dir=media_dir, output_root=output_root)

    harness.check("nothing is copied when no picture changed", copied == 0, str(copied))
