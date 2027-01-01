"""A video that says somebody won an award while no picture of the scene shows that award is refused before it is drawn."""

import copy
import tempfile
from pathlib import Path

from support import harness

from services import named_award_service, studio_project_service

PROJECT = {
    "playbook": "who-is", "videoStyle": "quotation", "videoType": "red-thread", "kind": "short",
    "pictures": [{"file": "ann.jpg", "credit": "Ann Lee on a ship, 1917 (cut), public domain"},
                 {"file": "prize.jpg", "credit": "An Oscar statuette beside a director, 1929 (cut), public domain"}],
    "scenes": [{"id": "prize", "title": "The prize", "template": "thread_cloth",
                "data": {"photos": [{"id": "ann", "src": "resource:ann.jpg"}, {"id": "statuette", "src": "resource:prize.jpg"}]},
                "animations": [{"words": "The film won her the Academy Award in nineteen thirty-one."}]}]}


def _list_refusals(project: dict,
                   version_of: str = "") -> list[str]:
    """Give me the check's refusals of `project`, which is a new version of the finished video `version_of` when that is given."""

    with tempfile.TemporaryDirectory() as folder:
        project_dir = Path(folder)
        if version_of:
            (project_dir / "flow").mkdir()
            (project_dir / "flow" / "version-of.md").write_text(version_of, encoding="utf-8")
            (project_dir / version_of).write_bytes(b"film")

        return studio_project_service.list_unseen_award_refusals(project=project, project_dir=project_dir)


def _build_project_without_statuette(words: str) -> dict:
    """The project with `words` as its one line and no picture of the award."""

    project = copy.deepcopy(PROJECT)
    project["scenes"][0]["data"]["photos"].pop()
    project["scenes"][0]["animations"][0]["words"] = words

    return project


def test_an_award_that_is_shown_passes():
    refusal_list = _list_refusals(PROJECT)
    harness.check("the statuette's credit names the award the voice says", refusal_list == [], str(refusal_list))


def test_a_won_award_over_a_portrait_is_refused_defect():
    # Defect: a Short said "The film won her the Academy Award" over a photo of the actress alone, though its playbook asks for the
    # statuette, and nobody saw it before the video was built. Fix: the build refuses such a line before it draws anything.
    for words, award in (("The film won her the Academy Award in nineteen thirty-one.", "Academy Award"),
                         ("He played the guard, and he won an Oscar for it.", "Academy Award"),
                         ("Her song was nominated for an Oscar and won two Grammys.", "Grammy"),
                         ("The series ran for years, and it won eighteen Emmy Awards.", "Emmy")):
        refusal_list = _list_refusals(_build_project_without_statuette(words))
        harness.check(f"refused once, with the award and the scene: {words}",
                      len(refusal_list) == 1 and award in refusal_list[0] and "The prize" in refusal_list[0], str(refusal_list))


def test_a_statuette_the_scene_does_not_show_does_not_count():
    project = _build_project_without_statuette("The film won her an Oscar.")
    refusal_list = named_award_service.list_refusals(project)
    harness.check("the project keeps the statuette's file and no scene shows it", len(refusal_list) == 1, str(refusal_list))


def test_a_nomination_a_ceremony_and_a_name_are_no_won_award():
    for words in ("The part got him an Oscar nomination.", "He won two Emmy nominations for it.", "In two thousand twenty, he brought her to the Oscars.",
                  "She won a prize and was nominated for an Oscar.", "The band won over Oscar Peterson.", "The song won a place in the Grammy Hall of Fame."):
        refusal_list = _list_refusals(_build_project_without_statuette(words))
        harness.check(f"left alone: {words}", refusal_list == [], str(refusal_list))


def test_a_new_version_of_a_finished_video_and_another_playbook_are_left_alone():
    project = _build_project_without_statuette("The film won her an Oscar.")
    harness.check("a new version keeps the pictures of the finished video", _list_refusals(project=project, version_of="finished.mp4") == [], "")
    harness.check("a video with no playbook is not asked for it", _list_refusals({**project, "playbook": ""}) == [], "")
