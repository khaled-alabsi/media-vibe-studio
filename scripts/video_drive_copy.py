"""Stores finished videos on the owner's video drive, plugged into this machine or mounted over the network.

The drive is the mounted volume that holds the file `MVS-VIDEO-DRIVE.txt` at its top, whatever name it is mounted under, so the
same drive is found by USB and by SMB. When no such volume is mounted, every function that stores raises an OSError: the caller
keeps the video where it is and gives a warning.

Used by `scripts/youtube_upload.py` (every uploaded video and its metadata) and by the private copy tool of the upload protocol
(each build as it was made)."""

import hashlib
import os
import shutil
import sys
from pathlib import Path

try:
    import fcntl
except ImportError:                                           # Windows has none
    fcntl = None

MARKER_NAME = "MVS-VIDEO-DRIVE.txt"                           # the file that says "this is the video drive"
STORE_FOLDER = "media-vibe-studio"                            # everything stored lies below this folder of the drive
VOLUMES_FOLDER = Path("/Volumes")                             # where a Mac mounts its drives; a test sets its own
PART_ENDING = ".part"                                         # a copy that is not whole and checked yet
PIECE_BYTES = 4_000_000
SPARE_BYTES = 1_000_000_000                                   # our choice: a drive is never filled to its last gigabyte
DO_NOT_CACHE = 48                                             # macOS' F_NOCACHE: read the drive, not the memory's copy


def find_drive() -> Path:
    """Give me the folder the video drive is mounted at."""

    reason_list = []
    volume_list = sorted(VOLUMES_FOLDER.iterdir()) if VOLUMES_FOLDER.is_dir() else []
    for volume in volume_list:
        try:
            if not volume.is_symlink() and (volume / MARKER_NAME).is_file():
                return volume
        except OSError as error:                              # a network drive this program may not read is not the last word
            reason_list.append(f"{volume.name}: {error.strerror}")
    reason_text = f" ({'; '.join(reason_list)})" if reason_list else ""

    raise FileNotFoundError(f"the video drive is neither plugged in nor mounted over the network{reason_text}")


def _calculate_digest(file_path: Path) -> str:
    """Give me the SHA-256 of a file as it lies on the drive."""

    digest = hashlib.sha256()
    with file_path.open("rb") as source:
        if fcntl and sys.platform == "darwin":
            fcntl.fcntl(source, DO_NOT_CACHE, 1)
        while piece := source.read(PIECE_BYTES):
            digest.update(piece)

    return digest.hexdigest()


def _store_file(source_file,
                target_path: Path,
                can_replace: bool) -> None:
    """Copy one file and read it back; it gets its name only when both are the same, so a broken copy never looks whole.
    `source_file`: a path here, or a file on another machine (`remote_file.RemoteFile`)."""

    # 1. The copy, under a name that says it is not done
    part_path = target_path.with_name(target_path.name + PART_ENDING)
    source_size = source_file.stat().st_size
    if shutil.disk_usage(target_path.parent).free < source_size + SPARE_BYTES:
        raise OSError(f"the video drive has no room for {target_path.name}")
    digest = hashlib.sha256()
    try:
        with source_file.open("rb") as source, part_path.open("wb") as part_file:
            while piece := source.read(PIECE_BYTES):
                digest.update(piece)
                part_file.write(piece)
            part_file.flush()
            os.fsync(part_file.fileno())

        # 2. Read back from the drive, and compared
        if part_path.stat().st_size != source_size or _calculate_digest(file_path=part_path) != digest.hexdigest():
            raise OSError(f"the copy of {target_path.name} on the video drive is not the same as the video")
        if target_path.exists() and not can_replace:
            if _calculate_digest(file_path=target_path) != digest.hexdigest():
                raise FileExistsError(f"the video drive already holds another {target_path.name}")
            return
        part_path.replace(target_path)
    finally:
        part_path.unlink(missing_ok=True)


def store_files(folder_name: str,
                file_dict: dict,
                replaceable_name_set: frozenset[str] = frozenset()) -> Path:
    """Copy the files to a folder of the video drive, each read back and compared, and give me that folder.
    `file_dict`: each file by the name it gets there. A name that is there with other content is refused, unless it is replaceable."""

    folder = find_drive() / STORE_FOLDER / folder_name
    folder.mkdir(parents=True, exist_ok=True)
    for name, source_file in file_dict.items():
        _store_file(source_file=source_file,
                    target_path=folder / name,
                    can_replace=name in replaceable_name_set)

    return folder


def read_stored_sizes(folder_name: str) -> dict[str, int]:
    """Give me the bytes of every whole video in a folder of the drive, by its file name; nothing when the folder is not there yet."""

    folder = find_drive() / STORE_FOLDER / folder_name

    return {video_path.name: video_path.stat().st_size for video_path in folder.glob("*.mp4") if not video_path.name.startswith("._")}
