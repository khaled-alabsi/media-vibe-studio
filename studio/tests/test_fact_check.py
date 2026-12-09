"""Feature: a video's facts checked against its sources. The language model gives a quote for each spoken sentence; a
sentence counts as said by the sources only when its quote really stands in them, so an invented quote fails the
sentence. The language model is a stand-in here."""

import json

import pytest

import fact_check_service
import maker_service
from studio_errors import StudioRequestError

SOURCES = "Chuck Norris was born in Ryan, Oklahoma, on March 10, 1940.\nHe died on March 19, 2026, aged 86."
PROJECT = {"scenes": [{"animations": [{"words": "He was born in Ryan, Oklahoma, in 1940."},
                                      {"words": "Who is Chuck Norris?"}]},
                      {"animations": [{"words": ""}, {"words": "He died in Texas at ninety."}]}]}
SETTINGS = maker_service.MakerSettings(language_url="http://stand-in", language_model="stand-in", language_key="",
                                       picture_url="", picture_model="", picture_key="", timeout_s=5)


def _answer_with(monkeypatch,
                 entry_list: list[dict]) -> None:
    content = json.dumps({"sentences": entry_list})
    monkeypatch.setattr(maker_service, "_post_json", lambda **_: {"choices": [{"message": {"content": content}}]})


def test_a_sentence_passes_only_when_its_quote_stands_in_the_sources(monkeypatch):
    _answer_with(monkeypatch=monkeypatch,
                 entry_list=[{"number": 1, "quote": "born in Ryan,  Oklahoma, on March 10, 1940", "note": ""},
                             {"number": 2, "quote": "-", "note": "a question"},
                             {"number": 3, "quote": "He died in Texas, aged 90", "note": ""}])

    result = fact_check_service.check_facts(settings=SETTINGS, project=PROJECT, sources=SOURCES)

    status_list = [(sentence["scene"], sentence["animation"], sentence["status"]) for sentence in result["sentences"]]
    assert status_list == [(1, 1, "supported"), (1, 2, "no fact"), (2, 2, "not in the sources")]
    assert "not in the sources: \"He died in Texas, aged 90\"" in result["sentences"][2]["note"]
    assert result["notFound"] == 1


def test_a_sentence_the_model_left_out_is_not_in_the_sources(monkeypatch):
    _answer_with(monkeypatch=monkeypatch, entry_list=[])

    result = fact_check_service.check_facts(settings=SETTINGS, project=PROJECT, sources=SOURCES)

    assert result["notFound"] == 3


def test_no_sources_is_refused_with_what_to_paste():
    with pytest.raises(StudioRequestError, match="Paste the sources"):
        fact_check_service.check_facts(settings=SETTINGS, project=PROJECT, sources=" ")
