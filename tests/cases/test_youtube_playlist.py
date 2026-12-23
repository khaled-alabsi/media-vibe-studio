"""A video on YouTube is put into a playlist of its channel, which is made when the channel has none of that name."""

import importlib.util
from pathlib import Path

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"


def _load_upload_script():
    """Give me the upload script loaded as a module."""

    spec = importlib.util.spec_from_file_location("youtube_upload_under_test", SCRIPTS_DIR / "youtube_upload.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


class _Request:
    def __init__(self, answer):
        self.answer = answer

    def execute(self):
        return self.answer


class _Collection:
    """Stands in for one collection of YouTube's interface: it lists its items in pages of one and keeps what it is given."""

    def __init__(self, item_list):
        self.item_list = item_list
        self.inserted_list = []

    def list(self, pageToken=None, **_):
        page = int(pageToken or 0)
        answer = {"items": self.item_list[page:page + 1]}
        if page + 1 < len(self.item_list):
            answer["nextPageToken"] = str(page + 1)

        return _Request(answer)

    def insert(self, part, body):
        self.inserted_list.append(body)

        return _Request({"id": "NEW", **body})


class _YouTube:
    def __init__(self, playlist_list, entry_list):
        self.playlist_collection = _Collection(playlist_list)
        self.entry_collection = _Collection(entry_list)

    def playlists(self):
        return self.playlist_collection

    def playlistItems(self):  # noqa: N802, the name YouTube's interface gives it
        return self.entry_collection


def _build_playlist(playlist_id, title):
    return {"id": playlist_id, "snippet": {"title": title}}


def _build_entry(video_id):
    return {"snippet": {"resourceId": {"kind": "youtube#video", "videoId": video_id}}}


def test_a_missing_playlist_is_made_public_and_gets_the_video():
    upload_script = _load_upload_script()
    youtube = _YouTube(playlist_list=[_build_playlist("P1", "Actors")], entry_list=[])
    playlist_id = upload_script.add_to_playlist(youtube=youtube, video_id="V1", title="Music videos", description="Whole songs.")
    made_list = youtube.playlist_collection.inserted_list
    harness.check("one playlist is made", len(made_list) == 1, str(made_list))
    harness.check("it has the name and the description",
                  made_list[0]["snippet"] == {"title": "Music videos", "description": "Whole songs."}, str(made_list))
    harness.check("everyone can see it", made_list[0]["status"] == {"privacyStatus": "public"}, str(made_list))
    expected_entry = {"snippet": {"playlistId": "NEW", "resourceId": {"kind": "youtube#video", "videoId": "V1"}}}
    harness.check("the video is put into it", youtube.entry_collection.inserted_list == [expected_entry],
                  str(youtube.entry_collection.inserted_list))
    harness.check("its id comes back", playlist_id == "NEW", playlist_id)


def test_a_playlist_on_a_later_page_is_used_again():
    upload_script = _load_upload_script()
    youtube = _YouTube(playlist_list=[_build_playlist("P1", "Actors"), _build_playlist("P2", "Music videos")],
                       entry_list=[_build_entry("V0")])
    playlist_id = upload_script.add_to_playlist(youtube=youtube, video_id="V1", title="Music videos")
    harness.check("no second playlist is made", youtube.playlist_collection.inserted_list == [], "")
    harness.check("the video goes into the one there", playlist_id == "P2", playlist_id)
    harness.check("one entry is added", len(youtube.entry_collection.inserted_list) == 1, "")


def test_a_short_goes_into_the_playlist_of_its_style():
    upload_script = _load_upload_script()
    for channel, style, expected_name in (("media-vibe-studios", "who-is-actor", "Actor shorts"),
                                          ("media-vibe-studios", "who-is-singer", "Singer shorts"),
                                          ("culture-media-studios", "quotation", "Quotation shorts"),
                                          ("culture-media-studios", "who-is-place", "Places shorts"),
                                          ("media-vibe-studios", "3d-explanation", "3D explanation shorts"),
                                          ("media-vibe-studios", "song", "")):
        playlist_name = upload_script.find_shorts_playlist(channel=channel, style=style, width=1080, height=1920)
        harness.check(f"a Short of {style} on {channel}", playlist_name == expected_name, playlist_name)


def test_a_wide_video_goes_into_no_playlist_of_shorts():
    upload_script = _load_upload_script()
    playlist_name = upload_script.find_shorts_playlist(channel="media-vibe-studios", style="", width=1920, height=1080)
    harness.check("no playlist, and no style asked for", playlist_name == "", playlist_name)


def test_a_short_with_no_style_is_refused():
    upload_script = _load_upload_script()
    refusal = ""
    try:
        upload_script.find_shorts_playlist(channel="media-vibe-studios", style="", width=1080, height=1920)
    except SystemExit as error:
        refusal = str(error)
    harness.check("it is refused and told what to give", "YT_STYLE" in refusal, refusal)


def test_a_video_already_in_the_playlist_is_not_added_twice():
    upload_script = _load_upload_script()
    youtube = _YouTube(playlist_list=[_build_playlist("P2", "Music videos")],
                       entry_list=[_build_entry("V0"), _build_entry("V1")])
    upload_script.add_to_playlist(youtube=youtube, video_id="V1", title="Music videos")
    harness.check("nothing is added", youtube.entry_collection.inserted_list == [], str(youtube.entry_collection.inserted_list))
