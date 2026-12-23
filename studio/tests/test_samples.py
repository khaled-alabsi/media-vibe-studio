"""Feature: samples. A finished video can be kept as a sample (its settings and scenes, its made pictures and one still of the
video, never the built videos); every user sees the samples and starts their own project from one, and the sample never
changes."""

import json
import shutil
import subprocess
import threading
import urllib.request
from pathlib import Path

import pytest
from PIL import Image

import project_store
import sample_store
import studio_server
from studio_errors import StudioAccessError, StudioRequestError
from test_studio_server import USERS, _call, _log_in

OWNER = "admin"
OTHER = "sara"
PICTURE = "picture-0123456789abcdef.png"
OTHER_PICTURE = "picture-fedcba9876543210.png"
VIDEO_SECONDS = 4


def _scene(number: int, picture: str = "") -> dict:
    return {"id": f"scene-{number}", "title": f"Part {number}", "template": "text_card",
            "data": {"text": f"Part {number}", **({"picture": picture} if picture else {})},
            "animations": [{"words": f"Words {number}.", "mood": "calm", "events": [{"action": "show", "targets": []}]}],
            "avatar": {"shape": "circle", "corner": "bottom-right", "size": "small"}}


def _make_finished_video(project_dir: Path, number: int = 1) -> Path:
    """A small real video as `full/video-<number>.mp4`, the place the full video's build leaves its result."""

    video = project_dir / "full" / f"video-{number}.mp4"
    video.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s=1280x720:r=10:d={VIDEO_SECONDS}",
                    "-pix_fmt", "yuv420p", str(video)], check=True, stdin=subprocess.DEVNULL)

    return video


def _make_finished_project(projects_dir: Path,
                           name: str = "Visits by city",
                           kind: str = "long") -> dict:
    """A saved project of two scenes (one with a made picture, one picture left unused in the folder), shared with another user,
    with a finished full video, a preview and a log beside it."""

    created = project_store.create_project(projects_dir=projects_dir, project_name=name, kind=kind, owner=OWNER)
    project_dir = projects_dir / created["folder"]
    (project_dir / "media").mkdir()
    for picture in (PICTURE, OTHER_PICTURE):
        (project_dir / "media" / picture).write_bytes(picture.encode("utf-8"))
    filled = {**created, "style": "neon", "voice": "pocket-jean@1.2", "scenes": [_scene(1, PICTURE), _scene(2)]}
    saved = project_store.save_project(projects_dir=projects_dir, folder_name=created["folder"], project=filled, user_name=OWNER)
    project_store.share_project(projects_dir=projects_dir, folder_name=created["folder"], user_name=OWNER, shared_with=[OTHER],
                                known_user_names=[OWNER, OTHER])
    _make_finished_video(project_dir=project_dir)
    (project_dir / "full" / "video-1.log").write_text("built", encoding="utf-8")
    (project_dir / "preview").mkdir()
    (project_dir / "preview" / "preview.mp4").write_bytes(b"preview")

    return saved


@pytest.fixture
def made(tmp_path):
    """The projects folder with one finished project, and an empty samples folder."""

    projects_dir, samples_dir = tmp_path / "projects", tmp_path / "samples"
    projects_dir.mkdir()
    samples_dir.mkdir()
    _make_finished_project(projects_dir=projects_dir)

    return projects_dir, samples_dir


def _file_names(folder: Path) -> list[str]:
    return sorted(str(path.relative_to(folder)) for path in folder.rglob("*") if path.is_file())


def _kept_media(samples_dir: Path,
                folder_name: str = "visits-by-city") -> dict[str, Path]:
    return sample_store.find_sample_media(samples_dir=samples_dir, folder_name=folder_name)


def test_a_kept_sample_holds_the_project_without_owner_or_sharing_its_made_pictures_and_one_still(made):
    projects_dir, samples_dir = made

    entry = sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)

    sample_dir = samples_dir / "visits-by-city"
    assert entry == {"folder": "visits-by-city", "title": "Visits by city", "kind": "long", "sceneCount": 2, "youtube": ""}
    assert json.loads((sample_dir / "sample.json").read_text(encoding="utf-8")) == {key: value for key, value in entry.items() if key != "folder"}
    content = json.loads((sample_dir / "project.json").read_text(encoding="utf-8"))
    for key in ("folder", "owner", "sharedWith", "revision", "createdAt", "updatedAt"):
        assert key not in content, key
    assert content["name"] == "Visits by city" and content["style"] == "neon" and content["voice"] == "pocket-jean@1.2"
    assert [scene["id"] for scene in content["scenes"]] == ["scene-1", "scene-2"]
    assert _file_names(sample_dir) == ["media.json", "project.json", "sample.json", "thumbnail.jpg"], "no video, no preview, no log"
    assert list(_kept_media(samples_dir=samples_dir)) == [PICTURE], "no unused picture"
    assert _kept_media(samples_dir=samples_dir)[PICTURE].read_bytes() == PICTURE.encode("utf-8")
    assert not (samples_dir / "visits-by-city.writing").exists()


def test_a_kept_sample_holds_the_photos_and_clips_its_scenes_name_as_resources_defect(made):
    # Defect: a project whose scenes name their own photos and clips (`resource:<file>`) was kept as a sample with no media
    # at all, since only pictures the Studio made were copied; the sample showed no photo.
    projects_dir, samples_dir = made
    project_dir = projects_dir / "visits-by-city"
    for name in ("1987-casting.mp4", "2023-portrait.jpg", "unused-photo.jpg"):
        (project_dir / "media" / name).write_bytes(name.encode("utf-8"))
    project = json.loads((project_dir / "project.json").read_text(encoding="utf-8"))
    project["scenes"][1]["data"]["src"] = "resource:2023-portrait.jpg"
    project["scenes"][1]["animations"][0]["recording"] = "resource:1987-casting.mp4@61.2-68.9"
    (project_dir / "project.json").write_text(json.dumps(project), encoding="utf-8")

    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)

    assert sorted(_kept_media(samples_dir=samples_dir)) == ["1987-casting.mp4", "2023-portrait.jpg", PICTURE], "no unused photo"


def _make_clip(clip: Path,
               size: str,
               seconds: int,
               video_bits: str) -> None:
    """A real clip with picture and sound, noisy so its size follows the bits asked for."""

    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s={size}:r=25:d={seconds}",
                    "-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}", "-vf", "noise=alls=60:allf=t",
                    "-c:v", "libx264", "-b:v", video_bits, "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(clip)],
                   check=True, stdin=subprocess.DEVNULL)


def _probe_clip(clip: Path) -> dict:
    """The clip's length in seconds, its picture's height and whether it has sound."""

    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,height", "-of", "json", str(clip)],
                           check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    found = json.loads(probe.stdout)
    video_heights = [stream["height"] for stream in found["streams"] if stream["codec_type"] == "video"]

    return {"seconds": float(found["format"]["duration"]),
            "height": video_heights[0],
            "has_sound": any(stream["codec_type"] == "audio" for stream in found["streams"])}


def test_a_clip_over_the_file_size_limit_is_kept_as_a_smaller_copy_of_the_same_name_and_length_defect(made, monkeypatch):
    # Defect: a who-is project kept as a sample carried its 217 MB interview clip whole, and GitHub refuses every file over
    # 100 MB, so the sample could not be pushed. Now a clip over the limit is kept as a 720p copy of the same name and length.
    projects_dir, samples_dir = made
    project_dir = projects_dir / "visits-by-city"
    monkeypatch.setattr(sample_store, "SAMPLE_FILE_BYTES_LIMIT", 1_000_000)
    _make_clip(clip=project_dir / "media" / "2024-interview.mp4", size="1440x810", seconds=3, video_bits="4M")
    _make_clip(clip=project_dir / "media" / "1987-casting.mp4", size="320x180", seconds=2, video_bits="100k")
    project = json.loads((project_dir / "project.json").read_text(encoding="utf-8"))
    project["scenes"][0]["animations"][0]["recording"] = "resource:2024-interview.mp4@0.5-2.5"
    project["scenes"][1]["animations"][0]["recording"] = "resource:1987-casting.mp4@0.2-1.8"
    (project_dir / "project.json").write_text(json.dumps(project), encoding="utf-8")
    large_bytes = (project_dir / "media" / "2024-interview.mp4").read_bytes()
    assert len(large_bytes) > sample_store.SAMPLE_FILE_BYTES_LIMIT, "the test's large clip must be over the limit"

    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)

    kept_clip = _kept_media(samples_dir=samples_dir)["2024-interview.mp4"]
    assert kept_clip.stat().st_size <= sample_store.SAMPLE_FILE_BYTES_LIMIT
    kept, source = _probe_clip(clip=kept_clip), _probe_clip(clip=project_dir / "media" / "2024-interview.mp4")
    assert abs(kept["seconds"] - source["seconds"]) < 0.1, "the same length, so a scene's cut still finds its words"
    assert kept["height"] == 720 and kept["has_sound"]
    assert (project_dir / "media" / "2024-interview.mp4").read_bytes() == large_bytes, "the project's own clip is not changed"
    assert _kept_media(samples_dir=samples_dir)["1987-casting.mp4"].read_bytes() == (project_dir / "media" / "1987-casting.mp4").read_bytes(), \
        "a clip under the limit is kept as it is"
    assert not list(samples_dir.rglob("*shrinking*")), "no half-made copy is left"


def test_a_short_clip_over_the_limit_gets_a_small_copy_that_two_samples_share_defect(made, monkeypatch):
    # Defect: the smaller copy was given every bit the limit allows, so a 13-second film of 95 MB became a 720p copy of 80 MB, and
    # the encoder's threads made another file each time, so two samples of one video put 160 MB of the same film into git. Now
    # the copy spends at most `SHRUNK_PICTURE_BITS_PER_SECOND`, and the same clip always gives the same copy.
    projects_dir, samples_dir = made
    _make_finished_project(projects_dir=projects_dir, name="Another talk", kind="short")
    monkeypatch.setattr(sample_store, "SAMPLE_FILE_BYTES_LIMIT", 6_000_000)
    first_clip = projects_dir / "visits-by-city" / "media" / "2012-film.mp4"
    _make_clip(clip=first_clip, size="1080x1920", seconds=4, video_bits="24M")
    assert first_clip.stat().st_size > sample_store.SAMPLE_FILE_BYTES_LIMIT, "the test's clip must be over the limit"
    shutil.copyfile(src=first_clip, dst=projects_dir / "another-talk" / "media" / "2012-film.mp4")
    for folder_name in ("visits-by-city", "another-talk"):
        project_file = projects_dir / folder_name / "project.json"
        project = json.loads(project_file.read_text(encoding="utf-8"))
        project["scenes"][0]["animations"][0]["recording"] = "resource:2012-film.mp4@0.5-2.5"
        project_file.write_text(json.dumps(project), encoding="utf-8")
        sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name=folder_name, user_name=OWNER)

    first_copy = _kept_media(samples_dir=samples_dir)["2012-film.mp4"]
    second_copy = _kept_media(samples_dir=samples_dir, folder_name="another-talk")["2012-film.mp4"]
    assert first_copy == second_copy, "the film both samples use is kept one time"
    assert first_copy.stat().st_size < 4 * 1.2 * sample_store.SHRUNK_PICTURE_BITS_PER_SECOND / 8, "a short clip's copy is small"


def test_the_still_is_a_picture_640_pixels_wide_taken_from_the_finished_video(made):
    projects_dir, samples_dir = made

    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)

    thumbnail = samples_dir / "visits-by-city" / "thumbnail.jpg"
    with Image.open(thumbnail) as picture:
        assert picture.format == "JPEG" and picture.size == (640, 360)
    assert sample_store.read_thumbnail(samples_dir=samples_dir, folder_name="visits-by-city") == thumbnail.read_bytes()


def test_keeping_the_project_again_replaces_the_sample_and_keeps_its_youtube_link(made):
    projects_dir, samples_dir = made
    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)
    sample_file = samples_dir / "visits-by-city" / "sample.json"
    sample_file.write_text(json.dumps({**json.loads(sample_file.read_text(encoding="utf-8")), "youtube": "https://youtu.be/abc"}), encoding="utf-8")
    (samples_dir / "visits-by-city" / "old-leftover.txt").write_text("from the first keep", encoding="utf-8")
    saved = project_store.load_project(projects_dir=projects_dir, folder_name="visits-by-city", user_name=OWNER)
    project_store.save_project(projects_dir=projects_dir, folder_name="visits-by-city",
                               project={**saved, "scenes": [*saved["scenes"], _scene(3, OTHER_PICTURE)]}, user_name=OWNER)

    entry = sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)

    assert entry["sceneCount"] == 3 and entry["youtube"] == "https://youtu.be/abc"
    assert _file_names(samples_dir / "visits-by-city") == ["media.json", "project.json", "sample.json", "thumbnail.jpg"]
    assert sorted(_kept_media(samples_dir=samples_dir)) == [PICTURE, OTHER_PICTURE]
    assert [sample["sceneCount"] for sample in sample_store.list_samples(samples_dir=samples_dir)] == [3]


def test_a_clip_two_samples_use_is_kept_once_and_a_file_no_sample_uses_goes_defect(made):
    # Defect: each sample kept its own copy of every clip, so the 47 MB Bravo film of the three short Bikini Atoll samples sat
    # in the repository three times, 596 MB of copies in all. Now a sample lists its files, and each content sits once in
    # the samples' shared media folder.
    projects_dir, samples_dir = made
    _make_finished_project(projects_dir=projects_dir, name="Another talk", kind="short")
    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)
    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="another-talk", user_name=OWNER)

    shared_dir = samples_dir / sample_store.SHARED_MEDIA_DIR
    assert _kept_media(samples_dir=samples_dir)[PICTURE] == _kept_media(samples_dir=samples_dir, folder_name="another-talk")[PICTURE]
    assert len(list(shared_dir.iterdir())) == 1, "the picture both samples use is kept one time"

    old_sample_dir = samples_dir / "old-format"
    shutil.copytree(src=samples_dir / "visits-by-city", dst=old_sample_dir)
    (old_sample_dir / sample_store.MEDIA_LIST_FILE).unlink()
    (old_sample_dir / "media").mkdir()
    (old_sample_dir / "media" / "own-clip.mp4").write_bytes(b"a clip kept the old way")
    sample_store.share_all_samples(samples_dir=samples_dir)

    assert not (old_sample_dir / "media").exists(), "a sample kept the old way moves its files to the shared folder"
    assert _kept_media(samples_dir=samples_dir, folder_name="old-format")["own-clip.mp4"].read_bytes() == b"a clip kept the old way"
    project_dir = projects_dir / "another-talk"
    saved = project_store.load_project(projects_dir=projects_dir, folder_name="another-talk", user_name=OWNER)
    project_store.save_project(projects_dir=projects_dir, folder_name="another-talk",
                               project={**saved, "scenes": [_scene(1, OTHER_PICTURE)]}, user_name=OWNER)
    (project_dir / "media" / OTHER_PICTURE).write_bytes(b"a picture only this sample uses")
    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="another-talk", user_name=OWNER)
    shutil.rmtree(samples_dir / "another-talk")
    sample_store.share_all_samples(samples_dir=samples_dir)

    assert sorted(path.read_bytes() for path in shared_dir.iterdir()) == sorted([PICTURE.encode("utf-8"), b"a clip kept the old way"]), \
        "a shared file no sample lists any more is removed"


def test_a_project_without_a_finished_full_video_is_refused_and_leaves_no_sample(made):
    projects_dir, samples_dir = made
    project_store.create_project(projects_dir=projects_dir, project_name="No video yet", kind="short", owner=OWNER)

    with pytest.raises(StudioRequestError, match="no finished full video"):
        sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="no-video-yet", user_name=OWNER)

    assert sample_store.list_samples(samples_dir=samples_dir) == []
    assert list(samples_dir.iterdir()) == []


def test_a_user_who_cannot_open_the_project_cannot_keep_it_as_a_sample(made):
    projects_dir, samples_dir = made
    project_store.share_project(projects_dir=projects_dir, folder_name="visits-by-city", user_name=OWNER, shared_with=[],
                                known_user_names=[OWNER, OTHER])

    with pytest.raises(StudioAccessError):
        sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OTHER)

    assert list(samples_dir.iterdir()) == []


def test_the_samples_are_listed_by_title_and_a_name_that_climbs_out_of_the_folder_is_refused(made):
    projects_dir, samples_dir = made
    _make_finished_project(projects_dir=projects_dir, name="Another talk", kind="short")
    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)
    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="another-talk", user_name=OWNER)

    listed = sample_store.list_samples(samples_dir=samples_dir)

    assert [(sample["folder"], sample["title"], sample["kind"]) for sample in listed] == [("another-talk", "Another talk", "short"),
                                                                                           ("visits-by-city", "Visits by city", "long")]
    for bad_name in ("../projects", "a/b", "Visits", "no-such-sample"):
        with pytest.raises(StudioRequestError):
            sample_store.read_thumbnail(samples_dir=samples_dir, folder_name=bad_name)
        with pytest.raises(StudioRequestError):
            sample_store.start_from_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name=bad_name, user_name=OTHER)


def test_starting_from_a_sample_makes_the_users_own_project_and_the_sample_stays_as_it_was(made):
    projects_dir, samples_dir = made
    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)
    sample_before = {name: (samples_dir / "visits-by-city" / name).read_bytes() for name in _file_names(samples_dir / "visits-by-city")}

    first = sample_store.start_from_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OTHER)
    second = sample_store.start_from_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OTHER)

    assert (first["folder"], first["name"]) == ("visits-by-city-2", "Visits by city 2"), "the original's folder is taken, so the copy counts up"
    assert (second["folder"], second["name"]) == ("visits-by-city-3", "Visits by city 3")
    assert first["owner"] == OTHER and first["sharedWith"] == [] and "revision" not in first
    assert first["kind"] == "long" and first["resolution"] == [1920, 1080] and first["style"] == "neon"
    assert [scene["id"] for scene in first["scenes"]] == ["scene-1", "scene-2"]
    assert project_store.load_project(projects_dir=projects_dir, folder_name="visits-by-city-2", user_name=OTHER)["scenes"] == first["scenes"]
    assert (projects_dir / "visits-by-city-2" / "media" / PICTURE).read_bytes() == PICTURE.encode("utf-8")
    assert not (projects_dir / "visits-by-city-2" / "full").exists()
    with pytest.raises(StudioAccessError):
        project_store.load_project(projects_dir=projects_dir, folder_name="visits-by-city-2", user_name=OWNER)
    assert {name: (samples_dir / "visits-by-city" / name).read_bytes() for name in _file_names(samples_dir / "visits-by-city")} == sample_before


def test_a_sample_started_in_an_empty_projects_folder_keeps_its_own_name(made, tmp_path):
    projects_dir, samples_dir = made
    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)
    fresh_projects_dir = tmp_path / "fresh"
    fresh_projects_dir.mkdir()

    started = sample_store.start_from_sample(projects_dir=fresh_projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OTHER)

    assert (started["folder"], started["name"]) == ("visits-by-city", "Visits by city")


def test_starting_from_a_sample_in_another_language_keeps_the_pictures_and_sets_the_voice_and_the_lines(made):
    projects_dir, samples_dir = made
    sample_store.save_as_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city", user_name=OWNER)
    language_version = {"language": "ar", "voice": "higgs:arabic-thaddeus", "name": "Visits by city (Arabic)",
                        "line_dict": {"scene-1": ["الكلمات الأولى."], "scene-2": ["الكلمات الثانية."]},
                        "text_dict": {"Part 1": "الجزء الأول", "Part 2": "الجزء الثاني"}}

    started = sample_store.start_from_sample(projects_dir=projects_dir, samples_dir=samples_dir, folder_name="visits-by-city",
                                             user_name=OTHER, language_version=language_version)

    assert (started["language"], started["voice"], started["name"]) == ("ar", "higgs:arabic-thaddeus", "Visits by city (Arabic)")
    assert [scene["animations"][0]["words"] for scene in started["scenes"]] == ["الكلمات الأولى.", "الكلمات الثانية."]
    assert [scene["data"]["text"] for scene in started["scenes"]] == ["الجزء الأول", "الجزء الثاني"]
    assert (projects_dir / started["folder"] / "media" / PICTURE).read_bytes() == PICTURE.encode("utf-8")
    sample_scenes = json.loads((samples_dir / "visits-by-city" / project_store.PROJECT_FILE).read_text(encoding="utf-8"))["scenes"]
    assert sample_scenes[0]["animations"][0]["words"] == "Words 1.", "the sample stays in its own language"


def test_a_long_project_name_still_counts_up_to_a_free_folder_defect(tmp_path):
    # Defect (found while building samples): a name of 60 letters or more has its number cut off by the folder name's length, so
    # "<name> 2" and "<name> 3" were the same folder and the search for a free name never ended. Fix: the name is shortened
    # first, so the number is always part of the folder name.
    name = "A very long talk about the many ways a heart pumps blood round a body"
    project_store.create_project(projects_dir=tmp_path, project_name=name, kind="long", owner=OWNER)
    free_first = project_store.find_free_project_name(projects_dir=tmp_path, project_name=name)
    project_store.create_project(projects_dir=tmp_path, project_name=free_first, kind="long", owner=OWNER)

    free_second = project_store.find_free_project_name(projects_dir=tmp_path, project_name=name)

    assert free_first.endswith(" 2") and free_second.endswith(" 3")
    assert len(project_store.make_folder_name(project_name=free_second)) <= project_store.MAX_FOLDER_NAME_CHARS


@pytest.fixture
def sample_server(tmp_path, built_page):
    """The server on a port of its own, with this test's projects folder and samples folder."""

    projects_dir, samples_dir = tmp_path / "served-projects", tmp_path / "served-samples"
    projects_dir.mkdir()
    samples_dir.mkdir()
    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps(USERS), encoding="utf-8")
    server = studio_server.start_server(host="127.0.0.1", port=0, projects_dir=projects_dir, users_file=users_file, samples_dir=samples_dir)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}", projects_dir, samples_dir
    finally:
        server.shutdown()
        server.server_close()


def test_the_page_keeps_a_video_as_a_sample_lists_the_samples_and_starts_a_project_from_one(sample_server):
    server_url, projects_dir, samples_dir = sample_server
    _make_finished_project(projects_dir=projects_dir)
    admin_cookie = _log_in(server_url=server_url, user_name="admin")
    sara_cookie = _log_in(server_url=server_url, user_name="sara")

    status, entry = _call(url=f"{server_url}/api/projects/visits-by-city/sample", method="POST", body={}, cookie=admin_cookie)
    listed_status, listed = _call(url=f"{server_url}/api/samples", cookie=sara_cookie)
    started_status, started = _call(url=f"{server_url}/api/samples/visits-by-city/start", method="POST", body={}, cookie=sara_cookie)
    reopened_status, reopened = _call(url=f"{server_url}/api/projects/{started['folder']}", cookie=sara_cookie)

    assert status == 200 and entry["folder"] == "visits-by-city" and entry["sceneCount"] == 2
    assert listed_status == 200 and listed == [entry], "every user sees every sample, not only the one who kept it"
    assert started_status == 201 and started["owner"] == "sara" and started["name"] == "Visits by city 2"
    assert reopened_status == 200 and reopened["scenes"] == started["scenes"]
    assert (samples_dir / "visits-by-city" / "project.json").is_file()


def test_the_samples_still_is_served_as_a_jpeg_and_every_sample_call_needs_a_login(sample_server):
    server_url, projects_dir, samples_dir = sample_server
    _make_finished_project(projects_dir=projects_dir)
    admin_cookie = _log_in(server_url=server_url, user_name="admin")
    _call(url=f"{server_url}/api/projects/visits-by-city/sample", method="POST", body={}, cookie=admin_cookie)

    request = urllib.request.Request(url=f"{server_url}/api/samples/visits-by-city/thumbnail.jpg", headers={"Cookie": admin_cookie})
    with urllib.request.urlopen(request) as response:
        content_type, payload = response.headers["Content-Type"], response.read()
    refused_list = _call(url=f"{server_url}/api/samples")[0]
    refused_start = _call(url=f"{server_url}/api/samples/visits-by-city/start", method="POST", body={})[0]
    _call(url=f"{server_url}/api/projects", method="POST", body={"name": "Missing video", "kind": "short"}, cookie=admin_cookie)
    no_video_status, no_video = _call(url=f"{server_url}/api/projects/missing-video/sample", method="POST", body={}, cookie=admin_cookie)

    assert content_type == "image/jpeg" and payload == (samples_dir / "visits-by-city" / "thumbnail.jpg").read_bytes()
    assert refused_list == 401 and refused_start == 401
    assert no_video_status == 400 and "full video" in no_video["error"]
