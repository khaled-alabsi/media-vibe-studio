"""The spec of a music clip: planned from a song's beats and the singer's clips, checked against the contract, and the page and
the contract agree on every scene kind and every drop effect. The song is a stand-in: beats every half second, a drop at 20 s."""

from __future__ import annotations

import copy
import json
import re

from support import harness

import config
from services import music_clip_spec_service
from services import song_beats_service

PAGE_PATH = config.PLAYBOOK_ROOT / "renderer_web" / "music_clip" / "music_clip.html"
SONG_SECONDS = 60.0


def _build_song_dict(seconds: float = SONG_SECONDS) -> dict:
    step = song_beats_service.LOUDNESS_STEP_SECONDS
    beat_list = [round(beat * 0.5, 3) for beat in range(int(seconds * 2))]
    loudness_list = [0.2 if index * step < 20 else 1.0 for index in range(int(seconds / step))]

    return {"seconds": seconds, "beats": beat_list, "strong_beats": beat_list[::4], "loudness_step_seconds": step,
            "loudness": loudness_list}


def _build_spec(face_count: int = 2, picture_dict: dict | None = None) -> dict:
    face_list = [{"video": f"face-{number}.mp4"} for number in range(face_count)]

    return music_clip_spec_service.build_spec(song_dict=_build_song_dict(), song_name="song.mp3",
                                              beats_file_name="song-beats.json", face_dict_list=face_list,
                                              picture_dict=picture_dict)


def test_a_planned_spec_is_tall_starts_at_zero_and_passes_its_own_contract():
    spec = _build_spec()
    harness.check("the clip is 1080 x 1920 and lasts the whole song", spec["resolution"] == [1080, 1920]
                  and spec["duration"] == SONG_SECONDS and spec["start"] == 0, str((spec["resolution"], spec["duration"])))
    harness.check("the first scene starts at 0 and every scene starts on a strong beat of the song",
                  spec["scenes"][0]["start"] == 0
                  and all(scene["start"] in _build_song_dict()["strong_beats"] for scene in spec["scenes"]),
                  str([scene["start"] for scene in spec["scenes"]]))
    harness.check("the spec has no problem", music_clip_spec_service.list_spec_problems(spec=spec) == [],
                  str(music_clip_spec_service.list_spec_problems(spec=spec)))


def test_every_scene_idea_comes_once_and_a_song_of_a_minute_gets_a_scene_for_about_each_fourteen_seconds():
    spec = _build_spec()
    kind_list = [scene["kind"] for scene in spec["scenes"]]
    harness.check("a minute of song has four scenes: show, rain, space and wine", kind_list == ["show", "rain", "space", "wine"],
                  str(kind_list))
    harness.check("no scene idea comes twice", music_clip_spec_service.list_repeated_scene_kinds(spec=spec) == [], str(kind_list))
    harness.check("her face in space among stars is planned, the part the owner liked most", "space" in kind_list, str(kind_list))


def test_different_video_model_shots_are_no_repeated_scene_but_one_shot_shown_twice_is_defect():
    # defect: five different video model shots cut into one clip were reported as the scene `shot` used five times
    # fix: a shot is its own clip, so only the same clip shown twice counts as a repeat
    spec = {"scenes": [{"kind": "shot", "start": 0, "face": 3}, {"kind": "grid", "start": 5, "face": 2},
                       {"kind": "shot", "start": 10, "face": 4}]}
    harness.check("two different shots are no repeat", music_clip_spec_service.list_repeated_scene_kinds(spec=spec) == [],
                  str(music_clip_spec_service.list_repeated_scene_kinds(spec=spec)))
    spec["scenes"].append({"kind": "shot", "start": 15, "face": 3})
    harness.check("the same shot twice is a repeat", music_clip_spec_service.list_repeated_scene_kinds(spec=spec) == ["shot"],
                  str(music_clip_spec_service.list_repeated_scene_kinds(spec=spec)))


def test_the_faces_sing_in_turn_with_their_own_glass_and_a_picture_adds_the_scene_that_uses_it():
    spec = _build_spec(face_count=2)
    harness.check("the scenes take the two faces in turn", [scene["face"] for scene in spec["scenes"]] == [0, 1, 0, 1],
                  str([scene["face"] for scene in spec["scenes"]]))
    harness.check("each face has a tint and a bottle of its own", len({face["tint"] for face in spec["faces"]}) == 2
                  and all(face["bottle"] for face in spec["faces"]), str(spec["faces"]))
    with_picture = _build_spec(picture_dict={"street": "street.png"})
    harness.check("a street picture is named in the spec", with_picture["pictures"] == {"street": "street.png"}, str(with_picture))
    long_spec = music_clip_spec_service.build_spec(song_dict=_build_song_dict(seconds=180.0), song_name="s.mp3", beats_file_name="b.json",
                                                   face_dict_list=[{"video": "f.mp4"}], picture_dict={"street": "street.png"})
    harness.check("with the street picture a song of three minutes uses the rolling bottle as its eleventh scene",
                  [scene["kind"] for scene in long_spec["scenes"]][-1:] == ["roll"] and len(long_spec["scenes"]) == 11,
                  str([scene["kind"] for scene in long_spec["scenes"]]))


def test_the_songs_loudest_jump_gets_the_first_effect_at_its_beat():
    spec = _build_spec()
    harness.check("the drop is at 20 s, lightning", spec["drops"] == [{"at": 20.0, "effect": "lightning"}], str(spec["drops"]))


def test_a_spec_that_breaks_the_contract_or_does_not_fit_itself_is_refused_with_each_reason():
    spec = _build_spec()
    broken = copy.deepcopy(spec)
    broken["scenes"][0]["kind"] = "disco"
    del broken["faces"][0]["tint"]
    problem_text = "\n".join(music_clip_spec_service.list_spec_problems(spec=broken))
    harness.check("a scene kind the page does not build and a face with no tint are both named",
                  "disco" in problem_text and "tint" in problem_text, problem_text)
    late = copy.deepcopy(spec)
    late["scenes"][0]["start"] = 5
    late["scenes"][1]["face"] = 7
    late["scenes"][2]["start"] = 90
    late["drops"].append({"at": 120, "effect": "fire"})
    problem_text = "\n".join(music_clip_spec_service.list_spec_problems(spec=late))
    harness.check("a first scene that does not start at 0, a face the spec lacks, a scene and a drop after the end are named",
                  "second 0" in problem_text and "face 7" in problem_text and "after the clip's end" in problem_text
                  and problem_text.count("after the clip's end") == 2, problem_text)
    no_beats = {key: value for key, value in spec.items() if key != "beats_file"}
    harness.check("a spec with no beats is refused", music_clip_spec_service.list_spec_problems(spec=no_beats) != [],
                  str(music_clip_spec_service.list_spec_problems(spec=no_beats)))


def test_a_check_spec_holds_a_short_window_at_each_scenes_start_middle_and_end_and_at_each_drop():
    spec = _build_spec()
    check_spec = music_clip_spec_service.build_check_spec(spec=spec)
    window_list = check_spec["windows"]
    seconds = music_clip_spec_service.CHECK_WINDOW_SECONDS
    harness.check("the check spec still passes the contract", music_clip_spec_service.list_spec_problems(spec=check_spec) == [],
                  str(music_clip_spec_service.list_spec_problems(spec=check_spec)))
    about_text = "\n".join(window["about"] for window in window_list)
    scene_name_list = [f"scene {number + 1} ({scene['kind']})" for number, scene in enumerate(spec["scenes"])]
    harness.check("every scene is named in a window at its start, its middle and its end",
                  all(f"{name} {part}" in about_text for name in scene_name_list for part in ("start", "middle", "end")),
                  about_text)
    drop_name_list = [f"{drop['effect']} at {drop['at']} s" for drop in spec["drops"]]
    harness.check("every drop is named in a window", all(name in about_text for name in drop_name_list), about_text)
    last_scene_start = spec["scenes"][-1]["start"]
    harness.check("the last scene's end window ends at the clip's end",
                  any(abs(window["at"] + window["seconds"] - spec["duration"]) < 1e-6 and window["at"] >= last_scene_start
                      for window in window_list), str(window_list))
    harness.check("the windows are in time order, never overlap and stay inside the clip",
                  all(earlier["at"] + earlier["seconds"] <= later["at"] + 1e-6
                      for earlier, later in zip(window_list, window_list[1:]))
                  and all(0 <= window["at"] and window["at"] + window["seconds"] <= spec["duration"] + 1e-6
                          for window in window_list), str(window_list))
    total_seconds = sum(window["seconds"] for window in window_list)
    harness.check("the check lasts at most three windows a scene and one a drop, far shorter than the clip",
                  total_seconds <= seconds * (3 * len(spec["scenes"]) + len(spec["drops"])) + 1e-6
                  and total_seconds < spec["duration"] / 2, str(total_seconds))


def test_the_contract_example_is_a_spec_the_renderer_takes():
    example = json.loads(music_clip_spec_service.CONTRACT_PATH.read_text(encoding="utf-8"))["example"]
    harness.check("the example has no problem", music_clip_spec_service.list_spec_problems(spec=example) == [],
                  str(music_clip_spec_service.list_spec_problems(spec=example)))


def test_the_page_builds_every_scene_kind_the_contract_names_and_draws_every_drop_effect_it_names():
    contract = json.loads(music_clip_spec_service.CONTRACT_PATH.read_text(encoding="utf-8"))
    page_text = PAGE_PATH.read_text(encoding="utf-8")
    builder_text = re.search(r"const SCENE_BUILDER_DICT = \{(.*?)\n  \};", page_text, re.S).group(1)
    builder_name_set = set(re.findall(r"\b(\w+):", builder_text))
    scene_kind_set = set(contract["data_schema"]["properties"]["scenes"]["items"]["properties"]["kind"]["enum"])
    harness.check("the page's scene builders are the contract's scene kinds", builder_name_set == scene_kind_set,
                  f"{sorted(builder_name_set ^ scene_kind_set)}")
    harness.check("the contract describes each scene kind", set(contract["scene_kinds"]) | {"ghost"} == scene_kind_set,
                  f"{sorted(set(contract['scene_kinds']) ^ scene_kind_set)}")
    effect_set = set(contract["data_schema"]["properties"]["drops"]["items"]["properties"]["effect"]["enum"])
    harness.check("the contract describes each drop effect", set(contract["drop_effects"]) == effect_set, str(effect_set))
    harness.check("the page draws each of them", all(f'"{effect}"' in page_text for effect in effect_set), str(effect_set))
    harness.check("the planner uses only scene kinds the page builds", set(music_clip_spec_service.SCENE_KIND_ORDER) <= builder_name_set,
                  str(set(music_clip_spec_service.SCENE_KIND_ORDER) - builder_name_set))
