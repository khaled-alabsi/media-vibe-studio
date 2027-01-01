"""Two finished videos never show the same photo: an agent's build refuses it, and lets a new version of one video keep its own."""

import json
import sys
import tempfile
from pathlib import Path

from services import studio_project_service

PAGE = "https://commons.wikimedia.org/wiki/File:"
FIRST_WORDS = "She trained every night beside the river until nobody laughed about the smallest rower anymore"
OTHER_WORDS = "His grandmother sold bread while three brothers built their wooden theatre behind the station"


def _build_project(words: str,
                   file_dict: dict[str, str]) -> dict:
    """A project that shows each file of `file_dict`, credited with the page it names."""

    frame_list = [{"id": file, "src": f"resource:{file}"} for file in file_dict]

    return {"name": f"video of {words.split()[0]}", "playbook": "who-is",
            "scenes": [{"id": "s01", "data": {"frames": frame_list}, "animations": [{"words": words}]}],
            "pictures": [{"file": file, "credit": f"A portrait (cut), A Person, CC BY 2.0, {page}"} for file, page in file_dict.items()]}


def _list_refusals(project: dict,
                   sample: dict,
                   version_of: str = "",
                   second_sample: dict | None = None) -> list[str]:
    with tempfile.TemporaryDirectory() as folder:
        sample_dir = Path(folder) / "samples" / "finished"
        project_dir = Path(folder) / "projects" / "new"
        sample_dir.mkdir(parents=True)
        (project_dir / "flow").mkdir(parents=True)
        (sample_dir / "project.json").write_text(json.dumps(sample), encoding="utf-8")
        if second_sample:
            second_dir = sample_dir.parent / "finished-later"
            second_dir.mkdir()
            (second_dir / "project.json").write_text(json.dumps(second_sample), encoding="utf-8")
        if version_of:
            (project_dir / "flow" / "version-of.md").write_text(version_of, encoding="utf-8")
            (project_dir / version_of).write_bytes(b"film")

        return studio_project_service.list_shared_picture_refusals(project=project, project_dir=project_dir,
                                                                   sample_folder=sample_dir.parent)


def test_a_photo_of_another_finished_video_is_refused_defect() -> None:
    # Defect: nine videos of one actor showed the same photos, one portrait in all nine, and every check looked at one video alone.
    # Fix: the build compares the photos with every finished video's, by the page the credit names, so another cut is found too.
    refusal_list = _list_refusals(project=_build_project(words=OTHER_WORDS, file_dict={"talk-tall.jpg": f"{PAGE}Talk.jpg", "sea.jpg": f"{PAGE}Sea.jpg"}),
                                  sample=_build_project(words=FIRST_WORDS, file_dict={"talk.jpg": f"{PAGE}Talk.jpg"}))

    assert len(refusal_list) == 1 and "'video of She'" in refusal_list[0] and "(talk-tall.jpg)" in refusal_list[0], refusal_list


def test_a_cropped_copy_with_a_page_of_its_own_is_refused_defect() -> None:
    # Defect: Commons keeps a cropped copy of a photo under another page, so the same photo stood in two videos and the build let it through.
    # Fix: two pages that hold the same Flickr number are one photo; a date in a file's name is no such number.
    sample = _build_project(words=FIRST_WORDS, file_dict={"stage.jpg": f"{PAGE}Stage_(9876543210).jpg", "hall.jpg": f"{PAGE}Hall_20130907.jpg"})
    refusal_list = _list_refusals(project=_build_project(words=OTHER_WORDS, file_dict={"face.jpg": f"{PAGE}Face_(9876543210)_(cropped).jpg",
                                                                                       "door.jpg": f"{PAGE}Door_20130907.jpg"}),
                                  sample=sample)

    assert len(refusal_list) == 1 and "(face.jpg)" in refusal_list[0], refusal_list


def test_one_page_written_in_two_ways_is_one_photo_defect() -> None:
    # Defect: one credit wrote an apostrophe as %27 and another as ', so the same photo passed as two.
    # Fix: the pages are compared after their coded letters are read.
    refusal_list = _list_refusals(project=_build_project(words=OTHER_WORDS, file_dict={"river.jpg": f"{PAGE}Ann%27s_River.jpg"}),
                                  sample=_build_project(words=FIRST_WORDS, file_dict={"water.jpg": f"{PAGE}Ann's_River.jpg"}))

    assert len(refusal_list) == 1 and "(river.jpg)" in refusal_list[0], refusal_list


def test_two_pictures_from_one_site_are_no_shared_photo_defect() -> None:
    # Defect: two place videos showed other places from space, both credited with the map site's own address, and the second was refused.
    # Fix: an address that names a site and no page on it says nothing about which picture it is, so it is not compared.
    for site in ("https://s2maps.eu", "https://s2maps.eu/"):
        assert _list_refusals(project=_build_project(words=OTHER_WORDS, file_dict={"gorge-from-space.jpg": site}),
                              sample=_build_project(words=FIRST_WORDS, file_dict={"desert-from-space.jpg": site})) == [], site


def test_two_pictures_from_one_satellite_collection_are_no_shared_photo_defect() -> None:
    # Defect: a video of Martinique was refused for showing a picture of Hawaii, since both credits named the page of the whole
    # satellite collection they were cut from.
    # Fix: that page is the same under every picture from this satellite, so it is not compared.
    collection = "https://registry.opendata.aws/sentinel-2-l2a-cogs/"
    refusal_list = _list_refusals(project=_build_project(words=OTHER_WORDS, file_dict={"volcano-from-space.jpg": collection}),
                                  sample=_build_project(words=FIRST_WORDS, file_dict={"cliffs-from-space.jpg": collection}))

    assert refusal_list == [], refusal_list


def test_two_photos_credited_with_their_licence_page_first_are_told_apart_by_their_own_page_defect() -> None:
    # Defect: a credit that named its licence's page before the photo's page was compared by the licence, so two photos of two
    # people under one licence were refused as one, and one photo under two licences passed as two.
    # Fix: a licence's page says nothing about which picture it is, so the photo's own page is compared.
    licence = "https://creativecommons.org/licenses/by/2.0/),"
    other_licence = "https://creativecommons.org/licenses/by-sa/2.0/),"
    sample = _build_project(words=FIRST_WORDS, file_dict={"talk.jpg": f"{licence} {PAGE}Talk.jpg"})

    assert _list_refusals(project=_build_project(words=OTHER_WORDS, file_dict={"sea.jpg": f"{licence} {PAGE}Sea.jpg"}), sample=sample) == []
    refusal_list = _list_refusals(project=_build_project(words=OTHER_WORDS, file_dict={"face.jpg": f"{other_licence} {PAGE}Talk.jpg"}),
                                  sample=sample)
    assert len(refusal_list) == 1 and "(face.jpg)" in refusal_list[0], refusal_list


def test_a_second_use_planned_with_its_reason_passes_once() -> None:
    # A person with few free photos: their portrait may open a second video when the project names that use and why, never a third.
    sample = _build_project(words=FIRST_WORDS, file_dict={"stage.jpg": f"{PAGE}Stage.jpg"})
    planned = _build_project(words=OTHER_WORDS, file_dict={"stage-tall.jpg": f"{PAGE}Stage.jpg", "sea.jpg": f"{PAGE}Sea.jpg"})
    planned["pictures"][0]["planned_second_use"] = "only eight free photos show his face, and this one opens the video"

    assert _list_refusals(project=planned, sample=sample) == []

    third_words = "Several doctors crossed frozen mountains carrying medicine toward villages without electricity"
    refusal_list = _list_refusals(project=planned, sample=sample,
                                  second_sample=_build_project(words=third_words, file_dict={"stage-wide.jpg": f"{PAGE}Stage.jpg"}))
    assert len(refusal_list) == 2 and all("(stage-tall.jpg)" in refusal for refusal in refusal_list), refusal_list


def test_a_second_use_with_no_reason_or_for_another_photo_is_refused() -> None:
    sample = _build_project(words=FIRST_WORDS, file_dict={"stage.jpg": f"{PAGE}Stage.jpg", "sea.jpg": f"{PAGE}Sea.jpg"})
    unexplained = _build_project(words=OTHER_WORDS, file_dict={"stage.jpg": f"{PAGE}Stage.jpg"})
    unexplained["pictures"][0]["planned_second_use"] = " "
    half_planned = _build_project(words=OTHER_WORDS, file_dict={"stage.jpg": f"{PAGE}Stage.jpg", "sea.jpg": f"{PAGE}Sea.jpg"})
    half_planned["pictures"][0]["planned_second_use"] = "only eight free photos show his face, and this one opens the video"

    assert len(_list_refusals(project=unexplained, sample=sample)) == 1
    refusal_list = _list_refusals(project=half_planned, sample=sample)
    assert len(refusal_list) == 1 and "(sea.jpg)" in refusal_list[0], refusal_list


def test_two_versions_of_one_finished_video_count_as_one_earlier_use() -> None:
    # Every video is kept twice, once for each channel, with a few other words: that is one video, so the second use still passes.
    sample = _build_project(words=FIRST_WORDS, file_dict={"stage.jpg": f"{PAGE}Stage.jpg"})
    other_channel = _build_project(words=FIRST_WORDS.replace("laughed about", "made jokes about"),
                                   file_dict={"stage.jpg": f"{PAGE}Stage.jpg"})
    planned = _build_project(words=OTHER_WORDS, file_dict={"stage-tall.jpg": f"{PAGE}Stage.jpg"})
    planned["pictures"][0]["planned_second_use"] = "only eight free photos show his face, and this one opens the video"

    assert _list_refusals(project=planned, sample=sample, second_sample=other_channel) == []


def test_photos_of_its_own_and_a_shared_film_pass() -> None:
    film_dict = {"concert.mp4": "https://www.youtube.com/watch?v=concert"}
    refusal_list = _list_refusals(project=_build_project(words=OTHER_WORDS, file_dict={"sea.jpg": f"{PAGE}Sea.jpg"} | film_dict),
                                  sample=_build_project(words=FIRST_WORDS, file_dict={"talk.jpg": f"{PAGE}Talk.jpg"} | film_dict))

    assert refusal_list == []


def test_a_version_of_the_same_video_keeps_its_photos() -> None:
    photo_dict = {"talk.jpg": f"{PAGE}Talk.jpg"}
    reworded = FIRST_WORDS.replace("laughed about", "made jokes about")

    assert _list_refusals(project=_build_project(words=reworded, file_dict=photo_dict),
                          sample=_build_project(words=FIRST_WORDS, file_dict=photo_dict)) == []
    assert _list_refusals(project=_build_project(words=OTHER_WORDS, file_dict=photo_dict),
                          sample=_build_project(words=FIRST_WORDS, file_dict=photo_dict),
                          version_of="finished.mp4") == []


if __name__ == "__main__":
    from support import harness

    harness.run_module(sys.modules[__name__])
