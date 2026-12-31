"""A sport film is made of generated pictures that look like photos, so it goes up with the label for AI-generated content on
every channel, the long video and the Short alike. The film is known by its picture's name in the video's file name."""

import importlib.util
import json
import tempfile
from pathlib import Path

from support import harness

REPOSITORY = Path(__file__).resolve().parents[2]


def _load_upload_script():
    """Give me the upload script loaded as a module."""

    spec = importlib.util.spec_from_file_location("youtube_upload_ai_label_under_test", REPOSITORY / "scripts/youtube_upload.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _write_film_folder() -> Path:
    """Give me a folder with the picture lists of two sport films and a giant, and one list of pictures no film takes whole."""

    folder = Path(tempfile.mkdtemp())
    for folder_name, effect in (("sport-style", "nightsprint"), ("sport-style", "redtrack"), ("sport-giant", "sportgiant")):
        (folder / folder_name).mkdir(exist_ok=True)
        (folder / folder_name / f"{effect}-song.json").write_text(json.dumps({"pack": {"effect": effect}, "jobs": []}), encoding="utf-8")
    (folder / "sport-giant" / "candidates.json").write_text(json.dumps({"jobs": []}), encoding="utf-8")

    return folder


def test_every_file_of_a_sport_film_gets_the_label_and_no_other_song_does():
    upload = _load_upload_script()
    folder = _write_film_folder()

    for video_name in ("dead-straight-road-nightsprint.mp4", "dead-straight-road-nightsprint-mvs.mp4",
                       "dead-straight-road-nightsprint-tall-mvs.mp4", "last-lap-short-intro-redtrack-tall-tiktok.mp4",
                       "ghost-in-the-gym-sportgiant-tall-mvs.mp4"):
        harness.check(f"{video_name} gets the label", upload.is_sport_film(video_name=video_name, film_folder=folder), video_name)
    for video_name in ("endless-door-fractal.mp4", "nightsprint-song-marblerun.mp4", "song-nightsprinter.mp4"):
        harness.check(f"{video_name} gets no label", not upload.is_sport_film(video_name=video_name, film_folder=folder), video_name)


def test_a_machine_without_the_film_lists_uploads_with_no_label():
    upload = _load_upload_script()

    is_labelled = upload.is_sport_film(video_name="song-nightsprint.mp4", film_folder=Path(tempfile.mkdtemp()) / "missing")

    harness.check("no list, no label", not is_labelled, "")


def test_youtube_gets_the_label_in_the_videos_status():
    upload = _load_upload_script()

    planned = upload.build_upload_status(privacy="private", publish_at="2027-01-01T17:00:00Z", has_ai_label=True)
    public = upload.build_upload_status(privacy="public", publish_at="", has_ai_label=False)

    harness.check("a planned sport film is private, has its time and the label",
                  planned == {"privacyStatus": "private", "publishAt": "2027-01-01T17:00:00Z", "containsSyntheticMedia": True}, str(planned))
    harness.check("another video is sent as before", public == {"privacyStatus": "public"}, str(public))
    moved = upload.build_privacy_status(status=planned, privacy="private", publish_at="2027-01-02T17:00:00Z")
    harness.check("moving the video to another day keeps the label", moved["containsSyntheticMedia"] is True, str(moved))


def test_a_video_for_children_is_declared_as_one():
    upload = _load_upload_script()

    status = upload.build_upload_status(privacy="public", publish_at="", has_ai_label=False, is_made_for_kids=True)

    harness.check("YouTube is told that it is made for kids", status == {"privacyStatus": "public", "selfDeclaredMadeForKids": True}, str(status))


def test_the_tiktok_script_switches_the_label_on_for_a_sport_film():
    script = (REPOSITORY / "scripts/song-videos/post_song_on_tiktok.sh").read_text(encoding="utf-8")

    harness.check("it asks the same rule", "youtube_upload.py is-sport-film" in script, "")
    harness.check("the post is sent with the label", "--ai-label" in script and "${ai_label[@]" in script, "")
