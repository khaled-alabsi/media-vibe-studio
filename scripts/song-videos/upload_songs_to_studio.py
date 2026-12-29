"""Uploads every finished song video that Media Vibe Studios does not have yet, one after the other, until YouTube refuses.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/upload_songs_to_studio.py list   [--leave-out mirror,swallow-the-sun]
      Prints what is still to come, one line per video: <song> <effect> <long or short> "<title>".
  .venv/bin/python scripts/song-videos/upload_songs_to_studio.py upload [--leave-out ...] [--count 10] [--shape long]
      Uploads them in the order of accepted-songs-8k.txt, a song's long video and then its Short, each on the next free song day.
      While one goes up, the PC marks the long video that comes next. A video that fails is named and left for the next run; after
      3 failures one after the other, or at YouTube's first refusal, the uploads end. Then the raw copies go to the video
      drive; with no drive there, they stay on the list and on the PC. The last line is ROW ENDED with the counts.
      With --songs one-more-rep,nobody-claps only these songs go up, in this order. A song can carry its public time, "now" or a
      time in UTC, and then takes no free day: --shape long --songs one-more-rep@now,nobody-claps@2026-12-28T15:00:00Z.
  .venv/bin/python scripts/song-videos/upload_songs_to_studio.py copies
      Stores only the raw copies that an earlier run left.
Only one row runs at a time. The two shell scripts beside this file do each upload; run this again on the next day to go on.
"""

import argparse
import fcntl
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PROGRAM_FOLDER = next(folder for folder in Path(__file__).resolve().parents if (folder / "scripts" / "tiktok_post.mjs").is_file())
WORKS_FOLDER = PROGRAM_FOLDER / "internal" / "works"
SCRIPT_FOLDER = PROGRAM_FOLDER / "scripts" / "song-videos"
sys.path[:0] = [str(WORKS_FOLDER / "upload-schedule")]

import count_waiting_videos  # noqa: E402  (its folder is on the search path only now)

SONG_TYPES_PATH = WORKS_FOLDER / "song-library" / "song-types.json"             # each song's title and its type of music
RAW_COPIES_PATH = WORKS_FOLDER / "song-visualizer" / "raw-copies-to-store.json"  # uploaded videos whose raw copy is not stored yet
LOCK_PATH = PROGRAM_FOLDER / "temp" / "upload-songs-to-studio.lock"
REFUSAL_PATTERN = re.compile(r"quotaExceeded|uploadLimitExceeded|rateLimitExceeded")  # YouTube's own words for "no more today"
PUBLIC_TIME_PATTERN = re.compile(r"now|20\d\d-\d\d-\d\dT\d\d:\d\d:\d\dZ")          # the forms the upload scripts take as PUBLIC_AT
MAX_FAILURES_IN_A_ROW = 3                                                      # more than that is no single video's fault
PC_DRIVE_MARKER = "E:\\MVS-VIDEO-DRIVE.txt"                                    # the PC has this file while the video drive is plugged in there
PC_DRIVE_FOLDER = "E:\\media-vibe-studio\\as-built"                            # the drive's raw copies, where store_copy.py puts them too


def read_title_dict() -> dict[str, str]:
    """Give me every song's title by the name its file has: "ueber-den-zaun" gives "Über den Zaun"."""

    title_list = list(json.loads(SONG_TYPES_PATH.read_text(encoding="utf-8")))

    return {count_waiting_videos.build_title_key(title=title): title for title in title_list}


def list_missing_videos(accepted_text: str,
                        studio_song_set: set[str],
                        title_dict: dict[str, str],
                        elsewhere_set: set[tuple[str, str]],
                        left_out_list: list[str]) -> list[dict]:
    """Give me the finished song videos Media Vibe Studios does not have, in the order of the list."""

    missing_list = []
    for line in accepted_text.splitlines():
        if len(line.split()) != 2 or line.split()[0] in left_out_list:
            continue
        song_name, effect_name = line.split()
        title = title_dict.get(song_name) or title_dict.get(count_waiting_videos.find_song_key(song_name=song_name))
        if title is None:
            print(f"LEFT OUT {song_name}: its title is not in {SONG_TYPES_PATH.name}")
            continue
        title_key = count_waiting_videos.build_title_key(title=title)
        for shape in ("long", "short"):
            if f"{title_key}|{shape}" not in studio_song_set and (f"{song_name}-{effect_name}", shape) not in elsewhere_set:
                missing_list.append({"song": song_name, "effect": effect_name, "shape": shape, "title": title})

    return missing_list


def pick_songs(missing_list: list[dict],
               songs_text: str) -> list[dict]:
    """Give me only the videos of these songs, in the order the songs are named here, each with its public time when it has one."""

    song_name_list, public_at_dict = [], {}
    for part in songs_text.split(","):
        song_name, _, public_at = part.partition("@")
        if public_at and not PUBLIC_TIME_PATTERN.fullmatch(public_at):
            raise SystemExit(f"STOPPED: {public_at!r} is neither now nor a time such as 2026-12-28T15:00:00Z")
        song_name_list.append(song_name)
        public_at_dict[song_name] = public_at
    finished_list = [name for name in song_name_list if name not in {video["song"] for video in missing_list}]
    if finished_list:                                   # up already in an earlier try of the same row, or misspelled
        print(f"NOTHING LEFT of {', '.join(finished_list)}", flush=True)

    return [{**video, "public_at": public_at_dict[name]} for name in song_name_list for video in missing_list if video["song"] == name]


def _read_missing_videos(left_out_list: list[str]) -> list[dict]:
    """Give me the videos still to come, read from the lists as they are now."""

    upload_list = json.loads(count_waiting_videos.MUSIC_UPLOADS_PATH.read_text(encoding="utf-8"))
    elsewhere_set = {(re.sub(r"-tall$", "", upload["video"]), upload["shape"]) for upload in upload_list if upload.get("elsewhere")}

    return list_missing_videos(accepted_text=count_waiting_videos.ACCEPTED_SONGS_PATH.read_text(encoding="utf-8"),
                               studio_song_set=count_waiting_videos.read_channel_songs(),
                               title_dict=read_title_dict(),
                               elsewhere_set=elsewhere_set,
                               left_out_list=left_out_list)


def _build_command(video: dict,
                   action: str) -> list[str]:
    """Give me the shell command that marks or uploads one video."""

    music_type = json.loads(SONG_TYPES_PATH.read_text(encoding="utf-8"))[video["title"]]
    tags = f"{music_type.lower()}, music video, music visualizer, PJ ABSI, {video['title']}"
    if video["shape"] == "long":
        return ["bash", str(SCRIPT_FOLDER / "upload_long_song.sh"), action, video["song"], video["effect"], video["title"], tags]

    return ["bash", str(SCRIPT_FOLDER / "upload_loved_song.sh"), video["song"], video["effect"], video["title"], "short", tags]


def add_raw_copies(path_list: list[str]) -> None:
    """Put videos on the list of raw copies still to store, each once."""

    copy_list = json.loads(RAW_COPIES_PATH.read_text(encoding="utf-8")) if RAW_COPIES_PATH.is_file() else []
    new_list = [raw_path for raw_path in path_list if raw_path not in copy_list]
    if new_list:
        RAW_COPIES_PATH.write_text(json.dumps([*copy_list, *new_list], indent=1) + "\n", encoding="utf-8")


def _remember_upload(video: dict,
                     output: str) -> None:
    """Write down that the video is up and that its raw copy is still to store, the moment its link is there."""

    title_key = count_waiting_videos.build_title_key(title=video["title"])
    song_set = set(json.loads(count_waiting_videos.STUDIO_SONGS_PATH.read_text(encoding="utf-8"))) | {f"{title_key}|{video['shape']}"}
    count_waiting_videos.STUDIO_SONGS_PATH.write_text(json.dumps(sorted(song_set), indent=1) + "\n", encoding="utf-8")

    found = re.search(r"^FILE (\S+)", output, flags=re.MULTILINE)
    raw_path = found.group(1) if found else f"D:/song-visualizer-out/{video['song']}-{video['effect']}-tall.mp4"
    add_raw_copies(path_list=[raw_path])


def upload_row(missing_list: list[dict]) -> tuple[int, int, bool]:
    """Upload the videos one after the other, and give me how many went up, how many failed, and whether YouTube refused."""

    marker = None
    uploaded_count = failed_count = failures_in_a_row = 0
    for place, video in enumerate(missing_list):
        # 1. Two marks of one video would write the same file: the one that runs ends first
        if marker is not None:
            marker.wait()

        # 2. While this one goes up, the PC marks the long video that comes next; a copy that is marked already is not made again
        next_long = next((later for later in missing_list[place + 1:] if later["shape"] == "long"), None)
        if next_long is not None:
            marker = subprocess.Popen(args=_build_command(video=next_long, action="mark"),
                                      stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL,
                                      stdin=subprocess.DEVNULL)

        # 3. The upload
        run = subprocess.run(args=_build_command(video=video, action="upload"),
                             env={**os.environ, "RAW_COPY": "later", "PUBLIC_AT": video.get("public_at", "")},
                             stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT,
                             text=True)
        link = re.search(r"^(LONG|SHORT) https\S+.*$", run.stdout, flags=re.MULTILINE)
        if link:
            _remember_upload(video=video, output=run.stdout)
            uploaded_count += 1
            failures_in_a_row = 0
            print(f"[{place + 1}/{len(missing_list)}] {link.group(0)}", flush=True)
            continue
        print(f"[{place + 1}/{len(missing_list)}] NOT UP {video['song']} {video['shape']}: {run.stdout.strip()[-600:]}", flush=True)
        if REFUSAL_PATTERN.search(run.stdout):
            return uploaded_count, failed_count, True
        failed_count += 1
        failures_in_a_row += 1
        if failures_in_a_row == MAX_FAILURES_IN_A_ROW:
            break

    return uploaded_count, failed_count, False


def store_on_pc_drive(raw_path: str) -> str | None:
    """Copy a raw video to the video drive plugged into the PC, and give me the line that says it is stored, once every byte is the
    same; nothing when the drive is not in the PC or the copy is not whole."""

    source = raw_path.replace("/", "\\")
    target = f"{PC_DRIVE_FOLDER}\\{source.rsplit(chr(92), 1)[-1]}"
    command = (f"if exist {PC_DRIVE_MARKER} (mkdir {PC_DRIVE_FOLDER} 2>nul & copy /y /b {source} {target}.part >nul "
               f"&& fc /b {source} {target}.part >nul && move /y {target}.part {target} >nul && echo STORED)")
    run = subprocess.run(args=["ssh", "-n", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "pc", command],
                         capture_output=True,
                         text=True)

    return f"stored on {target}" if "STORED" in run.stdout.split() else None


def store_raw_copies() -> int:
    """Store the raw copy of every uploaded video on the video drive, and give me how many are still left."""

    copy_list = json.loads(RAW_COPIES_PATH.read_text(encoding="utf-8")) if RAW_COPIES_PATH.is_file() else []
    left_list = list(copy_list)
    for raw_path in copy_list:
        line = store_on_pc_drive(raw_path=raw_path)
        if line is None:                                      # the drive is not in the PC: it may be at this machine
            # the shell file says where the PC's Python and the reader script are
            command = f'. "{SCRIPT_FOLDER}/use_pc_videos.sh" && prepare_pc_reader && exec .venv/bin/python internal/works/home-share-copy/store_copy.py "pc:{raw_path}"'
            run = subprocess.run(args=["bash", "-c", command],
                                 cwd=PROGRAM_FOLDER,
                                 stdin=subprocess.DEVNULL,
                                 capture_output=True,
                                 text=True)
            line = run.stdout.strip() or run.stderr.strip()[-300:]
        print(line, flush=True)
        if line.startswith("stored"):
            left_list.remove(raw_path)
            RAW_COPIES_PATH.write_text(json.dumps(left_list, indent=1) + "\n", encoding="utf-8")

    return len(left_list)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["list", "upload", "copies"])
    parser.add_argument("--leave-out", default="", help="songs whose finished video is being drawn again, joined by commas")
    parser.add_argument("--count", type=int, help="at most so many videos (default: all)")
    parser.add_argument("--shape", choices=["long", "short"], help="only the long videos or only the Shorts (default: both)")
    parser.add_argument("--songs", default="", help="only these songs, joined by commas, in this order, each with @<public time> if it has one")
    options = parser.parse_args()

    if options.action == "list":
        for video in _read_missing_videos(left_out_list=options.leave_out.split(",")):
            print(f"{video['song']} {video['effect']} {video['shape']} \"{video['title']}\"")
        return

    with LOCK_PATH.open("w") as lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("STOPPED: another row runs already") from None
        uploaded_count = failed_count = 0
        is_refused = False
        if options.action == "upload":
            missing_list = [video for video in _read_missing_videos(left_out_list=options.leave_out.split(","))
                            if options.shape in (None, video["shape"])]
            if options.songs:
                missing_list = pick_songs(missing_list=missing_list, songs_text=options.songs)
            missing_list = missing_list[:options.count]
            print(f"{len(missing_list)} videos to upload", flush=True)
            uploaded_count, failed_count, is_refused = upload_row(missing_list=missing_list)
            refusal_note = "YouTube refuses more today" if is_refused else "YouTube refused none"
            print(f"UPLOADS ENDED: {uploaded_count} up, {failed_count} failed, {refusal_note}", flush=True)
        left_count = store_raw_copies()
    print(f"ROW ENDED: {uploaded_count} up, {failed_count} failed, {left_count} raw copies left")


if __name__ == "__main__":
    main()
