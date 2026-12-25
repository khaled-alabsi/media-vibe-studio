"""A song's video on another YouTube channel opens its text with the line that names the music channel."""

import importlib.util
import json
import tempfile
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "youtube_upload.py"
LINE = "More music on the channel Music: https://example.com/music"
TEXT = "Freedom is a song.\n\n0:00 The start"


def _add_line(channel: str,
              style: str,
              text: str = TEXT,
              text_before: str = "") -> str:

    spec = importlib.util.spec_from_file_location("youtube_upload_advertising_under_test", SCRIPT_PATH)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    channel_file = Path(tempfile.mkdtemp()) / "channels.json"
    channel_dict = {"music": {"styles": ["song"], "advertising_line": LINE}, "other": {"styles": None}}
    channel_file.write_text(json.dumps(channel_dict), encoding="utf-8")

    return script.add_advertising_line(channel=channel,
                                       style=style,
                                       description=text,
                                       description_before=text_before,
                                       channel_file=channel_file)


def test_a_song_on_another_channel_went_up_without_the_music_channels_line_defect():
    # Defect: the songs' texts serve both channels and name no channel, so a song on the other channel would have gone up without the line.
    # Fix: the upload puts the line first for a song on every other channel.
    harness.check("the line comes first", _add_line(channel="other", style="song") == f"{LINE}\n\n{TEXT}")
    harness.check("a text that has it stays as it is", _add_line(channel="other", style="song", text=f"{LINE}\n\n{TEXT}") == f"{LINE}\n\n{TEXT}")


def test_every_other_text_stays_as_it_is():
    harness.check("a song on the music channel itself", _add_line(channel="music", style="song") == TEXT)
    harness.check("a video that is no song", _add_line(channel="other", style="who-is-actor") == TEXT)
    harness.check("a video with no style", _add_line(channel="other", style="") == TEXT)


def test_a_new_text_for_a_video_that_has_the_line_keeps_it():
    harness.check("kept with no style named", _add_line(channel="other", style="", text_before=f"{LINE}\n\nAn older text") == f"{LINE}\n\n{TEXT}")
    harness.check("not added when the older text had none", _add_line(channel="other", style="", text_before="An older text") == TEXT)
