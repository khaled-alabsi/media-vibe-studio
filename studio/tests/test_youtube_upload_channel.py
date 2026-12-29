"""`scripts/youtube_upload.py` keeps one token file per channel, picked with `YT_CHANNEL`. The script is copied into a
temporary folder, so the token files it writes are never the real ones."""

import importlib.util
import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_script_copy(folder: Path,
                      monkeypatch):
    """Give me the upload script loaded from `folder`, with Google's sign-in replaced by a stand-in."""

    (folder / "scripts").mkdir()
    shutil.copy(REPO_ROOT / "scripts" / "youtube_upload.py", folder / "scripts" / "youtube_upload.py")
    for name in ("src", "scripts"):                           # the modules the script imports, from where they are
        monkeypatch.syspath_prepend(str(REPO_ROOT / name))
    spec = importlib.util.spec_from_file_location("youtube_upload_copy", folder / "scripts" / "youtube_upload.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    credentials = SimpleNamespace(to_json=lambda: '{"token": "new"}')
    flow = SimpleNamespace(run_local_server=lambda **kwargs: credentials)
    monkeypatch.setattr(module.InstalledAppFlow, "from_client_secrets_file", lambda *args: flow)

    return module


def test_login_with_a_channel_name_saves_its_own_token_file(tmp_path, monkeypatch):
    token_folder = tmp_path / "temp" / "youtube"
    token_folder.mkdir(parents=True)
    (token_folder / "youtube-token.json").write_text("first channel", encoding="utf-8")
    monkeypatch.setenv("YT_CHANNEL", "second")

    _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch).login()

    assert (token_folder / "youtube-token.json").read_text(encoding="utf-8") == "first channel"
    assert (token_folder / "youtube-token-second.json").read_text(encoding="utf-8") == '{"token": "new"}'


def test_an_uploaded_video_is_copied_to_the_video_drive_with_its_metadata(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)
    item = {"snippet": {"title": "A test", "description": "words", "publishedAt": "2000-01-01T00:00:00Z"},
            "status": {"privacyStatus": "private"}}
    request = SimpleNamespace(execute=lambda: {"items": [item]})
    youtube = SimpleNamespace(videos=lambda: SimpleNamespace(list=lambda **kwargs: request))
    call_list = []
    monkeypatch.setattr(module, "build", lambda *args, **kwargs: youtube)
    monkeypatch.setattr(module, "read_credentials", lambda: None)
    monkeypatch.setattr(module.video_drive_copy, "store_files",
                        lambda **call: call_list.append({**call, "metadata": json.loads(
                            call["file_dict"]["metadata.json"].read_text(encoding="utf-8"))}) or tmp_path / "drive")
    monkeypatch.setattr(subprocess, "run", lambda command, **kwargs: pytest.fail(f"no program is started: {command}"))
    video_path = tmp_path / "video.mp4"

    module.archive(video_id="abc", video=video_path)

    assert call_list[0]["folder_name"] == "uploaded/2000-01-01-a-test-abc"
    assert call_list[0]["file_dict"]["video.mp4"] == video_path
    assert call_list[0]["metadata"]["link"] == "https://www.youtube.com/watch?v=abc"


def test_login_without_a_channel_name_saves_the_usual_token_file(tmp_path, monkeypatch):
    monkeypatch.delenv("YT_CHANNEL", raising=False)

    _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch).login()

    assert (tmp_path / "temp" / "youtube" / "youtube-token.json").read_text(encoding="utf-8") == '{"token": "new"}'


def _write_channel_file(folder: Path) -> Path:
    """Give me a channel list with one channel that takes only Arabic places videos and one with no limit."""

    channel_file = folder / "channels.json"
    ending = {"wide": "w.mp4", "short": "s.mp4", "tool": "append.py"}
    channel_file.write_text(json.dumps({"arabic": {"title": "A", "language": "ar", "styles": ["who-is-place"], "end_logo": None},
                                        "open": {"title": "B", "language": None, "styles": None, "end_logo": None},
                                        "ending": {"title": "C", "language": None, "styles": None, "end_logo": ending}}),
                            encoding="utf-8")

    return channel_file


def test_a_channel_with_a_language_refuses_a_video_in_another_language(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)

    with pytest.raises(SystemExit, match="language"):
        module.require_channel_accepts(channel="arabic",
                                       language="en",
                                       style="who-is-place",
                                       channel_file=_write_channel_file(folder=tmp_path))


def test_a_channel_with_styles_refuses_a_video_of_another_style(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)

    with pytest.raises(SystemExit, match="style"):
        module.require_channel_accepts(channel="arabic",
                                       language="ar",
                                       style="who-is-actor",
                                       channel_file=_write_channel_file(folder=tmp_path))


def test_a_channel_with_styles_takes_another_style_only_when_the_owner_asked_for_it(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)
    channel_file = _write_channel_file(folder=tmp_path)

    module.require_channel_accepts(channel="arabic", language="ar", style="quotation", is_asked_for=True, channel_file=channel_file)
    with pytest.raises(SystemExit, match="YT_ASKED_FOR"):
        module.require_channel_accepts(channel="arabic", language="ar", style="quotation", channel_file=channel_file)
    with pytest.raises(SystemExit, match="language"):
        module.require_channel_accepts(channel="arabic", language="en", style="quotation", is_asked_for=True, channel_file=channel_file)


def test_a_channel_with_a_language_refuses_a_video_that_names_no_language(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)

    with pytest.raises(SystemExit, match="YT_LANGUAGE"):
        module.require_channel_accepts(channel="arabic",
                                       language="",
                                       style="who-is-place",
                                       channel_file=_write_channel_file(folder=tmp_path))


def test_a_channel_with_a_language_and_styles_accepts_a_video_of_both(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)

    module.require_channel_accepts(channel="arabic",
                                   language="ar",
                                   style="who-is-place",
                                   channel_file=_write_channel_file(folder=tmp_path))


def test_a_channel_with_no_limits_accepts_any_video(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)

    module.require_channel_accepts(channel="open",
                                   language="",
                                   style="",
                                   channel_file=_write_channel_file(folder=tmp_path))


def test_a_channel_with_an_end_logo_refuses_a_video_that_did_not_get_it(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)

    with pytest.raises(SystemExit, match="YT_END_LOGO"):
        module.require_channel_accepts(channel="ending",
                                       language="",
                                       style="",
                                       channel_file=_write_channel_file(folder=tmp_path))


def test_a_channel_with_an_end_logo_accepts_a_video_that_got_it(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)

    module.require_channel_accepts(channel="ending",
                                   language="",
                                   style="",
                                   end_logo="yes",
                                   channel_file=_write_channel_file(folder=tmp_path))


def test_a_channel_missing_from_the_list_is_refused(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)

    with pytest.raises(SystemExit, match="channels.json"):
        module.require_channel_accepts(channel="unknown",
                                       language="ar",
                                       style="who-is-place",
                                       channel_file=_write_channel_file(folder=tmp_path))


def test_the_arabic_atlas_channel_takes_arabic_places_videos_only(tmp_path, monkeypatch):
    module = _load_script_copy(folder=tmp_path, monkeypatch=monkeypatch)
    real_file = REPO_ROOT / "agent-context" / "youtube" / "channels.json"

    for style in ("who-is-place", "who-is-place_long_15"):
        module.require_channel_accepts(channel="arabic-atlas", language="ar", style=style, end_logo="yes", channel_file=real_file)
    with pytest.raises(SystemExit, match="YT_END_LOGO"):
        module.require_channel_accepts(channel="arabic-atlas", language="ar", style="who-is-place", channel_file=real_file)
    for style in ("who-is-actor", "who-is-politician"):
        with pytest.raises(SystemExit, match="style"):
            module.require_channel_accepts(channel="arabic-atlas", language="ar", style=style, channel_file=real_file)
    with pytest.raises(SystemExit, match="language"):
        module.require_channel_accepts(channel="arabic-atlas", language="en", style="who-is-place", channel_file=real_file)
