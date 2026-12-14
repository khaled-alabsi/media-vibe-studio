"""Feature: the pre-video, a project shown as cards with every line spoken and the pictures on screen during it, before
any video is built."""

import json

import numpy as np

import pre_video_service

RATE = 24000                                                  # the stand-in voice's rate


class _StandInSpeaker:
    """Half a second of silence per word, so a line's length is known."""

    def __init__(self, language: str,
                 voice: str) -> None:
        self.voice = voice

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


def test_the_page_holds_every_spoken_line_with_its_length_sound_and_pictures(tmp_path, monkeypatch):
    project_dir = tmp_path / "test-place"
    _make_project(project_dir=project_dir)
    made_list = []
    monkeypatch.setattr(pre_video_service, "SPEAKER_FACTORY", _StandInSpeaker)
    monkeypatch.setattr(pre_video_service, "_make_picture", lambda source, target: made_list.append(target.name))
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
