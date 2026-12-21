"""The spec of a music clip: what `renderer_web/render_music_clip.mjs` renders. `build_spec` writes a first spec from a song's
beats and loudness and the singer's face clips (one scene idea for each part of the song, each starting on a strong beat, a
drop effect for each of the song's loudest jumps), and `list_spec_problems` checks a spec, written by hand or planned, against
the contract `renderer_web/music_clip/music_clip.contract.json` and against the song's own seconds before a render starts."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import numpy as np

import config
from services import song_beats_service

__all__ = ["CHECK_WINDOW_SECONDS", "CONTRACT_PATH", "SCENE_KIND_ORDER", "TALL_RESOLUTION", "build_check_spec",
           "list_repeated_scene_kinds", "list_spec_problems", "build_spec"]

CONTRACT_PATH = config.PLAYBOOK_ROOT / "renderer_web" / "music_clip" / "music_clip.contract.json"
TALL_RESOLUTION = [1080, 1920]                                # a Short
FPS = 25
SCENE_TARGET_SECONDS = 14.0                                   # one scene idea for about this much of the song
# the order scene ideas are taken in, one each, never twice in a clip: the face in a bottle on show, the rain, her face in
# space among stars (the part the owner liked most), then the rest; the bar and the street come last, and only with their
# pictures
SCENE_KIND_ORDER = ["show", "rain", "space", "wine", "genie", "shelf", "spin", "vanish", "broken", "sea"]
PICTURE_SCENE_DICT = {"bar": "bar", "street": "roll"}         # the picture a scene needs, and the scene it makes possible
DEFAULT_TINT_LIST = ["#ff2d95", "#00e5ff", "#ffb000"]         # magenta, cyan and amber: the colours of the glass and the light
DEFAULT_BOTTLE_LIST = ["flask", "tall", "jar"]
MAX_DROP_COUNT = 5
# a check render's look at each scene's start, middle and end and at each drop: 13 scenes give about 1 min of check clip,
# drawn in about 7 min where the whole clip takes 25 to 50 (the owner's limit of 4 hours a video)
CHECK_WINDOW_SECONDS = 1.5
CHECK_DROP_LEAD_SECONDS = 0.25                                # a drop's window starts this much before it, to see it come in


def _load_contract_schema() -> dict:
    return json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))["data_schema"]


def list_repeated_scene_kinds(spec: dict) -> list[str]:
    """Give me the scene kinds a spec uses twice (`space` and its old name `ghost` are one kind): the style never uses one
    scene idea twice in a clip; a video model shot is its own clip, so only the same shot shown twice is a repeat."""

    kind_list = ["space" if scene["kind"] == "ghost" else scene["kind"] for scene in spec["scenes"] if scene["kind"] != "shot"]
    shot_face_list = [scene["face"] for scene in spec["scenes"] if scene["kind"] == "shot"]
    repeated_kind_set = {kind for kind in kind_list if kind_list.count(kind) > 1}
    if len(shot_face_list) > len(set(shot_face_list)):
        repeated_kind_set.add("shot")

    return sorted(repeated_kind_set)


def list_spec_problems(spec: dict) -> list[str]:
    """Give me, in plain words, what is wrong with a spec: each place it breaks the contract, and each place a scene, a face
    or a drop does not fit the others (a first scene that does not start at 0, a scene that names a face the spec has not,
    a scene or a drop after the clip's end). An empty list means the renderer can take it."""

    validator = jsonschema.Draft202012Validator(_load_contract_schema())
    problem_list = [f"{'/'.join(str(part) for part in error.path) or 'the spec'}: {error.message}"
                    for error in sorted(validator.iter_errors(spec), key=lambda error: list(error.path))]
    if problem_list:
        return problem_list
    start_list = [scene["start"] for scene in spec["scenes"]]
    if start_list != sorted(start_list) or len(set(start_list)) != len(start_list):
        problem_list.append("the scenes must start in time order, each at its own second")
    if start_list[0] != 0:
        problem_list.append(f"the first scene must start at second 0, not {start_list[0]}")
    for number, scene in enumerate(spec["scenes"]):
        if scene.get("face", 0) >= len(spec["faces"]):
            problem_list.append(f"scene {number + 1} ({scene['kind']}) names face {scene['face']}, but the spec has "
                                f"{len(spec['faces'])} faces")
        if scene["start"] >= spec["duration"]:
            problem_list.append(f"scene {number + 1} ({scene['kind']}) starts at {scene['start']} s, after the clip's end "
                                f"at {spec['duration']} s")
    end_second = spec.get("start", 0) + spec["duration"]
    for drop in spec.get("drops", []):
        if drop["at"] >= end_second:
            problem_list.append(f"the {drop['effect']} at {drop['at']} s is after the clip's end at {end_second} s of the song")

    return problem_list


def _find_nearest_strong_beat(second: float,
                         strong_beat_array: np.ndarray) -> float:
    """Give me the strong beat nearest to `second`, or `second` itself when the song has none."""

    if len(strong_beat_array) == 0:
        return second

    return float(strong_beat_array[np.argmin(np.abs(strong_beat_array - second))])


def _build_scene_list(song_dict: dict,
                     face_count: int,
                     kind_list: list[str]) -> list[dict]:
    """Give me one scene for each part of the song, each of its own idea, starting on the strong beat nearest to its part's
    start, the first at 0, and its face taken in turn."""

    scene_count = min(len(kind_list), max(1, round(song_dict["seconds"] / SCENE_TARGET_SECONDS)))
    strong_beat_array = np.asarray(song_dict["strong_beats"], dtype=float)
    start_list = [0.0]
    for number in range(1, scene_count):
        snapped = _find_nearest_strong_beat(second=number * song_dict["seconds"] / scene_count, strong_beat_array=strong_beat_array)
        if snapped > start_list[-1]:
            start_list.append(snapped)

    return [{"kind": kind_list[number], "start": round(start, 3), "face": number % face_count}
            for number, start in enumerate(start_list)]


def build_spec(song_dict: dict,
              song_name: str,
              beats_file_name: str,
              face_dict_list: list[dict],
              picture_dict: dict[str, str] | None = None,
              drop_count: int = MAX_DROP_COUNT) -> dict:
    """Give me a first spec of a clip of the whole song: `song_dict` is what `song_beats_service.read_song` gives, `song_name`
    and `beats_file_name` are the paths the spec names for the song and its beats file, each of `face_dict_list` is
    `{"video"}` and may add `"bottle"` and `"tint"` (the glass's colours are taken in turn when left out), and
    `picture_dict` gives pictures by name (`bar`, `street`), which add the scenes that use them."""

    picture_dict = picture_dict or {}
    face_list = [{"video": face["video"], "bottle": face.get("bottle", DEFAULT_BOTTLE_LIST[number % len(DEFAULT_BOTTLE_LIST)]),
                  "tint": face.get("tint", DEFAULT_TINT_LIST[number % len(DEFAULT_TINT_LIST)])}
                 for number, face in enumerate(face_dict_list)]
    kind_list = [*SCENE_KIND_ORDER, *(scene for picture, scene in PICTURE_SCENE_DICT.items() if picture in picture_dict)]
    drop_second_list = song_beats_service.find_drops(song_dict=song_dict, count=drop_count)
    duration = song_dict["seconds"]
    spec = {"song": song_name, "beats_file": beats_file_name, "start": 0, "duration": duration, "fps": FPS,
            "resolution": list(TALL_RESOLUTION),
            "scenes": _build_scene_list(song_dict=song_dict, face_count=len(face_list), kind_list=kind_list),
            "faces": face_list, "drops": song_beats_service.build_drop_effects(drop_second_list=drop_second_list)}
    if picture_dict:
        spec["pictures"] = dict(picture_dict)

    return spec


def _merge_windows(window_list: list[dict]) -> list[dict]:
    """Give me the windows in time order, each that overlaps the one before joined into it, their names kept."""

    merged_list = []
    for window in sorted(window_list, key=lambda item: item["at"]):
        if merged_list and window["at"] < merged_list[-1]["at"] + merged_list[-1]["seconds"]:
            earlier = merged_list[-1]
            end_second = max(earlier["at"] + earlier["seconds"], window["at"] + window["seconds"])
            earlier["seconds"] = round(end_second - earlier["at"], 3)
            earlier["about"] = f"{earlier['about']}; {window['about']}"
        else:
            merged_list.append(dict(window))

    return merged_list


def build_check_spec(spec: dict) -> dict:
    """Give me the spec with `windows`: a few seconds at the start, the middle and the end of every scene and at every
    drop, so one short render shows every scene before the whole clip is drawn."""

    # 1. Three windows a scene: where it starts, its middle and its last seconds (a camera's last stop).
    clip_seconds = spec["duration"]
    scene_start_list = [scene["start"] for scene in spec["scenes"]]
    scene_end_list = [*scene_start_list[1:], clip_seconds]
    window_list = []
    for number, (scene, scene_start, scene_end) in enumerate(zip(spec["scenes"], scene_start_list, scene_end_list)):
        window_seconds = min(CHECK_WINDOW_SECONDS, scene_end - scene_start)
        middle_at = scene_start + (scene_end - scene_start - window_seconds) / 2
        for part, at in (("start", scene_start), ("middle", middle_at), ("end", scene_end - window_seconds)):
            window_list.append({"at": round(at, 3), "seconds": round(window_seconds, 3),
                                "about": f"scene {number + 1} ({scene['kind']}) {part}"})

    # 2. One window a drop, from just before it; a drop's second is the song's, the window's the clip's.
    clip_start = spec.get("start", 0)
    for drop in spec.get("drops", []):
        at = max(0.0, drop["at"] - clip_start - CHECK_DROP_LEAD_SECONDS)
        if at < clip_seconds:
            window_list.append({"at": round(at, 3), "seconds": round(min(CHECK_WINDOW_SECONDS, clip_seconds - at), 3),
                                "about": f"{drop['effect']} at {drop['at']} s"})

    return {**spec, "windows": _merge_windows(window_list=window_list)}


def read_beats_file(path: Path) -> dict:
    """Give me the song's beats and loudness as `mvs music-video beats` wrote them."""

    return json.loads(path.read_text(encoding="utf-8-sig"))
