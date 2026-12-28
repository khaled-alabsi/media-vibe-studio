"""A finished video goes to the video drive whole, plugged in or mounted over the network, and never counts as stored otherwise."""

import importlib.util
import tempfile
from pathlib import Path

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"


def _load_drive_module(volumes_folder: Path):
    """Give me the module, with `volumes_folder` as the place where drives are mounted."""

    spec = importlib.util.spec_from_file_location("video_drive_copy_under_test", SCRIPTS_DIR / "video_drive_copy.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.VOLUMES_FOLDER = volumes_folder
    module.SPARE_BYTES = 0

    return module


def _make_drive(volumes_folder: Path, name: str) -> Path:
    """Give me a mounted drive that says it is the video drive."""

    drive = volumes_folder / name
    drive.mkdir()
    (drive / "MVS-VIDEO-DRIVE.txt").write_text("the video drive", encoding="utf-8")

    return drive


def _read_error(call, **arguments) -> str:
    """Give me what the call refuses with, or nothing when it does its work."""

    try:
        call(**arguments)
    except OSError as error:
        return f"{type(error).__name__}: {error}"

    return ""


def test_the_drive_is_found_by_its_marker_under_any_name():
    with tempfile.TemporaryDirectory() as folder_name:
        volumes_folder = Path(folder_name)
        (volumes_folder / "Backup Plus").mkdir()                       # another drive, with no marker
        module = _load_drive_module(volumes_folder=volumes_folder)
        error_text = _read_error(call=module.find_drive)
        harness.check("another drive is never taken for it", error_text.startswith("FileNotFoundError"), error_text)
        drive = _make_drive(volumes_folder=volumes_folder, name="toshiba-over-smb")
        harness.check("the drive is found under a network name", module.find_drive() == drive, str(drive))


def test_a_machine_with_no_place_for_drives_has_no_drive():
    module = _load_drive_module(volumes_folder=Path("/no/such/place"))
    error_text = _read_error(call=module.find_drive)
    harness.check("the reason says what is missing", "neither plugged in nor mounted" in error_text, error_text)


def test_a_video_is_stored_whole_and_a_different_one_never_replaces_it():
    with tempfile.TemporaryDirectory() as folder_name:
        volumes_folder = Path(folder_name) / "volumes"
        volumes_folder.mkdir()
        drive = _make_drive(volumes_folder=volumes_folder, name="1tb")
        module = _load_drive_module(volumes_folder=volumes_folder)
        video_path = Path(folder_name) / "video-2.mp4"
        video_path.write_bytes(b"film" * 5)

        folder = module.store_files(folder_name="as-built", file_dict={"a-video-2.mp4": video_path})
        stored_path = drive / "media-vibe-studio" / "as-built" / "a-video-2.mp4"
        harness.check("the video lies on the drive", folder == stored_path.parent and stored_path.read_bytes() == b"film" * 5)
        harness.check("its size is read back", module.read_stored_sizes(folder_name="as-built") == {"a-video-2.mp4": 20})
        same_error = _read_error(call=module.store_files, folder_name="as-built", file_dict={"a-video-2.mp4": video_path})
        harness.check("the same video again is no fault", same_error == "", same_error)

        video_path.write_bytes(b"maps" * 5)                            # the same size, another film
        error_text = _read_error(call=module.store_files, folder_name="as-built", file_dict={"a-video-2.mp4": video_path})
        harness.check("another video of that name is refused", "already holds another" in error_text, error_text)
        harness.check("the first video stays as it was", stored_path.read_bytes() == b"film" * 5)
        module.store_files(folder_name="as-built",
                           file_dict={"a-video-2.mp4": video_path},
                           replaceable_name_set=frozenset({"a-video-2.mp4"}))
        harness.check("a replaceable file takes the new content", stored_path.read_bytes() == b"maps" * 5)
        harness.check("no half copy is left", [path.name for path in folder.iterdir()] == ["a-video-2.mp4"], str(list(folder.iterdir())))


def test_a_copy_that_reads_back_wrong_is_not_stored():
    with tempfile.TemporaryDirectory() as folder_name:
        volumes_folder = Path(folder_name) / "volumes"
        volumes_folder.mkdir()
        _make_drive(volumes_folder=volumes_folder, name="1tb")
        module = _load_drive_module(volumes_folder=volumes_folder)
        module._calculate_digest = lambda file_path: "what a broken drive gives back"
        video_path = Path(folder_name) / "video-2.mp4"
        video_path.write_bytes(b"film")
        error_text = _read_error(call=module.store_files, folder_name="as-built", file_dict={"video-2.mp4": video_path})
        harness.check("the fault is named", "not the same as the video" in error_text, error_text)
        harness.check("nothing counts as stored", module.read_stored_sizes(folder_name="as-built") == {})


def test_a_full_drive_is_said_before_the_copy():
    with tempfile.TemporaryDirectory() as folder_name:
        volumes_folder = Path(folder_name) / "volumes"
        volumes_folder.mkdir()
        _make_drive(volumes_folder=volumes_folder, name="1tb")
        module = _load_drive_module(volumes_folder=volumes_folder)
        module.SPARE_BYTES = 10 ** 18
        video_path = Path(folder_name) / "video-2.mp4"
        video_path.write_bytes(b"film")
        error_text = _read_error(call=module.store_files, folder_name="as-built", file_dict={"video-2.mp4": video_path})
        harness.check("the drive has no room", "has no room" in error_text, error_text)
