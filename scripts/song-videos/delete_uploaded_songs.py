"""Deletes the song videos on the PC that are uploaded everywhere and not needed any more. The owner: "Make sure to delete uploaded
not anymore [needed] videos", then "Make it a rule".

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/delete_uploaded_songs.py list
      Prints what may go and why the rest stays; it deletes nothing.
  .venv/bin/python scripts/song-videos/delete_uploaded_songs.py delete
      Deletes those files by their full names, and puts every uploaded video that has no raw copy on the video drive yet
      into raw-copies-to-store.json, so that `upload_songs_to_studio.py copies` stores it and the next run deletes it.
A copy with a watermark goes once its channel has the video. A raw video goes once every channel it goes to has it (a long one: Media
Vibe Studios and PJ ABSI; a Short: TikTok too) and the video drive holds it in the same size, or the home share server, where the
raw copies went before. With the drive not there, only the server's copies count. A song's full HD video goes also
when the 8K one is stored. A file whose name no list knows stays.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

PROGRAM_FOLDER = next(folder for folder in Path(__file__).resolve().parents if (folder / "scripts" / "tiktok_post.mjs").is_file())
WORKS_FOLDER = PROGRAM_FOLDER / "internal" / "works"
sys.path[:0] = [str(WORKS_FOLDER / "upload-schedule"), str(WORKS_FOLDER / "home-share-copy"), str(PROGRAM_FOLDER / "scripts"),
                str(PROGRAM_FOLDER / "scripts" / "song-videos")]

import count_waiting_videos  # noqa: E402  (these four are on the search path only now)
import home_share_upload  # noqa: E402
import store_run  # noqa: E402
import upload_schedule  # noqa: E402
import upload_songs_to_studio  # noqa: E402
import video_drive_copy  # noqa: E402

DRIVE_FOLDER = "as-built"  # the video drive's folder for raw copies, as store_copy.py names it
DRIVE_MARK = "drive:"      # stands before the name of a copy on the drive; no share's id holds a colon
PC_FOLDER_LIST = ["E:\\media-vibe-studio\\waiting-for-upload\\song-videos-8k", "D:\\song-videos-8k", "D:\\song-visualizer-out", "D:\\song-visualizer-films"]
FILE_PATTERN = re.compile(r"^(?P<video>.+?)(?P<large>-8k)?(?P<tall>-tall)?(?P<mark>-mvs|-tiktok)?\.mp4$")
FILES_A_CALL = 20          # Windows takes a command of at most 8191 characters


def _run_on_pc(command: str) -> str:
    """Give me what the PC answers; a login that breaks off ends the run, or a missing answer would read as "no files"."""

    run = subprocess.run(args=["ssh", "-n", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "pc", f"{command} & echo ANSWERED"],
                         capture_output=True,
                         text=True,
                         errors="replace")
    if "ANSWERED" not in run.stdout:
        raise SystemExit(f"STOPPED: the PC broke off: {run.stderr.strip()[-200:]}")

    return run.stdout.replace("\r", "")


def read_pc_files(folder_list: list[str]) -> dict[str, int]:
    """Give me every video in these folders of the PC, its full path and its size in bytes."""

    pattern_text = " ".join(f"{folder}\\*.mp4" for folder in folder_list)
    answer = _run_on_pc(command=f"(for %f in ({pattern_text}) do @echo %~zf %f)")
    line_list = [line.strip().split(" ", 1) for line in answer.splitlines() if line.strip().endswith(".mp4")]

    return {file_path: int(size) for size, file_path in line_list}


def read_stored_sizes() -> dict[str, int]:
    """Give me the bytes of every stored raw copy: the video drive's by `drive:<name>`, the home share server's by the share's id."""

    # 1. The home share server; with it off, fewer videos count as stored, so fewer are deleted
    stored_size_dict = {}
    try:
        server_url, token = store_run._sign_in()
        share_list = home_share_upload._call(url=f"{server_url}/api/shares", body=None, token=token, method="GET")
        stored_size_dict = {share["id"]: int(share["size"]) for share in share_list}
    except OSError as error:
        print(f"WARNING: the copies on the home share server do not count now: {error}")

    # 2. The video drive: in the PC, or else at this machine
    pc_size_dict = read_pc_files(folder_list=[upload_songs_to_studio.PC_DRIVE_FOLDER])
    drive_size_dict = {file_path.rsplit("\\", 1)[-1]: size for file_path, size in pc_size_dict.items()}
    if not drive_size_dict:
        try:
            drive_size_dict = video_drive_copy.read_stored_sizes(folder_name=DRIVE_FOLDER)
        except OSError as error:                              # with no drive, too, fewer are deleted
            print(f"WARNING: the copies on the video drive do not count now: {error}")

    return stored_size_dict | {f"{DRIVE_MARK}{Path(name).stem}": size for name, size in drive_size_dict.items()}


def is_copy_stored(stem: str,
                   size: int,
                   stored_size_dict: dict[str, int]) -> bool:
    """Say whether the video drive holds this video whole, or the server in one share or in parts."""

    if size in (stored_size_dict.get(f"{DRIVE_MARK}{stem}"), stored_size_dict.get(home_share_upload.build_share_id(name=stem))):
        return True
    mark = hashlib.sha256(stem.encode()).hexdigest()[:6]
    beginning = home_share_upload.build_share_id(name=f"{stem[:store_run.SHARE_PROJECT_MAX]}-{mark}-part")
    part_size_list = [part_size for share_id, part_size in stored_size_dict.items() if share_id.startswith(beginning)]

    return bool(part_size_list) and sum(part_size_list) == size


def sort_files(size_dict: dict[str, int],
               channel_dict: dict[tuple[str, str], set[str]],
               stored_size_dict: dict[str, int]) -> dict[str, str]:
    """Give me one word for every file: `delete`, `copy` (uploaded everywhere, its raw copy is missing), `waits` or `unknown`.
    `channel_dict`: the channels each video still misses, by its name and `long` or `short`."""

    stored_video_set = set()                                  # videos whose best long file is on the server
    for file_path, size in size_dict.items():
        stem = file_path.rsplit("\\", 1)[-1].removesuffix(".mp4")
        if stem.endswith("-8k") and is_copy_stored(stem=stem, size=size, stored_size_dict=stored_size_dict):
            stored_video_set.add(stem.removesuffix("-8k"))

    decision_dict = {}
    for file_path, size in size_dict.items():
        name = file_path.rsplit("\\", 1)[-1]
        part_dict = FILE_PATTERN.match(name).groupdict()
        shape = "short" if part_dict["tall"] else "long"
        missing_set = channel_dict.get((part_dict["video"], shape))
        if missing_set is None:
            decision_dict[file_path] = "unknown"
        elif part_dict["mark"]:
            channel = "media-vibe-studios" if part_dict["mark"] == "-mvs" else "tiktok"
            decision_dict[file_path] = "waits" if channel in missing_set else "delete"
        elif missing_set:
            decision_dict[file_path] = "waits"
        else:
            is_stored = is_copy_stored(stem=name.removesuffix(".mp4"), size=size, stored_size_dict=stored_size_dict)
            is_stored = is_stored or (shape == "long" and part_dict["video"] in stored_video_set)
            decision_dict[file_path] = "delete" if is_stored else "copy"

    return decision_dict


def read_missing_channels() -> dict[tuple[str, str], set[str]]:
    """Give me the channels every finished song video still misses, by its name and `long` or `short`."""

    # 1. every finished video with its title
    title_dict = upload_songs_to_studio.read_title_dict()
    upload_list = json.loads(count_waiting_videos.MUSIC_UPLOADS_PATH.read_text(encoding="utf-8"))
    upload_dict = {(re.sub(r"-tall$", "", upload["video"]), upload["shape"]): upload for upload in upload_list}
    key_dict = {}
    for line in count_waiting_videos.ACCEPTED_SONGS_PATH.read_text(encoding="utf-8").splitlines():
        if len(line.split()) == 2:
            song_name, effect_name = line.split()
            title = title_dict.get(song_name) or title_dict.get(count_waiting_videos.find_song_key(song_name=song_name))
            if title:
                key_dict.update({(f"{song_name}-{effect_name}", shape): count_waiting_videos.build_title_key(title=title)
                                 for shape in ("long", "short")})
    key_dict.update({video_shape: count_waiting_videos.build_title_key(title=upload["song"]) for video_shape, upload in upload_dict.items()})

    # 2. what each channel has
    studio_song_set = count_waiting_videos.read_studio_songs()
    tiktok_item_list = upload_schedule.read_tiktok_items(program_folder=PROGRAM_FOLDER)
    tiktok_key_set = {count_waiting_videos.build_title_key(title=item["desc"]) for item in tiktok_item_list if " by PJ ABSI" in item["desc"]}
    channel_dict = {}
    for (video, shape), title_key in key_dict.items():
        upload = upload_dict.get((video, shape), {})
        missing_set = set()
        if not upload.get("elsewhere") and f"{title_key}|{shape}" not in studio_song_set:
            missing_set.add("media-vibe-studios")
        if not upload.get("elsewhere") and not upload.get("video_id"):
            missing_set.add("pj-absi")
        if shape == "short" and title_key not in tiktok_key_set:
            missing_set.add("tiktok")
        channel_dict[(video, shape)] = missing_set

    return channel_dict


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["list", "delete"])
    options = parser.parse_args()

    # 1. What may go
    size_dict = read_pc_files(folder_list=PC_FOLDER_LIST)
    decision_dict = sort_files(size_dict=size_dict, channel_dict=read_missing_channels(), stored_size_dict=read_stored_sizes())
    file_list_dict = {word: sorted(file_path for file_path, decision in decision_dict.items() if decision == word)
                      for word in ("delete", "copy", "waits", "unknown")}
    for word in ("delete", "copy", "unknown"):
        for file_path in file_list_dict[word]:
            print(f"{word}: {file_path} ({size_dict[file_path] / 1e9:.2f} GB)")
    delete_list = file_list_dict["delete"]
    freed_bytes = sum(size_dict[file_path] for file_path in delete_list)
    count_text = ", ".join(f"{count} {word}" for word, count in Counter(decision_dict.values()).most_common())
    print(f"{count_text}; the files to delete hold {freed_bytes / 1e9:.1f} GB")
    if options.action == "list":
        return

    # 2. The files go by their full names, and a video with no raw copy is written down to be stored
    for first in range(0, len(delete_list), FILES_A_CALL):
        name_text = " ".join(delete_list[first:first + FILES_A_CALL])
        _run_on_pc(command=f"del {name_text}")
    left_set = set(read_pc_files(folder_list=PC_FOLDER_LIST)) & set(delete_list)
    upload_songs_to_studio.add_raw_copies(path_list=[file_path.replace("\\", "/") for file_path in file_list_dict["copy"]])
    print(f"DELETED {len(delete_list) - len(left_set)} files; {len(left_set)} could not be deleted; "
          f"{len(file_list_dict['copy'])} raw copies are on the list to be stored")


if __name__ == "__main__":
    main()
