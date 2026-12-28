"""The people a video draws: each has one written look, every prompt says the parts of it that are seen, and a critic compares the pictures."""

import copy

from support import harness

from services import drawn_cast_service
from services import studio_project_service

BOY_LOOK = {"age": "about thirteen years old", "hair": "short curly dark hair", "build": "thin", "clothes": "a plain rough tunic"}
BOY_HAND_PROMPT = "The hand of a boy about thirteen years old, thin, reaches from the sleeve of a plain rough tunic."
BOY_BACK_PROMPT = "A thin boy about thirteen years old with short curly dark hair, in a plain rough tunic, seen from behind."


def _make_picture(file_name: str,
                  prompt: str,
                  seen_part_list: list[str],
                  person_answer: str = "the boy: his age, build and tunic are his") -> dict:
    """Give me a drawn picture as a project records it, with the boy in it."""

    return {"file": file_name, "drawn": True, "prompt": prompt, "cast": [{"who": "the boy", "seen": seen_part_list}],
            "review": {"prompt_passes": ["first", "second", prompt],
                       "self_check": [{"question": "person", "answer": person_answer, "passed": True}]}}


def _make_project() -> dict:
    """Give me a series video that draws one boy twice, right in every part."""

    return {"concept": "film-and-series-character", "videoStyle": "stargate", "scenes": [],
            "drawnCast": {"the boy": {"look": BOY_LOOK, "source": "W2: \"the teenaged son of the chieftain\"",
                                      "side_by_side": {"critic_saw": "one thin boy of about thirteen in both", "same_person": True}}},
            "pictures": [_make_picture("hand.png", BOY_HAND_PROMPT, ["age", "build", "clothes"]),
                         _make_picture("back.png", BOY_BACK_PROMPT, ["age", "hair", "build", "clothes"])]}


def _list_refusals(project: dict) -> list[str]:
    return drawn_cast_service.list_refusals(project=project, drawn_picture_list=project["pictures"])


def _check_one_refusal(name: str,
                       project: dict,
                       words: str) -> None:
    refusal_list = _list_refusals(project)
    harness.check(name, len(refusal_list) == 1 and words in refusal_list[0], str(refusal_list))


def test_a_boy_drawn_as_another_person_in_each_picture_is_refused_defect():
    # Defect: a boy of about thirteen had a small child's hand in one drawing and another look in each one: "he look different in each image".
    # Fix: the project writes his look once, each prompt says the parts seen in the same words, and one critic compares all his pictures.
    project = _make_project()
    harness.check("a boy who is the same in both pictures passes", _list_refusals(project) == [], str(_list_refusals(project)))

    ageless = copy.deepcopy(project)
    ageless["pictures"][0]["cast"][0]["seen"] = ["build", "clothes"]
    _check_one_refusal("a hand with no age is refused", ageless, "a hand has an age too")

    unsaid = copy.deepcopy(project)
    unsaid["pictures"][0]["prompt"] = "A small hand reaches from the sleeve of a plain rough tunic. Thin fingers."
    unsaid["pictures"][0]["review"]["prompt_passes"][-1] = unsaid["pictures"][0]["prompt"]
    _check_one_refusal("a prompt that leaves the age out is refused", unsaid, "'the boy''s age")
    unsaid["pictures"][0]["cast"][0]["critic_compared"] = {"age": "a hand of twelve to fourteen"}
    harness.check("an older picture passes on a critic's words", _list_refusals(unsaid) == [], str(_list_refusals(unsaid)))

    uncompared = copy.deepcopy(project)
    del uncompared["drawnCast"]["the boy"]["side_by_side"]
    _check_one_refusal("two pictures nobody compared are refused", uncompared, "side by side")

    different = copy.deepcopy(project)
    different["drawnCast"]["the boy"]["side_by_side"] = {"critic_saw": "a child of six and a boy of thirteen", "same_person": False}
    _check_one_refusal("two pictures of different boys are refused", different, "side by side")


def test_a_character_passed_over_as_no_real_person_is_refused_defect():
    # Defect: the maker answered "no real person" for each drawing of a film character, so nobody asked whether the drawing looked like them.
    # Fix: that answer is refused for a picture that shows somebody of the story, and a drawing must say who is in it.
    project = _make_project()
    project["pictures"][1] = _make_picture("back.png", BOY_BACK_PROMPT, ["age", "hair", "build", "clothes"], "no real person; from behind")
    _check_one_refusal("the empty answer is refused", project, "no real person")

    unnamed = _make_project()
    del unnamed["pictures"][1]["cast"]
    _check_one_refusal("a drawing that names nobody is refused", unnamed, "does not say who is in it")

    empty = _make_project()
    empty["pictures"].append({"file": "gate.png", "drawn": True, "cast": [], "review": {"self_check": [{"question": "person", "answer": "no person"}]}})
    harness.check("a drawing of a thing passes", _list_refusals(empty) == [], str(_list_refusals(empty)))


def test_a_look_written_with_no_source_or_a_part_left_out_is_refused():
    lookless = _make_project()
    del lookless["drawnCast"]["the boy"]["source"]
    _check_one_refusal("a look with no line of the research is refused", lookless, "no `source`")

    partless = _make_project()
    partless["drawnCast"]["the boy"]["look"] = {**BOY_LOOK, "build": ""}
    for picture in partless["pictures"]:
        picture["cast"][0]["seen"].remove("build")
    _check_one_refusal("a look that leaves out a part is refused", partless, "says nothing of build")

    stranger = _make_project()
    stranger["pictures"][0]["cast"][0]["who"] = "his sister"
    refusal_list = _list_refusals(stranger)
    harness.check("a person with no look is refused", any("'his sister', who has no look" in refusal for refusal in refusal_list), str(refusal_list))


def test_the_build_asks_a_series_video_for_its_drawn_cast_and_no_other():
    project = _make_project()
    del project["pictures"][1]["cast"]
    refusal_list = studio_project_service.list_drawn_cast_refusals(project)
    harness.check("a film or series video is asked", len(refusal_list) == 1 and "back.png" in refusal_list[0], str(refusal_list))
    other_list = studio_project_service.list_drawn_cast_refusals({**project, "concept": "who-is", "videoStyle": "who-is-actor"})
    harness.check("another concept's video is not", other_list == [], str(other_list))
