"""Feature: the pre-video, a project shown as cards with every line spoken and the pictures on screen during it, before
any video is built."""

import json

import numpy as np
from PIL import Image

import pre_video_service

RATE = 24000                                                  # the stand-in voice's rate


class _StandInSpeaker:
    """Half a second of silence per word, so a line's length is known."""

    made_list: list[dict] = []                                # what each speaker was made with, newest last

    def __init__(self, language: str,
                 voice: str,
                 draft_engine: str,
                 voice_speed: object) -> None:
        self.voice = voice
        _StandInSpeaker.made_list.append({"draft_engine": draft_engine, "voice_speed": voice_speed})

    def speak(self, text: str,
              mood: str) -> tuple[np.ndarray, int]:
        return np.zeros(int(0.5 * RATE * len(text.split())), dtype=np.float32), RATE


def _make_project(project_dir) -> None:
    """A project of two scenes: the first shows three photos coming in on lines 1, 2 and 3; the second one clip."""

    (project_dir / "media").mkdir(parents=True)
    for name in ("a.jpg", "b.jpg", "c.jpg", "clip.webm"):
        (project_dir / "media" / name).write_bytes(b"stand-in")
    project = {"name": "Test place", "language": "en", "voice": "velvet:michael", "scenes": [
        {"id": "s01", "title": "First", "context": "The start.", "template": "spotlight_photo",
         "data": {"photos": [{"src": "resource:a.jpg", "from_animation": 1}, {"src": "resource:b.jpg", "from_animation": 2},
                             {"src": "resource:c.jpg", "from_animation": 3}]},
         "animations": [{"words": "one two"}, {"words": "three four five", "subtitle": "drei vier fünf"},
                        {"words": "six"}, {"words": ""}]},
        {"id": "s02", "title": "Second", "context": "", "template": "screen_recording",
         "data": {"clips": [{"src": "resource:clip.webm"}]}, "animations": [{"words": "seven eight"}]}]}
    (project_dir / "project.json").write_text(json.dumps(project), encoding="utf-8")


def test_a_line_shows_the_picture_that_came_in_last_at_or_before_it():
    use_list = [pre_video_service.PictureUse(name="a.jpg", from_line=1),
                pre_video_service.PictureUse(name="b.jpg", from_line=2),
                pre_video_service.PictureUse(name="c.jpg", from_line=4)]

    assert pre_video_service.find_line_pictures(use_list=use_list, line_number=1) == ["a.jpg"]
    assert pre_video_service.find_line_pictures(use_list=use_list, line_number=3) == ["b.jpg"]
    assert pre_video_service.find_line_pictures(use_list=use_list, line_number=5) == ["c.jpg"]


def test_pictures_without_a_line_of_their_own_all_show_from_the_first_line():
    data = {"clips": [{"src": "resource:x.webm"}, {"src": "resource:y.webm"}], "title": "not a picture"}
    use_list = pre_video_service._collect_picture_uses(value=data)

    assert [(use.name, use.from_line) for use in use_list] == [("x.webm", 1), ("y.webm", 1)]
    assert pre_video_service.find_line_pictures(use_list=use_list, line_number=1) == ["x.webm", "y.webm"]


def test_the_mp4_shows_each_line_with_its_picture_and_its_words():
    data = {"scenes": [{"lines": [{"words": "one two", "subtitle": "", "audio": "audio/01-01.mp3", "seconds": 1.0,
                                   "pictures": []},
                                  {"words": "three four five", "subtitle": "drei vier fünf", "audio": "audio/01-02.mp3",
                                   "seconds": 1.5, "pictures": ["pictures/a.jpg"]}]},
                       {"lines": [{"words": "six", "subtitle": "", "audio": "audio/02-01.mp3", "seconds": 0.5,
                                   "pictures": []},
                                  {"words": "seven", "subtitle": "", "audio": "audio/02-02.mp3", "seconds": 2.0,
                                   "pictures": ["pictures/b.jpg", "pictures/c.jpg"]}]}]}

    plan = pre_video_service.plan_pre_video_mp4(data=data)

    # a line with no picture before any picture shows the first picture of the video; later, the picture before it
    assert [(frame.picture, frame.seconds, frame.words, frame.subtitle) for frame in plan.frame_list] == [
        ("pictures/a.jpg", 1.0, "one two", ""), ("pictures/a.jpg", 1.5, "three four five", "drei vier fünf"),
        ("pictures/a.jpg", 0.5, "six", ""), ("pictures/b.jpg", 2.0, "seven", "")]
    assert plan.audio_list == ["audio/01-01.mp3", "audio/01-02.mp3", "audio/02-01.mp3", "audio/02-02.mp3"]


def _look_at_frames(argument_list: list[str],
                    folder,
                    seen_list: list) -> None:
    """A stand-in for ffmpeg: keep its arguments and the size and brightest bottom pixel of each frame it was given."""

    for frame_path in sorted(folder.glob("frame-*.jpg")):
        with Image.open(frame_path) as frame:
            bottom = frame.convert("L").crop((0, frame.height * 3 // 4, frame.width, frame.height))
            seen_list.append((argument_list, frame_path.name, frame.size, bottom.getextrema()[1]))


def test_the_mp4_writes_accented_letters_defect():
    # Defect: the MP4 wrote "Louis R□ard" for "Louis Réard", since Pillow's built-in font has no accented letters.
    # Fix: the words are written in Inter, the font of the finished videos' subtitles.
    font = pre_video_service._load_mp4_font(size=30)
    missing_glyph = bytes(font.getmask("\U000F0000"))           # a code point no font draws: its empty-glyph box

    assert bytes(font.getmask("é")) != missing_glyph
    assert bytes(font.getmask("ü")) != missing_glyph


def test_the_mp4_is_made_by_an_ffmpeg_with_no_subtitles_filter_defect(tmp_path, monkeypatch):
    # Defect: the pre-video MP4 stopped with ffmpeg's exit 234, since Homebrew's ffmpeg has no subtitles filter.
    # Fix: each line's words are drawn onto its picture first, and ffmpeg only joins the finished frames.
    out_dir = tmp_path / "pre-video"
    (out_dir / "pictures").mkdir(parents=True)
    Image.new(mode="RGB", size=(400, 300), color="black").save(out_dir / "pictures" / "a.jpg")
    data = {"scenes": [{"lines": [{"words": "one two", "subtitle": "eins zwei", "audio": "audio/01-01.mp3",
                                   "seconds": 1.0, "pictures": ["pictures/a.jpg"]}]}]}
    (out_dir / "data.json").write_text(json.dumps(data), encoding="utf-8")
    seen_list = []
    monkeypatch.setattr(pre_video_service, "_run_ffmpeg",
                        lambda argument_list, folder: _look_at_frames(argument_list=argument_list, folder=folder,
                                                                      seen_list=seen_list))

    pre_video_service.write_pre_video_mp4(out_dir=out_dir, resolution=[1920, 1080])

    assert len(seen_list) == 1
    argument_list, frame_name, frame_size, brightest = seen_list[0]
    assert "subtitles" not in " ".join(argument_list)
    assert frame_name == "frame-0001.jpg"
    assert frame_size == (1280, 720)
    assert brightest > 200                                    # the white words stand on the black picture's bottom


def test_the_page_holds_every_spoken_line_with_its_length_sound_and_pictures(tmp_path, monkeypatch):
    project_dir = tmp_path / "test-place"
    _make_project(project_dir=project_dir)
    made_list = []
    monkeypatch.setattr(pre_video_service, "SPEAKER_FACTORY", _StandInSpeaker)
    monkeypatch.setattr(pre_video_service, "_make_picture",
                        lambda source, target, crop, start_second: made_list.append(target.name))
    monkeypatch.setattr(pre_video_service, "_write_mp3", lambda samples, rate, target: target.write_bytes(b"mp3"))

    page = pre_video_service.build_pre_video(project_dir=project_dir, limit_seconds=900.0)
    data = json.loads((page.parent / "data.json").read_text(encoding="utf-8"))
    first, second = data["scenes"]

    assert page.read_text(encoding="utf-8").startswith("<!DOCTYPE html>")
    assert data["limitSeconds"] == 900.0
    assert [line["words"] for line in first["lines"]] == ["one two", "three four five", "six"]
    assert [line["seconds"] for line in first["lines"]] == [1.0, 1.5, 0.5]
    assert [line["pictures"] for line in first["lines"]] == [["pictures/a.jpg"], ["pictures/b.jpg"], ["pictures/c.jpg"]]
    assert first["lines"][1]["subtitle"] == "drei vier fünf"
    assert second["lines"][0]["pictures"] == ["pictures/clip.jpg"]
    assert sorted(made_list) == ["a.jpg", "b.jpg", "c.jpg", "clip.jpg"]
    assert all((page.parent / line["audio"]).is_file() for scene in data["scenes"] for line in scene["lines"])


def test_the_pre_video_speaks_in_the_stand_in_voice_asked_for_at_the_projects_narrator_speed_defect(tmp_path, monkeypatch):
    # Defect: the pre-video always asked the voice server for the default stand-in voice (VelvetVoice) and stopped at its
    # first line on a server that holds only Kokoro; it also spoke at the voice's own pace, whatever narrator speed
    # (`voiceSpeed`) the project set, so its length was not the video's.
    # Fix: `build_pre_video` takes the stand-in voice (`draft_engine`, the language's default when none is named) and
    # gives it and the project's `voiceSpeed` to the speaker.
    project_dir = tmp_path / "test-place"
    _make_project(project_dir=project_dir)
    project_path = project_dir / "project.json"
    project = json.loads(project_path.read_text(encoding="utf-8"))
    project_path.write_text(json.dumps({**project, "voiceSpeed": 1.1}), encoding="utf-8")
    monkeypatch.setattr(pre_video_service, "SPEAKER_FACTORY", _StandInSpeaker)
    monkeypatch.setattr(pre_video_service, "_make_picture", lambda source, target, crop, start_second: None)
    monkeypatch.setattr(pre_video_service, "_write_mp3", lambda samples, rate, target: target.write_bytes(b"mp3"))

    pre_video_service.build_pre_video(project_dir=project_dir, limit_seconds=900.0, draft_engine="kokoro")
    asked = _StandInSpeaker.made_list[-1]
    pre_video_service.build_pre_video(project_dir=project_dir, limit_seconds=900.0)
    default = _StandInSpeaker.made_list[-1]

    assert asked == {"draft_engine": "kokoro", "voice_speed": 1.1}
    assert default == {"draft_engine": pre_video_service.preview_video_service.find_default_draft_engine(language="en"),
                       "voice_speed": 1.1}


def _write_stand_in_mp4(out_dir,
                        resolution) -> object:
    """The pre-video's MP4 without ffmpeg: a file of three bytes where the real one goes."""

    target = out_dir / "pre-video.mp4"
    target.write_bytes(b"mp4")

    return target


def test_the_studio_makes_a_projects_pre_video_in_the_background_and_hands_out_its_mp4(tmp_path, monkeypatch):
    project_dir = tmp_path / "test-place"
    _make_project(project_dir=project_dir)
    monkeypatch.setattr(pre_video_service, "SPEAKER_FACTORY", _StandInSpeaker)
    monkeypatch.setattr(pre_video_service, "_make_picture",
                        lambda source, target, crop, start_second: target.write_bytes(b"jpg"))
    monkeypatch.setattr(pre_video_service, "_write_mp3", lambda samples, rate, target: target.write_bytes(b"mp3"))
    monkeypatch.setattr(pre_video_service, "write_pre_video_mp4", _write_stand_in_mp4)
    project = {**json.loads((project_dir / "project.json").read_text(encoding="utf-8")), "folder": "test-place"}

    assert pre_video_service.find_video(project_folder="test-place", projects_dir=tmp_path) is None
    started = pre_video_service.start_pre_video(project=project,
                                                projects_dir=tmp_path,
                                                limit_seconds=0.0)
    pre_video_service.wait_for_job(project_folder="test-place")
    job = pre_video_service.read_job(project_folder="test-place", projects_dir=tmp_path)
    data = json.loads((project_dir / "pre-video" / "data.json").read_text(encoding="utf-8"))

    assert started["status"] == "running"
    assert job["status"] == "done", job
    assert job["lineCount"] == 4                              # the four spoken lines of the two scenes
    assert data["limitSeconds"] == 900.0                      # a project with no style limit is counted against 15 minutes
    assert pre_video_service.find_video(project_folder="test-place", projects_dir=tmp_path) \
        == project_dir / "pre-video" / "pre-video.mp4"


def _make_footage_mix_project(project_dir) -> None:
    """A `footage_mix` scene: a photo shown at line 1, a text at line 2, a cropped clip shown at line 3."""

    (project_dir / "media").mkdir(parents=True)
    for name in ("kili.png", "bravo.webm"):
        (project_dir / "media" / name).write_bytes(b"stand-in")
    project = {"name": "Mix", "language": "en", "voice": "zonos3:x", "scenes": [
        {"id": "sF", "title": "Money", "context": "After the return.", "template": "footage_mix",
         "data": {"footage": [{"id": "kili", "kind": "photo", "src": "resource:kili.png"},
                              {"id": "bravo", "kind": "clip", "src": "resource:bravo.webm", "clip_start": 30,
                               "clip_end": 40, "crop": {"x": 0.36, "y": 0, "width": 0.64, "height": 0.82}}],
                  "texts": [{"id": "t1", "text": "1982"}]},
         "animations": [{"words": "one two", "events": [{"action": "show", "targets": ["kili"], "at": 0.0}]},
                        {"words": "three", "events": [{"action": "text", "targets": ["t1"], "at": 0.0}]},
                        {"words": "four five", "events": [{"action": "show", "targets": ["bravo"], "at": 0.0}]}]}]}
    (project_dir / "project.json").write_text(json.dumps(project), encoding="utf-8")


def test_a_footage_mix_line_shows_the_picture_its_show_brings_defect(tmp_path, monkeypatch):
    # Defect: the long Bikini pre-video showed each footage_mix scene's first picture under every line, since a picture
    # counted as shown from line 1 unless it had `from_animation`; footage_mix says it with a `show` in the line.
    # Fix: a footage item shows from the first line whose `show` or `insert` names it.
    project_dir = tmp_path / "mix"
    _make_footage_mix_project(project_dir=project_dir)
    monkeypatch.setattr(pre_video_service, "SPEAKER_FACTORY", _StandInSpeaker)
    monkeypatch.setattr(pre_video_service, "_make_picture", lambda source, target, crop, start_second: None)
    monkeypatch.setattr(pre_video_service, "_write_mp3", lambda samples, rate, target: target.write_bytes(b"mp3"))

    page = pre_video_service.build_pre_video(project_dir=project_dir, limit_seconds=900.0)
    data = json.loads((page.parent / "data.json").read_text(encoding="utf-8"))

    assert [line["pictures"] for line in data["scenes"][0]["lines"]] == [
        ["pictures/kili.jpg"], ["pictures/kili.jpg"], ["pictures/bravo.jpg"]]


def test_a_film_reel_line_shows_the_frame_its_roll_brings_defect(tmp_path, monkeypatch):
    # Defect: the long Bikini pre-video showed each film_reel scene's first photo under every line, since a reel's
    # frames counted as shown from line 1; a reel says which frame comes in with a `roll` in the line.
    # Fix: a reel frame shows from the first line whose `roll` names it, as a footage item does with `show`.
    project_dir = tmp_path / "reel"
    (project_dir / "media").mkdir(parents=True)
    for name in ("people.jpg", "canoe.jpg"):
        (project_dir / "media" / name).write_bytes(b"stand-in")
    project = {"name": "Reel", "language": "en", "voice": "zonos3:x", "scenes": [
        {"id": "sA2", "title": "People", "context": "Where it is.", "template": "film_reel",
         "data": {"frames": [{"id": "f1", "src": "resource:people.jpg"}, {"id": "f2", "src": "resource:canoe.jpg"}]},
         "animations": [{"words": "one two", "events": [{"action": "roll", "targets": ["f1"], "at": 0.0}]},
                        {"words": "three", "events": [{"action": "caption", "targets": ["f1"], "at": 0.0}]},
                        {"words": "four five", "events": [{"action": "roll", "targets": ["f2"], "at": 0.0}]}]}]}
    (project_dir / "project.json").write_text(json.dumps(project), encoding="utf-8")
    monkeypatch.setattr(pre_video_service, "SPEAKER_FACTORY", _StandInSpeaker)
    monkeypatch.setattr(pre_video_service, "_make_picture", lambda source, target, crop, start_second: None)
    monkeypatch.setattr(pre_video_service, "_write_mp3", lambda samples, rate, target: target.write_bytes(b"mp3"))

    page = pre_video_service.build_pre_video(project_dir=project_dir, limit_seconds=900.0)
    data = json.loads((page.parent / "data.json").read_text(encoding="utf-8"))

    assert [line["pictures"] for line in data["scenes"][0]["lines"]] == [
        ["pictures/people.jpg"], ["pictures/people.jpg"], ["pictures/canoe.jpg"]]


def test_a_cropped_clip_shows_its_crop_in_the_pre_video_defect(tmp_path, monkeypatch):
    # Defect: the pre-video showed a clip's still uncropped, with the channel name burnt into its corner that the
    # video's own crop leaves out.
    # Fix: the still of a footage item is cut by the item's `crop`.
    project_dir = tmp_path / "mix"
    _make_footage_mix_project(project_dir=project_dir)
    crop_dict = {}
    monkeypatch.setattr(pre_video_service, "SPEAKER_FACTORY", _StandInSpeaker)
    monkeypatch.setattr(pre_video_service, "_make_picture",
                        lambda source, target, crop, start_second: crop_dict.update({target.name: crop}))
    monkeypatch.setattr(pre_video_service, "_write_mp3", lambda samples, rate, target: target.write_bytes(b"mp3"))

    pre_video_service.build_pre_video(project_dir=project_dir, limit_seconds=900.0)

    assert crop_dict == {"kili.jpg": None, "bravo.jpg": {"x": 0.36, "y": 0, "width": 0.64, "height": 0.82}}


def test_a_clip_still_comes_from_the_seconds_the_scene_plays_defect(tmp_path, monkeypatch):
    # Defect: the pre-video showed a newsreel's title card ("United News") for a line that plays the newsreel from
    # second 24, since every clip's still was taken at second 1 of the file.
    # Fix: a clip's still is taken from its `clip_start`.
    project_dir = tmp_path / "mix"
    _make_footage_mix_project(project_dir=project_dir)
    start_dict = {}
    monkeypatch.setattr(pre_video_service, "SPEAKER_FACTORY", _StandInSpeaker)
    monkeypatch.setattr(pre_video_service, "_make_picture",
                        lambda source, target, crop, start_second: start_dict.update({target.name: start_second}))
    monkeypatch.setattr(pre_video_service, "_write_mp3", lambda samples, rate, target: target.write_bytes(b"mp3"))

    pre_video_service.build_pre_video(project_dir=project_dir, limit_seconds=900.0)

    assert start_dict == {"kili.jpg": 0.0, "bravo.jpg": 30.0}


def test_the_crop_filter_cuts_the_share_of_the_picture_it_names():
    assert pre_video_service.build_crop_filter(crop={"x": 0.36, "y": 0, "width": 0.64, "height": 0.82}) == \
        "crop=iw*0.64:ih*0.82:iw*0.36:ih*0,"
    assert pre_video_service.build_crop_filter(crop=None) == ""
