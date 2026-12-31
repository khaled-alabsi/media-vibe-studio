"""The list of song videos for the music channel: each song's long and short video once, the 8K file when there is one, no dropped
song, a song's two videos public together and one such pair every 6 hours."""

import importlib.util
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from support import harness

PROGRAM_FOLDER = Path(__file__).resolve().parents[2]
SCRIPT_PATH = PROGRAM_FOLDER / "scripts" / "song-videos" / "fill_music_channel.py"
SONG_TYPE_DICT = {"Venom": "Techno metal", "Über den Zaun": "Deutschrock", "Freedom": "Techno rock", "Freedom (Forged)": "Techno rock",
                  "Break the Cage": "Techno rock"}
TIMES_DICT = {"channels": {"pj-absi": {"platform": "youtube", "audience_zone": "America/New_York"}},
              "tables": {"youtube-long": {"Friday": "12:00", "Saturday": "12:00"}, "youtube-short": {"Friday": "16:00", "Saturday": "19:00"}}}


def _load_script():
    """Give me the script loaded as a module, its texts read from a folder of the test; None without the private folder it needs."""

    if not (PROGRAM_FOLDER / "internal" / "works" / "song-library" / "song_playlists.py").is_file():
        return None
    spec = importlib.util.spec_from_file_location("fill_music_channel_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.TEXT_FOLDER = Path(tempfile.mkdtemp())
    for video_name in ("venom-serpent", "ueber-den-zaun-sheep", "freedom-forged-city", "break-the-cage-hero"):
        (module.TEXT_FOLDER / f"{video_name}.txt").write_text("Fonts: Inter, in the watermark.", encoding="utf-8")
    module.FINISHED_SONGS_PATH = module.TEXT_FOLDER / "finished-songs.txt"       # empty, so that no test reads the real list
    module.FINISHED_SONGS_PATH.write_text("", encoding="utf-8")

    return module


def test_each_song_gets_its_long_and_short_video_once_and_a_dropped_song_none():
    script = _load_script()
    if script is None:
        return
    path_list = ["D:/8k/venom-serpent-8k.mp4", "D:/8k/venom-serpent-8k-mvs.mp4", "D:/out/venom-serpent.mp4", "D:/out/venom-serpent-tall.mp4",
                 "D:/out/venom-serpent-tall-tiktok.mp4", "D:/out/ueber-den-zaun-sheep-tall.mp4", "D:/out/freedom-forged-city.mp4",
                 "D:/out/break-the-cage-hero.mp4", "D:/films/venom-serpent.mp4", "D:/films/ship-2.mp4"]

    row_list = script.build_row_list(path_list=path_list, song_type_dict=SONG_TYPE_DICT)

    found_list = [(row["song"], row["shape"], row["file"]) for row in row_list]
    wanted_list = [("Venom", "long", "D:/8k/venom-serpent-8k.mp4"),
                   ("Venom", "short", "D:/out/venom-serpent-tall.mp4"),
                   ("Über den Zaun", "short", "D:/out/ueber-den-zaun-sheep-tall.mp4"),
                   ("Freedom (Forged)", "long", "D:/out/freedom-forged-city.mp4")]
    harness.check("every song video once, the 8K file first, no watermarked copy", found_list == wanted_list, str(found_list))


def test_an_uploaded_video_keeps_its_row_and_a_waiting_one_takes_its_8k_file():
    script = _load_script()
    if script is None:
        return
    old_list = [{"video": "a", "shape": "long", "file": "a.mp4", "video_id": "up"}, {"video": "b", "shape": "long", "file": "b.mp4", "video_id": None}]
    new_list = [{"video": name, "shape": "long", "file": f"{name}-8k.mp4", "video_id": None} for name in ("c", "b", "a")]

    merged_list = script.merge_rows(old_row_list=old_list, new_row_list=new_list)

    found_list = [(row["file"], row["video_id"]) for row in merged_list]
    harness.check("the uploaded one unchanged, the waiting one in 8K, the new one last",
                  found_list == [("a.mp4", "up"), ("b-8k.mp4", None), ("c-8k.mp4", None)], str(found_list))


def test_a_song_s_two_videos_go_public_together_and_the_next_pair_6_hours_later():
    script = _load_script()
    if script is None:
        return
    now = datetime(2026, 12, 25, 1, 0, tzinfo=timezone.utc)
    planned_list = [{"video": "a", "public_at": "2026-12-25T17:00:00Z"}, {"video": "a", "public_at": None}, {"video": "b", "public_at": None}]

    partner_time = script.find_next_public_time(row_list=planned_list, row=planned_list[1], times_dict=TIMES_DICT, now=now)
    next_time = script.find_next_public_time(row_list=planned_list, row=planned_list[2], times_dict=TIMES_DICT, now=now)

    harness.check("the short at its long video's time", partner_time == "2026-12-25T17:00:00Z", partner_time)
    harness.check("the next pair 6 hours later", next_time == "2026-12-25T23:00:00Z", next_time)


def test_a_time_already_passed_is_never_planned():
    script = _load_script()
    if script is None:
        return
    late = datetime(2026, 12, 26, 1, 0, tzinfo=timezone.utc)
    planned_list = [{"video": "a", "public_at": "2026-12-25T17:00:00Z"}, {"video": "a", "public_at": None}, {"video": "b", "public_at": None}]
    earliest_time = script.upload_schedule.format_utc(moment=late + script.upload_schedule.UPLOAD_LEAD)

    first_time = script.find_next_public_time(row_list=[], row={"video": "a"}, times_dict=TIMES_DICT,
                                              now=datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc))
    partner_time = script.find_next_public_time(row_list=planned_list, row=planned_list[1], times_dict=TIMES_DICT, now=late)
    next_time = script.find_next_public_time(row_list=planned_list, row=planned_list[2], times_dict=TIMES_DICT, now=late)

    harness.check("the first pair of all takes the day's best hour", first_time == "2026-12-25T17:00:00Z", first_time)
    harness.check("a late short goes public as soon as possible", partner_time == earliest_time, partner_time)
    harness.check("a missed time moves on in steps of 6 hours", next_time == "2026-12-26T05:00:00Z", next_time)


def test_each_long_video_stands_right_before_its_short_and_a_begun_pair_first():
    script = _load_script()
    if script is None:
        return
    row_list = [{"video": "plain", "shape": "long", "file": "plain.mp4", "video_id": None},
                {"video": "sharp", "shape": "short", "file": "sharp-tall.mp4", "video_id": None},
                {"video": "begun", "shape": "short", "file": "begun-tall.mp4", "video_id": None},
                {"video": "sharp", "shape": "long", "file": "sharp-8k.mp4", "video_id": None},
                {"video": "begun", "shape": "long", "file": "begun.mp4", "video_id": "up"}]

    found_list = [(row["video"], row["shape"]) for row in script.order_rows(row_list=row_list)]

    wanted_list = [("begun", "long"), ("begun", "short"), ("sharp", "long"), ("sharp", "short"), ("plain", "long")]
    harness.check("the begun pair, the 8K pair, the other video", found_list == wanted_list, str(found_list))


def test_the_progress_file_counts_the_videos_and_gives_one_line_per_song():
    script = _load_script()
    if script is None:
        return
    empty_dict = {"public_at": None, "video_id": None, "has_thumbnail": False, "has_playlists": False}
    row_list = [{**empty_dict, "video": "a", "song": "Venom", "shape": "long", "public_at": "2026-12-25T17:00:00Z", "video_id": "id-1",
                 "has_thumbnail": True},
                {**empty_dict, "video": "a", "song": "Venom", "shape": "short"},
                {**empty_dict, "video": "b", "song": "Freedom", "shape": "long"}]

    text = script.build_progress_text(row_list=row_list, now=datetime(2026, 12, 25, 1, 0, tzinfo=timezone.utc))

    for line in ("Last updated: 2026-12-25 02:00 (all times are German time)",
                 "| Videos uploaded | 1 of 3 |",
                 "| Thumbnails set | 1 of 3 |",
                 "| Videos in their playlists | 0 of 3 |",
                 "| 1 | Venom | 2026-12-25 18:00 | https://www.youtube.com/watch?v=id-1 | waits |",
                 "| 2 | Freedom | not planned yet | waits | waits |"):
        harness.check(f"the line {line}", line in text.splitlines(), text)


def test_two_commands_at_once_keep_each_other_s_changes():
    script = _load_script()
    if script is None:
        return
    script.LIST_PATH = script.TEXT_FOLDER / "list.json"
    script.PROGRESS_PATH = script.TEXT_FOLDER / "progress" / "TASK.md"
    empty_dict = {"song": "Venom", "public_at": None, "video_id": None, "has_thumbnail": False, "has_playlists": False}
    script.save_rows(row_list=[{**empty_dict, "video": "a", "shape": "long"}, {**empty_dict, "video": "a", "shape": "short"}])
    upload_list, finish_list = script.load_rows(), script.load_rows()

    script.update_row(row=finish_list[0], change_dict={"has_thumbnail": True})
    script.update_row(row=upload_list[1], change_dict={"video_id": "id-2"})

    found_list = [(row["shape"], row["video_id"], row["has_thumbnail"]) for row in script.load_rows()]
    harness.check("both changes are in the list", found_list == [("long", None, True), ("short", "id-2", False)], str(found_list))


def test_every_song_video_elsewhere_names_the_music_channel_once():
    script = _load_script()
    if script is None:
        return
    script.LIST_PATH = script.TEXT_FOLDER / "list.json"
    script.PROGRESS_PATH = script.TEXT_FOLDER / "progress" / "TASK.md"
    empty_dict = {"public_at": None, "video_id": None, "has_thumbnail": False, "has_playlists": False}
    script.save_rows(row_list=[{**empty_dict, "video": "a", "song": "Venom", "shape": "long"}])
    line = "More music on the channel PJ ABSI: https://www.youtube.com/@pjabsi"
    entry_list = [{"channel": "media-vibe-studios", "id": name, "title": title, "state": "scheduled", "public_at": public_at}
                  for name, title, public_at in (("long", "Venom - PJ ABSI", "2027-02-01T00:00:00Z"),
                                                 ("short", "Venom by PJ ABSI: a snake", "2027-01-01T00:00:00Z"),
                                                 ("has the line", "Venom - PJ ABSI", "2027-01-01T00:00:00Z"),
                                                 ("actor", "Who is Venom", "2027-01-01T00:00:00Z"))]
    video_list = [{"id": entry["id"], "snippet": {"description": f"{line}\n\nold" if entry["id"] == "has the line" else "text"}} for entry in entry_list]
    read_list, call_list = [], []
    old_function_dict = {name: getattr(script.upload_schedule, name) for name in ("read_youtube_videos", "build_youtube_entry_list")}
    script.upload_schedule.read_youtube_videos = lambda channel_name, program_folder: read_list.append(channel_name) or video_list
    script.upload_schedule.build_youtube_entry_list = lambda channel_name, video_list: entry_list if channel_name == "media-vibe-studios" else []
    script.update_text = lambda channel_name, video_id, title, description: call_list.append((channel_name, video_id, title, description))
    try:
        script.advertise_on_other_channels()
    finally:
        for name, function in old_function_dict.items():
            setattr(script.upload_schedule, name, function)

    wanted_list = [("media-vibe-studios", "short", "Venom by PJ ABSI: a snake", f"{line}\n\ntext"),
                   ("media-vibe-studios", "long", "Venom - PJ ABSI", f"{line}\n\ntext")]
    harness.check("both song videos, the earlier one first, and no other video", call_list == wanted_list, str(call_list))
    harness.check("TikTok and the music channel are not read", "tiktok" not in read_list and "pj-absi" not in read_list, str(read_list))


def test_only_public_and_planned_videos_of_the_list_s_songs_are_found():
    script = _load_script()
    if script is None:
        return
    entry_list = [{"id": "song", "title": "Freedom - PJ ABSI", "state": "public", "public_at": "2027-01-01T00:00:00Z"},
                  {"id": "other song", "title": "Freedom (Forged) - PJ ABSI", "state": "public", "public_at": "2027-01-01T00:00:00Z"},
                  {"id": "private", "title": "Freedom - PJ ABSI", "state": "private", "public_at": None}]

    found_list = script.find_song_videos(row_list=[{"song": "Freedom"}], entry_list=entry_list)

    harness.check("only the public video of the song", [entry["id"] for entry in found_list] == ["song"], str(found_list))


def test_a_video_on_another_youtube_channel_is_marked_and_stands_last():
    script = _load_script()
    if script is None:
        return
    row_list = [{"video": f"{song.lower()}-film", "song": song, "shape": shape, "file": "a.mp4", "video_id": video_id, "public_at": None,
                 "has_thumbnail": False, "has_playlists": False}
                for song, shape, video_id in (("Venom", "long", None), ("Venom", "short", None), ("Freedom", "short", "here"), ("Scream", "short", None))]
    entry_list = [{"platform": platform, "channel": channel, "title": title, "shape": "short", "state": "scheduled",
                   "public_at": "2027-01-01T00:00:00Z", "link": "other-link"}
                  for platform, channel, title in (("youtube", "media-vibe-studios", "Venom by PJ ABSI: a snake"),
                                                   ("youtube", "media-vibe-studios", "Freedom - PJ ABSI"),
                                                   ("youtube", "pj-absi", "Scream - PJ ABSI"),
                                                   ("tiktok", "tiktok", "Scream - PJ ABSI"))]

    ordered_list = script.order_rows(row_list=script.mark_videos_elsewhere(row_list=row_list, entry_list=entry_list))
    text = script.build_progress_text(row_list=ordered_list, now=datetime(2026, 12, 25, tzinfo=timezone.utc))

    waiting_list = [(row["song"], row["shape"]) for row in ordered_list if row["video_id"] is None and script.is_for_this_channel(row=row)]
    harness.check("only the video on another YouTube channel is held back",
                  sorted(waiting_list) == [("Scream", "short"), ("Venom", "long")],
                  str(waiting_list))
    harness.check("it stands last", (ordered_list[-1]["song"], ordered_list[-1]["shape"]) == ("Venom", "short"), str(ordered_list[-1]))
    harness.check("the progress file counts it apart and names its channel",
                  "| Videos uploaded | 1 of 3 |" in text and "on Media Vibe Studios: other-link" in text and "1 videos stay" in text,
                  text)


def test_a_waiting_video_stays_in_the_list_while_the_one_channel_rule_is_off():
    script = _load_script()
    if script is None:
        return
    script.LIST_PATH = script.TEXT_FOLDER / "list.json"
    script.PROGRESS_PATH = script.TEXT_FOLDER / "progress" / "TASK.md"
    script.CHANNELS_PATH = script.TEXT_FOLDER / "channels.json"
    empty_dict = {"file": "a.mp4", "public_at": None, "video_id": None, "has_thumbnail": False, "has_playlists": False}
    old_mark_dict = {"channel": "media-vibe-studios", "link": "old-link"}
    entry_list = [{"platform": "youtube", "channel": "media-vibe-studios", "title": "Venom - PJ ABSI", "shape": "long", "state": "scheduled",
                   "public_at": "2027-01-01T00:00:00Z", "link": "new-link"}]
    script.read_other_channel_videos = lambda: (entry_list, {})

    waiting_dict = {}
    for is_on in (False, True):
        script.CHANNELS_PATH.write_text(json.dumps({"pj-absi": {"is_videos_only_here_on": is_on}}), encoding="utf-8")
        script.save_rows(row_list=[{**empty_dict, "video": "a", "song": "Venom", "shape": "long"},
                                   {**empty_dict, "video": "b", "song": "Freedom", "shape": "long", "elsewhere": old_mark_dict}])
        if is_on:
            script.save_rows(row_list=script.load_rows()[:1])
        script.sort_list(new_row_list=[])
        waiting_dict[is_on] = [row["song"] for row in script.load_rows() if script.is_for_this_channel(row=row)]

    harness.check("off: the song also planned on the other channel still goes up here, the one marked before stays away",
                  waiting_dict[False] == ["Venom"],
                  str(waiting_dict))
    harness.check("on: it is held back", waiting_dict[True] == [], str(waiting_dict))


def test_a_video_public_on_another_channel_since_an_earlier_day_is_held_back_defect():
    # Defect: a Short public on the other channel since the day before lost its mark, and would have gone up on this channel too.
    # Fix: the marks come from the channels' whole lists of videos, not from the upload record, which holds today and later only.
    script = _load_script()
    if script is None:
        return
    script.CHANNELS_PATH = script.TEXT_FOLDER / "channels.json"
    script.CHANNELS_PATH.write_text(json.dumps({"pj-absi": {"is_videos_only_here_on": True}}), encoding="utf-8")
    script.LIST_PATH = script.TEXT_FOLDER / "list.json"
    script.PROGRESS_PATH = script.TEXT_FOLDER / "progress" / "TASK.md"
    empty_dict = {"file": "a.mp4", "public_at": None, "video_id": None, "has_thumbnail": False, "has_playlists": False}
    script.save_rows(row_list=[{**empty_dict, "video": "a", "song": "Venom", "shape": shape} for shape in ("long", "short")])
    video = {"id": "old-short",
             "snippet": {"title": "Venom - PJ ABSI", "description": "text", "publishedAt": "2020-01-01T00:00:00Z"},
             "status": {"privacyStatus": "public"},
             "contentDetails": {"duration": "PT3M"},
             "fileDetails": {"videoStreams": [{"heightPixels": "1920", "widthPixels": "1080"}]}}
    old_record_path, old_function = script.upload_schedule.RECORD_PATH, script.upload_schedule.read_youtube_videos
    script.upload_schedule.RECORD_PATH = script.TEXT_FOLDER / "schedule.json"
    script.upload_schedule.RECORD_PATH.write_text('{"entries": []}', encoding="utf-8")
    script.upload_schedule.read_youtube_videos = lambda channel_name, program_folder: [video] if channel_name == "media-vibe-studios" else []
    try:
        script.sort_list(new_row_list=[])
    finally:
        script.upload_schedule.RECORD_PATH, script.upload_schedule.read_youtube_videos = old_record_path, old_function

    link_dict = {row["shape"]: (row["elsewhere"] or {}).get("link") for row in script.load_rows()}
    harness.check("the short is held back and the long video is not",
                  link_dict == {"long": None, "short": "https://www.youtube.com/watch?v=old-short"},
                  str(link_dict))


def test_a_new_song_nobody_looked_at_stays_out_of_the_list_defect():
    # Defect: planning one finished song also put two songs into the list whose videos nobody had looked at yet.
    # Fix: a new song comes in only when it is named; the songs in the list keep taking their newer files.
    script = _load_script()
    if script is None:
        return
    new_row_list = [{"song": song} for song in ("Venom", "Freedom", "Scream")]

    kept_list = script.keep_checked_songs(new_row_list=new_row_list, old_row_list=[{"song": "Venom"}], checked_song_list=["Scream"])

    harness.check("the song of the list and the named one", [row["song"] for row in kept_list] == ["Venom", "Scream"], str(kept_list))


def test_a_song_s_replaced_video_stays_out_of_the_list_defect():
    # Defect: a song got a second video in place of its first one, and planning it put both into the list, so the channel would have got it twice.
    # Fix: of a song with several videos on the PC only the one in the list of finished songs comes in.
    script = _load_script()
    if script is None:
        return
    row_list = [{"song": song, "video": video} for song, video in (("Acid Basement", "acid-basement-laserflood"), ("Acid Basement", "acid-basement-speakerwalls"),
                                                                    ("Venom", "venom-snakepit"))]

    kept_list = script.drop_replaced_videos(row_list=row_list, finished_text="freedom marbles\nacid-basement laserflood\n")

    kept_video_list = [row["video"] for row in kept_list]
    harness.check("the finished video, and the song that is in no list yet", kept_video_list == ["acid-basement-laserflood", "venom-snakepit"], str(kept_video_list))


def test_a_waiting_video_with_a_replaced_picture_never_goes_up_defect():
    # Defect: a song in the list got a new picture, and its old video went on waiting beside the new one: the channel would have got the old one first.
    # Fix: a waiting video leaves once the list of finished songs names another picture for its song, also while the new one is not drawn yet.
    script = _load_script()
    if script is None:
        return
    folder = Path(tempfile.mkdtemp())
    script.LIST_PATH, script.FINISHED_SONGS_PATH = folder / "list.json", folder / "finished.txt"
    script.FINISHED_SONGS_PATH.write_text("venom newsnake\nfreedom city\n", encoding="utf-8")
    saved_row_list = [{"video": video, "song": song, "shape": "long", "file": video, "public_at": None, "video_id": video_id}
                      for video, song, video_id in (("venom-serpent", "Venom", "up"), ("venom-oldsnake", "Venom", None),
                                                    ("freedom-city", "Freedom", None), ("unlisted-sea", "Unlisted", None))]
    script.LIST_PATH.write_text(json.dumps(saved_row_list), encoding="utf-8")
    script.save_progress = lambda row_list: None
    script.is_file_whole = lambda path: True
    script.song_playlists.load_song_types = lambda: SONG_TYPE_DICT
    script.find_next_public_time = lambda **_: "2027-01-01T05:00:00Z"
    asked_list = []
    script.upload_row = lambda row, public_at, song_type_dict: asked_list.append(row["video"]) or "new-id"

    script.upload_next(video_count=5, first_song="")
    script.CHANNELS_PATH = folder / "channels.json"
    script.CHANNELS_PATH.write_text(json.dumps({"pj-absi": {"is_videos_only_here_on": False}}), encoding="utf-8")
    script.sort_list(new_row_list=[])

    kept_video_list = [row["video"] for row in script.load_rows()]
    harness.check("the old picture never goes up", asked_list == ["freedom-city", "unlisted-sea"], str(asked_list))
    harness.check("the list drops it and keeps the one that is up", sorted(kept_video_list) == ["freedom-city", "unlisted-sea", "venom-serpent"], str(kept_video_list))


def test_the_song_named_first_goes_up_before_the_others():
    script = _load_script()
    if script is None:
        return
    row_list = [{"song": song, "shape": shape, "video_id": video_id, "elsewhere": elsewhere}
                for song, shape, video_id, elsewhere in (("Venom", "long", None, None), ("Freedom", "long", "up", None),
                                                         ("Freedom", "short", None, None), ("Scream", "short", None, {"channel": "x"}))]

    found_list = [script.find_next_row(row_list=row_list, first_song=song) for song in ("Freedom", "Scream", "")]

    harness.check("the named song's waiting video, else the list's first; never one that stays elsewhere",
                  [row["song"] for row in found_list] == ["Freedom", "Venom", "Venom"] and found_list[0]["shape"] == "short",
                  str(found_list))


def test_a_song_whose_file_is_still_drawn_waits_and_the_next_song_goes_up_defect():
    # The defect: the upload of every song stopped at a song whose 8K file the PC was still drawing.
    # The fix: such a song waits with both its videos, and the next song goes up.
    script = _load_script()
    if script is None:
        return
    row_list = [{"video": f"{song.lower()}-a", "song": song, "shape": shape, "file": f"D:/{song}-{shape}.mp4", "public_at": None, "video_id": None}
                for song in ("Freedom", "Venom") for shape in ("long", "short")]
    script.LIST_PATH = Path(tempfile.mkdtemp()) / "list.json"
    script.LIST_PATH.write_text(json.dumps(row_list), encoding="utf-8")
    script.save_progress = lambda row_list: None
    script.is_file_whole = lambda path: path != "D:/Freedom-long.mp4"
    script.find_next_public_time = lambda **_: "2026-12-26T00:00:00Z"
    script.upload_row = lambda row, public_at, song_type_dict: f"id-{row['song']}-{row['shape']}"

    script.upload_next(video_count=4, first_song="Freedom")

    found_dict = {f"{row['song']} {row['shape']}": row["video_id"] for row in script.load_rows()}
    harness.check("both videos of the unfinished song wait and the other song is up",
                  found_dict == {"Freedom long": None, "Freedom short": None, "Venom long": "id-Venom-long", "Venom short": "id-Venom-short"},
                  str(found_dict))


def test_a_video_deleted_on_the_channel_waits_again_and_the_others_stay():
    script = _load_script()
    if script is None:
        return
    done = {"has_thumbnail": True, "has_playlists": True, "public_at": "2026-12-29T17:40:22Z"}
    row_list = [{"video": "a", "video_id": "gone", **done}, {"video": "b", "video_id": "there", **done}, {"video": "c", "video_id": None, "public_at": None}]

    new_row_list = script.forget_deleted_videos(row_list=row_list, channel_id_list=["there"])

    harness.check("the deleted one has no link, no day, no thumbnail and no playlist",
                  new_row_list[0] == {"video": "a", "video_id": None, "public_at": None, "has_thumbnail": False, "has_playlists": False}, str(new_row_list[0]))
    harness.check("the one on the channel and the waiting one stay as they are", new_row_list[1:] == row_list[1:], str(new_row_list))


def test_the_path_of_the_channels_own_version_is_read_only_when_it_is_ready():
    script = _load_script()
    if script is None:
        return
    ready = script.read_version_path(answer="colours: sea\nVERSION MADE D:\\a-begun.mp4 163.6 s\nVERSION READY D:/music-channel-versions/a.mp4\n")
    harness.check("the ready version's path is found", ready == "D:/music-channel-versions/a.mp4", str(ready))
    harness.check("a version that was not finished is none", script.read_version_path(answer="VERSION MADE D:\\a-begun.mp4\nSTOPPED: no name\n") is None, "")


def test_a_song_named_with_now_goes_public_at_once_and_no_other():
    script = _load_script()
    if script is None:
        return
    saved_row_list = [{"video": "venom-serpent", "song": "Venom", "shape": "short", "file": "a", "public_at": "2026-12-29T17:40:22Z", "video_id": "up"},
                      {"video": "venom-serpent", "song": "Venom", "shape": "long", "file": "b", "public_at": None, "video_id": None},
                      {"video": "freedom-city", "song": "Freedom", "shape": "long", "file": "c", "public_at": None, "video_id": None}]
    script.LIST_PATH = Path(tempfile.mkdtemp()) / "list.json"
    script.LIST_PATH.write_text(json.dumps(saved_row_list), encoding="utf-8")
    script.save_progress = lambda row_list: None
    script.is_file_whole = lambda path: True
    script.song_playlists.load_song_types = lambda: SONG_TYPE_DICT
    asked_list = []
    script.upload_row = lambda row, public_at, song_type_dict: asked_list.append((row["song"], row["shape"], public_at)) or "new-id"

    script.upload_song_now(song_title="Venom")

    row_list = script.load_rows()
    harness.check("only the named song's waiting video goes up, public at once", asked_list == [("Venom", "long", script.AT_ONCE)], str(asked_list))
    harness.check("its link stands in the list, and the other song still waits",
                  [row["video_id"] for row in row_list] == ["up", "new-id", None],
                  str(row_list))
    script.upload_schedule.parse_utc(text=row_list[1]["public_at"])      # the row holds a real time, which later pairs are planned from
    harness.check("YouTube is told public with no time", script.build_publish_arguments(public_at=script.AT_ONCE) == ["public"], "")
    harness.check("a planned video stays private until its time",
                  script.build_publish_arguments(public_at="2027-01-01T05:00:00Z") == ["private", "2027-01-01T05:00:00Z"],
                  "")


def test_a_refused_thumbnail_keeps_no_video_out_of_its_playlists_defect():
    # Defect: YouTube refused the first thumbnail of the unverified channel, and no video got its playlists.
    # Fix: every video gets its playlists before the first thumbnail is sent.
    script = _load_script()
    if script is None:
        return
    script.LIST_PATH = script.TEXT_FOLDER / "list.json"
    script.PROGRESS_PATH = script.TEXT_FOLDER / "progress" / "TASK.md"
    script.save_rows(row_list=[{"video": name, "song": "Venom", "shape": "long", "file": "a.mp4", "public_at": "2027-01-01T00:00:00Z",
                                "video_id": f"id-{name}", "has_thumbnail": False, "has_playlists": False} for name in ("a", "b")])
    (script.TEXT_FOLDER / "a-thumbnail.jpg").write_bytes(b"picture")

    def refuse_thumbnail(*arguments, **settings):
        raise script.subprocess.CalledProcessError(returncode=1, cmd="thumbnail")

    old_run, old_open, old_place = script.subprocess.run, script.upload_schedule.open_youtube, script.song_playlists.place_video
    script.subprocess.run = refuse_thumbnail
    script.upload_schedule.open_youtube = lambda channel_name, program_folder: None
    script.song_playlists.place_video = lambda youtube, video_id, song_title, shape: None
    was_refused = False
    try:
        script.finish_rows()
    except script.subprocess.CalledProcessError:
        was_refused = True
    finally:
        script.subprocess.run, script.upload_schedule.open_youtube, script.song_playlists.place_video = old_run, old_open, old_place

    found_list = [(row["has_playlists"], row["has_thumbnail"]) for row in script.load_rows()]
    harness.check("both videos are in their playlists, none has a thumbnail, and the refusal is not hidden",
                  found_list == [(True, False), (True, False)] and was_refused,
                  str(found_list))


def test_a_picture_too_large_for_youtube_becomes_a_smaller_jpg():
    script = _load_script()
    if script is None:
        return
    folder = Path(tempfile.mkdtemp())
    script.Image.effect_noise((1080, 1920), 90).convert("RGB").save(folder / "cover.png")
    script.Image.new("RGB", (1080, 1920)).save(folder / "plain.png")

    small_path = script.shrink_picture(picture_path=folder / "cover.png", folder=folder)
    plain_path = script.shrink_picture(picture_path=folder / "plain.png", folder=folder)

    harness.check("the large cover is under YouTube's limit",
                  small_path.suffix == ".jpg" and small_path.stat().st_size <= script.THUMBNAIL_BYTES,
                  f"{small_path} {small_path.stat().st_size}")
    harness.check("a small cover is sent as it is", plain_path.name == "plain.png", str(plain_path))


def test_the_description_names_no_watermark():
    script = _load_script()
    if script is None:
        return
    watermark_credit = "Inter (SIL Open Font License 1.1), in the watermark."
    (script.TEXT_FOLDER / "a.txt").write_text(f"Voice: none.\nFonts: {watermark_credit}\n\nDISCLAIMER", encoding="utf-8")
    (script.TEXT_FOLDER / "b.txt").write_text(f"Fonts: Georgia (Microsoft), on the bell. {watermark_credit}\n", encoding="utf-8")

    (script.TEXT_FOLDER / "c.txt").write_text("Fonts: Inter (SIL Open Font License 1.1), in the watermark; Georgia (Microsoft), on the map.\n",
                                              encoding="utf-8")

    first_font_text = script.build_description(row={"video": "c", "song": "C", "shape": "long"})
    harness.check("a font named after the watermark's keeps its credit", first_font_text == "Fonts: Georgia (Microsoft), on the map.\n",
                  first_font_text)
    only_watermark_text = script.build_description(row={"video": "a", "song": "A", "shape": "long"})
    two_font_text = script.build_description(row={"video": "b", "song": "B", "shape": "long"})

    harness.check("a line with the watermark's font alone leaves", only_watermark_text == "Voice: none.\n\nDISCLAIMER", only_watermark_text)
    harness.check("another font keeps its credit", two_font_text == "Fonts: Georgia (Microsoft), on the bell.\n", two_font_text)
