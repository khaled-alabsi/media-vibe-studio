"""Feature: a project's words read as its viewer hears them. The story critic says what leads to each sentence and what
in the whole video loses the viewer; every sentence it finds nothing leading to is a thrown fact. The language model is
a stand-in here."""

import json

import pytest

import maker_service
import project_story_check_service as story_check_service
from studio_errors import StudioHostError, StudioRequestError

PROJECT = {"scenes": [{"title": "Welcome", "animations": [{"words": "Welcome. Here is the castle."},
                                                          {"words": "It was built in 1220."}]},
                      {"title": "Owners", "animations": [{"words": ""}, {"words": "A duke bought it in 1400."}]}]}
SETTINGS = maker_service.MakerSettings(language_url="http://stand-in", language_model="the-writer", language_key="",
                                       picture_url="", picture_model="", picture_key="", timeout_s=5,
                                       critic_model="the-critic")


def _answer_with(monkeypatch,
                 decoded: dict,
                 sent_list: list[dict]) -> None:
    content = "Here is my reading:\n" + json.dumps(decoded)

    def fake_post_json(**keywords):
        sent_list.append(keywords["body"])
        return {"choices": [{"message": {"content": content}}]}

    monkeypatch.setattr(maker_service, "_post_json", fake_post_json)


def test_a_sentence_nothing_leads_to_is_a_major_thrown_fact_with_the_critics_link(monkeypatch):
    sent_list = []
    _answer_with(monkeypatch=monkeypatch, sent_list=sent_list,
                 decoded={"links": [[1, 2, "the castle named before", "goes_on", ""],
                                    [2, 2, "only a time", "`nothing`", "Two centuries later, a duke bought it."]],
                          "issues": [{"scene": 1, "animation": 0, "kind": "flat_opening", "severity": "major",
                                      "detail": "a list of stops", "fix": "Welcome. This castle changed hands ..."}],
                          "viewer": "I would stop at scene 2."})

    result = story_check_service.check_story(settings=SETTINGS, project=PROJECT)

    assert result["thrownFacts"] == 1
    assert [(issue["scene"], issue["animation"], issue["kind"]) for issue in result["issues"]] == [(2, 2, "thrown_fact"),
                                                                                                    (1, 0, "flat_opening")]
    assert result["issues"][0]["severity"] == "major"
    assert result["issues"][0]["fix"] == "Two centuries later, a duke bought it."
    assert result["viewer"] == "I would stop at scene 2."


def test_a_list_scene_the_model_marked_minor_counts_as_major_defect(monkeypatch):
    # Defect: a local critic marked a scene of numbers `minor` though its instruction says such a scene is always major.
    # Fix: the program sets a flat opening, a video with no thread and a list scene to major itself.
    _answer_with(monkeypatch=monkeypatch, sent_list=[],
                 decoded={"links": [], "viewer": "",
                          "issues": [{"scene": 1, "animation": 0, "kind": "list_scene", "severity": "minor", "detail": "", "fix": ""},
                                     {"scene": 2, "animation": 0, "kind": "no_pull", "severity": "minor", "detail": "", "fix": ""}]})

    result = story_check_service.check_story(settings=SETTINGS, project=PROJECT)

    assert [issue["severity"] for issue in result["issues"]] == ["major", "minor"]


def test_a_whole_video_fault_written_as_a_link_row_is_listed_as_that_fault_defect(monkeypatch):
    # Defect: a local critic put "the welcome is flat" in its link rows, and the page showed it as a sentence nothing leads to.
    # Fix: a link row whose reason is a fault's kind becomes that fault, major when the kind always is.
    _answer_with(monkeypatch=monkeypatch, sent_list=[],
                 decoded={"links": [[1, 2, "flat_opening", "nothing", "Welcome. This is the story of a castle."]],
                          "issues": [], "viewer": ""})

    result = story_check_service.check_story(settings=SETTINGS, project=PROJECT)

    assert result["thrownFacts"] == 0
    assert [(issue["kind"], issue["severity"], issue["fix"]) for issue in result["issues"]] == [
        ("flat_opening", "major", "Welcome. This is the story of a castle.")]


def test_the_critic_gets_its_workers_instruction_the_numbered_words_and_the_critic_model(monkeypatch):
    sent_list = []
    _answer_with(monkeypatch=monkeypatch, sent_list=sent_list, decoded={"links": [], "issues": [], "viewer": ""})

    story_check_service.check_story(settings=SETTINGS, project=PROJECT)

    body = sent_list[0]
    assert body["model"] == "the-critic"
    assert body["messages"][0]["content"].startswith("# Your job\n\nYou judge the spoken words of a video as its viewer")
    assert "{{INJECT" not in body["messages"][0]["content"]
    assert "Scene 1: Welcome\n  1. Welcome. Here is the castle.\n  2. It was built in 1220." in body["messages"][1]["content"]
    assert "Scene 2: Owners\n  2. A duke bought it in 1400." in body["messages"][1]["content"]


def test_with_no_critic_model_the_language_model_reads_the_words(monkeypatch):
    sent_list = []
    _answer_with(monkeypatch=monkeypatch, sent_list=sent_list, decoded={"links": [], "issues": [], "viewer": ""})
    settings = maker_service.MakerSettings(**{**SETTINGS.__dict__, "critic_model": ""})

    story_check_service.check_story(settings=settings, project=PROJECT)

    assert sent_list[0]["model"] == "the-writer"


def test_an_answer_with_no_json_asks_to_try_again(monkeypatch):
    monkeypatch.setattr(maker_service, "_post_json", lambda **_: {"choices": [{"message": {"content": "I liked it."}}]})

    with pytest.raises(StudioHostError, match="Try again"):
        story_check_service.check_story(settings=SETTINGS, project=PROJECT)


def test_a_reading_cut_off_at_the_length_limit_says_so(monkeypatch):
    monkeypatch.setattr(maker_service, "_post_json",
                        lambda **_: {"choices": [{"finish_reason": "length", "message": {"content": "{\"links\": [[1, 2"}}]})

    with pytest.raises(StudioHostError, match="cut off at its length limit"):
        story_check_service.check_story(settings=SETTINGS, project=PROJECT)


def test_a_project_with_no_words_is_refused_with_what_is_missing():
    with pytest.raises(StudioRequestError, match="no spoken words"):
        story_check_service.check_story(settings=SETTINGS, project={"scenes": [{"animations": [{"words": " "}]}]})
