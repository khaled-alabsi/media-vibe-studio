"""The list of song videos for the music channel: each song's long and short video once, the 8K file when there is one, no dropped
song, a song's two videos public together and one such pair every 6 hours."""

import importlib.util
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


def test_a_short_elsewhere_becomes_a_teaser_and_a_long_copy_goes_private_once_its_video_is_up():
    script = _load_script()
    if script is None:
        return
    script.LIST_PATH = script.TEXT_FOLDER / "list.json"
    script.PROGRESS_PATH = script.TEXT_FOLDER / "progress" / "TASK.md"
    empty_dict = {"public_at": None, "video_id": None, "has_thumbnail": False, "has_playlists": False}
    script.save_rows(row_list=[{**empty_dict, "video": "a", "song": "Venom", "shape": "long", "video_id": "up"},
                               {**empty_dict, "video": "a", "song": "Venom", "shape": "short"},
                               {**empty_dict, "video": "b", "song": "Freedom", "shape": "long"}])
    line = "More music on the channel PJ ABSI: https://www.youtube.com/@pjabsi"
    entry_list = [{"channel": "media-vibe-studios", "id": name, "title": title, "shape": shape, "state": "scheduled", "public_at": "2027-01-01T00:00:00Z"}
                  for name, title, shape in (("venom-long", "Venom - PJ ABSI", "long"), ("venom-short", "Venom - PJ ABSI", "short"),
                                             ("freedom-long", "Freedom - PJ ABSI", "long"), ("freedom-old", "Venom - PJ ABSI", "short"),
                                             ("actor", "Who is Venom", "short"))]
    video_list = [{"id": entry["id"], "snippet": {"description": f"{line}\n\nold" if entry["id"] == "freedom-old" else "text"}} for entry in entry_list]
    read_list, call_list = [], []
    old_function_dict = {name: getattr(script.upload_schedule, name) for name in ("read_youtube_videos", "build_youtube_entry_list")}
    script.upload_schedule.read_youtube_videos = lambda channel_name, program_folder: read_list.append(channel_name) or video_list
    script.upload_schedule.build_youtube_entry_list = lambda channel_name, video_list: entry_list if channel_name == "media-vibe-studios" else []
    script.run_upload_script = lambda channel_name, argument_list: call_list.append(argument_list)
    try:
        script.settle_other_channels()
    finally:
        for name, function in old_function_dict.items():
            setattr(script.upload_schedule, name, function)

    wanted_list = [["privacy", "venom-long", "private"], ["update", "venom-short", "Venom - PJ ABSI", f"{line}\n\ntext"]]
    harness.check("the long copy private, the Short a teaser, the rest untouched", call_list == wanted_list, str(call_list))
    harness.check("TikTok and the music channel are not read", "tiktok" not in read_list and "pj-absi" not in read_list, str(read_list))
    kept_list = script.load_rows()[0].get("private_copies")
    harness.check("the long copy's old time is kept", bool(kept_list) and kept_list[0]["public_at"] == "2027-01-01T00:00:00Z", str(kept_list))


def test_a_copy_is_the_same_song_in_the_same_shape():
    script = _load_script()
    if script is None:
        return
    entry_list = [{"id": "copy", "title": "Freedom by PJ ABSI: hundreds of balls", "shape": "short", "state": "scheduled"},
                  {"id": "other song", "title": "Freedom (Forged) by PJ ABSI: neon towers", "shape": "short", "state": "scheduled"},
                  {"id": "other shape", "title": "Freedom - PJ ABSI", "shape": "long", "state": "public"},
                  {"id": "private already", "title": "Freedom - PJ ABSI", "shape": "short", "state": "private"}]

    found_list = script.find_copies(row={"song": "Freedom", "shape": "short", "video_id": "up"}, entry_list=entry_list)

    harness.check("only the same song and shape", [entry["id"] for entry in found_list] == ["copy"], str(found_list))


def test_the_description_names_no_watermark():
    script = _load_script()
    if script is None:
        return
    watermark_credit = "Inter (SIL Open Font License 1.1), in the watermark."
    (script.TEXT_FOLDER / "a.txt").write_text(f"Voice: none.\nFonts: {watermark_credit}\n\nDISCLAIMER", encoding="utf-8")
    (script.TEXT_FOLDER / "b.txt").write_text(f"Fonts: Georgia (Microsoft), on the bell. {watermark_credit}\n", encoding="utf-8")

    (script.TEXT_FOLDER / "c.txt").write_text("Fonts: Inter (SIL Open Font License 1.1), in the watermark; Georgia (Microsoft), on the map.\n",
                                              encoding="utf-8")

    first_font_text = script.build_description(row={"video": "c", "shape": "long"})
    harness.check("a font named after the watermark's keeps its credit", first_font_text == "Fonts: Georgia (Microsoft), on the map.\n",
                  first_font_text)
    only_watermark_text = script.build_description(row={"video": "a", "shape": "long"})
    two_font_text = script.build_description(row={"video": "b", "shape": "long"})

    harness.check("a line with the watermark's font alone leaves", only_watermark_text == "Voice: none.\n\nDISCLAIMER", only_watermark_text)
    harness.check("another font keeps its credit", two_font_text == "Fonts: Georgia (Microsoft), on the bell.\n", two_font_text)
