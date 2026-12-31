"""Uploads every finished song video on the PC to the owner's music channel, PJ ABSI. A song's long video and its short go
public together, one such pair every 6 hours.

Usage, from the program folder:
  .venv/bin/python scripts/song-videos/fill_music_channel.py plan [--song "<new song>"]
      Reads the PC's folders and adds the long and short video of each new song named with --song to the list, once; a song the
      owner dropped stays out, and a new song not named is printed and left out, since nobody may have looked at it yet.
      A long video still waiting takes its 8K file as soon as the PC has one. A video that is public or planned on another
      YouTube channel is marked and never uploaded here, so the same video never stands on two YouTube channels. While
      is_videos_only_here_on of pj-absi in agent-context/youtube/channels.json is false, no video gets a new mark, and a
      video of this list may go to another channel too; the videos marked before stay marked. A new song whose title is in
      internal/works/song-visualizer/songs-for-media-vibe-studios.json stays out of the list.
  .venv/bin/python scripts/song-videos/fill_music_channel.py order
      Marks those videos anew from the other channels' whole lists of videos and orders the list, without reading the PC. It
      may run beside an upload.
  .venv/bin/python scripts/song-videos/fill_music_channel.py upload [--count 10] [--first "<song>"]
      Uploads the next videos of the list, those of the song named with --first before all others, each pair planned 6 hours after the last planned one, and writes each link into
      the list the moment YouTube gives it. It stops at YouTube's first refusal. A song whose file the PC still draws waits
      with both its videos, and the next song goes up.
  .venv/bin/python scripts/song-videos/fill_music_channel.py upload --now "<song>"
      Uploads only the waiting videos of this song and makes each public at once, when the owner asks for that very song now.
  .venv/bin/python scripts/song-videos/fill_music_channel.py finish
      Gives every uploaded video its thumbnail and its two playlists, only what is still missing. Uploads are counted apart
      from everything else at YouTube, so a day can allow the uploads and refuse this: run it again the next day.
  .venv/bin/python scripts/song-videos/fill_music_channel.py advertise
      Makes every song video already on another YouTube channel advertise this one: the first line of its text becomes this
      channel's name and address. It changes nothing else, and nothing on TikTok.
  .venv/bin/python scripts/song-videos/fill_music_channel.py forget
      Reads which videos are on the channel, and lets each one that was deleted there wait for its upload again.
  .venv/bin/python scripts/song-videos/fill_music_channel.py list
      Prints the list and writes the progress file anew.
The progress file the owner follows is output/ready-to-upload/pj-absi-music-channel/TASK.md; each upload writes it anew.
The list is internal/works/song-visualizer/music-channel-uploads.json. The videos go up without a watermark: the one they have
on the PC names another channel. Each goes up as this channel's own version, 1.1 times as fast and in other colours
(make_music_channel_version.sh): the PC makes it right before the upload, and it is deleted there after it.
"""

import argparse
import fcntl
import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image

PROGRAM_FOLDER = next(folder for folder in Path(__file__).resolve().parents if (folder / "scripts" / "tiktok_post.mjs").is_file())
WORKS_FOLDER = PROGRAM_FOLDER / "internal" / "works"
sys.path[:0] = [str(PROGRAM_FOLDER / "scripts" / "song-videos"), str(WORKS_FOLDER / "song-library"), str(WORKS_FOLDER / "upload-schedule")]

import music_channel_version  # noqa: E402  (its folder is on the search path only now)
import song_playlists  # noqa: E402
import song_watermark  # noqa: E402
import style_search_words  # noqa: E402
import upload_schedule  # noqa: E402

CHANNEL_NAME = "pj-absi"
TEXT_FOLDER = WORKS_FOLDER / "song-visualizer" / "youtube"
LIST_PATH = WORKS_FOLDER / "song-visualizer" / "music-channel-uploads.json"
FINISHED_SONGS_PATH = WORKS_FOLDER / "song-visualizer" / "accepted-songs-8k.txt"           # each song with the picture of its finished video
OTHER_SONGS_PATH =WORKS_FOLDER / "song-visualizer" / "songs-for-media-vibe-studios.json"  # the new songs that channel gets
CHANNELS_PATH = PROGRAM_FOLDER / "agent-context" / "youtube" / "channels.json"
PROGRESS_PATH =PROGRAM_FOLDER / "output" / "ready-to-upload" / "pj-absi-music-channel" / "TASK.md"
OWNER_ZONE = upload_schedule.ZoneInfo("Europe/Berlin")
PC_FOLDER_LIST = ["E:/media-vibe-studio/waiting-for-upload/song-videos-8k", "D:/song-videos-8k", "D:/song-visualizer-out",
                  "D:/song-visualizer-films"]                # the best copy of a video first; E: is the video drive in the PC
PC_FFPROBE = "C:/Users/Khale/AppData/Local/Microsoft/WinGet/Links/ffprobe.exe"
SSH_FAILED_CODE = 255                                        # what ssh itself answers when it did not reach the machine
DROPPED_SONG_LIST =["break-the-cage"]                       # the owner does not like the song and deleted its videos
AT_ONCE = "now"                                              # stands in place of a time for a video that goes public with its upload
PAIR_GAP = timedelta(hours=6)                               # the owner's choice for this channel: one pair every 6 hours
THUMBNAIL_BYTES = 2_000_000                                  # YouTube refuses a larger thumbnail
LETTER_DICT = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}
VIDEO_ID_PATTERN = re.compile(r"watch\?v=([A-Za-z0-9_-]{11})")
UPLOAD_SHELL_LINE = ('. scripts/song-videos/use_pc_videos.sh && prepare_pc_reader && '
                     'exec .venv/bin/python scripts/youtube_upload.py upload "$@"')


def build_song_slug(song_title: str) -> str:
    """The song's name as its files carry it: "Über den Zaun" gives ueber-den-zaun."""

    plain_title = song_title.lower()
    for letter, spelling in LETTER_DICT.items():
        plain_title = plain_title.replace(letter, spelling)

    return re.sub(r"[^a-z0-9]+", "-", plain_title).strip("-")


def find_song_title(video_name: str,
                    song_type_dict: dict[str, str]) -> str | None:
    """The song a file such as never-kneel-bull belongs to, the longest name that fits; None for a file of no song."""

    matching_list = [title for title in song_type_dict if video_name.startswith(build_song_slug(song_title=title) + "-")]

    return max(matching_list, key=len, default=None)


def build_row_list(path_list: list[str],
                   song_type_dict: dict[str, str]) -> list[dict]:
    """One row per song and shape, with the first file of the PC's folders that shows the whole song."""

    row_dict = {}
    for path in path_list:
        file_name = path.rsplit("/", 1)[-1].removesuffix(".mp4")
        match = re.fullmatch(r"(.+?)(-tall|-8k)?", file_name)
        video_name, ending = match.group(1), match.group(2)
        if re.search(r"-(mvs|tiktok|before|sample)\b", file_name) or not (TEXT_FOLDER / f"{video_name}.txt").is_file():
            continue
        song_title = find_song_title(video_name=video_name, song_type_dict=song_type_dict)
        if song_title is None or build_song_slug(song_title=song_title) in DROPPED_SONG_LIST:
            continue
        shape = "short" if ending == "-tall" else "long"
        row_dict.setdefault((video_name, shape), {"video": video_name,
                                                  "song": song_title,
                                                  "shape": shape,
                                                  "file": path,
                                                  "public_at": None,
                                                  "video_id": None,
                                                  "has_thumbnail": False,
                                                  "has_playlists": False})

    return list(row_dict.values())


def order_rows(row_list: list[dict]) -> list[dict]:
    """Each long video with its short right after it: the pairs already begun first, then the ones in 8K, then the others.
    The videos that stay on another channel stand at the end."""

    pair_dict = {}
    for row in row_list:
        if is_for_this_channel(row=row):
            pair_dict.setdefault(row["video"], []).append(row)
    pair_list = sorted(pair_dict.values(),
                       key=lambda pair: (all(row["video_id"] is None for row in pair), all("-8k" not in row["file"] for row in pair)))

    ordered_list = [row for pair in pair_list for row in sorted(pair, key=lambda row: row["shape"] != "long")]

    return ordered_list + [row for row in row_list if not is_for_this_channel(row=row)]


def is_for_this_channel(row: dict) -> bool:
    """False for a video marked as staying on another YouTube channel, and not here."""

    return row["video_id"] is not None or not row.get("elsewhere")


def mark_videos_elsewhere(row_list: list[dict],
                          entry_list: list[dict]) -> list[dict]:
    """The list with the channel and link of each waiting video that is public or planned on another YouTube channel."""

    other_entry_list = [entry for entry in entry_list if entry["platform"] == "youtube" and entry["channel"] != CHANNEL_NAME]
    marked_list = []
    for row in row_list:
        found_list = [entry for entry in find_song_videos(row_list=[row], entry_list=other_entry_list) if entry["shape"] == row["shape"]]
        elsewhere = {"channel": found_list[0]["channel"], "link": found_list[0]["link"]} if found_list else None
        marked_list.append(row if row["video_id"] else {**row, "elsewhere": elsewhere})

    return marked_list


def keep_checked_songs(new_row_list: list[dict],
                       old_row_list: list[dict],
                       checked_song_list: list[str]) -> list[dict]:
    """The rows of songs already in the list or named as checked: a file on the PC may be one nobody has looked at yet."""

    known_song_list = [row["song"] for row in old_row_list] + checked_song_list

    return [row for row in new_row_list if row["song"] in known_song_list]


def drop_replaced_videos(row_list: list[dict],
                         finished_text: str) -> list[dict]:
    """The rows without the videos another video of the same song has replaced: the PC keeps both, the list of finished songs one."""

    finished_video_list = [line.replace(" ", "-") for line in finished_text.splitlines()]
    finished_song_list = [row["song"] for row in row_list if row["video"] in finished_video_list]

    return [row for row in row_list if row["video"] in finished_video_list or row["song"] not in finished_song_list]


def drop_replaced_waiting_rows(row_list: list[dict],
                               finished_text: str) -> list[dict]:
    """The rows without each waiting video whose song has another picture in the list of finished songs, drawn already or not."""

    finished_video_dict = {}
    for line in finished_text.splitlines():
        song_slug, _, effect = line.partition(" ")
        finished_video_dict.setdefault(song_slug, []).append(f"{song_slug}-{effect}")
    kept_row_list = []
    for row in row_list:
        finished_video_list = finished_video_dict.get(build_song_slug(song_title=row["song"]), [row["video"]])
        if row["video_id"] or row.get("elsewhere") or row["video"] in finished_video_list:
            kept_row_list.append(row)

    return kept_row_list


def merge_rows(old_row_list: list[dict],
               new_row_list: list[dict]) -> list[dict]:
    """The list with the videos it did not have yet at its end; a video not uploaded yet takes its newest file."""

    new_row_dict = {(row["video"], row["shape"]): row for row in new_row_list}
    merged_list = []
    for row in old_row_list:
        new_row = new_row_dict.pop((row["video"], row["shape"]), None)
        is_file_newer = new_row is not None and row["video_id"] is None
        merged_list.append({**row, "file": new_row["file"]} if is_file_newer else row)

    return merged_list + [row for row in new_row_list if (row["video"], row["shape"]) in new_row_dict]


def find_next_public_time(row_list: list[dict],
                          row: dict,
                          times_dict: dict,
                          now: datetime) -> str:
    """The time of the pair's other video, or 6 hours after the last planned pair; the first pair of all takes the day's best hour."""

    earliest_time = now + upload_schedule.UPLOAD_LEAD
    partner_time_list = [upload_schedule.parse_utc(text=other["public_at"]) for other in row_list
                         if other["video"] == row["video"] and other["public_at"]]
    if partner_time_list:                                    # its other video may be public already: then as soon as possible
        return upload_schedule.format_utc(moment=max(partner_time_list[0], earliest_time))

    planned_list = [upload_schedule.parse_utc(text=other["public_at"]) for other in row_list if other["public_at"]]
    if planned_list:
        slot_time = max(planned_list) + PAIR_GAP
    else:
        zone = upload_schedule.ZoneInfo(times_dict["channels"][CHANNEL_NAME]["audience_zone"])
        slot_time = upload_schedule.calculate_slot_time(times_dict=times_dict,
                                                        channel_name=CHANNEL_NAME,
                                                        video_kind="long",
                                                        day=now.astimezone(zone).date(),
                                                        is_song=True)
    while slot_time < earliest_time:
        slot_time += PAIR_GAP

    return upload_schedule.format_utc(moment=slot_time)


def read_search_words(row: dict) -> dict | None:
    """The words people search for that every video of this song's style carries, or nothing."""

    return style_search_words.find_words(song_title=row["song"], style_dict=song_playlists.load_styles())


def build_description(row: dict) -> str:
    """The video's own text without the credit of the watermark's font, since this copy has no watermark."""

    ending = "-short.txt" if row["shape"] == "short" else ".txt"
    text = (TEXT_FOLDER / f"{row['video']}{ending}").read_text(encoding="utf-8")

    return style_search_words.add_to_text(text=song_watermark.remove_watermark_credit(text=text),
                                          song_title=row["song"],
                                          words=read_search_words(row=row))


def is_8k_file(row: dict) -> bool:
    return "-8k" in row["file"]


def build_title(row: dict) -> str:
    """The song and the artist, the search words of its style, and 8K for an 8K file, since people search for it."""

    title = f"{row['song']} - PJ ABSI (8K)" if is_8k_file(row=row) else f"{row['song']} - PJ ABSI"

    return style_search_words.add_to_title(title=title, words=read_search_words(row=row))


def build_tag_text(row: dict,
                   song_type_dict: dict[str, str]) -> str:
    tag_list = [song_type_dict[row["song"]].lower(), "music video", "music visualizer", "PJ ABSI", row["song"]]
    if is_8k_file(row=row):
        tag_list.append("8K")

    return ", ".join(style_search_words.add_to_tags(tag_list=tag_list, words=read_search_words(row=row)))


def read_pc_paths() -> list[str]:
    path_list = []
    for folder in PC_FOLDER_LIST:
        windows_folder = folder.replace("/", "\\")
        answer = subprocess.run(["ssh", "-n", "-o", "ConnectTimeout=15", "pc", f"dir /b {windows_folder}\\*.mp4"],
                                capture_output=True,
                                text=True,
                                check=False)
        if answer.returncode == SSH_FAILED_CODE:
            raise SystemExit(f"STOPPED: the PC was not reached: {answer.stderr.strip()}")
        path_list +=[f"{folder}/{name.strip()}" for name in answer.stdout.splitlines() if name.strip()]

    return path_list


def is_file_whole(path: str) -> bool:
    """Whether the PC can read the video: a file it still draws has no length yet."""

    answer = subprocess.run(["ssh", "-n", "-o", "ConnectTimeout=15", "pc", f"{PC_FFPROBE} -v error -show_entries format=duration -of csv=p=0 {path}"],
                            capture_output=True,
                            text=True,
                            check=False)
    if answer.returncode == SSH_FAILED_CODE:
        raise SystemExit(f"STOPPED: the PC was not reached: {answer.stderr.strip()}")

    return answer.returncode == 0 and bool(answer.stdout.strip())


def load_rows() -> list[dict]:
    return json.loads(LIST_PATH.read_text(encoding="utf-8")) if LIST_PATH.is_file() else []


def save_rows(row_list: list[dict]) -> None:
    LIST_PATH.write_text(json.dumps(row_list, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    save_progress(row_list=row_list)


def update_row(row: dict,
               change_dict: dict) -> None:
    """Change one row in the list as it is on the disk now, so an upload and a finish that run together keep each other's changes."""

    def change_row(row_list: list[dict]) -> list[dict]:
        return [{**saved_row, **change_dict} if (saved_row["video"], saved_row["shape"]) == (row["video"], row["shape"]) else saved_row
                for saved_row in row_list]

    change_list(change=change_row)
    row.update(change_dict)


def change_list(change: Callable[[list[dict]], list[dict]]) -> None:
    """Save what the change makes of the list as it is on the disk now; another command waits until it is saved."""

    with LIST_PATH.with_suffix(".lock").open("w") as lock_file:
        fcntl.flock(lock_file, fcntl.LOCK_EX)
        save_rows(row_list=change(load_rows()))


def read_other_channel_videos() -> tuple[list[dict], dict[str, str]]:
    """Every video of the other YouTube channels, the ones public for long too, and each video's text by its id."""

    times_dict = json.loads(upload_schedule.TIMES_PATH.read_text(encoding="utf-8"))
    entry_list, description_dict = [], {}
    for channel_name, channel_dict in times_dict["channels"].items():
        if channel_dict["platform"] == "youtube" and channel_name != CHANNEL_NAME:
            video_list = upload_schedule.read_youtube_videos(channel_name=channel_name, program_folder=PROGRAM_FOLDER)
            entry_list += upload_schedule.build_youtube_entry_list(channel_name=channel_name, video_list=video_list)
            description_dict.update({video["id"]: video["snippet"]["description"] for video in video_list})

    return entry_list, description_dict


def sort_list(new_row_list: list[dict]) -> None:
    """Add the new videos, mark each one that is on another YouTube channel now, and put the list in its order. While
    `is_videos_only_here_on` of the channel file is false, no video gets a new mark: it may stand on both channels."""

    finished_text = FINISHED_SONGS_PATH.read_text(encoding="utf-8")
    change_list(change=lambda row_list: drop_replaced_waiting_rows(row_list=row_list, finished_text=finished_text))
    channel_dict = json.loads(CHANNELS_PATH.read_text(encoding="utf-8"))[CHANNEL_NAME]
    if not channel_dict.get("is_videos_only_here_on", True):
        change_list(change=lambda row_list: order_rows(row_list=merge_rows(old_row_list=row_list, new_row_list=new_row_list)))
        return

    entry_list, _ = read_other_channel_videos()              # never the upload record: it drops a video once its public day is over
    change_list(change=lambda row_list: order_rows(row_list=mark_videos_elsewhere(
        row_list=merge_rows(old_row_list=row_list, new_row_list=new_row_list),
        entry_list=entry_list)))


def format_owner_time(public_at: str | None) -> str:
    return upload_schedule.parse_utc(text=public_at).astimezone(OWNER_ZONE).strftime("%Y-%m-%d %H:%M") if public_at else "not planned yet"


def describe_place(row: dict | None) -> str:
    """Where a viewer finds the video: its link here, its link on the other channel it stays on, or that it waits."""

    if row is None or is_for_this_channel(row=row):
        return f"https://www.youtube.com/watch?v={row['video_id']}" if row and row["video_id"] else "waits"
    channel_title = row["elsewhere"]["channel"].replace("-", " ").title()

    return f"on {channel_title}: {row['elsewhere']['link']}"


def build_progress_text(row_list: list[dict],
                        now: datetime) -> str:
    """The task file the owner reads: how far the uploads, thumbnails and playlists are, and one line per song."""

    total_count = sum(is_for_this_channel(row=row) for row in row_list)
    pair_dict = {}
    for row in row_list:
        pair_dict.setdefault(row["video"], {})[row["shape"]] = row
    line_list = ["# Upload every music video to PJ ABSI",
                 "",
                 "The program writes this file after every upload: never change it by hand.",
                 "",
                 f"Last updated: {now.astimezone(OWNER_ZONE):%Y-%m-%d %H:%M} (all times are German time)",
                 "",
                 "## Progress",
                 "",
                 "| Step | Done |",
                 "| --- | --- |",
                 f"| Videos uploaded | {sum(row['video_id'] is not None for row in row_list)} of {total_count} |",
                 f"| Thumbnails set | {sum(row['has_thumbnail'] for row in row_list)} of {total_count} |",
                 f"| Videos in their playlists | {sum(row['has_playlists'] for row in row_list)} of {total_count} |",
                 "",
                 "A song's long video and its Short go public together, one pair every 6 hours. A video waits when it has no link.",
                 "",
                 f"{len(row_list) - total_count} videos stay on another YouTube channel and are not uploaded here. The table names that channel.",
                 "",
                 "## Songs",
                 "",
                 "| Number | Song | Public from | Long video | Short |",
                 "| --- | --- | --- | --- | --- |"]
    for number, pair in enumerate(pair_dict.values(), start=1):
        first_row = next(iter(pair.values()))
        public_at = next((row["public_at"] for row in pair.values() if row["public_at"]), None)
        link_list = [describe_place(row=pair.get(shape)) for shape in ("long", "short")]
        line_list.append(f"| {number} | {first_row['song']} | {format_owner_time(public_at=public_at)} | {link_list[0]} | {link_list[1]} |")

    return "\n".join(line_list) + "\n"


def save_progress(row_list: list[dict]) -> None:
    PROGRESS_PATH.parent.mkdir(parents=True, exist_ok=True)
    PROGRESS_PATH.write_text(build_progress_text(row_list=row_list, now=datetime.now(tz=timezone.utc)), encoding="utf-8")


def build_publish_arguments(public_at: str) -> list[str]:
    """What youtube_upload.py is told about the time: public at once, or private until the planned time."""

    return ["public"] if public_at == AT_ONCE else ["private", public_at]


def read_version_path(answer: str) -> str | None:
    """The path on the PC of the finished version, or nothing when the PC made none."""

    match = re.search(r"^VERSION READY (\S+)$", answer, flags=re.MULTILINE)

    return match.group(1) if match else None


def make_own_version(row: dict) -> str:
    """Let the PC make this channel's own version of the video, and give its path there."""

    answer = subprocess.run(["bash", "scripts/song-videos/make_music_channel_version.sh", "song", row["file"]],
                            cwd=PROGRAM_FOLDER,
                            capture_output=True,
                            text=True,
                            check=False)
    version_path = read_version_path(answer=answer.stdout)
    if version_path is None:
        raise SystemExit(f"STOPPED at {row['video']} ({row['shape']}): {(answer.stdout + answer.stderr)[-900:]}")

    return version_path


def delete_version(version_path: str) -> None:
    windows_path = version_path.replace("/", "\\")
    answer = subprocess.run(["ssh", "-n", "-o", "ConnectTimeout=15", "pc", f"del {windows_path}"], capture_output=True, text=True, check=False)
    if answer.returncode != 0:
        print(f"WARNING: {version_path} is still on the PC", flush=True)


def upload_row(row: dict,
               public_at: str,
               song_type_dict: dict[str, str]) -> str:
    """Upload this channel's own version of one video and give its id; stop the program with YouTube's own words when it gave none."""

    version_path = make_own_version(row=row)
    description = music_channel_version.adapt_text(text=build_description(row=row))
    setting_list = [f"YT_CHANNEL={CHANNEL_NAME}", "YT_STYLE=song", "YT_CHECKED=yes", "YT_ARCHIVE=no",
                    f"YT_TAGS={build_tag_text(row=row, song_type_dict=song_type_dict)}"]
    argument_list = [f"pc:{version_path}", build_title(row=row), description, *build_publish_arguments(public_at=public_at)]
    answer = subprocess.run(["env", *setting_list, "bash", "-c", UPLOAD_SHELL_LINE, "upload", *argument_list],
                            cwd=PROGRAM_FOLDER,
                            capture_output=True,
                            text=True,
                            check=False)
    match = VIDEO_ID_PATTERN.search(answer.stdout)
    if match is None:
        raise SystemExit(f"STOPPED at {row['video']} ({row['shape']}): {(answer.stdout + answer.stderr)[-900:]}")
    delete_version(version_path=version_path)                # after a refusal it stays, so that the next try needs no new one

    return match.group(1)


def find_next_row(row_list: list[dict],
                  first_song: str) -> dict | None:
    """The next video to upload: one of the song named first while it has any left, then the list's own order."""

    waiting_list = [row for row in row_list if row["video_id"] is None and is_for_this_channel(row=row)]

    return next((row for row in waiting_list if row["song"] == first_song), next(iter(waiting_list), None))


def upload_next(video_count: int,
                first_song: str) -> None:

    if first_song and first_song not in [row["song"] for row in load_rows()]:
        raise SystemExit(f"STOPPED: the list has no song {first_song!r}")
    song_type_dict = song_playlists.load_song_types()
    times_dict = json.loads(upload_schedule.TIMES_PATH.read_text(encoding="utf-8"))
    unfinished_video_list = []
    uploaded_count = 0
    while uploaded_count < video_count:
        row_list = drop_replaced_waiting_rows(row_list=load_rows(), finished_text=FINISHED_SONGS_PATH.read_text(encoding="utf-8"))
        ready_row_list = [row for row in row_list if row["video"] not in unfinished_video_list]
        row = find_next_row(row_list=ready_row_list, first_song=first_song)
        if row is None:
            break
        if not is_file_whole(path=row["file"]):
            unfinished_video_list.append(row["video"])       # its long and short video go public together, so both wait
            print(f"WAITS: {row['song']}, the PC cannot read {row['file']} yet", flush=True)
            continue
        public_at = find_next_public_time(row_list=row_list,
                                          row=row,
                                          times_dict=times_dict,
                                          now=datetime.now(tz=timezone.utc))
        video_id = upload_row(row=row, public_at=public_at, song_type_dict=song_type_dict)
        update_row(row=row, change_dict={"video_id": video_id, "public_at": public_at})  # at once: a stop later must not upload it twice
        print(f"{row['song']} ({row['shape']}) https://www.youtube.com/watch?v={video_id} public at {public_at}", flush=True)
        uploaded_count += 1
    row_list = [row for row in load_rows() if is_for_this_channel(row=row)]
    print(f"UPLOADS ENDED: {sum(row['video_id'] is not None for row in row_list)} of {len(row_list)} videos are up")


def upload_song_now(song_title: str) -> None:
    """Upload the waiting videos of one song and make each public at once, whatever the list has planned."""

    current_row_list = drop_replaced_waiting_rows(row_list=load_rows(), finished_text=FINISHED_SONGS_PATH.read_text(encoding="utf-8"))
    song_row_list = [row for row in current_row_list if row["song"] == song_title and row["video_id"] is None and is_for_this_channel(row=row)]
    if not song_row_list:
        raise SystemExit(f"STOPPED: no video of {song_title!r} waits in the list")
    song_type_dict = song_playlists.load_song_types()
    for row in song_row_list:
        if not is_file_whole(path=row["file"]):
            raise SystemExit(f"STOPPED: the PC cannot read {row['file']} yet")
        video_id = upload_row(row=row, public_at=AT_ONCE, song_type_dict=song_type_dict)
        now_text = upload_schedule.format_utc(moment=datetime.now(tz=timezone.utc))
        update_row(row=row, change_dict={"video_id": video_id, "public_at": now_text})  # at once: a stop later must not upload it twice
        print(f"{row['song']} ({row['shape']}) https://www.youtube.com/watch?v={video_id} public now", flush=True)


def shrink_picture(picture_path: Path,
                   folder: Path) -> Path:
    """The picture itself, or a JPG of it in the folder when it is larger than YouTube takes."""

    if picture_path.stat().st_size <= THUMBNAIL_BYTES:
        return picture_path
    small_path = folder / f"{picture_path.stem}.jpg"
    for quality in (92, 85, 75):
        Image.open(picture_path).convert("RGB").save(small_path, quality=quality)
        if small_path.stat().st_size <= THUMBNAIL_BYTES:
            break

    return small_path


def make_channel_picture(picture_path: Path,
                         folder: Path) -> Path:
    """The thumbnail in the look of this channel's own version, in the folder and small enough for YouTube; the picture it is made from stays as it is."""

    own_path = folder / f"{picture_path.stem}-own.jpg"
    music_channel_version.make_picture(picture_path=picture_path, out_path=own_path)

    return shrink_picture(picture_path=own_path, folder=folder)


def finish_rows() -> None:
    row_list = [row for row in load_rows() if is_for_this_channel(row=row)]
    youtube = upload_schedule.open_youtube(channel_name=CHANNEL_NAME, program_folder=PROGRAM_FOLDER)
    uploaded_row_list = [row for row in row_list if row["video_id"]]
    for row in uploaded_row_list:                            # the playlists first: YouTube refuses thumbnails to an unverified channel
        if not row["has_playlists"]:
            song_playlists.place_video(youtube=youtube, video_id=row["video_id"], song_title=row["song"], shape=row["shape"])
            update_row(row=row, change_dict={"has_playlists": True})
    for row in uploaded_row_list:
        ending = "-tall-cover.png" if row["shape"] == "short" else "-thumbnail.jpg"
        picture_path = TEXT_FOLDER / f"{row['video']}{ending}"
        if not row["has_thumbnail"] and picture_path.is_file():
            with tempfile.TemporaryDirectory() as folder:
                own_path = make_channel_picture(picture_path=picture_path, folder=Path(folder))
                subprocess.run(["env", f"YT_CHANNEL={CHANNEL_NAME}", ".venv/bin/python", "scripts/youtube_upload.py",
                                "thumbnail", row["video_id"], str(own_path)],
                               cwd=PROGRAM_FOLDER,
                               check=True)
            update_row(row=row, change_dict={"has_thumbnail": True})
        if not row["has_thumbnail"]:
            print(f"no picture for {row['video']} ({row['shape']}): {picture_path.name} is missing")
    done_count = sum(row["has_thumbnail"] and row["has_playlists"] for row in row_list)
    print(f"FINISHED: {done_count} of {len(row_list)} videos have their thumbnail and playlists")


def forget_deleted_videos(row_list: list[dict],
                          channel_id_list: list[str]) -> list[dict]:
    """The list with every video that was deleted on the channel waiting again: with no link, no day, no thumbnail and no playlist."""

    nothing_done = {"video_id": None, "public_at": None, "has_thumbnail": False, "has_playlists": False}

    return [{**row, **nothing_done} if row["video_id"] and row["video_id"] not in channel_id_list else row for row in row_list]


def find_song_videos(row_list: list[dict],
                     entry_list: list[dict]) -> list[dict]:
    """The public and planned videos of the list's songs on other channels, the one viewers see first at the start."""

    title_start_list = tuple(f"{row['song']}{ending}".lower() for row in row_list for ending in (" - ", " by "))
    found_list = [entry for entry in entry_list
                  if entry["state"] in upload_schedule.TAKEN_STATE_LIST and entry["title"].lower().startswith(title_start_list)]

    return sorted(found_list, key=lambda entry: entry["public_at"])


def update_text(channel_name: str,
                video_id: str,
                title: str,
                description: str) -> None:
    login_name = "" if channel_name == upload_schedule.FIRST_CHANNEL_NAME else channel_name
    subprocess.run(["env", f"YT_CHANNEL={login_name}", "YT_CHECKED=yes", ".venv/bin/python", "scripts/youtube_upload.py",
                    "update", video_id, title, description],
                   cwd=PROGRAM_FOLDER,
                   check=True)


def advertise_on_other_channels() -> None:
    """Every song video on another YouTube channel advertises this one: its text opens with this channel's name and address."""

    advertising_line = json.loads(CHANNELS_PATH.read_text(encoding="utf-8"))[CHANNEL_NAME]["advertising_line"]
    entry_list, description_dict = read_other_channel_videos()
    song_video_list = find_song_videos(row_list=load_rows(), entry_list=entry_list)
    changed_count = 0
    for entry in song_video_list:
        description = description_dict[entry["id"]]
        if advertising_line not in description:
            update_text(channel_name=entry["channel"],
                        video_id=entry["id"],
                        title=entry["title"],
                        description=f"{advertising_line}\n\n{description}")
            changed_count += 1
    print(f"ADVERTISED: {changed_count} texts changed, all {len(song_video_list)} song videos on other channels name this channel")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    command_parsers = parser.add_subparsers(dest="command", required=True)
    plan_parser = command_parsers.add_parser("plan")
    plan_parser.add_argument("--song", action="append", default=[], help="a new song whose videos were looked at; give it once for each song")
    command_parsers.add_parser("order")
    upload_parser = command_parsers.add_parser("upload")
    upload_parser.add_argument("--count", type=int, default=10)
    upload_parser.add_argument("--first", default="", help="the title of the song whose videos go up before all others")
    upload_parser.add_argument("--now", default="", metavar="SONG", help="the title of a song: only its waiting videos go up, public at once")
    command_parsers.add_parser("finish")
    command_parsers.add_parser("advertise")
    command_parsers.add_parser("forget")
    command_parsers.add_parser("list")
    arguments = parser.parse_args()

    if arguments.command == "plan":
        other_song_list = json.loads(OTHER_SONGS_PATH.read_text(encoding="utf-8"))
        found_row_list = build_row_list(path_list=read_pc_paths(), song_type_dict=song_playlists.load_song_types())
        current_row_list = drop_replaced_videos(row_list=found_row_list, finished_text=FINISHED_SONGS_PATH.read_text(encoding="utf-8"))
        new_row_list = [row for row in current_row_list if row["song"] not in other_song_list]
        checked_row_list = keep_checked_songs(new_row_list=new_row_list, old_row_list=load_rows(), checked_song_list=arguments.song)
        sort_list(new_row_list=checked_row_list)
        for song in sorted({row["song"] for row in new_row_list if row not in checked_row_list}):
            print(f"NOT ADDED: {song}. Look at its videos, then name it with --song")
    elif arguments.command == "order":
        sort_list(new_row_list=[])
    elif arguments.command == "upload":
        if arguments.now:
            upload_song_now(song_title=arguments.now)
        else:
            upload_next(video_count=arguments.count, first_song=arguments.first)
        return
    elif arguments.command == "finish":
        finish_rows()
        return
    elif arguments.command == "advertise":
        advertise_on_other_channels()
        return
    elif arguments.command == "forget":
        video_list = upload_schedule.read_youtube_videos(channel_name=CHANNEL_NAME, program_folder=PROGRAM_FOLDER)
        channel_id_list = [video["id"] for video in video_list]
        change_list(change=lambda row_list: forget_deleted_videos(row_list=row_list, channel_id_list=channel_id_list))
        print(f"{len(channel_id_list)} videos are on the channel")
    row_list = load_rows()
    save_progress(row_list=row_list)
    for number, row in enumerate(row_list, start=1):
        print(number, row["song"], row["shape"], row["file"], row["public_at"] or "waits", row["video_id"] or "")


if __name__ == "__main__":
    main()
