"""A song the channel already has is not uploaded there a second time."""

import importlib.util
from pathlib import Path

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


def _is_refused(video: dict,
                title: str,
                size: tuple[int, int] = WIDE_SIZE) -> bool:

    spec = importlib.util.spec_from_file_location("youtube_upload_song_once_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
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


def test_every_other_song_video_is_taken():
    long_video = _build_video(title="Scream - PJ ABSI")
    harness.check("the Short of a long video", not _is_refused(video=long_video, title="Scream - PJ ABSI", size=TALL_SIZE))
    harness.check("a song that begins with the same word", not _is_refused(video=long_video, title="Scream Louder - PJ ABSI"))
    withdrawn_video = _build_video(title="Scream - PJ ABSI", status={"privacyStatus": "private"})
    harness.check("a song whose first video was taken back", not _is_refused(video=withdrawn_video, title="Scream - PJ ABSI"))
    unread_video = _build_video(title="Scream - PJ ABSI", size=None)
    harness.check("a video YouTube has not read yet", not _is_refused(video=unread_video, title="Scream - PJ ABSI", size=TALL_SIZE))
