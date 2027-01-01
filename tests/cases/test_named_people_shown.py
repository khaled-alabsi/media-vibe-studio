"""A place video that names a person while no picture of that person is on screen is refused before it is drawn."""

import copy

from support import harness

from services import named_people_service, studio_project_service

PROJECT = {
    "playbook": "who-is", "videoStyle": "who-is-place", "videoType": "horror", "kind": "short",
    "people": [{"name": "Ann Lee", "pictures": ["ann.jpg"]}, {"name": "Roger Hill", "pictures": ["hill.jpg"]}],
    "otherNames": ["Port Royal"],
    "scenes": [
        {"id": "walk", "title": "The walk", "template": "spotlight_photo",
         "data": {"photos": [{"src": "resource:gorge.jpg", "from_animation": 1}, {"src": "resource:ann.jpg", "from_animation": 2}]},
         "animations": [{"words": "In Port Royal, the mine gave work."}, {"words": "In nineteen fifty, Ann Lee came with her children."}]},
        {"id": "answer", "title": "The answer", "template": "footage_mix",
         "data": {"footage": [{"id": "land", "kind": "photo", "src": "resource:land.jpg"},
                              {"id": "hill", "kind": "photo", "src": "resource:hill.jpg"}]},
         "animations": [{"words": "The land is closed.", "events": [{"action": "show", "targets": ["land"], "at": 0.0}]},
                        {"words": "Premier Roger Hill said no.", "events": [{"action": "show", "targets": ["hill"], "at": 0.1}]},
                        {"words": "Nobody asked Roger Hill again."}]}]}


def _list_refusals(project: dict) -> list[str]:
    """Give me the check's refusals of `project`."""

    return studio_project_service.list_unseen_people_refusals(project)


def test_a_video_that_shows_each_person_it_names_passes():
    refusal_list = _list_refusals(PROJECT)
    harness.check("each named person's picture is on screen, one still there from the sentence before", refusal_list == [], str(refusal_list))


def test_a_person_named_over_a_rock_is_refused_defect():
    # Defect: a place Short named seven people one after another over cliffs, rocks and a creek and showed none of them. Fix: the
    # project lists each person its words name with their pictures, and the check refuses a name spoken while none is on screen.
    project = copy.deepcopy(PROJECT)
    project["scenes"][0]["data"]["photos"][1]["src"] = "resource:cliff.jpg"
    refusal_list = _list_refusals(project)
    harness.check("a person named over a cliff is refused once, with the scene, the name and the picture on screen",
                  len(refusal_list) == 1 and all(part in refusal_list[0] for part in ("The walk", "Ann Lee", "cliff.jpg")), str(refusal_list))
    project = copy.deepcopy(PROJECT)
    project["scenes"][1]["animations"][1]["events"] = []
    refusal_list = _list_refusals(project)
    harness.check("a picture the scene holds and never shows does not count, in either sentence that names him",
                  len(refusal_list) == 2 and all("Roger Hill" in refusal for refusal in refusal_list), str(refusal_list))


def test_a_name_the_project_does_not_list_is_refused_defect():
    # Defect: as above; a list its maker fills in can leave out the very person nobody has a picture of. Fix: every name of two
    # words or more that is spoken stands in the project as a person or as another name.
    project = copy.deepcopy(PROJECT)
    project["people"] = project["people"][1:]
    refusal_list = _list_refusals(project)
    harness.check("a spoken name in neither list is refused", len(refusal_list) == 1 and "Ann Lee" in refusal_list[0], str(refusal_list))
    project["people"].append({"name": "Ann Lee", "pictures": []})
    refusal_list = _list_refusals(project)
    harness.check("a person listed with no picture is refused, told to say who they were instead of the name",
                  len(refusal_list) == 1 and "Ann Lee" in refusal_list[0] and "no picture" in refusal_list[0], str(refusal_list))


def test_the_first_word_of_a_sentence_is_no_part_of_a_name():
    name_list = named_people_service.list_spoken_names("In August, the men left. But Perth stayed. \"Nobody told Ann Lee.\" Eric Saint knew.")
    harness.check("only the two names are found", name_list == ["Ann Lee", "Eric Saint"], str(name_list))


def test_a_video_of_a_person_is_not_asked_for_the_list():
    project = {**copy.deepcopy(PROJECT), "videoStyle": "who-is-actor", "videoType": ""}
    project["people"] = []
    harness.check("a style that does not set `named_people_shown` is left alone", _list_refusals(project) == [], "")
