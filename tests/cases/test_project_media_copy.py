"""A Studio project's kept pictures (`media/`) are copied into the run folder a build makes (`resources/`), where the scenes'
checks and the renderer read them. A picture the owner replaces under the same name is taken again by the next build; an
unchanged one is not copied again. No copy the program makes changes a file's date."""

import os
import re
import tempfile
from pathlib import Path

from support import harness

import config
from models import request_sections
from services import studio_project_service
from utils import folder_copy_utils

DATE_KEEPING_CALL = re.compile(r"os\.utime\(|copystat\(|shutil\.copy2\(|shutil\.copytree\(")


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
    # Fix: a file is copied again when its size or its modification time differs from what the last copy was made from.
    media_dir, output_root = _make_project_and_run()
    (media_dir / "dive-region.jpg").write_bytes(b"new picture, made again at 4000 px")

    copied = studio_project_service.copy_project_media(media_dir=media_dir, output_root=output_root)

    copy = output_root / request_sections.RUN_RESOURCES_DIR / "dive-region.jpg"
    harness.check("the replaced picture is copied again", copied == 1, str(copied))
    harness.check("the build's copy is the new picture", copy.read_bytes() == b"new picture, made again at 4000 px", str(copy.read_bytes()))


def test_a_picture_replaced_with_the_same_size_and_a_new_time_is_taken_again_defect():
    # Defect: the same as above, for a new picture of exactly the old one's size. Fix: a changed modification time is enough.
    media_dir, output_root = _make_project_and_run()
    (media_dir / "dive-region.jpg").write_bytes(b"new picture, 3000 px")

    studio_project_service.copy_project_media(media_dir=media_dir, output_root=output_root)

    copy = output_root / request_sections.RUN_RESOURCES_DIR / "dive-region.jpg"
    harness.check("the build's copy is the new picture of the same size", copy.read_bytes() == b"new picture, 3000 px", str(copy.read_bytes()))


def test_an_unchanged_picture_is_not_copied_again():
    media_dir, output_root = _make_project_and_run()

    copied = studio_project_service.copy_project_media(media_dir=media_dir, output_root=output_root)

    harness.check("nothing is copied when no picture changed", copied == 0, str(copied))


def test_a_copy_that_was_deleted_is_made_again():
    media_dir, output_root = _make_project_and_run()
    copy = output_root / request_sections.RUN_RESOURCES_DIR / "dive-region.jpg"
    copy.unlink()

    copied = studio_project_service.copy_project_media(media_dir=media_dir, output_root=output_root)

    harness.check("the missing copy is made again", copied == 1 and copy.is_file(), str(copied))


def test_a_build_changes_no_file_date_defect():
    # Defect: the build gave each copied photo the date of its original, and a security program reports a program that sets
    # file dates, since attackers do it to hide files.
    # Fix: the run folder keeps a record of what each copy was made from, and the copy keeps the date it was made.
    changed_list = []
    set_date = os.utime
    os.utime = lambda path, *arguments, **options: changed_list.append(str(path))
    try:
        media_dir, output_root = _make_project_and_run()
        studio_project_service.copy_project_media(media_dir=media_dir, output_root=output_root)
    finally:
        os.utime = set_date

    harness.check("no file's date is set", changed_list == [], str(changed_list))


def test_no_part_of_the_program_carries_a_date_over_to_a_copy_defect():
    # Defect: 15 more copies in the program and the studio carried the original's date over (`copy2`, `copytree`).
    # Fix: every file is copied with `copyfile`, every folder with `folder_copy_utils.copy_folder`.
    code_folder_list = [config.PLAYBOOK_ROOT / "src", config.PLAYBOOK_ROOT / "studio" / "server"]
    found_list = [f"{path.name}:{number}" for folder in code_folder_list for path in sorted(folder.rglob("*.py"))
                  for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1) if DATE_KEEPING_CALL.search(line)]

    harness.check("no copy carries a date over", found_list == [], ", ".join(found_list))


def test_a_folder_is_copied_whole():
    root = Path(tempfile.mkdtemp())
    (root / "scene" / "frames").mkdir(parents=True)
    (root / "scene" / "empty").mkdir()
    (root / "scene" / "timeline.json").write_text("{}", encoding="utf-8")
    (root / "scene" / "frames" / "1.png").write_bytes(b"picture")

    folder_copy_utils.copy_folder(source=root / "scene", target=root / "aside" / "scene")

    copied_list = sorted(path.relative_to(root / "aside" / "scene").as_posix() for path in (root / "aside" / "scene").rglob("*"))
    harness.check("every file and folder is there", copied_list == ["empty", "frames", "frames/1.png", "timeline.json"], str(copied_list))
    harness.check("a file's content is there", (root / "aside" / "scene" / "frames" / "1.png").read_bytes() == b"picture")
