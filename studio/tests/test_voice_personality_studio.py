"""Feature: voice personalities in the studio. The page offers each personality in a menu; with one chosen the moods come from
the personality (the fast preview chooses them by rule, a mood set by hand stays) and a mood tag in the words is not spoken; with
Custom (or none) the tags the person wrote speak, each part in its own mood."""

import re
import sys

import numpy as np
import pytest
import soundfile

import maker_service
import preview_video_service
import repo_paths
import studio_server

RATE = preview_video_service.OUTPUT_SAMPLE_RATE
GAPS = (0.5, 1.0, 0.25, 0.55)
TAGGED = "[excited]Twelve of twelve! [calm]Here is how."


def _import_program(module_path: str):
    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    import importlib

    return importlib.import_module(module_path)


def _speak_and_record(said_list: list):
    def speak(text, mood, speaker="narrator"):
        said_list.append((text, mood))

        return np.full(len(text.split()) * RATE, 0.1, dtype=np.float32), RATE

    return speak


def test_the_page_is_offered_each_voice_personality_in_the_order_of_the_menu():
    catalogue = studio_server.build_catalogue()

    assert [personality["id"] for personality in catalogue["personalities"]] == ["iri", "sunny", "spark", "anchor", "wren", "blitz"]
    for personality in catalogue["personalities"]:
        assert personality["title"] and personality["summary"] and personality["who"], personality["id"]


def test_with_no_personality_each_mood_tag_speaks_its_own_part_in_its_own_mood():
    said_list = []
    scene = {"id": "s", "animations": [{"words": TAGGED, "mood": "serious"}]}

    _, timing = preview_video_service.speak_scene(scene=scene, speak=_speak_and_record(said_list), gap_seconds=GAPS,
                                                  is_tag_written=True)

    assert said_list == [("Twelve of twelve!", "excited"), ("Here is how.", "calm")]
    assert timing["animations"][0]["words"] == 6, "the time counts the words that are heard, never the tags"


def test_words_before_the_first_tag_are_spoken_in_the_animations_own_mood():
    said_list = []
    scene = {"id": "s", "animations": [{"words": "Hello there. [excited]Wow!", "mood": "happy"}]}

    preview_video_service.speak_scene(scene=scene, speak=_speak_and_record(said_list), gap_seconds=GAPS, is_tag_written=True)

    assert said_list == [("Hello there.", "happy"), ("Wow!", "excited")]


def test_with_a_personality_a_tag_in_the_words_is_not_spoken_and_the_animations_mood_speaks_all_of_it():
    said_list = []
    scene = {"id": "s", "animations": [{"words": TAGGED, "mood": "warm"}]}

    _, timing = preview_video_service.speak_scene(scene=scene, speak=_speak_and_record(said_list), gap_seconds=GAPS,
                                                  is_tag_written=False)

    assert said_list == [("Twelve of twelve!", "warm"), ("Here is how.", "warm")]
    assert timing["animations"][0]["words"] == 6


def test_words_with_no_tag_are_spoken_as_before_in_either_case():
    for is_tag_written in (True, False):
        said_list = []
        scene = {"id": "s", "animations": [{"words": "One two. Three, 3.5 GB [1].", "mood": "calm"}]}

        preview_video_service.speak_scene(scene=scene, speak=_speak_and_record(said_list), gap_seconds=GAPS,
                                          is_tag_written=is_tag_written)

        assert said_list == [("One two.", "calm"), ("Three, 3.5 GB [1].", "calm")], "a bracket that is no mood stays words"


def _make_speaker(monkeypatch, tmp_path, personality):
    from services import model_endpoint_client, tts_service

    asked_list = []

    def fake_speak(engine, voice, text, language, mood="calm", speed_factor=1.0, personality=""):
        asked_list.append((mood, personality))
        path = tmp_path / f"say-{len(asked_list)}.wav"
        soundfile.write(path, np.full(RATE, 0.1, dtype=np.float32), RATE, subtype="FLOAT")

        return path

    monkeypatch.setattr(tts_service, "speak_with_engine", fake_speak)
    monkeypatch.setattr(model_endpoint_client, "find_endpoints", lambda kind: [])

    return preview_video_service.Speaker(language="en", voice="af_heart", personality=personality), asked_list


def test_the_preview_voice_speaks_in_the_personality_the_project_chose(monkeypatch, tmp_path):
    speaker, asked_list = _make_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, personality="spark")

    speaker.speak("Hello there.", "happy")

    assert asked_list == [("happy", "spark")]
    assert speaker.is_tag_written is False, "a personality gives the moods, so its tags are dropped"


def test_with_custom_or_no_personality_the_voice_is_given_none_and_the_tags_speak(monkeypatch, tmp_path):
    for personality in ("", "custom"):
        speaker, asked_list = _make_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, personality=personality)

        speaker.speak("Hello there.", "happy")

        assert asked_list == [("happy", "")], "Custom is no personality: the default mood table speaks"
        assert speaker.is_tag_written is True


def test_the_preview_gives_each_line_not_set_by_hand_the_mood_of_its_kind_in_the_personality(monkeypatch, tmp_path):
    speaker, _ = _make_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, personality="wren")
    voice_personality_service = _import_program("services.voice_personality_service")
    scene_list = [{"id": "s1", "animations": [{"words": "Hello and welcome.", "mood": "calm"},
                                              {"words": "Which game is the fastest?", "mood": "calm"},
                                              {"words": "This one I chose myself.", "mood": "sad", "moodByHand": True},
                                              {"words": "Thanks for watching, see you next time.", "mood": "calm"}]}]

    chosen = speaker.choose_scene_moods(scene_list=scene_list)

    mood_list = [animation["mood"] for animation in chosen[0]["animations"]]
    find = voice_personality_service.find_mood_for_kind
    assert mood_list == [find(personality="wren", kind="greeting"), find(personality="wren", kind="question"), "sad",
                         find(personality="wren", kind="goodbye")]
    assert scene_list[0]["animations"][0]["mood"] == "calm", "the project's own scenes are never changed"


def test_with_no_personality_the_moods_of_the_scenes_are_left_as_they_are(monkeypatch, tmp_path):
    speaker, _ = _make_speaker(monkeypatch=monkeypatch, tmp_path=tmp_path, personality="custom")
    scene_list = [{"id": "s1", "animations": [{"words": "Hello and welcome.", "mood": "calm"}]}]

    assert speaker.choose_scene_moods(scene_list=scene_list) == scene_list


def test_the_voice_a_person_makes_for_one_animation_never_says_the_mood_tags(monkeypatch, tmp_path):
    spoken_list = []
    monkeypatch.setattr(maker_service, "_speak_with_kokoro", lambda text, voice: spoken_list.append(text) or b"RIFF....WAVE")
    monkeypatch.setattr(maker_service, "_read_wav_seconds", lambda wav_bytes: 1.0)
    (tmp_path / "heart" / "media").mkdir(parents=True)

    maker_service.make_voice(project_dir=tmp_path / "heart", text="[happy]The heart pumps. [calm]Blood moves.", face="", voice="af_heart",
                             language="en")

    assert spoken_list == ["The heart pumps. Blood moves."]


def test_the_length_the_server_estimates_counts_the_words_that_are_heard_never_the_mood_tags():
    import animation_timing_service

    assert animation_timing_service.count_words(text=TAGGED) == 6
    assert animation_timing_service.count_words(text="Look at [1] and [a, b].") == 6, "a bracket that is no mood is words"


def test_the_pages_list_of_mood_names_is_the_one_the_program_reads_tags_by():
    page_source = (repo_paths.WEB_DIR / "src" / "mood_tags.js").read_text(encoding="utf-8")
    page_names = re.findall(r'"([a-z]+)"', re.search(r"export const MOOD_NAMES = \[(.*?)\];", page_source, re.S).group(1))
    mood_tag_utils = _import_program("utils.mood_tag_utils")

    assert page_names == list(mood_tag_utils.MOOD_NAME_LIST)
