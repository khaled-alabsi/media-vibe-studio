"""Feature: the pictures of one scene of a project's newest full video checked against the sentences they are shown
with. A model that reads pictures says what is on screen as each sentence ends, and a second model judges whether it
belongs to that sentence. Both models are stand-ins here, and the video is three seconds of plain colour."""

import json
from pathlib import Path

import cv2
import numpy as np
import pytest

import maker_service
import project_picture_check_service as picture_check_service
from studio_errors import StudioHostError, StudioRequestError

SETTINGS = maker_service.MakerSettings(language_url="http://stand-in", language_model="the-writer", language_key="",
                                       picture_url="", picture_model="", picture_key="", timeout_s=5,
                                       critic_model="the-judge", picture_reader_model="the-picture-reader")
TIMING = {"schemaVersion": 1, "language": "en", "totalSeconds": 3.0,     # the shape of a build's 03_timing.json
          "scenes": [{"slug": "s01-opening", "duration": 1.0,
                      "animations": [{"index": 1, "start": 0.0, "end": 1.0, "text": "Welcome."}]},
                     {"slug": "s02-the-castle", "duration": 2.0,
                      "animations": [{"index": 1, "start": 0.0, "end": 0.6, "text": "The castle was built in 1220."},
                                     {"index": 2, "start": 0.6, "end": 1.2, "text": "An army laid siege to it."},
                                     {"index": 3, "start": 1.2, "end": 2.0, "text": "A duke bought it."}]}]}
DESCRIPTIONS = {"pictures": [[1, "a stone castle on a hill", "the year 1220"],
                             [2, "a smiling man holding a bird", ""],
                             [3, "a duke signing a paper", ""]]}
JUDGEMENT = {"rows": [[1, "the castle being built", "the finished castle", "fits"],
                      [2, "an army around the castle", "a man with a bird, no castle", "fault"],
                      [3, "a duke buying the castle", "a duke signing", "fits"]],
             "issues": [{"sentence": 2, "kind": "other_subject", "severity": "minor",
                         "detail": "A man with a bird stands under a sentence about a siege."}]}
FRAMES_PER_SECOND = 10                                    # the test video's frame rate
FRAME_SIZE = (320, 180)                                   # its width and height in pixels


def _write_build(project_dir: Path,
                 number: int) -> None:
    """Write build `number` of the project: its run folder with the timing file, and its three-second video beside it."""

    run_folder = project_dir / "full" / f"video-{number}"
    run_folder.mkdir(parents=True)
    (run_folder / "03_timing.json").write_text(json.dumps(TIMING), encoding="utf-8")
    writer = cv2.VideoWriter(str(run_folder.with_suffix(".mp4")), cv2.VideoWriter_fourcc(*"mp4v"), FRAMES_PER_SECOND, FRAME_SIZE)
    for frame_number in range(3 * FRAMES_PER_SECOND):
        frame = np.full(shape=(FRAME_SIZE[1], FRAME_SIZE[0], 3), fill_value=frame_number * 8, dtype=np.uint8)
        writer.write(frame)
    writer.release()


def _answer_by_model(monkeypatch,
                     sent_list: list[dict],
                     finish_reason: str = "stop") -> None:
    def fake_post_json(**keywords):
        sent_list.append(keywords["body"])
        reading = DESCRIPTIONS if keywords["body"]["model"] == "the-picture-reader" else JUDGEMENT
        return {"choices": [{"finish_reason": finish_reason, "message": {"content": json.dumps(reading)}}]}

    monkeypatch.setattr(maker_service, "_post_json", fake_post_json)


def test_a_picture_of_another_subject_is_a_major_fault_shown_with_its_sentence_and_its_still(monkeypatch, tmp_path):
    _write_build(project_dir=tmp_path, number=1)
    _write_build(project_dir=tmp_path, number=2)
    sent_list = []
    _answer_by_model(monkeypatch=monkeypatch, sent_list=sent_list)

    result = picture_check_service.check_pictures(settings=SETTINGS, project_dir=tmp_path, scene_number=2)

    assert [body["model"] for body in sent_list] == ["the-picture-reader", "the-judge"]
    assert result["video"] == "video-2"
    assert result["scene"] == 2
    assert result["pictureCount"] == 3
    assert len(result["issues"]) == 1
    issue = result["issues"][0]
    assert (issue["sentence"], issue["kind"], issue["severity"]) == (2, "other_subject", "major")
    assert issue["words"] == "An army laid siege to it."
    assert issue["shows"] == "a smiling man holding a bird"
    assert issue["still"].startswith("data:image/jpeg;base64,/9j/")


def test_the_reader_gets_the_scenes_three_pictures_and_the_judge_none(monkeypatch, tmp_path):
    _write_build(project_dir=tmp_path, number=1)
    sent_list = []
    _answer_by_model(monkeypatch=monkeypatch, sent_list=sent_list)

    picture_check_service.check_pictures(settings=SETTINGS, project_dir=tmp_path, scene_number=2)

    reader_text = json.dumps(sent_list[0]["messages"])
    assert reader_text.count("data:image/jpeg;base64,") == 3
    assert "A duke bought it." in reader_text and "Welcome." not in reader_text
    assert "data:image" not in json.dumps(sent_list[1]["messages"])


def test_a_project_with_no_full_video_is_told_to_make_one_first(tmp_path):
    with pytest.raises(StudioRequestError, match="Make the full video first"):
        picture_check_service.check_pictures(settings=SETTINGS, project_dir=tmp_path, scene_number=1)


def test_a_scene_the_built_video_does_not_have_is_refused_by_its_number(monkeypatch, tmp_path):
    _write_build(project_dir=tmp_path, number=1)
    _answer_by_model(monkeypatch=monkeypatch, sent_list=[])

    with pytest.raises(StudioRequestError, match="there is no scene 5"):
        picture_check_service.check_pictures(settings=SETTINGS, project_dir=tmp_path, scene_number=5)


def test_with_no_model_that_reads_pictures_named_the_setting_is_named_and_nothing_is_sent(monkeypatch, tmp_path):
    _write_build(project_dir=tmp_path, number=1)
    sent_list = []
    _answer_by_model(monkeypatch=monkeypatch, sent_list=sent_list)
    settings = maker_service.MakerSettings(**{**SETTINGS.__dict__, "picture_reader_model": ""})

    with pytest.raises(StudioHostError, match="MVS_PICTURE_READER_MODEL"):
        picture_check_service.check_pictures(settings=settings, project_dir=tmp_path, scene_number=2)

    assert sent_list == []


def test_an_answer_cut_off_at_the_length_limit_says_so(monkeypatch, tmp_path):
    _write_build(project_dir=tmp_path, number=1)
    _answer_by_model(monkeypatch=monkeypatch, sent_list=[], finish_reason="length")

    with pytest.raises(StudioHostError, match="cut off at its length limit"):
        picture_check_service.check_pictures(settings=SETTINGS, project_dir=tmp_path, scene_number=2)


def test_the_setting_for_the_picture_reader_is_read_apart_from_the_picture_makers():
    settings = maker_service.read_maker_settings(environment={"MVS_PICTURE_MODEL": "the-painter",
                                                              "MVS_PICTURE_READER_MODEL": "the-picture-reader"})

    assert (settings.picture_model, settings.picture_reader_model) == ("the-painter", "the-picture-reader")
