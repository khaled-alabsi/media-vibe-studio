"""The list of song videos for the music channel: each song's long and short video once, the 8K file when there is one, no dropped
song, one video a day."""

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


def test_each_video_goes_public_a_day_after_the_last_planned_one():
    script = _load_script()
    if script is None:
        return
    now = datetime(2026, 12, 25, 1, 0, tzinfo=timezone.utc)
    late = datetime(2026, 12, 25, 16, 0, tzinfo=timezone.utc)
    planned_list = [{"public_at": "2026-12-25T17:00:00Z"}, {"public_at": None}]

    next_time = script.find_next_public_time(row_list=planned_list, shape="short", times_dict=TIMES_DICT, now=now)
    late_time = script.find_next_public_time(row_list=[], shape="long", times_dict=TIMES_DICT, now=late)

    harness.check("the day after the planned one, at a Short's hour", next_time == "2026-12-27T00:00:00Z", next_time)
    harness.check("an hour too close moves to the next day", late_time == "2026-12-26T17:00:00Z", late_time)


def test_the_description_names_no_watermark():
    script = _load_script()
    if script is None:
        return
    watermark_credit = "Inter (SIL Open Font License 1.1), in the watermark."
    (script.TEXT_FOLDER / "a.txt").write_text(f"Voice: none.\nFonts: {watermark_credit}\n\nDISCLAIMER", encoding="utf-8")
    (script.TEXT_FOLDER / "b.txt").write_text(f"Fonts: Georgia (Microsoft), on the bell. {watermark_credit}\n", encoding="utf-8")

    only_watermark_text = script.build_description(row={"video": "a", "shape": "long"})
    two_font_text = script.build_description(row={"video": "b", "shape": "long"})

    harness.check("a line with the watermark's font alone leaves", only_watermark_text == "Voice: none.\n\nDISCLAIMER", only_watermark_text)
    harness.check("another font keeps its credit", two_font_text == "Fonts: Georgia (Microsoft), on the bell.\n", two_font_text)
