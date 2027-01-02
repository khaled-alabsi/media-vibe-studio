"""Feature: a project made again in another language keeps its pictures and moves and gets the new voice, the new lines in the
order of its spoken animations, and the new on-screen texts."""

import pytest

import language_version_service

CONTENT = {
    "name": "Who is place, horror: Lake Nyos", "language": "en", "voice": "zonos3:default_de4d191ca7574982", "voiceTake": 43,
    "voiceSpeed": 1.0,
    "scenes": [
        {"id": "s01-hook", "data": {"texts": [{"id": "name", "text": "Lake Nyos", "place": "top_left"}]},
         "animations": [{"words": "One night.", "events": [{"action": "show", "targets": ["aerial"], "at": 0.0}]},
                        {"words": "Then the lake.", "events": []}]},
        {"id": "s08-closing", "data": {"name": "Lake Nyos", "country": "Cameroon", "city": {"name": "Yaoundé"}},
         "animations": [{"words": "", "seconds": 1.5, "events": [{"action": "rise", "targets": [], "at": 0.0}]},
                        {"words": "Since that night.", "events": []}]},
    ],
}


def _build(**changes):
    arguments = {"content": CONTENT, "language": "ar", "voice": "higgs:arabic-thaddeus",
                 "line_dict": {"s01-hook": ["ليلة واحدة.", "ثم البحيرة."], "s08-closing": ["منذ تلك الليلة."]},
                 "text_dict": {"Lake Nyos": "بحيرة نيوس", "Cameroon": "الكاميرون", "Yaoundé": "ياوندي"},
                 "name": "Who is place, horror: Lake Nyos (Arabic)"}
    arguments.update(changes)

    return language_version_service.build_language_content(**arguments)


def test_the_new_language_voice_lines_texts_and_name_are_set_and_the_silent_animation_keeps_its_place():
    made = _build()

    assert (made["language"], made["voice"], made["name"]) == ("ar", "higgs:arabic-thaddeus",
                                                               "Who is place, horror: Lake Nyos (Arabic)")
    assert "voiceTake" not in made and made["voiceSpeed"] == 1.0
    assert [animation["words"] for animation in made["scenes"][0]["animations"]] == ["ليلة واحدة.", "ثم البحيرة."]
    assert [animation["words"] for animation in made["scenes"][1]["animations"]] == ["", "منذ تلك الليلة."]
    assert made["scenes"][0]["animations"][0]["events"] == CONTENT["scenes"][0]["animations"][0]["events"]
    assert made["scenes"][0]["data"]["texts"][0]["text"] == "بحيرة نيوس"
    assert made["scenes"][1]["data"] == {"name": "بحيرة نيوس", "country": "الكاميرون", "city": {"name": "ياوندي"}}


def test_the_label_of_a_part_of_a_photo_is_shown_in_the_new_language_defect():
    # Defect: the Arabic version of a Short showed the island's name in English on its first photo, since the label of a photo's
    # part (its `note`) was not among the texts that are translated. Fix: a `note` that is a key of the texts is replaced too.
    content = {"name": "n", "scenes": [{"id": "s01", "data": {"spots": [{"id": "island", "note": "Lake Nyos"}, {"id": "date", "note": "1986"}]},
                                        "animations": [{"words": "One night.", "events": []}]}]}

    made = _build(content=content, line_dict={"s01": ["ليلة واحدة."]})

    assert [spot["note"] for spot in made["scenes"][0]["data"]["spots"]] == ["بحيرة نيوس", "1986"]


def test_the_words_that_the_story_goes_on_are_shown_in_the_new_language_defect():
    # Defect: the Arabic version of a video told in parts showed "To be continued in part 2" on its last picture, since the label
    # `continued` was not among the texts that are translated. Fix: it is replaced like every other text a viewer reads.
    content = {"name": "n", "scenes": [{"id": "s01", "data": {"continued": "To be continued in part 2"},
                                        "animations": [{"words": "One night.", "events": []}]}]}

    made = _build(content=content, line_dict={"s01": ["ليلة واحدة."]}, text_dict={"To be continued in part 2": "يتبع في الجزء الثاني"})

    assert made["scenes"][0]["data"] == {"continued": "يتبع في الجزء الثاني"}


def test_the_words_of_a_quote_card_and_the_lines_of_a_list_are_shown_in_the_new_language_defect():
    # Defect: the Arabic version of a quotation Short kept the card's words, the quote's author and the handwritten lines in
    # English, since only a few field names were translated, and its opening card was refused. Fix: a listed text is
    # translated in whatever field or list it stands.
    content = {"name": "n", "scenes": [{"id": "s01", "data": {"words": "Never again!", "author": "Ada Lund",
                                                              "lines": ["At last"], "src": "Ada Lund"}, "animations": []}]}
    made = language_version_service.build_language_content(content=content, language="ar", voice="v", line_dict={},
                                                           text_dict={"Never again!": "أبدا!", "Ada Lund": "آدا", "At last": "أخيرا"},
                                                           name="m")

    assert made["scenes"][0]["data"] == {"words": "أبدا!", "author": "آدا", "lines": ["أخيرا"], "src": "Ada Lund"}


def test_the_captions_and_quotes_of_a_film_reel_are_shown_in_the_new_language_defect():
    # Defect: a long video made again in Turkish, and its Arabic version, kept every caption and quote of the film reel in English,
    # since those stand in the camera's events and only the scene's data was translated. Fix: an event's text is replaced too, and
    # the name of the frame it stands on stays, also when that name is a text of the video.
    content = {"name": "n", "scenes": [{"id": "s01", "data": {}, "animations": [
        {"words": "One night.", "events": [{"action": "roll", "targets": ["Kili"], "at": 0.0},
                                           {"action": "caption", "targets": ["Kili"], "text": "Kili", "at": 0.4},
                                           {"action": "quote", "targets": ["Kili"], "text": "March 1948", "at": 0.5}]}]}]}

    made = _build(content=content, line_dict={"s01": ["ليلة واحدة."]}, text_dict={"Kili": "كيلي", "March 1948": "مارس ١٩٤٨"})

    assert made["scenes"][0]["animations"][0]["events"] == [{"action": "roll", "targets": ["Kili"], "at": 0.0},
                                                            {"action": "caption", "targets": ["Kili"], "text": "كيلي", "at": 0.4},
                                                            {"action": "quote", "targets": ["Kili"], "text": "مارس ١٩٤٨", "at": 0.5}]


def test_subtitle_lines_are_set_on_the_spoken_animations_while_the_spoken_words_stay():
    made = _build(subtitle_dict={"s01-hook": ["ليلة واحدة", "ثم البحيرة"], "s08-closing": ["منذ تلك الليلة"]})

    assert [animation["words"] for animation in made["scenes"][0]["animations"]] == ["ليلة واحدة.", "ثم البحيرة."]
    assert [animation.get("subtitle") for animation in made["scenes"][0]["animations"]] == ["ليلة واحدة", "ثم البحيرة"]
    assert [animation.get("subtitle") for animation in made["scenes"][1]["animations"]] == [None, "منذ تلك الليلة"]
    assert "subtitle" not in _build(language="en")["scenes"][0]["animations"][0], "with no subtitle lines the words are the subtitles"


def test_an_arabic_project_with_no_subtitle_lines_shows_each_spoken_line_without_its_vowel_marks_defect():
    # Defect: an Arabic version made without a subtitles file showed the spoken lines with every vowel mark on the screen, so each
    # video needed its subtitles written out a second time by hand. Fix: with no subtitle lines an Arabic project shows each spoken
    # line with the vowel marks taken off, and a line with none keeps its letters.
    made = _build(line_dict={"s01-hook": ["لَيْلَةٌ وَاحِدَةْ.", "ثُمَّ الْبُحَيْرَةُ."], "s08-closing": ["مُنْذُ تِلْكَ اللَّيْلَةِ."]})
    english_made = _build(language="en", line_dict={"s01-hook": ["One night.", "Then the lake."], "s08-closing": ["Since."]})

    assert [animation.get("subtitle") for animation in made["scenes"][0]["animations"]] == ["ليلة واحدة.", "ثم البحيرة."]
    assert [animation.get("subtitle") for animation in made["scenes"][1]["animations"]] == [None, "منذ تلك الليلة."]
    assert [animation.get("subtitle") for animation in english_made["scenes"][0]["animations"]] == [None, None]


def test_a_spoken_line_of_the_first_language_that_carried_a_mood_is_spoken_plain_in_the_new_one_defect():
    # Defect: an Arabic version of a Short whose English lines were "serious" kept that mood on 17 lines, and the build refused it
    # after the voice phase began, since a who-is video wants every line plain. Fix: every spoken animation of the new version is
    # set to the plain mood, and a silent animation keeps what it had.
    moody = {"id": "s01-hook", "animations": [{"words": "One night.", "mood": "serious", "events": []},
                                             {"words": "Then the lake.", "mood": "neutral", "events": []},
                                             {"words": "", "mood": "serious", "seconds": 1.0, "events": []}]}
    made = _build(content={"name": "Lake", "scenes": [moody]}, line_dict={"s01-hook": ["ليلة واحدة.", "ثم البحيرة."]}, text_dict={})

    assert [animation["mood"] for animation in made["scenes"][0]["animations"]] == ["neutral", "neutral", "serious"]
    assert moody["animations"][0]["mood"] == "serious", "the content it was made from keeps its mood"


def test_a_line_with_a_take_of_its_own_is_spoken_in_the_new_version_s_take_defect():
    # Defect: a line of the first version had a take of its own, chosen by ear for its sentence, and the new version kept that number
    # for another sentence in another voice, where it wins over the project's take. Fix: a line's own take is left out.
    content = {"name": "n", "scenes": [{"id": "s01", "animations": [{"words": "One night.", "take": 47, "events": []}]}]}

    made = _build(content=content, line_dict={"s01": ["ليلة واحدة."]})

    assert made["scenes"][0]["animations"][0] == {"words": "ليلة واحدة.", "events": [], "subtitle": "ليلة واحدة."}


def test_a_wide_video_made_in_a_new_language_draws_its_subtitles_into_the_picture_defect():
    # Defect: a long Arabic version was made with its subtitles only as a track inside the file, which YouTube does not show, so the
    # viewer saw no words. Fix: every new-language version sets the subtitles to be drawn into the picture.
    assert _build()["burnSubtitles"] is True
    assert "burnSubtitles" not in CONTENT, "the content it was made from keeps its own setting"


def test_subtitle_lines_with_another_number_than_the_lines_are_refused_by_name():
    with pytest.raises(ValueError, match="scene s01-hook has 2 spoken animations and 1 subtitle lines"):
        _build(subtitle_dict={"s01-hook": ["ليلة واحدة"], "s08-closing": ["منذ تلك الليلة"]})


def test_a_spoken_animation_with_no_events_can_be_left_out_and_the_lines_then_match_the_rest():
    made = _build(drop_dict={"s01-hook": [1]}, line_dict={"s01-hook": ["ليلة واحدة."], "s08-closing": ["منذ تلك الليلة."]})

    assert [animation["words"] for animation in made["scenes"][0]["animations"]] == ["ليلة واحدة."]
    assert len(made["scenes"][1]["animations"]) == 2, "a scene with nothing left out keeps all its animations"
    assert len(CONTENT["scenes"][0]["animations"]) == 2, "the content it was made from keeps its animation"


def test_the_thread_the_turns_and_the_links_of_the_script_are_set_on_the_project_scenes_and_spoken_lines():
    validation = {"thread": "خيط القصة", "turns": {"s01-hook": "من اسم إلى بحيرة"},
                  "links": {"s01-hook": [None, {"kind": "goes_on", "picksUp": "ليلة واحدة"}],
                            "s08-closing": [{"kind": "cause", "picksUp": "ثم البحيرة"}]}}

    made = _build(validation=validation)

    assert made["thread"] == "خيط القصة"
    assert made["scenes"][0]["turn"] == "من اسم إلى بحيرة" and "turn" not in made["scenes"][1]
    assert [animation.get("link") for animation in made["scenes"][0]["animations"]] == [None, {"kind": "goes_on", "picksUp": "ليلة واحدة"}]
    assert [animation.get("link") for animation in made["scenes"][1]["animations"]] == [None, {"kind": "cause", "picksUp": "ثم البحيرة"}], \
        "the silent animation takes no link"


def test_links_for_a_scene_with_another_number_of_spoken_lines_are_refused_by_name():
    with pytest.raises(ValueError, match="scene s01-hook has 2 spoken animations and 1 links"):
        _build(validation={"thread": "x", "turns": {}, "links": {"s01-hook": [None]}})


def test_the_voice_speed_is_set_when_given_and_left_as_it_was_when_not():
    assert _build(voice_speed=1.1)["voiceSpeed"] == 1.1
    assert _build()["voiceSpeed"] == 1.0


def test_a_photo_that_starts_at_a_sentence_still_starts_at_the_same_sentence_after_earlier_ones_are_left_out_defect():
    # Defect: a sentence left out moved every later sentence one place up, but a photo's `from_animation` (the sentence it
    # starts at) kept its old number, so the photo came one sentence late. Fix: each `from_animation` is counted again
    # without the sentences left out before it.
    content = {"name": "n", "language": "en", "voice": "v", "scenes": [
        {"id": "s03", "data": {"photos": [{"src": "a", "from_animation": 1}, {"src": "b", "from_animation": 4}]},
         "animations": [{"words": "one", "events": []}, {"words": "two", "events": []}, {"words": "three", "events": []},
                        {"words": "four", "events": []}, {"words": "five", "events": []}]}]}

    made = language_version_service.build_language_content(
        content=content, language="ar", voice="v", name="n", text_dict={}, drop_dict={"s03": [1]},
        line_dict={"s03": ["أ", "ب", "ج", "د"]})

    assert [photo["from_animation"] for photo in made["scenes"][0]["data"]["photos"]] == [1, 3]
    assert [photo["from_animation"] for photo in content["scenes"][0]["data"]["photos"]] == [1, 4]


def test_a_photo_that_started_at_the_last_sentence_left_out_starts_at_the_last_sentence_left_defect():
    # Defect: a photo that started at the scene's last sentence, left out with another sentence, was counted down to a
    # sentence number the scene no longer had, and the drawing refused the scene after the voice was made. Fix: the number
    # never goes past the last sentence left.
    content = {"name": "n", "language": "en", "voice": "v", "scenes": [
        {"id": "s05", "data": {"photos": [{"src": "a", "from_animation": 1}, {"src": "b", "from_animation": 5}]},
         "animations": [{"words": "one", "events": []}, {"words": "two", "events": []}, {"words": "three", "events": []},
                        {"words": "four", "events": []}, {"words": "five", "events": []}]}]}

    made = language_version_service.build_language_content(
        content=content, language="ar", voice="v", name="n", text_dict={}, drop_dict={"s05": [1, 4]},
        line_dict={"s05": ["أ", "ب", "ج"]})

    assert [photo["from_animation"] for photo in made["scenes"][0]["data"]["photos"]] == [1, 3]


def test_a_spoken_animation_left_out_takes_its_events_with_it():
    made = _build(drop_dict={"s01-hook": [0]}, line_dict={"s01-hook": ["ثم البحيرة."], "s08-closing": ["منذ تلك الليلة."]})

    assert [animation["words"] for animation in made["scenes"][0]["animations"]] == ["ثم البحيرة."]
    assert made["scenes"][0]["animations"][0]["events"] == [], "the first sentence's `show` event went with it"


def _make_brush_content(tour_photo_count: int) -> dict:
    """Give me a project whose photo tour of so many photos, one a sentence, is followed by a brush scene of two photos."""

    photo_list = [{"src": f"resource:{number}.jpg", "from_animation": number} for number in range(1, tour_photo_count + 1)]
    tour = {"id": "s01", "template": "spotlight_photo", "data": {"photos": photo_list, "spots": [{"id": "sea", "x": 0.1}]},
            "animations": [{"words": "A line.", "events": []} for _ in photo_list]}
    brush = {"id": "s02", "template": "brush_photo",
             "data": {"photos": [{"src": "resource:split.jpg", "from_animation": 1, "focus": {"x": 0.6, "y": 0.4}},
                                 {"src": "resource:cannery.jpg", "from_animation": 2}], "spots": [{"id": "split", "x": 0.5}]},
             "animations": [{"words": "It split.", "events": [{"action": "paint_in", "targets": [], "at": 0.0},
                                                              {"action": "circle", "targets": ["split"], "at": 0.45, "seconds": 1.0}]},
                            {"words": "A cannery.", "events": [{"action": "paint_in", "targets": [], "at": 0.0}]}]}

    return {"name": "n", "scenes": [tour, brush]}


def test_a_brush_scene_of_an_older_sample_joins_the_photo_tour_before_it_defect():
    # Defect: a video made again in Arabic kept the brush scene of its older sample, though the brush stands in no new video.
    # Fix: its sentences and photos go on in the photo tour before it, and the brush's circle becomes a camera move to that part.
    made = _build(content=_make_brush_content(tour_photo_count=4), language="tr",
                  line_dict={"s01": ["a", "b", "c", "d"], "s02": ["e", "f"]}, text_dict={})

    [tour] = made["scenes"]
    assert tour["template"] == "spotlight_photo"
    assert [animation["words"] for animation in tour["animations"]] == ["a", "b", "c", "d", "e", "f"]
    assert tour["data"]["photos"][4:] == [{"src": "resource:split.jpg", "from_animation": 5}, {"src": "resource:cannery.jpg", "from_animation": 6}]
    assert [spot["id"] for spot in tour["data"]["spots"]] == ["sea", "split"]
    assert tour["animations"][4]["events"] == [{"action": "focus", "targets": ["split"], "at": 0.45, "seconds": 2.5}]
    assert tour["animations"][5]["events"] == []


def test_a_brush_scene_stays_where_the_tour_has_no_room_for_its_photos():
    made = _build(content=_make_brush_content(tour_photo_count=5), language="tr",
                  line_dict={"s01": ["a", "b", "c", "d", "e"], "s02": ["f", "g"]}, text_dict={})

    assert [scene["template"] for scene in made["scenes"]] == ["spotlight_photo", "brush_photo"]


def test_the_content_it_was_made_from_is_not_changed():
    _build()

    assert CONTENT["language"] == "en" and CONTENT["scenes"][0]["animations"][0]["words"] == "One night."
    assert CONTENT["scenes"][0]["data"]["texts"][0]["text"] == "Lake Nyos"


def test_a_scene_with_another_number_of_lines_than_spoken_animations_is_refused_by_name():
    with pytest.raises(ValueError, match="scene s01-hook has 2 spoken animations and 1 lines"):
        _build(line_dict={"s01-hook": ["ليلة واحدة."], "s08-closing": ["منذ تلك الليلة."]})


def test_lines_for_a_scene_the_project_does_not_have_are_refused_by_name():
    with pytest.raises(ValueError, match="s99-extra"):
        _build(line_dict={"s01-hook": ["ا", "ب"], "s08-closing": ["ج"], "s99-extra": ["د"]})
