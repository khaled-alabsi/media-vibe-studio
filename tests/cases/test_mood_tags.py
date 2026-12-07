"""Mood tags: a person writes `[excited]Twelve of twelve! [calm]Here is how.` in the words of an animation and the voice says
each part in its mood. The tags are never spoken and never reach any reader of the plain words. With a voice personality
chosen the person writes no tags: any tag left in the words is dropped and the personality gives the moods. No model is
loaded here."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from support import harness

import config
from services import narration_service
from services import studio_project_service
from services import tts_service
from utils import mood_tag_utils

TEMPLATE = sorted(config.TEMPLATE_NAMES)[0]


def _build_project(words: str,
                   personality: str,
                   mood: str = "calm") -> dict:
    return {"name": "Mood tags", "kind": "short", "personality": personality,
            "scenes": [{"title": "Scene", "template": TEMPLATE,
                        "animations": [{"words": words, "mood": mood, "events": []}]}]}


def test_the_words_are_cut_into_one_part_for_each_mood_and_the_tags_are_not_in_the_parts():
    segment_list = mood_tag_utils.split_mood_segments(text="[excited]Twelve of twelve! [calm]Here is how.", first_mood="happy")
    harness.check("each tag starts a part in its mood, the tag itself is gone",
                  segment_list == [{"text": "Twelve of twelve!", "mood": "excited"}, {"text": "Here is how.", "mood": "calm"}],
                  str(segment_list))
    leading_list = mood_tag_utils.split_mood_segments(text="Hello. [serious]Now the numbers.", first_mood="warm")
    harness.check("the words before the first tag are said in the animation's own mood",
                  leading_list == [{"text": "Hello.", "mood": "warm"}, {"text": "Now the numbers.", "mood": "serious"}],
                  str(leading_list))
    stacked_list = mood_tag_utils.split_mood_segments(text="[sad][curious]Why?", first_mood="calm")
    harness.check("a tag followed at once by another tag says nothing and is skipped",
                  stacked_list == [{"text": "Why?", "mood": "curious"}], str(stacked_list))


def test_a_square_bracket_that_is_not_a_mood_stays_in_the_words():
    for words in ["See the paper [1] for the proof.", "It is [not] a mood.", "A list [a, b] stays."]:
        harness.check(f"{words!r} is left as it is", mood_tag_utils.strip_mood_tags(text=words) == words
                      and not mood_tag_utils.has_mood_tags(text=words), words)
    harness.check("a mood tag is found whatever its letter case", mood_tag_utils.has_mood_tags(text="[Happy]Yes."))


def test_the_plain_words_hold_no_tag_and_no_double_space():
    stripped = mood_tag_utils.strip_mood_tags(text="[excited]Twelve of twelve! [calm]Here is how.")
    harness.check("the tags are removed and the words read as written", stripped == "Twelve of twelve! Here is how.", stripped)
    close = mood_tag_utils.strip_mood_tags(text="Wow [calm].")
    harness.check("a tag in front of a full stop leaves no space before it", close == "Wow.", close)


def test_the_studio_build_keeps_the_moods_of_the_tags_when_the_person_writes_them():
    for personality in ["", "custom"]:
        script = studio_project_service._build_script(project=_build_project(words="[excited]Twelve of twelve! [calm]Here is how.",
                                                                           personality=personality),
                                                    slug_list=["s01-scene"])
        animation = script["scenes"][0]["animations"][0]
        harness.check(f"personality {personality!r}: the animation's text has no tag",
                      animation["text"] == "Twelve of twelve! Here is how.", animation["text"])
        harness.check(f"personality {personality!r}: the animation keeps a part for each mood",
                      animation.get("moodSegments") == [{"text": "Twelve of twelve!", "mood": "excited"},
                                                        {"text": "Here is how.", "mood": "calm"}], str(animation))
        harness.check(f"personality {personality!r}: the animation's own mood is its first part's",
                      animation["mood"] == "excited", animation["mood"])


def test_with_a_personality_a_tag_left_in_the_words_is_dropped_and_the_moods_are_not_the_tags():
    script = studio_project_service._build_script(project=_build_project(words="[excited]Twelve of twelve! [calm]Here is how.",
                                                                       personality="anchor", mood="serious"),
                                                slug_list=["s01-scene"])
    animation = script["scenes"][0]["animations"][0]
    harness.check("the text has no tag", animation["text"] == "Twelve of twelve! Here is how.", animation["text"])
    harness.check("no part is made for a tag, the personality gives the mood", "moodSegments" not in animation, str(animation))
    harness.check("the mood is the one the animation was given, not a tag's", animation["mood"] == "serious", animation["mood"])


def test_a_mood_the_person_chose_by_hand_is_carried_to_the_script_as_set_by_hand():
    project = _build_project(words="Plain words.", personality="spark", mood="sad")
    project["scenes"][0]["animations"][0]["moodByHand"] = True
    script = studio_project_service._build_script(project=project, slug_list=["s01-scene"])
    animation = script["scenes"][0]["animations"][0]
    harness.check("the animation keeps the mood and says the person set it", animation["mood"] == "sad"
                  and animation.get("moodByHand") is True, str(animation))
    plain = studio_project_service._build_script(project=_build_project(words="Plain words.", personality="spark"),
                                                 slug_list=["s01-scene"])
    harness.check("an animation whose mood nobody chose is not marked", "moodByHand" not in plain["scenes"][0]["animations"][0],
                  str(plain))


def test_words_with_no_tag_build_the_same_animation_as_before():
    script = studio_project_service._build_script(project=_build_project(words="Plain words, no tag.", personality=""),
                                                slug_list=["s01-scene"])
    animation = script["scenes"][0]["animations"][0]
    harness.check("the text is the words as written", animation["text"] == "Plain words, no tag.", animation["text"])
    harness.check("no parts are made", "moodSegments" not in animation, str(animation))


def test_an_animation_of_only_tags_has_nothing_to_say_and_is_refused_by_name():
    try:
        studio_project_service._check_scenes(_build_project(words="[excited] [calm]", personality=""))
    except studio_project_service.BadTarget as refused:
        harness.check("the refusal says the animation has no words", "has no words" in str(refused), str(refused))
        return
    harness.check("an animation of only tags is refused", False, "no error")


def test_the_time_estimate_does_not_count_the_tags_defect():
    # defect: a tag written with a space after it ("[excited] Wow") counted as one more spoken word, so a scene's
    # estimated length was longer than its voice. The fix: the estimate reads the words with the tags removed.
    tagged = studio_project_service._estimate_seconds(_build_project(words="[excited] Wow [calm] it works", personality="")["scenes"][0])
    plain = studio_project_service._estimate_seconds(_build_project(words="Wow it works", personality="")["scenes"][0])
    harness.check("the tagged words take as long as the plain words", tagged == plain, f"{tagged} {plain}")


def test_the_narration_says_each_part_in_its_mood_one_after_the_other():
    asked: list[tuple[str, str, str]] = []
    original = narration_service.tts_service.speak_animation
    folder = Path(tempfile.mkdtemp())

    def fake_speak(text, language, mood="calm", voice=None, speed_factor=1.0, personality="", seed=None):
        asked.append((text, mood, personality))
        target = folder / f"said-{len(asked)}.wav"
        tts_service.soundfile.write(target, tts_service.np.zeros(2400, dtype=tts_service.np.float32), 24000)
        return target

    narration_service.tts_service.speak_animation = fake_speak
    try:
        animation = {"text": "Twelve of twelve! Here is how.", "mood": "excited",
                     "moodSegments": [{"text": "Twelve of twelve!", "mood": "excited"}, {"text": "Here is how.", "mood": "calm"}]}
        narration_service._write_animation_audio(animation=animation, language="en", voice=None,
                                                 animation_path=folder / "out.wav", personality="")
        length = narration_service.soundfile.info(folder / "out.wav").duration
    finally:
        narration_service.tts_service.speak_animation = original
        shutil.rmtree(folder, ignore_errors=True)
    harness.check("each part is spoken in its own mood, in order",
                  asked == [("Twelve of twelve!", "excited", ""), ("Here is how.", "calm", "")], str(asked))
    expected = 2 * 0.1 + narration_service.MOOD_SEGMENT_GAP_S
    harness.check("the two parts are joined with one short pause between them", abs(length - expected) < 0.01, f"{length} {expected}")
