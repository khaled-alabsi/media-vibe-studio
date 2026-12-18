"""Features: new project (Short or Long), save as you type, open a project again, the project list, each user's own
projects and sharing a project with other users."""

import json

import pytest

import project_store
import repo_paths
from studio_errors import StudioAccessError, StudioRequestError

OWNER = "admin"
OTHER = "sara"


def test_a_short_project_is_tall_and_opens_with_a_title_scene_and_a_large_circle(tmp_path):
    project = project_store.create_project(projects_dir=tmp_path, project_name="How a Heart Pumps", kind="short",
                                           owner=OWNER)

    assert project["folder"] == "how-a-heart-pumps"
    assert project["resolution"] == [1080, 1920]
    assert project["face"] == "young-woman"
    assert project["owner"] == OWNER and project["sharedWith"] == []
    assert [scene["template"] for scene in project["scenes"]] == ["chapter"]
    assert project["scenes"][0]["data"]["title"] == "How a Heart Pumps"
    assert project["scenes"][0]["avatar"] == {"shape": "circle", "corner": "top-right", "size": "large"}
    saved = json.loads((tmp_path / "how-a-heart-pumps" / "project.json").read_text(encoding="utf-8"))
    assert saved == project


def test_a_long_project_is_wide_with_the_avatar_in_a_circle_defect():
    # Defect: the talking face stood in a square frame in some scenes of a Long video, because a new Long project gave
    # its scenes a box avatar. Fix: the face is always in a circle, so a Long project's avatar is a circle too.
    project = project_store.build_opening_scene(project_name="Kafka", kind="long")

    assert project["avatar"]["shape"] == "circle"
    assert project_store.KIND_SETTINGS["long"]["avatar"]["shape"] == "circle"
    assert project_store.KIND_SETTINGS["long"]["resolution"] == [1920, 1080]


def test_a_project_saved_with_a_box_avatar_opens_with_a_circle_defect(tmp_path):
    # Defect: a project saved while the studio still offered a box avatar opened with a face the page no longer
    # offers, so no shape button showed as chosen. Fix: opening the project turns every box avatar into a circle.
    project = project_store.create_project(projects_dir=tmp_path, project_name="Old box", kind="long", owner=OWNER)
    boxed = {**project, "scenes": [{**project["scenes"][0], "avatar": {"shape": "box", "corner": "bottom-left",
                                                                         "size": "small"}},
                                   {"id": "scene-2", "title": "Two", "template": "pie", "data": {}, "animations": [],
                                    "avatar": {"shape": "none"}}]}
    project_store.save_project(projects_dir=tmp_path, folder_name="old-box", project=boxed, user_name=OWNER)

    reopened = project_store.load_project(projects_dir=tmp_path, folder_name="old-box", user_name=OWNER)

    assert reopened["scenes"][0]["avatar"] == {"shape": "circle", "corner": "bottom-left", "size": "small"}
    assert reopened["scenes"][1]["avatar"] == {"shape": "none"}


def test_a_project_saved_with_the_old_beats_key_opens_with_animations(tmp_path):
    # Defect: a studio project written before the rename holds `beats` in each scene; it must still open, with the scene's
    # animations under the new key, and the next save writes only the new key.
    project = project_store.create_project(projects_dir=tmp_path, project_name="Old beats", kind="long", owner=OWNER)
    old_scene = {key: value for key, value in project["scenes"][0].items() if key != "animations"}
    old_scene["beats"] = [{"words": "Hello.", "mood": "calm", "events": [{"action": "show", "targets": []}]}]
    old = {**project, "scenes": [old_scene]}
    (tmp_path / "old-beats" / "project.json").write_text(json.dumps(old), encoding="utf-8")

    reopened = project_store.load_project(projects_dir=tmp_path, folder_name="old-beats", user_name=OWNER)
    [summary] = project_store.list_projects(projects_dir=tmp_path, user_name=OWNER)
    project_store.save_project(projects_dir=tmp_path, folder_name="old-beats", project=reopened, user_name=OWNER)
    saved = json.loads((tmp_path / "old-beats" / "project.json").read_text(encoding="utf-8"))

    assert reopened["scenes"][0]["animations"][0]["words"] == "Hello." and "beats" not in reopened["scenes"][0]
    assert "beats" not in summary["firstScene"] and summary["firstScene"]["animations"][0]["words"] == "Hello."
    assert "animations" in saved["scenes"][0] and "beats" not in saved["scenes"][0]


def test_a_project_copied_from_a_style_template_opens_and_lists_under_its_folder_defect(tmp_path):
    # Defect: a video started, as a style says, as a copy of the style's `template/` folder had no `folder` key, so its
    # Full video was refused with "The page left something out of its request". Fix: the folder name is the project's.
    template_file = repo_paths.REPO_ROOT / "agent-context/styles/examples/who-is-actor/template/project.json"
    (tmp_path / "who-is-someone").mkdir()
    (tmp_path / "who-is-someone" / "project.json").write_text(template_file.read_text(encoding="utf-8"), encoding="utf-8")

    opened = project_store.load_project(projects_dir=tmp_path, folder_name="who-is-someone", user_name=OWNER)
    [summary] = project_store.list_projects(projects_dir=tmp_path, user_name=OWNER)

    assert opened["folder"] == "who-is-someone"
    assert summary["folder"] == "who-is-someone"


def test_an_unknown_kind_and_a_name_with_no_letters_are_refused(tmp_path):
    with pytest.raises(StudioRequestError, match="kind"):
        project_store.create_project(projects_dir=tmp_path, project_name="A", kind="standard", owner=OWNER)
    with pytest.raises(StudioRequestError, match="no letter"):
        project_store.create_project(projects_dir=tmp_path, project_name="!!!", kind="short", owner=OWNER)


def test_a_second_project_of_the_same_name_is_refused_and_the_first_is_kept(tmp_path):
    first = project_store.create_project(projects_dir=tmp_path, project_name="Same", kind="short", owner=OWNER)

    with pytest.raises(StudioRequestError, match="exists"):
        project_store.create_project(projects_dir=tmp_path, project_name="same", kind="long", owner=OWNER)
    assert project_store.load_project(projects_dir=tmp_path, folder_name="same", user_name=OWNER) == first


def test_a_new_project_never_writes_into_a_command_line_runs_folder_defect(tmp_path):
    # Defect: the projects sit straight in output/ beside the command-line runs, and a new project named like a run
    # would write its project file into that run's folder. Fix: a name is free only when no folder of any kind has it.
    run_dir = tmp_path / "who-is-ada"
    run_dir.mkdir()
    (run_dir / "00_input.json").write_text("{}", encoding="utf-8")

    with pytest.raises(StudioRequestError, match="who-is-ada"):
        project_store.create_project(projects_dir=tmp_path, project_name="Who is Ada", kind="short", owner=OWNER)
    free_name = project_store.find_free_project_name(projects_dir=tmp_path, project_name="Who is Ada")

    assert free_name == "Who is Ada 2"
    assert sorted(path.name for path in run_dir.iterdir()) == ["00_input.json"]


def test_a_saved_project_opens_again_with_its_changes_and_a_new_time(tmp_path):
    project = project_store.create_project(projects_dir=tmp_path, project_name="Edit me", kind="short", owner=OWNER)
    changed = {**project, "updatedAt": "2000-01-01T00:00:00+00:00",
               "scenes": [*project["scenes"], {"id": "scene-2", "title": "Two", "template": "pie", "data": {},
                                               "animations": []}]}

    project_store.save_project(projects_dir=tmp_path, folder_name="edit-me", project=changed, user_name=OWNER)
    reopened = project_store.load_project(projects_dir=tmp_path, folder_name="edit-me", user_name=OWNER)

    assert [scene["id"] for scene in reopened["scenes"]] == ["scene-1", "scene-2"]
    assert reopened["updatedAt"] != "2000-01-01T00:00:00+00:00"
    assert not (tmp_path / "edit-me" / "project.json.writing").exists()


def test_a_save_over_another_windows_newer_save_says_so_and_still_saves_defect(tmp_path):
    # Defect: two windows on one project overwrote each other's changes and neither was told.
    # Fix: the page sends the save count of the version it last saved; a save over a newer one is still kept, and says so.
    project = project_store.create_project(projects_dir=tmp_path, project_name="Two windows", kind="short", owner=OWNER)
    base = project.get("revision", 0)
    first = project_store.save_project(projects_dir=tmp_path, folder_name="two-windows",
                                       project={**project, "baseRevision": base}, user_name=OWNER)
    assert first["changedElsewhere"] is False
    again = project_store.save_project(projects_dir=tmp_path, folder_name="two-windows",
                                       project={**project, "baseRevision": first["revision"]}, user_name=OWNER)
    assert again["changedElsewhere"] is False, "the same window saving twice is no other window"
    second = project_store.save_project(projects_dir=tmp_path, folder_name="two-windows",
                                        project={**project, "title": "mine", "baseRevision": base}, user_name=OWNER)
    assert second["changedElsewhere"] is True
    reopened = project_store.load_project(projects_dir=tmp_path, folder_name="two-windows", user_name=OWNER)
    assert reopened["title"] == "mine" and "baseRevision" not in reopened and "changedElsewhere" not in reopened


def test_a_folder_name_that_leaves_the_projects_folder_is_refused(tmp_path):
    with pytest.raises(StudioRequestError, match="does not know a project by that name"):
        project_store.load_project(projects_dir=tmp_path, folder_name="../secrets", user_name=OWNER)


def test_a_project_saved_under_another_folder_is_refused(tmp_path):
    project = project_store.create_project(projects_dir=tmp_path, project_name="One", kind="short", owner=OWNER)
    project_store.create_project(projects_dir=tmp_path, project_name="Two", kind="short", owner=OWNER)

    with pytest.raises(StudioRequestError, match="another project than the one it saves to"):
        project_store.save_project(projects_dir=tmp_path, folder_name="two", project=project, user_name=OWNER)


def test_the_project_list_shows_the_last_changed_first(tmp_path):
    project_store.create_project(projects_dir=tmp_path, project_name="Older", kind="short", owner=OWNER)
    newer = project_store.create_project(projects_dir=tmp_path, project_name="Newer", kind="long", owner=OWNER)
    older = project_store.load_project(projects_dir=tmp_path, folder_name="older", user_name=OWNER)
    project_store.save_project(projects_dir=tmp_path, folder_name="older", project=older, user_name=OWNER)
    project_store.save_project(projects_dir=tmp_path, folder_name="newer", project=newer, user_name=OWNER)

    summary_list = project_store.list_projects(projects_dir=tmp_path, user_name=OWNER)

    assert [summary["folder"] for summary in summary_list][0] in {"newer", "older"}
    assert {summary["folder"]: summary["sceneCount"] for summary in summary_list} == {"newer": 1, "older": 1}
    assert summary_list[0]["updatedAt"] >= summary_list[1]["updatedAt"]


def test_another_user_neither_sees_nor_opens_nor_saves_a_project_not_shared_with_them(tmp_path):
    project = project_store.create_project(projects_dir=tmp_path, project_name="Mine", kind="short", owner=OWNER)

    assert project_store.list_projects(projects_dir=tmp_path, user_name=OTHER) == []
    with pytest.raises(StudioAccessError):
        project_store.load_project(projects_dir=tmp_path, folder_name="mine", user_name=OTHER)
    with pytest.raises(StudioAccessError):
        project_store.save_project(projects_dir=tmp_path, folder_name="mine", project=project, user_name=OTHER)


def test_a_shared_project_is_listed_opened_and_edited_by_the_other_user_who_cannot_take_it_over(tmp_path):
    project_store.create_project(projects_dir=tmp_path, project_name="Ours", kind="long", owner=OWNER)
    project_store.share_project(projects_dir=tmp_path, folder_name="ours", user_name=OWNER, shared_with=[OTHER],
                                known_user_names=[OWNER, OTHER])

    [summary] = project_store.list_projects(projects_dir=tmp_path, user_name=OTHER)
    opened = project_store.load_project(projects_dir=tmp_path, folder_name="ours", user_name=OTHER)
    taken_over = {**opened, "name": "Sara's now", "owner": OTHER, "sharedWith": []}
    project_store.save_project(projects_dir=tmp_path, folder_name="ours", project=taken_over, user_name=OTHER)
    reopened = project_store.load_project(projects_dir=tmp_path, folder_name="ours", user_name=OWNER)

    assert summary["owner"] == OWNER
    assert reopened["name"] == "Sara's now"
    assert reopened["owner"] == OWNER and reopened["sharedWith"] == [OTHER]
    with pytest.raises(StudioAccessError, match="owner"):
        project_store.share_project(projects_dir=tmp_path, folder_name="ours", user_name=OTHER, shared_with=[],
                                    known_user_names=[OWNER, OTHER])


def test_sharing_with_a_user_the_studio_does_not_know_is_refused(tmp_path):
    project_store.create_project(projects_dir=tmp_path, project_name="Ours", kind="long", owner=OWNER)

    with pytest.raises(StudioRequestError, match="no user named nobody"):
        project_store.share_project(projects_dir=tmp_path, folder_name="ours", user_name=OWNER, shared_with=["nobody"],
                                    known_user_names=[OWNER, OTHER])


def test_a_project_made_before_logins_existed_belongs_to_admin(tmp_path):
    project = project_store.create_project(projects_dir=tmp_path, project_name="Early", kind="short", owner=OWNER)
    early = {key: value for key, value in project.items() if key not in {"owner", "sharedWith"}}
    (tmp_path / "early" / "project.json").write_text(json.dumps(early), encoding="utf-8")

    [summary] = project_store.list_projects(projects_dir=tmp_path, user_name="admin")

    assert summary["owner"] == "admin"
    assert project_store.list_projects(projects_dir=tmp_path, user_name=OTHER) == []
