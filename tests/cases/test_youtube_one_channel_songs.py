"""A song in the list of a channel that keeps its videos for itself goes up on another YouTube channel only as a teaser: its Short,
with the line that names the song's own channel."""

import importlib.util
import json
import tempfile
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "youtube_upload.py"
TEASER_LINE = "More music on the channel PJ ABSI: https://www.youtube.com/@pjabsi"


def _load_upload_script():
    """Give me the upload script loaded as a module."""

    spec = importlib.util.spec_from_file_location("youtube_upload_one_channel_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _is_refused(channel: str,
                title: str,
                description: str = "The song.",
                is_short: bool = True,
                has_list: bool = True) -> bool:
    folder = Path(tempfile.mkdtemp())
    channel_file = folder / "channels.json"
    channel_file.write_text(json.dumps({"music": {"videos_only_here": "songs.json", "teaser_line": TEASER_LINE}, "other": {}}), encoding="utf-8")
    if has_list:
        (folder / "songs.json").write_text(json.dumps([{"song": "Freedom"}]), encoding="utf-8")
    try:
        _load_upload_script().require_video_free_for_channel(channel=channel,
                                                             title=title,
                                                             description=description,
                                                             is_short=is_short,
                                                             channel_file=channel_file,
                                                             private_folder=folder)
    except SystemExit:
        return True

    return False


def test_a_song_of_the_music_channel_goes_elsewhere_only_as_a_teaser():
    teaser_text = f"{TEASER_LINE}\n\nThe song."

    harness.check("a Short with no such line is refused", _is_refused(channel="other", title="Freedom - PJ ABSI"))
    harness.check("so is one with the longer title", _is_refused(channel="other", title="Freedom by PJ ABSI: hundreds of balls"))
    harness.check("a Short that names the channel is taken", not _is_refused(channel="other", title="Freedom - PJ ABSI", description=teaser_text))
    harness.check("the long video is refused with the line too",
                  _is_refused(channel="other", title="Freedom - PJ ABSI", description=teaser_text, is_short=False))
    harness.check("its own channel takes it", not _is_refused(channel="music", title="Freedom - PJ ABSI", is_short=False))


def test_every_other_video_is_taken():
    harness.check("a song that is not in the list", not _is_refused(channel="other", title="Freedom (Forged) - PJ ABSI"))
    harness.check("a video that only begins with the same word", not _is_refused(channel="other", title="Freedom fighters of Halifax"))
    harness.check("a user of the program with no such list", not _is_refused(channel="other", title="Freedom - PJ ABSI", has_list=False))
