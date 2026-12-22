"""A video of a channel with a list of places is tagged with one of them, picked at random, or with the place the uploader names;
a channel with no list tags nothing. YouTube takes one place for a video, so one is sent."""

import importlib.util
import json
import tempfile
from pathlib import Path

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
PLACE_LIST = ["Damascus, Syria", "Cairo, Egypt", "Beirut, Lebanon"]


def _load_upload_script():
    """Give me the upload script loaded as a module."""

    spec = importlib.util.spec_from_file_location("youtube_upload_location_under_test", SCRIPTS_DIR / "youtube_upload.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _write_channel_file() -> Path:
    channel_file = Path(tempfile.mkdtemp()) / "channels.json"
    channel_file.write_text(json.dumps({"with-places": {"language": "ar", "styles": None, "end_logo": None,
                                                        "video_locations": PLACE_LIST},
                                        "without-places": {"language": None, "styles": None, "end_logo": None}}),
                            encoding="utf-8")

    return channel_file


def test_a_channel_with_places_gets_one_of_them_at_random_and_the_named_place_wins():
    upload = _load_upload_script()
    channel_file = _write_channel_file()

    picked_set = {upload.choose_video_location(channel="with-places", requested="", channel_file=channel_file)
                  for _ in range(200)}
    named = upload.choose_video_location(channel="with-places", requested="Amman, Jordan", channel_file=channel_file)

    harness.check("every pick is one of the channel's places", picked_set <= set(PLACE_LIST), str(picked_set))
    harness.check("200 picks reach every place, so the pick is random", picked_set == set(PLACE_LIST), str(picked_set))
    harness.check("a place the uploader names is used as it is", named == "Amman, Jordan", named)


def test_a_channel_with_no_places_tags_nothing_unless_a_place_is_named():
    upload = _load_upload_script()
    channel_file = _write_channel_file()

    harness.check("no list and no named place give no place",
                  upload.choose_video_location(channel="without-places", requested="", channel_file=channel_file) == "", "")
    harness.check("a named place is still used",
                  upload.choose_video_location(channel="without-places", requested="Cairo, Egypt",
                                               channel_file=channel_file) == "Cairo, Egypt", "")


def test_the_upload_sends_the_place_as_the_videos_recording_location():
    upload = _load_upload_script()

    parts, body = upload.build_upload_body(title="t", description="d", tag_list=["a"], status={"privacyStatus": "private"},
                                           location="Beirut, Lebanon")
    plain_parts, plain_body = upload.build_upload_body(title="t", description="d", tag_list=["a"],
                                                       status={"privacyStatus": "private"}, location="")

    harness.check("the part list names the recording details", parts == "snippet,status,recordingDetails", parts)
    harness.check("the place is the location description", body["recordingDetails"] == {"locationDescription": "Beirut, Lebanon"},
                  str(body))
    harness.check("with no place the video is sent as before", plain_parts == "snippet,status" and "recordingDetails" not in plain_body,
                  str((plain_parts, plain_body)))
