"""YouTube is told the language a video is spoken in, at its upload and at every later change of its text."""

import importlib.util
import json
import os
import tempfile
from pathlib import Path

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
DESCRIPTION = "A text.\n\nCREDITS\n- Narrator voice: a voice."            # holds the voice line every upload must have


class _FakeRequest:
    """Stands in for a request to YouTube that was built and not yet sent."""

    def __init__(self, answer: dict):
        self.answer = answer

    def execute(self) -> dict:
        return self.answer


class _FakeYoutube:
    """Stands in for YouTube: gives the snippet it was made with, and keeps every body it is sent."""

    def __init__(self, snippet: dict):
        self.snippet = snippet
        self.sent_body_list = []

    def videos(self) -> "_FakeYoutube":
        return self

    def list(self, **_) -> _FakeRequest:
        return _FakeRequest(answer={"items": [{"snippet": self.snippet}]})

    def update(self, part: str, body: dict) -> _FakeRequest:
        self.sent_body_list.append(body)
        return _FakeRequest(answer={})

    def insert(self, part: str, body: dict, media_body: object) -> _FakeRequest:
        self.sent_body_list.append(body)
        return _FakeRequest(answer={"id": "new-video"})


def _load_upload_script(channel: str,
                        youtube: _FakeYoutube):
    """Give me the upload script as a module that works for `channel` and reaches the fake YouTube alone."""

    spec = importlib.util.spec_from_file_location("youtube_upload_language_under_test", SCRIPTS_DIR / "youtube_upload.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    channel_file = Path(tempfile.mkdtemp()) / "channels.json"
    channel_file.write_text(json.dumps({"arabic": {"language": "ar", "styles": None, "end_logo": None},
                                        "any-language": {"language": None, "styles": None, "end_logo": None}}),
                            encoding="utf-8")
    module.CHANNEL = channel
    module.CHANNEL_LIST_FILE = channel_file
    module.TAGS = ["word"]
    module.read_credentials = lambda: None
    module.build = lambda *_, **__: youtube
    module.add_advertising_line = lambda description, **_: description
    module.add_series_links = lambda description, **_: description
    module._require_checked_description = lambda **_: None

    return module


def _update_video(channel: str,
                  snippet: dict) -> dict:
    """Change the text of a video that has this snippet, and give me the snippet YouTube was sent."""

    youtube = _FakeYoutube(snippet={"description": "before", "categoryId": "27", "tags": ["word"], **snippet})
    upload = _load_upload_script(channel=channel, youtube=youtube)
    upload.update(video_id="a-video", title="t", description=DESCRIPTION)

    return youtube.sent_body_list[0]["snippet"]


def _upload_video(channel: str,
                  language: str) -> dict:
    """Upload a wide video to this channel, and give me the snippet YouTube was sent."""

    youtube = _FakeYoutube(snippet={})
    upload = _load_upload_script(channel=channel, youtube=youtube)
    upload.VIDEO_LANGUAGE = language
    upload.VIDEO_STYLE = "who-is-place"
    upload.require_channel_accepts = lambda **_: None
    upload.require_video_free_for_channel = lambda **_: None
    upload.choose_video_location = lambda **_: ""
    upload.find_shorts_playlist = lambda **_: ""
    upload.is_sport_film = lambda **_: False
    upload._read_video_shape = lambda _: (1920, 1080, 60.0)
    upload.MediaFileUpload = lambda *_, **__: None
    upload.send_in_pieces = lambda request: request.execute()
    archive_setting = os.environ.get("YT_ARCHIVE")
    os.environ["YT_ARCHIVE"] = "no"
    try:
        upload.upload(video=Path("video.mp4"), title="t", description=DESCRIPTION, privacy="private")
    finally:
        if archive_setting is None:
            del os.environ["YT_ARCHIVE"]
        else:
            os.environ["YT_ARCHIVE"] = archive_setting

    return youtube.sent_body_list[0]["snippet"]


def _read_languages(snippet: dict) -> tuple[str | None, str | None]:
    """Give me the language of the text and the language of the sound in this snippet."""

    return snippet.get("defaultLanguage"), snippet.get("defaultAudioLanguage")


def test_an_upload_names_the_language_the_video_is_spoken_in_defect():
    # Defect: an Arabic or a Turkish video went up with no language, so YouTube had to guess what is spoken in it.
    # Fix: the upload sends the video's language for its text and its sound.
    arabic = _read_languages(snippet=_upload_video(channel="arabic", language="ar"))
    german = _read_languages(snippet=_upload_video(channel="any-language", language="de"))
    unnamed = _read_languages(snippet=_upload_video(channel="any-language", language=""))

    harness.check("an Arabic video is named Arabic", arabic == ("ar", "ar"), str(arabic))
    harness.check("the language given for the upload is used", german == ("de", "de"), str(german))
    harness.check("a video whose language nobody gave names none", unnamed == (None, None), str(unnamed))


def test_a_changed_text_keeps_the_language_of_the_video_defect():
    # Defect: after a change of its description YouTube called the sound of an Arabic video English.
    # Fix: the change sends the language of the channel, or else the one the video has already.
    unnamed_arabic = _read_languages(snippet=_update_video(channel="arabic", snippet={}))
    wrong_arabic = _read_languages(snippet=_update_video(channel="arabic",
                                                         snippet={"defaultLanguage": "ar", "defaultAudioLanguage": "en-US"}))
    own = _read_languages(snippet=_update_video(channel="any-language",
                                                snippet={"defaultLanguage": "en", "defaultAudioLanguage": "fr"}))
    none = _read_languages(snippet=_update_video(channel="any-language", snippet={}))

    harness.check("a video with no language gets the channel's", unnamed_arabic == ("ar", "ar"), str(unnamed_arabic))
    harness.check("a wrong sound language is set right", wrong_arabic == ("ar", "ar"), str(wrong_arabic))
    harness.check("on a channel of every language the video keeps its own two", own == ("en", "fr"), str(own))
    harness.check("where nobody knows the language none is made up", none == (None, None), str(none))
