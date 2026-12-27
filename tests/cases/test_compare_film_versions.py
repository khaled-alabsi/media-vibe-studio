"""Every version of the film model gets the same scene: only its add-ons and its own word differ."""

import sys
from pathlib import Path

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import compare_film_versions

RUN = {"id": "run", "picture": "road", "prompt": "She runs.", "seconds": 5, "seed": 7}
FACE = {"id": "face", "picture": "face", "prompt": "She looks up.", "seconds": 5, "seed": 8}
SKIN_ADD_ON = {"file": "skin.safetensors", "strength": 1.0}
PLAN = {"scenes": [RUN, FACE],
        "versions": [{"name": "now", "add_ons": []}, {"name": "skin", "add_ons": [SKIN_ADD_ON], "word": "sk1n"}]}


def test_every_scene_is_filmed_in_every_version():
    id_list = [scene["id"] for scene in compare_film_versions.build_scene_list(plan=PLAN)]
    harness.check("the clips in their order", id_list == ["run--now", "run--skin", "face--now", "face--skin"])


def test_only_the_add_ons_and_the_word_of_the_version_differ():
    now, skin = compare_film_versions.build_scene_list(plan=PLAN)[:2]
    harness.check("the version without an add-on", now == {**RUN, "id": "run--now", "add_ons": []})
    harness.check("the version with its word in front", skin == {**RUN, "id": "run--skin", "prompt": "sk1n She runs.", "add_ons": [SKIN_ADD_ON]})
