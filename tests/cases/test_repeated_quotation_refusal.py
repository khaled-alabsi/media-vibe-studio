"""A video that opens on a person's own words says and shows them once: a later scene that writes or speaks them again is
refused before the voice is made."""

from support import harness

from services import studio_project_service

QUOTE = "But I kept hearing her say, 'It is too late for me. Tell the others.'"


def _build_scene(scene_id: str,
                 template: str,
                 word_list: list[str],
                 card_words: str = "") -> dict:
    """Give me a scene of this tool that speaks these lines, with `card_words` on its card when given."""

    data = {"src": "resource:portrait.jpg"}
    if card_words:
        data["words"] = card_words

    return {"id": scene_id, "template": template, "data": data,
            "animations": [{"words": words, "events": []} for words in word_list]}


def _list_refusals(later_scene: dict) -> list[str]:
    """Give me the refusals of a video that opens on the quotation and goes on with `later_scene`."""

    opening = _build_scene(scene_id="s01-words", template="transcript_quote", card_words=QUOTE,
                           word_list=["\"But I kept hearing her say,\"", "\"'It is too late for me. Tell the others.'\""])

    return studio_project_service.list_repeated_quotation_refusals({"scenes": [opening, later_scene]})


def test_a_quotation_shown_or_said_again_at_the_end_is_refused_defect():
    # The defect: every video of the quotation style closed on a second card with the same words, spoken again, and the
    # owner did not want the quotation repeated. The fix: the build refuses a later scene that writes or speaks the
    # opening's words, and the style's ending says why the words were said.
    card_list = _list_refusals(_build_scene(scene_id="s08-again", template="transcript_quote", card_words=QUOTE,
                                            word_list=["Now you know why."]))
    harness.check("a second card with the same words is refused, naming its scene",
                  len(card_list) == 1 and "'s08-again'" in card_list[0], str(card_list))
    voice_list = _list_refusals(_build_scene(scene_id="s08-again", template="set_take",
                                             word_list=["Now you know why.", "\"'It is too late for me. Tell the others.'\""]))
    harness.check("the same words spoken again without a card are refused too",
                  len(voice_list) == 1 and "'s08-again'" in voice_list[0], str(voice_list))


def test_the_words_come_back_once_at_the_end_as_a_silent_still_card_defect():
    # The defect: the owner first asked for no repeat at the end, then asked for the quotation to come back at the end
    # as a very short card with no animation on the opening's photo. The fix: a `still` card of the opening's own words
    # passes when nothing is spoken over it, and is refused when its words are other words or the narrator says them.
    still_scene = _build_scene(scene_id="s08b-words-again", template="transcript_quote", card_words=QUOTE, word_list=[""])
    still_scene["data"]["still"] = True
    harness.check("a silent still card of the opening's words passes", _list_refusals(still_scene) == [],
                  str(_list_refusals(still_scene)))
    spoken_scene = _build_scene(scene_id="s08b-words-again", template="transcript_quote", card_words=QUOTE,
                                word_list=["\"'It is too late for me. Tell the others.'\""])
    spoken_scene["data"]["still"] = True
    harness.check("a still card the narrator speaks over is refused", len(_list_refusals(spoken_scene)) == 1,
                  str(_list_refusals(spoken_scene)))
    other_scene = _build_scene(scene_id="s08b-words-again", template="transcript_quote", card_words="Try to make her laugh.",
                               word_list=[""])
    other_scene["data"]["still"] = True
    harness.check("a still card with other words is refused", len(_list_refusals(other_scene)) == 1, str(_list_refusals(other_scene)))


def test_other_words_after_the_opening_pass():
    why_list = _list_refusals(_build_scene(scene_id="s08-why", template="set_take",
                                           word_list=["This is why he said those words.", "He did it for her."]))
    harness.check("an ending that says why the words were said passes", why_list == [], str(why_list))
    other_list = _list_refusals(_build_scene(scene_id="s05-doctor", template="transcript_quote",
                                             card_words="Try to make her laugh.", word_list=["\"Try to make her laugh.\""]))
    harness.check("another quotation passes", other_list == [], str(other_list))
