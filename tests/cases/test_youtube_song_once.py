"""A song the channel already has is not uploaded there a second time."""

import importlib.util
import json
import tempfile
from pathlib import Path
from types import ModuleType

import httplib2
from googleapiclient.errors import HttpError
from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "youtube_upload.py"
WIDE_SIZE, TALL_SIZE = (3840, 2160), (1080, 1920)


class _Request:
    def __init__(self, answer: dict):
        self.answer = answer

    def execute(self) -> dict:
        return self.answer


class _Collection:
    """One of YouTube's collections, with the videos of a channel as its answer."""

    def __init__(self, item_list: list[dict]):
        self.item_list = item_list

    def list(self, **arguments: str) -> _Request:
        item_list = self.item_list
        if "id" in arguments:
            item_list = [item for item in item_list if item["id"] in arguments["id"].split(",")]

        return _Request(answer={"items": item_list, "pageInfo": {"totalResults": len(item_list)}})


class _Youtube:
    """YouTube as the upload script asks it, holding the videos it is given."""

    def __init__(self, video_list: list[dict]):
        self.video_list = video_list

    def channels(self) -> _Collection:
        return _Collection(item_list=[{"id": "channel", "contentDetails": {"relatedPlaylists": {"uploads": "uploads"}}}])

    def playlistItems(self) -> _Collection:  # noqa: N802  (YouTube's own name)
        entry_list = [{"snippet": {"title": video["snippet"]["title"], "resourceId": {"videoId": video["id"]}}} for video in self.video_list]

        return _Collection(item_list=entry_list)

    def videos(self) -> _Collection:
        return _Collection(item_list=self.video_list)


def _build_video(title: str,
                 size: tuple[int, int] | None = WIDE_SIZE,
                 status: dict | None = None) -> dict:

    file_dict = {"videoStreams": [{"widthPixels": str(size[0]), "heightPixels": str(size[1])}]} if size else {}

    return {"id": "first", "snippet": {"title": title}, "status": status or {"privacyStatus": "public"}, "fileDetails": file_dict}


class _SpentYoutube:
    """YouTube once its daily allowance for reading is used up."""

    def channels(self) -> None:
        raise HttpError(resp=httplib2.Response({"status": 403}), content=b'{"error": {"errors": [{"reason": "quotaExceeded"}]}}')


def _load_module() -> ModuleType:

    spec = importlib.util.spec_from_file_location("youtube_upload_song_once_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


LINKED_ROW_LIST = [{"song": "Scream", "shape": "long", "video_id": "first"},
                   {"song": "Scream", "shape": "short", "video_id": None}]


def _read_refusal_from_list(title: str,
                            size: tuple[int, int] = WIDE_SIZE,
                            row_list: list[dict] | list[str] = LINKED_ROW_LIST) -> str:
    """The refusal when only the channel's own list can say what is there; "" when the song is taken."""

    with tempfile.TemporaryDirectory() as folder:
        own_list = Path(folder) / "uploads.json"
        own_list.write_text(json.dumps(row_list), encoding="utf-8")
        try:
            _load_module().require_song_new_on_channel(youtube=_SpentYoutube(), title=title, width=size[0], height=size[1], own_list=own_list)
        except SystemExit as error:
            return str(error)

    return ""


def _is_refused(video: dict,
                title: str,
                size: tuple[int, int] = WIDE_SIZE) -> bool:

    module = _load_module()
    try:
        module.require_song_new_on_channel(youtube=_Youtube(video_list=[video]), title=title, width=size[0], height=size[1])
    except SystemExit as error:
        harness.check("the refusal names the video that is there", "watch?v=first" in str(error))
        return True

    return False


def test_a_song_the_channel_already_has_is_refused_defect():
    # Defect: songs public on the channel for three days were uploaded there a second time, now in 8K.
    # Fix: the upload reads the channel's own videos first and refuses a song that is public or planned there.
    full_hd_video = _build_video(title="Dead or Free - PJ ABSI")
    harness.check("the 8K version of a public song", _is_refused(video=full_hd_video, title="Dead or Free - PJ ABSI (8K)"))
    explained_video = _build_video(title="Dead or Free by PJ ABSI: marbles race")
    harness.check("the longer title of before", _is_refused(video=explained_video, title="Dead or Free - PJ ABSI"))
    planned_video = _build_video(title="Dead or Free - PJ ABSI", status={"privacyStatus": "private", "publishAt": "2027-02-25T12:00:00Z"})
    harness.check("a planned song", _is_refused(video=planned_video, title="Dead or Free - PJ ABSI"))


def test_a_title_with_search_words_is_the_same_song():
    word_title = "Scream - PJ ABSI | Working Music, Focus & Productivity Music"
    plain_video = _build_video(title="Scream - PJ ABSI")
    harness.check("a song that is there with no search words", _is_refused(video=plain_video, title=word_title))
    harness.check("a song that is there with them", _is_refused(video=_build_video(title=word_title), title="Scream - PJ ABSI (8K)"))
    harness.check("a song the channel's own list names", "watch?v=first" in _read_refusal_from_list(title=word_title))


def test_a_title_with_no_artist_is_refused_the_second_time_defect():
    # Defect: a sleep video is called by what one hears, with no artist behind it, and the check found no song in such a title.
    # Fix: the whole title is compared then.
    sleep_title = "Rain on the Roof: 5 Hours of Soft Rain for Baby Sleep"
    sleep_video = _build_video(title=sleep_title)
    harness.check("the same sleep video again", _is_refused(video=sleep_video, title=sleep_title))
    harness.check("another sleep video", not _is_refused(video=sleep_video, title="Warm White Noise: 5 Hours of Even Noise for Baby Sleep"))


def test_the_channels_own_list_decides_when_youtubes_reading_allowance_is_used_up_defect():
    # Defect: YouTube still took uploads, and every song was stopped, since the check could not read the channel's videos.
    # Fix: the channel's own list, which holds every video with its link, is read then.
    harness.check("a song with no link in the list is taken", _read_refusal_from_list(title="Scream - PJ ABSI", size=TALL_SIZE) == "")
    harness.check("a song with a link is refused by it", "watch?v=first" in _read_refusal_from_list(title="Scream - PJ ABSI (8K)"))
    harness.check("a song the list does not know is refused", "nothing says whether" in _read_refusal_from_list(title="Dead or Free - PJ ABSI"))


def test_a_list_of_the_songs_a_channel_has_decides_too_defect():
    # Defect: a channel that keeps only the names of its songs took none of them once YouTube's reading allowance was used up.
    # Fix: such a list, "<song>|<long or short>" for each video, is read then; it names every song the channel has.
    name_list = ["four-am-animal|short", "ueber-den-zaun|long"]
    harness.check("a song the list does not name is taken", _read_refusal_from_list(title="Scream - PJ ABSI", row_list=name_list) == "")
    harness.check("the long video of a Short it names is taken", _read_refusal_from_list(title="Four A.M. Animal - PJ ABSI", row_list=name_list) == "")
    harness.check("a Short it names is refused", "already has this song" in _read_refusal_from_list(title="Four A.M. Animal - PJ ABSI", size=TALL_SIZE, row_list=name_list))
    harness.check("a German title it names is refused", "already has this song" in _read_refusal_from_list(title="Über den Zaun - PJ ABSI (8K)", row_list=name_list))


def test_every_other_song_video_is_taken():
    long_video = _build_video(title="Scream - PJ ABSI")
    harness.check("the Short of a long video", not _is_refused(video=long_video, title="Scream - PJ ABSI", size=TALL_SIZE))
    harness.check("a song that begins with the same word", not _is_refused(video=long_video, title="Scream Louder - PJ ABSI"))
    withdrawn_video = _build_video(title="Scream - PJ ABSI", status={"privacyStatus": "private"})
    harness.check("a song whose first video was taken back", not _is_refused(video=withdrawn_video, title="Scream - PJ ABSI"))
    unread_video = _build_video(title="Scream - PJ ABSI", size=None)
    harness.check("a video YouTube has not read yet", not _is_refused(video=unread_video, title="Scream - PJ ABSI", size=TALL_SIZE))
