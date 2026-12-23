"""A spoken line or a subtitle with no space after a comma, a colon or a full stop is refused by the build's project check,
before the voice."""

import inspect

from support import harness

from cli import build_command
from services import studio_project_service


def _list_refusals(subtitle: str,
                   words: str = "She told a reporter about it.") -> list[str]:
    """Give me the check's refusals of a project whose one line has these words and this subtitle."""

    scene = {"id": "s03-quote", "title": "What she told the reporter", "template": "text_card",
             "data": {}, "animations": [{"words": words, "subtitle": subtitle, "events": []}]}

    return studio_project_service.list_missing_space_refusals(project={"kind": "short", "scenes": [scene]})


def test_a_subtitle_with_no_space_before_its_quotation_is_refused_defect():
    # Defect: a German subtitle was drawn as "wie sie erzogen wurde:„Ich war wie ein kleiner Soldat", and only a look at the
    # finished video found it. Fix: the project check names the place before the voice is spoken.
    refusal_list = _list_refusals(subtitle="Sie erzählte, wie sie erzogen wurde:„Ich war wie ein kleiner Soldat.“")
    harness.check("a subtitle with no space between a colon and its quotation is refused, naming the scene and the place",
                  len(refusal_list) == 1 and "What she told the reporter" in refusal_list[0]
                  and "wurde:„Ich" in refusal_list[0] and "subtitle" in refusal_list[0],
                  str(refusal_list))
    word_list = _list_refusals(subtitle="",
                               words="Hayden was born in New York.Her mother was an actress,and she managed her.")
    harness.check("spoken words with two missing spaces are refused, one line for each",
                  len(word_list) == 2 and "York.Her" in word_list[0] and "actress,and" in word_list[1], str(word_list))


def test_good_texts_are_not_refused_for_a_missing_space():
    good_list = ["Sie erzählte, wie sie erzogen wurde: „Ich war wie ein kleiner Soldat.“ Das war 2026.",
                 "At 10:30 it cost 1,500 euros, 2.5 times more.",
                 "Find help at findahelpline.com, or ask Dr. Smith in the U.S.A. today.",
                 "\"No was never an option.\" She meant it."]
    for text in good_list:
        refusal_list = _list_refusals(subtitle=text, words=text)
        harness.check(f"not refused: {text}", refusal_list == [], str(refusal_list))


def test_the_build_asks_for_missing_spaces():
    source = inspect.getsource(build_command.cmd_build)
    harness.check("the build command runs the check", "list_missing_space_refusals(project)" in source, "")
