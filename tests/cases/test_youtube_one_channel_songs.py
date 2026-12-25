"""A song in the list of a channel that keeps its videos for itself is refused on every other YouTube channel."""

import importlib.util
import json
import tempfile
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "youtube_upload.py"


def _load_upload_script():
    """Give me the upload script loaded as a module."""

    spec = importlib.util.spec_from_file_location("youtube_upload_one_channel_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _is_refused(channel: str,
                title: str,
                has_list: bool = True,
                switch_dict: dict | None = None) -> bool:

    folder = Path(tempfile.mkdtemp())
    channel_file = folder / "channels.json"
    music_channel_dict = {"videos_only_here": "songs.json", **(switch_dict or {})}
    channel_file.write_text(json.dumps({"music": music_channel_dict, "other": {}}), encoding="utf-8")
    if has_list:
        (folder / "songs.json").write_text(json.dumps([{"song": "Freedom"}]), encoding="utf-8")
    try:
        _load_upload_script().require_video_free_for_channel(channel=channel, title=title, channel_file=channel_file, private_folder=folder)
    except SystemExit:
        return True

    return False


def test_a_song_of_the_music_channel_is_refused_everywhere_else():
    harness.check("refused on another channel", _is_refused(channel="other", title="Freedom - PJ ABSI"))
    harness.check("refused with the longer title too", _is_refused(channel="other", title="Freedom by PJ ABSI: hundreds of balls"))
    harness.check("taken on its own channel", not _is_refused(channel="music", title="Freedom - PJ ABSI"))


def test_the_switch_decides_whether_a_song_of_the_music_channel_goes_elsewhere_too():
    off_dict, on_dict = {"is_videos_only_here_on": False}, {"is_videos_only_here_on": True}
    harness.check("taken on another channel while the rule is off",
                  not _is_refused(channel="other", title="Freedom - PJ ABSI", switch_dict=off_dict))
    harness.check("refused again once the rule is on",
                  _is_refused(channel="other", title="Freedom - PJ ABSI", switch_dict=on_dict))


def test_every_other_video_is_taken():
    harness.check("a song that is not in the list", not _is_refused(channel="other", title="Freedom (Forged) - PJ ABSI"))
    harness.check("a video that only begins with the same word", not _is_refused(channel="other", title="Freedom fighters of Halifax"))
    harness.check("a user of the program with no such list", not _is_refused(channel="other", title="Freedom - PJ ABSI", has_list=False))
